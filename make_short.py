#!/usr/bin/env python3
"""Render one vertical YouTube Short (1080x1920) in a clean "explainer" layout:

    small topic header
    rounded panel with a real video clip / photo per scene (or a generated card)
    big bold captions, word-synced, active word highlighted
    an original cartoon presenter ("Pip") who talks in sync with the voice

All free: edge-tts (Microsoft neural voices, needs internet) with Piper (offline) as fallback,
ffmpeg + libass for video, Pillow for the presenter.

Usage:
    python3 make_short.py scripts/my_short.json [--out output/] [--music track.mp3] [--tts piper]

Script JSON (see scripts/ for examples):
{
  "id": "batagaika-crater", "title": "...", "description": "...", "tags": [...],
  "banner": "Gateway to Hell",            # header text
  "voice": "en-US-AndrewNeural",           # edge-tts voice
  "accent": "#ff6b35",
  "scenes": [
    {"text": "Narration.", "stat": "650,000 YRS",
     "media_query": "permafrost cliff",    # used by fetch_media.py
     "media": "media/batagaika-crater/scene0.mp4"}   # filled by fetch_media.py (video or image)
  ],
  "sources": [...], "credits": [...]
}
"""
import argparse
import array
import asyncio
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
PANEL = (60, 210, 1020, 1050)          # x0, y0, x1, y1 of the media panel
PW, PH = PANEL[2] - PANEL[0], PANEL[3] - PANEL[1]
MW, MH = 520, 640                       # presenter canvas
MASCOT_POS = ((W - MW) // 2, H - MH - 10)
CAPTION_Y = 1170
INK = (29, 29, 31)
FONT = "Inter Display"
# Edge voices are 24 kHz MP3: high-quality resample, cut the codec's junk above 11.5 kHz,
# and fade a few ms at each end so scene joins never click.
AUDIO_CLEAN = ("aresample=48000:resampler=soxr:precision=28,lowpass=f=11500:poles=2,"
               "afade=t=in:d=0.012,areverse,afade=t=in:d=0.03,areverse")
VIDEO_EXT = (".mp4", ".webm", ".mov", ".ogv", ".mkv")


def run(cmd, cwd=None, inp=None):
    r = subprocess.run(cmd, capture_output=True, cwd=cwd, input=inp)
    if r.returncode != 0:
        sys.stderr.write(r.stderr.decode(errors="ignore")[-3000:])
        raise SystemExit(f"command failed: {' '.join(map(str, cmd[:6]))} ...")
    return r.stdout


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ass_color(h):
    h = h.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def ass_time(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def wav_duration(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


# ---------------------------------------------------------------- voice
async def _edge(text, voice, rate, mp3):
    import edge_tts
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append([s, s + ch["duration"] / 1e7, ch["text"]])
    return words


def tts(text, spec, wav_path, engine):
    import voice_kokoro
    if voice_kokoro.is_kokoro(spec.get("voice")):
        return voice_kokoro.speak(text, spec["voice"], wav_path, spec.get("speed", 1.1))
    if engine == "edge":
        # The free Edge voice service drops connections now and then: retry with backoff.
        # Never mix voices inside one video: if it keeps failing, the video fails.
        import time
        last = None
        for attempt in range(8):
            try:
                mp3 = wav_path[:-4] + ".mp3"
                words = asyncio.run(_edge(text, spec.get("voice", "en-US-AndrewNeural"),
                                          spec.get("rate", "+5%"), mp3))
                if words and os.path.getsize(mp3) > 1000:
                    run(["ffmpeg", "-y", "-i", mp3, "-af", AUDIO_CLEAN, "-ar", "48000", "-ac", "1", wav_path])
                    d = wav_duration(wav_path)
                    if d >= words[-1][1] - 0.05:   # audio covers the last word: not cut off mid-stream
                        return d, words
                    last = f"truncated audio ({d:.2f}s < {words[-1][1]:.2f}s)"
                else:
                    last = "empty audio"
            except Exception as ex:
                last = type(ex).__name__
            time.sleep(2 + attempt * 3)
        raise SystemExit(f"edge-tts kept failing ({last}); not mixing in another voice")
    model = os.path.join(HERE, "voices", spec.get("piper_voice", "en-us-lessac-medium") + ".onnx")
    raw = wav_path[:-4] + "_raw.wav"
    p = subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", raw, "--length-scale", "0.92"],
                       input=text.encode(), capture_output=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode(errors="ignore")[-2000:])
        raise SystemExit("TTS failed (edge-tts and Piper)")
    run(["ffmpeg", "-y", "-i", raw, "-af", AUDIO_CLEAN, "-ar", "48000", "-ac", "1", wav_path])
    d = wav_duration(wav_path)
    toks = text.split()                       # no word timings from Piper: estimate by length
    wts = [len(t) + 2 for t in toks]
    tot, t, words = sum(wts), 0.05, []
    for tok, wt in zip(toks, wts):
        dd = (d - 0.15) * wt / tot
        words.append([t, t + dd, tok]); t += dd
    return d, words


def voice_norm(src, dst):
    """Two-pass linear loudness normalisation (-14 LUFS, like YouTube): one fixed gain for the
    whole track, so no pumping or warbling, plus a soft limiter for peaks."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af",
                          "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    try:
        m = json.loads(out[out.rindex("{"):out.rindex("}") + 1])
        ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except Exception:
        ln = "volume=0dB"
    run(["ffmpeg", "-y", "-i", src, "-af", f"{ln},alimiter=limit=0.89:level=false,aresample=48000",
         "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", dst])


def rms_envelope(wav_path, total):
    with wave.open(wav_path) as w:
        sr = w.getframerate()
        a = array.array("h", w.readframes(w.getnframes()))
    hop = sr // FPS
    env = []
    for i in range(int(total * FPS) + 2):
        seg = a[i * hop:(i + 1) * hop]
        env.append(math.sqrt(sum(x * x for x in seg) / len(seg)) if seg else 0.0)
    ref = sorted(env)[int(len(env) * 0.95)] or 1.0
    out, prev = [], 0.0
    for e in env:
        v = min(e / ref, 1.0)
        prev = v if v > prev else prev * 0.6 + v * 0.4   # fast attack, soft release
        out.append(prev)
    return out


# ---------------------------------------------------------------- presenter
def draw_pip(t, amp, accent, blink, look):
    """Pip: an original round cartoon presenter with a light-bulb antenna."""
    s = 2  # supersample for smooth edges
    img = Image.new("RGBA", (MW * s, MH * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    S = lambda *v: [x * s for x in v]
    bob = 6 * math.sin(t * 2 * math.pi * 0.9) + 10 * amp
    body = (255, 196, 61)
    lw = 7 * s
    d.ellipse(S(150, 600, 370, 628), fill=(0, 0, 0, 38))                      # shadow
    for fx in (205, 315):                                                       # feet
        d.rounded_rectangle(S(fx - 38, 560, fx + 38, 600), radius=18 * s, fill=INK)
    by = 150 - bob
    # arms (left relaxed, right gestures while talking)
    la = math.radians(200 + 6 * math.sin(t * 2.1))
    ra = math.radians(-40 - 35 * amp - 10 * math.sin(t * 3.3))
    for (cx, cy, ang) in ((128, by + 260, la), (392, by + 260, ra)):
        hx, hy = cx + 110 * math.cos(ang), cy - 110 * math.sin(ang)
        d.line(S(cx, cy, hx, hy), fill=INK, width=14 * s)
        d.ellipse(S(hx - 22, hy - 22, hx + 22, hy + 22), fill=body, outline=INK, width=lw)
    d.rounded_rectangle(S(110, by, 410, by + 420), radius=150 * s, fill=body, outline=INK, width=lw)
    d.rounded_rectangle(S(150, by + 300, 370, by + 400), radius=40 * s, fill=(255, 220, 130))  # belly
    # antenna + bulb in accent color, glows when talking
    d.line(S(260, by, 252, by - 70), fill=INK, width=8 * s)
    glow = tuple(int(c * (0.75 + 0.25 * amp)) for c in hex_rgb(accent))
    d.ellipse(S(222, by - 125, 282, by - 65), fill=glow, outline=INK, width=6 * s)
    # eyes
    ey = by + 150
    for ex in (205, 315):
        if blink:
            d.line(S(ex - 30, ey, ex + 30, ey), fill=INK, width=8 * s)
        else:
            d.ellipse(S(ex - 36, ey - 40, ex + 36, ey + 40), fill="white", outline=INK, width=lw)
            px = ex + 10 * look
            d.ellipse(S(px - 16, ey - 10, px + 16, ey + 22), fill=INK)
            d.ellipse(S(px - 7, ey - 4, px + 2, ey + 5), fill="white")
    for cx in (175, 345):                                                      # cheeks
        d.ellipse(S(cx - 20, ey + 55, cx + 20, ey + 72), fill=(255, 140, 120, 150))
    # mouth opens with the voice
    mh = 8 + 58 * amp
    my = ey + 70
    d.rounded_rectangle(S(228, my, 292, my + mh), radius=int(min(30, mh / 2)) * s,
                        fill=(110, 30, 45), outline=INK, width=6 * s)
    if mh > 30:
        d.ellipse(S(242, my + mh - 18, 278, my + mh - 4), fill=(240, 100, 110))
    return img.resize((MW, MH), Image.LANCZOS)


def render_presenter(env, total, accent, out):
    n = int(total * FPS) + 1
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                          "-s", f"{MW}x{MH}", "-r", str(FPS), "-i", "-", "-c:v", "qtrle", out],
                         stdin=subprocess.PIPE)
    rng = random.Random(3)
    next_blink, look, look_t = 1.5, 0.0, 0.0
    for i in range(n):
        t = i / FPS
        blink = next_blink <= t < next_blink + 0.12
        if t >= next_blink + 0.12:
            next_blink = t + rng.uniform(2.2, 4.5)
        if t >= look_t:
            look, look_t = rng.choice([-1, 0, 0, 1]), t + rng.uniform(1.0, 2.5)
        p.stdin.write(draw_pip(t, env[min(i, len(env) - 1)], accent, blink, look).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("presenter render failed")


# ---------------------------------------------------------------- panels
def font(size):
    for f in ("Inter-Bold.otf", "InterDisplay-Bold.otf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def card_image(sc, accent, path):
    """Fallback visual when no free media was found: a clean card with the stat."""
    a = hex_rgb(accent)
    img = Image.new("RGB", (PW * 2, PH * 2), tuple(int(255 - (255 - c) * 0.18) for c in a))
    d = ImageDraw.Draw(img)
    rng = random.Random(len(sc["text"]))
    for _ in range(18):
        x, y, r = rng.randrange(PW * 2), rng.randrange(PH * 2), rng.randrange(30, 160)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(255 - (255 - c) * 0.32) for c in a))
    img = img.filter(ImageFilter.GaussianBlur(30))
    d = ImageDraw.Draw(img)
    label = sc.get("stat") or ""
    if label:
        f = font(220 if len(label) < 9 else 150)
        bb = d.textbbox((0, 0), label, font=f)
        d.text(((PW * 2 - (bb[2] - bb[0])) / 2, (PH * 2 - (bb[3] - bb[1])) / 2 - bb[1]), label,
               font=f, fill=INK)
    img.save(path)
    return path


def panel_clip(i, d, sc, accent, tmp):
    out = os.path.join(tmp, f"panel{i}.mp4")
    frames = int(d * FPS) + 2
    media = sc.get("media")
    if media and not os.path.isabs(media):
        media = os.path.join(HERE, media)
    if media and not os.path.exists(media):
        print(f"  scene {i + 1}: media missing ({media}), using card")
        media = None
    enc = ["-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-an", "-t", f"{d:.3f}", out]
    if media and media.lower().endswith(VIDEO_EXT):
        start = sc.get("media_start")
        if start is None:   # skip intros/title cards: start about a third of the way in
            try:
                dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", media]).decode().strip())
            except Exception:
                dur = 0
            start = max(0.0, min(dur * 0.35, dur - d - 1)) if dur > d + 3 else 0.0
        vf = (f"scale={PW}:{PH}:force_original_aspect_ratio=increase,crop={PW}:{PH},"
              f"fps={FPS},setsar=1,eq=saturation=1.08")
        run(["ffmpeg", "-y", "-ss", str(start), "-stream_loop", "-1", "-i", media, "-vf", vf] + enc)
    else:
        img = media or card_image(sc, accent, os.path.join(tmp, f"card{i}.png"))
        zin = i % 2 == 0  # alternate zoom in / out so consecutive stills feel different
        z = "min(1.0+0.0011*on,1.3)" if zin else "max(1.3-0.0011*on,1.0)"
        vf = (f"scale={PW * 2}:{PH * 2}:force_original_aspect_ratio=increase,crop={PW * 2}:{PH * 2},"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={PW}x{PH}:fps={FPS}")
        run(["ffmpeg", "-y", "-loop", "1", "-i", img, "-vf", vf] + enc)
    return out


def frame_overlay(path):
    """White page with a rounded window for the panel and a dark outline."""
    s = 2
    img = Image.new("RGBA", (W * s, H * s), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    box = [c * s for c in PANEL]
    d.rounded_rectangle(box, radius=40 * s, fill=(0, 0, 0, 0), outline=INK + (255,), width=6 * s)
    img.resize((W, H), Image.LANCZOS).save(path)
    return path


# ---------------------------------------------------------------- captions
def build_ass(spec, scene_words, starts, durations, accent):
    acc = ass_color(accent)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},92,&H001F1D1D,&H001F1D1D,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,1,0,1,9,0,5,40,40,0,1
Style: Head,{FONT},42,&H00666666,&H00666666,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,6,0,1,0,0,8,60,60,135,1
Style: Cover,{FONT},120,&H00FFFFFF,&H00FFFFFF,&H001F1D1D,&H00000000,-1,0,0,0,100,100,1,0,3,22,0,5,60,60,0,1
Style: Stat,{FONT},64,&H001F1D1D,&H001F1D1D,{acc},&H00000000,-1,0,0,0,100,100,1,0,3,16,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    total = starts[-1] + durations[-1]
    ev = [f"Dialogue: 0,{ass_time(0)},{ass_time(total)},Head,,0,0,0,,{spec.get('banner', spec['title']).upper()}"]
    # First frame = the Short's cover in the feed: big hook text over the panel for the first 1.2s
    cover = (spec.get("cover") or spec.get("banner") or "").upper().replace("{", "").replace("}", "")
    if cover:
        cy = (PANEL[1] + PANEL[3]) // 2
        ev.append(f"Dialogue: 5,{ass_time(0)},{ass_time(1.2)},Cover,,0,0,0,,"
                  + r"{\pos(540," + str(cy) + r")\fad(0,200)}" + cover)
    for sc, words, st, d in zip(spec["scenes"], scene_words, starts, durations):
        if sc.get("stat") and sc.get("media"):   # without media the card already shows the stat
            pop = r"{\pos(" + f"{PANEL[0] + 36},{PANEL[3] - 120}" + r")\fad(150,150)\t(0,160,\fscx108\fscy108)\t(160,300,\fscx100\fscy100)}"
            ev.append(f"Dialogue: 2,{ass_time(st + 0.1)},{ass_time(st + d - 0.05)},Stat,,0,0,0,,{pop} {sc['stat']} ")
        # group words into chunks of <=3 (break after punctuation)
        chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[.!?,;:]$", w[2]) or sum(len(x[2]) for x in cur) > 14:
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
        for ci, ch in enumerate(chunks):
            c_end = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else d
            for wi, w in enumerate(ch):
                w_end = ch[wi + 1][0] if wi + 1 < len(ch) else c_end
                parts = []
                for k, x in enumerate(ch):
                    word = re.sub(r"[{}\\]", "", x[2]).upper()
                    parts.append(r"{\c" + acc + "}" + word + r"{\c&H001F1D1D&}" if k == wi else word)
                pop = r"{\pos(540," + str(CAPTION_Y) + r")" + (r"\fscx88\fscy88\t(0,80,\fscx100\fscy100)" if wi == 0 else "") + "}"
                ev.append(f"Dialogue: 3,{ass_time(st + w[0])},{ass_time(st + w_end)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    return head + "\n".join(ev) + "\n"


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=os.path.join(HERE, "output"))
    ap.add_argument("--music", help="optional royalty-free music (e.g. YouTube Audio Library)")
    ap.add_argument("--tts", choices=["edge", "piper"], default="edge")
    a = ap.parse_args()

    spec = json.load(open(a.script, encoding="utf-8"))
    accent = spec.get("accent", "#ff6b35")
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="short_")
    GAP = 0.18

    durations, scene_words, wavs = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        wp = os.path.join(tmp, f"v{i}.wav")
        d, words = tts(sc["text"], spec, wp, a.tts)
        durations.append(d + GAP); scene_words.append(words); wavs.append(wp)
        print(f"scene {i + 1}: {d:.1f}s  media={sc.get('media') or 'card'}")
    starts = [sum(durations[:i]) for i in range(len(durations))]
    total = sum(durations)

    sil = os.path.join(tmp, "gap.wav")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{GAP}", "-c:a", "pcm_s16le", sil])
    with open(os.path.join(tmp, "a.txt"), "w") as f:
        for i in range(len(wavs)):
            f.write(f"file 'v{i}.wav'\nfile 'gap.wav'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "a.txt", "-c:a", "pcm_s16le", "voice_raw.wav"], cwd=tmp)
    voice_norm(os.path.join(tmp, "voice_raw.wav"), os.path.join(tmp, "voice.wav"))

    with open(os.path.join(tmp, "v.txt"), "w") as f:
        for i, (sc, d) in enumerate(zip(spec["scenes"], durations)):
            f.write(f"file '{os.path.basename(panel_clip(i, d, sc, accent, tmp))}'\n")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "v.txt", "-c", "copy", "panels.mp4"], cwd=tmp)

    print("drawing presenter...")
    env = rms_envelope(os.path.join(tmp, "voice.wav"), total)
    render_presenter(env, total, accent, os.path.join(tmp, "pip.mov"))
    frame_overlay(os.path.join(tmp, "frame.png"))
    open(os.path.join(tmp, "caps.ass"), "w", encoding="utf-8").write(
        build_ass(spec, scene_words, starts, durations, accent))

    out = os.path.abspath(os.path.join(a.out, f"{spec['id']}.mp4"))
    vchain = (f"color=c=white:s={W}x{H}:r={FPS}:d={total:.3f}[bg];"
              f"[bg][0:v]overlay={PANEL[0]}:{PANEL[1]}[a1];"
              f"[a1][1:v]overlay=0:0[a2];"
              f"[a2][2:v]overlay={MASCOT_POS[0]}:{MASCOT_POS[1]}[a3];"
              f"[a3]ass=caps.ass,drawbox=x=0:y=ih-12:w=iw*t/{total:.3f}:h=12:color={accent}:t=fill[v]")
    cmd = ["ffmpeg", "-y", "-i", "panels.mp4", "-loop", "1", "-i", "frame.png", "-i", "pip.mov", "-i", "voice.wav"]
    if a.music:
        cmd += ["-stream_loop", "-1", "-i", os.path.abspath(a.music), "-filter_complex",
                vchain + ";[4:a]volume=0.08[m];[3:a][m]amix=inputs=2:duration=first:normalize=0[a]"]
    else:
        cmd += ["-filter_complex", vchain + ";[3:a]anull[a]"]
    cmd += ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
            "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-r", str(FPS), "-t", f"{total:.3f}", "-movflags", "+faststart", out]
    run(cmd, cwd=tmp)  # cwd=tmp keeps filter paths relative (Windows-safe)

    desc = spec.get("description", "")
    if spec.get("credits"):
        desc += "\n\nFootage & images:\n" + "\n".join(spec["credits"])
    meta = {"title": spec.get("title"), "description": desc, "tags": spec.get("tags"),
            "pin_comment": spec.get("pin_comment"),
            "sources": spec.get("sources"), "duration_sec": round(total, 1)}
    json.dump(meta, open(os.path.join(a.out, f"{spec['id']}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"done: {out} ({total:.1f}s)")
    if total > 60:
        print("WARNING: longer than 60s; trim the script to stay a Short.")


if __name__ == "__main__":
    main()
