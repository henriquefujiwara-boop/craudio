"""Play-along music Shorts: a pixel road rolls to the song, and the viewer copies every step with a body part.

  python make_short_music.py scripts/queue/X.json [--check] [--out output] [--stills 1.5,20]

The tune is public domain and played by music/synth.py, the pictures are drawn by music/art.py: nothing is borrowed.
The steps come from the notes themselves, so they are always in sync, and the video ends exactly where it starts.
"""
import argparse, datetime as dt, glob, json, math, os, random, re, subprocess, sys, wave

import numpy as np
from PIL import Image, ImageDraw

from music import art, synth

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, W, H, ZOOM, SR = 30, 360, 640, 3, synth.SR
HZ, HIT, CX = 178, 372, 176              # horizon, where a tile is hit, middle of the road
K = HIT - HZ
LANE, ROAD = 62, 128                     # half distance between lanes, half road width (at the hit line)
FAR = 15.0
COLORS = [("#ff9628", "#3caaff"), ("#ffd23c", "#a05aff"), ("#ff5a78", "#3cdcb4"), ("#a0eb46", "#ff64c8")]
GAPS = {1: .40, 2: .28, 3: .21, 4: .165}      # least seconds between two steps
LEVELS = {1: "EASY", 2: "MEDIUM", 3: "HARD", 4: "INSANE"}
WORDS = ("NICE!", "PERFECT!", "ON FIRE!", "SO CLEAN!", "UNREAL!", "KEEP GOING!")
RECENT = 6                                # a song, and a body part mix, may not come back within this many music videos


def rgb(h):
    return tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def song_of(spec):
    s = spec["song"]
    if isinstance(s, dict):
        return s
    lib = synth.songs()
    if s not in lib:
        raise SystemExit(f"unknown song {s!r}; the library has: {', '.join(lib)}")
    return lib[s]


def recent(skip):
    """The last music scripts, newest first, by "date"."""
    out = []
    for d in ("done", "queue"):
        for p in glob.glob(os.path.join(HERE, "scripts", d, "*.json")):
            with open(p, encoding="utf-8") as f:
                s = json.load(f)
            if s.get("style") == "music" and s.get("id") != skip:
                out.append(s)
    return sorted(out, key=lambda s: s.get("date", ""), reverse=True)


def check(spec, path=None):
    bad = []

    def need(ok, msg):
        if not ok:
            bad.append(msg)
    for f in ("id", "title", "description", "tags", "song", "beat", "zones", "date"):
        need(spec.get(f), f"no \"{f}\"")
    if not bad:
        need(not path or os.path.basename(path) == spec["id"] + ".json", "the file name must equal the id")
        need(re.fullmatch(r"[a-z0-9-]+", spec["id"]), "id: only small letters, digits and -")
        need(re.fullmatch(r"\d{4}-\d\d-\d\d", spec["date"]), "date must look like 2026-12-29")
        need(len(spec["title"]) <= 100, "title over 100 characters")
        need(re.search(r"\bsubscribe\b", spec["description"], re.I), "the description must ask people to subscribe")
        need(spec["beat"] in synth.STYLES, f"beat must be one of {', '.join(synth.STYLES)}")
        need(3 <= len(spec["zones"]) <= 6, "use 3 to 6 zones")
        for i, z in enumerate(spec["zones"], 1):
            need(z.get("world") in art.WORLDS, f"zone {i}: world must be one of {', '.join(art.WORLDS)}")
            need(z.get("part") in art.PARTS, f"zone {i}: part must be one of {', '.join(art.PARTS)}")
            need(z.get("level", 2) in LEVELS, f"zone {i}: level is 1 to 4")
        need(len({z.get("world") for z in spec["zones"]}) == len(spec["zones"]), "every zone needs its own world")
        need(len(spec.get("name", "BODY BEATS")) <= 14, "name: at most 14 letters")
        song = song_of(spec)
        synth.check_song(song)
        need(song.get("year", 9999) <= 1925 and song.get("composer"), "the tune needs a composer and a year up to 1925 (public domain)")
        last = recent(spec["id"])[:RECENT]
        name = lambda s: s["song"] if isinstance(s["song"], str) else s["song"]["title"]
        need(name(spec) not in [name(s) for s in last], f"{name(spec)} was used in the last {RECENT} music videos")
        need([z.get("part") for z in spec["zones"]] not in [[z["part"] for z in s["zones"]] for s in last[:RECENT]], "the same body parts in the same order were used recently")
    if bad:
        raise SystemExit("Script problems:\n  " + "\n  ".join(bad))


def make_plan(spec):
    """Song length, zones and steps."""
    song = song_of(spec)
    bars = len(song["melody"])
    bpm = float(spec.get("bpm", song["bpm"]))
    passes = max(2, round(spec.get("seconds", 42) / (bars * 240 / bpm)))
    frames = round(bars * passes * 240 / bpm * FPS)
    total = frames / FPS
    beats = bars * passes * 4
    beat = total / beats
    end = total - max(4 * beat, 2.6)                       # the result card gets the last bar
    n = len(spec["zones"])
    zones = []
    for i, z in enumerate(spec["zones"]):
        t0 = round(i * (total - 4 * beat) / n / beat / 4) * 4 * beat
        zones.append({**z, "t": t0, "level": z.get("level", min(4, i + 1))})
    # candidates: every note of the melody, then the plain beat where the tune rests
    seen = {}
    for b, d, p in synth.melody(song, passes):
        seen[round(b * 4)] = 0
    for q in range(0, beats * 4, 4):
        seen.setdefault(q, 3)

    def rank(q):
        return seen[q] + (0 if q % 16 == 0 else 1 if q % 8 == 0 else 1.5 if q % 4 == 0 else 2.5 if q % 2 == 0 else 4)
    picked = []
    for i, z in enumerate(zones):
        t1 = zones[i + 1]["t"] if i + 1 < n else end + .01
        rest = z["t"] + (2 * beat if i else 0)             # half a bar to read the new body part
        gap = GAPS[z["level"]]
        for q in sorted((q for q in seen if rest <= q * beat / 4 < t1 - .02), key=lambda q: (rank(q), q)):
            if all(abs(q - o) * beat / 4 >= gap - .005 for o in picked):
                picked.append(q)
    steps, side = [], -1
    for q in sorted(picked):
        t = q * beat / 4
        level = [z["level"] for z in zones if z["t"] <= t + .001][-1]
        both = q % 32 == 0 and level >= 3
        steps.append((t, 0 if both else side))
        if not both:
            side = -side
    return {"song": song, "bpm": 60 / beat, "passes": passes, "frames": frames, "total": total, "beat": beat, "end": end,
            "zones": zones, "steps": steps}


class Game:
    def __init__(self, spec, plan):
        self.spec, self.p = spec, plan
        seed = sum(map(ord, spec["id"]))
        r = random.Random(seed)
        cl, cr = spec.get("colors") or COLORS[seed % len(COLORS)]
        self.cl, self.cr = rgb(cl), rgb(cr)
        # the road moves a whole number of patterns over the video, so the end meets the start
        speed = 3.9 * min(1.25, max(.85, plan["bpm"] / 132))
        self.dist = round(speed * plan["total"] / 8) * 8
        self.speed = self.dist / plan["total"]
        self.worlds = []
        for z in plan["zones"]:
            w = art.world(z["world"])
            w["skyim"] = np.array(art.sky(w, W + 80, HZ, seed + 3))
            w["roadtex"], w["groundtex"] = art.textures(w, seed)
            w["sprites"] = [art.prop(k) for k in w["props"]]
            w["cache"] = {}
            self.worlds.append(w)
        self.bends = [(r.randint(2, 3), r.random() * 6.3, 46), (r.randint(4, 6), r.random() * 6.3, 26)]
        y = np.arange(HZ + 1, H)
        self.z = K / (y - HZ)
        self.rows = y
        self.dots = [(r.random(), r.random(), r.randint(1, 3), r.random()) for _ in range(46)]
        shade = np.ones(H)
        shade[:120] = np.linspace(.28, 1, 120)
        shade[540:] = np.linspace(1, .5, 100)
        self.shade = shade[:, None, None]
        self.logo = art.text(spec.get("name", "BODY BEATS"), art.fit(spec.get("name", "BODY BEATS"), W - 60, 5))

    def bend(self, t):
        return sum(a * math.sin(2 * math.pi * n * t / self.p["total"] + ph) for n, ph, a in self.bends)

    def cx(self, z, b):
        return CX + b * np.maximum(0, 1 - 1 / np.maximum(z, 1)) ** 2

    def scene(self, i, t):
        """Sky, road and props of zone i."""
        w, b = self.worlds[i], self.bend(t)
        img = np.empty((H, W, 3), np.float32)
        off = int(40 - b * .45)
        img[:HZ + 1] = w["skyim"][np.minimum(np.arange(HZ + 1), HZ - 1), off:off + W]
        z = self.z[:, None]
        u = (np.arange(W)[None] - self.cx(z, b)) * z
        v = z + t * self.speed
        vi = (v * 16).astype(int) % 128
        vi = np.broadcast_to(vi, u.shape)
        road = np.abs(u) < ROAD
        ru = np.clip((u + ROAD) / (2 * ROAD) * 64, 0, 63).astype(int)
        gu = (u / 5).astype(int) % 64
        px = np.where(road[..., None], w["roadtex"][vi, ru], w["groundtex"][vi, gu])
        fog = np.clip((z - 4) / 26, 0, .75)[..., None]
        img[HZ + 1:] = px * (1 - fog) + np.array(w["sky"][-1]) * .8 * fog
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        # props stand every 0.8 units, and bounce with the beat
        pulse = max(0, 1 - ((t / self.p["beat"]) % 1) * 3)
        s0, gap = t * self.speed, .8
        many = round(self.dist / gap)
        for j in range(int((s0 + FAR + 4) / gap), int((s0 + .35) / gap), -1):
            q = j * gap - s0
            if q < .42:
                continue
            h = (j % many) * 7919 % 1009
            for side in (-1, 1):
                k = (h * 31 + side * 17) % 97
                if k % 4 == 0:
                    continue
                self.sprite(im, w, k % len(w["sprites"]), self.cx(q, b) + side * (168 + k % 5 * 26) / q,
                            HZ + K / q, 1 / q, .06 * pulse, q)
        return im

    def sprite(self, im, w, k, x, y, s, squash, q):
        sh = max(3, int(56 * 2.1 * s * (1 + squash)))
        sw = max(2, int(40 * 2.1 * s * (1 - squash / 2)))
        fog = min(5, max(0, int((q - 4) / 2)))
        key = (k, sw, sh, fog)
        sp = w["cache"].get(key)
        if sp is None:
            sp = w["sprites"][k].resize((sw, sh), 0)
            if fog:
                a = np.array(sp).astype(float)
                a[..., :3] += (np.array(w["sky"][-1]) * .8 - a[..., :3]) * fog * .12
                sp = Image.fromarray(a.astype(np.uint8))
            w["cache"][key] = sp
        im.paste(sp, (int(x - sw / 2), int(y - sh)), sp)

    def weather(self, d, w, t):
        kind, T = w["fall"], self.p["total"]
        for x, y, n, r in self.dots:
            up = kind in ("bubbles", "embers", "spark")
            yy = (y + (-1 if up else 1) * t / T * round(n * T / 5)) % 1 * (H + 20) - 10
            xx = int((x * W + 9 * math.sin(2 * math.pi * (t / T * round(T / 3) + r))) % W)
            yy = int(yy)
            if kind == "snow":
                d.rectangle([xx, yy, xx + n - 1, yy + n - 1], (255, 255, 255))
            elif kind == "bubbles":
                d.ellipse([xx, yy, xx + n * 2 + 1, yy + n * 2 + 1], outline=(210, 255, 250))
            elif kind == "confetti":
                d.rectangle([xx, yy, xx + 3, yy + (2 if math.sin(t * 9 + r * 9) > 0 else 0)], fill=[(255, 90, 140), (90, 210, 255), (255, 220, 80), (130, 230, 120)][int(r * 4)])
            elif kind == "leaves":
                d.rectangle([xx, yy, xx + 3, yy + 1], fill=[(120, 210, 80), (250, 200, 70)][int(r * 2)])
            else:
                d.rectangle([xx, yy, xx + (n > 2), yy + (n > 2)], fill={"embers": (255, 170, 60), "dust": (255, 236, 190)}.get(kind, (190, 230, 255)))

    def tile(self, d, z, lane, b, white=0.0):
        c = self.cl if lane < 0 else self.cr
        c = tuple(int(v + (255 - v) * white) for v in c)
        edge, top = tuple(v // 5 for v in c), []
        for q in (z + .17, max(.5, z - .17)):
            x = self.cx(q, b) + lane * LANE / q
            top.append((x, HZ + K / q, 47 / q))
        (x1, y1, h1), (x2, y2, h2) = top
        th = 13 / max(.5, z - .17)
        lift = 6 / z
        pts = [(x1 - h1, y1 - lift), (x1 + h1, y1 - lift), (x2 + h2, y2 - lift), (x2 - h2, y2 - lift)]
        dark = tuple(int(v * .58) for v in c)
        d.polygon([(x2 - h2, y2 - lift), (x2 + h2, y2 - lift), (x2 + h2, y2 - lift + th), (x2 - h2, y2 - lift + th)], dark, edge)
        d.polygon(pts, c, edge)
        if z < 7:
            lite = tuple(int(v + (255 - v) * .5) for v in c)
            d.line([(x1 - h1 * .8, y1 - lift + 2), (x1 + h1 * .8, y1 - lift + 2)], lite, max(1, int(2 / z)))
            m, my = (x1 + x2) / 2, (y1 + y2) / 2 - lift
            s = 9 / z
            d.polygon([(m + lane * s * 1.3, my), (m - lane * s, my - s * .7), (m - lane * s, my + s * .7)], dark)

    def frame(self, f):
        p, t = self.p, f / FPS
        zi = max(i for i, z in enumerate(p["zones"]) if z["t"] <= t + 1e-6)
        zone = p["zones"][zi]
        im = self.scene(zi, t)
        # the next world opens like a portal out of the horizon; the last one opens into the first
        nxt = p["zones"][zi + 1]["t"] if zi + 1 < len(p["zones"]) else p["total"]
        open_ = 1 - (nxt - t) / .4
        if open_ > 0:
            mask = Image.new("L", (W, H))
            r = open_ ** 2 * 560
            ImageDraw.Draw(mask).ellipse([CX - r, HZ - r, CX + r, HZ + r], 255)
            im.paste(self.scene((zi + 1) % len(p["zones"]), t), (0, 0), mask)
            ImageDraw.Draw(im).ellipse([CX - r, HZ - r, CX + r, HZ + r], outline=(255, 255, 255), width=5)
        d = ImageDraw.Draw(im)
        self.weather(d, self.worlds[zi], t)
        b = self.bend(t)
        # steps: those already done light up their pad, the others come down the road (also the first ones of the next round)
        last = {-1: 9.0, 1: 9.0}
        for s, lane in p["steps"]:
            if s <= t + 1e-6:
                for k in ((-1, 1) if lane == 0 else (lane,)):
                    last[k] = t - s
        for k, c in ((-1, self.cl), (1, self.cr)):
            a = last[k]
            q1, q2 = 1.2, .84
            pad = [(CX + k * LANE + sx * 47 / q, HZ + K / q) for q, sx in ((q1, -1), (q1, 1), (q2, 1), (q2, -1))]
            d.polygon(pad, fill=(255, 255, 255) if a < .07 else None)
            d.line(pad + pad[:1], fill=c, width=3)
            if a < .35:
                g = a / .35
                rx, ry = 30 + 62 * g, 11 + 24 * g
                x, y = CX + k * LANE, HIT
                d.ellipse([x - rx, y - ry, x + rx, y + ry], outline=tuple(int(v + (255 - v) * (1 - g)) for v in c), width=3 if g < .5 else 1)
                rr = random.Random(int(a * 0) + f - int(round(a * FPS)) + k)
                for _ in range(9):
                    an, sp = rr.uniform(.2, 2.94), rr.uniform(70, 190)
                    x1, y1 = x + math.cos(an) * sp * a * 1.6, y - math.sin(an) * sp * a * 1.5 + 330 * a * a
                    s_ = 3 if g < .5 else 1
                    d.rectangle([x1, y1, x1 + s_, y1 + s_], c if rr.random() < .6 else (255, 255, 255))
        ahead = [(s, l) for s, l in p["steps"]] + [(s + p["total"], l) for s, l in p["steps"][:40]]
        for s, lane in reversed(ahead):
            z = 1 + (s - t) * self.speed
            if t < s and z < FAR:
                for k in ((-1, 1) if lane == 0 else (lane,)):
                    self.tile(d, z, k, b)
        # light at the top and the bottom, so the words are easy to read
        im = Image.fromarray((np.asarray(im) * self.shade).astype(np.uint8))
        d = ImageDraw.Draw(im)
        wrap = t - (p["total"] - .3)                       # the first body part slides back in, ready for the next round
        if wrap >= 0:
            self.body(im, d, {**p["zones"][0], "t": p["total"] - .3}, t, {-1: 9.0, 1: 9.0})
        else:
            self.body(im, d, zone, t, last)
        self.header(im, d, zi, t)
        if t >= p["end"] + .15 and t < p["total"] - .3:
            self.card(im, d, t)
        return im.resize((W * ZOOM, H * ZOOM), 0)

    def put(self, im, pic, x, y):
        im.paste(pic, (int(x - pic.width / 2), int(y)), pic)

    def body(self, im, d, zone, t, last):
        name = zone["part"]
        l, r = last[-1] < .13, last[1] < .13
        pic = art.part(name, l, r, self.cl, self.cr)
        phase = (t / self.p["beat"]) % 1
        bob = 3 * abs(math.sin(math.pi * phase))
        hit = min(last.values())
        sq = .10 * math.sin(min(1, hit / .2) * math.pi) if hit < .2 else 0
        pic = pic.resize((int(pic.width * (1 + sq * .5)), int(pic.height * (1 - sq))), 0)
        since = t - zone["t"]
        slide = 0 if zone["t"] == 0 or since > .3 else (1 - since / .3) ** 2 * 160
        base = 540
        d.ellipse([CX - 92, base - 8, CX + 92, base + 5], fill=(18, 12, 26))
        self.put(im, pic, CX, base - pic.height - bob + slide)
        ln = art.PARTS[name]
        for k, s, c in ((-1, ln[2], self.cl), (1, ln[3], self.cr)):
            self.put(im, art.text(s, 2 if len(s) < 11 else 2, c), CX + k * (LANE + 22), 546)

    def header(self, im, d, zi, t):
        p = self.p
        zone, ln = p["zones"][zi], art.PARTS[p["zones"][zi]["part"]]
        self.put(im, self.logo, W / 2, 26)
        since = t - zone["t"]
        nxt = p["zones"][zi + 1] if zi + 1 < len(p["zones"]) else None
        show = ln[1]
        self.put(im, art.text(show, 2, (255, 240, 130)), W / 2, 78)
        x0, x1, y = 40, W - 40, 107
        d.rectangle([x0 - 2, y - 2, x1 + 2, y + 6], (12, 8, 24))
        d.rectangle([x0, y, x1, y + 4], (70, 56, 90))
        g = min(1, t / p["end"])
        d.rectangle([x0, y, x0 + (x1 - x0) * g, y + 4], self.cl)
        for z in p["zones"][1:]:
            x = x0 + (x1 - x0) * z["t"] / p["end"]
            d.rectangle([x, y - 2, x + 1, y + 6], (255, 255, 255))
        x = x0 + (x1 - x0) * g
        d.rectangle([x - 3, y - 4, x + 3, y + 8], (255, 255, 255), (12, 8, 24))
        self.put(im, art.text(f"{self.worlds[zi]['name']} - {LEVELS[zone['level']]}", 1, (255, 255, 255)), W / 2, 119)
        # counter, and a word every 25 steps
        n = sum(1 for s, _ in p["steps"] if s <= t + 1e-6)
        if n:
            ago = t - p["steps"][n - 1][0]
            self.put(im, art.text(str(n), 4 if ago < .08 else 3, (255, 226, 90)), W / 2, 134)
            if n >= 20 and n - n % 20 and t - p["steps"][n - n % 20 - 1][0] < .8:
                a = t - p["steps"][n - n % 20 - 1][0]
                self.put(im, art.text(WORDS[(n // 20 - 1) % len(WORDS)], 4 if a > .06 else 5, (255, 255, 255)), W / 2, 214 - 20 * a)
        # what is next
        left = nxt["t"] - t if nxt else 9
        if 0 < left < 4 * p["beat"] and nxt["part"] != zone["part"]:
            if int(t / p["beat"] * 2) % 2 == 0 or left < p["beat"]:
                s = "NEXT: " + nxt["part"].upper() + "!"
                self.put(im, art.text(s, art.fit(s, W - 30, 4), (255, 90, 90)), W / 2, 250)
        if (zi and since < 4 * p["beat"]) or (zi == 0 and since < 2.2):
            s = ln[1].replace("USE YOUR ", "").replace("CLAP YOUR ", "").replace("WINK YOUR ", "") if zi else self.spec.get("hook", "CAN YOU KEEP UP?")
            k = art.fit(s, W - 20, 6)
            if since < .1 and zi:
                k += 1
            self.put(im, art.text(s, k, (255, 255, 255)), W / 2, 236)

    def card(self, im, d, t):
        a = min(1, (t - self.p["end"] - .15) / .15)
        n = len(self.p["steps"])
        h = int(66 * a)
        d.rectangle([34, 268 - h, W - 34, 268 + h], (22, 14, 40), (255, 226, 90), 4)
        if a >= 1:
            parts = {z["part"] for z in self.p["zones"]}
            word = art.PARTS[self.p["zones"][0]["part"]][4] if len(parts) == 1 else "MOVES"
            self.put(im, art.text("YOU MADE IT!", 3, (255, 226, 90)), W / 2, 212)
            self.put(im, art.text(f"{n} {word}", 3, (255, 255, 255)), W / 2, 250)
            self.put(im, art.text("HOW MANY DID YOU GET?", 2, self.cr), W / 2, 294)


def write_wav(path, x):
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--check", action="store_true", help="only check the script for mistakes")
    ap.add_argument("--out", default="output")
    ap.add_argument("--stills", help="seconds to save as pictures instead of a video, for example 1,12,30")
    a = ap.parse_args()
    with open(a.script, encoding="utf-8") as f:
        spec = json.load(f)
    check(spec, a.script)
    plan = make_plan(spec)
    print(f"{spec['id']}: {plan['total']:.1f} s, {len(plan['steps'])} steps, {plan['bpm']:.0f} bpm, zones at " +
          ", ".join(f"{z['t']:.1f}" for z in plan["zones"]))
    if a.check:
        return
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, spec["id"])
    if a.stills:
        g = Game(spec, plan)
        for s in a.stills.split(","):
            g.frame(min(plan["frames"] - 1, int(float(s) * FPS))).save(f"{base}-{s}.png")
        return
    total = round(plan["total"] * SR)
    write_wav(base + ".wav", synth.render(plan["song"], spec["beat"], plan["passes"], plan["bpm"], total, plan["steps"]))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * ZOOM}x{H * ZOOM}", "-r", str(FPS), "-i", "-",
                           "-i", base + ".wav", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-t", f"{plan['total']:.4f}", "-movflags", "+faststart", base + ".mp4"], stdin=subprocess.PIPE)
    game = Game(spec, plan)
    for f in range(plan["frames"]):
        ff.stdin.write(game.frame(f).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    os.remove(base + ".wav")
    song = plan["song"]
    meta = {k: spec.get(k) for k in ("id", "title", "description", "tags", "pin_comment")}
    meta.update(series="music", duration_sec=round(plan["total"], 1), steps=len(plan["steps"]),
                music=f"{song['title']} by {song['composer']} ({song['year']}), public domain, played by our own synth ({spec['beat']} beat)")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    print("wrote", base + ".mp4")


if __name__ == "__main__":
    main()
