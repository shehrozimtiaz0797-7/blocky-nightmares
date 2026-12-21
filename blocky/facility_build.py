"""Blocky Nightmares, 3D blocky style (22 Dec 2026): factory sets + scripted actors for blocky/factory1.py.
blender -b -P blocky/facility_build.py -- out/timing.json MODE OUTDIR [PART NPARTS]
All characters and sets are original boxes (no outside assets).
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
OF, CO, HA, CT, LK = 0.0, 100.0, 200.0, 300.0, 400.0   # office, corridor, hall, control room, locker room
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
for (px, py) in ((-9, 5), (0, 5), (9, 5), (-9, -9), (0, -9), (9, -9)):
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
LOCKX = [-3.6, -2.6, -1.6, -0.6, 0.4, 1.4, 2.4, 3.4]
LY = 3.1                     # locker fronts face -y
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
# the view from INSIDE locker 3: a door panel with slits right in front of the camera
HIDE = 3
hx_ = LK + LOCKX[HIDE]
slit = empty("slit_view", (hx_, LY - 0.3, 0))
for zz in [z / 100 for z in range(150, 290, 17)]:
    box("sv_bar", (1.2, 0.03, 0.045), (0, 0, zz), (0.06, 0.07, 0.08), slit, kind="metal")
box("sv_low", (1.2, 0.03, 1.5), (0, 0, 0.74), (0.12, 0.14, 0.17), slit, kind="metal")
key(slit, "location", 1, (hx_, -80, 0), "CONSTANT")   # only there during the 'slits' shot (moved in below)

# ================================================================== characters (3D blocky, all original)
hero = Char("hero", (0.78, 0.1, 0.1), (0.15, 0.2, 0.4), (0.3, 0.18, 0.1))
boss = Char("boss", (0.42, 0.28, 0.17), (0.3, 0.22, 0.15), (0.78, 0.78, 0.8))
box("boss_glasses", (0.5, 0.03, 0.1), (0, -0.33, 0.4), (0.1, 0.1, 0.1), boss.head)
PALE = (0.86, 0.86, 0.82)
workers = []
for i in range(9):
    w = Char(f"w{i}", (0.42, 0.44, 0.47), (0.36, 0.38, 0.4), (0.12, 0.12, 0.13), skin=PALE)
    box(f"w{i}_cap", (0.74, 0.72, 0.16), (0, 0, 0.72), (0.85, 0.65, 0.1), w.head)
    w.face(1, "s")
    for p in w.pupils:
        key(p, "scale", 1, (0.45, 1, 0.45), "CONSTANT")
    workers.append(w)
stalker = workers[8]          # the 13th worker who follows the hero
for c in [hero, boss] + workers:
    c.place(1, (0, 0, -60), 0)
for c in [hero, boss]:
    c.blinks(1, int(round(T["total"] * FPS)))

# flashlight in the hero's hand
fl = light("flash", "SPOT", (0, -0.5, 1.6), 0, (1, 0.95, 0.8), 0.1, rot=(math.radians(-90), 0, 0))
fl.parent = hero.root
fl.data.spot_size = math.radians(40)

PI = math.pi
F = lambda s, x=0.0: fr(s, x)
E = fend


def walk(c, f0, f1, p0, p1, rot, step=14):
    """Char.walk, but the character then STAYS at p1 (no slide toward the next key)"""
    c.walk(f0, f1, p0, p1, rot, step)
    key(c.root, "location", f1, p1, "CONSTANT")


def arm(c, i, f, ang, interp="BEZIER"):
    key(c.arms[i], "rotation_euler", f, (ang, 0, 0), interp)


def talk(c, f0, f1, step=5):
    f, on = f0, True
    while f < f1:
        c.face(f, "o" if on else "n"); on = not on; f += step
    c.face(f1, "n")


def work_loop(w, f0, f1, ph):
    f = f0 + ph
    while f < f1:
        for i in (0, 1):
            arm(w, i, f, -1.25 + (0.25 if (f // 9 + i) % 2 else -0.15))
        f += 9


# ---- 1. office: hero walks in, the manager waits behind the desk
s = "office"
boss.place(F(s), (OF, -2.2, 0), PI)
walk(hero, F(s), F(s, 0.75), (OF + 2.4, 2.8, 0), (OF + 0.4, -0.2, 0), math.radians(-33), step=16)
hero.face(F(s), "s")
cam(s, 24, [(0.0, (OF - 3.2, 2.9, 3.2), (OF + 0.6, -0.8, 1.6)), (1.0, (OF - 2.6, 2.2, 2.9), (OF + 0.2, -1.2, 1.7))])

# ---- 2. manager close: points a finger, talks
s = "boss"
hero.place(F(s), (OF + 0.4, -0.2, 0), 0); hero.face(F(s), "n")
talk(boss, F(s, 0.1), F(s, 0.9))
arm(boss, 1, F(s, 0.35), 0); arm(boss, 1, F(s, 0.45), -1.6); arm(boss, 1, F(s, 0.9), -1.6); arm(boss, 1, E(s), 0)
key(boss.head, "rotation_euler", F(s, 0.5), (0.12, 0, 0)); key(boss.head, "rotation_euler", F(s, 0.7), (0, 0, 0))
hero.place(F(s), (OF - 0.9, -0.3, 0), math.radians(-25))
cam(s, 35, [(0.0, (OF + 1.7, 0.4, 2.55), (OF, -2.2, 2.35)), (1.0, (OF + 1.4, 0.0, 2.5), (OF, -2.2, 2.4))])

# ---- 3. corridor patrol: camera follows behind the hero, flashlight on
s = "patrol"
walk(hero, F(s), E(s), (CO, -1, 0), (CO, -11, 0), 0, step=18)
key(fl.data, "energy", F(s), 0, "CONSTANT"); key(fl.data, "energy", F(s) + 1, 900, "CONSTANT")
cam(s, 28, [(0.0, (CO + 0.7, 3.5, 3.2), (CO, -6, 1.8)), (1.0, (CO + 0.7, -6.5, 3.2), (CO, -16, 1.8))])

# ---- 4. the hall: workers at the belt, boxes moving, hero arrives
s = "hall"
for i, w in enumerate(workers[:8]):
    w.place(F(s), (HA - 10.5 + i * 3.0, BELT_Y - 1.75, 0), PI)          # facing the belt (+y)
    work_loop(w, F(s), E("heads"), i * 2)
walk(hero, F(s), F(s, 0.8), (HA - 13, 6, 0), (HA - 9, 3.2, 0), math.radians(55), step=18)
cam(s, 22, [(0.0, (HA + 6, 14, 8.0), (HA - 2, -2, 1.0)), (1.0, (HA + 4, 12, 6.2), (HA - 3, -2, 1.2))])
# conveyor boxes flow along +x for the whole film
FT = int(round(T["total"] * FPS))
SPEED = 1.1 / FPS
for k in range(40):
    x0 = -15 - k * 1.6 * 1.25 + 1.6 * 10
    b = box("belt_box", (0.9, 0.9, 0.7), (HA + x0, BELT_Y, 1.53), random.choice([(0.85, 0.2, 0.2), (0.2, 0.5, 0.85), (0.95, 0.75, 0.15)]),
            bevel=0.05)
    key(b, "location", 1, (HA + x0, BELT_Y, 1.53), "LINEAR")
    key(b, "location", FT, (HA + x0 + SPEED * FT, BELT_Y, 1.53), "LINEAR")

# ---- 5. close on one smiling worker (slow push in)
s = "smile"
w = workers[3]
wl = Vector((HA - 10.5 + 3 * 3.0, BELT_Y - 1.75, 0))
cam(s, 40, [(0.0, (wl.x + 0.3, wl.y - 4.2, 2.6), (wl.x, wl.y, 2.35)), (1.0, (wl.x + 0.2, wl.y - 2.4, 2.5), (wl.x, wl.y, 2.4))])
sk = light("smile_key", "POINT", (wl.x + 0.6, wl.y - 1.7, 3.0), 0, (0.85, 0.9, 1.0), 0.3)
key(sk.data, "energy", 1, 0, "CONSTANT"); key(sk.data, "energy", F(s), 160, "CONSTANT"); key(sk.data, "energy", E(s) + 1, 0, "CONSTANT")
# for the close-up the worker looks at the camera, still smiling
key(w.head, "rotation_euler", F(s), (0, 0, PI), "CONSTANT")
key(w.head, "rotation_euler", E(s) + 1, (0, 0, 0), "CONSTANT")
hero.place(F(s), (0, 0, -60), 0)

# ---- 6/7. control room: counting on the monitors, then thirteen
s = "monitors"
hero.place(F(s), (CT - 0.3, -1.2, 0), 0); hero.face(F(s), "n")
key(fl.data, "energy", F(s), 0, "CONSTANT")
arm(hero, 0, F(s, 0.3), 0); arm(hero, 0, F(s, 0.45), -1.4); arm(hero, 0, F(s, 0.9), -1.4)
cam(s, 26, [(0.0, (CT + 1.6, 2.6, 3.0), (CT - 0.4, -2.9, 1.8)), (1.0, (CT + 1.2, 1.6, 2.8), (CT - 0.4, -2.9, 1.9))])
s = "thirteen"
hero.place(F(s), (CT - 0.3, -1.2, 0), 0)
key(hero.root, "rotation_euler", F(s, 0.3), (0, 0, 0), "LINEAR"); key(hero.root, "rotation_euler", F(s, 0.5), (0, 0, PI - 0.15), "CONSTANT")
arm(hero, 0, F(s), -1.4); arm(hero, 0, F(s, 0.3), 0)
hero.scared(F(s, 0.45)); hero.face(F(s, 0.45), "o")
for m in monitors:
    mm = m.active_material
    try:
        node = mm.node_tree.nodes["Principled BSDF"]
        node.inputs["Emission Color"].keyframe_insert("default_value", frame=1)
        node.inputs["Emission Color"].keyframe_insert("default_value", frame=F(s, 0.29))
        node.inputs["Emission Color"].default_value = (1, 0.08, 0.05, 1)
        node.inputs["Emission Color"].keyframe_insert("default_value", frame=F(s, 0.3))
    except Exception:
        pass
key(ct_red.data, "energy", F(s, 0.29), 0, "CONSTANT"); key(ct_red.data, "energy", F(s, 0.3), 250, "CONSTANT")
cam(s, 38, [(0.0, (CT - 0.1, 0.9, 2.7), (CT - 0.3, -1.2, 2.45)), (1.0, (CT - 0.15, 0.5, 2.65), (CT - 0.3, -1.2, 2.45))])

# ---- 8. corridor run: the hero runs at the camera, the 13th worker walks behind
s = "run"
hero.scared(F(s))
hero.face(F(s), "o")
walk(hero, F(s), E(s), (CO, -22, 0), (CO, -4, 0), PI, step=10)
for i in (0, 1):
    arm(hero, i, E(s) - 1, -0.6)
walk(stalker, F(s), E(s), (CO + 0.3, -34, 0), (CO + 0.3, -24, 0), PI, step=22)
key(fl.data, "energy", F(s), 700, "CONSTANT")
cam(s, 26, [(0.0, (CO - 0.5, -12, 2.4), (CO, -26, 1.8)), (1.0, (CO - 0.5, 0.5, 2.6), (CO, -12, 1.9))])
for k, l in enumerate(co_lights):   # flicker
    for f in range(F(s), E(s), 7):
        key(l.data, "energy", f, 140 if (f // 7 + k) % 3 else 10, "CONSTANT")

# ---- 9. locker room: runs in and shuts himself inside locker 3
s = "hide"
stalker.place(F(s), (0, 0, -60), 0)
key(fl.data, "energy", F(s), 0, "CONSTANT")
walk(hero, F(s), F(s, 0.45), (LK - 2.6, -2.4, 0), (hx_, LY - 1.0, 0), math.radians(150), step=10)
key(lk_doors[HIDE], "rotation_euler", 1, (0, 0, 0), "CONSTANT")
key(lk_doors[HIDE], "rotation_euler", F(s, 0.2), (0, 0, 0))
key(lk_doors[HIDE], "rotation_euler", F(s, 0.35), (0, 0, -1.9))
walk(hero, F(s, 0.45), F(s, 0.58), (hx_, LY - 1.0, 0), (hx_, LY, 0), PI, step=10)
key(hero.root, "rotation_euler", F(s, 0.62), (0, 0, 0), "CONSTANT")
key(lk_doors[HIDE], "rotation_euler", F(s, 0.62), (0, 0, -1.9))
key(lk_doors[HIDE], "rotation_euler", F(s, 0.7), (0, 0, 0), "CONSTANT")
cam(s, 22, [(0.0, (LK + 3.5, -4.2, 3.0), (LK - 0.5, 1.5, 1.4)), (1.0, (LK + 2.6, -3.4, 2.8), (hx_, LY, 1.6))])
for f in range(F(s), E("slits"), 11):
    key(lk_light.data, "energy", f, 220 if random.random() > 0.25 else 25, "CONSTANT")

# ---- 10. inside the locker: the worker walks past, stops, and leans to the slits
s = "slits"
hero.place(F(s), (0, 0, -60), 0)
key(slit, "location", F(s), (hx_, LY - 0.4, 0), "CONSTANT")
key(slit, "location", E(s) + 1, (hx_, -80, 0), "CONSTANT")
walk(stalker, F(s), F(s, 0.45), (hx_ - 3.5, LY - 2.6, 0), (hx_, LY - 2.6, 0), math.radians(90), step=22)
# the real (solid) door of locker 3 steps aside for this shot; the slit panel stands in for it
key(lk_doors[HIDE], "location", 1, tuple(lk_doors[HIDE].location), "CONSTANT")
key(lk_doors[HIDE], "location", F(s), (hx_ - 0.46, LY - 0.45, -60), "CONSTANT")
key(lk_doors[HIDE], "location", E(s) + 1, (hx_ - 0.46, LY - 0.45, 0), "CONSTANT")
key(stalker.root, "rotation_euler", F(s, 0.55), (0, 0, PI), "CONSTANT")
key(stalker.root, "location", F(s, 0.6), (hx_, LY - 2.6, 0), "LINEAR")
key(stalker.root, "location", F(s, 0.85), (hx_, LY - 1.15, -0.15), "CONSTANT")
talk(stalker, F(s, 0.55), F(s, 0.95), 4)
sl_ = light("slit_key", "POINT", (hx_ + 0.4, LY - 2.0, 3.0), 0, (0.8, 0.9, 1.0), 0.3)
key(sl_.data, "energy", 1, 0, "CONSTANT"); key(sl_.data, "energy", F(s), 140, "CONSTANT"); key(sl_.data, "energy", E(s) + 1, 0, "CONSTANT")
cam(s, 30, [(0.0, (hx_, LY + 0.05, 2.25), (hx_, LY - 3, 2.1)), (1.0, (hx_, LY + 0.05, 2.25), (hx_, LY - 3, 2.2))])

# ---- 11. back in the hall: every worker turns their head round at once
s = "heads"
stalker.place(F(s), (0, 0, -60), 0)
for i, w in enumerate(workers[:8]):
    key(w.head, "rotation_euler", F(s), (0, 0, 0), "CONSTANT")
    key(w.head, "rotation_euler", F(s, 0.42), (0, 0, 0))
    key(w.head, "rotation_euler", F(s, 0.42) + 5, (0, 0, PI), "CONSTANT")
    w.face(F(s), "s")
cam(s, 24, [(0.0, (HA - 4.5, -9.0, 3.0), (HA - 4.5, BELT_Y - 1.75, 2.1)), (1.0, (HA - 4.5, -7.6, 2.8), (HA - 4.5, BELT_Y - 1.75, 2.2))])

# ================================================================== camera handheld + render
scene.frame_start = 1
scene.frame_end = int(round(T["total"] * FPS))
F_END = scene.frame_end
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 40
                m.strength = 0.035 if sid in ("run", "slits", "thirteen", "heads") else 0.015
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

