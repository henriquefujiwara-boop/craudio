"""People as chunky online-game avatars: stiff one-piece limbs, a rounded head with a flat printed face, big chunky hair,
and outfits with real layers. All shapes are our own; nothing is copied from Roblox (no logo, no faces, no items from its catalog).

A person's look (all optional): "outfit": hoodie, jacket, tee, shirt. "hair_style": short, spiky, curly, long, ponytail.
"inner": color under a jacket. "stripe": color of a chest stripe. "hat", "glasses", "headphones": color, "backpack": color.
"""
import math


def build(S, c, key, spec):
    """Fill Char c with body parts. S is the scene3d module (box, empty, mat)."""
    import bpy
    box, empty = S["box"], S["empty"]
    sk, sh, pa = spec.get("skin", "#f1c27d"), spec.get("shirt", "#3a86ff"), spec.get("pants", "#22223b")
    shoe, hair = spec.get("shoes", "#f4f4f6"), spec.get("hair")
    outfit = spec.get("outfit") or ("hoodie", "tee", "jacket", "shirt")[sum(map(ord, key)) % 4]
    style = spec.get("hair_style", "short")

    pack = spec.get("backpack")
    pack = pack if isinstance(pack, str) else "#2f9e44"

    def shade(h, k):
        v = [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        return "#" + "".join(f"{max(0, min(255, round(x * k))):02x}" for x in v)

    def loft(name, rings, loc, color, parent, n=2.8, seg=36, **mk):
        """Smooth stack of rounded-square rings [(z, half width, half depth, y shift)]."""
        vs, fs = [], []
        for z, rx, ry, *dy in rings:
            for i in range(seg):
                a = 2 * math.pi * i / seg
                p = lambda v: math.copysign(abs(v) ** (2 / n), v)
                vs.append((rx * p(math.cos(a)), ry * p(math.sin(a)) + (dy[0] if dy else 0), z))
        for r in range(len(rings) - 1):
            for i in range(seg):
                j = (i + 1) % seg
                fs.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
        fs.append(tuple(reversed(range(seg))))
        fs.append(tuple(range((len(rings) - 1) * seg, len(rings) * seg)))
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs, [], fs)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.append(S["mat"](color, **mk))
        for q in me.polygons:
            q.use_smooth = len(q.vertices) == 4
        o.parent, o.location = parent, loc
        return o

    def flat(name, pts, loc, color, parent, **mk):
        """Thin printed shape on the face, drawn from points in the X-Z plane."""
        k, d = len(pts), 0.012
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, -d, z) for x, z in pts] + [(x, d, z) for x, z in pts], [],
                       [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)])
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.append(S["mat"](color, **mk))
        o.parent, o.location = parent, loc
        return o

    def tilt(o, x=0.0, y=0.0, z=0.0):
        o.rotation_euler = (x, y, z)
        return o

    oval = lambda rx, rz: [(rx * math.cos(a * math.pi / 12), rz * math.sin(a * math.pi / 12)) for a in range(24)]
    c.root = empty(f"{key}_root", (0, 0, 0))
    c.hips = empty(f"{key}_hips", (0, 0, 0.98), c.root)
    c.hip_z, c.face_y, c.face_h, c.size, c.thing, c.stiff = 0.98, -0.425, 2.4, float(spec.get("size", 1)), False, 0.3
    # legs: one straight block each, split into trousers and shoe
    c.legs, c.shins = [], []
    for s in (-1, 1):
        j = empty(f"{key}_leg{s}", (s * 0.252, 0, 0), c.hips)
        box(f"{key}_thigh{s}", (0.495, 0.5, 0.5), (0, 0, 0.0), pa, j, bevel=0.03, origin_top=True)
        k = empty(f"{key}_knee{s}", (0, 0, -0.47), j)
        box(f"{key}_shin{s}", (0.49, 0.49, 0.36), (0, 0, 0.02), pa, k, bevel=0.03, origin_top=True)
        box(f"{key}_shoe{s}", (0.51, 0.6, 0.17), (0, -0.045, -0.4), shoe, k, bevel=0.05)
        box(f"{key}_sole{s}", (0.53, 0.63, 0.06), (0, -0.045, -0.48), shade(shoe, 0.72), k, bevel=0.02)
        c.legs.append(j)
        c.shins.append(k)
    c.torso = empty(f"{key}_torso", (0, 0, 0), c.hips)
    inner = spec.get("inner", "#f1f3f5")
    box(f"{key}_body", (1.0, 0.5, 1.0), (0, 0, 0.5), inner if outfit == "jacket" else sh, c.torso, bevel=0.035)
    dark = shade(sh, 0.72)
    if outfit == "hoodie":
        loft(f"{key}_hood", [(0, .40, .33), (.10, .47, .40), (.2, .43, .36), (.22, .36, .3)], (0, .07, .93), dark, c.torso)
        box(f"{key}_pocket", (.6, .06, .28), (0, -.26, .24), dark, c.torso, bevel=.03)
        box(f"{key}_hem", (1.03, .53, .1), (0, 0, .05), dark, c.torso, bevel=.03)
        for s in (-1, 1):
            box(f"{key}_cord{s}", (.035, .035, .26), (s * .12, -.265, .78), "#f8f9fa", c.torso, bevel=.012)
    elif outfit == "jacket":
        for s in (-1, 1):
            box(f"{key}_flap{s}", (.36, .57, 1.02), (s * .335, 0, .5), sh, c.torso, bevel=.035)
            tilt(box(f"{key}_lapel{s}", (.13, .05, .4), (s * .2, -.29, .8), dark, c.torso, bevel=.02), 0, s * .3)
        box(f"{key}_back", (1.0, .1, 1.02), (0, .24, .5), sh, c.torso, bevel=.03)
        box(f"{key}_belt", (.98, .52, .08), (0, 0, .04), "#3b2a20", c.torso, bevel=.02)
    elif outfit == "shirt":
        for s in (-1, 1):
            tilt(box(f"{key}_collar{s}", (.24, .08, .13), (s * .13, -.25, .95), shade(sh, 1.25), c.torso, bevel=.02), 0, s * .45)
        for i in range(3):
            box(f"{key}_btn{i}", (.045, .03, .045), (0, -.26, .72 - i * .22), "#f8f9fa", c.torso, bevel=.012)
    if outfit == "tee" or spec.get("stripe"):
        box(f"{key}_stripe", (1.012, .512, .2), (0, 0, .58), spec.get("stripe", shade(sh, 1.35)), c.torso, bevel=.03)
    if spec.get("backpack"):
        box(f"{key}_pack", (.72, .32, .78), (0, .4, .52), pack, c.torso, bevel=.09)
        for s in (-1, 1):
            box(f"{key}_strap{s}", (.1, .56, .8), (s * .32, -.0, .62), shade(pack, .75), c.torso, bevel=.02)
    # arms: straight blocks flush with the body; sleeve on top, hand below
    c.arms, c.fores = [], []
    long_sleeve = outfit in ("hoodie", "jacket") and spec.get("sleeves", True)
    for s in (-1, 1):
        j = empty(f"{key}_arm{s}", (s * 0.752, 0, 0.93), c.torso)
        box(f"{key}_upper{s}", (.49, .5, .5), (0, 0, .07), sh, j, bevel=.035, origin_top=True)
        k = empty(f"{key}_elbow{s}", (0, 0, -.4), j)
        box(f"{key}_fore{s}", (.485, .49, .34), (0, 0, .03), sh if long_sleeve else sk, k, bevel=.03, origin_top=True)
        if long_sleeve:
            box(f"{key}_cuff{s}", (.51, .52, .08), (0, 0, -.3), dark, k, bevel=.02)
        box(f"{key}_hand{s}", (.48, .485, .27), (0, 0, -.44), sk, k, bevel=.05)
        c.arms.append(j)
        c.fores.append(k)
    c.neck = empty(f"{key}_neck", (0, 0, 1.0), c.torso)
    R = .43
    c.head = loft(f"{key}_head", [(-.40, .27, .27), (-.385, .34, .34), (-.34, .405, .405), (-.27, R, R), (.27, R, R),
                                  (.34, .405, .405), (.385, .34, .34), (.40, .27, .27)], (0, 0, .42), sk, c.neck)
    H = c.head
    # printed face
    f = c.face_y
    c.eyes, c.brows = [], []
    for s in (-1, 1):
        e = flat(f"{key}_eye{s}", oval(.066, .105), (s * .17, f - .012, .05), "#14141a", H, rough=.95)
        flat(f"{key}_glint{s}", oval(.022, .032), (.022, -.016, .042), "#ffffff", e, emit=1.2)
        if style in ("long", "ponytail"):
            tilt(box(f"{key}_lash{s}", (.07, .02, .022), (s * .07, -.004, .075), "#14141a", e), 0, -s * .5)
        c.eyes.append(e)
        c.brows.append(box(f"{key}_brow{s}", (.17, .03, .038), (s * .17, f, .2), shade(hair or "#2b1d14", .6), H, bevel=.01))
    smile = [(-.15, .03), (.15, .03)] + [(.15 * math.cos(a * math.pi / 14), .03 - .075 * math.sin(a * math.pi / 14)) for a in range(1, 14)]
    c.mouth = flat(f"{key}_mouth", smile, (0, f - .012, -.16), "#4a1420", H, rough=.9)
    flat(f"{key}_teeth", [(-.115, .022), (.115, .022), (.1, -.002), (-.1, -.002)], (0, -.014, 0), "#ffffff", c.mouth)
    # hair in big solid chunks
    if hair:
        hi, hat = shade(hair, 1.18), spec.get("hat")
        loft(f"{key}_hair", [(-.12, .455, .30, .17), (.10, .47, .33, .15), (.24, .475, .46, .02), (.36, .455, .455), (.44, .37, .37), (.47, .24, .24)],
             (0, .015, 0), hair, H)
        if style == "curly":
            for i in range(26):
                a, ring = i * 2.4, i / 25
                r = .43 * math.sqrt(ring)
                x, y = r * math.cos(a), r * math.sin(a) + .03
                z = .47 - .28 * ring if not hat else .2
                q = .13 + .02 * (i % 3)
                loft(f"{key}_curl{i}", [(-q, q * .4, q * .4), (-q * .6, q * .85, q * .85), (0, q, q), (q * .6, q * .85, q * .85), (q, q * .4, q * .4)],
                     (x, y, z), hair if i % 3 else hi, H, n=2, seg=12)
        elif style == "spiky" and not hat:
            for i, (x, y, rx, ry, l) in enumerate([(-.3, -.12, .3, -.6, .36), (-.12, -.2, .5, -.25, .42), (.08, -.2, .5, .2, .42), (.28, -.12, .3, .6, .36),
                                                   (-.22, .15, -.3, -.45, .4), (.02, .1, -.15, .05, .46), (.24, .15, -.3, .45, .4)]):
                tilt(box(f"{key}_spike{i}", (.24, .24, l), (x, y, .47), hair if i % 2 else hi, H, bevel=.06), rx, ry, .5)
        if style != "curly":                             # swept fringe
            for i, (x, w, dz, t) in enumerate([(-.32, .24, -.05, .25), (-.13, .25, .0, .32), (.07, .26, .03, .35), (.29, .28, -.02, -.3)]):
                tilt(box(f"{key}_fringe{i}", (w, .13, .22), (x, -.415 + .05 * (abs(x) > .25), .27 + dz), hi if i % 2 else hair, H, bevel=.045), .12, t)
            for s in (-1, 1):
                box(f"{key}_side{s}", (.09, .28, .34 if style == "short" else .5), (s * .45, -.05, .08 if style == "short" else 0), hair, H, bevel=.035)
        if style == "long":
            for i, (x, l) in enumerate([(-.36, .92), (-.13, 1.02), (.12, 1.0), (.35, .9)]):
                tilt(box(f"{key}_lock{i}", (.27, .2, l), (x, .37, .2 - l / 2), hi if i % 2 else hair, H, bevel=.06), -.08, x * -.12)
            for s in (-1, 1):
                tilt(box(f"{key}_front{s}", (.15, .16, .72), (s * .455, -.2, -.14), hi, H, bevel=.05), 0, s * -.06)
        if style == "ponytail":
            loft(f"{key}_tie", [(-.06, .1, .1), (.06, .1, .1)], (0, .5, .26), sh, H, n=2)
            tilt(box(f"{key}_tail", (.26, .2, .85), (0, .62, -.12), hi, H, bevel=.08), .22)
    if spec.get("hat"):                                  # cap: dome, band, button and a curved brim
        h = spec["hat"]
        loft(f"{key}_cap", [(.2, .49, .49), (.32, .495, .495), (.44, .43, .43), (.53, .28, .28), (.55, .1, .1)], (0, .01, 0), h, H)
        loft(f"{key}_brim", [(-.025, .36, .30), (.025, .37, .31)], (0, -.52, .235), shade(h, .75), H, n=2.4)
        box(f"{key}_badge", (.2, .03, .13), (0, -.49, .36), "#ffffff", H, bevel=.02)
        loft(f"{key}_button", [(0, .06, .06), (.04, .04, .04)], (0, .01, .54), shade(h, .75), H, n=2, seg=12)
    if spec.get("glasses"):                              # open frames, so the eyes still act
        for s in (-1, 1):
            for x, z, w, t in ((0, .125, .3, .03), (0, -.125, .3, .03), (-.14, 0, .03, .27), (.14, 0, .03, .27)):
                box(f"{key}_rim{s}{x}{z}", (w, .035, t), (s * .175 + x, f - .045, .05 + z), "#1b1b22", H, bevel=.01, rough=.2)
            box(f"{key}_temple{s}", (.03, .45, .035), (s * .44, -.2, .08), "#1b1b22", H)
    if spec.get("headphones"):
        h = spec["headphones"] if isinstance(spec["headphones"], str) else "#e03131"
        for s in (-1, 1):
            tilt(loft(f"{key}_cup{s}", [(-.06, .17, .17), (.06, .15, .15)], (s * .5, 0, .02), h, H, n=2), 0, s * math.pi / 2)
        for i in range(9):
            a = math.pi * i / 8
            tilt(box(f"{key}_band{i}", (.22, .11, .06), (.53 * math.cos(a), 0, .12 + .44 * math.sin(a)), h, H, bevel=.02), 0, math.pi / 2 - a)
