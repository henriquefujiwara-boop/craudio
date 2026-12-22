"""Original flat cartoon art drawn with Skia: thick outlines, two-tone shading, faces on everything.

Every prop is drawn around (0, 0) in a box about 200 units tall, y pointing down.
PROPS maps a name to its drawing function f(c, a, t): a is the actor dict, t the time in seconds.
"""
import math, random
import skia

INK = "#17171f"
LINE = 7


def rgb(h, alpha=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return skia.Color(r, g, b, int(255 * alpha))


def mix(h, k):
    """Darker (k < 0) or lighter (k > 0) version of a hex color."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16)
        out.append(int(v * (1 + k) if k < 0 else v + (255 - v) * k))
    return "#%02x%02x%02x" % tuple(out)


def fill(col, alpha=1.0):
    return skia.Paint(Color=rgb(col, alpha), AntiAlias=True)


def stroke(w=LINE, col=INK, alpha=1.0):
    return skia.Paint(Color=rgb(col, alpha), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)


def poly(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def smooth(pts, close=True):
    """Soft closed curve through the midpoints of pts."""
    p, n = skia.Path(), len(pts)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if close:
        p.moveTo(*mid(pts[-1], pts[0]))
        for i in range(n):
            p.quadTo(*pts[i], *mid(pts[i], pts[(i + 1) % n]))
        p.close()
    else:
        p.moveTo(*pts[0])
        for i in range(1, n - 1):
            p.quadTo(*pts[i], *mid(pts[i], pts[i + 1]))
        p.lineTo(*pts[-1])
    return p


def oval(x, y, rx, ry=None):
    p = skia.Path()
    ry = rx if ry is None else ry
    p.addOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry))
    return p


def rrect(x, y, w, h, r=12):
    p = skia.Path()
    p.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r)
    return p


def shape(c, path, col, shade=0.13, line=LINE):
    """Fill with a shaded far side, then the outline."""
    b = path.getBounds()
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    c.drawPath(path, fill(mix(col, -0.22) if shade else col))
    if shade:
        c.save()
        c.translate(-b.width() * shade, -b.height() * shade * 0.45)
        c.drawPath(path, fill(col))
        c.restore()
    c.restore()
    if line:
        c.drawPath(path, stroke(line))


def shine(c, x, y, rx, ry, rot=-30):
    c.save(); c.translate(x, y); c.rotate(rot)
    c.drawPath(oval(0, 0, rx, ry), fill("#ffffff", 0.55))
    c.restore()


def limb(c, pts, w, col):
    p = smooth(pts, False)
    c.drawPath(p, stroke(w + LINE * 2))
    c.drawPath(p, stroke(w, col))


# ---------------------------------------------------------------- faces
def face(c, x, y, s, mood="happy", talk=0.0, t=0.0, seed=0):
    """Eyes, brows and mouth centred on (x, y); s = 1 is about 100 units wide."""
    c.save(); c.translate(x, y); c.scale(s, s)
    blink = (t * 0.9 + seed * 0.37) % 3.1 < 0.11 and mood not in ("dead", "shocked", "crazy")
    er = {"shocked": 21, "crazy": 21}.get(mood, 17)
    for side in (-1, 1):
        ex = side * 26
        if mood == "dead":
            c.drawPath(poly([(ex - 11, -21), (ex + 11, 1)], False), stroke(7))
            c.drawPath(poly([(ex + 11, -21), (ex - 11, 1)], False), stroke(7))
            continue
        if blink:
            c.drawPath(poly([(ex - 14, -10), (ex + 14, -10)], False), stroke(6))
            continue
        r = er * (0.7 if mood == "crazy" and side > 0 else 1)
        c.drawPath(oval(ex, -10, r, r * 1.08), fill("#ffffff"))
        c.drawPath(oval(ex, -10, r, r * 1.08), stroke(5))
        px, py = {"smug": (6, 0), "blank": (0, 0), "sad": (0, 6), "crazy": (6 * math.sin(t * 9 + side), 6 * math.cos(t * 9))}.get(mood, (1.5, 1))
        c.drawPath(oval(ex + px, -10 + py, 5 if mood in ("shocked", "crazy") else 8), fill(INK))
        if mood in ("smug", "blank"):                       # heavy eyelids
            c.save()
            c.clipPath(oval(ex, -10, r + 2, r * 1.08 + 2), skia.ClipOp.kIntersect, True)
            c.drawRect(skia.Rect.MakeLTRB(ex - 25, -36, ex + 25, -11), fill(INK))
            c.restore()
    brow = {"angry": (-40, -26), "smug": (-34, -30), "sad": (-31, -42), "crying": (-31, -42), "shocked": (-46, -48),
            "crazy": (-46, -34)}.get(mood)
    if brow and mood != "dead":
        for side in (-1, 1):
            c.drawPath(poly([(side * 42, brow[0]), (side * 12, brow[1])], False), stroke(8))
    if mood == "crying":
        for side in (-1, 1):
            for k in range(3):
                q = (t * 1.6 + k / 3) % 1
                c.drawPath(oval(side * 34, 10 + q * 60, 6, 9), fill("#5cc8ff", 1 - q))
    o = max(0.0, min(1.0, talk))
    if mood == "shocked":
        o = max(o, 0.55)
    if mood == "crazy":
        o = max(o, 0.35)
    if o > 0.12:
        m = oval(0, 30, 13 + 5 * o, 5 + 17 * o)
        c.drawPath(m, fill("#6b1426"))
        c.save(); c.clipPath(m, skia.ClipOp.kIntersect, True)
        c.drawPath(oval(0, 38 + 12 * o, 13, 9), fill("#ff6b81"))
        c.restore()
        c.drawPath(m, stroke(5))
    else:
        curve = {"happy": [(-20, 22), (0, 42), (20, 22)], "smug": [(-16, 30), (6, 38), (24, 20)],
                 "sad": [(-18, 38), (0, 20), (18, 38)], "crying": [(-18, 38), (0, 20), (18, 38)],
                 "angry": [(-18, 34), (0, 24), (18, 34)]}.get(mood, [(-13, 30), (0, 30), (13, 30)])
        p = skia.Path(); p.moveTo(*curve[0]); p.quadTo(*curve[1], *curve[2])
        c.drawPath(p, stroke(6))
    c.restore()


def put_face(c, a, t, x, y, s):
    if a.get("face"):
        face(c, x, y, s, a["face"], a.get("_talk", 0), t, a.get("_seed", 0))


# ---------------------------------------------------------------- props
def person(c, a, t):
    skin, shirt = a.get("skin", "#ffcf9e"), a.get("color") or "#4d7cff"
    hair, style, pose = a.get("hair", "#4a2c1a"), a.get("hair_style", "short"), a.get("pose", "stand")
    pants = a.get("pants", "#2f3e63")
    run = math.sin(t * 16) if pose == "run" else 0
    for s in (-1, 1):
        limb(c, [(s * 14, 55), (s * 15 + run * s * 16, 78), (s * 16 + run * s * 28, 98)], 15, pants)
    wob = math.sin(t * 7 + a.get("_seed", 0)) * 4
    arms = {"stand": ((-38, 32), (-40, 56)), "up": ((-52, -8), (-46, -46 + wob)), "shrug": ((-52, 34), (-66, 10 + wob)),
            "run": ((-44, 26), (-40 - run * 18, 44)), "cheer": ((-52, -8 + wob), (-60, -48 - wob)),
            "point": ((-38, 32), (-40, 56)), "phone": ((-36, 40), (-12, 32)), "panic": ((-50, 0), (-34, -30 + wob * 2))}
    (ex, ey), (hx, hy) = arms.get(pose, arms["stand"])
    for s in (-1, 1):
        e, h = ((-s * ex, ey), (-s * hx, hy))
        if pose == "point" and s > 0:
            e, h = (48, 12), (78, 4 + wob)
        limb(c, [(s * 24, 12), e, h], 13, shirt)
        shape(c, oval(h[0], h[1], 10), skin, 0, 5)
    shape(c, rrect(-30, -4, 60, 68, 20), shirt)
    if pose == "phone":
        shape(c, rrect(-11, 14, 22, 34, 5), "#20222e", 0, 5)
    hy = -56
    if style in ("long", "bun"):
        shape(c, smooth([(-56, hy - 40), (0, hy - 66), (56, hy - 40), (58, hy + 52), (0, hy + 40), (-58, hy + 52)]), hair)
    if style == "bun":
        shape(c, oval(0, hy - 58, 20), hair)
    shape(c, oval(0, hy, 48, 46), skin)
    if style == "bald":
        shine(c, -18, hy - 30, 12, 6)
    elif style == "cap":
        shape(c, smooth([(-52, hy - 8), (-50, hy - 58), (50, hy - 58), (52, hy - 8)]), a.get("hat", "#ff4d4d"))
        shape(c, rrect(-8, hy - 26, 72, 13, 6), mix(a.get("hat", "#ff4d4d"), -0.2), 0)
    elif style == "spiky":
        shape(c, poly([(-50, hy - 12), (-62, hy - 40), (-38, hy - 38), (-34, hy - 66), (-10, hy - 46), (6, hy - 74),
                       (20, hy - 46), (44, hy - 62), (42, hy - 36), (62, hy - 34), (50, hy - 12), (24, hy - 24), (0, hy - 18), (-24, hy - 24)]), hair)
    else:
        shape(c, smooth([(-54, hy + 2), (-56, hy - 48), (0, hy - 66), (56, hy - 48), (54, hy + 2), (34, hy - 28), (0, hy - 20), (-30, hy - 30)]), hair)
    face(c, 0, hy + 10, 0.78, a.get("face", "happy"), a.get("_talk", 0), t, a.get("_seed", 0))


CROWD = [("#ffcf9e", "#4a2c1a", "short"), ("#8d5524", "#17171f", "bald"), ("#f1c27d", "#e8b84a", "long"),
         ("#c68642", "#17171f", "spiky"), ("#ffe0bd", "#c0392b", "bun"), ("#a56b3c", "#2b1d14", "cap")]
SHIRTS = ["#ff5d5d", "#4d7cff", "#ffc93c", "#35c98a", "#b06bff", "#ff8c42", "#2ec4d6"]


def crowd(c, a, t):
    n = max(3, min(24, int(a.get("count", 11))))
    rnd = random.Random(a.get("_seed", 0))
    per = max(3, math.ceil(n / 3))
    spots = [(i % per, i // per) for i in range(n)]
    for k, (i, row) in enumerate(spots):
        x = (i - (per - 1) / 2) * 68 + (34 if row % 2 else 0) + rnd.uniform(-8, 8)
        y = (row - 1) * 46 + abs(math.sin(t * 5 + k * 1.7)) * (-14 if a.get("pose") in ("cheer", "up", "panic", "run") else -4)
        sk, ha, st = CROWD[(k + a.get("_seed", 0)) % len(CROWD)]
        c.save(); c.translate(x, y); c.scale(0.8, 0.8)
        person(c, {"skin": sk, "hair": ha, "hair_style": st, "color": SHIRTS[(k * 3 + row) % 7], "pose": a.get("pose", "stand"),
                   "face": a.get("face", "happy"), "_seed": k, "_talk": a.get("_talk", 0)}, t + k * 0.13)
        c.restore()


LAND = [[(-70, -50), (-30, -72), (-8, -52), (-22, -30), (-40, -18), (-30, 0), (-52, -8), (-78, -22)],
        [(-28, 8), (0, 12), (8, 34), (-10, 70), (-24, 50), (-34, 26)],
        [(18, -66), (52, -62), (74, -34), (60, -22), (34, -30), (14, -42)],
        [(20, -18), (56, -14), (62, 16), (42, 52), (28, 28), (12, 6)]]


def earth(c, a, t):
    ball = oval(0, 0, 96)
    for k in (3, 2, 1):
        c.drawPath(oval(0, 0, 96 + k * 9), fill("#7fdcff", 0.16))
    shape(c, ball, "#1f8bff")
    c.save(); c.clipPath(ball, skia.ClipOp.kIntersect, True)
    off = (t * 14) % 230
    for shift in (-230, 0, 230):
        c.save(); c.translate(shift + off - 40, 0)
        for land in LAND:
            shape(c, smooth(land), "#55c94f", 0.1, 4)
        c.restore()
    c.restore()
    c.drawPath(ball, stroke())
    put_face(c, a, t, 0, 4, 1.15)


def ball_of(col, craters=False, rays=False):
    def f(c, a, t):
        k = a.get("color") or col
        if rays:
            for i in range(12):
                c.save(); c.rotate(i * 30 + t * 20)
                shape(c, poly([(-13, -84), (13, -84), (0, -122)]), "#ffb52e", 0)
                c.restore()
        shape(c, oval(0, 0, 80), k)
        if craters:
            for x, y, r in ((-38, -36, 14), (40, 26, 17), (-28, 44, 10), (30, -48, 8)):
                c.drawPath(oval(x, y, r), fill(mix(k, -0.18)))
        shine(c, -36, -46, 18, 10)
        put_face(c, a, t, 0, 4, 1.05)
    return f


def balloon(c, a, t):
    k = a.get("color") or "#7ed957"
    c.drawPath(smooth([(0, 88), (10, 120), (-8, 150), (4, 190)], False), stroke(5))
    shape(c, poly([(-13, 96), (13, 96), (0, 74)]), k, 0)
    shape(c, smooth([(-88, -40), (-50, -112), (50, -112), (88, -40), (56, 62), (0, 96), (-56, 62)]), k)
    shine(c, -38, -58, 16, 10)
    put_face(c, a, t, 0, -14, 1.15)


def house(c, a, t):
    k = a.get("color") or "#fff0cf"
    shape(c, rrect(38, -92, 22, 48, 3), "#c0563f", 0)
    shape(c, rrect(-72, -24, 144, 118, 4), k)
    shape(c, poly([(-94, -20), (0, -98), (94, -20)]), a.get("roof", "#e8553f"))
    for x in (-52, 22):
        shape(c, rrect(x, -4, 32, 34, 3), "#a8e3ff", 0, 5)
        c.drawPath(poly([(x + 16, -4), (x + 16, 30)], False), stroke(4))
    shape(c, rrect(-16, 42, 32, 52, 4), "#8a5a34", 0, 5)
    put_face(c, a, t, 0, 14, 1.1)


def building(c, a, t):
    k = a.get("color") or "#7b8cff"
    shape(c, rrect(-56, -120, 112, 216, 6), k)
    for r in range(6):
        for q in range(3):
            on = (r * 3 + q + int(t * 1.5)) % 4
            c.drawRect(skia.Rect.MakeXYWH(-40 + q * 30, -102 + r * 32, 20, 19), fill("#ffe27a" if on else mix(k, -0.45)))
    put_face(c, a, t, 0, -40, 1.0)


def tree(c, a, t):
    shape(c, rrect(-14, 20, 28, 78, 6), "#8a5a34")
    shape(c, smooth([(-78, 0), (-70, -66), (0, -108), (70, -66), (78, 0), (30, 38), (-30, 38)]), a.get("color") or "#48b84c")
    put_face(c, a, t, 0, -28, 0.95)


def cloud(c, a, t):
    k = a.get("color") or "#ffffff"
    shape(c, smooth([(-112, 26), (-112, -18), (-70, -28), (-58, -66), (0, -78), (36, -48), (84, -48), (100, -8), (118, 6), (108, 34), (0, 40)]), k, 0.07)
    put_face(c, a, t, 0, -14, 0.85)


def puff(c, a, t):
    k = a.get("color") or "#9adf5a"
    for i in range(3):
        q = (t * 0.7 + i / 3) % 1
        c.drawPath(oval(-60 + i * 60, -50 - q * 70, 12 * (1 - q) + 4), fill(k, 0.6 * (1 - q)))
    pts = [(r * 1.12 * math.cos(i * math.pi / 9), r * math.sin(i * math.pi / 9)) for i, r in ((i, (84 if i % 2 else 62) + 4 * math.sin(t * 5 + i)) for i in range(18))]
    shape(c, smooth(pts), k)
    shine(c, -30, -30, 13, 7)
    put_face(c, a, t, 0, 0, 1.0)


def fireball(c, a, t):
    for r, k, sp in ((104, "#ff7a2f", 3), (82, "#ffa53a", 4), (56, "#ffd34d", 5), (30, "#fff6cf", 6)):
        pts = [((r + r * 0.13 * math.sin(i * 2.7 + t * sp * 2)) * math.cos(i * math.pi / 6), (r + r * 0.13 * math.cos(i * 2.1 + t * sp * 2)) * math.sin(i * math.pi / 6)) for i in range(12)]
        shape(c, smooth(pts), k, 0, LINE if r == 104 else 0)
    put_face(c, a, t, 0, 6, 1.1)


def phone(c, a, t):
    shape(c, rrect(-54, -100, 108, 200, 20), a.get("color") or "#2a2d3e")
    shape(c, rrect(-43, -84, 86, 162, 8), a.get("screen", "#7fd8ff"), 0, 4)
    if a.get("face"):
        put_face(c, a, t, 0, -14, 0.85)
    else:
        for i in range(4):
            c.drawPath(rrect(-34 if i % 2 else -10, -70 + i * 36, 44, 22, 9), fill("#ffffff" if i % 2 else "#4ade80"))


def toaster(c, a, t):
    pop = max(0, math.sin(t * 3)) * 16
    for x in (-34, 20):
        shape(c, rrect(x - 12, -84 - pop, 46, 60, 12), "#e8a85a")
    shape(c, rrect(-88, -46, 176, 126, 26), a.get("color") or "#ff6b6b")
    shape(c, rrect(84, -12, 22, 16, 5), "#2a2d3e", 0, 5)
    for x in (-60, 44):
        shape(c, rrect(x, 78, 20, 14, 4), "#2a2d3e", 0, 5)
    put_face(c, a, t, 0, 14, 1.15)


def car(c, a, t):
    k = a.get("color") or "#ff4d6d"
    shape(c, smooth([(-66, 0), (-46, -62), (44, -62), (72, 0)]), k)
    shape(c, smooth([(-46, -4), (-34, -44), (34, -44), (50, -4)]), "#b9ecff", 0, 5)
    shape(c, rrect(-116, -8, 232, 62, 22), k)
    for x in (-66, 66):
        shape(c, oval(x, 54, 27), "#2a2d3e", 0)
        c.drawPath(oval(x, 54, 11), fill("#d8dbe8"))
    shape(c, oval(102, 14, 9), "#fff3a0", 0, 5)
    put_face(c, a, t, 0, 18, 0.8)


def pet(kind):
    def f(c, a, t):
        k = a.get("color") or {"cat": "#ff9f45", "dog": "#c98a4b", "bear": "#8a5a3c"}[kind]
        tail = math.sin(t * 6) * 16
        limb(c, [(48, 62), (84, 44), (88 + tail, 4)], 14, k)
        shape(c, smooth([(-56, 96), (-52, 10), (52, 10), (56, 96)]), k)
        for s in (-1, 1):
            if kind == "cat":
                shape(c, poly([(s * 60, -34), (s * 56, -100), (s * 14, -74)]), k)
            elif kind == "bear":
                shape(c, oval(s * 46, -76, 20), k)
        shape(c, oval(0, -26, 68, 58), k)
        if kind == "dog":
            for s in (-1, 1):
                shape(c, smooth([(s * 48, -70), (s * 88, -60), (s * 88, 4), (s * 62, 8)]), mix(k, -0.35), 0)
        face(c, 0, -26, 0.95, a.get("face", "blank"), a.get("_talk", 0), t, a.get("_seed", 0))
        shape(c, oval(0, -14, 8, 6), "#2b1d1d", 0, 3)
        if kind == "cat":
            for s in (-1, 1):
                for y in (-10, 0):
                    c.drawPath(poly([(s * 44, y), (s * 82, y * 1.8)], False), stroke(4))
    return f


def bird(kind):
    def f(c, a, t):
        k = a.get("color") or {"duck": "#ffd93b", "chicken": "#ffffff", "pigeon": "#9aa5c4"}[kind]
        for s in (-1, 1):
            limb(c, [(s * 20, 70), (s * 20, 96)], 8, "#ff9a3c")
        shape(c, smooth([(-76, 20), (-40, -10), (40, -10), (92, -14), (76, 74), (0, 92), (-66, 74)]), k)
        flap = math.sin(t * 14) * 12
        shape(c, smooth([(-8, 24), (50, 14 - flap), (58, 48), (6, 60)]), mix(k, -0.12), 0)
        if kind == "chicken":
            shape(c, smooth([(-46, -88), (-36, -116), (-22, -96), (-10, -118), (0, -84)]), "#ff4d4d", 0)
        shape(c, oval(-24, -42, 50, 48), k)
        shape(c, smooth([(-60, -34), (-104, -28), (-100, -12), (-56, -12)]), "#ff9a3c", 0)
        b = dict(a, face=a.get("face", "blank"))
        c.save(); c.clipRect(skia.Rect.MakeLTRB(-90, -110, 60, -31)); put_face(c, dict(b, _talk=0), t, -24, -40, 0.72); c.restore()
    return f


def rocket(c, a, t):
    fl = 26 + 10 * math.sin(t * 30)
    shape(c, smooth([(-24, 76), (24, 76), (0, 96 + fl * 1.6)]), "#ff8b2f", 0)
    shape(c, smooth([(-12, 78), (12, 78), (0, 84 + fl)]), "#ffe27a", 0, 0)
    for s in (-1, 1):
        shape(c, poly([(s * 36, 30), (s * 74, 84), (s * 30, 74)]), "#ff4d5e", 0)
    shape(c, smooth([(-44, 80), (-54, -20), (0, -150), (54, -20), (44, 80)]), a.get("color") or "#f4f6ff")
    if a.get("face"):
        put_face(c, a, t, 0, -8, 0.8)
    else:
        shape(c, oval(0, -14, 22), "#7fd8ff", 0)


def ufo(c, a, t):
    shape(c, smooth([(-46, -4), (-40, -66), (40, -66), (46, -4)]), "#b9ecff", 0)
    put_face(c, dict(a, face=a.get("face", "blank")), t, 0, -26, 0.62)
    shape(c, smooth([(-116, 14), (-60, -18), (60, -18), (116, 14), (56, 42), (-56, 42)]), a.get("color") or "#a77bff")
    for i in range(5):
        c.drawPath(oval(-72 + i * 36, 16, 8), fill("#ffe27a" if (i + int(t * 6)) % 2 else "#ffffff"))


def toilet(c, a, t):
    shape(c, rrect(-56, -104, 112, 74, 12), a.get("color") or "#f7f9ff")
    shape(c, smooth([(-30, 30), (30, 30), (40, 98), (-40, 98)]), "#e6ebfa")
    shape(c, smooth([(-84, -30), (84, -30), (76, 34), (0, 66), (-76, 34)]), a.get("color") or "#f7f9ff")
    shape(c, oval(0, -26, 74, 17), "#7fd8ff", 0)
    put_face(c, a, t, 0, 12, 0.8)


def fridge(c, a, t):
    k = a.get("color") or "#dfe7f5"
    shape(c, rrect(-62, -118, 124, 214, 16), k)
    c.drawPath(poly([(-62, -46), (62, -46)], False), stroke())
    for y in (-88, -22):
        c.drawPath(poly([(40, y), (40, y + 26)], False), stroke(9))
    put_face(c, a, t, -4, 24, 1.0)


def pizza(c, a, t):
    shape(c, smooth([(-96, -72), (0, -112), (96, -72), (84, -48), (-84, -48)]), "#d9934a", 0)
    shape(c, poly([(-80, -58), (80, -58), (0, 104)]), "#ffcf4d")
    for x, y in ((-36, -36), (34, -32), (0, 48)):
        shape(c, oval(x, y, 13), "#e5484d", 0, 5)
    put_face(c, a, t, 0, 0, 0.85)


def burger(c, a, t):
    shape(c, rrect(-88, 44, 176, 42, 20), "#e8a14d")
    shape(c, rrect(-94, 18, 188, 32, 14), "#7a4326", 0)
    shape(c, smooth([(-98, 20), (-60, 4), (-20, 22), (20, 4), (60, 22), (98, 6), (96, -10), (-96, -10)]), "#6fcf4c", 0)
    shape(c, smooth([(-96, -2), (-80, -90), (80, -90), (96, -2)]), "#f0ab55")
    for x, y in ((-34, -58), (8, -66), (42, -50)):
        c.drawPath(oval(x, y, 7, 4), fill("#fff3d0"))
    put_face(c, a, t, 0, -26, 0.8)


def money(c, a, t):
    for i in range(3):
        c.save(); c.translate(0, 26 - i * 22); c.rotate(-5 + i * 5)
        shape(c, rrect(-94, -42, 188, 84, 9), a.get("color") or "#6fce7a", 0.05)
        shape(c, oval(0, 0, 26), "#b9f2bd", 0, 5)
        c.restore()
    put_face(c, a, t, 0, -14, 0.8)


def trophy(c, a, t):
    for s in (-1, 1):
        c.drawPath(smooth([(s * 48, -74), (s * 96, -70), (s * 84, -10), (s * 38, 2)], False), stroke(22))
        c.drawPath(smooth([(s * 48, -74), (s * 96, -70), (s * 84, -10), (s * 38, 2)], False), stroke(9, "#ffc93c"))
    shape(c, smooth([(-62, -98), (62, -98), (50, 14), (0, 44), (-50, 14)]), "#ffc93c")
    shape(c, rrect(-10, 32, 20, 38, 3), "#e8a92a", 0)
    shape(c, rrect(-48, 66, 96, 30, 6), "#6b4326")
    put_face(c, a, t, 0, -40, 0.9)


def skull(c, a, t):
    k = a.get("color") or "#f7f5ee"
    shape(c, rrect(-42, 26, 84, 56, 14), k)
    for x in (-18, 0, 18):
        c.drawPath(poly([(x, 52), (x, 80)], False), stroke(5))
    shape(c, oval(0, -22, 80, 72), k)
    for s in (-1, 1):
        c.drawPath(oval(s * 32, -16, 21, 24), fill(INK))
        c.drawPath(oval(s * 32 + 5 * math.sin(t * 5), -14, 6), fill("#ff4d4d"))
    c.drawPath(poly([(0, 8), (-10, 26), (10, 26)]), fill(INK))


def brain(c, a, t):
    k = a.get("color") or "#ff9ab8"
    p = 1 + 0.04 * math.sin(t * 8)
    c.save(); c.scale(p, 2 - p)
    shape(c, smooth([(-94, 10), (-96, -48), (-56, -84), (0, -78), (56, -84), (96, -48), (94, 10), (62, 56), (0, 50), (-62, 56)]), k)
    c.drawPath(smooth([(0, -74), (8, -50), (-6, -30)], False), stroke(5, mix(k, -0.35)))
    for s in (-1, 1):
        c.drawPath(smooth([(s * 76, -40), (s * 50, -58), (s * 34, -44), (s * 48, -34)], False), stroke(5, mix(k, -0.35)))
        c.drawPath(smooth([(s * 80, 20), (s * 62, 36), (s * 40, 34)], False), stroke(5, mix(k, -0.35)))
    c.restore()
    put_face(c, a, t, 0, 0, 0.95)


def banana(c, a, t):
    shape(c, smooth([(-66, -96), (-40, -100), (-26, -20), (24, 40), (92, 50), (92, 78), (10, 96), (-62, 40), (-80, -40)]), a.get("color") or "#ffdf3f")
    put_face(c, a, t, -30, 20, 0.62)


def fish(c, a, t):
    k = a.get("color") or "#ff8c42"
    w = math.sin(t * 9) * 12
    shape(c, poly([(58, 0), (112, -44 + w), (104, 0), (112, 44 + w)]), mix(k, -0.1), 0)
    shape(c, smooth([(-100, 0), (-50, -62), (40, -46), (76, 0), (40, 46), (-50, 62)]), k)
    put_face(c, a, t, -28, 0, 0.8)


def shark(c, a, t):
    k = a.get("color") or "#7d93b8"
    w = math.sin(t * 7) * 10
    shape(c, poly([(-6, -44), (34, -108), (48, -36)]), k)
    shape(c, poly([(96, 0), (140, -54 + w), (128, 0), (140, 42 + w)]), k, 0)
    body = smooth([(-130, 6), (-60, -58), (60, -44), (120, 0), (50, 44), (-60, 52)])
    shape(c, body, k)
    c.save(); c.clipPath(body, skia.ClipOp.kIntersect, True)
    c.drawPath(oval(-30, 66, 110, 40), fill("#f1f5ff"))
    c.restore(); c.drawPath(body, stroke())
    put_face(c, dict(a, face=a.get("face", "smug")), t, -56, -4, 0.85)


def tv(c, a, t):
    for s in (-1, 1):
        c.drawPath(poly([(0, -70), (s * 40, -116)], False), stroke(8))
    shape(c, rrect(-100, -74, 200, 150, 20), a.get("color") or "#8a5cff")
    shape(c, rrect(-82, -58, 164, 118, 12), a.get("screen", "#c5f0ff"), 0, 5)
    put_face(c, a, t, 0, 0, 1.2)


def robot(c, a, t):
    k = a.get("color") or "#9fb4d8"
    c.drawPath(poly([(0, -78), (0, -106)], False), stroke(8))
    shape(c, oval(0, -110, 11), "#ff4d5e" if int(t * 3) % 2 else "#ffc93c", 0, 5)
    for s in (-1, 1):
        limb(c, [(s * 44, 30), (s * 74, 40 + 8 * math.sin(t * 6)), (s * 80, 14)], 13, mix(k, -0.2))
        limb(c, [(s * 22, 70), (s * 22, 98)], 14, mix(k, -0.2))
    shape(c, rrect(-46, 6, 92, 74, 12), k)
    shape(c, rrect(-68, -78, 136, 88, 22), k)
    put_face(c, dict(a, face=a.get("face", "blank")), t, 0, -34, 0.98)


def ghost(c, a, t):
    pts = [(-66, 92), (-70, -40), (-40, -104), (40, -104), (70, -40), (66, 92)]
    pts += [(44 - i * 22, (64 if i % 2 else 100) + 5 * math.sin(t * 6 + i)) for i in range(5)]
    shape(c, smooth(pts), a.get("color") or "#f6f3ff")
    put_face(c, dict(a, face=a.get("face", "shocked")), t, 0, -30, 1.05)


def alarm(c, a, t):
    j = math.sin(t * 50) * 3
    c.save(); c.translate(j, 0)
    for s in (-1, 1):
        shape(c, oval(s * 50, -72, 26, 22), "#ffc93c", 0)
        c.drawPath(poly([(s * 42, 66), (s * 58, 92)], False), stroke(13))
    shape(c, oval(0, 0, 82), a.get("color") or "#ff5d5d")
    shape(c, oval(0, 0, 63), "#ffffff", 0, 5)
    if a.get("face"):
        put_face(c, a, t, 0, 0, 0.95)
    else:
        c.drawPath(poly([(0, 0), (0, -40)], False), stroke(8)); c.drawPath(poly([(0, 0), (28, 14)], False), stroke(8))
    c.restore()


def mountain(c, a, t):
    shape(c, poly([(-140, 98), (-14, -112), (140, 98)]), a.get("color") or "#8b93b8")
    shape(c, poly([(-52, -48), (-14, -112), (32, -48), (12, -30), (-10, -50), (-30, -28)]), "#ffffff", 0)
    put_face(c, a, t, 0, 26, 1.1)


def island(c, a, t):
    shape(c, smooth([(-150, 96), (-110, 14), (0, -24), (110, 14), (150, 96)]), a.get("color") or "#6fcf4c")


def box_of(c, a, t):
    k = a.get("color") or "#c99a62"
    shape(c, rrect(-84, -60, 168, 150, 8), k)
    c.drawRect(skia.Rect.MakeXYWH(-14, -57, 28, 42), fill(mix(k, 0.35)))
    put_face(c, a, t, 0, 22, 1.1)


def blob(c, a, t):
    q = 5 * math.sin(t * 6)
    shape(c, smooth([(-88 - q, 92), (-84, 10 + q), (-46, -78 - q), (46, -78 - q), (84, 10 + q), (88 + q, 92)]), a.get("color") or "#b06bff")
    shine(c, -38, -44, 15, 9)
    put_face(c, dict(a, face=a.get("face", "happy")), t, 0, 0, 1.15)


PROPS = {
    "person": person, "crowd": crowd, "earth": earth, "moon": ball_of("#d9dbe6", craters=True), "planet": ball_of("#ff9a5c"),
    "sun": ball_of("#ffd23b", rays=True), "ball": ball_of("#ff5d5d"), "balloon": balloon, "house": house, "building": building,
    "tree": tree, "cloud": cloud, "puff": puff, "fireball": fireball, "phone": phone, "toaster": toaster, "car": car,
    "cat": pet("cat"), "dog": pet("dog"), "bear": pet("bear"), "duck": bird("duck"), "chicken": bird("chicken"),
    "pigeon": bird("pigeon"), "rocket": rocket, "ufo": ufo, "toilet": toilet, "fridge": fridge, "pizza": pizza,
    "burger": burger, "money": money, "trophy": trophy, "skull": skull, "brain": brain, "banana": banana, "fish": fish,
    "shark": shark, "tv": tv, "robot": robot, "ghost": ghost, "alarm": alarm, "mountain": mountain, "island": island,
    "box": box_of, "blob": blob,
}
FACES = ["happy", "smug", "shocked", "sad", "angry", "dead", "blank", "crying", "crazy"]


# ---------------------------------------------------------------- backgrounds (1080 x 1920)
def bands(c, cols):
    h = 1920 / len(cols)
    for i, k in enumerate(cols):
        c.drawRect(skia.Rect.MakeXYWH(-200, i * h - (300 if i == 0 else 0), 1480, h + 2 + (300 if i in (0, len(cols) - 1) else 0)), fill(k))


def clouds(c, t, col="#ffffff", ys=((250, 1.5), (560, 1.1), (840, 1.3))):
    for i, (y, s) in enumerate(ys):
        c.save(); c.translate((i * 520 + t * (16 + 9 * i)) % 1500 - 200, y); c.scale(s, s)
        cloud(c, {"color": col}, t); c.restore()


def sky(c, t): bands(c, ["#2f8cf5", "#46a0fb", "#64b5ff", "#8bcaff", "#b2deff"]); clouds(c, t)
def sunset(c, t): bands(c, ["#5b3a8e", "#a4478f", "#e8607a", "#ff8d5c", "#ffbf5e"]); clouds(c, t, "#ffd9c2")


def space(c, t, cols=("#0b0c2a", "#10123a", "#17184b")):
    bands(c, cols)
    r = random.Random(4)
    for i in range(70):
        x, y, s = r.uniform(0, 1080), r.uniform(0, 1920), r.uniform(2, 7)
        c.drawPath(oval(x, y, s * (0.7 + 0.3 * math.sin(t * 3 + i))), fill("#ffffff", 0.85))
    for i in range(7):
        x, y, s = r.uniform(60, 1020), r.uniform(100, 1800), r.uniform(12, 22)
        pts = [((s if k % 2 == 0 else s * 0.45) * math.sin(k * math.pi / 5) + x, -(s if k % 2 == 0 else s * 0.45) * math.cos(k * math.pi / 5) + y) for k in range(10)]
        c.drawPath(poly(pts), fill("#ffffff"))


def ground(c, col, y=1420):
    c.drawRect(skia.Rect.MakeLTRB(-200, y, 1280, 2300), fill(col))
    c.drawRect(skia.Rect.MakeLTRB(-200, y, 1280, y + 40), fill(mix(col, 0.18)))
    c.drawPath(poly([(-200, y), (1280, y)], False), stroke(9))


def ocean(c, t):
    sky(c, t)
    ground(c, "#1467c9", 1180)
    for i in range(9):
        y, x = 1260 + i * 85, (i * 377 + t * 60 * (1 if i % 2 else -1)) % 1300 - 150
        c.drawPath(smooth([(x, y), (x + 60, y - 18), (x + 130, y + 8), (x + 220, y - 6)], False), stroke(9, "#e9f7ff"))


def field(c, t): sky(c, t); ground(c, "#5cc04d")
def desert(c, t): bands(c, ["#ff9f5a", "#ffb56b", "#ffcb80", "#ffdf9c"]); ground(c, "#eec077")
def hell(c, t):
    bands(c, ["#2a0713", "#55101b", "#8f1c1f", "#d13d22"]); ground(c, "#3a0d12")
    for i in range(6):
        c.save(); c.translate(90 + i * 185, 1440); c.scale(0.9, 0.9 + 0.25 * math.sin(t * 7 + i * 2)); fireball(c, {}, t + i); c.restore()


def city(c, t, night=False):
    space(c, t) if night else sky(c, t)
    r = random.Random(9)
    for i in range(9):
        h, x = r.uniform(380, 820), -60 + i * 135
        k = "#2b2f5c" if night else ["#8fa6e8", "#a48fe0", "#7fc1d8"][i % 3]
        c.drawRect(skia.Rect.MakeLTRB(x, 1420 - h, x + 128, 1420), fill(k)); c.drawPath(poly([(x, 1420), (x, 1420 - h), (x + 128, 1420 - h), (x + 128, 1420)], False), stroke(7))
        for w in range(int(h // 75)):
            for q in range(3):
                lit = r.random() < 0.55
                c.drawRect(skia.Rect.MakeXYWH(x + 18 + q * 34, 1450 - h + w * 72, 22, 32), fill("#ffe27a" if night and lit else mix(k, 0.4 if lit else -0.15)))
    ground(c, "#4a4e66")
    for i in range(5):
        c.drawRect(skia.Rect.MakeXYWH(-20 + i * 250, 1640, 130, 20), fill("#ffe27a"))


def room(c, t, wall="#ffd9a8", stripe="#ffcf94", floor="#b9794a"):
    bands(c, [wall])
    for i in range(0, 12, 2):
        c.drawRect(skia.Rect.MakeXYWH(i * 100 - 20, -200, 100, 1700), fill(stripe))
    shape(c, rrect(690, 330, 270, 330, 10), "#9fe0ff", 0, 12)
    c.drawPath(poly([(825, 330), (825, 660)], False), stroke(8)); c.drawPath(poly([(690, 495), (960, 495)], False), stroke(8))
    ground(c, floor)


def classroom(c, t):
    room(c, t, "#d5efe0", "#c8e8d5", "#c79a63")
    shape(c, rrect(90, 280, 900, 470, 14), "#2f6b4f", 0, 16)


def burst(c, t, a="#ffd23b", b="#ffb52e"):
    """Spinning rays, for punchlines."""
    c.drawRect(skia.Rect.MakeLTRB(-300, -300, 1400, 2300), fill(a))
    c.save(); c.translate(540, 900); c.rotate(t * 14)
    for i in range(12):
        c.rotate(30); c.drawPath(poly([(0, 0), (-210, -1700), (210, -1700)]), fill(b))
    c.restore()


BACKGROUNDS = {
    "sky": sky, "sunset": sunset, "space": space, "ocean": ocean, "field": field, "desert": desert, "hell": hell, "city": city,
    "city_night": lambda c, t: city(c, t, True), "room": room, "classroom": classroom,
    "kitchen": lambda c, t: room(c, t, "#c9ecf5", "#bbe4ef", "#e3e6ee"), "bedroom": lambda c, t: room(c, t, "#c7b6f2", "#bcaaec", "#7c5a9e"),
    "burst_yellow": burst, "burst_red": lambda c, t: burst(c, t, "#ff5d5d", "#f04747"),
    "burst_blue": lambda c, t: burst(c, t, "#4db2ff", "#379df0"), "burst_purple": lambda c, t: burst(c, t, "#9a6bff", "#8755f0"),
}
