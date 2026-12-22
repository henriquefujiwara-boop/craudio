"""Kokoro voices (free, Apache 2.0, run offline on the CPU). Used when a voice name looks like "am_puck".

Good ones: af_heart, af_bella (women, the most natural), am_michael, am_puck, am_fenrir (men),
bf_emma, bm_george (British). The two model files are downloaded once into ~/.cache/kokoro.
"""
import hashlib, os, re, subprocess, urllib.request, wave

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
         "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
CACHE = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.cache/kokoro"))
_model = None


def is_kokoro(voice):
    return bool(re.fullmatch(r"[ab][fm]_[a-z]+", voice or ""))


def model():
    global _model
    if _model is None:
        from kokoro_onnx import Kokoro
        os.makedirs(CACHE, exist_ok=True)
        for name, sha in FILES.items():
            path = os.path.join(CACHE, name)
            if not os.path.exists(path):
                urllib.request.urlretrieve(BASE + name, path + ".part")
                with open(path + ".part", "rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                        raise SystemExit(f"{name}: wrong checksum")
                os.replace(path + ".part", path)
        _model = Kokoro(*(os.path.join(CACHE, n) for n in FILES))
    return _model


def speak(text, voice, wav_path, speed=1.1):
    """Write a 48 kHz mono wav. Returns (seconds, [[start, end, word], ...]).
    Kokoro gives no word times, so each phrase is spoken on its own (exact start and end)
    and the words inside it share its time by their spoken length."""
    import numpy as np
    k = model()
    parts = [p for p in re.split(r"(?<=[.!?;:])\s+", text.strip()) if p]
    audio, words, t = [], [], 0.0
    for n, part in enumerate(parts):
        a, sr = k.create(part, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
        a = np.asarray(a, dtype=np.float32)
        loud = np.flatnonzero(np.abs(a) > 0.01)
        if len(loud):
            a = a[max(0, loud[0] - sr // 50): loud[-1] + sr // 12]
        toks = part.split()
        weight = [max(2, len(k.tokenizer.phonemize(re.sub(r"[^\w' -]", "", w) or w, "en-us")))
                  + (3 if w[-1] == "," else 0) for w in toks]
        span, at = len(a) / sr - 0.06, t + 0.02
        for w, x in zip(toks, weight):
            d = span * x / sum(weight)
            words.append([at, at + d, w])
            at += d
        gap = np.zeros(int(sr * (0.12 if n < len(parts) - 1 else 0.03)), dtype=np.float32)
        audio += [a, gap]
        t += (len(a) + len(gap)) / sr
    data = np.concatenate(audio)
    raw = wav_path[:-4] + "_k.wav"
    with wave.open(raw, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(data, -1, 1) * 32000).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "afade=t=in:d=0.01",
                    "-ar", "48000", "-ac", "1", wav_path], check=True)
    with wave.open(wav_path) as f:
        return f.getnframes() / f.getframerate(), words
