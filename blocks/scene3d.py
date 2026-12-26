"""Build, animate and render a 3D "blocky town" story with Blender (bpy).

Run with the bpy Python module:  python scene3d.py plan.json out_dir
plan.json is written by make_short_3d.py and holds the story plus timings:
{
  "fps": 24, "res": [720, 1280], "samples": 12, "setting": "town" | "night" | "park",
  "characters": {"mia": {"skin": "#f1c27d", "shirt": "#e63946", "pants": "#1d3557",
                          "hair": "#3b2314", "pos": [0, 0], "tag": "17"}},
  "scenes": [{"start": 0, "end": 96, "shot": "wide" | "close:mia" | "two:mia,leo" | "follow:mia" | "high",
              "actions": [{"who": "mia", "do": "walk", "to": [3, 1]}, {"who": "leo", "do": "wave"}],
              "talker": "mia"}],
  "env": [0.0, ...]     # voice loudness per video frame, 0..1 (drives talking mouths)
}
A cast member with "kind" is an object or animal with a face, arms and legs (see kinds.py); with "count" it is a swarm.
A scene can also have "set" (its own place), "cast" (who is visible), "at" (new positions), "shake" and "fx".
Every animation is computed frame by frame in code and stored as keyframes.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PLAN = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
FPS = PLAN.get("fps", 24)
RNG = random.Random(7)


def hexc(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


_mats = {}


def mat(color, rough=0.55, emit=0.0):
    key = (color, rough, emit)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"m{len(_mats)}")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexc(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = hexc(color)
        b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m


def box(name, size, loc=(0, 0, 0), color="#cccccc", parent=None, bevel=0.0, origin_top=False, **mk):
    """Box whose origin is its center, or its top face center when origin_top (for limbs)."""
    # built straight from data: bpy.ops gets very slow once a scene holds hundreds of objects
    x, y, h = (v / 2 for v in size)
    dz = -h if origin_top else 0
    me = bpy.data.meshes.new(name)
    me.from_pydata([(sx * x, sy * y, sz * h + dz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if bevel:
        m = o.modifiers.new("bev", "BEVEL")
        m.width = bevel
        m.segments = 3
    o.data.materials.append(mat(color, **mk))
    if parent:
        o.parent = parent
    o.location = loc
    for p in o.data.polygons:
        p.use_smooth = bevel > 0
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


# ---------------------------------------------------------------- characters
class Char:
    def __init__(self, key, spec):
        self.key = key
        self.spec = spec
        if spec.get("model", "avatar") == "avatar":
            import avatar
            avatar.build(globals(), self, key, spec)
            self.ready()
            return
        self.root = empty(f"{key}_root", (0, 0, 0))
        self.hips = empty(f"{key}_hips", (0, 0, 0.95), self.root)
        sk, sh, pa = spec.get("skin", "#f1c27d"), spec.get("shirt", "#3a86ff"), spec.get("pants", "#22223b")
        self.hip_z, self.face_y, self.face_h, self.size, self.thing = 0.95, -0.395, 2.4, float(spec.get("size", 1)), False
        self.legs, self.shins = [], []
        for side in (-1, 1):
            j = empty(f"{key}_leg{side}", (side * 0.24, 0, 0), self.hips)
            box(f"{key}_thigh{side}", (0.44, 0.46, 0.52), (0, 0, 0), pa, j, bevel=0.05, origin_top=True)
            k = empty(f"{key}_knee{side}", (0, 0, -0.46), j)
            box(f"{key}_shin{side}", (0.42, 0.44, 0.48), (0, 0, 0.02), pa, k, bevel=0.05, origin_top=True)
            box(f"{key}_shoe{side}", (0.46, 0.58, 0.16), (0, -0.05, -0.42), spec.get("shoes", "#f4f4f6"), k, bevel=0.05)
            self.legs.append(j)
            self.shins.append(k)
        self.torso = empty(f"{key}_torso", (0, 0, 0), self.hips)
        box(f"{key}_body", (0.98, 0.52, 1.0), (0, 0, 0.5), sh, self.torso, bevel=0.05)
        self.arms, self.fores = [], []
        for side in (-1, 1):
            j = empty(f"{key}_arm{side}", (side * 0.71, 0, 0.92), self.torso)
            box(f"{key}_upper{side}", (0.42, 0.44, 0.46), (0, 0, 0.02), sh, j, bevel=0.05, origin_top=True)
            k = empty(f"{key}_elbow{side}", (0, 0, -0.4), j)
            box(f"{key}_fore{side}", (0.4, 0.42, 0.3), (0, 0, 0.02), sh if spec.get("sleeves", True) else sk, k, bevel=0.05, origin_top=True)
            box(f"{key}_hand{side}", (0.4, 0.42, 0.34), (0, 0, -0.42), sk, k, bevel=0.07)
            self.arms.append(j)
            self.fores.append(k)
        self.neck = empty(f"{key}_neck", (0, 0, 1.02), self.torso)
        self.head = box(f"{key}_head", (0.82, 0.78, 0.78), (0, 0, 0.42), sk, self.neck, bevel=0.16)
        if spec.get("hair"):
            box(f"{key}_hair", (0.88, 0.84, 0.22), (0, 0.03, 0.36), spec["hair"], self.head, bevel=0.08)
            if spec.get("hair_style") == "long":
                box(f"{key}_hairb", (0.92, 0.26, 1.0), (0, 0.3, -0.12), spec["hair"], self.head, bevel=0.08)
                for side in (-1, 1):
                    box(f"{key}_hairs{side}", (0.1, 0.6, 0.62), (side * 0.45, 0.1, 0.0), spec["hair"], self.head, bevel=0.04)
            else:
                box(f"{key}_hairb", (0.88, 0.24, 0.5), (0, 0.32, 0.12), spec["hair"], self.head, bevel=0.08)
        if spec.get("hat"):                              # baseball cap
            box(f"{key}_cap", (0.9, 0.86, 0.26), (0, 0.02, 0.42), spec["hat"], self.head, bevel=0.1)
            box(f"{key}_brim", (0.7, 0.4, 0.07), (0, -0.52, 0.34), spec["hat"], self.head, bevel=0.03)
        if spec.get("glasses"):
            for side in (-1, 1):
                box(f"{key}_lens{side}", (0.3, 0.05, 0.24), (side * 0.18, -0.43, 0.05), "#15151c", self.head, bevel=0.03, rough=0.1)
            box(f"{key}_bridge", (0.12, 0.04, 0.05), (0, -0.43, 0.08), "#15151c", self.head)
        f = -0.395                                     # face plane (front is -Y)
        self.eyes, self.brows = [], []
        for side in (-1, 1):
            e = box(f"{key}_eye{side}", (0.13, 0.04, 0.17), (side * 0.17, f, 0.05), "#111111", self.head, bevel=0.05, rough=0.2)
            box(f"{key}_glint{side}", (0.04, 0.02, 0.05), (0.02, -0.025, 0.04), "#ffffff", e, emit=1.5)
            self.eyes.append(e)
            br = box(f"{key}_brow{side}", (0.18, 0.04, 0.045), (side * 0.17, f, 0.2), "#2b1d14", self.head)
            self.brows.append(br)
        self.mouth = box(f"{key}_mouth", (0.2, 0.04, 0.06), (0, f, -0.17), "#5a1622", self.head, bevel=0.02)
        if spec.get("tag"):                              # floating label above the head
            bpy.ops.object.text_add()
            t = bpy.context.active_object
            t.data.body = str(spec["tag"])
            t.data.align_x = "CENTER"
            t.data.extrude = 0.03
            t.data.size = 0.5
            t.data.materials.append(mat(spec.get("tag_color", "#ffd166"), emit=2.0))
            t.parent = self.head
            t.location = (0, 0, 0.75)
            t.rotation_euler = (math.radians(90), 0, 0)
            self.tag = t
        self.ready()

    def ready(self):
        """State used while animating."""
        spec = self.spec
        self.pos = Vector((*spec.get("pos", [0, 0]), 0)[:3])
        self.yaw = math.radians(spec.get("face", 0) if not isinstance(spec.get("face", 0), str) else 0)

    def spring(self, name, target, stiff=15.0, damp=0.62):
        return self.sp.setdefault(name, Spring(stiff, damp)).to(target)

    def meshes(self):
        return [o for o in self.root.children_recursive if o.type != "EMPTY"]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


_lo, _hi = PLAN.get("frames") or [0, 10 ** 9]
_stills = set(PLAN.get("stills") or [])


def wanted(f):
    """Only frames this job renders (plus one each side) get keyframes: much faster with parallel jobs."""
    if LOOP and f == 0:                 # the end of a loop is blended into this frame
        return True
    if _stills:
        return f in _stills
    return _lo - 1 <= f <= _hi


LOOP = bool(PLAN.get("loop"))
_total = PLAN["scenes"][-1]["end"]
_first = {}                             # every object's transform in frame 0


def loop_mix(f):
    """How far frame f has turned into frame 0: 0 for most of the video, 1 where it starts over."""
    return ease(1 - (_total - f) / (0.6 * FPS)) if LOOP and f else 0.0


def loop_time(f):
    """Frame number for repeating motion. In the last scene it counts up to 0, so the motion runs on into the first scene."""
    return f - _total if LOOP and f >= PLAN["scenes"][-1]["start"] else f


def key_all(objs, f):
    if not wanted(f):
        return
    m = loop_mix(f)
    for o in objs:
        now = [Vector(o.location), Vector(o.rotation_euler), Vector(o.scale)]
        if LOOP and f == 0:
            _first[o.name] = now
        elif m and o.name in _first:
            o.location, o.rotation_euler, o.scale = (a.lerp(b, m) for a, b in zip(now, _first[o.name]))
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
        o.keyframe_insert("scale", frame=f)


class Spring:
    """Follows a target with a little overshoot, so poses flow into each other instead of snapping."""

    def __init__(self, stiff=15.0, damp=0.62):
        self.w, self.z, self.x, self.v = stiff, damp, None, 0.0

    def to(self, target):
        if self.x is None:
            self.x = target
        h = 1 / FPS / 4
        for _ in range(4):
            self.v += (self.w * self.w * (target - self.x) - 2 * self.z * self.w * self.v) * h
            self.x += self.v * h
        return self.x


def visible(sc, chars):
    cast = [k for k in sc.get("cast", chars) if k in chars]
    return cast or list(chars)


def animate(chars, scenes, env, total):
    """Compute every character's pose for every frame from the scene actions."""
    tau = 2 * math.pi
    for n, c in enumerate(chars.values()):
        c.blink_next = RNG.uniform(1.0, 3.0) * FPS
        c.sp = {}
        c.seed = n * 1.7
        c._scene = None
    for f in range(total + 1):
        sc = next((s for s in scenes if s["start"] <= f < s["end"]), scenes[-1])
        secs = max(1, sc["end"] - sc["start"]) / FPS
        local = (f - sc["start"]) / max(1, sc["end"] - sc["start"])
        u, tsec = local * secs, loop_time(f) / FPS     # seconds in this scene / in the video
        amp = env[min(f, len(env) - 1)] if env else 0.0
        cast = visible(sc, chars)
        for c in chars.values():
            fresh = c._scene is not sc
            if fresh:
                c._scene = sc
                if c.key in sc.get("at", {}):
                    x, y, *z = sc["at"][c.key]
                    c.pos = Vector((x, y, z[0] if z else 0))
                c._from = c.pos.copy()
            if c.key not in cast:
                continue
            acts = [a for a in sc.get("actions", []) if a.get("who") == c.key]
            kinds = {a["do"].split(":")[0] for a in acts}
            args = {a["do"].split(":")[0]: a["do"].split(":")[1] for a in acts if ":" in a["do"]}
            if isinstance(c, Swarm):
                c.pose(f, u, local, kinds, next((a for a in acts if a.get("to")), None))
                continue
            moving = next((a for a in acts if a["do"] in ("walk", "run", "fly") and a.get("to")), None)
            gait = 0.0
            if moving:
                tgt = Vector((*moving["to"], 0)) if len(moving["to"]) == 2 else Vector(moving["to"])
                span = {"walk": 0.85, "run": 0.6, "fly": 0.9}[moving["do"]]
                p = ease(local / span)
                c.pos = c._from.lerp(tgt, p)
                d = tgt - c._from
                if d.length > 0.01 and moving["do"] != "fly":
                    c.yaw = c.spring("yaw", math.atan2(d.x, -d.y), 12, 0.9)
                    gait = (1.0 if moving["do"] == "walk" else 1.9) * (1 if p < 0.995 else 0)
            look = next((a for a in acts if a["do"].startswith(("point", "look", "face"))), None)
            eye_x = 0.0
            if look and not gait:
                tk = args.get(look["do"].split(":")[0])
                if tk in chars:
                    d = chars[tk].pos - c.pos
                    want = 0.6 * math.atan2(d.x, -d.y)          # 3/4 turn: the face stays visible
                    c.yaw = c.spring("yaw", want, 10, 0.75)
                    eye_x = max(-1, min(1, want)) * 0.05
            elif not gait:
                c.yaw = c.spring("yaw", 0, 7, 0.9)                # ease back to face the camera
            # -- target pose (springs smooth it), plus cyclic motion added on top
            T = dict(al=0.0, ar=0.0, als=0.0, ars=0.0, el=0.12, er=0.12, hp=0.0, hr=0.0, hy=0.0, tp=0.0, tr=0.0, brow=0.0, tilt=0.0, fall=0.0)
            cyc = dict.fromkeys(T, 0.0)
            leg = knee_l = knee_r = 0.0
            mouth_open = jump = 0.0
            sq = 0.0                                            # + stretch, - squash
            bob = 0.0
            tip = 0.0
            roll = 0.0
            jx = 0.0
            if gait:
                ph = tsec * tau * (1.6 if gait < 1.5 else 2.7) + c.seed
                leg = (0.55 if gait < 1.5 else 0.95) * math.sin(ph)
                knee_l = max(0, math.cos(ph)) * (0.7 if gait < 1.5 else 1.5)
                knee_r = max(0, -math.cos(ph)) * (0.7 if gait < 1.5 else 1.5)
                cyc["al"], cyc["ar"] = -leg * 1.1, leg * 1.1
                T["el"] = T["er"] = 0.35 if gait < 1.5 else 1.45
                bob = (0.05 if gait < 1.5 else 0.11) * abs(math.cos(ph))
                T["tp"] = 0.05 if gait < 1.5 else 0.26
                cyc["tr"] = 0.05 * math.sin(ph)
            else:
                b = math.sin(tsec * tau * 0.45 + c.seed)
                bob = 0.018 * b
                sq = 0.012 * b
                cyc["al"] = cyc["ar"] = 0.04 * b
                T["tr"] = 0.03 * math.sin(tsec * 0.9 + c.seed)      # slow weight shift
                cyc["hy"] = 0.09 * math.sin(tsec * 0.7 + c.seed * 2)
            if "wave" in kinds:
                T["ars"], T["er"] = 2.3, 0.3
                cyc["ars"] = 0.4 * math.sin(tsec * tau * 2.2)
                T["brow"], T["hr"] = 0.03, 0.12
            if "point" in kinds:
                T["ar"], T["er"], T["tp"] = 1.5, 0.0, 0.08
            if "shocked" in kinds:
                T["als"] = T["ars"] = 1.15
                T["al"] = T["ar"] = 0.7
                T["el"] = T["er"] = 1.0
                T["brow"], T["tp"] = 0.075, -0.2
                mouth_open = 0.85 * ease(u / 0.12)
                if u < 0.42:
                    jump = 0.5 * math.sin(math.pi * u / 0.42)
                    sq = 0.14 * math.sin(tau * u / 0.42)
            for name, per, high in (("jump", 0.62, 0.95), ("happy", 0.46, 0.3), ("dance", 0.5, 0.2)):
                if name in kinds:
                    q = ((tsec + c.seed * 0.1) % per) / per
                    jump = high * 4 * q * (1 - q)
                    sq = -0.16 * math.exp(-((min(q, 1 - q)) / 0.09) ** 2) + 0.07 * math.sin(math.pi * q)
                    T["als"] = T["ars"] = 2.2
                    cyc["als"] = cyc["ars"] = 0.35 * math.sin(math.pi * q)
                    knee_l = knee_r = 0.7 * math.sin(math.pi * q)
                    T["brow"], mouth_open = 0.045, max(mouth_open, 0.45)
            if "dance" in kinds:
                beat = math.sin(tsec * tau)
                T["als"], T["ars"] = 1.3 + 1.1 * beat, 1.3 - 1.1 * beat
                T["el"] = T["er"] = 0.9
                roll, cyc["hr"], jx = 0.16 * beat, -0.2 * beat, 0.16 * beat
            if "sad" in kinds:
                T["hp"], T["tp"], T["tilt"], T["brow"] = 0.42, 0.2, 0.35, -0.01
                T["al"] = T["ar"] = 0.18
            if "angry" in kinds:
                T["brow"], T["tilt"], T["tp"] = -0.03, -0.45, 0.1
                T["als"] = T["ars"] = 0.55
                T["el"] = T["er"] = 1.5
                jx += 0.012 * math.sin(tsec * 55)
            if "think" in kinds:
                T["ar"], T["er"], T["ars"] = 0.75, 2.1, -0.25
                T["hr"], T["hp"], T["tilt"] = 0.2, -0.08, 0.25
            if "laugh" in kinds:
                T["tp"], T["el"], T["er"], T["al"], T["ar"] = -0.18, 1.3, 1.3, 0.5, 0.5
                cyc["tp"] = 0.08 * math.sin(tsec * 20)
                mouth_open, T["brow"] = max(mouth_open, 0.65 + 0.3 * math.sin(tsec * 20)), 0.03
                bob += 0.03 * abs(math.sin(tsec * 20))
            if "panic" in kinds:
                T["als"] = T["ars"] = 2.5
                T["el"] = T["er"] = 0.8
                cyc["als"], cyc["ars"] = 0.5 * math.sin(tsec * 23), 0.5 * math.cos(tsec * 23)
                T["brow"], T["tilt"] = 0.07, 0.3
                cyc["hr"] = 0.12 * math.sin(tsec * 17)
                mouth_open = max(mouth_open, 0.8)
                if not gait:
                    leg, bob = 0.35 * math.sin(tsec * 26), 0.07 * abs(math.sin(tsec * 26))
            if "flex" in kinds:
                T["als"] = T["ars"] = 1.55
                T["el"] = T["er"] = 0.0
                T["hp"], T["tilt"] = -0.12, -0.3
                cyc["als"] = cyc["ars"] = 0.12 * math.sin(tsec * 9)
                sq = 0.05 * math.sin(tsec * 9)
            if "nod" in kinds:
                cyc["hp"] = 0.22 * math.sin(tsec * 10)
            if "shake" in kinds:
                jx += 0.05 * math.sin(tsec * 70)
                roll += 0.05 * math.sin(tsec * 57)
            if "collapse" in kinds:
                T["fall"] = 1.5
            sit = "sit" in kinds
            if sit:
                bob = -0.45
            size = c.size
            if "pop" in kinds:                                   # appears out of nowhere
                q = min(1, u / 0.35) - 1
                size *= max(0.01, 1 + 2.7 * q ** 3 + 1.7 * q * q)
            for name, dflt in (("grow", 2.5), ("shrink", 0.3)):
                if name in kinds:
                    size *= 1 + (float(args.get(name, dflt)) - 1) * ease(local / 0.8)
            z = c.pos.z
            if "drop" in kinds:                                  # falls from the sky and squashes
                q = min(1, u / 0.45)
                z += 9 * (1 - q * q)
                if u > 0.45:
                    sq = -0.4 * math.exp(-(u - 0.45) * 7) * math.cos((u - 0.45) * 22)
            if "float" in kinds or "fly" in kinds:
                z += 0.22 * math.sin(tsec * 2.2 + c.seed)
                roll += 0.12 * math.sin(tsec * 1.6 + c.seed)
            spin = tsec * 5.5 if "spin" in kinds else 0.0
            tumble = tsec * 3.1 if "tumble" in kinds else 0.0
            talking = sc.get("talker") == c.key or "talk" in kinds
            if talking:
                mouth_open = max(mouth_open, amp)
                cyc["hr"] += 0.06 * math.sin(tsec * 5)
                cyc["hp"] -= 0.12 * amp
                if not (kinds & {"wave", "point", "think", "shocked", "jump", "happy", "dance", "panic", "flex", "angry"}):
                    T["ar"], T["er"] = 0.45 + 0.35 * math.sin(tsec * 3.1), 1.2 + 0.4 * math.sin(tsec * 4.3)
                    T["al"], T["el"] = 0.3 + 0.3 * math.sin(tsec * 2.3 + 2), 0.9
                    T["brow"] = 0.025 * math.sin(tsec * 3.7)
            P = {k: c.spring(k, T[k]) + cyc[k] for k in T}
            # -- write transforms
            c.root.location = (c.pos.x + jx, c.pos.y, z + jump * max(0.6, c.size))
            c.root.rotation_euler = (-P["fall"] + tumble, roll, c.yaw + spin)
            c.root.scale = (size * (1 - sq * 0.5), size * (1 - sq * 0.5), size * (1 + sq))
            c.hips.location = (0, 0, c.hip_z + bob)
            c.legs[0].rotation_euler = (leg if not sit else -1.4, 0, 0)
            c.legs[1].rotation_euler = (-leg if not sit else -1.4, 0, 0)
            stiff = getattr(c, "stiff", 1.0)                      # avatars barely bend their limbs
            c.shins[0].rotation_euler = (knee_l * stiff if not sit else 1.4 * (stiff == 1), 0, 0)
            c.shins[1].rotation_euler = (knee_r * stiff if not sit else 1.4 * (stiff == 1), 0, 0)
            c.torso.rotation_euler = (P["tp"], P["tr"] + (P["hr"] * 0.8 if c.thing else 0), 0)
            c.arms[0].rotation_euler = (-P["al"], P["als"], 0)                # left arm (-X side)
            c.arms[1].rotation_euler = (-P["ar"], -P["ars"], 0)
            c.fores[0].rotation_euler = (-P["el"] * stiff, 0, 0)
            c.fores[1].rotation_euler = (-P["er"] * stiff, 0, 0)
            c.neck.rotation_euler = (P["hp"], P["hr"], P["hy"])
            blink = 1.0
            if c.blink_next <= f < c.blink_next + 3:
                blink = 0.12
            elif f >= c.blink_next + 3:
                c.blink_next = f + RNG.uniform(1.6, 4.0) * FPS
            for side, (e, br) in zip((-1, 1), zip(c.eyes, c.brows)):
                big = 1.35 if kinds & {"shocked", "panic"} else 1.0
                half = 0.55 if "smug" in kinds else 1.0
                e.location.x = side * 0.17 + eye_x
                e.scale = (big, 1, blink * big * half)
                br.location = (side * 0.17, c.face_y, 0.2 + P["brow"] - (0.05 if "smug" in kinds else 0))
                br.rotation_euler = (0, side * P["tilt"], 0)
            c.mouth.scale = ((1.0 - 0.25 * mouth_open) * (1.5 if kinds & {"laugh", "happy"} else 1), 1, 1 + 3.4 * mouth_open)
            if hasattr(c, "stiff") and kinds & {"sad", "angry"} and mouth_open < 0.15:
                c.mouth.scale.z = -0.8                            # the printed smile turns into a frown
            key_all([c.root, c.hips, c.torso, c.neck, c.mouth] + c.legs + c.shins + c.arms + c.fores + c.eyes + c.brows, f)
    # show each cast member only in its own scenes
    for c in chars.values():
        for sc in scenes:
            hide = c.key not in visible(sc, chars)
            for o in c.meshes():
                o.hide_render = hide
                o.keyframe_insert("hide_render", frame=sc["start"])


# ---------------------------------------------------------------- world
def build_world(setting):
    """Street set: "town", "night" or "city"."""
    sc = bpy.context.scene
    night = setting == "night"
    ground = "#3a5a40" if night else ("#7cc36b" if setting != "city" else "#9aa0a6")
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.active_object.data.materials.append(mat(ground, rough=0.9))
    box("road", (200, 4.2, 0.02), (0, 5.5, 0.01), "#3d3d45", rough=0.8)
    for x in range(-40, 41, 4):
        box(f"line{x}", (1.6, 0.18, 0.025), (x, 5.5, 0.02), "#f5f5f5")
    box("walk", (200, 3.2, 0.04), (0, 0.4, 0.0), "#cfcfd4", rough=0.85)
    box("curb", (200, 0.3, 0.12), (0, 2.1, 0.06), "#a8a8b0")
    house_cols = ["#e76f51", "#f4a261", "#2a9d8f", "#e9c46a", "#8d99ae", "#ef476f", "#118ab2"]
    roof_cols = ["#6d2e46", "#264653", "#5c4033", "#3d405b"]
    for i, x in enumerate(range(-26, 27, 6)):
        h = RNG.choice([3.2, 4.0, 5.2])
        y = 11 + RNG.uniform(-0.5, 0.8)
        box(f"house{i}", (4.4, 4.0, h), (x, y, h / 2), house_cols[i % len(house_cols)], bevel=0.05)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.4, depth=1.8, location=(x, y, h + 0.9),
                                        rotation=(0, 0, math.radians(45)))
        bpy.context.active_object.scale = (1.0, 0.85, 1)
        bpy.context.active_object.data.materials.append(mat(roof_cols[i % len(roof_cols)]))
        for wx in (-1.1, 1.1):
            for wz in ([1.4, 2.9] if h > 3.5 else [1.6]):
                box(f"win{i}{wx}{wz}", (0.8, 0.05, 0.8), (x + wx, y - 2.02, wz),
                    "#ffd166" if night else "#bde0fe", emit=(3.0 if night else 0.3))
        box(f"door{i}", (0.9, 0.05, 1.6), (x, y - 2.02, 0.8), "#5c4033")
    for i, x in enumerate(range(-24, 25, 5)):           # trees in front of the houses
        if abs(x) < 3:
            continue
        y = 8.2 + RNG.uniform(-0.3, 0.3)
        box(f"trunk{i}", (0.35, 0.35, 1.6), (x + 1.5, y, 0.8), "#6b4226")
        box(f"leaves{i}", (1.6, 1.6, 1.6), (x + 1.5, y, 2.2), "#2d6a4f" if not night else "#1b4332", bevel=0.25)
    for x in (-8, 8):                                     # street lamps
        box(f"pole{x}", (0.14, 0.14, 3.4), (x, 3.5, 1.7), "#2b2d42")
        box(f"lamp{x}", (0.5, 0.5, 0.3), (x, 3.5, 3.5), "#fff3b0", emit=(8.0 if night else 0.5))
        if night:
            l = bpy.data.objects.new(f"pl{x}", bpy.data.lights.new(f"pl{x}", "POINT"))
            sc.collection.objects.link(l)
            l.location = (x, 3.5, 3.2)
            l.data.energy = 300
            l.data.color = (1.0, 0.85, 0.6)
    # back hills so the horizon isn't empty
    for i, x in enumerate(range(-90, 91, 30)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=22, location=(x, 70, -6), segments=48, ring_count=24)
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(mat("#2d4a3e" if night else "#95d5b2", rough=1))


# ---------------------------------------------------------------- camera
def setup_camera(chars, scenes, total):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 26
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 2.8
    target = empty("cam_target")
    cam.data.dof.focus_object = target
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    def head(c):
        m = c.root.matrix_world
        return m.translation + Vector((0, 0, c.face_h * m.to_scale().z))

    for s in scenes:
        shot = s.get("shot", "wide")
        kind, _, arg = shot.partition(":")
        cast = visible(s, chars)
        names = [n for n in arg.split(",") if n in chars] or [n for n in cast if not isinstance(chars[n], Swarm)] or cast
        big = max(chars[n].size for n in names)
        frames_in = s["end"] - s["start"]
        for f in range(s["start"], s["end"]):
            if not wanted(f):
                continue
            bpy.context.scene.frame_set(f)
            local = (f - s["start"]) / max(1, s["end"] - s["start"])
            pts = [head(chars[n]) for n in names]
            ctr = sum(pts, Vector()) / len(pts)
            last = LOOP and s is scenes[-1]
            push = 1 - ease(local) if last else ease(local)   # slow push-in during every shot; the loop scene backs out to where the video starts
            if kind == "close":
                c = chars[names[0]]
                fwd = Vector((math.sin(c.root.rotation_euler.z), -math.cos(c.root.rotation_euler.z), 0))
                # stay on the viewer's side of the street, leaning toward where the face points
                d = (fwd * 0.45 + Vector((0, -1, 0))).normalized()
                far = max(1.0, big) * (1.25 if c.thing else 1)
                pos = ctr + d * (3.4 - 0.7 * push) * far + Vector((0, 0, 0.15))
                tgt = ctr + Vector((0, 0, -0.15))
            elif kind == "crash":                          # fast zoom that lands on the face
                q = push if last else 1 - (1 - min(1, (f - s["start"]) / FPS / 0.4)) ** 3
                pos = ctr + Vector((0.3, -(11.5 - 7.6 * q - 0.4 * push) * max(1, big), 0.5 - 0.3 * q))
                tgt = ctr
            elif kind == "low":                            # hero shot from the ground
                pos = ctr + Vector((1.6 - 0.8 * push, -5.2 * max(1, big), 0))
                pos.z = 0.35 if ctr.z > 0.5 else ctr.z - 2
                tgt = ctr + Vector((0, 0, -0.3))
            elif kind == "orbit":
                an = math.radians(-50 + 100 * push)
                r = (6.2 + max((p - ctr).length for p in pts)) * max(1, big)
                pos = ctr + Vector((math.sin(an) * r, -math.cos(an) * r, 1.0))
                tgt = ctr + Vector((0, 0, -0.5 * big))
            elif kind == "pull":                           # starts close, reveals the scene
                pos = ctr + Vector((0, -(3.6 + 8.5 * push) * max(1, big), 0.4 + 2.6 * push))
                tgt = ctr + Vector((0, 0, -0.4 * push))
            elif kind == "two":
                # far apart: swing round to the side, so both still fit in the narrow portrait picture
                spread = max((p - ctr).length for p in pts) if len(pts) > 1 else 1
                az = math.acos(min(1.0, max(0.64, 1.9 / max(spread, 0.1))))
                dist = max(5.5 + spread * 1.4, (spread * math.cos(az) + 1.0) / 0.38 + spread * math.sin(az) * 0.8)
                an = az + 0.16
                pos = ctr + Vector((math.sin(an) * (dist - 0.9 * push), -math.cos(an) * (dist - 0.9 * push), 0.6))
                tgt = ctr + Vector((0, 0, -0.4))
            elif kind == "follow":
                pos = ctr + Vector((-3.5 + 1.5 * push, -5.5, 1.8))
                tgt = ctr + Vector((0.8, 0, -0.5))
            elif kind == "high":
                pos = ctr + Vector((0, -6.5 + 1.2 * push, 8.5))
                tgt = ctr + Vector((0, 0, -1.6))
            else:   # wide
                spread = max([(p - ctr).length for p in pts] + [1.0])
                pos = ctr + Vector((-2.0 + 1.4 * push, -(max(6.4 + spread * 1.75, min(19, (spread + 1.0) / 0.38 + 1.3)) - 1.3 * push) * max(1, big * 0.8), 1.4))
                tgt = ctr + Vector((0, 0, -0.6))
            # tiny handheld drift so it never looks frozen
            ft = loop_time(f)
            pos += Vector((0.05 * math.sin(ft * 0.07), 0, 0.04 * math.sin(ft * 0.11)))
            hit = 0.0
            if s.get("shake"):
                hit = 0.09
            if s.get("fx") == "explosion":
                hit = max(hit, 0.5 * math.exp(-(f - s["start"]) / FPS * 3))
            j = Vector((math.sin(ft * 2.9), 0, math.cos(ft * 3.7))) * hit
            pos, tgt = pos + j, tgt + j * 0.6
            if LOOP and f == 0:
                start = (pos.copy(), tgt.copy())
            elif loop_mix(f):
                pos, tgt = pos.lerp(start[0], loop_mix(f)), tgt.lerp(start[1], loop_mix(f))
            cam.location = pos
            target.location = tgt
            cam.keyframe_insert("location", frame=f)
            target.keyframe_insert("location", frame=f)
    for o in (cam, target):   # cuts between shots must be instant, never interpolated
        if o.animation_data and o.animation_data.action:
            for fc in action_fcurves(o.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def action_fcurves(action):
    try:
        return list(action.fcurves)
    except AttributeError:      # Blender 5 layered actions
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    scenes = PLAN["scenes"]
    total = scenes[-1]["end"]
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = PLAN.get("frames", [0, total])[0], PLAN.get("frames", [0, total])[1] - 1
    default = PLAN.get("setting", "town")
    sets.build(scenes, default, build_world, sc)
    chars = {k: (Swarm if v.get("count") else Thing if v.get("kind") else Char)(k, v) for k, v in PLAN["characters"].items()}
    animate(chars, scenes, PLAN.get("env", []), total)
    setup_camera(chars, scenes, total)
    sets.effects(scenes, FPS)
    rx, ry = PLAN.get("res", [720, 1280])
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.render.resolution_percentage = 100
    eng = PLAN.get("engine", "CYCLES")
    sc.render.engine = eng
    if eng != "CYCLES":
        sc.eevee.taa_render_samples = PLAN.get("samples", 16)
        try:
            sc.eevee.use_shadows = True
            sc.eevee.use_raytracing = False
        except AttributeError:
            pass
    sc.cycles.device = "CPU"
    sc.cycles.samples = PLAN.get("samples", 12)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = PLAN.get("view", "Standard")
    for look in (("AgX - Punchy", "Punchy") if sc.view_settings.view_transform == "AgX" else ("None",)):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = os.path.join(OUT, "f_")
    first = int(PLAN.get("only_frame", -1))
    if PLAN.get("stills"):
        for f in PLAN["stills"]:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(OUT, f"still_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
    elif first >= 0:
        sc.frame_set(first)
        sc.render.filepath = os.path.join(OUT, f"still_{first}.jpg")
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)


import kinds as kindlib   # noqa: E402  (these need box, mat and Char from this file)
import sets               # noqa: E402

Thing, Swarm = kindlib.make(sys.modules[__name__])
sets.setup(sys.modules[__name__])
main()
