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
Videos loop: the last scene's text runs into scene 1's text and its picture ends on the first frame ("loop": false turns it off).
Scenes can also carry "tag", "big", "counter", "sfx", "set", "cast", "at", "shake" and "fx": see DAILY_TASK.md.
Narration is spoken by the narrator voice; a scene with "voice" uses that voice instead (for a
character's line). Animation is computed frame by frame in blocks/scene3d.py.
"""
import argparse
import array
import glob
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
import sfx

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


VERBS = set("walk run fly wave point look face shocked jump happy dance sad angry think laugh sit talk panic flex nod shake collapse "
            "pop grow shrink drop float spin tumble smug still".split())
SHOTS = set("wide close two follow high low orbit crash pull".split())
FX = {"explosion", "confetti", "smoke", "hearts"}


def load(path):
    """Read a script. A character with "regular": "dax" gets that regular's fixed look from cast.json."""
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    with open(os.path.join(HERE, "cast.json"), encoding="utf-8") as f:
        regulars = json.load(f)
    for k, c in spec["characters"].items():
        name = c.get("regular")
        if name:
            if name not in regulars:
                raise SystemExit(f"{k}: {name!r} is not a regular in cast.json")
            look = regulars[name]["look"]
            spec["characters"][k] = {**look, **c, **{f: v for f, v in look.items() if f != "size"}}   # only the size may change
    return spec


def used_numbers(skip):
    """What If episode numbers already taken by other scripts."""
    out = {}
    for d in ("done", "queue", "ready"):
        for p in glob.glob(os.path.join(HERE, "scripts", d, "*.json")):
            with open(p, encoding="utf-8") as f:
                s = json.load(f)
            if s.get("whatif") and s.get("id") != skip:
                out[s["whatif"]] = s["id"]
    return out


def check(spec):
    """Catch script mistakes before a long render."""
    src = open(os.path.join(HERE, "blocks", "kinds.py"), encoding="utf-8").read()
    kinds = set(re.findall(r'"(\w+)": ', src[src.index("KINDS = {"):src.index("class Thing")]))
    src = open(os.path.join(HERE, "blocks", "sets.py"), encoding="utf-8").read()
    sets = set(re.findall(r'"(\w+)"', src[src.index("SETS = ["):src.index("]", src.index("SETS = ["))]))
    cast, bad = spec["characters"], []

    def need(ok, msg):
        if not ok:
            bad.append(msg)
    need(len(spec.get("title", "")) <= 100, "title over 100 characters")
    need(spec.get("setting", "town") in sets, f"unknown setting {spec.get('setting')}")
    for k, c in cast.items():
        need(not c.get("kind") or c["kind"] in kinds, f"{k}: unknown kind {c.get('kind')}")
        need(c.get("outfit", "tee") in ("hoodie", "jacket", "tee", "shirt"), f"{k}: unknown outfit {c.get('outfit')}")
        need(c.get("hair_style", "short") in ("short", "spiky", "curly", "long", "ponytail"), f"{k}: unknown hair_style {c.get('hair_style')}")
    for i, sc in enumerate(spec["scenes"], 1):
        kind, _, who = sc.get("shot", "wide").partition(":")
        names = [w for w in who.split(",") if w] + [a["who"] for a in sc.get("actions", [])] + list(sc.get("cast", [])) + list(sc.get("at", {}))
        names += [sc["talker"]] if sc.get("talker") else []
        need(sc.get("text"), f"scene {i}: no text")
        need(kind in SHOTS, f"scene {i}: unknown shot {kind}")
        need(sc.get("set", "town") in sets, f"scene {i}: unknown set {sc.get('set')}")
        need(sc.get("fx") in FX | {None}, f"scene {i}: unknown fx {sc.get('fx')}")
        need(sc.get("sfx") in set(sfx.SFX) | {None}, f"scene {i}: unknown sfx {sc.get('sfx')}")
        for a in sc.get("actions", []):
            verb, _, arg = a["do"].partition(":")
            need(verb in VERBS, f"scene {i}: unknown action {a['do']}")
            need(verb not in ("walk", "run", "fly") or a.get("to"), f"scene {i}: {verb} needs \"to\"")
            if verb in ("point", "look", "face"):
                names.append(arg)
        for n in names:
            need(n in cast, f"scene {i}: {n!r} is not a character")
            need(n not in cast or not sc.get("cast") or n in sc["cast"], f"scene {i}: {n!r} is not in this scene's cast")
    regs = [c["regular"] for c in cast.values() if c.get("regular")]
    need(len(regs) == len(set(regs)), "a regular appears twice in the cast")
    for sc in spec["scenes"]:
        need(cast.get(sc.get("talker"), {}).get("regular") != "gary", "gary never speaks")
    n = spec.get("whatif")
    if n is not None:
        used = used_numbers(spec.get("id"))
        need(isinstance(n, int) and n > 0, "whatif must be the episode number")
        need(n not in used, f"What If #{n} is already {used.get(n)}; the next free number is {max(used, default=5) + 1}")
        need(spec.get("title", "").lower().startswith("what if"), "a What If episode's title starts with \"What If\"")
    if spec.get("loop", True):
        one, end = spec["scenes"][0], spec["scenes"][-1]
        need(len(spec["scenes"]) > 2, "a loop needs at least 3 scenes")
        need(not re.search(r"[.!?;:]\W*$", end.get("text", "")), "last scene: its text must be the unfinished start of a sentence that scene 1's text completes, with no . ! ? at the end")
        need(one.get("voice") == end.get("voice"), "the last scene and scene 1 need the same voice (one sentence runs across the loop)")
        for f in ("fx", "sfx", "tag", "big", "counter", "shake"):
            need(not end.get(f), f"last scene: no \"{f}\", it would jump when the video starts over")
        need(not one.get("fx"), "scene 1: no \"fx\", it would jump when the video starts over")
        for n, sc, no in ((1, one, ("pop", "drop")), (len(spec["scenes"]), end, ("walk", "run", "fly", "drop", "collapse"))):
            for a in sc.get("actions", []):
                need(a["do"].split(":")[0] not in no, f"scene {n}: \"{a['do']}\" does not work where the video loops")
    if bad:
        raise SystemExit("Script problems:\n  " + "\n  ".join(bad))


def close_loop(spec):
    """The last scene takes over scene 1's place, cast, positions and camera shot. Blender then eases it into the first frame."""
    one, end = spec["scenes"][0], spec["scenes"][-1]
    cast = one.get("cast") or list(spec["characters"])
    at = {k: one.get("at", {}).get(k) or spec["characters"][k].get("pos", [0, 0]) for k in cast}
    end = dict(end, cast=cast, at=at, shot=one.get("shot", "wide"), set=one.get("set", spec.get("setting", "town")))
    return dict(spec, scenes=spec["scenes"][:-1] + [end])


def whatif_badge(spec, starts, total):
    """Small "WHAT IF #7" label for the whole video. During the punchline it asks for the next idea, then changes back for the loop."""
    ask = len(starts) - 2
    a, b = starts[ask], starts[ask + 1]
    line = lambda s, e, t: f"Dialogue: 4,{ms.ass_time(s)},{ms.ass_time(e)},Tag,,0,0,0,," + r"{\an7\pos(60,215)}" + f" {t} "
    name = f"WHAT IF #{spec['whatif']}"
    return [line(0, a, name), line(a, b, "COMMENT YOUR WHAT IF"), line(b, total, name)]


def overlays(sc, st, d, accent, tag_y=215):
    """Small label, huge words and counting numbers at the top of the picture."""
    clean = lambda x: re.sub(r"[{}\\]", "", str(x))
    line = lambda a, b, style, tags, txt: f"Dialogue: 4,{ms.ass_time(a)},{ms.ass_time(b)},{style},,0,0,0,,{{{tags}}}{txt}"
    ev, end = [], st + d
    if sc.get("tag"):
        ev.append(line(st, end, "Tag", rf"\an7\pos(60,{tag_y})", " " + clean(sc["tag"]).upper() + " "))
    if sc.get("big"):
        ev.append(line(st, end, "Big", r"\pos(540,400)\fscx20\fscy20\t(0,130,\fscx112\fscy112)\t(130,210,\fscx100\fscy100)", clean(sc["big"]).upper()))
    n = sc.get("counter")
    if n:
        lo, hi, run = float(n.get("from", 0)), float(n["to"]), min(1.3, d * 0.7)
        steps = max(1, int(run * FPS / 2))
        for k in range(steps + 1):
            x = k / steps
            v = lo + (hi - lo) * x * x * (3 - 2 * x)
            txt = f"{v:,.0f}" if hi.is_integer() else f"{v:,.1f}"
            size = max(70, min(150, int(1700 / max(1, len(f"{hi:,.0f}" + str(n.get("prefix", "")) + str(n.get("suffix", "")))))))
            ev.append(line(st + run * x, st + run * (x + 1 / steps) if k < steps else end, "Big",
                           rf"\pos(540,390)\fs{size}\c" + ms.ass_color(accent), clean(n.get("prefix", "")) + txt + clean(n.get("suffix", ""))))
        if n.get("label"):
            ev.append(line(st, end, "Big", r"\pos(540,500)\fs62", clean(n["label"]).upper()))
    return ev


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
Style: Big,{font},150,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,13,5,5,40,40,0,1
Style: Tag,{font},40,&H00101010,&H00101010,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,1,0,3,12,0,7,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    cover = (spec.get("cover") or "").upper().replace("{", "").replace("}", "")
    if cover:
        ev.append(r"Dialogue: 5,0:00:00.00,0:00:01.30,Cover,,0,0,0,,{\pos(540,560)\fad(0,250)}" + cover)
        if spec.get("loop", True):      # the hook fades in as the video runs back into its first frame
            end = starts[-1] + durations[-1]
            ev.append(f"Dialogue: 5,{ms.ass_time(end - 0.4)},{ms.ass_time(end + 1)},Cover,,0,0,0,," + r"{\pos(540,560)\fad(330,0)}" + cover)
    for sc, st, d in zip(spec["scenes"], starts, durations):
        ev += overlays(sc, st, d, accent, 290 if spec.get("whatif") else 215)
    if spec.get("whatif"):
        ev += whatif_badge(spec, starts, starts[-1] + durations[-1])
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


def add_sfx(spec, starts, path):
    import numpy as np
    with wave.open(path) as w:
        mix = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    for sc, st in zip(spec["scenes"], starts):
        kind = sc.get("sfx") or ("boom" if sc.get("fx") == "explosion" else None)
        if kind:
            n = int((st + sc.get("sfx_at", 0)) * sfx.SR)
            x = sfx.sfx(kind)[: max(0, mix.size - n)] * 0.6
            mix[n:n + x.size] += x.astype(np.float32)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sfx.SR)
        w.writeframes((np.clip(mix, -0.98, 0.98) * 32767).astype("<i2").tobytes())


def prep(spec, work, a):
    """Voice, timings, captions and the Blender plan, all written into the work dir."""
    check(spec)
    loop = spec.get("loop", True)
    if loop:
        spec = close_loop(spec)
    accent = spec.get("accent", "#ffd60a")
    GAP = 0.15 if spec.get("series") != "brainrot" else 0.08
    durations, scene_words, wavs = [], [], []
    for i, sc in enumerate(spec["scenes"]):
        wp = os.path.join(work, f"v{i}.wav")
        vs = dict(spec, voice=sc.get("voice", spec.get("voice", "am_michael")), speed=sc.get("speed", spec.get("speed", 1.1)))
        d, words = ms.tts(sc["text"], vs, wp, a.tts)
        durations.append(d + GAP + sc.get("hold", 0)); scene_words.append(words); wavs.append(wp)
        print(f"scene {i + 1}: {d:.1f}s  shot={sc.get('shot', 'wide')}")
    # snap scene boundaries to whole video frames so picture cuts and audio stay in sync
    bounds = [0]
    for d in durations:
        bounds.append(bounds[-1] + d)
    fb = [round(b * FPS) for b in bounds]
    starts = [f / FPS for f in fb[:-1]]
    durations = [(fb[i + 1] - fb[i]) / FPS for i in range(len(durations))]
    total = fb[-1] / FPS

    with open(os.path.join(work, "a.txt"), "w") as f:
        for i, (wp, d) in enumerate(zip(wavs, durations)):
            pad = os.path.join(work, f"p{i}.wav")      # each scene's audio padded to its exact frame span
            ms.run(["ffmpeg", "-y", "-i", wp, "-af", f"apad=whole_dur={d:.4f}", "-t", f"{d:.4f}",
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", pad])
            f.write(f"file 'p{i}.wav'\n")
    ms.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "a.txt", "-c:a", "pcm_s16le", "voice_raw.wav"], cwd=work)
    ms.voice_norm(os.path.join(work, "voice_raw.wav"), os.path.join(work, "voice.wav"))

    rx, ry = (int(v) for v in a.res.split("x"))
    plan = {"fps": FPS, "res": [rx, ry], "samples": a.samples, "setting": spec.get("setting", "town"),
            "characters": spec["characters"], "loop": loop,
            "stills": spec.get("stills"), "scenes": [dict(sc, start=fb[i], end=fb[i + 1]) for i, sc in enumerate(spec["scenes"])],
            "env": envelope(os.path.join(work, "voice.wav"), fb[-1])}
    add_sfx(spec, starts, os.path.join(work, "voice.wav"))      # after the envelope, so mouths ignore the effects
    if "only_frame" in spec:
        plan["only_frame"] = spec["only_frame"]
    json.dump(plan, open(os.path.join(work, "plan.json"), "w"))
    open(os.path.join(work, "caps.ass"), "w", encoding="utf-8").write(
        build_ass(spec, scene_words, starts, durations, accent))
    # whoosh only where the camera actually cuts to a different shot
    cut_starts = [starts[i] for i in range(1, len(starts))
                  if spec["scenes"][i].get("shot", "wide") != spec["scenes"][i - 1].get("shot", "wide")]
    ms.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.35:c=pink:a=0.6", "-af",
            "bandpass=f=1800:width_type=o:w=1.2,afade=t=in:d=0.12,afade=t=out:st=0.15:d=0.2,volume=0.25",
            "-ar", "48000", "-ac", "1", os.path.join(work, "whoosh.wav")])
    meta = {"title": spec.get("title"), "description": spec.get("description", ""), "tags": spec.get("tags"),
            "pin_comment": spec.get("pin_comment"), "series": spec.get("series", "story"), "whatif": spec.get("whatif"), "sources": spec.get("sources"),
            "duration_sec": round(total, 1)}
    json.dump({"id": spec["id"], "accent": accent, "total": total, "frames": fb[-1], "cuts": cut_starts,
               "meta": meta}, open(os.path.join(work, "job.json"), "w"), indent=1)
    print(f"prepared {spec['id']}: {fb[-1]} frames ({total:.1f}s)")


def frames(work, chunk="1/1"):
    """Render one chunk (k/n) of the frames with Blender into work/frames."""
    k, n = (int(v) for v in chunk.split("/"))
    plan = json.load(open(os.path.join(work, "plan.json")))
    total = plan["scenes"][-1]["end"]
    size = -(-total // n)
    plan["frames"] = [(k - 1) * size, min(total, k * size)]
    pf = os.path.join(work, f"plan_{k}.json")
    json.dump(plan, open(pf, "w"))
    out = os.path.join(work, "frames")
    os.makedirs(out, exist_ok=True)
    bpy_py = os.environ.get("BPY_PYTHON", sys.executable)
    print(f"rendering frames {plan['frames'][0]}..{plan['frames'][1] - 1} of {total}", flush=True)
    r = subprocess.run([bpy_py, os.path.join(HERE, "blocks", "scene3d.py"), pf, out], cwd=work,
                       env=dict(os.environ, EGL_PLATFORM="surfaceless"))
    if r.returncode != 0:
        raise SystemExit("Blender render failed")


def assemble(work, out_dir):
    job = json.load(open(os.path.join(work, "job.json")))
    total, cuts = job["total"], job["cuts"]
    have = len([f for f in os.listdir(os.path.join(work, "frames")) if f.startswith("f_")])
    if have < job["frames"]:
        raise SystemExit(f"missing frames: {have} of {job['frames']}")
    n = len(cuts)
    afil = "[1:a]anull[vo]"
    if n >= 1:
        parts = [f"[2:a]asplit={n}" + "".join(f"[s{k}]" for k in range(n))] if n > 1 else []
        labs = []
        for k, s in enumerate(cuts):
            src = f"[s{k}]" if n > 1 else "[2:a]"
            parts.append(f"{src}adelay={max(0, int((s - 0.12) * 1000))}:all=1[w{k}]")
            labs.append(f"[w{k}]")
        afil = ";".join(parts) + f";[1:a]{''.join(labs)}amix=inputs={n + 1}:duration=first:normalize=0[vo]"
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.abspath(os.path.join(out_dir, f"{job['id']}.mp4"))
    vf = (f"[0:v]scale={W}:{H}:flags=lanczos,eq=saturation=1.08,ass=caps.ass[v]")      # no progress bar: it would give the loop away
    ms.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", "frames/f_%04d.jpg", "-i", "voice.wav",
            "-i", "whoosh.wav", "-filter_complex", vf + ";" + afil,
            "-map", "[v]", "-map", "[vo]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", f"{total:.3f}", "-movflags", "+faststart", out], cwd=work)
    json.dump(job["meta"], open(os.path.join(out_dir, f"{job['id']}.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print(f"done: {out} ({total:.1f}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", nargs="?", help="script JSON (needed for prep / all)")
    ap.add_argument("--check", action="store_true", help="only check the script for mistakes")
    ap.add_argument("--stage", choices=["all", "prep", "frames", "assemble"], default="all")
    ap.add_argument("--work", help="work dir shared by the stages (default: a temp dir)")
    ap.add_argument("--chunk", default="1/1", help="frames stage: render chunk k of n, e.g. 3/10")
    ap.add_argument("--out", default=os.path.join(HERE, "output"))
    ap.add_argument("--tts", choices=["edge", "piper"], default="edge")
    ap.add_argument("--res", default=os.environ.get("BLOCKS_RES", "720x1280"))
    ap.add_argument("--samples", type=int, default=int(os.environ.get("BLOCKS_SAMPLES", "8")))
    a = ap.parse_args()
    if a.check:
        check(load(a.script))
        print("script ok")
        return
    work = os.path.abspath(a.work or tempfile.mkdtemp(prefix="blocks_"))
    os.makedirs(work, exist_ok=True)
    if a.stage in ("all", "prep"):
        prep(load(a.script), work, a)
    if a.stage in ("all", "frames"):
        frames(work, a.chunk)
    if a.stage == "all" and "only_frame" in json.load(open(os.path.join(work, "plan.json"))):
        for fn in os.listdir(os.path.join(work, "frames")):
            shutil.copy(os.path.join(work, "frames", fn), os.path.join(a.out, fn))
        return
    if a.stage in ("all", "assemble"):
        assemble(work, a.out)


if __name__ == "__main__":
    main()
