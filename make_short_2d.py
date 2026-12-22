"""Render a flat 2D cartoon "brainrot" Short from a script JSON.

    python make_short_2d.py scripts/queue2d/X.json [--out output] [--still SECONDS] [--check]

See DAILY_BRAINROT.md for the script format. Art lives in flat_art.py, voices in voice_kokoro.py.
"""
import argparse, json, math, os, re, subprocess, sys, tempfile, wave

import numpy as np
import skia

import flat_art as art
import voice_kokoro as vk

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 48000
FACE = skia.Typeface.MakeFromFile(os.path.join(HERE, "fonts", "LilitaOne-Regular.ttf"))
ENTER = ("pop", "drop", "rise", "left", "right", "none")
LOOP = ("bob", "shake", "spin", "wobble", "grow", "shrink", "bounce", "float", "none")
FX = ("explosion", "shards", "confetti", "rain", "smoke", "flash", "speed")
SFX = ("boom", "pop", "fart", "ding", "whoosh", "alarm", "sad", "none")
CAMERA = ("in", "out", "shake", "still")


def check(spec):
    """Catch script mistakes before rendering."""
    bad = []
    for k in ("id", "title", "description", "scenes", "cover"):
        if not spec.get(k):
            bad.append(f"missing {k}")
    if len(spec.get("title", "")) > 100:
        bad.append("title over 100 characters")
    for i, s in enumerate(spec.get("scenes", []), 1):
        def need(val, ok, what):
            if val is not None and val not in ok:
                bad.append(f"scene {i}: unknown {what} {val!r}")
        if not s.get("text"):
            bad.append(f"scene {i}: no text")
        need(s.get("bg"), art.BACKGROUNDS, "bg"); need(s.get("camera"), CAMERA, "camera"); need(s.get("sfx"), SFX, "sfx")
        need(s.get("fx"), FX, "fx")
        for v in (s.get("voice"), spec.get("voice")):
            if v and not vk.is_kokoro(v):
                bad.append(f"scene {i}: voice {v!r} is not a Kokoro voice")
        for a in s.get("actors", []):
            need(a.get("type"), art.PROPS, "actor"); need(a.get("face"), art.FACES, "face")
            need(a.get("enter"), ENTER, "enter"); need(a.get("loop"), LOOP, "loop")
    if bad:
        raise SystemExit("Script problems:\n  " + "\n  ".join(sorted(set(bad))))


# ---------------------------------------------------------------- sound effects (synthesised)
def tone(d):
    return np.arange(int(SR * d)) / SR


def sfx(kind):
    r = np.random.default_rng(1)
    if kind == "boom":
        t = tone(1.3)
        return 0.9 * np.sin(2 * np.pi * (48 * t + 14 * (1 - np.exp(-t * 9)))) * np.exp(-t * 3.2) + 0.25 * lowpass(r.normal(size=t.size), 90) * np.exp(-t * 6)
    if kind == "pop":
        t = tone(0.11); return 0.5 * np.sin(2 * np.pi * (420 * t + 2600 * t * t)) * np.exp(-t * 32)
    if kind == "fart":
        t = tone(0.75); f = 88 - 38 * t / 0.75 + 9 * np.sin(2 * np.pi * 11 * t)
        ph = np.cumsum(f) / SR
        return 0.55 * lowpass(np.sign(np.sin(2 * np.pi * ph)) * (0.75 + 0.25 * r.random(t.size)), 14) * np.minimum(1, (0.75 - t) * 8) * np.minimum(1, t * 60)
    if kind == "ding":
        t = tone(0.9); return 0.32 * (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 5)
    if kind == "alarm":
        t = tone(0.8); return 0.22 * np.sign(np.sin(2 * np.pi * np.where((t * 5).astype(int) % 2, 880, 660) * t)) * np.minimum(1, (0.8 - t) * 20)
    if kind == "sad":
        t = tone(1.2); f = np.select([t < 0.3, t < 0.6, t < 0.9], [233, 220, 208], 196) + 4 * np.sin(2 * np.pi * 6 * t)
        return 0.3 * lowpass(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 18) * np.minimum(1, (1.2 - t) * 4)
    if kind == "whoosh":
        t = tone(0.32); return 0.5 * lowpass(r.normal(size=t.size), 14) * np.sin(np.pi * t / 0.32) ** 2
    return np.zeros(1)


def lowpass(x, n):
    return np.convolve(x, np.ones(n) / n, "same") * math.sqrt(n) * 0.35 if n > 40 else np.convolve(x, np.ones(n) / n, "same")


# ---------------------------------------------------------------- picture
def back_out(x):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x * x


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def text(c, s, x, y, size, col="#ffffff", line=16, spin=0, scale=1.0, max_w=980):
    f = skia.Font(FACE, size)
    w = f.measureText(s)
    if w > max_w:
        f.setSize(size * max_w / w); w = max_w
    c.save(); c.translate(x, y); c.rotate(spin); c.scale(scale, scale)
    b = skia.TextBlob.MakeFromString(s, f)
    if line:
        c.drawTextBlob(b, -w / 2, size * 0.35 + 6, art.stroke(line))
        c.drawTextBlob(b, -w / 2, size * 0.35, art.stroke(line))
    c.drawTextBlob(b, -w / 2, size * 0.35, art.fill(col))
    c.restore()


def draw_actor(c, a, u, t, dur):
    """u: seconds since the scene started, t: seconds since the video started."""
    u -= a.get("delay", 0)
    if u < 0:
        return
    k = u / max(0.1, dur - a.get("delay", 0))
    x, y, s, rot = a.get("x", 50) / 100 * W, a.get("y", 48) / 100 * H, a.get("size", 40) / 100 * W / 200, a.get("tilt", 0)
    if a.get("to"):
        m = ease(k)
        x += (a["to"][0] / 100 * W - x) * m; y += (a["to"][1] / 100 * H - y) * m
    e, en = back_out(u / 0.38), a.get("enter", "pop")
    if en == "pop": s *= max(0.01, e)
    elif en == "drop": y -= (1 - e) * 1300
    elif en == "rise": y += (1 - e) * 1300
    elif en == "left": x -= (1 - e) * 1100
    elif en == "right": x += (1 - e) * 1100
    lp, sx, sy = a.get("loop", "bob"), 1, 1
    if lp == "bob": y += 13 * math.sin(t * 4 + a["_seed"])
    elif lp == "float": y += 34 * math.sin(t * 1.7 + a["_seed"]); rot += 5 * math.sin(t * 1.3)
    elif lp == "shake": x += 9 * math.sin(t * 61); y += 7 * math.sin(t * 47)
    elif lp == "spin": rot += u * 240
    elif lp == "wobble": rot += 11 * math.sin(t * 8)
    elif lp == "grow": s *= 1 + 0.9 * k
    elif lp == "shrink": s *= max(0.15, 1 - 0.8 * k)
    elif lp == "bounce":
        q = abs(math.sin(t * 7)); y -= 95 * q; sy = 0.88 + 0.16 * q; sx = 2 - sy - 0.04
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s * sx * (-1 if a.get("flip") else 1), s * sy)
    art.PROPS[a["type"]](c, a, t)
    c.restore()


def draw_fx(c, kind, u, dur):
    r = np.random.default_rng(3)
    if kind == "explosion":
        q = min(1, u / 0.5)
        c.save(); c.translate(540, 860); c.scale(5.6 * back_out(q) + 0.01, 5.6 * back_out(q) + 0.01); art.fireball(c, {}, u); c.restore()
        c.drawPath(art.oval(540, 860, 250 + 900 * u), art.stroke(26, "#ffffff", max(0, 1 - u / 0.9)))
    elif kind in ("shards", "confetti"):
        cols = ["#dff4ff", "#c3e9fb"] if kind == "shards" else ["#ff5d5d", "#ffd23b", "#4db2ff", "#6fcf4c", "#b06bff"]
        for i in range(44):
            an, sp, sz = r.uniform(0, 6.3), r.uniform(350, 1250), r.uniform(18, 52)
            x, y = 540 + math.cos(an) * sp * u, 800 + math.sin(an) * sp * u + 700 * u * u
            c.save(); c.translate(x, y); c.rotate(r.uniform(0, 360) + u * r.uniform(-400, 400))
            p = art.poly([(-sz, sz * 0.7), (0, -sz), (sz * 0.7, sz)]) if kind == "shards" else art.rrect(-sz / 2, -sz / 4, sz, sz / 2, 3)
            art.shape(c, p, cols[i % len(cols)], 0, 5); c.restore()
    elif kind == "rain":
        for i in range(60):
            x, y = r.uniform(0, 1080), (r.uniform(0, 1920) + u * 1900) % 2000 - 60
            c.drawPath(art.poly([(x, y), (x - 9, y + 56)], False), art.stroke(7, "#d6f0ff", 0.75))
    elif kind == "smoke":
        for i in range(16):
            q = (u * 0.5 + r.random()) % 1
            c.drawPath(art.oval(r.uniform(0, 1080), 1750 - q * 1300, 60 + 130 * q), art.fill("#50546b", 0.5 * (1 - q)))
    elif kind == "speed":
        for i in range(26):
            an = r.uniform(0, 6.3) + int(u * 14) * 0.7
            a, b = 640 + r.uniform(0, 160), 1500
            c.drawPath(art.poly([(540 + math.cos(an) * a, 860 + math.sin(an) * a), (540 + math.cos(an) * b, 860 + math.sin(an) * b)], False), art.stroke(12, "#ffffff", 0.8))
    if kind in ("flash", "explosion") and u < 0.22:
        c.drawRect(skia.Rect.MakeWH(W, H), art.fill("#ffffff", 1 - u / 0.22))


def fmt(v):
    return f"{v:,.0f}" if abs(v) >= 100 or v == int(v) else f"{v:.1f}"


def draw(c, spec, job, t):
    i = max(k for k, s in enumerate(job) if s["start"] <= t + 1e-6)
    s = job[i]; sc = s["scene"]; u, dur = t - s["start"], s["end"] - s["start"]
    amp = s["amp"][min(len(s["amp"]) - 1, int(u * FPS))]
    c.save()
    cam, k = sc.get("camera", "in"), ease(u / dur)
    z = {"in": 1 + 0.11 * k, "out": 1.13 - 0.11 * k}.get(cam, 1.03)
    if u < 0.16: z *= 1 + 0.05 * (1 - u / 0.16)                    # small punch on each cut
    hit = 0.4 if cam == "shake" else 0.0
    if sc.get("fx") == "explosion" or sc.get("sfx") == "boom": hit = max(hit, 1 - u / 0.7)
    c.translate(540 + 30 * hit * math.sin(t * 71), 960 + 30 * hit * math.sin(t * 57)); c.scale(z, z); c.translate(-540, -960)
    art.BACKGROUNDS[sc.get("bg", "sky")](c, t)
    fx = sc.get("fx")
    if fx in ("explosion", "smoke"): draw_fx(c, fx, u, dur)
    for n, a in enumerate(sc.get("actors", [])):
        a["_seed"] = n + i
        a["_talk"] = amp if a.get("talk") else 0
        draw_actor(c, a, u, t, dur)
    if fx and fx not in ("explosion", "smoke"): draw_fx(c, fx, u, dur)
    c.restore()
    if sc.get("tag"):
        f = skia.Font(FACE, 38); w = f.measureText(sc["tag"].upper())
        art.shape(c, art.rrect(50, 190, w + 48, 66, 14), "#ffffff", 0)
        c.drawString(sc["tag"].upper(), 74, 237, f, art.fill(art.INK))
    n = sc.get("counter")
    if n:
        v = n.get("from", 0) + (n["to"] - n.get("from", 0)) * ease(u / min(1.3, dur * 0.7))
        v = round(v) if float(n["to"]).is_integer() else v
        text(c, f"{n.get('prefix', '')}{fmt(v)}{n.get('suffix', '')}", 540, 370, 150, n.get("color", "#ffe14d"), 22)
        if n.get("label"): text(c, n["label"].upper(), 540, 490, 62, "#ffffff", 14)
    if sc.get("big"):
        text(c, sc["big"].upper(), 540, 400, 170, sc.get("big_color", "#ffffff"), 24, 3 * math.sin(t * 5), max(0.01, back_out(u / 0.25)))
    if t < 1.25 and spec.get("cover"):
        lines, cur = [], ""
        for w in spec["cover"].upper().split():
            if len(cur) + len(w) > 13 and cur: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        lines.append(cur)
        for q, ln in enumerate(lines):
            text(c, ln, 540, 330 + q * 158, 160, "#ffe14d" if q % 2 else "#ffffff", 26)
    for g in s["caps"]:                                            # captions, current word in yellow
        if g[0][0] <= u < g[0][3]:
            f = skia.Font(FACE, 92); gap = 22
            ws = [f.measureText(w[2]) for w in g]
            tot = sum(ws) + gap * (len(g) - 1); q = min(1, 960 / tot)
            c.save(); c.translate(540, 1480); pop = 0.86 + 0.14 * back_out((u - g[0][0]) / 0.14); c.scale(q * pop, q * pop)
            x = -tot / 2
            for w, ww in zip(g, ws):
                on = w[0] <= u < w[1] or (w is g[-1] and u >= w[1])
                text(c, w[2], x + ww / 2, 0, 92, "#ffe14d" if on else "#ffffff", 20, 0, 1.07 if on else 1)
                x += ww + gap
            c.restore()


# ---------------------------------------------------------------- build
def groups(words, dur):
    out, cur = [], []
    for w in words:
        cur.append(list(w))
        if len(cur) == 3 or re.search(r"[.!?,;:]$", w[2]) or sum(len(x[2]) for x in cur) > 14:
            out.append(cur); cur = []
    if cur: out.append(cur)
    for n, g in enumerate(out):
        end = out[n + 1][0][0] if n + 1 < len(out) else dur
        for j, w in enumerate(g):
            w[1] = g[j + 1][0] if j + 1 < len(g) else end
        g[0].append(end)
    return out


def prepare(spec, work):
    job, voice, at = [], [], 0
    for i, sc in enumerate(spec["scenes"]):
        p = os.path.join(work, f"v{i}.wav")
        _, words = vk.speak(sc["text"], sc.get("voice") or spec.get("voice", "am_puck"), p, sc.get("speed", spec.get("speed", 1.12)))
        with wave.open(p) as f:
            a = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(np.float32) / 32768
        frames = math.ceil((a.size / SR + sc.get("hold", 0.08)) * FPS)
        a = np.pad(a, (0, max(0, frames * SR // FPS - a.size)))[:frames * SR // FPS]
        hop = SR // FPS
        amp = np.sqrt((a.reshape(-1, hop) ** 2).mean(1)); amp = np.minimum(1, amp / (np.percentile(amp, 92) + 1e-6))
        d = frames / FPS
        job.append({"scene": sc, "start": at / FPS, "end": (at + frames) / FPS, "amp": amp.tolist(), "caps": groups(words, d)})
        voice.append(a); at += frames
    v = np.concatenate(voice)
    v *= 0.11 / (np.sqrt((v[np.abs(v) > 0.01] ** 2).mean()) + 1e-6)
    fx = np.zeros(v.size + SR * 2, dtype=np.float32)

    def add(sound, sec, g=1.0):
        n = max(0, int(sec * SR)); x = sound[: fx.size - n]; fx[n:n + x.size] += (x * g).astype(np.float32)
    for i, s in enumerate(job):
        kind = s["scene"].get("sfx") or ("boom" if s["scene"].get("fx") == "explosion" else None)
        if kind: add(sfx(kind), s["start"] + s["scene"].get("sfx_at", 0), 0.5)
        elif i: add(sfx("whoosh"), s["start"] - 0.12, 0.35)
        for a in s["scene"].get("actors", [])[:4]:
            if a.get("enter", "pop") == "pop": add(sfx("pop"), s["start"] + a.get("delay", 0), 0.3)
    mixed = np.clip(v + fx[: v.size], -1, 1)
    with wave.open(os.path.join(work, "mix.wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mixed * 32000).astype("<i2").tobytes())
    return job, at


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--out", default=os.path.join(HERE, "output"))
    ap.add_argument("--still", type=float, nargs="*"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.script, encoding="utf-8"))
    check(spec)
    if a.check:
        print("script ok"); return
    os.makedirs(a.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        job, frames = prepare(spec, work)
        total = frames / FPS
        print(f"{spec['id']}: {len(job)} scenes, {total:.1f}s", flush=True)
        surf = skia.Surface(W, H); c = surf.getCanvas()
        if a.still is not None:
            for t in a.still or [s["start"] + 0.6 * (s["end"] - s["start"]) for s in job]:
                draw(c, spec, job, min(t, total - 0.01)); surf.makeImageSnapshot().save(os.path.join(a.out, f"{spec['id']}-{t:05.1f}.png"), skia.kPNG)
            return
        out = os.path.join(a.out, spec["id"] + ".mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-i", os.path.join(work, "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for n in range(frames):
            draw(c, spec, job, n / FPS)
            ff.stdin.write(surf.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        ff.stdin.close()
        if ff.wait(): raise SystemExit("ffmpeg failed")
        meta = {k: spec.get(k) for k in ("title", "description", "tags", "pin_comment")}
        json.dump({**meta, "duration_sec": round(total, 1)}, open(os.path.join(a.out, spec["id"] + ".json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("done:", out)


if __name__ == "__main__":
    main()
