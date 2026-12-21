"""Blocky 3D story test (Blender 4.2, Workbench engine).
blender -b -P blocky/build.py -- out/timing.json MODE OUTDIR
MODE = stills (one PNG per shot) | full (H.264 video without audio)
All shapes are simple boxes (original blocky characters, no outside assets).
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
scene.view_settings.exposure = 0.0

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



# ================================================================== HORROR #1 SETS
HX, BX, SX2, PX2 = -200.0, 0.0, 200.0, 400.0   # exterior, bedroom, stairs, phone close-up

# ------------------------------------------------------------------ exterior: house at night
box("hx_ground", (60, 60, 0.4), (HX, 0, -0.2), (0.16, 0.3, 0.14), kind="rough")
box("hx_path", (1.6, 8, 0.42), (HX, -7, -0.18), (0.4, 0.38, 0.36), kind="rough")
box("hx_house", (10, 7, 6.2), (HX, 0, 3.1), (0.72, 0.68, 0.62), bevel=0.05, kind="noise")
for sx in (-1, 1):
    r = box("hx_roof", (5.9, 7.8, 0.35), (HX + 2.45 * sx, 0, 7.35), (0.28, 0.14, 0.12), bevel=0.04, kind="rough")
    r.rotation_euler = (0, math.radians(35 * sx), 0)
box("hx_gable", (7.0, 6.6, 0.1), (HX, 0, 6.3), (0.72, 0.68, 0.62))
box("hx_door", (1.4, 0.15, 2.3), (HX - 2.5, -3.55, 1.15), (0.3, 0.16, 0.1), bevel=0.02)
box("hx_porch", (0.4, 0.3, 0.25), (HX - 2.5, -3.6, 2.6), (1, 0.75, 0.4), emit=3)
for wx, wz, lit in ((1.0, 1.6, False), (3.4, 1.6, False), (-3.4, 4.5, False), (-1.0, 4.5, False), (2.4, 4.5, True)):
    box("hx_win", (1.5, 0.12, 1.3), (HX + wx, -3.52, wz), (1, 0.72, 0.35) if lit else (0.04, 0.05, 0.08), bevel=0.02, emit=5 if lit else 0)
    box("hx_sill", (1.7, 0.25, 0.12), (HX + wx, -3.6, wz - 0.72), (0.85, 0.85, 0.85))
light("hx_win_l", "POINT", (HX + 2.4, -4.6, 4.5), 120, (1, 0.7, 0.35), 0.6)
light("hx_porch_l", "POINT", (HX - 2.5, -4.3, 2.4), 80, (1, 0.75, 0.4), 0.3)
for tx, tz in ((-9, 0), (-13, 0), (9, 0), (14, 0), (-7, 9), (8, 10)):
    h = random.uniform(3.5, 5)
    box("hx_trunk", (0.5, 0.5, h), (HX + tx, -2 + tz, h / 2), (0.18, 0.12, 0.08))
    box("hx_crown", (2.8, 2.8, 2.8), (HX + tx, -2 + tz, h + 1.0), (0.07, 0.16, 0.08), bevel=0.25, kind="noise")
for fx in range(-8, 9):
    box("hx_fence", (0.15, 0.15, 1.0), (HX + fx * 1.0, -9.5, 0.5), (0.5, 0.48, 0.45))
box("hx_rail", (17, 0.1, 0.12), (HX, -9.5, 0.8), (0.5, 0.48, 0.45))
box("hx_moon", (3, 0.5, 3), (HX - 6, 45, 19), (0.95, 0.95, 1.0), bevel=0.3, emit=8)
light("hx_moon_sun", "SUN", (HX, 0, 30), 0.5, (0.55, 0.65, 1.0), 1.5, rot=(math.radians(55), 0, math.radians(-30)))
light("hx_fill", "AREA", (HX, -25, 6), 2500, (0.45, 0.55, 1.0), 20, rot=(math.radians(80), 0, 0), size_y=12)

# ------------------------------------------------------------------ bedroom (x≈0)
BW = (0.36, 0.42, 0.52)          # blue-grey walls
box("bd_floor", (5, 6.4, 0.1), (BX, 0.7, -0.05), (0.42, 0.28, 0.17), kind="noise")
box("bd_wall_b", (5, 0.1, 3), (BX, -2.55, 1.5), BW, kind="noise")
box("bd_wall_l", (0.1, 5, 3), (BX - 2.55, 0, 1.5), BW, kind="noise")
box("bd_wall_r", (0.1, 5, 3), (BX + 2.55, 0, 1.5), BW, kind="noise")
box("bd_wall_fL", (3.3, 0.1, 3), (BX - 0.9, 2.55, 1.5), BW, kind="noise")
box("bd_wall_fR", (0.85, 0.1, 3), (BX + 2.1, 2.55, 1.5), BW, kind="noise")
box("bd_wall_fT", (0.95, 0.1, 0.9), (BX + 1.2, 2.55, 2.55), BW, kind="noise")
box("bd_ceil", (5.2, 5.2, 0.1), (BX, 0, 3.0), (0.6, 0.6, 0.62))
door = box("bd_door", (0.9, 0.07, 2.04), (BX + 1.2, 2.52, 1.08), (0.55, 0.36, 0.22), bevel=0.015, kind="noise")
box("bd_knob", (0.08, 0.1, 0.08), (BX + 0.85, 2.46, 1.0), (0.8, 0.7, 0.3), kind="metal")
box("bd_frame", (1.1, 0.14, 0.1), (BX + 1.2, 2.5, 2.12), (0.8, 0.78, 0.75))
# hallway behind the door: warm light leaks under the door
box("hw_floor", (3, 2, 0.1), (BX + 1.2, 3.6, -0.05), (0.42, 0.28, 0.17))
box("hw_back", (3, 0.1, 3), (BX + 1.2, 4.6, 1.5), (0.4, 0.35, 0.3))
box("hw_ceil", (3, 2.2, 0.1), (BX + 1.2, 3.6, 3.0), (0.4, 0.35, 0.3))
box("hw_l", (0.1, 2.2, 3), (BX - 0.3, 3.6, 1.5), (0.4, 0.35, 0.3))
box("hw_r", (0.1, 2.2, 3), (BX + 2.7, 3.6, 1.5), (0.4, 0.35, 0.3))
light("hw_light", "AREA", (BX + 1.2, 3.4, 0.6), 160, (1, 0.7, 0.4), 1.0, rot=(math.radians(-90), 0, 0))
feet = [box("feet", (0.32, 0.5, 0.18), (BX + 1.02 + 0.36 * k, 2.95, -50), (0.05, 0.05, 0.05)) for k in range(2)]
# bed, nightstand, desk, rug, posters, window
box("bed_frame", (1.3, 2.4, 0.35), (BX - 1.8, -1.2, 0.18), (0.3, 0.2, 0.14), bevel=0.03)
box("bed_matt", (1.2, 2.3, 0.22), (BX - 1.8, -1.2, 0.46), (0.9, 0.9, 0.88), bevel=0.05)
box("bed_head", (1.3, 0.12, 1.0), (BX - 1.8, -2.42, 0.5), (0.3, 0.2, 0.14), bevel=0.03)
box("pillow", (0.9, 0.4, 0.16), (BX - 1.8, -2.05, 0.64), (0.85, 0.88, 0.95), bevel=0.06)
box("blanket", (1.34, 1.5, 0.42), (BX - 1.8, -0.5, 0.74), (0.2, 0.32, 0.6), bevel=0.06, kind="rough")
box("stand", (0.6, 0.5, 0.6), (BX - 0.85, -2.15, 0.3), (0.3, 0.2, 0.14), bevel=0.03)
box("clock", (0.3, 0.12, 0.16), (BX - 0.85, -2.1, 0.68), (0.05, 0.05, 0.05))
text("clock_t", "2:00", (BX - 0.85, -2.17, 0.68), (math.radians(90), 0, 0), 0.1, (1, 0.15, 0.1), emit=6)
box("desk", (1.4, 0.7, 0.08), (BX + 1.7, -2.1, 0.8), (0.5, 0.36, 0.24), bevel=0.02)
for lx in (-0.6, 0.6):
    box("desk_leg", (0.08, 0.6, 0.78), (BX + 1.7 + lx, -2.1, 0.39), (0.4, 0.28, 0.18))
box("monitor", (0.7, 0.06, 0.45), (BX + 1.7, -2.3, 1.15), (0.05, 0.05, 0.06), bevel=0.02)
box("rug", (2.0, 1.4, 0.02), (BX + 0.4, 0.4, 0.01), (0.55, 0.15, 0.15), kind="rough")
box("poster1", (0.8, 0.03, 1.1), (BX + 0.2, -2.49, 1.8), (0.85, 0.6, 0.2))
box("poster2", (0.03, 0.9, 0.7), (BX + 2.49, -0.6, 1.9), (0.2, 0.55, 0.7))
box("window", (0.05, 1.2, 1.1), (BX - 2.49, 1.2, 1.7), (0.35, 0.45, 0.8), emit=1.2)
box("win_bar", (0.06, 0.06, 1.1), (BX - 2.47, 1.2, 1.7), (0.8, 0.8, 0.8))
box("win_bar2", (0.06, 1.2, 0.06), (BX - 2.47, 1.2, 1.7), (0.8, 0.8, 0.8))
light("moonlight", "AREA", (BX - 2.3, 1.2, 1.7), 60, (0.5, 0.62, 1.0), 1.1, rot=(0, math.radians(-90), 0))
light("room_dim", "POINT", (BX, 0, 2.7), 12, (0.6, 0.7, 1.0), 1.0)

# ------------------------------------------------------------------ stairs (x≈200), descending toward -y
box("st_top", (2.0, 3.0, 0.1), (SX2, 1.2, -0.05), (0.42, 0.28, 0.17), kind="noise")
for i in range(12):
    box("step", (1.6, 0.38, 0.27), (SX2, -0.15 - i * 0.36, -0.13 - i * 0.27), (0.38, 0.25, 0.16), bevel=0.02)
box("st_wl", (0.1, 12, 7), (SX2 - 0.85, -3.5, -0.3), (0.42, 0.38, 0.34), kind="noise")
box("st_wr", (0.1, 12, 7), (SX2 + 0.85, -3.5, -0.3), (0.42, 0.38, 0.34), kind="noise")
box("st_rail", (0.08, 4.5, 0.08), (SX2 + 0.75, -2.0, 0.3), (0.3, 0.2, 0.14))
r = bpy.data.objects[-1] if False else None
box("st_bottom", (6, 6, 0.1), (SX2, -7.0, -3.35), (0.3, 0.2, 0.13), kind="noise")
box("st_ceil", (2, 14, 0.1), (SX2, -3.5, 3.0), (0.4, 0.37, 0.33))
box("st_back", (6, 0.1, 6), (SX2, -9.5, -0.3), (0.25, 0.22, 0.2), kind="noise")
box("st_bwl", (0.1, 6, 6), (SX2 - 3, -7, -0.3), (0.3, 0.27, 0.24))
box("st_bwr", (0.1, 6, 6), (SX2 + 3, -7, -0.3), (0.3, 0.27, 0.24))
box("st_win", (1.2, 0.05, 1.4), (SX2 + 1.6, -9.44, -1.2), (0.35, 0.45, 0.8), emit=0.8)
light("st_moon", "AREA", (SX2 + 1.6, -9.2, -1.2), 160, (0.5, 0.6, 1.0), 1.2, rot=(math.radians(90), 0, 0))
box("st_bulb", (0.25, 0.25, 0.12), (SX2, 1.0, 2.9), (1, 0.75, 0.45), emit=6)
light("st_bulb_l", "POINT", (SX2, 1.0, 2.7), 110, (1, 0.72, 0.42), 0.2)
light("st_fill", "POINT", (SX2, -3.8, -1.2), 25, (0.55, 0.65, 1.0), 0.8)
box("bag", (0.5, 0.35, 0.5), (SX2 - 0.5, -5.4, -3.05), (0.75, 0.62, 0.42), bevel=0.04)

# ------------------------------------------------------------------ phone close-up (x≈400)
box("ph_body", (0.82, 0.1, 1.62), (PX2, 0, 1.5), (0.04, 0.04, 0.05), bevel=0.06)
box("ph_screen", (0.74, 0.02, 1.5), (PX2, -0.055, 1.5), (0.05, 0.06, 0.1), emit=1.0)
text("ph_name", "Mom", (PX2, -0.07, 2.1), (math.radians(90), 0, 0), 0.09, (1, 1, 1), emit=3)
box("ph_bar", (0.74, 0.012, 0.16), (PX2, -0.068, 2.1), (0.12, 0.13, 0.18), emit=1.0)
text("ph_time", "2:07 AM", (PX2, -0.07, 2.2), (math.radians(90), 0, 0), 0.05, (0.8, 0.8, 0.8), emit=2)
bub1 = empty("bub1", (PX2, -0.075, -50))
box("b1", (0.68, 0.012, 0.2), (0, 0, 0), (0.25, 0.27, 0.32), bub1, emit=1.4)
text("b1t", "I'm still at work.\nDon't go downstairs.", (0, -0.008, 0), (math.radians(90), 0, 0), 0.048, (1, 1, 1), bub1, emit=3)
bub2 = empty("bub2", (PX2, -0.075, -50))
box("b2", (0.68, 0.012, 0.2), (0, 0, 0), (0.25, 0.27, 0.32), bub2, emit=1.4)
text("b2t", "I'm home, sweetie.\nWhy is the door locked?", (0, -0.008, 0), (math.radians(90), 0, 0), 0.048, (1, 1, 1), bub2, emit=3)
for sx in (-1, 1):
    box("ph_hand", (0.22, 0.3, 0.75), (PX2 + 0.47 * sx, 0.05, 1.2), (0.86, 0.66, 0.5), bevel=0.08)
for k in range(7):
    box("bokeh", (0.3, 0.05, 0.3), (PX2 + random.uniform(-3, 3), 7, random.uniform(0, 4)),
        random.choice([(1, 0.6, 0.3), (0.4, 0.5, 1.0)]), emit=4)
light("ph_fill", "POINT", (PX2, -1.2, 1.6), 6, (0.6, 0.7, 1.0), 0.5)


# ================================================================== STORY KIT (daily stories)
# Sets added here: hallway, school, kitchen, bathroom, basement, forest (house_ext, bedroom, stairs, phone are above).
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)) if "__file__" in globals() else "blocky")
_sys.path.insert(0, "blocky")
import kitcatalog as KC

ART = _os.environ.get("ART", "out/art")
STORYJ = json.load(open(_os.environ["STORY"]))


def O(setname, p):
    o = KC.ORIGIN[setname]
    return (o[0] + p[0], o[1] + p[1], o[2] + p[2])


def room(tag, ox, x0, x1, y0, y1, h, wall, floor, floor_kind="noise", ceil=(0.35, 0.35, 0.37), skip=()):
    cx, cy = ox + (x0 + x1) / 2, (y0 + y1) / 2
    box(tag + "_floor", (x1 - x0, y1 - y0, 0.1), (cx, cy, -0.05), floor, kind=floor_kind)
    box(tag + "_ceil", (x1 - x0, y1 - y0, 0.1), (cx, cy, h + 0.05), ceil)
    if "w-" not in skip: box(tag + "_wl", (0.1, y1 - y0, h), (ox + x0, cy, h / 2), wall, kind="noise")
    if "w+" not in skip: box(tag + "_wr", (0.1, y1 - y0, h), (ox + x1, cy, h / 2), wall, kind="noise")
    if "y-" not in skip: box(tag + "_wb", (x1 - x0, 0.1, h), (cx, y0, h / 2), wall, kind="noise")
    if "y+" not in skip: box(tag + "_wf", (x1 - x0, 0.1, h), (cx, y1, h / 2), wall, kind="noise")


# ---- hallway & school corridor
def corridor(name, school=False):
    ox = KC.ORIGIN[name][0]
    wall = (0.34, 0.48, 0.5) if school else (0.55, 0.5, 0.42)
    room(name, ox, -1.3, 1.3, -15.2, 2.0, KC.CEIL[name], wall, (0.38, 0.4, 0.42) if school else (0.4, 0.27, 0.17),
         "tile" if school else "noise")
    box(name + "_endwin", (1.2, 0.05, 1.3), (ox, -15.12, 1.6), (0.35, 0.45, 0.8), emit=0.9)
    light(name + "_moon", "AREA", (ox, -14.8, 1.6), 50, (0.5, 0.6, 1.0), 1.2, rot=(math.radians(90), 0, 0))
    for k, yy in enumerate((-3.0, -6.0, -9.0, -12.0)):
        for sx in (-1, 1):
            if school:
                for j in range(4):
                    box(name + "_locker", (0.08, 0.42, 1.9), (ox + sx * 1.24, yy + (j - 1.5) * 0.45, 0.95),
                        random.choice([(0.2, 0.35, 0.6), (0.6, 0.2, 0.2), (0.25, 0.45, 0.3)]), bevel=0.01, kind="metal")
            elif (k + (sx > 0)) % 2 == 0:
                box(name + "_door", (0.06, 0.95, 2.1), (ox + sx * 1.25, yy, 1.05), (0.45, 0.3, 0.2), bevel=0.01, kind="noise")
                box(name + "_knob", (0.06, 0.07, 0.07), (ox + sx * 1.2, yy - 0.35, 1.0), (0.8, 0.7, 0.3), kind="metal")
    for yy in (-1.5, -6.5, -11.5):
        box(name + "_lamp", (0.5, 0.5, 0.05), (ox, yy, KC.CEIL[name] - 0.03), (1, 0.9, 0.7), emit=4)
        light(name + "_l", "POINT", (ox, yy, KC.CEIL[name] - 0.35), 45, (1, 0.82, 0.6), 0.3)
    if school:
        text(name + "_exit", "EXIT", (ox, -15.05, 2.7), (math.radians(90), 0, 0), 0.3, (0.2, 1.0, 0.3), emit=5)
        box(name + "_stripe", (2.5, 34, 0.01), (ox, -6.6, 0.004), (0.7, 0.6, 0.1))
    else:
        box(name + "_rug", (1.0, 12, 0.015), (ox, -6.5, 0.008), (0.45, 0.12, 0.12), kind="rough")


corridor("hallway")
corridor("school", school=True)

# ---- kitchen
ox = KC.ORIGIN["kitchen"][0]
room("kt", ox, -3, 3, -3, 3, 3.0, (0.6, 0.62, 0.55), (0.55, 0.5, 0.45), "tile", skip=("w-",))
box("kt_wl1", (0.1, 4.0, 3.0), (ox - 3, -1.0, 1.5), (0.6, 0.62, 0.55), kind="noise")
box("kt_wl2", (0.1, 0.8, 3.0), (ox - 3, 2.6, 1.5), (0.6, 0.62, 0.55), kind="noise")
box("kt_wl3", (0.1, 1.2, 0.8), (ox - 3, 1.6, 2.6), (0.6, 0.62, 0.55), kind="noise")
room("kth", ox, -6, -3, -0.5, 3.5, 3.0, (0.2, 0.2, 0.22), (0.15, 0.12, 0.1), skip=("w+",))   # dark hall behind the doorway
box("kt_counter", (4.5, 0.65, 0.92), (ox - 0.4, -2.65, 0.46), (0.85, 0.85, 0.82), bevel=0.02)
box("kt_top", (4.6, 0.7, 0.05), (ox - 0.4, -2.65, 0.94), (0.2, 0.2, 0.22), kind="rough")
box("kt_upper", (4.5, 0.4, 0.8), (ox - 0.4, -2.78, 2.2), (0.85, 0.85, 0.82), bevel=0.02)
box("kt_fridge", (0.9, 0.8, 2.0), (ox + 2.4, -2.55, 1.0), (0.92, 0.92, 0.94), bevel=0.04)
box("kt_win", (1.2, 0.05, 0.8), (ox - 0.8, -2.94, 1.45), (0.3, 0.4, 0.75), emit=0.8)
light("kt_moon", "AREA", (ox - 0.8, -2.6, 1.5), 45, (0.5, 0.6, 1.0), 1.0, rot=(math.radians(90), 0, 0))
box("kt_table", (1.3, 0.85, 0.06), (ox + 0.2, 0.6, 0.76), (0.5, 0.33, 0.2), bevel=0.02)
for dx in (-0.55, 0.55):
    for dy in (-0.35, 0.35):
        box("kt_leg", (0.06, 0.06, 0.74), (ox + 0.2 + dx, 0.6 + dy, 0.37), (0.4, 0.27, 0.16))
box("kt_pend", (0.4, 0.4, 0.2), (ox + 0.2, 0.6, 2.3), (1, 0.8, 0.5), emit=5)
light("kt_pend_l", "POINT", (ox + 0.2, 0.6, 2.1), 70, (1, 0.78, 0.5), 0.2)
box("kt_clock", (0.35, 0.05, 0.35), (ox + 1.0, -2.85, 2.75), (0.95, 0.95, 0.95))

# ---- bathroom (the mirror is an opening into a dimmer copy of the room)
ox = KC.ORIGIN["bathroom"][0]
BT = (0.75, 0.82, 0.86)
room("bt", ox, -1.8, 1.8, -1.8, 1.8, 2.8, BT, (0.85, 0.85, 0.85), "tile", skip=("y-",))
box("bt_wb1", (1.3, 0.1, 2.8), (ox - 1.15, -1.8, 1.4), BT, kind="tile")
box("bt_wb2", (1.3, 0.1, 2.8), (ox + 1.15, -1.8, 1.4), BT, kind="tile")
box("bt_wb3", (1.0, 0.1, 1.2), (ox, -1.8, 0.6), BT, kind="tile")
box("bt_wb4", (1.0, 0.1, 0.7), (ox, -1.8, 2.45), BT, kind="tile")
for fx_, fz_, fw_, fh_ in ((0, 2.13, 1.12, 0.06), (0, 1.17, 1.12, 0.06), (-0.53, 1.65, 0.06, 1.0), (0.53, 1.65, 0.06, 1.0)):
    box("bt_frame", (fw_, 0.08, fh_), (ox + fx_, -1.76, fz_), (0.2, 0.2, 0.22), kind="metal")
room("btm", ox, -1.8, 1.8, -4.4, -1.8, 2.8, (0.55, 0.6, 0.64), (0.6, 0.6, 0.6), "tile", skip=("y+",))
box("bt_sink", (0.8, 0.5, 0.2), (ox, -1.5, 0.85), (0.95, 0.95, 0.95), bevel=0.05)
box("bt_ped", (0.25, 0.25, 0.75), (ox, -1.5, 0.38), (0.95, 0.95, 0.95))
box("bt_tub", (0.9, 1.9, 0.6), (ox + 1.3, 0.5, 0.3), (0.95, 0.95, 0.95), bevel=0.06)
box("bt_lamp", (0.8, 0.08, 0.08), (ox, -1.7, 2.3), (1, 0.95, 0.85), emit=6)
light("bt_l", "AREA", (ox, -1.5, 2.2), 28, (1, 0.93, 0.85), 0.8, size_y=0.2)
light("btm_l", "POINT", (ox, -3.2, 2.2), 12, (0.7, 0.8, 1.0), 0.5)

# ---- basement (swinging bulb)
ox = KC.ORIGIN["basement"][0]
room("bs", ox, -4, 4, -4, 4, 2.6, (0.45, 0.45, 0.44), (0.35, 0.35, 0.34), "noise", ceil=(0.25, 0.22, 0.2))
for i in range(8):
    hgt = (i + 1) * 0.3
    box("bs_step", (1.0, 0.3, hgt), (ox + 3.3, 1.65 + i * 0.3, hgt / 2), (0.35, 0.25, 0.16))
for bx, by, bz in ((-2.0, -3.3, 0.3), (-1.4, -3.3, 0.3), (-1.7, -3.3, 0.9), (-3.4, -1.0, 0.35), (-3.4, -0.3, 0.35)):
    box("bs_box", (0.6, 0.6, 0.6), (ox + bx, by, bz), (0.62, 0.48, 0.3), bevel=0.02, kind="rough")
box("bs_furn", (1.0, 1.0, 1.8), (ox + 3.2, -3.2, 0.9), (0.3, 0.3, 0.32), kind="metal")
box("bs_grill", (0.6, 0.05, 0.3), (ox + 3.2, -2.68, 0.5), (1, 0.4, 0.1), emit=5)
light("bs_furn_l", "POINT", (ox + 3.2, -2.3, 0.5), 25, (1, 0.45, 0.15), 0.3)
bulb_piv = empty("bs_piv", (ox + 0.2, 0.2, 2.6))
box("bs_cord", (0.02, 0.02, 0.7), (0, 0, -0.35), (0.1, 0.1, 0.1), bulb_piv)
box("bs_bulb", (0.12, 0.12, 0.16), (0, 0, -0.78), (1, 0.85, 0.5), bulb_piv, emit=12)
bl = light("bs_bulb_l", "POINT", (0, 0, -0.85), 60, (1, 0.8, 0.5), 0.1); bl.parent = bulb_piv

# ---- forest road
ox = KC.ORIGIN["forest"][0]
box("fr_ground", (80, 80, 0.2), (ox, -10, -0.1), (0.08, 0.14, 0.07), kind="noise")
box("fr_road", (3.2, 80, 0.21), (ox, -10, -0.095), (0.12, 0.12, 0.13), kind="rough")
for yy in range(-40, 20, 4):
    box("fr_line", (0.12, 1.6, 0.212), (ox, yy, -0.093), (0.85, 0.8, 0.5))
for i in range(70):
    sx = random.choice((-1, 1))
    tx, ty = ox + sx * random.uniform(3.2, 18), random.uniform(-45, 12)
    h = random.uniform(4, 8)
    box("fr_trunk", (0.4, 0.4, h), (tx, ty, h / 2), (0.12, 0.08, 0.05))
    box("fr_crown", (2.2, 2.2, 3.0), (tx, ty, h + 0.8), (0.04, 0.09, 0.05), bevel=0.2)
box("fr_moon", (3, 0.5, 3), (ox + 8, -70, 22), (0.95, 0.95, 1.0), bevel=0.3, emit=8)
light("fr_sun", "SUN", (ox, 0, 30), 0.35, (0.55, 0.65, 1.0), 1.5, rot=(math.radians(60), 0, math.radians(20)))
light("fr_fill", "AREA", (ox, 9, 5), 1500, (0.45, 0.55, 1.0), 12, rot=(math.radians(-70), 0, 0), size_y=8)
box("fr_post", (0.15, 0.15, 4), (ox + 2.2, -6, 2), (0.2, 0.2, 0.22), kind="metal")
box("fr_lampb", (0.5, 0.3, 0.2), (ox + 1.9, -6, 4.0), (1, 0.85, 0.55), emit=10)
light("fr_lamp_l", "POINT", (ox + 1.9, -6, 3.7), 300, (1, 0.8, 0.5), 0.3)

# ---- living room (TV static is the main light)
ox = KC.ORIGIN["living_room"][0]
LW = (0.42, 0.36, 0.4)
room("lr", ox, -3, 3, -3, 3, 2.8, LW, (0.3, 0.22, 0.16), "noise", skip=("w-",))
box("lr_wl1", (0.1, 2.5, 2.8), (ox - 3, -1.75, 1.4), LW, kind="noise")
box("lr_wl2", (0.1, 1.5, 2.8), (ox - 3, 2.25, 1.4), LW, kind="noise")
box("lr_wl3", (0.1, 2.0, 0.8), (ox - 3, 0.5, 0.4), LW, kind="noise")
box("lr_wl4", (0.1, 2.0, 0.6), (ox - 3, 0.5, 2.5), LW, kind="noise")
box("lr_win", (0.05, 2.0, 1.4), (ox - 3.08, 0.5, 1.5), (0.04, 0.05, 0.09))      # dark window (eyes show up here)
for dy in (-0.9, 0.9):
    box("lr_curtain", (0.06, 0.45, 2.2), (ox - 2.9, 0.5 + dy, 1.4), (0.45, 0.12, 0.14), kind="rough")
box("lr_couch", (2.6, 0.9, 0.45), (ox + 0.2, 1.7, 0.25), (0.25, 0.3, 0.45), bevel=0.06, kind="rough")
box("lr_couchb", (2.6, 0.25, 0.6), (ox + 0.2, 2.1, 0.75), (0.25, 0.3, 0.45), bevel=0.06, kind="rough")
for sx in (-1, 1):
    box("lr_arm", (0.25, 0.9, 0.35), (ox + 0.2 + sx * 1.3, 1.7, 0.55), (0.25, 0.3, 0.45), bevel=0.06, kind="rough")
box("lr_tvstand", (1.6, 0.5, 0.5), (ox + 0.3, -2.7, 0.25), (0.3, 0.2, 0.14), bevel=0.02)
box("lr_tv", (1.3, 0.08, 0.78), (ox + 0.3, -2.7, 0.95), (0.05, 0.05, 0.06), bevel=0.02)
box("lr_screen", (1.18, 0.02, 0.66), (ox + 0.3, -2.65, 0.95), (0.75, 0.82, 0.95), emit=3.5, kind="noise")
light("lr_tv_l", "AREA", (ox + 0.3, -2.4, 0.95), 70, (0.6, 0.75, 1.0), 1.1, rot=(math.radians(-90), 0, 0), size_y=0.7)
box("lr_rug", (2.6, 2.0, 0.015), (ox + 0.2, -0.4, 0.008), (0.45, 0.2, 0.15), kind="rough")
box("lr_table", (1.1, 0.6, 0.05), (ox + 0.2, 0.5, 0.42), (0.35, 0.23, 0.15))
light("lr_moon", "AREA", (ox - 2.8, 0.6, 1.5), 12, (0.5, 0.6, 1.0), 1.0, rot=(0, math.radians(90), 0))
box("lr_lamp_pole", (0.05, 0.05, 1.5), (ox + 2.4, -2.2, 0.75), (0.15, 0.15, 0.15), kind="metal")
box("lr_lamp_shade", (0.4, 0.4, 0.3), (ox + 2.4, -2.2, 1.6), (1, 0.85, 0.6), emit=2.5)
light("lr_lamp_l", "POINT", (ox + 2.2, -2.0, 1.5), 45, (1, 0.75, 0.45), 0.3)

# ---- attic (low beams, sheets over furniture, round window)
ox = KC.ORIGIN["attic"][0]
AW = (0.42, 0.33, 0.24)
room("at", ox, -3, 3, -4, 4, 2.4, AW, (0.36, 0.27, 0.18), "noise", ceil=(0.3, 0.23, 0.17))
for yy in (-3, -1.5, 0, 1.5, 3):
    box("at_beam", (6, 0.18, 0.2), (ox, yy, 2.25), (0.28, 0.2, 0.13))
box("at_win", (0.7, 0.05, 0.7), (ox, -3.96, 1.4), (0.03, 0.04, 0.08))
light("at_moon", "SPOT", (ox, -3.7, 1.5), 60, (0.55, 0.65, 1.0), 0.2, rot=(math.radians(80), 0, 0))
for bx, by, bw, bh in ((-1.8, -2.6, 0.9, 1.5), (-2.3, 1.0, 1.2, 0.9), (1.6, -1.2, 0.8, 1.1)):
    box("at_sheet", (bw, 0.8, bh), (ox + bx, by + 0.6, bh / 2), (0.86, 0.85, 0.8), bevel=0.12, kind="rough")
for bx, by, bz in ((2.3, 1.2, 0.3), (2.3, 1.8, 0.3), (2.3, 1.5, 0.85), (-2.4, 3.2, 0.3)):
    box("at_box", (0.55, 0.55, 0.55), (ox + bx, by, bz), (0.6, 0.46, 0.28), bevel=0.02, kind="rough")
box("at_hatch", (0.9, 0.9, 0.03), (ox + 1.8, 2.8, 0.02), (0.1, 0.08, 0.06))
light("at_hatch_l", "POINT", (ox + 1.8, 2.8, 0.15), 25, (1, 0.8, 0.5), 0.3)
at_piv = empty("at_piv", (ox + 0.1, 0.3, 2.4))
box("at_cord", (0.02, 0.02, 0.5), (0, 0, -0.25), (0.1, 0.1, 0.1), at_piv)
box("at_bulb", (0.1, 0.1, 0.14), (0, 0, -0.56), (1, 0.85, 0.5), at_piv, emit=8)
al = light("at_bulb_l", "POINT", (0, 0, -0.62), 35, (1, 0.78, 0.45), 0.1); al.parent = at_piv

# ================================================================== cut-out characters (from the art library)
IMGMATS = {}


def img_mat(png, glow=0.25):
    key_ = (png, glow)
    if key_ in IMGMATS:
        return IMGMATS[key_]
    img = bpy.data.images.load(_os.path.abspath(f"{ART}/{png}.png"), check_existing=True)
    m = bpy.data.materials.new("img_" + png)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Cubic"
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(tx.outputs["Alpha"], bs.inputs["Alpha"])
    nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = glow
    bs.inputs["Roughness"].default_value = 0.9
    try:
        m.blend_method = "HASHED"
    except Exception:
        pass
    m["aspect"] = img.size[0] / img.size[1]
    IMGMATS[key_] = m
    return m


def plane(name, png, height, parent, glow=0.25):
    m = img_mat(png, glow)
    w = height * m["aspect"]
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, height), (-w / 2, 0, height)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.parent = parent
    o.data.materials.append(m)
    o.hide_render = True
    return o


class Bill:
    def __init__(self, name):
        self.name = name
        self.root = empty(name)
        self.root.location = (0, 0, -100)
        self.poses = {}

    def pose(self, key_, png, height, glow=0.25):
        if key_ not in self.poses:
            o = plane(f"{self.name}_{key_}", png, height, self.root, glow)
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=1)
            self.poses[key_] = o
        return self.poses[key_]

    def show(self, f, key_):
        for k, o in self.poses.items():
            o.hide_render = k != key_
            o.keyframe_insert("hide_render", frame=f)

    def place(self, f, loc, cam_from, key_):
        v = Vector(cam_from) - Vector(loc)
        yaw = math.atan2(v.x, -v.y)
        key(self.root, "location", f, loc, "CONSTANT")
        key(self.root, "rotation_euler", f, (0, 0, yaw), "CONSTANT")
        self.show(f, key_)

    def hide(self, f):
        key(self.root, "location", f, (0, 0, -100), "CONSTANT")


HERO_KIND = STORYJ.get("hero", "boy")
HERO_H = {"boy": 1.75, "girl": 1.7, "man": 2.0, "woman": 1.95}[HERO_KIND]
hero = Bill("hero")
creatures = {}
CRE_H = {"thing": 2.95, "shadow": 2.7, "doll": 0.85, "eyes": 0.42, "twin": HERO_H, "granny": 1.75, "smiler": 0.95, "crawler": 0.75}
CRE_GLOW = {"thing": 0.3, "shadow": 1.2, "doll": 0.3, "eyes": 3.0, "twin": 0.25, "granny": 0.35, "smiler": 1.1, "crawler": 0.45}
FLOAT = {"eyes": 1.45, "smiler": 0.85}   # lifted off the floor when the spot is on the ground


def creature(ctype):
    if ctype not in creatures:
        b = Bill("cr_" + ctype)
        png = f"twin_{HERO_KIND}" if ctype == "twin" else ctype
        h = CRE_H[ctype]
        for setname, ceil in list(KC.CEIL.items()) + [("open", 99)]:
            b.pose(setname, png, min(h, ceil - 0.12), CRE_GLOW[ctype])
        if ctype == "thing":
            for k, o in b.poses.items():
                hh = min(2.95, KC.CEIL.get(k, 99) - 0.12)
                for sx in (-1, 1):
                    box("thing_eye", (0.035, 0.01, 0.04), (sx * 0.084 * hh / 2.95, -0.02, hh * 0.876), (1, 1, 1), o, emit=18)
        creatures[ctype] = b
    return creatures[ctype]


# ================================================================== phone messages
PHONE_MSGS = []   # (frame_from, text, index)
ph_name = bpy.data.objects.get("ph_name")


def wrap(t, n=22):
    out, line_ = [], ""
    for w in t.split():
        if len(line_) + len(w) + 1 > n and line_:
            out.append(line_); line_ = w
        else:
            line_ = (line_ + " " + w).strip()
    out.append(line_)
    return "\n".join(out[:4])


bubbles = []
if STORYJ.get("clock"):
    for nm in ("clock_t", "ph_time"):
        ob = bpy.data.objects.get(nm)
        if ob:
            clk = STORYJ["clock"]
            ob.data.body = clk.split()[0] if nm == "clock_t" else (clk if "M" in clk.upper() else clk + " AM")

# ================================================================== shots from the story
cams_used = []
for si, s in enumerate(STORYJ["shots"]):
    s.setdefault("id", f"s{si + 1}")
    sid = s["id"]
    st = s["set"]
    meta = KC.SETS[st]
    (cl, ct) = meta["cams"][s["cam"]]
    cl, ct = O(st, cl), O(st, ct)
    end = tuple(cl[i] + (ct[i] - cl[i]) * 0.12 for i in range(3))
    cam(sid, 50 if st == "phone" else (30 if s["cam"] in ("close", "hero", "bed", "door", "mirror") else 24),
        [(0.0, cl, ct), (1.0, end, ct)])
    f0 = fr(sid)
    # hero
    h = s.get("hero")
    if h and h.get("spot") in meta["hero"]:
        pose, mood = h.get("pose", "stand"), h.get("mood", "neutral")
        key_ = f"{pose}_{mood}"
        hh = HERO_H * (0.72 if pose == "sit_phone" else 1.0)
        hero.pose(key_, f"{HERO_KIND}_{pose}_{mood}", hh)
        base = Vector(O(st, meta["hero"][h["spot"]]))
        mv = h.get("move", "") if pose != "sit_phone" else ""
        first_key = key_
        if mv == "turn":   # starts seen from behind, turns to the camera halfway
            first_key = f"back_{mood}"
            hero.pose(first_key, f"{HERO_KIND}_back_{mood}", hh)
            if key_ == first_key:
                key_ = f"stand_{mood}"; hero.pose(key_, f"{HERO_KIND}_stand_{mood}", hh)
        hero.place(f0, tuple(base), cl, first_key)
        fa, fb = f0, max(f0 + 2, fend(sid))
        view = Vector(cl) - base; view.z = 0
        view = view.normalized() if view.length > 1e-6 else Vector((0, -1, 0))
        perp = Vector((-view.y, view.x, 0))
        small = st in ("bathroom", "bedroom", "kitchen", "basement", "living_room", "attic")
        L = 0.7 if small else 1.4
        if mv == "turn":
            hero.show(fr(sid, 0.45), key_)
        if mv in ("walk", "run", "back_away"):
            run = mv == "run"
            gait = "run" if run else "walk"
            gk = f"{gait}_{mood}"
            hero.pose(gk, f"{HERO_KIND}_{gait}_{mood}", hh)
            along = st in ("hallway", "school", "stairs")   # narrow places: move toward the camera, not sideways
            d_ = view if along else perp
            if mv == "walk":
                p0, p1 = base - d_ * L, base
            elif run:
                p0, p1 = base - d_ * L * 1.6, base + d_ * L * 0.5
            else:
                p0, p1 = base - view * 0.25, base + view * 0.5
            step = 6 if run else 9
            bob = 0.07 if run else 0.035
            f = fa
            while f <= fb:
                t = (f - fa) / (fb - fa)
                t = t * t * (3 - 2 * t) if mv == "back_away" else t
                p = p0.lerp(p1, t)
                p.z += bob * abs(math.sin(math.pi * (f - fa) / step))
                key(hero.root, "location", f, tuple(p), "LINEAR" if f + 3 <= fb else "CONSTANT")
                f += 3
            ph = 0
            f = fa
            while f < fb:
                hero.show(f, gk if ph % 2 == 0 else key_)
                ph += 1; f += step
        elif not mv:   # never fully still: a small slow drift
            key(hero.root, "location", fa, tuple(base), "LINEAR")
            key(hero.root, "location", fb, tuple(base + perp * 0.09), "CONSTANT")
    else:
        hero.hide(f0)
    # creatures
    c = s.get("creature")
    for ct_, b in list(creatures.items()):
        b.hide(f0)
    if c and c.get("spot") in meta["creature"]:
        if c["spot"] == "window" and c["type"] != "smiler":
            c["type"] = "eyes"
        b = creature(c["type"])
        cpos = O(st, meta["creature"][c["spot"]])
        if c["type"] in FLOAT and meta["creature"][c["spot"]][2] == 0:
            cpos = (cpos[0], cpos[1], cpos[2] + FLOAT[c["type"]])
        b.place(f0, cpos, cl, st if st in KC.CEIL else "open")
        p0 = Vector(cpos)
        p1 = p0 + (Vector(cl) - p0) * (0.3 if c.get("approach") else 0.08)   # always creeps a little closer
        p1.z = p0.z
        key(b.root, "location", f0, tuple(p0), "LINEAR")
        key(b.root, "location", max(f0 + 2, fend(sid)), tuple(p1), "CONSTANT")
    # phone
    if st == "phone" and s.get("phone"):
        if ph_name and s["phone"].get("from"):
            ph_name.data.body = s["phone"]["from"][:14]
        bz = empty(f"bub{si}", (PX2, -0.075, -50))
        box(f"bubb{si}", (0.68, 0.012, 0.24), (0, 0, 0), (0.25, 0.27, 0.32), bz, emit=1.4)
        text(f"bubt{si}", wrap(s["phone"]["text"]), (0, -0.008, 0), (math.radians(90), 0, 0), 0.046, (1, 1, 1), bz, emit=3)
        bubbles.append(bz)
        k = len(bubbles) - 1
        key(bz, "location", 1, (PX2, -0.075, -50), "CONSTANT")
        key(bz, "location", fr(sid, 0.35), (PX2, -0.075, 1.78 - k * 0.3), "CONSTANT")
    # knock on the bedroom door
    if st == "bedroom" and any(x.startswith("knock") for x in s.get("fx", [])):
        for k, ft in enumerate(feet):
            key(ft, "location", f0, (BX + 1.02 + 0.36 * k, 2.95, 0.09), "CONSTANT")
        for frac in (0.25, 0.4, 0.55):
            key(door, "rotation_euler", fr(sid, frac) - 1, (0, 0, 0))
            key(door, "rotation_euler", fr(sid, frac) + 1, (0.012, 0, 0))
            key(door, "rotation_euler", fr(sid, frac) + 4, (0, 0, 0))
    # DOF on close shots
    if s["cam"] in ("hero", "bed", "door", "mirror", "screen") and (h or st == "phone"):
        cd = cams[sid].data
        cd.dof.use_dof = True
        cd.dof.focus_distance = max(0.5, (Vector(ct) - Vector(cl)).length * (0.55 if st != "phone" else 1.0))
        cd.dof.aperture_fstop = 3.5
    cams_used.append(sid)

scene.frame_start = 1
scene.frame_end = int(round(T["total"] * FPS))
F_END = scene.frame_end

# swinging basement bulb
for f in range(1, F_END, 24):
    key(bulb_piv, "rotation_euler", f, (0.12 * math.sin(f / 13.0), 0.08 * math.cos(f / 17.0), 0))
    key(at_piv, "rotation_euler", f, (0.07 * math.sin(f / 11.0), 0.05 * math.cos(f / 15.0), 0))

# handheld camera
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 40
                m.strength = 0.03 if any(sid == s["id"] and s.get("creature") for s in STORYJ["shots"]) else 0.014
                m.phase = random.uniform(0, 100)
for b in [hero] + list(creatures.values()):
    f = 1
    while f < F_END:
        key(b.root, "scale", f, (1, 1, 1.0)); key(b.root, "scale", f + 13, (1, 1, 1.012)); f += 26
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
