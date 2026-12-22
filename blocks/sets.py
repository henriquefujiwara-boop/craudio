"""Places and effects for scene3d.py. A video can use several places: each is built once and shown only in its scenes."""
import math
import random

import bpy

SETS = ["town", "night", "city", "room", "bedroom", "kitchen", "classroom", "desert", "beach", "space", "hell", "stage"]
SKY = {  # sky color, sky strength, sun strength, sun color
    "town": ("#6cc4ff", 0.8, 2.4, (1, 0.96, 0.88)), "city": ("#8fd0ff", 0.8, 2.4, (1, 0.96, 0.88)),
    "night": ("#1d2250", 0.55, 1.15, (0.6, 0.7, 1)), "room": ("#fff1dc", 0.75, 1.7, (1, 0.95, 0.88)),
    "bedroom": ("#cdbcff", 0.55, 1.2, (0.9, 0.85, 1)), "kitchen": ("#e6faff", 0.8, 1.7, (1, 0.98, 0.94)),
    "classroom": ("#eafff2", 0.75, 1.7, (1, 0.97, 0.9)), "desert": ("#ffb86b", 0.8, 2.6, (1, 0.86, 0.65)),
    "beach": ("#5fd0ff", 0.9, 2.6, (1, 0.96, 0.85)), "space": ("#1c1f66", 0.75, 2.6, (1, 1, 1)),
    "hell": ("#4a0d12", 0.7, 1.5, (1, 0.5, 0.3)), "stage": ("#7048e8", 0.55, 2.2, (1, 0.95, 1)),
}


def setup(mod):
    global S
    S = mod


def plane(size, z, col, rough=0.9):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    bpy.context.active_object.data.materials.append(S.mat(col, rough=rough))


def inside(wall, floor, trim):
    b = S.box
    b("floor", (40, 24, 0.1), (0, 2, -0.05), floor, rough=0.5)
    b("wall", (40, 0.3, 14), (0, 5.2, 7), wall)
    b("skirt", (40, 0.1, 0.4), (0, 5.0, 0.2), trim)
    b("frame", (3.2, 0.12, 2.8), (4.6, 5.0, 3.9), "#ffffff", bevel=0.04)
    b("glass", (2.8, 0.14, 2.4), (4.6, 4.98, 3.9), "#a5d8ff", emit=0.9)
    b("bar", (0.12, 0.18, 2.4), (4.6, 4.96, 3.9), "#ffffff")
    b("bar", (2.8, 0.18, 0.12), (4.6, 4.96, 3.9), "#ffffff")


def picture(x, z, col):
    S.box("pf", (1.7, 0.1, 1.3), (x, 5.0, z), "#5c3b1e", bevel=0.03)
    S.box("pc", (1.4, 0.12, 1.0), (x, 4.98, z), col)


def room():
    inside("#ffd8a8", "#b98256", "#fff4e6")
    b = S.box
    b("sofa", (4.2, 1.3, 0.8), (-3.4, 4.0, 0.5), "#e8590c", bevel=0.12)
    b("back", (4.2, 0.5, 1.7), (-3.4, 4.6, 0.95), "#e8590c", bevel=0.12)
    for x in (-5.4, -1.4):
        b("arm", (0.5, 1.4, 1.2), (x, 4.0, 0.7), "#d9480f", bevel=0.12)
    b("rug", (7, 3.6, 0.04), (0, 0.4, 0.02), "#4dabf7", bevel=0.02)
    b("pole", (0.12, 0.12, 3), (7.4, 4.2, 1.5), "#343a40")
    b("shade", (0.9, 0.9, 0.8), (7.4, 4.2, 3.2), "#fff3bf", emit=2.5, bevel=0.05)
    picture(-4.2, 4.2, "#69db7c")
    picture(-1.9, 4.6, "#faa2c1")


def bedroom():
    inside("#b197fc", "#7a5195", "#f3f0ff")
    b = S.box
    b("bed", (4.6, 2.6, 0.7), (-3.6, 3.4, 0.55), "#ffffff", bevel=0.12)
    b("blanket", (3.2, 2.7, 0.75), (-2.9, 3.35, 0.58), "#ff6b6b", bevel=0.14)
    b("pillow", (0.9, 1.6, 0.4), (-5.2, 3.4, 1.05), "#e7f5ff", bevel=0.14)
    b("desk", (3.2, 1.2, 0.16), (4.6, 4.2, 1.5), "#e9b872", bevel=0.03)
    for x in (3.2, 6.0):
        b("dl", (0.16, 1.0, 1.5), (x, 4.2, 0.75), "#e9b872")
    b("pc", (1.5, 0.12, 0.95), (4.6, 4.4, 2.2), "#212529", bevel=0.03)
    b("scr", (1.36, 0.13, 0.8), (4.6, 4.37, 2.2), "#63e6be", emit=2.0)
    picture(-3.4, 4.2, "#ffd43b")


def kitchen():
    inside("#c5f6fa", "#e9ecef", "#ffffff")
    b = S.box
    for i in range(6):
        b("cab", (1.5, 1.2, 1.5), (-6.5 + i * 1.6, 4.3, 0.75), "#4dabf7" if i % 2 else "#339af0", bevel=0.05)
        b("top", (1.6, 1.3, 0.12), (-6.5 + i * 1.6, 4.3, 1.56), "#f8f9fa")
        b("up", (1.5, 0.7, 1.1), (-6.5 + i * 1.6, 4.7, 4.4), "#74c0fc", bevel=0.05)
    b("pot", (0.7, 0.7, 0.5), (-3.3, 4.2, 1.9), "#fa5252", bevel=0.08)
    for x in range(-9, 10, 2):
        b("tile", (0.98, 14, 0.02), (x, 0, 0.01), "#ced4da")


def classroom():
    inside("#d3f9d8", "#d0a36f", "#ffffff")
    b = S.box
    b("board", (7.5, 0.14, 3), (-2.2, 4.98, 3.8), "#2b6b4f", bevel=0.03)
    b("chalk", (3.6, 0.16, 0.08), (-3, 4.95, 4.5), "#f8f9fa")
    b("chalk", (2.4, 0.16, 0.08), (-3.6, 4.95, 4.0), "#f8f9fa")
    for x in (-6, -2.5, 6):
        b("dt", (1.9, 1.1, 0.12), (x, 3.2, 1.2), "#ffc078", bevel=0.03)
        for s in (-0.8, 0.8):
            b("dl", (0.1, 0.9, 1.2), (x + s, 3.2, 0.6), "#868e96")


def desert():
    plane(260, 0, "#f3c178")
    r = random.Random(3)
    for i in range(9):
        x, y, h = r.uniform(-16, 16), r.uniform(6, 16), r.uniform(1.6, 3.2)
        S.box("cac", (0.5, 0.5, h), (x, y, h / 2), "#2f9e44", bevel=0.12)
        S.box("cac", (0.9, 0.36, 0.36), (x + 0.5, y, h * 0.55), "#2f9e44", bevel=0.1)
        S.box("cac", (0.36, 0.36, 0.8), (x + 0.9, y, h * 0.7), "#2f9e44", bevel=0.1)
    for x, w, h in ((-34, 16, 13), (-12, 12, 8), (14, 18, 11), (40, 14, 15)):
        S.box("mesa", (w, 10, h), (x, 52, h / 2), "#d9703c", bevel=0.8)
        S.box("mesa", (w * 1.3, 13, h * 0.45), (x, 51, h * 0.2), "#e8874a", bevel=0.8)


def beach():
    plane(260, 0, "#ffe3a3")
    S.box("sea", (260, 100, 0.1), (0, 58, 0.03), "#1c9bd8", rough=0.1)
    S.box("foam", (260, 0.7, 0.12), (0, 8.0, 0.04), "#ffffff")
    for x in (-7.5, 7):
        for i in range(7):
            S.box("pt", (0.42, 0.42, 0.7), (x + 0.02 * i * i, 5.4, 0.35 + i * 0.62), "#a9744f", bevel=0.05)
        for k in range(7):
            a = k * 0.9
            o = S.box("leaf", (2.4, 0.6, 0.1), (x + 0.7 + math.cos(a) * 1.1, 5.4 + math.sin(a) * 1.1, 4.5), "#37b24d", bevel=0.04)
            o.rotation_euler = (0, 0.35, a)


def space():
    r = random.Random(5)
    for i in range(170):
        a, e, d = r.uniform(-1.5, 1.5), r.uniform(-0.8, 1.1), r.uniform(55, 80)
        s = r.uniform(0.1, 0.36)
        S.box("star", (s, s, s), (d * math.sin(a), d * math.cos(a), 2 + d * math.sin(e)), "#ffffff", emit=6)
    for x, z, q, col in ((-19, 15, 7, "#f783ac"), (23, 9, 5, "#ffa94d")):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=q / 2, location=(x, 46, z), segments=32, ring_count=16)
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(S.mat(col))
        bpy.ops.mesh.primitive_torus_add(major_radius=q * 0.85, minor_radius=0.22, location=(x, 46, z), rotation=(1.2, 0.3, 0))
        bpy.context.active_object.data.materials.append(S.mat("#ffe8cc"))


def hell():
    plane(260, 0, "#3b0f14")
    r = random.Random(8)
    for i in range(26):
        S.box("lava", (r.uniform(1, 4), r.uniform(0.6, 2), 0.06), (r.uniform(-15, 15), r.uniform(3, 24), 0.03), "#ff6b1a", emit=4, bevel=0.02)
    for i in range(16):
        x, y, h = r.uniform(-20, 20), r.uniform(9, 26), r.uniform(3, 9)
        bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=r.uniform(1, 2.2), radius2=0.05, depth=h, location=(x, y, h / 2))
        bpy.context.active_object.data.materials.append(S.mat("#5c1a1f"))


def stage():
    plane(260, 0, "#5f3dc4", 0.4)
    S.box("disc", (11, 7, 0.3), (0, 0.6, -0.14), "#ffd43b", bevel=0.1)
    for i in range(9):
        S.box("cur", (2.2, 0.8, 14), (-10 + i * 2.5, 9, 7), "#e64980" if i % 2 else "#c2255c", bevel=0.35)
    for i in range(11):
        S.box("bulb", (0.35, 0.35, 0.35), (-7.5 + i * 1.5, 8.2, 6.6), "#fff3bf", emit=8, bevel=0.1)


def city():
    S.build_world("city")
    r = random.Random(2)
    for i in range(13):
        w, h, x = r.uniform(4, 7), r.uniform(12, 30), -40 + i * 6.6
        col = ["#4c6ef5", "#7950f2", "#15aabf", "#e8590c", "#5c7cfa"][i % 5]
        S.box("tower", (w, 5, h), (x, 24, h / 2), col, bevel=0.1)
        for k in range(int(h // 2.2)):
            S.box("wins", (w * 0.76, 0.1, 0.8), (x, 21.46, 1.8 + k * 2.2), "#ffec99", emit=0.8)


BUILD = {"room": room, "bedroom": bedroom, "kitchen": kitchen, "classroom": classroom, "desert": desert, "beach": beach,
         "space": space, "hell": hell, "stage": stage, "city": city}


def build(scenes, default, street, sc):
    """Build every place used, then switch objects, sky and sun at the scene where the place changes."""
    where = [s.get("set", default) for s in scenes]
    groups = {}
    for name in dict.fromkeys(where):
        before = set(bpy.data.objects)
        BUILD.get(name, lambda n=name: street(n))()
        groups[name] = [o for o in bpy.data.objects if o not in before]
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sun.data.angle = math.radians(3)
    rim = bpy.data.objects.new("rim", bpy.data.lights.new("rim", "SUN"))      # cool light from behind lifts the characters off the set
    sc.collection.objects.link(rim)
    rim.rotation_euler = (math.radians(-55), 0, math.radians(25))
    rim.data.energy, rim.data.color = 0.9, (0.75, 0.85, 1.0)
    rim.data.use_shadow = True
    for s, name in zip(scenes, where):
        col, k, e, tint = SKY.get(name, SKY["town"])
        f = s["start"]
        bg.inputs["Color"].default_value = S.hexc(col)
        bg.inputs["Strength"].default_value = k
        sun.data.energy, sun.data.color = e, tint
        bg.inputs["Color"].keyframe_insert("default_value", frame=f)
        bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
        sun.data.keyframe_insert("energy", frame=f)
        sun.data.keyframe_insert("color", frame=f)
        if len(groups) > 1:
            for g, objs in groups.items():
                for o in objs:
                    o.hide_render = g != name
                    o.keyframe_insert("hide_render", frame=f)
    for ad in (w.node_tree.animation_data, sun.data.animation_data):
        for fc in S.action_fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def effects(scenes, fps):
    """Scene effects: "explosion", "confetti", "smoke", "hearts". They start with the scene, around "fx_at" [x, y, z]."""
    r = random.Random(11)
    for s in scenes:
        kind = s.get("fx")
        if not kind:
            continue
        x0, y0, z0 = s.get("fx_at", [0, 0, 1.5])
        first, last = s["start"], s["end"]
        bits = []
        if kind == "explosion":
            for rad, col, e in ((1.0, "#ff6b1a", 5), (0.78, "#ffa94d", 7), (0.5, "#fff3bf", 10)):
                for k in range(5):
                    bpy.ops.mesh.primitive_ico_sphere_add(radius=rad, subdivisions=3)
                    bpy.context.active_object.data.materials.append(S.mat(col, emit=e))
                    bits.append((bpy.context.active_object, "fire", r.uniform(0, 6.3), r.uniform(-0.6, 0.9), r.uniform(0.5, 1.5)))
            for k in range(46):
                o = S.box("deb", [r.uniform(0.12, 0.45)] * 3, (0, 0, 0), r.choice(["#343a40", "#ff922b", "#ffd43b", "#868e96"]))
                bits.append((o, "fly", r.uniform(0, 6.3), r.uniform(0.2, 1.4), r.uniform(6, 15)))
        elif kind == "confetti":
            for k in range(90):
                o = S.box("conf", (0.16, 0.03, 0.24), (0, 0, 0), r.choice(["#ff6b6b", "#ffd43b", "#4dabf7", "#69db7c", "#da77f2"]), emit=0.3)
                bits.append((o, "rain", r.uniform(-6, 6), r.uniform(-3, 4), r.uniform(2.2, 4)))
        elif kind in ("smoke", "hearts"):
            for k in range(22):
                q = r.uniform(0.35, 0.9)
                o = S.box("puff", (q, q, q), (0, 0, 0), "#868e96" if kind == "smoke" else "#ff6b9d", bevel=q * 0.3)
                bits.append((o, "rise", r.uniform(-2.4, 2.4), r.uniform(-1.2, 1.6), r.uniform(1.2, 2.6)))
        for o, how, a, b, v in bits:
            seed = r.uniform(0, 6)
            for f in range(first, last):
                if not S.wanted(f):
                    continue
                u = (f - first) / fps
                sc = 1.0
                if how == "fire":
                    g = 1 - math.exp(-u * 6)
                    o.location = (x0 + math.cos(a) * v * g, y0 + math.sin(a) * v * g, z0 + b * v * g + u * 0.6)
                    sc = max(0.001, 2.1 * g * max(0.0, 1 - u / 1.3))
                elif how == "fly":
                    o.location = (x0 + math.cos(a) * v * u, y0 + math.sin(a) * v * u * 0.7, max(0.1, z0 + b * v * u - 6 * u * u))
                    o.rotation_euler = (seed + u * 9, u * 7, seed)
                elif how == "rain":
                    o.location = (x0 + a + 0.4 * math.sin(u * 3 + seed), y0 + b, 9 - ((u * v + seed * 1.4) % 9))
                    o.rotation_euler = (u * 6 + seed, u * 4, seed)
                else:
                    q = (u * 0.5 + seed / 6) % 1
                    o.location = (x0 + a, y0 + b, z0 + v * q * 2.2)
                    sc = max(0.001, math.sin(math.pi * q))
                o.scale = (sc, sc, sc)
                S.key_all([o], f)
            for f, hide in ((0, first > 0), (first, False), (last, True)):
                o.hide_render = hide
                o.keyframe_insert("hide_render", frame=f)
