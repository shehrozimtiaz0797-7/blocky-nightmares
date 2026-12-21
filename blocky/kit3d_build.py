"""Blocky Nightmares 3D blocky kit (owner approved 22 Dec 2026): factory sets + blocky actors driven by a story JSON.
blender -b -P blocky/kit3d_build.py -- out/timing.json MODE OUTDIR [PART NPARTS]   (env STORY = stories/<id>.json)
All characters and sets are original boxes (no outside assets). Catalog: blocky/kit3dcatalog.py
"""

import bpy, bmesh, sys, json, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
TIMING, MODE, OUTDIR = argv[0], argv[1], argv[2]
PART, NPARTS = (int(argv[3]), int(argv[4])) if len(argv) > 4 else (0, 1)
T = json.load(open(TIMING))
FPS = T["fps"]
SH = {s["id"]: s for s in T["shots"]}

random.seed(7)
EX = -200.0          # exterior set lives far away on x
MATS = {}

# ------------------------------------------------------------------ helpers
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
col = scene.collection


def mat(c, kind=None, emit=0.0, unique=False):
    c = tuple(round(v, 3) for v in c)
    k = (c, kind, emit)
    if k in MATS and not unique:
        return MATS[k]
    m = bpy.data.materials.new("m%d" % len(MATS))
    m.diffuse_color = (c[0], c[1], c[2], 1.0)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
    bs.inputs["Roughness"].default_value = 0.55
    if kind == "metal":
        bs.inputs["Metallic"].default_value = 0.75
        bs.inputs["Roughness"].default_value = 0.32
    if kind in ("noise", "tile", "rough"):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if kind == "tile":
            tx = nt.nodes.new("ShaderNodeTexChecker")
            tx.inputs["Scale"].default_value = 1.0
            tx.inputs["Color1"].default_value = (c[0], c[1], c[2], 1)
            tx.inputs["Color2"].default_value = (c[0] * 0.78, c[1] * 0.78, c[2] * 0.78, 1)
            nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
            nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
        else:
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 3.0 if kind == "noise" else 9.0
            nz.inputs["Detail"].default_value = 6.0
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (c[0] * 0.72, c[1] * 0.72, c[2] * 0.72, 1)
            ramp.color_ramp.elements[1].color = (min(1, c[0] * 1.12), min(1, c[1] * 1.12), min(1, c[2] * 1.12), 1)
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    if emit > 0:
        bs.inputs["Emission Color"].default_value = (c[0], c[1], c[2], 1)
        bs.inputs["Emission Strength"].default_value = emit
    MATS[k] = m
    return m


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    col.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


def box(name, size, loc, color, parent=None, bevel=0.0, shadow=True, kind=None, emit=0.0, unique=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.parent = parent
    o.location = loc
    o.data.materials.append(mat(color, kind, emit, unique))
    if bevel > 0:
        b = o.modifiers.new("bev", "BEVEL")
        b.width = bevel; b.segments = 3; b.limit_method = "NONE"
    o.display.show_shadows = shadow
    return o


def text(name, body, loc, rot, size, color, parent=None, emit=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.size = size; cu.extrude = 0.004
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat(color, None, emit))
    o.display.show_shadows = False
    return o


def light(name, kind, loc, power, color=(1, 1, 1), size=1.0, rot=(0, 0, 0), size_y=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = power
    ld.color = color
    if kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size = size
        ld.size_y = size_y or size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = math.radians(size)
    o = bpy.data.objects.new(name, ld)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def key(o, path, f, val, interp="BEZIER"):
    setattr(o, path, val) if not isinstance(val, (tuple, list)) else None
    if isinstance(val, (tuple, list)):
        getattr(o, path)[:] = val
    o.keyframe_insert(path, frame=f)
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - f) < 0.01:
                        kp.interpolation = interp


def show(o, f, on):
    for p in ("hide_render", "hide_viewport"):
        setattr(o, p, not on)
        o.keyframe_insert(p, frame=f)


def fr(shot, frac=0.0):
    s = SH[shot]
    return int(round((s["start"] + s["dur"] * frac) * FPS)) + 1


def fend(shot):
    s = SH[shot]
    return int(round((s["start"] + s["dur"]) * FPS))

# ------------------------------------------------------------------ character
SKIN = (0.97, 0.80, 0.60)


class Char:
    def __init__(self, name, shirt, pants, hair, skin=SKIN, loc=(0, 0, 0), rot=0.0, long_hair=False):
        self.root = r = empty(name, loc)
        r.rotation_euler = (0, 0, rot)
        dark = tuple(c * 0.55 for c in pants)
        self.legs, self.arms = [], []
        for sx in (-1, 1):
            p = empty(name + "_hip", (0.25 * sx, 0, 1.0), r)
            box(name + "_leg", (0.48, 0.48, 0.92), (0, 0, -0.5), pants, p, 0.04)
            box(name + "_shoe", (0.5, 0.52, 0.14), (0, -0.01, -0.93), dark, p, 0.03)
            self.legs.append(p)
        box(name + "_torso", (1.0, 0.52, 1.0), (0, 0, 1.5), shirt, r, 0.05)
        for sx in (-1, 1):
            p = empty(name + "_sh", (0.76 * sx, 0, 1.92), r)
            box(name + "_arm", (0.48, 0.48, 0.96), (0, 0, -0.44), shirt, p, 0.05)
            box(name + "_hand", (0.46, 0.46, 0.2), (0, 0, -1.0), skin, p, 0.05)
            self.arms.append(p)
        # self.arms[0] = right arm (x<0 when facing -y)
        self.head = h = empty(name + "_neck", (0, 0, 2.0), r)
        box(name + "_head", (0.66, 0.62, 0.62), (0, 0, 0.34), skin, h, 0.13)
        box(name + "_hairtop", (0.72, 0.68, 0.16), (0, 0.01, 0.68), hair, h, 0.05)
        box(name + "_hairback", (0.72, 0.16, 0.5 if long_hair else 0.42), (0, 0.27, 0.45 if not long_hair else 0.3), hair, h, 0.04)
        box(name + "_fringe", (0.72, 0.1, 0.12), (0, -0.29, 0.59), hair, h, 0.03)
        if long_hair:
            for sx in (-1, 1):
                box(name + "_side", (0.1, 0.6, 0.6), (0.34 * sx, 0.02, 0.3), hair, h, 0.03)
        self.eyes, self.pupils, self.brows = [], [], []
        for sx in (-1, 1):
            ep = empty(name + "_eye", (0.13 * sx, -0.315, 0.39), h)
            box(name + "_eyew", (0.13, 0.02, 0.17), (0, 0, 0), (1, 1, 1), ep)
            self.pupils.append(box(name + "_pupil", (0.075, 0.02, 0.1), (0, -0.011, -0.02), (0.03, 0.03, 0.05), ep))
            self.brows.append(box(name + "_brow", (0.15, 0.02, 0.035), (0.13 * sx, -0.316, 0.51), tuple(c * 0.6 for c in hair), h))
            self.eyes.append(ep)
        mouth_c = (0.35, 0.1, 0.1)
        self.m_n = box(name + "_mn", (0.17, 0.02, 0.035), (0, -0.316, 0.2), mouth_c, h)
        self.m_o = box(name + "_mo", (0.1, 0.02, 0.12), (0, -0.316, 0.2), mouth_c, h)
        sm = empty(name + "_ms", (0, 0, 0), h)
        box(name + "_ms1", (0.2, 0.02, 0.035), (0, -0.316, 0.18), mouth_c, sm)
        box(name + "_ms2", (0.04, 0.02, 0.07), (0.11, -0.316, 0.21), mouth_c, sm)
        box(name + "_ms3", (0.04, 0.02, 0.07), (-0.11, -0.316, 0.21), mouth_c, sm)
        self.m_s = sm
        self.face(1, "n")

    def blinks(self, f0, f1):
        f = f0 + random.randint(10, 40)
        while f < f1:
            for e in self.eyes:
                key(e, "scale", f - 1, (1, 1, 1))
                key(e, "scale", f + 1, (1, 1, 0.08))
                key(e, "scale", f + 3, (1, 1, 1))
            f += random.randint(60, 120)

    def scared(self, f, on=True):
        for i, b in enumerate(self.brows):
            sx = -1 if i == 0 else 1
            key(b, "location", f, (0.13 * sx, -0.316, 0.56 if on else 0.51), "CONSTANT")
            key(b, "rotation_euler", f, (0, (0.25 if on else 0) * sx, 0), "CONSTANT")
        for p in self.pupils:
            key(p, "scale", f, (0.6, 1, 0.6) if on else (1, 1, 1), "CONSTANT")

    def face(self, f, kind):
        show(self.m_n, f, kind == "n")
        show(self.m_o, f, kind == "o")
        for c in self.m_s.children:
            show(c, f, kind == "s")

    def place(self, f, loc, rot):
        key(self.root, "location", f, loc, "CONSTANT")
        key(self.root, "rotation_euler", f, (0, 0, rot), "CONSTANT")

    def walk(self, f0, f1, p0, p1, rot, step=14):
        key(self.root, "location", f0, p0, "LINEAR")
        key(self.root, "location", f1, p1, "LINEAR")
        key(self.root, "rotation_euler", f0, (0, 0, rot), "CONSTANT")
        f, s = f0, 1
        while f <= f1:
            for i, p in enumerate(self.legs):
                key(p, "rotation_euler", f, (0.45 * s * (1 if i else -1), 0, 0))
            for i, p in enumerate(self.arms):
                key(p, "rotation_euler", f, (-0.4 * s * (1 if i else -1), 0, 0))
            f += step // 2; s = -s
        for p in self.legs + self.arms:
            key(p, "rotation_euler", f1 + 3, (0, 0, 0))


# ------------------------------------------------------------------ world / render
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
scene.world = world
SKY, DARK = (0.42, 0.66, 0.95), (0.03, 0.035, 0.04)

R = scene.render
R.engine = "CYCLES"
R.resolution_x, R.resolution_y, R.resolution_percentage = 720, 1280, 100
R.fps = FPS
cy = scene.cycles
cy.device = "CPU"
cy.samples = int(__import__("os").environ.get("SAMPLES", "14"))
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.04
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 3
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.transmission_bounces = 0
cy.volume_bounces = 0
cy.transparent_max_bounces = 2
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.sample_clamp_indirect = 4.0
R.use_persistent_data = True
R.use_motion_blur = False
R.motion_blur_shutter = 0.45
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.012, 0.018, 0.045, 1)
bg.inputs["Strength"].default_value = 1.0
scene.view_settings.view_transform = "AgX"
for lk in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast"):
    try:
        scene.view_settings.look = lk
        break
    except Exception:
        pass
print("look", scene.view_settings.look, flush=True)
scene.view_settings.exposure = 0.45

# ------------------------------------------------------------------ cameras / shots
cams = {}


def cam(shot, lens, keys, shake=0.0):
    c = bpy.data.objects.new("cam_" + shot, bpy.data.cameras.new("cam_" + shot))
    col.objects.link(c)
    c.data.lens = lens
    c.data.clip_start = 0.05
    c.data.clip_end = 400
    tgt = empty("tgt_" + shot)
    tr = c.constraints.new("TRACK_TO"); tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    for frac, loc, look in keys:
        f = fr(shot, frac)
        key(c, "location", f, loc)
        key(tgt, "location", f, look)
    if shake:
        f0, f1 = fr(shot, keys[0][0]), fend(shot)
        pass
    m = scene.timeline_markers.new(shot, frame=fr(shot))
    m.camera = c
    cams[shot] = c
    return c


def wcolor(f, c):
    pass



# ================================================================== THE NIGHT SHIFT: factory sets (3D blocky style test, 22 Dec)
import os as _os, sys as _sys
_sys.path.insert(0, "blocky")
import kit3dcatalog as K3
OF, CO, HA, CT, LK = (K3.ORIGIN[k][0] for k in ("office", "corridor", "hall", "control", "lockers"))
HAZ_Y, HAZ_K = (0.95, 0.72, 0.1), (0.08, 0.08, 0.09)
CONC, METAL = (0.36, 0.37, 0.39), (0.42, 0.44, 0.47)


def hazard(name, x, y, z, w, d, along_x=True, n=10):
    """yellow/black stripes lying on the floor"""
    for i in range(n):
        c = HAZ_Y if i % 2 == 0 else HAZ_K
        if along_x:
            box(name, (w / n, d, 0.012), (x - w / 2 + (i + 0.5) * w / n, y, z), c)
        else:
            box(name, (w, d / n, 0.012), (x, y - d / 2 + (i + 0.5) * d / n, z), c)


def room(tag, ox, x0, x1, y0, y1, h, wall, floor, fk="noise", ceil=(0.2, 0.2, 0.22), skip=()):
    cx, cy = ox + (x0 + x1) / 2, (y0 + y1) / 2
    box(tag + "_floor", (x1 - x0, y1 - y0, 0.1), (cx, cy, -0.05), floor, kind=fk)
    box(tag + "_ceil", (x1 - x0, y1 - y0, 0.1), (cx, cy, h + 0.05), ceil)
    if "w-" not in skip: box(tag + "_wl", (0.1, y1 - y0, h), (ox + x0, cy, h / 2), wall, kind="noise")
    if "w+" not in skip: box(tag + "_wr", (0.1, y1 - y0, h), (ox + x1, cy, h / 2), wall, kind="noise")
    if "y-" not in skip: box(tag + "_wb", (x1 - x0, 0.1, h), (cx, y0, h / 2), wall, kind="noise")
    if "y+" not in skip: box(tag + "_wf", (x1 - x0, 0.1, h), (cx, y1, h / 2), wall, kind="noise")


# ---- office (x = 0): manager's desk, toy shelves, a window with blinds
room("of", OF, -4, 4, -3.5, 3.5, 3.6, (0.55, 0.47, 0.38), (0.35, 0.24, 0.16))
box("of_desk", (2.6, 1.1, 0.12), (OF, -1.4, 1.1), (0.42, 0.27, 0.16), bevel=0.02)
for dx in (-1.15, 1.15):
    box("of_dleg", (0.15, 1.0, 1.05), (OF + dx, -1.4, 0.53), (0.35, 0.22, 0.13))
box("of_lamp", (0.3, 0.3, 0.25), (OF + 0.9, -1.5, 1.35), (1, 0.85, 0.5), emit=4)
light("of_lamp_l", "POINT", (OF + 0.9, -1.3, 1.8), 90, (1, 0.78, 0.45), 0.3)
box("of_paper", (0.5, 0.4, 0.02), (OF - 0.3, -1.25, 1.17), (0.95, 0.95, 0.9))
for k in range(4):
    box("of_shelf", (3.0, 0.5, 0.08), (OF - 2.2, -3.15, 0.6 + k * 0.75), (0.35, 0.24, 0.15))
    for j in range(5):
        box("of_toy", (0.4, 0.35, 0.4), (OF - 3.3 + j * 0.55, -3.1, 0.85 + k * 0.75),
            random.choice([(0.85, 0.2, 0.2), (0.2, 0.5, 0.85), (0.95, 0.75, 0.15), (0.3, 0.7, 0.35)]), bevel=0.04)
box("of_win", (0.05, 2.0, 1.4), (OF + 3.95, -0.8, 2.0), (0.06, 0.08, 0.14), emit=0.4)
for k in range(9):
    box("of_blind", (0.06, 2.0, 0.05), (OF + 3.9, -0.8, 1.35 + k * 0.16), (0.8, 0.78, 0.7))
box("of_door", (1.2, 0.08, 2.6), (OF + 2.4, 3.46, 1.3), (0.35, 0.22, 0.14), bevel=0.02)
text("of_sign", "MANAGER", (OF + 2.4, 3.4, 2.85), (math.radians(90), 0, math.radians(180)), 0.18, (0.9, 0.85, 0.7), emit=1)
light("of_ceil", "AREA", (OF, 0, 3.4), 120, (1, 0.85, 0.65), 2.0, rot=(0, 0, 0))

# ---- corridor (x = 100): long, lockers, pipes, flickering strip lights, hazard stripes
room("co", CO, -2.2, 2.2, -40, 4, 4.5, (0.3, 0.32, 0.35), CONC, ceil=(0.15, 0.15, 0.17))
for yy in range(-38, 3, 2):
    box("co_locker", (0.5, 0.9, 2.4), (CO - 1.9, yy, 1.2), (0.32, 0.4, 0.5), bevel=0.02, kind="metal")
    box("co_lvent", (0.02, 0.5, 0.25), (CO - 1.64, yy, 2.0), (0.1, 0.1, 0.12))
for zz in (3.6, 3.95):
    box("co_pipe", (0.16, 44, 0.16), (CO + 2.0, -18, zz), METAL, kind="metal")
hazard("co_haz", CO + 1.55, -18, 0.006, 0.4, 44, along_x=False, n=44)
co_lights = []
for k, yy in enumerate(range(0, -40, -6)):
    b = box("co_strip", (0.25, 1.6, 0.08), (CO, yy, 4.42), (1, 0.95, 0.85), emit=5)
    l = light("co_l", "POINT", (CO, yy, 4.0), 140, (0.9, 0.95, 1.0), 0.4)
    co_lights.append(l)
box("co_exit", (1.4, 0.05, 2.6), (CO, -39.9, 1.3), (0.1, 0.1, 0.12))
text("co_exit_t", "EXIT", (CO, -39.85, 3.0), (math.radians(90), 0, 0), 0.35, (1, 0.15, 0.1), emit=6)
light("co_red", "POINT", (CO, -38.5, 3.0), 60, (1, 0.15, 0.1), 0.3)

# ---- factory hall (x = 200): conveyor belt, pillars, crates, hanging lamps
room("ha", HA, -15, 15, -15, 15, 9, (0.32, 0.33, 0.36), CONC, ceil=(0.12, 0.12, 0.14))
BELT_Y = -2.0
box("ha_belt", (30, 2.0, 0.25), (HA, BELT_Y, 1.05), (0.12, 0.12, 0.13), kind="rough")
box("ha_belt_s", (30, 2.2, 0.9), (HA, BELT_Y, 0.45), METAL, kind="metal")
for xx in range(-14, 15, 2):
    box("ha_leg", (0.15, 2.3, 0.1), (HA + xx, BELT_Y, 1.18), (0.6, 0.6, 0.62), kind="metal")
hazard("ha_haz", HA, BELT_Y + 1.6, 0.006, 30, 0.35, along_x=True, n=40)
hazard("ha_haz2", HA, BELT_Y - 1.6, 0.006, 30, 0.35, along_x=True, n=40)
for (px, py) in ((-13.5, 5), (13.5, 5), (-13.5, -10), (0, -10), (13.5, -10), (0, 11.5)):   # kept away from the action
    box("ha_pillar", (0.9, 0.9, 9), (HA + px, py, 4.5), (0.4, 0.4, 0.42), kind="noise")
    for k in range(6):
        box("ha_pstripe", (0.92, 0.92, 0.18), (HA + px, py, 0.3 + k * 0.36), HAZ_Y if k % 2 == 0 else HAZ_K)
for (cx_, cy_, h_) in ((-12, 9, 1.4), (-10.5, 9, 1.4), (-11.2, 9, 2.8), (11, 8.5, 1.4), (12.5, 10, 1.4)):
    box("ha_crate", (1.4, 1.4, 1.4), (HA + cx_, cy_, h_ - 0.7), (0.55, 0.4, 0.22), bevel=0.04, kind="rough")
for xx in (-10, -3, 4, 11):
    box("ha_cord", (0.04, 0.04, 3.5), (HA + xx, 1.0, 7.25), (0.1, 0.1, 0.1))
    box("ha_shade", (1.2, 1.2, 0.35), (HA + xx, 1.0, 5.4), (0.2, 0.22, 0.2), bevel=0.05, kind="metal")
    hl = light("ha_lamp", "SPOT", (HA + xx, 1.0, 5.2), 2600, (1, 0.85, 0.6), 0.3, rot=(0, 0, 0))
    hl.data.spot_size = math.radians(75)
light("ha_fill", "AREA", (HA, 10, 8.0), 1500, (0.55, 0.65, 1.0), 12, rot=(math.radians(-50), 0, 0), size_y=6)
light("ha_front", "AREA", (HA, -11, 7.0), 1500, (0.75, 0.8, 1.0), 12, rot=(math.radians(50), 0, 0), size_y=6)
for mx in (-15.2, 15.2):   # machines swallowing the belt at both ends
    box("ha_mach", (2.5, 3.2, 3.2), (HA + mx, BELT_Y, 1.6), (0.55, 0.15, 0.12), bevel=0.05, kind="metal")
belt_boxes = []

# ---- control room (x = 300): a wall of camera monitors
room("ct", CT, -4, 4, -3, 3, 3.4, (0.22, 0.24, 0.28), (0.2, 0.2, 0.22), ceil=(0.1, 0.1, 0.12))
monitors = []
for r_ in range(4):
    for c_ in range(6):
        m = box("ct_mon", (1.05, 0.05, 0.62), (CT - 2.9 + c_ * 1.16, -2.92, 0.9 + r_ * 0.7),
                random.choice([(0.45, 0.6, 0.75), (0.4, 0.55, 0.5), (0.5, 0.5, 0.65)]), emit=2.2, unique=True, kind="noise")
        monitors.append(m)
box("ct_desk", (7.0, 1.0, 0.1), (CT, -2.0, 1.0), (0.18, 0.18, 0.2), bevel=0.02)
box("ct_kb", (0.8, 0.3, 0.04), (CT - 0.3, -1.9, 1.07), (0.05, 0.05, 0.06))
box("ct_chair", (0.8, 0.8, 0.12), (CT - 0.3, -0.6, 0.6), (0.1, 0.1, 0.12))
light("ct_glow", "AREA", (CT, -2.5, 2.0), 260, (0.55, 0.7, 1.0), 4.0, rot=(math.radians(-90), 0, 0))
light("ct_top", "POINT", (CT, 0.5, 3.1), 90, (0.8, 0.85, 1.0), 0.5)
ct_red = light("ct_red", "POINT", (CT, -1.0, 3.0), 0, (1, 0.1, 0.08), 0.5)

# ---- locker room (x = 400): rows of lockers; the hero hides in locker L3
room("lk", LK, -5, 5, -5, 4, 3.6, (0.3, 0.34, 0.36), (0.5, 0.52, 0.5), fk="tile", ceil=(0.15, 0.15, 0.17))
LOCKX, LY = K3.LOCKX, K3.LY   # locker fronts face -y
for k, lx in enumerate(LOCKX):
    box("lk_back", (0.95, 0.06, 2.7), (LK + lx, LY + 0.45, 1.35), (0.28, 0.34, 0.4), kind="metal")
    box("lk_side", (0.06, 0.9, 2.7), (LK + lx - 0.48, LY, 1.35), (0.3, 0.37, 0.44), kind="metal")
box("lk_side_end", (0.06, 0.9, 2.7), (LK + 3.9, LY, 1.35), (0.3, 0.37, 0.44), kind="metal")
box("lk_top", (8.2, 0.95, 0.08), (LK - 0.1, LY, 2.72), (0.3, 0.37, 0.44), kind="metal")
lk_doors = {}
for k, lx in enumerate(LOCKX):
    piv = empty("lk_piv", (LK + lx - 0.46, LY - 0.45, 0))
    d_ = box("lk_door", (0.9, 0.05, 2.6), (0.45, 0, 1.33), (0.33, 0.42, 0.52), piv, kind="metal")
    for s_ in range(5):
        box("lk_slit", (0.5, 0.06, 0.04), (0.45, -0.01, 2.2 - s_ * 0.1), (0.04, 0.04, 0.05), piv)
    lk_doors[k] = piv
box("lk_bench", (6, 0.6, 0.12), (LK, 0.6, 0.55), (0.45, 0.32, 0.2), bevel=0.02)
for bx in (-2.6, 2.6):
    box("lk_bleg", (0.12, 0.5, 0.5), (LK + bx, 0.6, 0.25), METAL, kind="metal")
lk_light = light("lk_l", "POINT", (LK, 0, 3.3), 220, (0.85, 0.95, 1.0), 0.4)
box("lk_tube", (1.6, 0.2, 0.06), (LK, 0, 3.55), (1, 1, 1), emit=5)
# the view from INSIDE a locker: a door panel with wide slits, moved in front of the camera for 'slits' shots
slit = empty("slit_view", (0, -80, 0))
for zz in [z / 100 for z in range(150, 290, 17)]:
    box("sv_bar", (1.2, 0.03, 0.045), (0, 0, zz), (0.06, 0.07, 0.08), slit, kind="metal")
box("sv_low", (1.2, 0.03, 1.5), (0, 0, 0.74), (0.12, 0.14, 0.17), slit, kind="metal")
key(slit, "location", 1, (0, -80, 0), "CONSTANT")



# ================================================================== 3D blocky kit: actors + shots from the story JSON
STORYJ = json.load(open(_os.environ["STORY"]))
PI = math.pi
F = lambda s, x=0.0: fr(s, x)
E = fend
FT = int(round(T["total"] * FPS))
HIDDEN = (0, 0, -60)
PALE = (0.86, 0.86, 0.82)
LOOKS = {   # shirt, pants, hair, skin, long_hair, extra
    "boy": ((0.78, 0.1, 0.1), (0.15, 0.2, 0.4), (0.3, 0.18, 0.1), SKIN, False, None),
    "girl": ((0.5, 0.25, 0.65), (0.2, 0.2, 0.3), (0.45, 0.22, 0.1), SKIN, True, None),
    "man": ((0.2, 0.35, 0.55), (0.2, 0.2, 0.22), (0.15, 0.1, 0.08), SKIN, False, None),
    "woman": ((0.85, 0.6, 0.2), (0.25, 0.3, 0.5), (0.5, 0.15, 0.1), SKIN, True, None),
    "old_man": ((0.42, 0.28, 0.17), (0.3, 0.22, 0.15), (0.78, 0.78, 0.8), SKIN, False, "glasses"),
    "guard": ((0.15, 0.2, 0.35), (0.12, 0.13, 0.18), (0.1, 0.08, 0.07), SKIN, False, "navy_cap"),
    "worker": ((0.42, 0.44, 0.47), (0.36, 0.38, 0.4), (0.12, 0.12, 0.13), PALE, False, "worker"),
    "shadow": ((0.03, 0.03, 0.035), (0.03, 0.03, 0.035), (0.02, 0.02, 0.02), (0.04, 0.04, 0.045), False, "shadow"),
}
ACTORS, BASEFACE = {}, {}


def make(name, look):
    sh, pa, ha, sk, lh, ex = LOOKS.get(look, LOOKS["boy"])
    c = Char(name, sh, pa, ha, skin=sk, long_hair=lh)
    if ex == "glasses":
        box(name + "_glasses", (0.5, 0.03, 0.1), (0, -0.33, 0.4), (0.1, 0.1, 0.1), c.head)
    if ex == "navy_cap":
        box(name + "_cap", (0.74, 0.72, 0.16), (0, 0, 0.72), (0.12, 0.16, 0.3), c.head)
    if ex == "worker":
        box(name + "_cap", (0.74, 0.72, 0.16), (0, 0, 0.72), (0.85, 0.65, 0.1), c.head)
        for p in c.pupils:
            key(p, "scale", 1, (0.45, 1, 0.45), "CONSTANT")
    if ex == "shadow":
        for e_ in c.eyes:
            box(name + "_glow", (0.14, 0.03, 0.12), (0, -0.012, 0), (1, 1, 1), e_, emit=12)
    BASEFACE[name] = "s" if ex == "worker" else "n"
    c.face(1, BASEFACE[name])
    c.place(1, HIDDEN, 0)
    return c


for who, look in STORYJ.get("cast", {"hero": "boy"}).items():
    ACTORS[who] = make(who, look)
CROWD = [make(f"crowd{i}", "worker") for i in range(8)]
for c in [ACTORS.get("hero")]:
    if c:
        c.blinks(1, FT)

fl = light("flash", "SPOT", (0, -0.5, 1.6), 0, (1, 0.95, 0.8), 0.1, rot=(math.radians(-90), 0, 0))
fl.data.spot_size = math.radians(40)
key(fl.data, "energy", 1, 0, "CONSTANT")


def O(st, p):
    o = K3.ORIGIN[st]
    return Vector((o[0] + p[0], o[1] + p[1], o[2] + (p[2] if len(p) > 2 else 0)))


def spot(st, name):
    return O(st, K3.SETS[st]["spots"][name])


def yaw_to(p_from, p_to):
    d = Vector(p_to) - Vector(p_from)
    return math.atan2(d.x, -d.y) if d.length > 1e-6 else 0.0


def walk(c, f0, f1, p0, p1, rot, step=14):
    c.walk(f0, f1, tuple(p0), tuple(p1), rot, step)
    key(c.root, "location", f1, tuple(p1), "CONSTANT")


def arm(c, i, f, ang, interp="BEZIER"):
    key(c.arms[i], "rotation_euler", f, (ang, 0, 0), interp)


def talk(c, base, f0, f1, step=5):
    f, on = f0, True
    while f < f1:
        c.face(f, "o" if on else base); on = not on; f += step
    c.face(f1, base)


def work_loop(c, f0, f1, ph):
    f = f0 + ph
    while f < f1:
        for i in (0, 1):
            arm(c, i, f, -1.25 + (0.25 if (f // 9 + i) % 2 else -0.15))
        f += 9


def reset(c, f):
    key(c.head, "rotation_euler", f, (0, 0, 0), "CONSTANT")
    for p in c.arms + c.legs:
        key(p, "rotation_euler", f, (0, 0, 0), "CONSTANT")


def cam_keys(s, st, cl0, lk0, cl1, lk1, lens):
    cam(s["id"], lens, [(0.0, tuple(cl0), tuple(lk0)), (1.0, tuple(cl1), tuple(lk1))])


CO_LIGHTS = [o for o in bpy.data.objects if o.name.startswith("co_l") and o.type == "LIGHT"]
LK_LIGHTS = [o for o in bpy.data.objects if o.name.startswith("lk_l") and o.type == "LIGHT"]
MON_RED_DONE = []
hide_door = {}       # locker index -> (frame it closed)

for si, s in enumerate(STORYJ["shots"]):
    sid = s.setdefault("id", f"s{si + 1}")
    st = s["set"]
    f0, f1 = F(sid), E(sid)
    used = set()
    pos = {}        # actor -> (p0, p1, rot)
    cam_def = K3.SETS[st]["cams"].get(s.get("cam"))
    cam_loc0 = O(st, cam_def[0][0]) if cam_def else None
    slit_k = int(s.get("locker", 4)) - 1 if s.get("cam") == "slits" else None
    if slit_k is not None:
        cam_loc0 = O(st, (K3.LOCKX[slit_k], K3.LY, 0))
    # ---- first pass: where every actor stands
    for a in s.get("actors", []):
        who = a["who"]
        if who not in ACTORS:
            continue
        p0 = spot(st, a["at"])
        p1 = spot(st, a["to"]) if a.get("to") and a.get("act") in ("walk", "run", "hide") else p0
        if slit_k is not None and a["at"] == f"locker_{slit_k + 1}":   # seen through the vents: stand back a little
            p0 = p0 + Vector((0, -1.6, 0)); p1 = p1 + Vector((0, -1.6, 0))
        pos[who] = [p0, p1, None]
    for a in s.get("actors", []):
        who = a["who"]
        if who not in pos:
            continue
        p0, p1, _ = pos[who]
        if (p1 - p0).length > 0.05:
            rot = yaw_to(p0, p1)
        else:
            fc = a.get("face", "camera")
            if fc == "camera" and cam_loc0 is not None:
                rot = yaw_to(p0, cam_loc0)
            elif fc == "away" and cam_loc0 is not None:
                rot = yaw_to(p0, cam_loc0) + PI
            elif fc in K3.SETS[st]["spots"] and (spot(st, fc) - p0).length > 0.3:
                rot = yaw_to(p0, spot(st, fc))
            elif fc in pos and (pos[fc][0] - p0).length > 0.3:
                rot = yaw_to(p0, pos[fc][0])
            else:
                rot = yaw_to(p0, cam_loc0) if cam_loc0 is not None else 0.0
        pos[who][2] = rot
    # ---- camera
    cm = s.get("cam")
    if cm in ("close", "follow_actor") and s.get("on") in pos:
        p0, p1, rot = pos[s["on"]]
        fwd = Vector((math.sin(rot), -math.cos(rot), 0))
        if cm == "close":
            hp = p1 + Vector((0, 0, 2.35))
            cam_keys(s, st, hp + fwd * 3.2 + Vector((0.25, 0, 0.15)), hp, hp + fwd * 2.3 + Vector((0.2, 0, 0.1)), hp + Vector((0, 0, 0.05)), 40)
        else:
            cam_keys(s, st, p0 - fwd * 4.0 + Vector((0.6, 0, 2.6)), p0 + fwd * 5 + Vector((0, 0, 1.6)),
                     p1 - fwd * 4.0 + Vector((0.6, 0, 2.6)), p1 + fwd * 5 + Vector((0, 0, 1.6)), 28)
    elif cm == "slits":
        k = slit_k
        lx = O(st, (K3.LOCKX[k], K3.LY, 0))
        key(slit, "location", f0, (lx.x, lx.y - 0.4, 0), "CONSTANT")
        key(slit, "location", f1 + 1, (0, -80, 0), "CONSTANT")
        dr = bpy.data.objects.get(f"lk_piv.{k:03d}" if k else "lk_piv")
        if dr:
            key(dr, "location", 1, tuple(dr.location), "CONSTANT")
            key(dr, "location", f0, (dr.location.x, dr.location.y, -60), "CONSTANT")
            key(dr, "location", f1 + 1, (dr.location.x, dr.location.y, 0), "CONSTANT")
        sl = light("slit_key", "POINT", (lx.x + 0.4, lx.y - 2.0, 3.0), 0, (0.8, 0.9, 1.0), 0.3)
        key(sl.data, "energy", 1, 0, "CONSTANT"); key(sl.data, "energy", f0, 140, "CONSTANT"); key(sl.data, "energy", f1 + 1, 0, "CONSTANT")
        cam_keys(s, st, (lx.x, lx.y + 0.05, 2.25), (lx.x, lx.y - 3, 2.1), (lx.x, lx.y + 0.05, 2.25), (lx.x, lx.y - 3, 2.2), 30)
    else:
        (c0, l0), (c1, l1) = cam_def
        cam_keys(s, st, O(st, c0), O(st, l0), O(st, c1), O(st, l1), 35 if cm in ("desk",) else (26 if cm != "wide" else 22))
    # a soft key light on close-ups so faces are never black
    if cm == "close":
        kl = light("close_key", "POINT", tuple(cams[sid].location), 0, (0.85, 0.9, 1.0), 0.3)
        key(kl.data, "energy", 1, 0, "CONSTANT"); key(kl.data, "energy", f0, 120, "CONSTANT"); key(kl.data, "energy", f1 + 1, 0, "CONSTANT")
    # ---- actors
    for a in s.get("actors", []):
        who = a["who"]
        if who not in pos:
            continue
        c = ACTORS[who]; used.add(who)
        p0, p1, rot = pos[who]
        act, mood = a.get("act", "stand"), a.get("mood", "neutral")
        base = BASEFACE[who]
        reset(c, f0)
        c.scared(f0, mood == "scared")
        c.face(f0, "o" if mood == "scared" else ("s" if mood == "happy" else base))
        if act in ("walk", "run"):
            walk(c, f0, f1 if act == "walk" else max(f0 + 4, F(sid, 0.85)), p0, p1, rot, 16 if act == "walk" else 9)
        elif act == "hide":
            k = int(a["to"].split("_")[1]) - 1
            inside = O(st, (K3.LOCKX[k], K3.LY, 0))
            dr = bpy.data.objects.get(f"lk_piv.{k:03d}" if k else "lk_piv")
            walk(c, f0, F(sid, 0.45), p0, p1, rot, 9)
            if dr:
                key(dr, "rotation_euler", 1, (0, 0, 0), "CONSTANT")
                key(dr, "rotation_euler", F(sid, 0.2), (0, 0, 0)); key(dr, "rotation_euler", F(sid, 0.35), (0, 0, -1.9))
                key(dr, "rotation_euler", F(sid, 0.62), (0, 0, -1.9)); key(dr, "rotation_euler", F(sid, 0.7), (0, 0, 0), "CONSTANT")
            walk(c, F(sid, 0.45), F(sid, 0.58), p1, inside, PI, 9)
            key(c.root, "rotation_euler", F(sid, 0.62), (0, 0, 0), "CONSTANT")
        else:
            c.place(f0, tuple(p0), rot)
            key(c.root, "location", f1, tuple(p0 + Vector((math.sin(rot), -math.cos(rot), 0)) * 0.12), "CONSTANT")
            if act == "sit":
                for p in c.legs:
                    key(p, "rotation_euler", f0, (-1.45, 0, 0), "CONSTANT")
                key(c.root, "location", f0, tuple(p0 + Vector((0, 0, -0.45))), "CONSTANT")
                key(c.root, "location", f1, tuple(p0 + Vector((0, 0, -0.45))), "CONSTANT")
            if act == "point":
                arm(c, 1, F(sid, 0.3), 0); arm(c, 1, F(sid, 0.42), -1.6); arm(c, 1, F(sid, 0.85), -1.6); arm(c, 1, f1, 0)
            if act == "work":
                work_loop(c, f0, f1, si * 3)
            if act == "turn_head":
                key(c.head, "rotation_euler", F(sid, 0.42), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.42) + 5, (0, 0, PI), "CONSTANT")
            if act == "look_back":
                key(c.head, "rotation_euler", F(sid, 0.35), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.5), (0, 0, 2.4), "CONSTANT")
            if act == "peek":
                fwd = Vector((math.sin(rot), -math.cos(rot), 0))
                room = (cam_loc0 - p0).length - 1.0 if cam_loc0 is not None else 1.35
                lean = max(0.2, min(1.45, room))
                key(c.root, "location", F(sid, 0.5), tuple(p0), "LINEAR")
                key(c.root, "location", F(sid, 0.8), tuple(p0 + fwd * lean + Vector((0, 0, -0.15))), "CONSTANT")
                key(c.root, "location", f1, tuple(p0 + fwd * lean + Vector((0, 0, -0.15))), "CONSTANT")
        if a.get("talk") or act == "talk":
            talk(c, "o" if mood == "scared" else base, F(sid, 0.08), F(sid, 0.92))
        if who == "hero":
            fl.parent = c.root
            key(fl.data, "energy", f0, 800 if a.get("flashlight") else 0, "CONSTANT")
    for who, c in ACTORS.items():
        if who not in used:
            c.place(f0, HIDDEN, 0)
    # ---- crowd of belt workers
    cr = s.get("crowd")
    for i, c in enumerate(CROWD):
        if cr is not None and st == "hall":
            p = spot(st, f"belt_{i + 1}")
            reset(c, f0)
            c.place(f0, tuple(p), PI)
            work_loop(c, f0, f1, i * 2)
            if cr.get("heads"):
                key(c.head, "rotation_euler", F(sid, 0.42), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.42) + 5, (0, 0, PI), "CONSTANT")
            if cr.get("look"):
                key(c.head, "rotation_euler", f0, (0, 0, PI), "CONSTANT")
        else:
            c.place(f0, HIDDEN, 0)
    # ---- light moods
    lt = s.get("light", "normal")
    if st == "corridor" and lt in ("flicker", "dark"):
        for k, l in enumerate(CO_LIGHTS):
            for f in range(f0, f1, 7):
                key(l.data, "energy", f, (140 if (f // 7 + k) % 3 else 10) if lt == "flicker" else 18, "CONSTANT")
            key(l.data, "energy", f1 + 1, 140, "CONSTANT")
    if st == "lockers" and lt in ("flicker", "dark"):
        for l in LK_LIGHTS:
            for f in range(f0, f1, 11):
                key(l.data, "energy", f, (220 if random.random() > 0.3 else 25) if lt == "flicker" else 30, "CONSTANT")
            key(l.data, "energy", f1 + 1, 220, "CONSTANT")
    if st == "control" and lt == "red" and not MON_RED_DONE:
        MON_RED_DONE.append(1)
        for m in monitors:
            try:
                node = m.active_material.node_tree.nodes["Principled BSDF"]
                node.inputs["Emission Color"].keyframe_insert("default_value", frame=1)
                node.inputs["Emission Color"].keyframe_insert("default_value", frame=F(sid, 0.29))
                node.inputs["Emission Color"].default_value = (1, 0.08, 0.05, 1)
                node.inputs["Emission Color"].keyframe_insert("default_value", frame=F(sid, 0.3))
            except Exception:
                pass
        key(ct_red.data, "energy", 1, 0, "CONSTANT"); key(ct_red.data, "energy", F(sid, 0.3), 250, "CONSTANT")

# conveyor boxes flow along +x for the whole film
SPEED = 1.1 / FPS
for k in range(40):
    x0 = -15 - k * 2.0 + 16
    b = box("belt_box", (0.9, 0.9, 0.7), (HA + x0, BELT_Y, 1.53), random.choice([(0.85, 0.2, 0.2), (0.2, 0.5, 0.85), (0.95, 0.75, 0.15)]), bevel=0.05)
    key(b, "location", 1, (HA + x0, BELT_Y, 1.53), "LINEAR")
    key(b, "location", FT, (HA + x0 + SPEED * FT, BELT_Y, 1.53), "LINEAR")

# ================================================================== camera handheld + render
scene.frame_start = 1
scene.frame_end = FT
F_END = FT
SHAKY = {s["id"] for s in STORYJ["shots"] if s.get("cam") in ("close", "slits") or any(a.get("act") == "run" for a in s.get("actors", []))}
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 40
                m.strength = 0.035 if sid in SHAKY else 0.015
                m.phase = random.uniform(0, 100)

# ------------------------------------------------------------------ render
if MODE == "stills":
    R.image_settings.file_format = "PNG"
    only = [x for x in __import__("os").environ.get("ONLY", "").split(",") if x]
    for si, s in enumerate(T["shots"]):
        if only and s["id"] not in only:
            continue
        if si % NPARTS != PART:
            continue
        for frac in (0.2, 0.75):
            f = fr(s["id"], frac)
            scene.frame_set(f)
            scene.camera = cams[s["id"]]
            R.filepath = f"{OUTDIR}/{s['id']}_{int(frac*100):02d}.png"
            bpy.ops.render.render(write_still=True)
            print("still", s["id"], f, flush=True)
else:
    R.image_settings.file_format = "FFMPEG"
    R.ffmpeg.format = "MPEG4"
    R.ffmpeg.codec = "H264"
    R.ffmpeg.constant_rate_factor = "HIGH"
    R.ffmpeg.ffmpeg_preset = "GOOD"
    F = scene.frame_end
    per = -(-F // NPARTS)
    scene.frame_start = 1 + PART * per
    scene.frame_end = min(F, (PART + 1) * per)
    R.filepath = f"{OUTDIR}/p{PART}_"
    print("frames", scene.frame_start, scene.frame_end, flush=True)
    bpy.ops.render.render(animation=True)
print("done", flush=True)

