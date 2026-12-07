"""Render a narrated 3D "blocky town" story Short with Blender.

    python make_short_3d.py scripts/queue/X.json [--out output] [--tts edge|piper]

The script JSON has "style": "blocks", a cast of original blocky characters and scenes:
{
  "id": "...", "title": "... #shorts", "style": "blocks", "setting": "town" | "night",
  "cover": "HOOK TEXT", "description": "...", "tags": [...], "pin_comment": "...",
  "characters": {"mia": {"skin": "#f1c27d", "shirt": "#e63946", "pants": "#1d3557", "hair": "#3b2314", "pos": [-1.5, 0]}},
  "scenes": [{"text": "In this town, nobody ever smiled.", "shot": "wide",
              "actions": [{"who": "mia", "do": "sad"}], "talker": "mia"}]
}
Narration is spoken by the narrator voice; a scene with "voice" uses that voice instead (for a
character's line). Animation is computed frame by frame in blocks/scene3d.py.
"""
import argparse
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import make_short as ms

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24
W, H = 1080, 1920
CAP_Y = 1380


def envelope(wav_path, frames):
    with wave.open(wav_path) as w:
        sr = w.getframerate()
        a = array.array("h", w.readframes(w.getnframes()))
    hop = sr // FPS
    env = []
    for i in range(frames + 2):
        seg = a[i * hop:(i + 1) * hop]
        env.append(math.sqrt(sum(x * x for x in seg) / len(seg)) if seg else 0.0)
    ref = sorted(env)[int(len(env) * 0.95)] or 1.0
    out, prev = [], 0.0
    for e in env:
        v = min(e / ref, 1.0)
        prev = v if v > prev else prev * 0.5 + v * 0.5
        out.append(round(prev, 3))
    return out


def build_ass(spec, scene_words, starts, durations, accent):
    acc = ms.ass_color(accent)
    font = ms.FONT
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},96,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,10,4,5,40,40,0,1
Style: Cover,{font},124,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,14,6,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    cover = (spec.get("cover") or "").upper().replace("{", "").replace("}", "")
    if cover:
        ev.append(r"Dialogue: 5,0:00:00.00,0:00:01.30,Cover,,0,0,0,,{\pos(540,560)\fad(0,250)}" + cover)
    for words, st, d in zip(scene_words, starts, durations):
        chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[.!?,;:]$", w[2]) or sum(len(x[2]) for x in cur) > 13:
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
                    parts.append(r"{\c" + acc + "}" + word + r"{\c&H00FFFFFF&}" if k == wi else word)
                pop = r"{\pos(540," + str(CAP_Y) + r")" + (
                    r"\fscx80\fscy80\t(0,90,\fscx106\fscy106)\t(90,150,\fscx100\fscy100)" if wi == 0 else "") + "}"
                ev.append(f"Dialogue: 3,{ms.ass_time(st + w[0])},{ms.ass_time(st + w_end)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    return head + "\n".join(ev) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=os.path.join(HERE, "output"))
    ap.add_argument("--tts", choices=["edge", "piper"], default="edge")
    ap.add_argument("--res", default=os.environ.get("BLOCKS_RES", "720x1280"))
    ap.add_argument("--samples", type=int, default=int(os.environ.get("BLOCKS_SAMPLES", "8")))
    a = ap.parse_args()

    spec = json.load(open(a.script, encoding="utf-8"))
    accent = spec.get("accent", "#ffd60a")
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="blocks_")
    GAP = 0.15

    durations, scene_words, wavs = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        wp = os.path.join(tmp, f"v{i}.wav")
        vs = dict(spec, voice=sc.get("voice", spec.get("voice", "en-US-AndrewNeural")))
        d, words = ms.tts(sc["text"], vs, wp, a.tts)
        durations.append(d + GAP); scene_words.append(words); wavs.append(wp)
        print(f"scene {i + 1}: {d:.1f}s  shot={sc.get('shot', 'wide')}")
    # snap scene boundaries to whole video frames so picture cuts and audio stay in sync
    bounds = [0]
    for d in durations:
        bounds.append(bounds[-1] + d)
    fb = [round(b * FPS) for b in bounds]
    starts = [f / FPS for f in fb[:-1]]
    durations = [(fb[i + 1] - fb[i]) / FPS for i in range(len(durations))]
    total = fb[-1] / FPS

    with open(os.path.join(tmp, "a.txt"), "w") as f:
        for i, (wp, d) in enumerate(zip(wavs, durations)):
            pad = os.path.join(tmp, f"p{i}.wav")      # each scene's audio padded to its exact frame span
            ms.run(["ffmpeg", "-y", "-i", wp, "-af", f"apad=whole_dur={d:.4f}", "-t", f"{d:.4f}",
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", pad])
            f.write(f"file 'p{i}.wav'\n")
    ms.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "a.txt", "-c:a", "pcm_s16le", "voice_raw.wav"], cwd=tmp)
    ms.voice_norm(os.path.join(tmp, "voice_raw.wav"), os.path.join(tmp, "voice.wav"))

    rx, ry = (int(v) for v in a.res.split("x"))
    plan = {"fps": FPS, "res": [rx, ry], "samples": a.samples, "setting": spec.get("setting", "town"),
            "characters": spec["characters"],
            "scenes": [dict(sc, start=fb[i], end=fb[i + 1]) for i, sc in enumerate(spec["scenes"])],
            "env": envelope(os.path.join(tmp, "voice.wav"), fb[-1])}
    if "only_frame" in spec:
        plan["only_frame"] = spec["only_frame"]
    json.dump(plan, open(os.path.join(tmp, "plan.json"), "w"))
    frames = os.path.join(tmp, "frames")
    os.makedirs(frames)
    bpy_py = os.environ.get("BPY_PYTHON", sys.executable)
    print(f"rendering {fb[-1]} frames in Blender ({rx}x{ry}, {a.samples} samples)...", flush=True)
    r = subprocess.run([bpy_py, os.path.join(HERE, "blocks", "scene3d.py"), "plan.json", frames], cwd=tmp,
                       env=dict(os.environ, EGL_PLATFORM="surfaceless"))
    if r.returncode != 0:
        raise SystemExit("Blender render failed")
    if "only_frame" in spec:
        for fn in os.listdir(frames):
            shutil.copy(os.path.join(frames, fn), os.path.join(a.out, f"{spec['id']}_{fn}"))
        return

    open(os.path.join(tmp, "caps.ass"), "w", encoding="utf-8").write(
        build_ass(spec, scene_words, starts, durations, accent))
    # whoosh only where the camera actually cuts to a different shot
    cut_starts = [0.0] + [starts[i] for i in range(1, len(starts))
                          if spec["scenes"][i].get("shot", "wide") != spec["scenes"][i - 1].get("shot", "wide")]
    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.6", "-af",
            "bandpass=f=1800:width_type=o:w=1.2,afade=t=in:d=0.12,afade=t=out:st=0.15:d=0.2,volume=0.25",
            "-ar", "48000", "-ac", "1", os.path.join(tmp, "whoosh.wav")])
    n = len(cut_starts) - 1
    afil = "[1:a]anull[vo]"
    if n >= 1:
        parts = [f"[2:a]asplit={n}" + "".join(f"[s{k}]" for k in range(n))] if n > 1 else []
        labs = []
        for k, s in enumerate(cut_starts[1:]):
            src = f"[s{k}]" if n > 1 else "[2:a]"
            parts.append(f"{src}adelay={max(0, int((s - 0.12) * 1000))}:all=1[w{k}]")
            labs.append(f"[w{k}]")
        afil = ";".join(parts) + f";[1:a]{''.join(labs)}amix=inputs={n + 1}:duration=first:normalize=0[vo]"
    out = os.path.abspath(os.path.join(a.out, f"{spec['id']}.mp4"))
    vf = (f"[0:v]scale={W}:{H}:flags=lanczos,eq=saturation=1.08,ass=caps.ass,"
          f"drawbox=x=0:y=ih-10:w=iw*t/{total:.3f}:h=10:color={accent}:t=fill[v]")
    ms.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", "frames/f_%04d.jpg", "-i", "voice.wav",
            "-i", "whoosh.wav", "-filter_complex", vf + ";" + afil,
            "-map", "[v]", "-map", "[vo]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", f"{total:.3f}", "-movflags", "+faststart", out], cwd=tmp)

    meta = {"title": spec.get("title"), "description": spec.get("description", ""), "tags": spec.get("tags"),
            "pin_comment": spec.get("pin_comment"), "sources": spec.get("sources"),
            "duration_sec": round(total, 1)}
    json.dump(meta, open(os.path.join(a.out, f"{spec['id']}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"done: {out} ({total:.1f}s)")


if __name__ == "__main__":
    main()
