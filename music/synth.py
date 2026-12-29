"""Plays the tunes in songs.json with instruments made from scratch: no samples, no recordings, nothing to license.

The tunes are public domain compositions. Every sound here is computed, so the recording is our own.
"""
import json, os, re

import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = ("chip", "house", "phonk", "dnb", "trap")
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def songs():
    with open(os.path.join(HERE, "songs.json"), encoding="utf-8") as f:
        return json.load(f)


def pitch(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not m:
        raise SystemExit(f"bad note {name!r}")
    return NAMES[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def chord(name):
    m = re.fullmatch(r"([A-G])([#b]?)(m?)", name)
    if not m:
        raise SystemExit(f"bad chord {name!r}")
    root = (NAMES[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]]) % 12
    return root, (0, 3 if m[3] else 4, 7)


def check_song(s):
    if len(s["melody"]) != len(s["chords"]):
        raise SystemExit("melody and chords need the same number of bars")
    for i, bar in enumerate(s["melody"], 1):
        beats = 0
        for n in bar.split():
            name, d = n.split(":")
            beats += float(d)
            if name != "r":
                pitch(name)
        if abs(beats - 4) > 1e-6:
            raise SystemExit(f"melody bar {i} has {beats} beats, it needs 4")
    for c in s["chords"]:
        [chord(x) for x in c.split()]


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def lowpass(x, cut, order=2):
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (f / cut) ** (2 * order)), n)


def highpass(x, cut):
    return x - lowpass(x, cut)


def env(n, a=.004, r=.03):
    e = np.ones(n)
    k, q = max(1, min(n // 2, int(a * SR))), max(1, min(n // 2, int(r * SR)))
    e[:k] = np.linspace(0, 1, k)
    e[-q:] *= np.linspace(1, 0, q)
    return e


def wave(f, n, kind, detune=0.0, top=11000, vib=0.0):
    """Band-limited saw, square, pulse or triangle, added up from sines."""
    t = np.arange(n) / SR
    ph = 2 * np.pi * f * (1 + detune) * t
    if vib:
        ph = ph + vib * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t * 4) * f / 60
    out = np.zeros(n)
    for k in range(1, max(2, min(48, int(top / f) + 1))):
        a = {"saw": 1 / k, "square": (k % 2) / k, "tri": (k % 2) * (-1) ** (k // 2) / k ** 2,
             "pulse": np.sin(np.pi * k * .25) / k}[kind]
        if a:
            out += a * np.sin(k * ph)
    return out


def lead(kind, m, d):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = hz(m)
    if kind == "chip":
        return .5 * wave(f, n, "pulse", vib=.35) * env(n) * (.55 + .45 * np.exp(-t * 6))
    if kind == "chip2":
        return .42 * wave(f, n, "square", vib=.35) * env(n) * (.55 + .45 * np.exp(-t * 6))
    if kind == "super":
        x = sum(wave(f, n, "saw", x, 9000) for x in (-.007, -.003, 0, .004, .008)) / 5
        return .62 * x * env(n, .006, .05) * (.6 + .4 * np.exp(-t * 5))
    if kind == "pluck":
        return .75 * (wave(f, n, "saw", 0, 5000) * np.exp(-t * 9) + .5 * wave(f, n, "tri") * np.exp(-t * 4)) * env(n)
    if kind == "cowbell":
        x = wave(f, n, "square", 0, 9000) + .7 * wave(f * 1.482, n, "square", 0, 9000)
        return .42 * np.tanh(1.6 * x) * np.exp(-t * 7) * env(n, .001)
    if kind == "bell":
        return .5 * (np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 7) * np.sin(2 * np.pi * 3.5 * f * t)) * np.exp(-t * 3.2)
                     + .3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6)) * env(n, .002)
    raise KeyError(kind)


def bass(kind, m, d):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = hz(m)
    if kind == "tri":
        return .85 * wave(f, n, "tri") * env(n)
    if kind == "saw":
        return .55 * np.tanh(1.5 * (wave(f, n, "saw", 0, 900) + np.sin(2 * np.pi * f * t))) * env(n)
    if kind == "reese":
        return .5 * (wave(f, n, "saw", -.006, 700) + wave(f, n, "saw", .006, 700) + np.sin(2 * np.pi * f * t)) * env(n)
    if kind == "808":
        g = f * (1 + .8 * np.exp(-t * 40))
        return .85 * np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(g) / SR) * np.exp(-t * 1.6)) * env(n, .003, .05)
    raise KeyError(kind)


def drum(kind, rng):
    if kind == "kick":
        t = np.arange(int(.3 * SR)) / SR
        return np.sin(2 * np.pi * (46 * t + 7.5 * (1 - np.exp(-t * 28)))) * np.exp(-t * 9) + .3 * rng.normal(size=t.size) * np.exp(-t * 400)
    if kind == "snare":
        t = np.arange(int(.2 * SR)) / SR
        return .5 * highpass(rng.normal(size=t.size), 1500) * np.exp(-t * 20) + .5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26)
    if kind == "clap":
        t = np.arange(int(.22 * SR)) / SR
        e = np.exp(-t * 22) + sum(np.where(t >= d, np.exp(-(t - d) * 220), 0) for d in (0, .011, .022))
        return .3 * highpass(lowpass(rng.normal(size=t.size), 7000), 900) * e
    if kind == "hat":
        t = np.arange(int(.05 * SR)) / SR
        return .3 * highpass(rng.normal(size=t.size), 7000) * np.exp(-t * 80)
    if kind == "open":
        t = np.arange(int(.2 * SR)) / SR
        return .26 * highpass(rng.normal(size=t.size), 6000) * np.exp(-t * 16)
    if kind == "crash":
        t = np.arange(int(1.5 * SR)) / SR
        return .3 * highpass(rng.normal(size=t.size), 4000) * np.exp(-t * 3)
    if kind == "step":     # the soft wood tap under every step
        t = np.arange(int(.09 * SR)) / SR
        return .5 * np.sin(2 * np.pi * (520 * t + 2.2 * (1 - np.exp(-t * 60)))) * np.exp(-t * 48)
    raise KeyError(kind)


# 16 steps a bar: drum -> positions
BEATS = {
    "chip": {"kick": (0, 6, 8, 14), "snare": (4, 12), "hat": range(0, 16, 2)},
    "house": {"kick": (0, 4, 8, 12), "clap": (4, 12), "open": (2, 6, 10, 14), "hat": range(0, 16, 1)},
    "phonk": {"kick": (0, 3, 6, 8, 11, 14), "clap": (4, 12), "hat": range(0, 16, 2), "open": (10,)},
    "dnb": {"kick": (0, 10), "snare": (4, 12, 7), "hat": range(0, 16, 2), "open": (14,)},
    "trap": {"kick": (0, 6, 10), "clap": (8,), "hat": (0, 2, 4, 6, 7, 8, 10, 12, 13, 14, 15)},
}
BASS = {   # kind, [(16th, length in 16ths, octave up)]
    "chip": ("tri", [(i, 2, i % 4 // 2) for i in range(0, 16, 2)]),
    "house": ("saw", [(i, 2, 0) for i in (2, 6, 10, 14)] + [(i + 1, 1, 1) for i in (6, 14)]),
    "phonk": ("808", [(0, 3, 0), (3, 3, 0), (6, 2, 0), (8, 3, 0), (11, 3, 0), (14, 2, 1)]),
    "dnb": ("reese", [(0, 6, 0), (6, 2, 1), (8, 8, 0)]),
    "trap": ("808", [(0, 6, 0), (6, 4, 0), (10, 6, 0)]),
}
LEADS = {"chip": ("chip", "chip2"), "house": ("pluck", "super"), "phonk": ("cowbell", "cowbell"), "dnb": ("chip2", "super"), "trap": ("bell", "pluck")}


def melody(song, passes):
    """[(beat, length, midi)] for the whole video."""
    out, b = [], 0.0
    for _ in range(passes):
        for bar in song["melody"]:
            for n in bar.split():
                name, d = n.split(":")
                if name != "r":
                    out.append((b, float(d), pitch(name)))
                b += float(d)
    return out


def render(song, style, passes, bpm, total, steps, quiet_bar=True):
    """Stereo track of exactly total samples that loops without a gap (every tail wraps round to the start)."""
    rng = np.random.default_rng(7)
    spb = total / (len(song["melody"]) * passes * 4)      # samples per beat
    bars = len(song["melody"]) * passes
    L = {k: np.zeros((total, 2)) for k in ("lead", "bass", "pad", "drums", "steps")}

    def put(bus, x, at, vol=1.0, pan=0.0):
        i = np.arange(int(round(at)), int(round(at)) + len(x)) % total
        L[bus][i, 0] += x * vol * min(1, 1 - pan)
        L[bus][i, 1] += x * vol * min(1, 1 + pan)

    one, two = LEADS[style]
    span = len(song["melody"]) * 4
    top = max(p for _, _, p in melody(song, 1))
    low = -12 if top > 84 else 0
    for b, d, p in melody(song, passes):
        k = int(b // span)
        kind = one if k % 2 == 0 else two
        x = lead(kind, p + low, max(.09, d * .94 * spb / SR))
        put("lead", x, b * spb, 1.0)
        if k >= 1 and p + low < 76:                       # later passes get an octave on top
            put("lead", lead(one, p + low + 12, max(.09, d * .8 * spb / SR)), b * spb, .3, .35 if k % 2 else -.35)
    kit = {k: drum(k, rng) for k in ("kick", "snare", "clap", "hat", "open", "crash", "step")}
    duck = np.ones(total)
    kind, line = BASS[style]
    n16 = spb / 4
    for bar in range(bars):
        at = bar * 4 * spb
        names = song["chords"][bar % len(song["chords"])].split()
        k = bar // len(song["melody"])
        light = passes > 2 and bar < 2                     # a lighter first two bars, so the beat drops
        for s, n, up in line:
            root, _ = chord(names[int(s / 16 * len(names))])
            m = root + (24 if root >= 4 else 36) + 12 * up
            put("bass", bass(kind, m, n * n16 * .95 / SR), at + s * n16, .9)
        for j, nm in enumerate(names):
            root, tri = chord(nm)
            for q in range(0, 16 // len(names), 4):
                for iv in tri:
                    p = 60 + (root + iv) % 12
                    x = lead("pluck" if style != "chip" else "chip2", p, 1.6 * n16 / SR)
                    put("pad", x, at + (j * 16 // len(names) + q + 2) * n16, .3, (iv - 4) / 9)
        for d, pos in BEATS[style].items():
            for s in pos:
                if light and d in ("open", "clap", "snare"):
                    continue
                put("drums", kit[d], at + s * n16, {"kick": .95, "hat": .5 if s % 4 else .75}.get(d, .85),
                    .2 if d in ("hat", "open") else 0)
                if d == "kick":
                    m = int(.16 * SR)
                    i = np.arange(int(at + s * n16), int(at + s * n16) + m) % total
                    duck[i] = np.minimum(duck[i], np.linspace(.35, 1, m))
        if bar % len(song["melody"]) == 0 and bar or bar == 2 and passes > 2:
            put("drums", kit["crash"], at, .8)
        if bar % 4 == 3:                                   # fill
            for s in (13, 14, 15):
                put("drums", kit["snare"], at + s * n16, .35 + .15 * (s - 13))
    for t, lane in steps:
        for x in ((-1, 1) if lane == 0 else (lane,)):
            put("steps", kit["step"], t * SR, .9, .5 * x)
    side = {"house": 1.0, "phonk": .8}.get(style, .45)
    d = (1 - side + side * duck)[:, None]
    dry = L["lead"] * .62 * (.4 + .6 * d) + L["bass"] * .62 * d + L["pad"] * .45 * d
    # a short room, wrapped so the end rings into the start
    m = int(.9 * SR)
    ir = np.zeros((total, 2))
    ir[:m] = rng.normal(size=(m, 2)) * np.exp(-np.arange(m) / SR * 6)[:, None]
    ir /= np.sqrt((ir ** 2).sum(0))
    wet = np.fft.irfft(np.fft.rfft(L["lead"] + .5 * L["pad"], axis=0) * np.fft.rfft(ir, axis=0), total, axis=0)
    mix = dry + .13 * wet + L["drums"] * .62 + L["steps"] * .3
    if style == "phonk":
        mix = np.tanh(1.5 * mix) / 1.2
    mix *= .2 / np.sqrt((mix ** 2).mean())
    return np.tanh(mix * 1.15) * .94
