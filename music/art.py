"""Pixel art drawn from code for the music Shorts: letters, body parts and worlds. All our own designs."""
import math, random

import numpy as np
from PIL import Image, ImageDraw

INK = (28, 18, 34, 255)
SKIN, SKIN2, BLUSH = (236, 170, 122, 255), (206, 132, 92, 255), (240, 110, 110, 255)

_F = """A 01110 10001 10001 11111 10001 10001 10001
B 11110 10001 10001 11110 10001 10001 11110
C 01111 10000 10000 10000 10000 10000 01111
D 11110 10001 10001 10001 10001 10001 11110
E 11111 10000 10000 11110 10000 10000 11111
F 11111 10000 10000 11110 10000 10000 10000
G 01111 10000 10000 10011 10001 10001 01111
H 10001 10001 10001 11111 10001 10001 10001
I 11111 00100 00100 00100 00100 00100 11111
J 00111 00010 00010 00010 00010 10010 01100
K 10001 10010 10100 11000 10100 10010 10001
L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 10101 10101 10001 10001 10001
N 10001 11001 10101 10011 10001 10001 10001
O 01110 10001 10001 10001 10001 10001 01110
P 11110 10001 10001 11110 10000 10000 10000
Q 01110 10001 10001 10001 10101 10010 01101
R 11110 10001 10001 11110 10100 10010 10001
S 01111 10000 10000 01110 00001 00001 11110
T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 10001 01110
V 10001 10001 10001 10001 10001 01010 00100
W 10001 10001 10001 10101 10101 11011 10001
X 10001 10001 01010 00100 01010 10001 10001
Y 10001 10001 01010 00100 00100 00100 00100
Z 11111 00001 00010 00100 01000 10000 11111
0 01110 10001 10011 10101 11001 10001 01110
1 00100 01100 00100 00100 00100 00100 01110
2 01110 10001 00001 00110 01000 10000 11111
3 11110 00001 00001 01110 00001 00001 11110
4 00010 00110 01010 10010 11111 00010 00010
5 11111 10000 11110 00001 00001 10001 01110
6 01110 10000 10000 11110 10001 10001 01110
7 11111 00001 00010 00100 01000 01000 01000
8 01110 10001 10001 01110 10001 10001 01110
9 01110 10001 10001 01111 00001 00001 01110
! 00100 00100 00100 00100 00100 00000 00100
? 01110 10001 00001 00110 00100 00000 00100
. 00000 00000 00000 00000 00000 00110 00110
, 00000 00000 00000 00000 00110 00100 01000
' 00100 00100 01000 00000 00000 00000 00000
- 00000 00000 00000 01110 00000 00000 00000
: 00000 00110 00110 00000 00110 00110 00000
# 01010 01010 11111 01010 11111 01010 01010
& 01100 10010 10100 01000 10101 10010 01101
/ 00001 00001 00010 00100 01000 10000 10000"""
FONT = {l[0]: l[2:].split() for l in _F.splitlines()}
_cache = {}


def text(s, scale=2, color=(255, 255, 255), outline=(12, 8, 24)):
    """A line of pixel letters with a thick dark edge, as an image."""
    key = (s, scale, color, outline)
    if key not in _cache:
        s = s.upper()
        im = Image.new("RGBA", (len(s) * 6 + 3, 11))
        for pas in (0, 1):
            for i, ch in enumerate(s):
                for y, row in enumerate(FONT.get(ch, ["00000"] * 7)):
                    for x, on in enumerate(row):
                        if on == "1":
                            px, py = 2 + i * 6 + x, 2 + y
                            if pas:
                                im.putpixel((px, py), (*color, 255))
                            else:
                                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (1, -1), (-1, 1), (0, 2)):
                                    if 0 <= px + dx < im.width and 0 <= py + dy < im.height:
                                        im.putpixel((px + dx, py + dy), (*outline, 255))
        _cache[key] = im.resize((im.width * scale, im.height * scale), 0)
    return _cache[key]


def fit(s, width, scale):
    while scale > 1 and (len(s) * 6 + 3) * scale > width:
        scale -= 1
    return scale


# ---------- body parts ----------
# Each one is drawn on a 104 x 62 canvas (shown at double size), with the left lane at x 21 and the right lane at x 83.
W, H, LX, RX = 104, 62, 21, 83


def tone(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


def face(d, x, y, hit, w=5):
    if hit:
        for s in (-1, 1):
            d.line([(x + s * (w + 1), y - 2), (x + s * (w - 1), y), (x + s * (w + 1), y + 2)], INK)
        d.rectangle([x - 1, y + 4, x + 1, y + 7], INK)
        d.point((x, y + 6), (225, 80, 90, 255))
    else:
        for s in (-1, 1):
            d.rectangle([x + s * w - 1, y - 2, x + s * w, y + 1], INK)
            d.point((x + s * w - 1, y - 2), (255, 255, 255, 255))
        d.line([(x - 1, y + 5), (x + 1, y + 5)], INK)
    for s in (-1, 1):
        d.line([(x + s * (w + 3), y + 4), (x + s * (w + 4), y + 4)], BLUSH)


def rr(d, box, r, fill, edge=INK):
    d.rounded_rectangle(box, r, fill, edge, 1)


def feet(d, l, r, cl, cr):
    for x, hit, c, s in ((LX, l, cl, -1), (RX, r, cr, 1)):
        y = 0 if not hit else -4
        rr(d, [x - 12, 20 + y, x + 12, 56 + y], 7, SKIN)
        for i, h in enumerate((13, 10, 8, 7, 5)):
            tx = x - s * (9 - i * 4) if i else x - s * 10
            half = 3 if i == 0 else 2
            top = 22 - h + y + (3 if hit and i % 2 else 0)
            rr(d, [tx - half, top, tx + half, 25 + y], 2, SKIN)
            d.rectangle([tx - half + 1, top + 1, tx + half - 1, top + 3], c)
        d.rectangle([x - 10, 24 + y, x + 10, 28 + y], SKIN)
        face(d, x, 37 + y, hit)


def hands(d, l, r, cl, cr):
    for x, hit, c, s in ((LX, l, cl, -1), (RX, r, cr, 1)):
        y = -4 if hit else 0
        sp = 1 if hit else 0
        for i, h in enumerate((13, 17, 16, 11)):
            fx = x - 10 + i * 6 + (i - 1.5) * sp
            rr(d, [int(fx), 24 - h + y, int(fx) + 5, 30 + y], 2, SKIN)
            d.rectangle([int(fx) + 1, 25 - h + y, int(fx) + 4, 28 - h + y], c)
        tx = x - s * 15
        rr(d, [tx - 3, 27 + y, tx + 3, 44 + y], 3, SKIN)
        d.rectangle([tx - 2, 28 + y, tx + 2, 30 + y], c)
        rr(d, [x - 13, 25 + y, x + 13, 50 + y], 7, SKIN)
        d.rectangle([x - 11, 26 + y, x + 11, 29 + y], SKIN)
        rr(d, [x - 9, 49 + y, x + 9, 59 + y], 2, c)
        face(d, x, 37 + y, hit)


def knees(d, l, r, cl, cr):
    for x, hit, c in ((LX, l, cl), (RX, r, cr)):
        y = -7 if hit else 0
        rr(d, [x - 11, 4, x + 11, 24 + y], 3, c)
        rr(d, [x - 9, 38 + y, x + 9, 60], 4, SKIN2)
        rr(d, [x - 14, 14 + y, x + 14, 43 + y], 12, SKIN)
        d.line([(x + 6, 19 + y), (x + 11, 24 + y)], (250, 240, 220, 255), 3)
        face(d, x, 28 + y, hit)


def big_face(d, top=4, skin=SKIN):
    rr(d, [4, top, W - 5, 60], 20, skin)
    d.rectangle([12, top + 1, W - 13, top + 6], tone(SKIN2, .55))
    d.line([(12, top + 7), (W - 13, top + 7)], INK)


def eyes(d, l, r, cl, cr):
    rr(d, [2, 2, W - 3, 60], 18, SKIN)
    for x, hit, c in ((LX + 4, l, cl), (RX - 4, r, cr)):
        if hit:
            d.arc([x - 17, 14, x + 17, 42], 10, 170, INK, 3)
            for k in (-12, -6, 0, 6, 12):
                d.line([(x + k, 41 - abs(k) // 3), (x + k * 1.25, 46 - abs(k) // 3)], INK)
        else:
            d.ellipse([x - 18, 9, x + 18, 45], (255, 255, 255, 255), INK, 2)
            d.ellipse([x - 9, 17, x + 9, 35], c, INK)
            d.ellipse([x - 5, 21, x + 5, 31], INK)
            d.rectangle([x - 5, 20, x - 2, 23], (255, 255, 255, 255))
    d.ellipse([47, 38, 57, 46], SKIN2)
    d.arc([40, 44, 64, 56], 20, 160, INK, 2)


def eyebrows(d, l, r, cl, cr):
    rr(d, [2, 8, W - 3, 60], 18, SKIN)
    for x, hit, c, s in ((LX + 5, l, cl, 1), (RX - 5, r, cr, -1)):
        y = 1 if hit else 20
        d.ellipse([x - 9, 30, x + 9, 48], (255, 255, 255, 255), INK)
        d.ellipse([x - 4, 35, x + 4, 43], INK)
        d.rectangle([x - 3, 35, x - 1, 37], (255, 255, 255, 255))
        pts = [(x - 18, y + 9), (x - 12, y + 1), (x + 12, y + 1), (x + 18, y + 9), (x + 12, y + 7), (x - 12, y + 7)] if hit else \
            [(x - 18, y + 1), (x + 18, y + 1), (x + 18, y + 8), (x - 18, y + 8)]
        d.polygon(pts, c, INK)
    d.rounded_rectangle([44, 50, 60, 54], 2, INK if not (l or r) else (200, 60, 80, 255), INK)


def tongue(d, l, r, cl, cr):
    rr(d, [12, 1, W - 13, 46], 18, SKIN)
    for x in (36, 68):
        if l or r:
            d.line([(x - 4, 9), (x, 12), (x + 4, 9)], INK, 2)
        else:
            d.rectangle([x - 2, 7, x + 2, 13], INK)
            d.point((x - 1, 8), (255, 255, 255, 255))
    rr(d, [24, 18, W - 25, 40], 10, (110, 24, 48, 255))
    d.rectangle([34, 19, W - 35, 23], (255, 255, 255, 255))
    pink, dark = (255, 112, 140, 255), (214, 66, 104, 255)

    def lick(pts, c):
        for wd, col in ((17, INK), (15, pink)):
            d.line(pts, col, wd, joint="curve")
            x, y = pts[-1]
            d.ellipse([x - wd // 2, y - wd // 2, x + wd // 2, y + wd // 2], col)
        d.line(pts[:-1] + [(pts[-1][0], pts[-1][1] - 1)], dark, 1)
        x, y = pts[-1]
        d.ellipse([x - 4, y - 2, x + 4, y + 5], c)
    if l:
        lick([(52, 33), (34, 40), (LX, 49)], cl)
    if r:
        lick([(52, 33), (70, 40), (RX, 49)], cr)
    if not l and not r:
        lick([(52, 33), (52, 48)], pink)


def butt(d, l, r, cl, cr):
    """Cartoon boxer shorts seen from behind. One cheek jumps at a time."""
    for x in (LX + 11, RX - 11):
        rr(d, [x - 11, 44, x + 11, 61], 2, SKIN)
    rr(d, [13, 1, W - 14, 22], 4, (250, 250, 250, 255))
    for x, hit, c, s in ((LX + 8, l, cl, -1), (RX - 8, r, cr, 1)):
        y = -6 if hit else 0
        g = 2 if hit else 0
        d.ellipse([x - 23 - g, 9 + y + g, x + 23 + g, 55 + y - g], c, INK)
        d.arc([x - 20 - g, 12 + y + g, x + 20 + g, 52 + y - g], 20, 100, tone(c, .72), 3)
        for dx, dy in ((-13, -9), (0, -16), (13, -9), (-14, 8), (14, 8), (0, 17)):
            px, py = x + dx, 32 + y + dy
            d.rectangle([px - 1, py - 1, px + 1, py], (255, 255, 255, 235))
            d.point((px, py + 1), (255, 255, 255, 235))
        face(d, x, 31 + y, hit)
        if hit:
            for k in (0, 1):
                d.arc([x - 28 - k * 4 if s < 0 else x + 18, 14 - k * 3, x - 18 if s < 0 else x + 28 + k * 4, 40 + k * 3],
                      120 if s < 0 else -60, 240 if s < 0 else 60, (255, 255, 255, 255), 1)
    rr(d, [15, 1, W - 16, 9], 2, (250, 250, 250, 255))
    for x in range(20, W - 18, 6):
        d.rectangle([x, 4, x + 2, 6], cl if x < W // 2 else cr)


def shoulders(d, l, r, cl, cr):
    rr(d, [24, 30, W - 25, 61], 4, (70, 64, 110, 255))
    d.line([(52, 34), (52, 60)], INK)
    rr(d, [44, 22, 60, 36], 3, SKIN2)
    rr(d, [34, 1, 70, 28], 9, SKIN)
    d.rectangle([37, 2, 67, 7], (72, 44, 36, 255))
    face(d, 52, 15, l or r, 7)
    for x, hit, c in ((LX + 3, l, cl), (RX - 3, r, cr)):
        y = -12 if hit else 0
        rr(d, [x - 9, 40 + y, x + 9, 61], 3, SKIN)
        rr(d, [x - 14, 25 + y, x + 14, 51 + y], 11, c)


def head(d, l, r, cl, cr):
    s = -1 if l and not r else 1 if r and not l else 0
    x, y = 52 + s * 24, 27 + (4 if s else 0) - (5 if l and r else 0)
    rr(d, [28, 50, W - 29, 66], 8, (70, 64, 110, 255))
    d.line([(52, 56), (x, y + 12)], INK, 15)
    d.line([(52, 56), (x, y + 12)], SKIN2, 13)
    c = cl if s < 0 else cr if s > 0 else (72, 44, 36, 255)
    d.ellipse([x - 22, y - 24, x + 22, y + 22], SKIN, INK)
    d.pieslice([x - 22, y - 25, x + 22, y + 19], 190, 350, c, INK)
    d.rectangle([x - 18, y - 6, x + 18, y - 2], SKIN)
    face(d, x + s * 3, y + 4, bool(l or r), 8)


PARTS = {   # draw, header line, left label, right label, what a step is called
    "feet": (feet, "USE YOUR FEET!", "LEFT FOOT", "RIGHT FOOT", "STEPS"),
    "hands": (hands, "CLAP YOUR HANDS!", "LEFT HAND", "RIGHT HAND", "SLAPS"),
    "eyes": (eyes, "WINK YOUR EYES!", "LEFT EYE", "RIGHT EYE", "WINKS"),
    "tongue": (tongue, "USE YOUR TONGUE!", "TONGUE LEFT", "TONGUE RIGHT", "LICKS"),
    "butt": (butt, "USE YOUR BUTT CHEEKS!", "LEFT CHEEK", "RIGHT CHEEK", "BOUNCES"),
    "eyebrows": (eyebrows, "USE YOUR EYEBROWS!", "LEFT BROW", "RIGHT BROW", "RAISES"),
    "shoulders": (shoulders, "USE YOUR SHOULDERS!", "LEFT SIDE", "RIGHT SIDE", "SHRUGS"),
    "knees": (knees, "USE YOUR KNEES!", "LEFT KNEE", "RIGHT KNEE", "KICKS"),
    "head": (head, "USE YOUR HEAD!", "HEAD LEFT", "HEAD RIGHT", "NODS"),
}


def part(name, l, r, cl, cr):
    key = (name, bool(l), bool(r), cl, cr)
    if key not in _cache:
        im = Image.new("RGBA", (W, H + 8))
        d = ImageDraw.Draw(im)
        layer = Image.new("RGBA", (W, H))
        PARTS[name][0](ImageDraw.Draw(layer), bool(l), bool(r), cl + (255,), cr + (255,))
        im.paste(layer, (0, 8))
        _cache[key] = im.resize((im.width * 2, im.height * 2), 0)
    return _cache[key]


# ---------- worlds ----------
def ramp(colors, t):
    t = np.clip(t, 0, 1) * (len(colors) - 1)
    i = np.minimum(t.astype(int), len(colors) - 2)
    c = np.array(colors, float)
    return c[i] + (c[i + 1] - c[i]) * (t - i)[..., None]


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .5


def sky(w, W2, HZ, seed):
    """The picture above the horizon, wider than the frame so it can slide with the bends."""
    r = random.Random(seed)
    y, x = np.mgrid[0:HZ // 2, 0:W2 // 2]
    t = y / (HZ // 2)
    t = np.round((t + BAYER[y % 4, x % 4] / 14) * 12) / 12
    im = Image.fromarray(ramp(w["sky"], t).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    w["back"](d, im.width, im.height, r, w)
    return im.resize((W2, HZ), 0).convert("RGB")


def stars(d, W2, h, r, n=70, c=(255, 255, 255, 255)):
    for _ in range(n):
        x, y = r.randrange(W2), r.randrange(h)
        d.point((x, y), c)
        if r.random() < .15:
            d.line([(x - 1, y), (x + 1, y)], c); d.line([(x, y - 1), (x, y + 1)], c)


def ridge(d, W2, h, r, c, top, rough, step=6):
    y, pts = top, [(0, h)]
    for x in range(0, W2 + step, step):
        pts.append((x, y))
        y = max(top - rough, min(top + rough, y + r.randint(-rough // 2 - 1, rough // 2 + 1)))
    d.polygon(pts + [(W2, h)], c)


def back_city(d, W2, h, r, w):
    stars(d, W2, h // 2, r, 40)
    d.ellipse([W2 // 2 - 26, h - 62, W2 // 2 + 26, h - 10], (255, 94, 160, 255))
    for y in range(h - 44, h - 8, 7):
        d.rectangle([W2 // 2 - 28, y, W2 // 2 + 28, y + 1], (96, 26, 120, 255))
    for c, lo, hi in (((60, 24, 104, 255), 24, 52), ((30, 12, 62, 255), 10, 34)):
        x = 0
        while x < W2:
            bw, bh = r.randint(9, 18), r.randint(lo, hi)
            d.rectangle([x, h - bh, x + bw, h], c)
            for wy in range(h - bh + 3, h - 3, 4):
                for wx in range(x + 2, x + bw - 1, 3):
                    if r.random() < .4:
                        d.point((wx, wy), r.choice([(255, 220, 120, 255), (90, 240, 255, 255), (255, 120, 200, 255)]))
            x += bw + r.randint(0, 3)


def back_candy(d, W2, h, r, w):
    for _ in range(9):
        x, y = r.randrange(W2), r.randint(6, h // 2 + 10)
        for dx, s in ((-9, 5), (0, 8), (9, 5)):
            d.ellipse([x + dx - s, y - s, x + dx + s, y + s], (255, 246, 252, 255))
    for x in range(-10, W2, 34):
        s = r.randint(20, 32)
        d.ellipse([x, h - s, x + 52, h + s], r.choice([(255, 150, 190, 255), (160, 226, 200, 255), (255, 206, 130, 255)]))
        d.arc([x + 3, h - s + 3, x + 49, h + s], 190, 330, (255, 255, 255, 255), 2)


def back_ice(d, W2, h, r, w):
    stars(d, W2, h, r, 60)
    for k, c in enumerate(((90, 255, 190), (80, 200, 255), (180, 120, 255))):
        for x in range(0, W2):
            y = 16 + k * 9 + 7 * math.sin(x / 19 + k * 2) + 3 * math.sin(x / 7)
            d.line([(x, y), (x, y + 10 + 4 * math.sin(x / 5))], tuple(int(v * .62) for v in c) + (255,))
    ridge(d, W2, h, r, (120, 160, 214, 255), h - 26, 14)
    ridge(d, W2, h, r, (214, 234, 255, 255), h - 10, 8, 5)


def back_space(d, W2, h, r, w):
    stars(d, W2, h, r, 170)
    for x, y, s, c in ((40, 30, 17, (255, 160, 90, 255)), (150, 22, 10, (120, 220, 255, 255)), (205, 52, 22, (200, 120, 255, 255)), (110, 60, 7, (160, 255, 160, 255))):
        x = x * W2 // 260
        d.ellipse([x - s, y - s, x + s, y + s], c, INK)
        d.pieslice([x - s, y - s, x + s, y + s], 20, 160, tone(c, .72))
        if s > 12:
            d.arc([x - s * 1.8, y - s * .5, x + s * 1.8, y + s * .5], -20, 200, (255, 240, 200, 255), 2)


def back_reef(d, W2, h, r, w):
    for x in range(-20, W2, 30):
        d.polygon([(x, 0), (x + 10, 0), (x + 34, h), (x + 14, h)], (60, 176, 214, 255))
    ridge(d, W2, h, r, (22, 98, 146, 255), h - 24, 12)
    ridge(d, W2, h, r, (14, 66, 112, 255), h - 10, 8)
    for _ in range(16):
        x, y, s = r.randrange(W2), r.randint(10, h - 20), r.choice([-1, 1])
        c = r.choice([(255, 170, 60, 255), (255, 100, 120, 255), (250, 240, 110, 255)])
        d.ellipse([x - 5, y - 3, x + 5, y + 3], c, INK)
        d.polygon([(x + s * 5, y), (x + s * 9, y - 3), (x + s * 9, y + 3)], c, INK)


def back_spooky(d, W2, h, r, w):
    stars(d, W2, h // 2, r, 40, (200, 180, 255, 255))
    x = W2 // 2 + 40
    d.ellipse([x - 19, 10, x + 19, 48], (250, 240, 190, 255))
    d.ellipse([x - 8, 18, x - 2, 24], (222, 206, 150, 255)); d.ellipse([x + 3, 28, x + 10, 35], (222, 206, 150, 255))
    ridge(d, W2, h, r, (52, 30, 84, 255), h - 20, 8)
    m = W2 // 2 - 26
    for a, b, c in ((0, 40, 16), (18, 58, 14), (34, 34, 18)):
        d.rectangle([m + a, h - b, m + a + c, h], (26, 14, 44, 255))
        d.polygon([(m + a - 3, h - b), (m + a + c // 2, h - b - 14), (m + a + c + 3, h - b)], (26, 14, 44, 255))
        d.rectangle([m + a + 5, h - b + 6, m + a + 9, h - b + 12], (255, 200, 70, 255))
    for _ in range(9):
        x, y = r.randrange(W2), r.randint(8, h // 2)
        d.line([(x - 5, y - 2), (x - 2, y), (x, y - 1), (x + 2, y), (x + 5, y - 2)], (20, 10, 34, 255), 2)


def back_desert(d, W2, h, r, w):
    d.ellipse([W2 // 2 - 60, 14, W2 // 2 - 24, 50], (255, 244, 170, 255))
    for x, s in ((20, 40), (W2 // 2 + 6, 56), (W2 - 50, 34)):
        d.polygon([(x, h), (x + s, h - s), (x + 2 * s, h)], (236, 160, 84, 255))
        d.polygon([(x + s, h - s), (x + 2 * s, h), (x + s * 1.25, h)], (190, 108, 66, 255))
    ridge(d, W2, h, r, (222, 140, 78, 255), h - 7, 4)


def back_jungle(d, W2, h, r, w):
    d.polygon([(W2 // 2 - 40, h), (W2 // 2 - 14, h - 46), (W2 // 2 + 14, h - 46), (W2 // 2 + 40, h)], (120, 132, 96, 255))
    for k in range(5):
        d.line([(W2 // 2 - 38 + k * 5, h - 4 - k * 9), (W2 // 2 + 38 - k * 5, h - 4 - k * 9)], (82, 94, 70, 255), 2)
    d.rectangle([W2 // 2 - 5, h - 44, W2 // 2 + 5, h - 34], INK)
    for c, top in (((44, 140, 84, 255), 24), ((22, 96, 64, 255), 12)):
        for x in range(-6, W2, 11):
            s = r.randint(9, 15)
            d.ellipse([x - s, h - top - s // 2, x + s, h + s], c)
    for x in range(0, W2, 9):
        d.line([(x, 0), (x + r.randint(-3, 3), r.randint(4, 22))], (18, 74, 52, 255), 2)


def back_lab(d, W2, h, r, w):
    for x in range(0, W2, 26):
        d.rectangle([x + 2, 8, x + 22, h - 26], (20, 58, 52, 255), (54, 132, 110, 255))
        for _ in range(7):
            d.line([(x + 5, r.randint(12, h - 30)), (x + r.randint(9, 19), r.randint(12, h - 30))], (90, 255, 150, 255))
    d.rectangle([0, h - 22, W2, h], (30, 74, 66, 255))
    for x in range(8, W2, 30):
        c = r.choice([(140, 255, 90, 255), (255, 120, 220, 255), (90, 230, 255, 255)])
        d.polygon([(x - 3, h - 34), (x + 3, h - 34), (x + 3, h - 25), (x + 11, h - 8), (x - 11, h - 8), (x - 3, h - 25)], c, INK)
        for k in range(3):
            d.ellipse([x - 3 + k, h - 42 - k * 6, x + k, h - 39 - k * 6], c)


def back_kitchen(d, W2, h, r, w):
    for y in range(0, h, 10):
        for x in range(0, W2, 10):
            if (x // 10 + y // 10) % 2:
                d.rectangle([x, y, x + 9, y + 9], (255, 222, 170, 255))
    d.rectangle([0, h - 14, W2, h], (186, 96, 60, 255))
    for x in range(12, W2, 36):
        d.rectangle([x - 9, h - 34, x + 9, h - 14], (150, 170, 190, 255), INK)
        d.line([(x + 9, h - 26), (x + 18, h - 26)], INK, 3)
        d.rectangle([x - 11, h - 37, x + 11, h - 34], (100, 116, 136, 255), INK)
        for k in range(3):
            d.arc([x - 8 + k * 5, h - 54, x - 2 + k * 5, h - 40], 60, 300, (255, 255, 255, 255))


# props beside the road: drawn on 40 x 56, standing on the bottom edge
def prop(kind):
    im = Image.new("RGBA", (40, 56))
    d = ImageDraw.Draw(im)
    e = lambda b, c: d.ellipse(b, c, INK)
    b = lambda q, c: d.rectangle(q, c, INK)
    p = lambda q, c: d.polygon(q, c, INK)
    if kind in ("sign", "sign2"):
        c = (255, 70, 170, 255) if kind == "sign" else (60, 230, 255, 255)
        b([18, 28, 21, 55], (60, 50, 90, 255)); b([5, 6, 34, 28], (24, 14, 50, 255)); d.rectangle([8, 9, 31, 25], outline=c, width=2)
        d.polygon([(16, 12), (16, 22), (25, 17)], c)
    elif kind == "speaker":
        b([7, 14, 33, 55], (40, 34, 66, 255)); e([13, 17, 27, 29], (120, 110, 170, 255)); e([10, 31, 30, 51], (120, 110, 170, 255)); e([16, 37, 24, 45], (255, 90, 170, 255))
    elif kind == "lolly":
        b([18, 28, 21, 55], (255, 255, 255, 255)); e([5, 2, 35, 32], (255, 90, 140, 255))
        d.arc([10, 7, 30, 27], 0, 270, (255, 255, 255, 255), 3); d.arc([15, 12, 25, 22], 90, 360, (255, 255, 255, 255), 2)
    elif kind == "cane":
        d.arc([10, 4, 30, 26], 180, 360, INK, 8); d.arc([11, 5, 29, 25], 180, 360, (255, 255, 255, 255), 6); b([23, 15, 30, 55], (255, 255, 255, 255))
        for y in range(18, 54, 8):
            d.polygon([(24, y + 4), (29, y), (29, y + 4), (24, y + 8)], (240, 50, 80, 255))
    elif kind == "donut":
        e([4, 26, 36, 55], (222, 160, 96, 255)); d.ellipse([6, 27, 34, 48], (255, 130, 190, 255)); e([15, 34, 25, 44], (120, 60, 70, 255))
        for x, y, c in ((10, 34, "#fff"), (18, 29, "#6ff"), (28, 33, "#ff6"), (30, 40, "#fff"), (12, 42, "#ff6")):
            d.rectangle([x, y, x + 2, y + 1], c)
    elif kind == "crystal":
        p([(20, 4), (29, 20), (26, 55), (14, 55), (11, 20)], (150, 226, 255, 255)); d.polygon([(20, 6), (22, 20), (20, 53), (15, 53), (13, 20)], (224, 248, 255, 255))
        p([(31, 26), (37, 36), (35, 55), (27, 55), (26, 36)], (110, 190, 245, 255))
    elif kind == "snowman":
        e([6, 30, 34, 56], (245, 250, 255, 255)); e([11, 12, 29, 32], (245, 250, 255, 255)); b([12, 4, 28, 13], (50, 44, 80, 255)); d.point([(17, 20), (23, 20)], INK)
        d.rectangle([16, 19, 17, 21], INK); d.rectangle([23, 19, 24, 21], INK); p([(20, 23), (30, 25), (20, 26)], (255, 140, 50, 255))
    elif kind == "pine":
        b([17, 46, 23, 55], (110, 70, 50, 255))
        for y, s in ((22, 16), (12, 12), (2, 8)):
            p([(20, y), (20 + s, y + 25), (20 - s, y + 25)], (40, 130, 120, 255)); d.line([(20, y + 2), (20 + s - 4, y + 21)], (235, 250, 255, 255), 2)
    elif kind == "moonrock":
        e([2, 24, 38, 60], (156, 148, 196, 255)); d.ellipse([9, 32, 18, 41], (112, 102, 156, 255)); d.ellipse([22, 40, 32, 50], (112, 102, 156, 255)); d.ellipse([22, 28, 27, 33], (112, 102, 156, 255))
    elif kind == "sat":
        b([18, 34, 21, 55], (120, 120, 150, 255)); p([(4, 10), (30, 34), (8, 34)], (230, 236, 250, 255)); d.line([(12, 26), (28, 8)], INK, 2); e([26, 4, 32, 10], (255, 80, 90, 255))
    elif kind == "alien":
        e([8, 12, 32, 38], (130, 240, 120, 255)); e([12, 20, 18, 30], INK); e([22, 20, 28, 30], INK); b([14, 38, 26, 55], (110, 90, 220, 255)); d.line([(20, 12), (20, 4)], INK, 2); e([17, 1, 23, 6], (255, 230, 90, 255))
    elif kind == "coral":
        for pts, c in (([(20, 55), (20, 14)], 7), ([(20, 38), (8, 28), (8, 14)], 6), ([(20, 32), (32, 22), (32, 8)], 6)):
            d.line(pts, INK, c + 2, joint="curve"); d.line(pts, (255, 104, 130, 255), c, joint="curve")
            x, y = pts[-1]; d.ellipse([x - 4, y - 4, x + 4, y + 4], (255, 150, 160, 255))
    elif kind == "weed":
        for x, s in ((12, 1), (20, -1), (28, 1)):
            pts = [(x + s * 4 * math.sin(k / 2), 55 - k * 5) for k in range(10)]
            d.line(pts, INK, 6); d.line(pts, (70, 200, 110, 255), 4)
    elif kind == "shell":
        e([5, 26, 35, 56], (255, 214, 150, 255)); [d.line([(20, 54), (x, 30)], (214, 140, 90, 255), 2) for x in (9, 15, 20, 25, 31)]; e([15, 44, 25, 54], (255, 250, 245, 255))
    elif kind == "tomb":
        d.rounded_rectangle([7, 14, 33, 60], 12, (134, 130, 158, 255), INK); im.paste(text("RIP", 1, (60, 54, 84), (134, 130, 158)), (10, 24)); d.line([(10, 55), (30, 55)], (70, 150, 80, 255), 3)
    elif kind == "pumpkin":
        e([4, 26, 36, 56], (255, 140, 40, 255)); d.arc([12, 26, 28, 56], 0, 360, (206, 96, 20, 255)); b([18, 19, 23, 27], (70, 130, 60, 255))
        for x in (12, 24): d.polygon([(x, 41), (x + 5, 41), (x + 2, 35)], (255, 240, 120, 255))
        d.polygon([(10, 45), (30, 45), (25, 51), (15, 51)], (255, 240, 120, 255))
    elif kind == "deadtree":
        for pts, c in (([(20, 55), (20, 22), (12, 6)], 6), ([(20, 32), (32, 18), (34, 8)], 4), ([(20, 26), (6, 20)], 4)):
            d.line(pts, INK, c + 2); d.line(pts, (92, 62, 86, 255), c)
    elif kind == "cactus":
        for pts, c in (([(20, 55), (20, 8)], 10), ([(20, 36), (7, 36), (7, 20)], 7), ([(20, 30), (33, 30), (33, 14)], 7)):
            d.line(pts, INK, c + 2, joint="curve"); d.line(pts, (76, 176, 92, 255), c, joint="curve")
        d.line([(18, 10), (18, 54)], (130, 214, 120, 255)); e([15, 2, 25, 10], (255, 100, 150, 255))
    elif kind == "skull":
        e([6, 28, 34, 52], (246, 238, 214, 255)); b([13, 46, 27, 55], (246, 238, 214, 255)); e([11, 34, 18, 42], INK); e([22, 34, 29, 42], INK)
        d.line([(16, 49), (16, 54)], INK); d.line([(20, 49), (20, 54)], INK); d.line([(24, 49), (24, 54)], INK)
    elif kind == "pot":
        e([7, 22, 33, 56], (206, 104, 62, 255)); b([13, 14, 27, 24], (206, 104, 62, 255)); d.line([(9, 38), (31, 38)], (255, 214, 120, 255), 3)
    elif kind == "palm":
        d.line([(20, 55), (22, 20)], INK, 7); d.line([(20, 55), (22, 20)], (160, 106, 62, 255), 5)
        for x, y in ((3, 22), (8, 6), (22, 1), (35, 6), (39, 22)): d.line([(21, 18), (x, y)], INK, 7); d.line([(21, 18), (x, y)], (60, 190, 90, 255), 5)
    elif kind == "totem":
        for y, c in ((2, (230, 90, 70, 255)), (20, (250, 190, 70, 255)), (38, (70, 180, 160, 255))):
            b([9, y, 31, y + 17], c); d.rectangle([13, y + 5, 16, y + 8], INK); d.rectangle([24, y + 5, 27, y + 8], INK); d.line([(14, y + 13), (26, y + 13)], INK, 2)
    elif kind == "flower":
        d.line([(20, 55), (20, 24)], INK, 5); d.line([(20, 55), (20, 24)], (70, 190, 90, 255), 3)
        for a in range(6): x, y = 20 + 10 * math.cos(a * 1.047), 17 + 10 * math.sin(a * 1.047); e([x - 6, y - 6, x + 6, y + 6], (255, 90, 120, 255))
        e([14, 11, 26, 23], (255, 226, 90, 255))
    elif kind == "tube":
        b([10, 8, 30, 55], (200, 250, 240, 255)); d.rectangle([12, 22, 28, 53], (120, 255, 90, 255)); b([8, 4, 32, 10], (90, 110, 120, 255)); e([15, 30, 21, 36], (220, 255, 200, 255)); e([21, 41, 26, 46], (220, 255, 200, 255))
    elif kind == "barrel":
        d.rounded_rectangle([7, 18, 33, 55], 4, (250, 200, 50, 255), INK); d.rectangle([8, 26, 32, 28], INK); d.rectangle([8, 45, 32, 47], INK); d.polygon([(20, 30), (27, 42), (13, 42)], INK)
    elif kind == "coil":
        b([10, 46, 30, 55], (90, 90, 120, 255)); [b([14, y, 26, y + 4], (220, 130, 70, 255)) for y in range(20, 46, 6)]; e([11, 4, 29, 20], (210, 220, 240, 255)); d.line([(29, 10), (34, 6), (33, 12), (39, 9)], (140, 240, 255, 255), 2)
    elif kind == "burger":
        d.pieslice([3, 18, 37, 54], 180, 360, (236, 160, 76, 255), INK); b([3, 37, 37, 41], (90, 200, 80, 255)); b([4, 41, 36, 47], (120, 62, 44, 255)); b([4, 47, 36, 55], (236, 160, 76, 255)); d.point([(14, 26), (20, 23), (27, 27)], (255, 246, 220, 255))
    elif kind == "fries":
        [b([x, y, x + 4, 40], (255, 220, 90, 255)) for x, y in ((8, 16), (13, 8), (18, 13), (23, 6), (28, 15))]; p([(5, 28), (35, 28), (31, 55), (9, 55)], (230, 50, 60, 255))
    elif kind == "soda":
        b([19, 2, 22, 18], (255, 255, 255, 255)); p([(8, 18), (32, 18), (29, 55), (11, 55)], (60, 190, 240, 255)); d.rectangle([10, 30, 30, 42], (255, 255, 255, 255)); b([6, 14, 34, 19], (240, 240, 250, 255))
    else:
        raise KeyError(kind)
    return im


WORLDS = {   # name shown, sky from top to horizon, backdrop, ground colours, road colours, road pattern, props, weather
    "neon": ("NEON DOWNTOWN", [(14, 6, 40), (70, 16, 110), (240, 70, 150)], back_city, [(30, 12, 62), (120, 30, 150)], [(38, 30, 78), (52, 42, 100)], "grid", ("sign", "speaker", "sign2"), "spark"),
    "candy": ("CANDY COAST", [(110, 190, 250), (170, 220, 255), (255, 220, 236)], back_candy, [(255, 170, 204), (255, 206, 224)], [(255, 244, 222), (250, 214, 190)], "check", ("lolly", "donut", "cane"), "confetti"),
    "ice": ("FROZEN PEAKS", [(8, 14, 50), (24, 48, 110), (90, 130, 200)], back_ice, [(206, 230, 252), (170, 206, 240)], [(110, 160, 214), (134, 184, 232)], "planks", ("crystal", "pine", "snowman"), "snow"),
    "space": ("MOON HIGHWAY", [(8, 6, 30), (28, 16, 72), (74, 36, 124)], back_space, [(98, 88, 140), (80, 70, 122)], [(52, 48, 92), (66, 60, 112)], "grid", ("moonrock", "alien", "sat"), "spark"),
    "reef": ("DEEP REEF", [(10, 120, 180), (16, 100, 160), (14, 80, 136)], back_reef, [(232, 206, 146), (212, 182, 122)], [(52, 140, 160), (64, 160, 176)], "stones", ("coral", "weed", "shell"), "bubbles"),
    "spooky": ("GHOST STREET", [(18, 8, 38), (54, 24, 86), (120, 56, 130)], back_spooky, [(36, 56, 52), (46, 72, 60)], [(74, 62, 96), (90, 76, 112)], "stones", ("tomb", "pumpkin", "deadtree"), "embers"),
    "desert": ("PHARAOH ROAD", [(90, 170, 230), (250, 210, 150), (255, 176, 100)], back_desert, [(240, 190, 112), (226, 170, 94)], [(196, 130, 78), (212, 148, 92)], "stones", ("cactus", "skull", "pot"), "dust"),
    "jungle": ("LOST TEMPLE", [(120, 210, 190), (180, 236, 170), (240, 250, 180)], back_jungle, [(52, 140, 70), (68, 164, 80)], [(150, 126, 88), (170, 146, 104)], "stones", ("palm", "totem", "flower"), "leaves"),
    "lab": ("TOXIC LAB", [(6, 26, 30), (12, 44, 44), (18, 70, 62)], back_lab, [(70, 220, 80), (54, 190, 74)], [(84, 100, 112), (98, 116, 128)], "planks", ("tube", "barrel", "coil"), "bubbles"),
    "kitchen": ("SNACK KITCHEN", [(255, 240, 206), (255, 234, 190), (255, 226, 176)], back_kitchen, [(224, 84, 74), (250, 240, 230)], [(236, 196, 140), (222, 178, 120)], "check", ("burger", "fries", "soda"), "confetti"),
}


def world(name):
    n, s, b, g, r, pat, props, fall = WORLDS[name]
    return {"name": n, "sky": s, "back": b, "ground": g, "road": r, "pattern": pat, "props": props, "fall": fall}


def textures(w, seed):
    """Road (64 x 64) and ground (64 x 64) patterns as colour arrays. One pattern is 4 depth units long."""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:128, 0:64]
    pat = w["pattern"]
    if pat == "check":
        m = ((x // 16) + (y // 16)) % 2; line = np.zeros_like(m)
    elif pat == "planks":
        m = r.integers(0, 2, 16)[y // 8]; line = (y % 8 == 0) | ((x + (y // 8) * 23) % 40 == 0)
    elif pat == "grid":
        m = np.zeros_like(x); line = (x % 16 == 0) | (y % 16 == 0)
    else:
        row = y // 16
        m = r.integers(0, 2, (8, 5))[row, ((x + (row % 2) * 8) // 16) % 5]; line = (y % 16 == 0) | ((x + (row % 2) * 8) % 16 == 0)
    c = np.array(w["road"], float)
    road = c[m] * (1 + r.normal(0, .025, (128, 64)))[..., None]
    road = np.where(line[..., None], c[0] * (1.7 if pat == "grid" else .7), road)
    road[:, :2] = road[:, -2:] = np.array(w["ground"][1]) * .55 + 70
    g = np.array(w["ground"], float)
    k = r.integers(0, 2, (32, 16)).repeat(4, 0).repeat(4, 1)
    if w["name"] == "NEON DOWNTOWN":
        k = ((x % 16 < 1) | (y % 16 < 2)).astype(int)
    if w["name"] == "SNACK KITCHEN":
        k = ((x // 16) + (y // 16)) % 2
    return np.clip(road, 0, 255), np.clip(g[k], 0, 255)
