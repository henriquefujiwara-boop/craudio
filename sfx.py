"""Sound effects made from scratch (no samples, nothing to license)."""
import math

import numpy as np

SR = 48000
SFX = ("boom", "pop", "fart", "ding", "whoosh", "alarm", "sad")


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
