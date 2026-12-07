#!/usr/bin/env python3
"""Render a Short in the channel's "Nova" style:

  * full-screen real footage: 1 to 3 photos / video clips per scene, fast cuts with a
    zoom punch on every cut and a slow drift in between
  * motion graphics on top: counters, size comparisons, numbered cards, kinetic words
  * Nova, the channel's own character, who hops between corners, reacts (wow / happy /
    thinking / shocked), points at the graphics and talks in sync with the voice
  * big word-synced captions, a whoosh on every scene change, progress bar

Script JSON is the same as make_short.py plus, per scene (all optional):
  "media_queries": ["q1", "q2", "q3"]    extra shots, filled into "media_extra" by fetch_media.py
  "visual": {"type": "count", "value": 650000, "suffix": " YRS", "label": "years frozen"}
            {"type": "compare", "a": {"label": "Earth", "value": 12742},
                                "b": {"label": "Moon", "value": 3474}, "unit": "km"}
            {"type": "list", "n": 3, "label": "Neutron star"}
            {"type": "words", "text": "NOT A METEOR"}
            {"type": "none"}
  "mood": "wow" | "happy" | "think" | "shock"

Usage: python make_short_pip.py scripts/queue/X.json [--out output] [--tts piper]
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw

import make_short as ms

W, H, FPS = ms.W, ms.H, ms.FPS
GAP = 0.18
CAPTION_Y = 1265
GFX_BOX = (40, 230, 1040, 1080)          # where graphics sit (over the footage)
CW, CH = 440, 520                         # character canvas
CHAR_Y = H - CH - 30
WHITE, INK = (255, 255, 255), (22, 22, 30)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def text_c(d, cx, cy, txt, size, fill, stroke=8, stroke_fill=INK):
    f = ms.font(max(10, size))
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), txt, font=f, fill=fill,
           stroke_width=stroke, stroke_fill=stroke_fill)


def fit(d, txt, size, maxw, stroke=8):
    while size > 30:
        bb = d.textbbox((0, 0), txt, font=ms.font(size), stroke_width=stroke)
        if bb[2] - bb[0] <= maxw:
            return size
        size -= 6
    return size


# ---------------------------------------------------------------- footage
def shot_clip(src, d, idx, out, accent):
    """One shot, full screen, with a zoom punch at the cut and a slow drift after it."""
    n = max(2, int(round(d * FPS)))
    zin = idx % 2 == 0
    base = "1.0" if zin else "1.12"
    drift = "+0.0009*(on-6)" if zin else "-0.0006*(on-6)"
    z = f"if(lt(on,6),{base}+0.16-0.026*on,{base}{drift})"
    pan = "+0.6*on" if idx % 3 == 0 else "-0.6*on" if idx % 3 == 1 else ""
    zp = f"zoompan=z='{z}':x='iw/2-(iw/zoom/2){pan}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}"
    enc = ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-pix_fmt", "yuv420p", "-an", out]
    if src and src.lower().endswith(ms.VIDEO_EXT):
        try:
            dur = float(ms.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", src]).decode().strip())
        except Exception:
            dur = 0
        start = max(0.0, min(dur * 0.35, dur - d - 1)) if dur > d + 3 else 0.0
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
              f"setsar=1,{zp},eq=saturation=1.15:contrast=1.05")
        ms.run(["ffmpeg", "-y", "-ss", f"{start:.2f}", "-stream_loop", "-1", "-i", src, "-vf", vf] + enc)
    elif src:
        # wide photo: sharp copy in the middle over a blurred full-screen fill
        fc = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"boxblur=30:3[bgx];[b]scale='if(gt(iw/ih,{W}/{H}),{W},-2)':'if(gt(iw/ih,{W}/{H}),-2,{H})'[fg];"
              f"[bgx][fg]overlay=(W-w)/2:(H-h)/2-110,setsar=1,{zp},eq=saturation=1.15:contrast=1.05")
        ms.run(["ffmpeg", "-y", "-loop", "1", "-i", src, "-filter_complex", fc] + enc)
    else:
        a = ms.hex_rgb(accent)
        c0 = "#%02x%02x%02x" % mix((14, 14, 22), a, 0.35)
        c1 = "#%02x%02x%02x" % mix((14, 14, 22), a, 0.08)
        ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                f"gradients=s={W}x{H}:c0={c0}:c1={c1}:x0=0:y0=0:x1={W}:y1={H}:speed=0.02:rate={FPS}",
                "-vf", "noise=alls=6:allf=t"] + enc)
    return out


def scene_shots(sc):
    out = []
    for m in [sc.get("media")] + list(sc.get("media_extra", [])):
        if not m:
            continue
        p = m if os.path.isabs(m) else os.path.join(ms.HERE, m)
        if os.path.exists(p):
            out.append(p)
    return out


def render_background(spec, durations, accent, tmp):
    files, k = [], 0
    for sc, d in zip(spec["scenes"], durations):
        shots = scene_shots(sc) or [None]
        n = max(1, min(4, round(d / 1.6)))          # a cut about every 1.6 s
        seq = [shots[j % len(shots)] for j in range(n)]
        frames = int(round(d * FPS))
        cuts = [round(frames * j / n) for j in range(n + 1)]
        for j, src in enumerate(seq):
            f = os.path.join(tmp, f"shot{k:03d}.mp4")
            shot_clip(src, (cuts[j + 1] - cuts[j]) / FPS, k, f, accent)
            files.append(os.path.basename(f)); k += 1
    with open(os.path.join(tmp, "bg.txt"), "w") as fh:
        fh.writelines(f"file '{f}'\n" for f in files)
    ms.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "bg.txt", "-c", "copy", "bg.mp4"], cwd=tmp)


# ---------------------------------------------------------------- graphics
def pick_visual(sc):
    v = sc.get("visual")
    if v:
        return v
    st = sc.get("stat") or ""
    m = re.search(r"\d[\d,\.]*", st)
    if m and not re.search(r"\d{3,4}s$", st):
        try:
            return {"type": "count", "value": float(m.group().replace(",", "")),
                    "prefix": st[:m.start()], "suffix": st[m.end():]}
        except ValueError:
            pass
    if st:
        return {"type": "words", "text": st}
    return {"type": "none"}


def card(layer, box, alpha=150, radius=46):
    c = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle(box, radius=radius, fill=(12, 12, 20, alpha))
    layer.alpha_composite(c)


def draw_visual(layer, v, t, d, accent):
    kind = v.get("type", "none")
    if kind == "none":
        return None
    dr = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = GFX_BOX
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if kind == "count":
        p = ease_out(t / min(1.4, d * 0.6))
        s = ease_back(t / 0.35)
        r = int(300 * s)
        if r < 6:
            return None
        card(layer, [cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20], alpha=140, radius=r + 20)
        dr = ImageDraw.Draw(layer)
        dr.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=(255, 255, 255, 70), width=24)
        dr.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p, fill=accent, width=24)
        val = v["value"] * p
        num = f"{val:,.0f}" if abs(v["value"]) >= 10 else f"{val:.1f}".rstrip("0").rstrip(".")
        txt = f"{v.get('prefix', '')}{num}{v.get('suffix', '')}"
        text_c(dr, cx, cy - (24 if v.get("label") else 0), txt, fit(dr, txt, int(140 * s), 2 * r - 70), WHITE)
        if v.get("label"):
            lab = v["label"].upper()
            text_c(dr, cx, cy + 95, lab, fit(dr, lab, 46, max(60, 2 * r - 90), 6), accent, 6)
        return (cx, cy)
    if kind == "compare":
        a, b = v["a"], v["b"]
        big = max(a["value"], b["value"]) or 1
        lo = min(a["value"], b["value"]) or 1
        card(layer, [x0 + 30, y0 + 60, x1 - 30, y1 - 20], alpha=150)
        dr = ImageDraw.Draw(layer)
        base, maxh = y1 - 230, 420
        for k, (item, x, delay) in enumerate(((a, x0 + 280, 0.0), (b, x1 - 280, 0.35))):
            p = ease_back((t - delay) / 0.8)
            h = max(4, maxh * item["value"] / big * max(p, 0))
            col = accent if k == 0 else WHITE
            dr.rounded_rectangle([x - 110, base - h, x + 110, base], radius=26, fill=col)
            if p > 0.05:
                lab = f"{item['value']:,.0f} {v.get('unit', '')}".strip()
                text_c(dr, x, base - h - 46, lab, fit(dr, lab, 48, 330, 6), WHITE, 6)
                nm = item["label"].upper()
                text_c(dr, x, base + 56, nm, fit(dr, nm, 52, 380, 6), col, 6)
        if t > 1.2:
            ratio = big / lo
            rt = (f"{ratio:.1f}x" if ratio < 10 else f"{ratio:,.0f}x") + " BIGGER"
            text_c(dr, cx, base + 145, rt, fit(dr, rt, int(84 * ease_back((t - 1.2) / 0.4)) + 1, 820), accent)
        return (cx, cy)
    if kind == "list":
        p = ease_back(t / 0.45)
        r = int(150 * p)
        if r > 6:
            dr.ellipse([cx - r - 10, cy - 120 - r - 10, cx + r + 10, cy - 120 + r + 10], fill=WHITE)
            dr.ellipse([cx - r, cy - 120 - r, cx + r, cy - 120 + r], fill=accent)
            text_c(dr, cx, cy - 120, f"#{v['n']}", int(150 * p), INK, 0)
        if t > 0.3 and v.get("label"):
            q = ease_out((t - 0.3) / 0.35)
            lab = v["label"].upper()
            text_c(dr, cx + (1 - q) * 500, cy + 130, lab, fit(dr, lab, 100, 940), WHITE, 10)
        return (cx, cy - 120)
    if kind == "words":
        words = v["text"].upper().split()
        lines, cur = [], []
        for w_ in words:
            cur.append(w_)
            if len(" ".join(cur)) > 11:
                lines.append(" ".join(cur)); cur = []
        if cur:
            lines.append(" ".join(cur))
        yb = cy - (len(lines) - 1) * 78
        k = 0
        for li, line in enumerate(lines):
            shown = []
            for w_ in line.split():
                if t >= k * 0.14:
                    shown.append(w_)
                k += 1
            if shown:
                pop = ease_back((t - (k - 1) * 0.14) / 0.25)
                size = fit(dr, line, 140, 980, 12)
                col = accent if li == len(lines) - 1 else WHITE
                text_c(dr, cx, yb + li * 156, " ".join(shown), int(size * (0.85 + 0.15 * pop)), col, 12)
        return (cx, cy)
    return None


# ---------------------------------------------------------------- Nova, the character
def draw_nova(t, amp, mood, blink, look, point, accent, flip):
    """Nova: an original round purple creature with big eyes, eyebrows, pointy ears and a tail."""
    s = 2
    img = Image.new("RGBA", (CW * s, CH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    S = lambda *v: [x * s for x in v]
    body, belly = (126, 92, 255), (196, 180, 255)
    ol = 9 * s
    sq = 1 + 0.05 * math.sin(t * 2 * math.pi * 1.6) + 0.07 * amp   # squash & stretch
    cx, cy = 220, 300
    rw, rh = 150 / sq ** 0.5, 165 * sq
    d.ellipse(S(cx - 120, 488, cx + 120, 512), fill=(0, 0, 0, 90))            # shadow
    tail_end = (cx - 190, cy + 40 + 15 * math.sin(t * 5))
    d.line(S(cx - 120, cy + 110, *tail_end), fill=INK, width=30 * s)
    d.line(S(cx - 120, cy + 110, *tail_end), fill=body, width=18 * s)
    for fx in (cx - 60, cx + 60):                                              # feet
        d.ellipse(S(fx - 45, 455, fx + 45, 500), fill=body, outline=INK, width=ol)
    for side in (-1, 1):                                                       # arms
        sx, sy = cx + side * (rw - 15), cy + 40
        if side == 1 and point > 0:            # point up and out toward the graphic
            ang = math.radians(40 + 8 * math.sin(t * 6))
            L = 80 + 110 * point
        else:
            ang = math.radians(215 if side == -1 else -35) + 0.25 * math.sin(t * 3 + side)
            if side == -1:
                ang -= 0.7 * amp       # waves while talking
            L = 95
        hx, hy = sx + L * math.cos(ang), sy - L * math.sin(ang)
        d.line(S(sx, sy, hx, hy), fill=INK, width=32 * s)
        d.line(S(sx, sy, hx, hy), fill=body, width=20 * s)
        d.ellipse(S(hx - 26, hy - 26, hx + 26, hy + 26), fill=body, outline=INK, width=ol)
    for side in (-1, 1):                                                       # ears
        ex = cx + side * 85
        top = cy - rh - 70 - 12 * amp
        pts = S(ex - 45, cy - rh + 60, ex + side * 15, top, ex + 45, cy - rh + 60)
        d.polygon(pts, fill=body)
        d.line(pts + pts[:2], fill=INK, width=ol, joint="curve")
        d.polygon(S(ex - 22, cy - rh + 60, ex + side * 10, top + 40, ex + 22, cy - rh + 60), fill=accent)
    d.ellipse(S(cx - rw, cy - rh, cx + rw, cy + rh), fill=body, outline=INK, width=ol)
    d.ellipse(S(cx - rw * 0.6, cy + rh * 0.15, cx + rw * 0.6, cy + rh * 0.9), fill=belly)
    ey = cy - rh * 0.28                                                        # eyes
    big = {"wow": 1.2, "shock": 1.3}.get(mood, 1.0)
    for side in (-1, 1):
        ex = cx + side * 55
        er = 40 * big
        if blink:
            d.arc(S(ex - er, ey - 10, ex + er, ey + 25), 200, 340, fill=INK, width=9 * s)
        else:
            d.ellipse(S(ex - er, ey - er * 1.1, ex + er, ey + er * 1.1), fill=WHITE, outline=INK, width=ol)
            px = ex + 13 * look
            pr = 13 if mood == "shock" else 20
            d.ellipse(S(px - pr, ey - pr + 4, px + pr, ey + pr + 4), fill=INK)
            d.ellipse(S(px - 8, ey - 8, px + 2, ey + 2), fill=WHITE)
        lift = {"wow": 26, "shock": 34, "think": 10 * side, "happy": 8}.get(mood, 4) + 10 * amp
        tilt = -12 * side if mood == "think" else 6 * side
        by = ey - er * 1.1 - 22 - lift
        d.line(S(ex - 32, by + tilt, ex + 32, by - tilt), fill=INK, width=12 * s)
    for side in (-1, 1):                                                       # cheeks
        d.ellipse(S(cx + side * 105 - 22, ey + 52, cx + side * 105 + 22, ey + 70), fill=(255, 140, 170, 170))
    my = ey + 85                                                               # mouth
    if mood == "happy" and amp < 0.25:
        d.arc(S(cx - 45, my - 40, cx + 45, my + 25), 20, 160, fill=INK, width=10 * s)
    else:
        mh = 10 + 70 * amp + (25 if mood in ("wow", "shock") else 0)
        mw = 36 if mood == "shock" else 48
        d.rounded_rectangle(S(cx - mw, my - 6, cx + mw, my + mh), radius=int(min(36, mh / 2 + 6)) * s,
                            fill=(90, 20, 50), outline=INK, width=8 * s)
        if mh > 34:
            d.ellipse(S(cx - 24, my + mh - 24, cx + 24, my + mh - 4), fill=(255, 110, 140))
    out = img.resize((CW, CH), Image.LANCZOS)
    return out.transpose(Image.FLIP_LEFT_RIGHT) if flip else out


# ---------------------------------------------------------------- overlay (graphics + Nova)
def render_overlay(spec, durations, env, accent_hex, out):
    accent = ms.hex_rgb(accent_hex)
    n_sc = len(spec["scenes"])
    vis = [pick_visual(sc) for sc in spec["scenes"]]
    moods = [sc.get("mood") or ("shock" if i == 0 else "happy" if i == n_sc - 1 else
                                "wow" if v["type"] in ("count", "compare") else
                                "think" if i % 3 == 2 else "happy")
             for i, (sc, v) in enumerate(zip(spec["scenes"], vis))]
    cover = (spec.get("cover") or "").upper()
    banner = spec.get("banner", spec["title"]).upper()
    head = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head)
    f = ms.font(40)
    bb = hd.textbbox((0, 0), banner, font=f)
    tw = bb[2] - bb[0]
    hd.rounded_rectangle([(W - tw) / 2 - 28, 90, (W + tw) / 2 + 28, 152], radius=31, fill=accent + (255,))
    hd.text(((W - tw) / 2, 121 - (bb[1] + bb[3]) / 2), banner, font=f, fill=INK)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(base)
    for y in range(H):   # darken top and bottom so text always reads over footage
        a = int(150 * max(0, 1 - y / 300) + 210 * max(0, (y - 1050) / (H - 1050)) ** 1.3)
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, min(a, 215)))
    base.alpha_composite(head)

    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "qtrle", out],
                         stdin=subprocess.PIPE)
    rng = random.Random(5)
    next_blink, look, look_t = 1.3, 0, 0.0
    fi, side = 0, 0
    left, right = 20, W - CW - 20
    for i, d in enumerate(durations):
        n = int(round(d * FPS))
        new_side = i % 2
        cover_t = 1.1 if (i == 0 and cover) else 0.0
        for f in range(n):
            t, gt = f / FPS, fi / FPS
            amp = env[min(fi, len(env) - 1)]
            layer = base.copy()
            target = None
            if t >= cover_t:
                target = draw_visual(layer, vis[i], t - cover_t, d - cover_t, accent)
            else:
                dr = ImageDraw.Draw(layer)
                lines = [l.strip() for l in re.findall(r".{1,12}(?:\s|$)", cover + " ") if l.strip()]
                for li, line in enumerate(lines):
                    text_c(dr, W / 2, 640 + (li - (len(lines) - 1) / 2) * 165, line,
                           fit(dr, line, 150, 1000, 14), accent if li == len(lines) - 1 else WHITE, 14)
            # Nova hops to the other corner at each scene change (arc jump over 12 frames)
            hop = ease_out(f / 12) if (i > 0 and new_side != side) else 1.0
            xa = left if side == 0 else right
            xb = left if new_side == 0 else right
            x = xa + (xb - xa) * hop
            y = CHAR_Y - (180 * math.sin(math.pi * hop) if hop < 1 else 0) - 16 * amp
            blink = next_blink <= gt < next_blink + 0.12
            if gt >= next_blink + 0.12:
                next_blink = gt + rng.uniform(2.0, 4.0)
            if gt >= look_t:
                look, look_t = rng.choice([-1, 0, 1]), gt + rng.uniform(0.8, 2.0)
            point = ease_out((t - cover_t - 0.2) / 0.4) if target else 0.0
            flip = new_side == 1
            nova = draw_nova(gt, amp, moods[i], blink, 1 if point else look, point, accent, flip)
            layer.alpha_composite(nova, (int(x), int(y)))
            p.stdin.write(layer.tobytes())
            fi += 1
        side = new_side
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("overlay render failed")


def whoosh(tmp, starts, lead=0.12):
    """Synthesized whoosh at each scene change (made here, so nothing to license)."""
    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.6", "-af",
            "bandpass=f=1800:width_type=o:w=1.2,afade=t=in:d=0.12,afade=t=out:st=0.15:d=0.2,volume=0.35",
            "-ar", "48000", "-ac", "1", os.path.join(tmp, "whoosh.wav")])
    n = len(starts) - 1
    if n < 1:
        return "", []
    parts = [f"[1:a]asplit={n}" + "".join(f"[s{k}]" for k in range(n))] if n > 1 else []
    labels = []
    for k, s in enumerate(starts[1:]):
        src = f"[s{k}]" if n > 1 else "[1:a]"
        parts.append(f"{src}adelay={max(0, int((s - lead) * 1000))}:all=1[w{k}]")
        labels.append(f"[w{k}]")
    return ";".join(parts) + ";", labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=os.path.join(ms.HERE, "output"))
    ap.add_argument("--tts", choices=["edge", "piper"], default="edge")
    a = ap.parse_args()

    spec = json.load(open(a.script, encoding="utf-8"))
    accent = spec.get("accent", "#ffb020")
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="nova_")

    durations, scene_words, wavs = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        wp = os.path.join(tmp, f"v{i}.wav")
        d, words = ms.tts(sc["text"], spec, wp, a.tts)
        durations.append(d + GAP); scene_words.append(words); wavs.append(wp)
        print(f"scene {i + 1}: {d:.1f}s  shots={len(scene_shots(sc))} visual={pick_visual(sc)['type']}")
    starts = [sum(durations[:i]) for i in range(len(durations))]
    total = sum(durations)

    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{GAP}",
            "-c:a", "pcm_s16le", os.path.join(tmp, "gap.wav")])
    with open(os.path.join(tmp, "a.txt"), "w") as f:
        for i in range(len(wavs)):
            f.write(f"file 'v{i}.wav'\nfile 'gap.wav'\n")
    ms.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "a.txt", "-c:a", "pcm_s16le", "voice_raw.wav"], cwd=tmp)
    ms.voice_norm(os.path.join(tmp, "voice_raw.wav"), os.path.join(tmp, "voice.wav"))

    print("cutting footage...")
    render_background(spec, durations, accent, tmp)
    print("drawing graphics and Nova...")
    env = ms.rms_envelope(os.path.join(tmp, "voice.wav"), total)
    render_overlay(spec, durations, env, accent, os.path.join(tmp, "over.mov"))

    ass = ms.build_ass(spec, scene_words, starts, durations, accent)
    ass = ass.replace(r"\pos(540," + str(ms.CAPTION_Y) + ")", r"\pos(540," + str(CAPTION_Y) + ")")
    for layer_no in ("0", "2", "5"):    # header, stat chips, cover: the overlay draws these
        ass = re.sub(rf"^Dialogue: {layer_no},.*\n?", "", ass, flags=re.M)
    ass = re.sub(r"^Style: Cap,[^,]+,\d+,&H[0-9A-F]+,&H[0-9A-F]+,&H[0-9A-F]+",
                 "Style: Cap,Inter Display,100,&H00FFFFFF,&H00FFFFFF,&H00000000", ass, flags=re.M)
    ass = ass.replace(r"{\c&H001F1D1D&}", r"{\c&H00FFFFFF&}")
    open(os.path.join(tmp, "caps.ass"), "w", encoding="utf-8").write(ass)

    wparts, wlabels = whoosh(tmp, starts)
    vchain = (f"[0:v][2:v]overlay=0:0[a1];"
              f"[a1]ass=caps.ass,drawbox=x=0:y=ih-12:w=iw*t/{total:.3f}:h=12:color={accent}:t=fill[v]")
    achain = wparts + f"[3:a]{''.join(wlabels)}amix=inputs={1 + len(wlabels)}:duration=first:normalize=0[a]"
    ms.run(["ffmpeg", "-y", "-i", "bg.mp4", "-i", "whoosh.wav", "-i", "over.mov", "-i", "voice.wav",
            "-filter_complex", vchain + ";" + achain, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "9M", "-bufsize", "18M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-r", str(FPS),
            "-t", f"{total:.3f}", "-movflags", "+faststart",
            os.path.abspath(os.path.join(a.out, f"{spec['id']}.mp4"))], cwd=tmp)

    desc = spec.get("description", "")
    if spec.get("credits"):
        desc += "\n\nFootage & images:\n" + "\n".join(spec["credits"])
    meta = {"title": spec.get("title"), "description": desc, "tags": spec.get("tags"),
            "pin_comment": spec.get("pin_comment"), "sources": spec.get("sources"),
            "duration_sec": round(total, 1)}
    json.dump(meta, open(os.path.join(a.out, f"{spec['id']}.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"done: {spec['id']}.mp4 ({total:.1f}s)")


if __name__ == "__main__":
    main()
