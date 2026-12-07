#!/usr/bin/env python3
"""Render a Short in the "Pip" style: full-screen motion graphics hosted by Pip.

    top 60%: an animated stage drawn frame by frame (counters, size comparisons,
             numbered list cards, photo cards, kinetic words), with a whip slide
             between scenes and a whoosh sound
    middle:  big word-synced captions
    bottom:  Pip, the channel's own presenter, talking in sync with the voice

Reuses the voice, captions and Pip from make_short.py. Same script JSON, plus an optional
"visual" per scene:
  {"type": "count",   "value": 650000, "prefix": "", "suffix": " YRS", "label": "years frozen"}
  {"type": "compare", "a": {"label": "Earth", "value": 12742}, "b": {"label": "Moon", "value": 3474}, "unit": "km"}
  {"type": "list",    "n": 3, "label": "Neutron star"}
  {"type": "photo"}                 (uses the scene's "media" image or the first frame of its video)
  {"type": "words",   "text": "NOT A METEOR"}
Without "visual", a scene picks one: a number in "stat" -> count, media -> photo, else words.

Usage: python make_short_pip.py scripts/queue/X.json [--out output] [--tts piper]
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageOps

import make_short as ms

W, H, FPS = ms.W, ms.H, ms.FPS
SW, SH = 1080, 1160            # stage size (top of the frame)
CAPTION_Y = 1215
PIP_SCALE = 1.0
GAP = 0.18
VIDEO_EXT = ms.VIDEO_EXT


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- stage drawing
class Stage:
    def __init__(self, accent, banner):
        self.accent = ms.hex_rgb(accent)
        self.dark = (17, 18, 28)
        self.banner = banner.upper()
        bg = Image.new("RGB", (SW, SH), self.dark)
        d = ImageDraw.Draw(bg)
        tint = mix(self.dark, self.accent, 0.22)
        for y in range(SH):                     # vertical gradient
            d.line([(0, y), (SW, y)], fill=mix(self.dark, tint, y / SH))
        for x in range(30, SW, 60):             # dot grid
            for y in range(30, SH, 60):
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=mix(self.dark, (255, 255, 255), 0.08))
        glow = Image.new("L", (SW, SH), 0)
        ImageDraw.Draw(glow).ellipse([SW * 0.1, SH * 0.2, SW * 0.9, SH * 0.85], fill=90)
        glow = glow.filter(ImageFilter.GaussianBlur(170))
        bg = Image.composite(Image.new("RGB", (SW, SH), mix(self.dark, self.accent, 0.55)), bg, glow)
        hd = ImageDraw.Draw(bg)
        f = ms.font(40)
        bb = hd.textbbox((0, 0), self.banner, font=f)
        tw = bb[2] - bb[0]
        hd.rounded_rectangle([(SW - tw) / 2 - 26, 70, (SW + tw) / 2 + 26, 70 + 64], radius=32, fill=self.accent)
        hd.text(((SW - tw) / 2, 70 + 32 - (bb[1] + bb[3]) / 2), self.banner, font=f, fill=self.dark)
        self.bg = bg

    def text_c(self, d, cx, cy, txt, size, fill, stroke=0):
        f = ms.font(size)
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), txt, font=f, fill=fill,
               stroke_width=stroke, stroke_fill=self.dark)

    def fit_size(self, txt, size, maxw):
        while size > 30:
            bb = ImageDraw.Draw(self.bg).textbbox((0, 0), txt, font=ms.font(size))
            if bb[2] - bb[0] <= maxw:
                return size
            size -= 6
        return size

    # each draw_* gets an RGBA layer and local time t (s) and scene length d
    def draw_count(self, layer, v, t, d):
        dr = ImageDraw.Draw(layer)
        p = ease_out(t / min(1.4, d * 0.6))
        val = v["value"] * p
        num = f"{val:,.0f}" if abs(v["value"]) >= 10 else f"{val:.1f}".rstrip("0").rstrip(".")
        txt = f"{v.get('prefix', '')}{num}{v.get('suffix', '')}"
        cx, cy = SW / 2, SH / 2 + 10
        r = 330
        dr.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=mix(self.dark, (255, 255, 255), 0.12), width=26)
        dr.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * p, fill=self.accent, width=26)
        size = self.fit_size(txt, 150, 2 * r - 80)
        self.text_c(dr, cx, cy - 20, txt, size, (255, 255, 255))
        if v.get("label"):
            self.text_c(dr, cx, cy + 110, v["label"].upper(), self.fit_size(v["label"].upper(), 46, 520), self.accent)

    def draw_compare(self, layer, v, t, d):
        dr = ImageDraw.Draw(layer)
        a, b = v["a"], v["b"]
        big = max(a["value"], b["value"]) or 1
        base = SH * 0.70
        maxh = 470
        for k, (item, x, delay) in enumerate(((a, SW * 0.3, 0.0), (b, SW * 0.7, 0.35))):
            p = ease_back((t - delay) / 0.9)
            h = max(4, maxh * item["value"] / big * p)
            col = self.accent if k == 0 else (255, 255, 255)
            dr.rounded_rectangle([x - 120, base - h, x + 120, base], radius=28, fill=col)
            if p > 0.05:
                lab = f"{item['value']:,.0f} {v.get('unit', '')}".strip()
                self.text_c(dr, x, base - h - 50, lab, self.fit_size(lab, 50, 330), (255, 255, 255))
                self.text_c(dr, x, base + 60, item["label"].upper(), self.fit_size(item["label"].upper(), 56, 380), col)
        lo = min(a["value"], b["value"]) or 1
        if t > 1.3:
            ratio = big / lo
            rt = f"{ratio:.1f}x" if ratio < 10 else f"{ratio:,.0f}x"
            s = ease_back((t - 1.3) / 0.4)
            self.text_c(dr, SW / 2, base + 170, rt, max(10, int(110 * s)), self.accent)

    def draw_list(self, layer, v, t, d):
        dr = ImageDraw.Draw(layer)
        p = ease_back(t / 0.5)
        cx, cy = SW / 2, SH * 0.42
        r = int(170 * p)
        if r > 4:
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=self.accent)
            self.text_c(dr, cx, cy, f"#{v['n']}", max(10, int(170 * p)), self.dark)
        if t > 0.35 and v.get("label"):
            q = ease_out((t - 0.35) / 0.4)
            lab = v["label"].upper()
            self.text_c(dr, cx + (1 - q) * 300, SH * 0.72, lab, self.fit_size(lab, 96, 960), (255, 255, 255), stroke=0)

    def draw_words(self, layer, v, t, d):
        dr = ImageDraw.Draw(layer)
        words = v["text"].upper().split()
        lines, cur = [], []
        for w_ in words:                       # wrap to 2-3 lines
            cur.append(w_)
            if len(" ".join(cur)) > 11:
                lines.append(" ".join(cur)); cur = []
        if cur:
            lines.append(" ".join(cur))
        n = sum(len(l.split()) for l in lines)
        y0 = SH / 2 - (len(lines) - 1) * 75
        k = 0
        for li, line in enumerate(lines):
            size = self.fit_size(line, 140, 960)
            shown = []
            for w_ in line.split():
                if t >= k * 0.16:
                    shown.append(w_)
                k += 1
            if shown:
                col = self.accent if li == len(lines) - 1 else (255, 255, 255)
                self.text_c(dr, SW / 2, y0 + li * 150, " ".join(shown), size, col)

    def draw_photo(self, layer, img, t, d, idx):
        if img is None:
            return
        z = 1.0 + 0.06 * (t / max(d, 0.1))
        cw, ch = 860, 860
        im = ImageOps.fit(img, (int(cw * z), int(ch * z)))
        im = im.crop(((im.width - cw) // 2, (im.height - ch) // 2, (im.width - cw) // 2 + cw, (im.height - ch) // 2 + ch))
        card = Image.new("RGBA", (cw + 36, ch + 36), (255, 255, 255, 255))
        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw, ch], radius=30, fill=255)
        card.paste(im, (18, 18), mask)
        cm = Image.new("L", card.size, 0)
        ImageDraw.Draw(cm).rounded_rectangle([0, 0, card.width, card.height], radius=40, fill=255)
        card.putalpha(cm)
        ang = (-3 if idx % 2 else 3) * (1 - 0.5 * ease_out(t / 1.0))
        card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
        sh.putalpha(card.getchannel("A").point(lambda a: int(a * 0.45)))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        x, y = (SW - card.width) // 2, int(SH * 0.53 - card.height / 2)
        layer.alpha_composite(sh, (x + 10, y + 22))
        layer.alpha_composite(card, (x, y))


def pick_visual(sc):
    v = sc.get("visual")
    if v:
        return v
    st = sc.get("stat") or ""
    m = re.search(r"([\d][\d,\.]*)", st)
    if m and not re.search(r"\d{3,4}s$", st):  # "1960s" reads better as words
        try:
            val = float(m.group(1).replace(",", ""))
            return {"type": "count", "value": val, "prefix": st[:m.start()],
                    "suffix": st[m.end():], "label": ""}
        except ValueError:
            pass
    if sc.get("media"):
        return {"type": "photo"}
    return {"type": "words", "text": st or " ".join(sc["text"].split()[:4])}


def load_media_image(sc):
    media = sc.get("media")
    if not media:
        return None
    if not os.path.isabs(media):
        media = os.path.join(ms.HERE, media)
    if not os.path.exists(media):
        return None
    try:
        if media.lower().endswith(VIDEO_EXT):
            png = media + ".frame.png"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "2", "-i", media, "-frames:v", "1", png], check=True)
            media = png
        return Image.open(media).convert("RGB")
    except Exception:
        return None


def render_stage(spec, durations, accent, out):
    st = Stage(accent, spec.get("banner", spec["title"]))
    cover_t = 1.2 if (spec.get("cover") or spec.get("banner")) else 0.0
    scenes = []
    for sc in spec["scenes"]:
        v = pick_visual(sc)
        img = load_media_image(sc) if v["type"] == "photo" else None
        if v["type"] == "photo" and img is None:
            v = {"type": "words", "text": sc.get("stat") or " ".join(sc["text"].split()[:4])}
        scenes.append((v, img))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{SW}x{SH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    prev = None
    for i, ((v, img), d) in enumerate(zip(scenes, durations)):
        n = int(round(d * FPS))
        for f in range(n):
            t = f / FPS
            layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
            kind = v["type"]
            if i == 0 and t < cover_t:
                kind = "none"
            else:
                t = t - (cover_t if i == 0 else 0.0)
            if kind == "none":
                pass
            elif kind == "photo":
                st.draw_photo(layer, img, t, d, i)
            else:
                getattr(st, f"draw_{kind}")(layer, v, t, d)
            frame = st.bg.copy().convert("RGBA")
            # whip slide: new scene slides in from the right over 8 frames, old one leaves left
            k = ease_out(f / 8) if i > 0 else 1.0
            if k < 1.0 and prev is not None:
                frame.alpha_composite(prev, (int(-SW * k), 0))
            frame.alpha_composite(layer, (int(SW * (1 - k)), 0))
            p.stdin.write(frame.convert("RGB").tobytes())
            if f == n - 1:
                prev = layer
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("stage render failed")


def pip_badge(path, accent):
    """Light round backdrop so Pip's dark outline reads on the dark page."""
    s = 2
    r, cx, cy = 246, ms.MW // 2, 372
    img = Image.new("RGBA", (ms.MW * s, ms.MH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([(cx - r - 12) * s, (cy - r - 12) * s, (cx + r + 12) * s, (cy + r + 12) * s], fill=ms.hex_rgb(accent) + (255,))
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=(246, 243, 236, 255))
    img.resize((ms.MW, ms.MH), Image.LANCZOS).save(path)
    return path


def whoosh(tmp, starts):
    """Short synthesized whoosh at each scene change (no samples, so nothing to license)."""
    wav = os.path.join(tmp, "whoosh.wav")
    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.6", "-af",
            "bandpass=f=1800:width_type=o:w=1.2,afade=t=in:d=0.12,afade=t=out:st=0.15:d=0.2,volume=0.35",
            "-ar", "48000", "-ac", "1", wav])
    n = len(starts) - 1
    parts, labels = ([f"[1:a]asplit={n}" + "".join(f"[s{k}]" for k in range(n))] if n > 1 else []), []
    for k, s in enumerate(starts[1:]):
        ms_ = max(0, int((s - 0.12) * 1000))
        src = f"[s{k}]" if n > 1 else "[1:a]"
        parts.append(f"{src}adelay={ms_}:all=1[w{k}]")
        labels.append(f"[w{k}]")
    return wav, parts, labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=os.path.join(ms.HERE, "output"))
    ap.add_argument("--tts", choices=["edge", "piper"], default="edge")
    a = ap.parse_args()

    spec = json.load(open(a.script, encoding="utf-8"))
    accent = spec.get("accent", "#ffb020")
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="pip_")

    durations, scene_words, wavs = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        wp = os.path.join(tmp, f"v{i}.wav")
        d, words = ms.tts(sc["text"], spec, wp, a.tts)
        durations.append(d + GAP); scene_words.append(words); wavs.append(wp)
        print(f"scene {i + 1}: {d:.1f}s  visual={pick_visual(sc)['type']}")
    starts = [sum(durations[:i]) for i in range(len(durations))]
    total = sum(durations)

    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{GAP}", "-c:a", "pcm_s16le",
            os.path.join(tmp, "gap.wav")])
    with open(os.path.join(tmp, "a.txt"), "w") as f:
        for i in range(len(wavs)):
            f.write(f"file 'v{i}.wav'\nfile 'gap.wav'\n")
    ms.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "a.txt", "-c:a", "pcm_s16le", "voice_raw.wav"], cwd=tmp)
    ms.voice_norm(os.path.join(tmp, "voice_raw.wav"), os.path.join(tmp, "voice.wav"))

    print("drawing stage...")
    render_stage(spec, durations, accent, os.path.join(tmp, "stage.mp4"))
    print("drawing Pip...")
    env = ms.rms_envelope(os.path.join(tmp, "voice.wav"), total)
    ms.render_presenter(env, total, accent, os.path.join(tmp, "pip.mov"))

    # captions: reuse make_short's builder, moved below the stage, white on dark
    ass = ms.build_ass(spec, scene_words, starts, durations, accent)
    ass = ass.replace(r"\pos(540," + str(ms.CAPTION_Y) + ")", r"\pos(540," + str(CAPTION_Y) + ")")
    ass = re.sub(r"^Dialogue: 2,.*\n?", "", ass, flags=re.M)          # stat chips: the stage shows them
    ass = re.sub(r"^Dialogue: 0,.*\n?", "", ass, flags=re.M)          # header: drawn on the stage
    ass = ass.replace("Style: Cap,Inter Display,92,&H001F1D1D,&H001F1D1D,&H00FFFFFF",
                      "Style: Cap,Inter Display,96,&H00FFFFFF,&H00FFFFFF,&H001C1211")
    ass = ass.replace(r"{\c&H001F1D1D&}", r"{\c&H00FFFFFF&}")
    cy = SH // 2
    ass = ass.replace(r"\pos(540," + str((ms.PANEL[1] + ms.PANEL[3]) // 2) + ")", r"\pos(540," + str(cy) + ")")
    open(os.path.join(tmp, "caps.ass"), "w", encoding="utf-8").write(ass)

    pip_badge(os.path.join(tmp, "badge.png"), accent)
    wv, wparts, wlabels = whoosh(tmp, starts)
    bottom = ms.hex_rgb("#11121c")
    out = os.path.abspath(os.path.join(a.out, f"{spec['id']}.mp4"))
    px, py = (W - ms.MW) // 2, H - ms.MH - 10
    vchain = (f"color=c=0x{bottom[0]:02x}{bottom[1]:02x}{bottom[2]:02x}:s={W}x{H}:r={FPS}:d={total:.3f}[bg];"
              f"[bg][0:v]overlay=0:0[a0];[a0][4:v]overlay={px}:{py}[a1];[a1][2:v]overlay={px}:{py}[a2];"
              f"[a2]ass=caps.ass,drawbox=x=0:y=ih-12:w=iw*t/{total:.3f}:h=12:color={accent}:t=fill[v]")
    achain = ";".join(wparts) + ";" if wparts else ""
    achain += f"[0:a]anull[vo];[vo]{''.join(wlabels)}amix=inputs={1 + len(wlabels)}:duration=first:normalize=0[a]"
    cmd = ["ffmpeg", "-y", "-i", "stage.mp4", "-i", "whoosh.wav", "-i", "pip.mov", "-i", "voice.wav", "-i", "badge.png",
           "-filter_complex", vchain + ";" + achain.replace("[0:a]", "[3:a]"),
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
           "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-r", str(FPS), "-t", f"{total:.3f}", "-movflags", "+faststart", out]
    ms.run(cmd, cwd=tmp)

    desc = spec.get("description", "")
    if spec.get("credits"):
        desc += "\n\nImages:\n" + "\n".join(spec["credits"])
    meta = {"title": spec.get("title"), "description": desc, "tags": spec.get("tags"),
            "pin_comment": spec.get("pin_comment"), "sources": spec.get("sources"),
            "duration_sec": round(total, 1)}
    json.dump(meta, open(os.path.join(a.out, f"{spec['id']}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"done: {out} ({total:.1f}s)")


if __name__ == "__main__":
    main()
