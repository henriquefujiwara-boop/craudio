"""Animals and objects for scene3d.py. Each has a face, and most have little arms and legs, so every action works on them.

A builder adds its shapes to t.torso (z = 0 is the bottom of the body) and returns
(face y, face z, face size, arm x, arm z, leg x). Bodies are about 1.6 to 2.2 units tall, like the people.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def make(S):
    box, empty, mat, FPS = S.box, S.empty, S.mat, S.FPS

    def link(me, bm, smooth):
        for face in bm.faces:
            face.smooth = smooth
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        return o

    def ball(t, size, loc, col, **mk):
        me, bm = bpy.data.meshes.new("ball"), bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=0.5, matrix=Matrix.Diagonal((*size, 1)))
        o = link(me, bm, True)
        o.data.materials.append(mat(col, **mk))
        o.parent = t
        o.location = loc
        return o

    def cone(t, r1, r2, h, loc, col, rot=(0, 0, 0), n=24, **mk):
        me, bm = bpy.data.meshes.new("cone"), bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=h)
        o = link(me, bm, False)
        o.data.materials.append(mat(col, **mk))
        o.parent = t
        o.location = loc
        o.rotation_euler = rot
        return o

    def b(t, size, loc, col, bevel=0.06, **mk):
        return box("p", size, loc, col, t.torso, bevel=bevel, **mk)

    # ---- animals
    def duck(t, c):
        c = c or "#ffd43b"
        b(t, (1.0, 1.35, 0.8), (0, 0.12, 0.42), c, 0.14)
        b(t, (0.5, 0.4, 0.3), (0, 0.9, 0.72), c, 0.08)
        b(t, (0.8, 0.76, 0.76), (0, -0.4, 1.14), c, 0.15)
        b(t, (0.52, 0.36, 0.16), (0, -0.94, 0.98), "#ff922b", 0.05)
        t.wing, t.foot = c, "#ff922b"
        t.beak = True
        return -0.79, 1.2, 0.95, 0.56, 0.7, 0.22

    def chicken(t, c):
        r = duck(t, c or "#ffffff")
        for i in range(3):
            b(t, (0.14, 0.22, 0.26), (0, -0.62 + i * 0.22, 1.6 - abs(i - 1) * 0.05), "#fa5252", 0.04)
        b(t, (0.14, 0.12, 0.24), (0, -0.84, 0.78), "#fa5252", 0.04)
        return r

    def pet(kind):
        def f(t, c):
            c = c or {"cat": "#ff9f43", "dog": "#c68b59", "bear": "#8d5a3b", "cow": "#ffffff", "frog": "#51cf66"}[kind]
            b(t, (0.9, 0.7, 0.8), (0, 0.1, 0.4), c, 0.12)
            b(t, (1.12, 0.86, 0.86), (0, -0.05, 1.2), c, 0.16)
            f_y = -0.49
            if kind != "frog":
                b(t, (0.42, 0.1, 0.24), (0, -0.5, 1.02), "#fff4e6" if kind != "cow" else "#ffc9c9", 0.05)
                b(t, (0.16, 0.08, 0.1), (0, -0.56, 1.13), "#2b1d1d", 0.03)
            if kind == "cat":
                for s in (-1, 1):
                    cone(t.torso, 0.2, 0.02, 0.36, (s * 0.38, -0.02, 1.76), c, n=4, rot=(0, 0, 0.78))
            elif kind == "dog":
                for s in (-1, 1):
                    b(t, (0.16, 0.36, 0.62), (s * 0.62, -0.02, 1.2), "#7a4a2a", 0.05)
            elif kind == "bear":
                for s in (-1, 1):
                    b(t, (0.32, 0.18, 0.3), (s * 0.44, 0, 1.68), c, 0.08)
            elif kind == "cow":
                b(t, (0.36, 0.05, 0.34), (0.34, -0.47, 1.42), "#343a40", 0.04)
                b(t, (0.4, 0.74, 0.36), (-0.3, 0.1, 0.5), "#343a40", 0.05)
                for s in (-1, 1):
                    cone(t.torso, 0.09, 0.01, 0.3, (s * 0.4, 0, 1.76), "#ffe8cc")
            elif kind == "frog":
                for s in (-1, 1):
                    b(t, (0.36, 0.36, 0.3), (s * 0.3, -0.18, 1.7), c, 0.1)
            if kind in ("cat", "dog"):
                b(t, (0.16, 0.7, 0.16), (0, 0.72, 0.6), c, 0.05).rotation_euler = (0.7, 0, 0)
            t.wing = c
            return f_y, 1.27, 1.05, 0.52, 0.72, 0.24
        return f

    def shark(t, c):
        c = c or "#748ffc"
        ball(t.torso, (1.2, 2.6, 1.1), (0, 0.3, 0.75), c, rough=0.4)
        ball(t.torso, (1.0, 2.3, 0.7), (0, 0.2, 0.52), "#f1f3f5")
        cone(t.torso, 0.4, 0.02, 0.8, (0, 0.4, 1.5), c, rot=(-0.4, 0, 0), n=4)
        cone(t.torso, 0.5, 0.02, 0.9, (0, 1.75, 0.95), c, rot=(-0.9, 0, 0), n=4)
        t.wing = c
        return -0.9, 0.88, 1.0, 0.6, 0.7, 0.24

    # ---- food and things
    def toaster(t, c):
        b(t, (1.7, 0.95, 1.1), (0, 0, 0.55), c or "#ff6b6b", 0.18, rough=0.3)
        for x in (-0.36, 0.36):
            b(t, (0.56, 0.2, 0.6), (x, 0.05, 1.22), "#e8a35c", 0.07)
        b(t, (0.12, 0.24, 0.14), (0.9, 0, 0.75), "#343a40", 0.03)
        return -0.485, 0.62, 1.15, 0.86, 0.65, 0.42

    def fridge(t, c):
        c = c or "#dee2e6"
        b(t, (1.4, 1.0, 2.3), (0, 0, 1.15), c, 0.08, rough=0.3)
        b(t, (1.42, 1.02, 0.04), (0, 0, 1.62), "#868e96", 0)
        for z in (1.95, 1.2):
            b(t, (0.08, 0.1, 0.44), (0.52, -0.55, z), "#495057", 0.02)
        return -0.51, 1.05, 1.1, 0.72, 1.2, 0.38

    def phone(t, c):
        b(t, (1.15, 0.22, 2.1), (0, 0, 1.05), c or "#343a40", 0.09, rough=0.2)
        b(t, (0.98, 0.03, 1.8), (0, -0.115, 1.07), "#74c0fc", 0.01, emit=0.7)
        return -0.14, 1.2, 1.15, 0.58, 0.95, 0.3

    def tv(t, c):
        b(t, (2.0, 0.7, 1.4), (0, 0, 0.7), c or "#7950f2", 0.12)
        b(t, (1.66, 0.05, 1.08), (0, -0.35, 0.72), "#c5f6fa", 0.02, emit=0.5)
        for s in (-1, 1):
            b(t, (0.06, 0.06, 0.7), (s * 0.26, 0, 1.68), "#343a40", 0).rotation_euler = (0, s * 0.5, 0)
        return -0.39, 0.75, 1.5, 1.02, 0.7, 0.5

    def toilet(t, c):
        c = c or "#ffffff"
        b(t, (1.2, 0.5, 1.0), (0, 0.55, 1.35), c, 0.08, rough=0.15)
        ball(t.torso, (1.3, 1.6, 1.1), (0, -0.1, 0.55), c, rough=0.15)
        b(t, (1.24, 1.3, 0.14), (0, -0.15, 0.95), "#e7f5ff", 0.06)
        return -0.88, 0.52, 0.95, 0.66, 0.6, 0.3

    def burger(t, c):
        ball(t.torso, (1.8, 1.8, 0.7), (0, 0, 0.3), "#e8a14d")
        cone(t.torso, 0.96, 0.96, 0.26, (0, 0, 0.55), "#6b3a1e", n=32)
        b(t, (1.75, 1.75, 0.08), (0, 0, 0.72), "#ffd43b", 0.02)
        cone(t.torso, 1.0, 1.0, 0.1, (0, 0, 0.8), "#69db7c", n=14)
        ball(t.torso, (1.85, 1.85, 1.35), (0, 0, 0.98), "#f0ab55")
        for x, y in ((-0.3, -0.35), (0.25, -0.2), (0, 0.2), (0.45, 0.2), (-0.45, 0.15)):
            b(t, (0.12, 0.08, 0.06), (x, y, 1.6), "#fff3bf", 0.02)
        return -0.93, 1.08, 1.1, 0.88, 0.75, 0.4

    def pizza(t, c):
        o = cone(t.torso, 1.1, 1.1, 0.24, (0, 0, 0.85), "#ffd43b", n=3, rot=(math.radians(90), math.radians(180), 0))
        o.scale = (1, 1.15, 1)
        b(t, (2.1, 0.4, 0.34), (0, 0, 1.55), "#d9934a", 0.12)
        for x, z in ((-0.5, 1.2), (0.5, 1.18), (0, 0.42)):
            cone(t.torso, 0.17, 0.17, 0.08, (x, -0.13, z), "#fa5252", rot=(math.radians(90), 0, 0))
        return -0.17, 0.95, 0.9, 0.62, 0.9, 0.16

    def banana(t, c):
        for i in range(7):
            a = (i - 3) * 0.32
            b(t, (0.56 - abs(i - 3) * 0.07, 0.56 - abs(i - 3) * 0.07, 0.42), (0.55 - 0.75 * math.cos(a), 0, 1.0 + 1.05 * math.sin(a)),
              "#ffe066" if 0 < i < 6 else "#7a5c1e", 0.1).rotation_euler = (0, a * 0.8, 0)
        return -0.29, 1.05, 0.85, 0.3, 0.8, 0.2

    def car(t, c):
        c = c or "#ff4d6d"
        b(t, (2.6, 1.3, 0.62), (0, 0, 0.55), c, 0.14, rough=0.25)
        b(t, (1.5, 1.14, 0.6), (-0.1, 0, 1.12), c, 0.14, rough=0.25)
        b(t, (1.2, 1.18, 0.38), (-0.1, 0, 1.14), "#a5d8ff", 0.05, rough=0.1)
        for x in (-0.8, 0.8):
            for y in (-0.62, 0.62):
                cone(t.torso, 0.34, 0.34, 0.24, (x, y, 0.26), "#212529", rot=(math.radians(90), 0, 0))
        t.limbs = False
        return -0.66, 0.62, 0.95, 0, 0, 0

    def rocket(t, c):
        cone(t.torso, 0.62, 0.62, 1.5, (0, 0, 1.15), c or "#f1f3f5", rough=0.3)
        cone(t.torso, 0.62, 0.03, 0.95, (0, 0, 2.37), "#fa5252")
        for i in range(3):
            a = i * 2.09 + 0.5
            b(t, (0.12, 0.6, 0.7), (0.66 * math.sin(a), 0.66 * math.cos(a), 0.5), "#fa5252", 0.03).rotation_euler = (0, 0, -a)
        cone(t.torso, 0.34, 0.02, 0.9, (0, 0, -0.05), "#ffa94d", rot=(math.pi, 0, 0), emit=5)
        t.limbs = False
        return -0.63, 1.3, 0.95, 0, 0, 0

    def ufo(t, c):
        ball(t.torso, (1.1, 1.1, 1.0), (0, 0, 0.75), "#a5f3fc", rough=0.1)
        ball(t.torso, (3.0, 3.0, 0.7), (0, 0, 0.45), c or "#9775fa", rough=0.25)
        for i in range(10):
            a = i * math.pi / 5
            ball(t.torso, (0.2, 0.2, 0.2), (1.35 * math.sin(a), 1.35 * math.cos(a), 0.45), "#ffe066", emit=5)
        t.limbs = False
        return -0.56, 0.92, 0.8, 0, 0, 0

    LAND = "#51cf66"

    def earth(t, c):
        ball(t.torso, (2.2, 2.2, 2.2), (0, 0, 1.1), "#228be6", rough=0.35)
        for lon, lat, r in ((-55, 30, 0.5), (-70, 0, 0.32), (-48, -28, 0.42), (50, 38, 0.55), (62, -6, 0.42), (28, 62, 0.4),
                            (120, 20, 0.6), (170, -20, 0.5), (-140, 30, 0.55), (-20, 70, 0.3), (35, -45, 0.28)):
            a, e = math.radians(lon), math.radians(lat)
            p = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            o = ball(t.torso, (r * 1.7, r * 1.5, 0.24), Vector((0, 0, 1.1)) + p * 1.03, LAND)
            o.rotation_mode = "XYZ"
            o.rotation_euler = p.to_track_quat("Z", "Y").to_euler()
        return -1.12, 1.15, 1.25, 1.05, 1.0, 0.45

    def globe(col, rays=False, craters=False, emit=0.0):
        def f(t, c):
            ball(t.torso, (2.0, 2.0, 2.0), (0, 0, 1.0), c or col, emit=emit)
            if rays:
                for i in range(10):
                    a = i * math.pi / 5
                    cone(t.torso, 0.24, 0.02, 0.5, (1.28 * math.sin(a), 0, 1 + 1.28 * math.cos(a)), "#ffa94d", rot=(0, a, 0), n=4, emit=1.5)
            if craters:
                for x, z, r in ((-0.5, 1.55, 0.3), (0.55, 0.5, 0.36), (-0.45, 0.4, 0.22), (0.45, 1.6, 0.18)):
                    y = -math.sqrt(max(0, 1 - x * x - (z - 1) ** 2))
                    o = ball(t.torso, (r * 1.5, r * 1.5, 0.08), (x, y, z), "#adb5bd")
                    o.rotation_euler = Vector((x, y, z - 1)).to_track_quat("Z", "Y").to_euler()
            return -1.02, 1.03, 1.2, 0.98, 0.95, 0.42
        return f

    def trophy(t, c):
        cone(t.torso, 0.34, 0.8, 1.1, (0, 0, 1.35), "#fcc419", rough=0.2)
        cone(t.torso, 0.12, 0.12, 0.5, (0, 0, 0.6), "#f59f00")
        b(t, (0.95, 0.8, 0.4), (0, 0, 0.2), "#5c3b1e", 0.05)
        return -0.7, 1.5, 0.95, 0.72, 1.4, 0.26

    def money(t, c):
        for i in range(6):
            b(t, (1.9, 0.95, 0.17), (0.04 * (-1) ** i, 0, 0.1 + i * 0.2), "#69db7c" if i % 2 else "#40c057", 0.02)
        b(t, (0.42, 1.0, 1.24), (0, 0, 0.6), "#fff3bf", 0.02)
        return -0.52, 0.62, 1.0, 0.96, 0.6, 0.45

    def ghost(t, c):
        ball(t.torso, (1.5, 1.2, 1.9), (0, 0, 1.25), c or "#f8f0fc", emit=0.25)
        for i in range(5):
            cone(t.torso, 0.24, 0.05, 0.6, (-0.5 + i * 0.25, 0, 0.32 + 0.05 * (i % 2)), c or "#f8f0fc", rot=(math.pi, 0, 0), emit=0.25)
        t.legless = True
        return -0.6, 1.4, 1.1, 0.7, 1.1, 0

    def alarm(t, c):
        cone(t.torso, 0.9, 0.9, 0.5, (0, 0, 0.95), c or "#ff6b6b", rot=(math.radians(90), 0, 0), n=40)
        cone(t.torso, 0.75, 0.75, 0.05, (0, -0.26, 0.95), "#ffffff", rot=(math.radians(90), 0, 0), n=40)
        for s in (-1, 1):
            ball(t.torso, (0.6, 0.5, 0.4), (s * 0.55, 0, 1.82), "#fcc419", rough=0.2)
        return -0.3, 0.98, 1.15, 0.88, 0.9, 0.4

    def brain(t, c):
        c = c or "#faa2c1"
        for s in (-1, 1):
            ball(t.torso, (1.05, 1.5, 1.3), (s * 0.42, 0, 0.8), c)
            for y, z, r in ((-0.35, 1.3, 0.55), (0.3, 1.35, 0.6), (-0.5, 0.95, 0.5), (0.5, 0.8, 0.6)):
                ball(t.torso, (r, r, r * 0.8), (s * 0.55, y, z), "#f783ac")
        return -0.79, 0.72, 1.0, 0.85, 0.7, 0.36

    def cube(col, lid=False):
        def f(t, c):
            c = c or col
            b(t, (1.6, 1.3, 1.5), (0, 0, 0.75), c, 0.08)
            if lid:
                b(t, (0.3, 1.32, 1.52), (0, 0, 0.75), "#f1d3a1", 0.02)
            return -0.67, 0.82, 1.2, 0.82, 0.8, 0.4
        return f

    def house(t, c):
        b(t, (2.2, 1.8, 1.6), (0, 0, 0.8), c or "#ffe8cc", 0.05)
        cone(t.torso, 1.85, 0.05, 1.1, (0, 0, 2.12), "#e8590c", n=4, rot=(0, 0, math.pi / 4))
        for x in (-0.72, 0.72):
            b(t, (0.42, 0.06, 0.42), (x, -0.9, 0.55), "#a5d8ff", 0.02, emit=0.3)
        return -0.92, 0.95, 1.15, 1.12, 0.8, 0.5

    KINDS = {"duck": duck, "chicken": chicken, "cat": pet("cat"), "dog": pet("dog"), "bear": pet("bear"), "cow": pet("cow"),
             "frog": pet("frog"), "shark": shark, "toaster": toaster, "fridge": fridge, "phone": phone, "tv": tv, "toilet": toilet,
             "burger": burger, "pizza": pizza, "banana": banana, "car": car, "rocket": rocket, "ufo": ufo, "earth": earth,
             "moon": globe("#dee2e6", craters=True), "sun": globe("#ffd43b", rays=True, emit=0.9), "planet": globe("#ff922b"),
             "trophy": trophy, "money": money, "ghost": ghost, "alarm": alarm, "brain": brain, "box": cube("#c99a62", True),
             "block": cube("#4dabf7"), "house": house}

    class Thing(S.Char):
        def __init__(self, key, spec):
            self.key, self.spec, self.thing = key, spec, True
            self.size = float(spec.get("size", 1))
            self.wing = self.foot = None
            self.limbs, self.legless, self.beak = True, False, False
            self.root = empty(f"{key}_root")
            self.hips = empty(f"{key}_hips", parent=self.root)
            self.torso = empty(f"{key}_torso", parent=self.hips)
            fy, fz, fs, ax, az, lx = KINDS[spec["kind"]](self, spec.get("color"))
            legs = self.limbs and not self.legless
            self.hip_z = 0.42 if legs else (0.25 if self.legless else 0.0)
            self.face_y, self.face_h = 0.0, self.hip_z + fz
            skin = self.wing or spec.get("limb", "#343a40")
            self.legs, self.shins, self.arms, self.fores = [], [], [], []
            for s in (-1, 1):
                j = empty(f"{key}_leg{s}", (s * lx, 0, 0.05), self.hips)
                k = empty(f"{key}_knee{s}", (0, 0, -0.2), j)
                if legs:
                    box("l", (0.17, 0.17, 0.3), (0, 0, 0.06), self.foot or skin, j, bevel=0.03, origin_top=True)
                    box("l", (0.17, 0.17, 0.24), (0, 0, 0.02), self.foot or skin, k, bevel=0.03, origin_top=True)
                    box("f", (0.32, 0.46, 0.12), (0, -0.09, -0.21), self.foot or "#f8f9fa", k, bevel=0.04)
                self.legs.append(j)
                self.shins.append(k)
                j = empty(f"{key}_arm{s}", (s * ax, 0, az), self.torso)
                k = empty(f"{key}_elbow{s}", (0, 0, -0.34), j)
                if self.limbs and self.beak:                  # a wing
                    box("w", (0.14, 0.8, 0.5), (s * 0.02, 0.2, 0.06), skin, j, bevel=0.06, origin_top=True)
                elif self.limbs:
                    box("a", (0.17, 0.17, 0.4), (0, 0, 0.03), skin, j, bevel=0.03, origin_top=True)
                    box("a", (0.17, 0.17, 0.34), (0, 0, 0.02), skin, k, bevel=0.03, origin_top=True)
                    box("h", (0.28, 0.28, 0.26), (0, 0, -0.4), self.wing or "#f8f9fa", k, bevel=0.08)
                self.arms.append(j)
                self.fores.append(k)
            self.neck = empty(f"{key}_neck", (0, 0, fz), self.torso)
            f = empty(f"{key}_face", (0, fy, 0), self.neck)
            f.scale = (fs, 1, fs)
            self.head = f
            self.eyes, self.brows = [], []
            for s in (-1, 1):
                if self.wing is None or spec["kind"] == "frog":    # white eyes on objects read better on any color
                    box("ew", (0.27, 0.03, 0.31), (s * 0.17, 0.01, 0.05), "#ffffff", f, bevel=0.08)
                e = box("e", (0.13, 0.05, 0.17), (s * 0.17, -0.02, 0.05), "#111111", f, bevel=0.05, rough=0.2)
                box("g", (0.04, 0.02, 0.05), (0.02, -0.03, 0.04), "#ffffff", e, emit=1.5)
                self.eyes.append(e)
                self.brows.append(box("b", (0.2, 0.05, 0.05), (s * 0.17, 0, 0.2), "#2b1d14", f))
            self.face_y = -0.02
            self.mouth = box("m", (0.2, 0.04, 0.06), (0, -0.01, -0.19), "#5a1622", f, bevel=0.02)
            if self.beak:                                       # the lower beak is the mouth
                self.mouth.data.materials[0] = mat("#e8590c")
                self.mouth.location = (0, -0.12, -0.31)
                self.mouth.data.transform(Matrix.Diagonal((2.1, 6.0, 1.2, 1)))
            self.ready()

    class Swarm(S.Char):
        """Many copies of one thing on a loose grid, hopping out of step. Copies share one mesh, so it stays fast."""

        def __init__(self, key, spec):
            proto = (Thing if spec.get("kind") else S.Char)(key, spec)
            bpy.context.view_layer.update()
            parts = proto.meshes()
            bpy.ops.object.select_all(action="DESELECT")
            for o in parts:
                o.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            bpy.ops.object.convert(target="MESH")
            bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
            bpy.ops.object.transform_apply()
            bpy.ops.object.join()
            one = bpy.context.active_object
            legs = proto.hip_z if proto.thing else 0.0
            one.data.transform(Matrix.Translation((0, 0, legs if proto.thing else 0.95)))
            self.key, self.spec, self.thing, self.size = key, spec, True, proto.size
            self.root, self.face_h = empty(f"{key}_swarm"), proto.face_h
            self.items = []
            n = max(2, min(90, int(spec["count"])))
            w, d = spec.get("area", [12, 6])
            cols = max(1, round(math.sqrt(n * w / max(d, 0.1))))
            rows = math.ceil(n / cols)
            for i in range(n):
                o = one if i == 0 else bpy.data.objects.new(f"{key}{i}", one.data)
                if i:
                    bpy.context.scene.collection.objects.link(o)
                o.parent = self.root
                x = ((i % cols) + 0.5) / cols - 0.5 + S.RNG.uniform(-0.3, 0.3) / cols
                y = ((i // cols) + 0.5) / rows - 0.5 + S.RNG.uniform(-0.3, 0.3) / rows
                self.items.append((o, x * w, y * d, S.RNG.uniform(0, 1), S.RNG.uniform(-0.5, 0.5)))
            self.ready()

        def pose(self, f, u, local, kinds, move):
            """drop (rain in), jump, run/walk with "to", spin, float, still. Default: small hops."""
            if move:
                self.pos = self._from.lerp(Vector((*move["to"], 0)[:3]), S.ease(local / 0.95))
            self.root.location = self.pos
            if not S.wanted(f):
                return
            S.key_all([self.root], f)
            hop, per = (1.2, 0.6) if "jump" in kinds or "panic" in kinds else (0.28, 0.42)
            t = S.loop_time(f) / FPS
            for o, x, y, r, yaw in self.items:
                q = (t / per + r) % 1
                z = 0 if "still" in kinds else hop * 4 * q * (1 - q)
                sq = 0 if "still" in kinds else -0.16 * math.exp(-(min(q, 1 - q) / 0.1) ** 2)
                rx = 0.0
                if "drop" in kinds:
                    k = (u - r * 1.1) / 0.5
                    if k < 1:
                        z, sq, rx = 11 * (1 - max(0, k) ** 2), 0, 4 * (1 - max(0, k))
                if "float" in kinds:
                    z, sq = 2.2 * math.sin(r * 40) + 0.3 * math.sin(t * 2 + r * 9), 0
                    rx = 0.4 * math.sin(t + r * 6)
                s = self.size
                o.location = (x, y, z)
                o.rotation_euler = (rx, 0, yaw + (t * 5 if "spin" in kinds else 0.25 * math.sin(t * 3 + r * 9)))
                o.scale = (s * (1 - sq * 0.5), s * (1 - sq * 0.5), s * (1 + sq))
                S.key_all([o], f)

    Thing.KINDS = list(KINDS)
    return Thing, Swarm
