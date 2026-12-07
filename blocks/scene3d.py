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
Every animation is computed frame by frame in code and stored as keyframes.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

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
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if origin_top:
        for v in o.data.vertices:
            v.co.z -= size[2] / 2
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
        self.root = empty(f"{key}_root", (spec.get("pos", [0, 0])[0], spec.get("pos", [0, 0])[1], 0))
        self.hips = empty(f"{key}_hips", (0, 0, 0.95), self.root)
        sk, sh, pa = spec.get("skin", "#f1c27d"), spec.get("shirt", "#3a86ff"), spec.get("pants", "#22223b")
        self.legs = []
        for side in (-1, 1):
            j = empty(f"{key}_leg{side}", (side * 0.24, 0, 0), self.hips)
            box(f"{key}_legm{side}", (0.44, 0.46, 0.95), (0, 0, 0), pa, j, bevel=0.04, origin_top=True)
            box(f"{key}_shoe{side}", (0.46, 0.56, 0.16), (0, -0.04, -0.88), "#2b2b2b", j, bevel=0.04)
            self.legs.append(j)
        self.torso = empty(f"{key}_torso", (0, 0, 0), self.hips)
        box(f"{key}_body", (0.98, 0.52, 1.0), (0, 0, 0.5), sh, self.torso, bevel=0.05)
        self.arms = []
        for side in (-1, 1):
            j = empty(f"{key}_arm{side}", (side * 0.71, 0, 0.92), self.torso)
            box(f"{key}_armm{side}", (0.42, 0.44, 0.62), (0, 0, 0), sh, j, bevel=0.04, origin_top=True)
            box(f"{key}_hand{side}", (0.40, 0.42, 0.36), (0, 0, -0.78), sk, j, bevel=0.06)
            self.arms.append(j)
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
        # state used while animating
        self.pos = Vector((*spec.get("pos", [0, 0]), 0))
        self.yaw = math.radians(spec.get("face", 0))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def key_all(objs, f):
    for o in objs:
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
        o.keyframe_insert("scale", frame=f)


def animate(chars, scenes, env, total):
    """Compute every character's pose for every frame from the scene actions."""
    cam_targets = []
    for c in chars.values():
        c.blink_next = RNG.uniform(1.0, 3.0) * FPS
    for f in range(total + 1):
        sc = next((s for s in scenes if s["start"] <= f < s["end"]), scenes[-1])
        local = (f - sc["start"]) / max(1, sc["end"] - sc["start"])
        tsec = f / FPS
        amp = env[min(f, len(env) - 1)] if env else 0.0
        for c in chars.values():
            acts = [a for a in sc.get("actions", []) if a.get("who") == c.key]
            kinds = {a["do"].split(":")[0] for a in acts}
            moving = None
            for a in acts:
                if a["do"] in ("walk", "run") and a.get("to"):
                    moving = a
            # -- position / facing
            speed_anim = 0.0
            if moving:
                if not hasattr(c, "_from") or c._from_scene is not sc:
                    c._from, c._from_scene = c.pos.copy(), sc
                tgt = Vector((*moving["to"], 0))
                span = 0.85 if moving["do"] == "walk" else 0.6
                p = ease(local / span)
                c.pos = c._from.lerp(tgt, p)
                d = tgt - c._from
                if d.length > 0.01:
                    c.yaw = math.atan2(d.x, -d.y)
                speed_anim = (1.0 if moving["do"] == "walk" else 1.9) * (1 if p < 1 else 0)
            look = next((a for a in acts if a["do"].startswith(("point", "look", "face"))), None)
            if look and not moving:
                tk = look["do"].split(":")[1] if ":" in look["do"] else look.get("target")
                if tk in chars:
                    d = chars[tk].pos - c.pos
                    c.yaw += (0.6 * math.atan2(d.x, -d.y) - c.yaw) * 0.25   # 3/4 turn: face stays visible
            elif not moving and "turn" not in kinds:
                c.yaw += (0 - c.yaw) * 0.08        # ease back to face the camera side
            # -- base pose
            bob = 0.0
            leg_sw = arm_sw = 0.0
            arm_l = arm_r = 0.0           # forward raise (radians around X)
            arm_l_side = arm_r_side = 0.0  # outward raise (around Y)
            head_pitch = head_roll = 0.0
            torso_pitch = 0.0
            brow = 0.0                    # +up / -angry
            brow_tilt = 0.0
            mouth_open = 0.0
            jump = 0.0
            if speed_anim:
                ph = tsec * (2 * math.pi) * (1.6 if speed_anim < 1.5 else 2.6)
                leg_sw = 0.55 * math.sin(ph) * min(1.0, speed_anim)
                arm_sw = 0.6 * math.sin(ph) * min(1.3, speed_anim)
                bob = 0.05 * abs(math.sin(ph))
                torso_pitch = 0.08 * speed_anim
            else:
                bob = 0.015 * math.sin(tsec * 2 * math.pi * 0.5)
                arm_sw = 0.04 * math.sin(tsec * 2 * math.pi * 0.5)
            if "wave" in kinds:
                arm_r_side = math.radians(150)
                arm_r = 0.35 * math.sin(tsec * 2 * math.pi * 2.2)
                brow = 0.03
            if "point" in kinds:
                arm_r = math.radians(85)
            if "shocked" in kinds:
                k = ease(local / 0.15)
                arm_l_side = arm_r_side = math.radians(60) * k
                arm_l = arm_r = math.radians(40) * k
                brow = 0.07 * k
                mouth_open = max(mouth_open, 0.8 * k)
                torso_pitch = -0.12 * k
                if local < 0.2:
                    jump = 0.35 * math.sin(math.pi * local / 0.2)
            if "jump" in kinds or "happy" in kinds or "dance" in kinds:
                per = 0.55 if "jump" in kinds else 0.4
                ph = (tsec % per) / per
                jump = (0.7 if "jump" in kinds else 0.25) * math.sin(math.pi * ph)
                arm_l_side = arm_r_side = math.radians(140) * (0.6 + 0.4 * math.sin(math.pi * ph))
                brow = 0.04
                mouth_open = max(mouth_open, 0.35)
            if "sad" in kinds:
                head_pitch = 0.35
                torso_pitch = 0.12
                brow_tilt = 0.35
                brow = -0.01
            if "angry" in kinds:
                brow, brow_tilt = -0.03, -0.45
                arm_l_side = arm_r_side = math.radians(18)
            if "think" in kinds:
                arm_r = math.radians(120)
                arm_r_side = math.radians(-25)
                head_roll = 0.18
                brow_tilt = 0.25
            if "laugh" in kinds:
                torso_pitch = -0.1 + 0.06 * math.sin(tsec * 18)
                mouth_open = max(mouth_open, 0.6 + 0.3 * math.sin(tsec * 18))
                brow = 0.03
            if "sit" in kinds:
                bob = -0.45
                leg_sw = 0
            talking = sc.get("talker") == c.key or "talk" in kinds
            if talking:
                mouth_open = max(mouth_open, amp)
                head_roll += 0.05 * math.sin(tsec * 5)
                if not (kinds & {"wave", "point", "think", "shocked", "jump", "happy", "dance"}):
                    arm_r = 0.35 + 0.25 * amp          # small gesture while speaking
            # -- write transforms
            c.root.location = (c.pos.x, c.pos.y, jump)
            c.root.rotation_euler = (0, 0, c.yaw)
            c.hips.location = (0, 0, 0.95 + bob)
            c.legs[0].rotation_euler = (leg_sw if "sit" not in kinds else math.radians(-80), 0, 0)
            c.legs[1].rotation_euler = (-leg_sw if "sit" not in kinds else math.radians(-80), 0, 0)
            c.torso.rotation_euler = (torso_pitch, 0, 0)
            c.arms[0].rotation_euler = (-arm_sw - arm_l, arm_l_side, 0)      # left arm (-X side)
            c.arms[1].rotation_euler = (arm_sw - arm_r, -arm_r_side, 0)
            c.neck.rotation_euler = (head_pitch, head_roll, 0)
            blink = 1.0
            if c.blink_next <= f < c.blink_next + 3:
                blink = 0.15
            elif f >= c.blink_next + 3:
                c.blink_next = f + RNG.uniform(2.0, 4.0) * FPS
            for side, (e, br) in zip((-1, 1), zip(c.eyes, c.brows)):
                big = 1.25 if "shocked" in kinds else 1.0
                e.scale = (big, 1, blink * big)
                br.location = (side * 0.17, -0.395, 0.2 + brow)
                br.rotation_euler = (0, side * brow_tilt, 0)
            c.mouth.scale = (1.0 - 0.25 * mouth_open, 1, 1 + 3.2 * mouth_open)
            key_all([c.root, c.hips, c.torso, c.neck, c.mouth] + c.legs + c.arms + c.eyes + c.brows, f)
        cam_targets.append(sc)
    return cam_targets


# ---------------------------------------------------------------- world
def build_world(setting):
    sc = bpy.context.scene
    night = setting == "night"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hexc("#14183a" if night else "#6cc4ff")
    bg.inputs["Strength"].default_value = 0.35 if night else 0.8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    sun.data.energy = 0.6 if night else 2.4
    sun.data.color = (0.6, 0.7, 1.0) if night else (1.0, 0.96, 0.88)
    sun.data.angle = math.radians(3)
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
        return c.root.matrix_world.translation + Vector((0, 0, 2.4))

    for s in scenes:
        shot = s.get("shot", "wide")
        kind, _, arg = shot.partition(":")
        names = [n for n in arg.split(",") if n in chars] or list(chars)
        for f in range(s["start"], s["end"]):
            bpy.context.scene.frame_set(f)
            local = (f - s["start"]) / max(1, s["end"] - s["start"])
            pts = [head(chars[n]) for n in names]
            ctr = sum(pts, Vector()) / len(pts)
            push = ease(local)                            # slow push-in during every shot
            if kind == "close":
                c = chars[names[0]]
                fwd = Vector((math.sin(c.root.rotation_euler.z), -math.cos(c.root.rotation_euler.z), 0))
                # stay on the viewer's side of the street, leaning toward where the face points
                d = (fwd * 0.45 + Vector((0, -1, 0))).normalized()
                pos = ctr + d * (3.4 - 0.7 * push) + Vector((0, 0, 0.15))
                tgt = ctr + Vector((0, 0, -0.15))
            elif kind == "two":
                spread = max((p - ctr).length for p in pts) if len(pts) > 1 else 1
                pos = ctr + Vector((1.2, -(5.5 + spread * 1.4) + 0.9 * push, 0.6))
                tgt = ctr + Vector((0, 0, -0.4))
            elif kind == "follow":
                pos = ctr + Vector((-3.5 + 1.5 * push, -5.5, 1.8))
                tgt = ctr + Vector((0.8, 0, -0.5))
            elif kind == "high":
                pos = ctr + Vector((0, -6.5 + 1.2 * push, 8.5))
                tgt = ctr + Vector((0, 0, -1.6))
            else:   # wide
                spread = max([(p - ctr).length for p in pts] + [1.0])
                pos = ctr + Vector((-2.0 + 1.4 * push, -(9.5 + spread * 1.2) + 1.6 * push, 1.4))
                tgt = ctr + Vector((0, 0, -0.6))
            # tiny handheld drift so it never looks frozen
            pos += Vector((0.05 * math.sin(f * 0.07), 0, 0.04 * math.sin(f * 0.11)))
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
    build_world(PLAN.get("setting", "town"))
    chars = {k: Char(k, v) for k, v in PLAN["characters"].items()}
    animate(chars, scenes, PLAN.get("env", []), total)
    setup_camera(chars, scenes, total)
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
    if first >= 0:
        sc.frame_set(first)
        sc.render.filepath = os.path.join(OUT, f"still_{first}.jpg")
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)


main()
