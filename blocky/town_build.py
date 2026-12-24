"""Blocky Nightmares TOWN STORIES (24 Dec 2026): 2-2.5 min story videos in small-town sets (street, school, town hall,
bedroom, graveyard) with day / dusk / night, driven by a story JSON. Helpers and the blocky character come from
kit3d_build.py. All characters and sets are original boxes (no outside assets). Catalog: blocky/towncatalog.py
blender -b -P blocky/town_build.py -- out/timing.json MODE OUTDIR [PART NPARTS]   (env STORY = stories/<id>.json)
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
scene.view_settings.exposure = 0.25

# ------------------------------------------------------------------ cameras / shots
cams = {}


def cam(shot, lens, keys, shake=0.0):
    c = bpy.data.objects.new("cam_" + shot, bpy.data.cameras.new("cam_" + shot))
    col.objects.link(c)
    c.data.lens = lens
    c.data.clip_start = 0.05
    c.data.clip_end = 260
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




# ================================================================== TOWN SETS
import os as _os, sys as _sys
_sys.path.insert(0, "blocky")
import towncatalog as K3
SX, SC, TH, BR, GY = (K3.ORIGIN[k][0] for k in ("street", "school", "townhall", "bedroom", "graveyard"))
GRASS, CONC, ASPH, WOOD, WHITE = (0.32, 0.52, 0.2), (0.62, 0.62, 0.6), (0.17, 0.17, 0.19), (0.45, 0.3, 0.17), (0.92, 0.92, 0.9)


def prism(name, w, d, h, loc, color, kind=None, along="y"):
    """triangular prism: base w (x) by d (depth along y), height h; triangles at the two y ends (along='y'),
    or base w along y and depth along x (along='x')"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if along == "y":
        P = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (0, -d / 2, h), (-w / 2, d / 2, 0), (w / 2, d / 2, 0), (0, d / 2, h)]
    else:
        P = [(-d / 2, -w / 2, 0), (-d / 2, w / 2, 0), (-d / 2, 0, h), (d / 2, -w / 2, 0), (d / 2, w / 2, 0), (d / 2, 0, h)]
    V = [bm.verts.new(p) for p in P]
    for f in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
        bm.faces.new([V[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    o.data.materials.append(mat(color, kind))
    return o


def ico(name, r, loc, color, sub=1, scale=(1, 1, 1), emit=0.0, kind=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    o.scale = scale
    o.data.materials.append(mat(color, kind, emit))
    return o


# ---- shared "time of day" objects (keyed per shot)
WIN_MAT = mat((1.0, 0.82, 0.5), None, 2.5, unique=True)          # house / hall windows
LAMP_MAT = mat((1.0, 0.86, 0.6), None, 6.0, unique=True)         # street lamp heads
LAMPS = []                                                        # street + plaza lamp lights
SUN = light("sun", "SUN", (0, 0, 50), 3.0, (1, 0.95, 0.88), 3, rot=(math.radians(48), math.radians(8), math.radians(35)))


def wbox(name, size, loc, parent=None):
    o = box(name, size, loc, (1, 0.82, 0.5), parent)
    o.data.materials[0] = WIN_MAT
    return o


def tree(name, x, y, autumn=False, h=2.6, r=1.7):
    box(name + "_trunk", (0.38, 0.38, h), (x, y, h / 2), (0.36, 0.24, 0.14))
    leaf = random.choice([(0.86, 0.48, 0.14), (0.78, 0.3, 0.1), (0.55, 0.55, 0.18)]) if autumn else \
        random.choice([(0.38, 0.5, 0.18), (0.45, 0.55, 0.2), (0.33, 0.47, 0.17)])
    ico(name + "_c1", r, (x, y, h + r * 0.75), leaf, scale=(1, 1, 0.9), kind="rough")
    ico(name + "_c2", r * 0.75, (x + r * 0.55, y + r * 0.2, h + r * 0.45), leaf, kind="rough")
    ico(name + "_c3", r * 0.7, (x - r * 0.5, y - r * 0.3, h + r * 0.5), leaf, kind="rough")


def lamp_post(name, x, y, face=1):
    box(name + "_pole", (0.14, 0.14, 4.4), (x, y, 2.2), (0.12, 0.12, 0.13), kind="metal")
    box(name + "_arm", (0.7, 0.1, 0.1), (x - 0.3 * face, y, 4.35), (0.12, 0.12, 0.13), kind="metal")
    hd = box(name + "_head", (0.42, 0.32, 0.16), (x - 0.62 * face, y, 4.25), (1, 0.86, 0.6))
    hd.data.materials[0] = LAMP_MAT
    l = light(name + "_l", "POINT", (x - 0.62 * face, y, 4.0), 0, (1, 0.78, 0.5), 0.35)
    LAMPS.append(l)


# ---- street (x = SX): road along y, houses both sides, fences, trees, lamps, a telephone pole with MISSING posters
box("st_ground", (140, 140, 0.1), (SX, 0, -0.1), GRASS, kind="noise")
box("st_road", (8, 140, 0.1), (SX, 0, -0.04), ASPH, kind="rough")
for yy in range(-66, 67, 6):
    box("st_dash", (0.16, 2.6, 0.012), (SX, yy, 0.012), (0.95, 0.8, 0.2))
for sg in (-1, 1):
    box("st_walk", (2.5, 140, 0.16), (SX + sg * 5.25, 0, 0.0), CONC, kind="tile")
    box("st_curb", (0.25, 140, 0.2), (SX + sg * 4.05, 0, 0.02), (0.7, 0.7, 0.68))
HOUSE_COLS = [(0.85, 0.8, 0.66), (0.62, 0.72, 0.8), (0.82, 0.62, 0.55), (0.7, 0.78, 0.62), (0.9, 0.9, 0.86),
              (0.7, 0.62, 0.78), (0.86, 0.74, 0.5)]
ROOF_COLS = [(0.3, 0.2, 0.18), (0.22, 0.24, 0.3), (0.35, 0.18, 0.15), (0.25, 0.25, 0.26)]
DOORS = {}
PORCH_L = []
for k, yy in enumerate(K3.HOUSE_Y):
    for sg in (1, -1):
        cx = SX + sg * 13
        xf = cx - sg * 4                       # front wall (faces the road)
        hc = HOUSE_COLS[(k * 3 + (sg > 0)) % len(HOUSE_COLS)]
        box("st_house", (8, 10, 5.6), (cx, yy, 2.8), hc, kind="noise")
        prism("st_roof", 9.2, 11.0, 2.8, (cx, yy, 5.6), ROOF_COLS[(k + (sg > 0)) % len(ROOF_COLS)], kind="rough")
        box("st_trim", (8.2, 10.2, 0.18), (cx, yy, 5.62), WHITE)
        box("st_porch", (1.9, 3.4, 0.12), (xf - sg * 0.95, yy + 0.8, 0.06), (0.5, 0.36, 0.24))
        box("st_plamp", (0.12, 0.22, 0.3), (xf - sg * 0.08, yy - 0.2, 2.5), (1, 0.86, 0.6)).data.materials[0] = LAMP_MAT
        PORCH_L.append(light("st_pl", "POINT", (xf - sg * 0.9, yy + 0.4, 2.6), 0, (1, 0.8, 0.55), 0.25))
        d = box("st_door", (0.1, 1.15, 2.25), (xf - sg * 0.04, yy + 0.8, 1.24), random.choice([(0.55, 0.12, 0.1), (0.2, 0.3, 0.45), (0.35, 0.24, 0.14)]))
        box("st_knob", (0.06, 0.08, 0.08), (xf - sg * 0.1, yy + 1.2, 1.2), (0.85, 0.7, 0.3), kind="metal")
        DOORS[(sg, yy)] = d
        for wy, wz in ((yy - 2.8, 1.6), (yy + 3.4, 1.6), (yy - 2.5, 4.1), (yy + 2.5, 4.1)):
            wbox("st_win", (0.08, 1.3, 1.1), (xf - sg * 0.03, wy, wz))
            box("st_sill", (0.12, 1.5, 0.1), (xf - sg * 0.06, wy, wz - 0.62), WHITE)
            box("st_mull", (0.1, 0.06, 1.1), (xf - sg * 0.05, wy, wz), WHITE)
        # path + picket fence with a gap at the path
        box("st_path", (abs((xf - sg * 1.9) - (SX + sg * 6.5)), 1.3, 0.04), ((xf - sg * 1.9 + SX + sg * 6.5) / 2, yy + 0.8, 0.02), CONC)
        fx = SX + sg * 6.9
        for j in range(30):
            py = yy - 6.8 + j * 0.47
            if abs(py - (yy + 0.8)) < 0.85:
                continue
            box("st_picket", (0.08, 0.13, 0.85), (fx, py, 0.43), WHITE)
        for rz in (0.3, 0.65):
            box("st_rail", (0.05, 5.9, 0.07), (fx, yy - 3.85, rz), WHITE)
            box("st_rail", (0.05, 5.9, 0.07), (fx, yy + 4.65, rz), WHITE)
        tree("st_tree", SX + sg * 9.5, yy + 6.4, autumn=(k + (sg > 0)) % 3 == 0)
for sg in (1, -1):
    for yy in (-35, -21, -7, 7, 21, 35):
        lamp_post("st_lamp", SX + sg * 6.3, yy + (2 if sg < 0 else 0), face=sg)
# telephone pole with posters (faces the road, -x)
PX, PY = SX + 6.0, 8.2
box("st_tpole", (0.3, 0.3, 7.5), (PX, PY, 3.75), (0.4, 0.28, 0.17), kind="rough")
box("st_tbar", (0.2, 2.2, 0.2), (PX, PY, 6.9), (0.4, 0.28, 0.17))
for (pz, py, tilt) in ((2.05, PY, 0.03), (1.4, PY - 0.08, -0.06), (2.6, PY + 0.06, 0.05)):
    pv = empty("st_poster", (PX - 0.17, py, pz))
    pv.rotation_euler = (tilt, 0, 0)
    box("st_paper", (0.02, 0.52, 0.66), (0, 0, 0), (0.95, 0.94, 0.88), pv)
    text("st_ptxt", "MISSING", (-0.02, 0, 0.24), (math.radians(90), 0, math.radians(-90)), 0.1, (0.1, 0.1, 0.1), pv)
    box("st_pface", (0.02, 0.26, 0.24), (-0.012, 0, 0.02), (0.55, 0.6, 0.75), pv)
    text("st_ptxt2", "LAST SEEN AT 9 PM", (-0.02, 0, -0.22), (math.radians(90), 0, math.radians(-90)), 0.045, (0.1, 0.1, 0.1), pv)
for k in range(3):
    box("st_wire", (0.03, 160, 0.03), (PX, 0, 6.6 - k * 0.25), (0.08, 0.08, 0.08))
SCRATCH = []
for k_ in range(4):
    sc_ = box("st_scratch", (0.03, 0.05, 1.1), (SX + 8.94, 0.45 + k_ * 0.2, 1.25), (0.08, 0.05, 0.04))
    sc_.rotation_euler = (0.25 - k_ * 0.05, 0, 0)
    show(sc_, 1, False)
    SCRATCH.append(sc_)
moon = ico("moon", 4.0, (SX - 40, 140, 45), (0.95, 0.95, 1.0), sub=2, emit=6.0)

# ---- school hallway (x = SC)
SCH = 3.4
box("sc_floor", (6, 36, 0.1), (SC, -13, -0.05), (0.86, 0.85, 0.8), kind="tile")
box("sc_ceil", (6, 36, 0.1), (SC, -13, SCH + 0.05), (0.92, 0.92, 0.9))
for sg in (-1, 1):
    box("sc_wall", (0.1, 36, SCH), (SC + sg * 3.0, -13, SCH / 2), (0.9, 0.86, 0.74), kind="noise")
    box("sc_stripe", (0.12, 36, 0.3), (SC + sg * 2.95, -13, 2.35), (0.2, 0.35, 0.65))
box("sc_end", (6, 0.1, SCH), (SC, -31, SCH / 2), (0.9, 0.86, 0.74), kind="noise")
box("sc_back", (6, 0.1, SCH), (SC, 5, SCH / 2), (0.9, 0.86, 0.74), kind="noise")
for sg in (-1, 1):
    for yy in [y / 10 for y in range(20, -290, -8)]:
        if (sg < 0 and -9.6 < yy < -7.4) or (sg > 0 and -21.6 < yy < -19.4):
            continue
        box("sc_locker", (0.5, 0.76, 2.0), (SC + sg * 2.7, yy, 1.0), (0.22, 0.42, 0.76), bevel=0.015, kind="metal")
        box("sc_lvent", (0.02, 0.4, 0.2), (SC + sg * 2.44, yy, 1.7), (0.1, 0.16, 0.28))
for (sg, yy) in ((-1, -8.5), (1, -20.5)):
    box("sc_door", (0.1, 1.2, 2.3), (SC + sg * 2.93, yy, 1.15), (0.55, 0.38, 0.22))
    box("sc_dwin", (0.11, 0.5, 0.6), (SC + sg * 2.93, yy, 1.7), (0.6, 0.75, 0.85), emit=0.6)
for k, yy in enumerate(range(0, -30, -4)):
    box("sc_panel", (1.6, 1.2, 0.05), (SC, yy, SCH - 0.03), (1, 1, 0.96), emit=4)
    if k % 2 == 0:
        light("sc_l", "AREA", (SC, yy - 2, SCH - 0.1), 260, (1, 0.97, 0.9), 2.2)
for (bx, bc) in ((-1.6, (0.75, 0.15, 0.15)), (1.6, (0.15, 0.3, 0.65))):
    box("sc_banner", (1.1, 0.05, 1.5), (SC + bx, -30.9, 2.2), bc)
    text("sc_btxt", "PINECREST", (SC + bx, -30.85, 2.45), (math.radians(90), 0, math.radians(180)), 0.17, (1, 1, 1))
    text("sc_btxt2", "HAWKS", (SC + bx, -30.85, 2.1), (math.radians(90), 0, math.radians(180)), 0.22, (1, 0.85, 0.2))
box("sc_trophy", (1.6, 0.4, 1.8), (SC, -30.75, 0.9), (0.35, 0.25, 0.15))
for tx in (-0.5, 0, 0.5):
    box("sc_cup", (0.18, 0.18, 0.35), (SC + tx, -30.6, 1.5), (0.95, 0.75, 0.2), kind="metal")

# ---- town hall square (x = TH)
box("th_plaza", (70, 70, 0.1), (TH, 0, -0.06), (0.62, 0.6, 0.56), kind="tile")
box("th_lawn_l", (14, 30, 0.1), (TH - 20, 5, -0.04), GRASS, kind="noise")
box("th_lawn_r", (14, 30, 0.1), (TH + 20, 5, -0.04), GRASS, kind="noise")
box("th_body", (20, 8, 9), (TH, -13.5, 4.5), (0.92, 0.9, 0.84), kind="noise")
for i in range(4):
    y0 = -2.0 - i * 1.0
    box("th_step", (13, y0 + 9.0, (i + 1) * 0.25), (TH, (y0 - 9.0) / 2, (i + 1) * 0.125), (0.82, 0.8, 0.76))
for cx in (-6, -3.6, -1.2, 1.2, 3.6, 6):
    box("th_col", (0.7, 0.7, 6.0), (TH + cx, -8.3, 4.0), WHITE, bevel=0.06)
    box("th_cap", (0.95, 0.95, 0.25), (TH + cx, -8.3, 7.1), WHITE)
box("th_slab", (14.5, 2.6, 0.6), (TH, -8.4, 7.5), WHITE)
text("th_name", "PINECREST TOWN HALL", (TH, -7.08, 7.5), (math.radians(90), 0, math.radians(180)), 0.42, (0.25, 0.2, 0.15))
prism("th_ped", 14.5, 2.6, 2.4, (TH, -8.4, 7.8), WHITE, along="y")
pv = empty("th_clockp", (TH, -7.05, 8.75))
box("th_clock", (1.1, 0.06, 1.1), (0, 0, 0), (0.95, 0.93, 0.85), pv, bevel=0.2)
box("th_hand1", (0.06, 0.04, 0.45), (0, -0.04, 0.18), (0.08, 0.08, 0.08), pv)
box("th_hand2", (0.32, 0.04, 0.06), (0.12, -0.04, 0), (0.08, 0.08, 0.08), pv)
prism("th_roof", 8.6, 20.6, 2.0, (TH, -13.5, 9.0), (0.3, 0.32, 0.36), along="x")
box("th_door", (2.4, 0.12, 3.4), (TH, -9.45, 2.7), (0.4, 0.26, 0.15))
for wx in (-8.2, -5.0, 5.0, 8.2):
    for wz in (3.0, 6.4):
        wbox("th_win", (1.3, 0.08, 1.8), (TH + wx, -9.47, wz))
box("th_fpole", (0.14, 0.14, 9), (TH + 7.5, 1.0, 4.5), (0.85, 0.85, 0.85), kind="metal")
box("th_flag", (1.8, 0.04, 1.1), (TH + 8.45, 1.0, 8.3), (0.2, 0.45, 0.3))
for (tx, ty) in ((-10, 1), (10, 1), (-12, 9), (12, 9)):
    tree("th_tree", TH + tx, ty, autumn=tx < 0)
for (lx, ly) in ((-4.5, 9), (4.5, 9), (-6.5, -1), (6.5, -1)):
    lamp_post("th_lamp", TH + lx, ly, face=1 if lx > 0 else -1)
for bx in (-5, 5):
    box("th_bench", (2.2, 0.6, 0.12), (TH + bx, 12, 0.5), (0.45, 0.3, 0.17))

# ---- bedroom (x = BR)
box("br_floor", (5, 5, 0.1), (BR, 0, -0.05), (0.55, 0.38, 0.22), kind="noise")
box("br_ceil", (5, 5, 0.1), (BR, 0, 2.85), (0.9, 0.9, 0.88))
for (sz, lc) in (((0.1, 5, 2.8), (BR - 2.5, 0, 1.4)), ((0.1, 5, 2.8), (BR + 2.5, 0, 1.4)),
                 ((5, 0.1, 2.8), (BR, 2.5, 1.4))):
    box("br_wall", sz, lc, (0.42, 0.52, 0.68), kind="noise")
# front wall (y = -2.5) with a window gap at x 0.8..2.0
box("br_wfL", (3.3, 0.1, 2.8), (BR - 0.85, -2.5, 1.4), (0.42, 0.52, 0.68), kind="noise")
box("br_wfR", (0.5, 0.1, 2.8), (BR + 2.25, -2.5, 1.4), (0.42, 0.52, 0.68), kind="noise")
box("br_wfB", (1.2, 0.1, 1.1), (BR + 1.4, -2.5, 0.55), (0.42, 0.52, 0.68), kind="noise")
box("br_wfT", (1.2, 0.1, 0.6), (BR + 1.4, -2.5, 2.5), (0.42, 0.52, 0.68), kind="noise")
SKYPANE = box("br_sky", (1.2, 0.04, 1.1), (BR + 1.4, -2.62, 1.65), (0.05, 0.08, 0.2), emit=1.0, unique=True)
for cx_ in (0.65, 2.15):
    box("br_curtain", (0.35, 0.08, 1.9), (BR + cx_, -2.4, 1.6), (0.7, 0.2, 0.2))
box("br_mull", (0.06, 0.06, 1.1), (BR + 1.4, -2.52, 1.65), WHITE)
box("br_door", (0.95, 0.08, 2.05), (BR - 1.7, -2.44, 1.03), (0.9, 0.88, 0.82))
box("br_knob", (0.08, 0.08, 0.08), (BR - 1.35, -2.38, 1.0), (0.8, 0.7, 0.3), kind="metal")
box("br_bed", (1.4, 2.2, 0.42), (BR - 1.7, 1.25, 0.21), (0.4, 0.27, 0.16))
box("br_mattress", (1.35, 2.1, 0.2), (BR - 1.7, 1.25, 0.52), (0.92, 0.92, 0.9))
box("br_blanket", (1.4, 1.4, 0.08), (BR - 1.7, 0.85, 0.65), (0.2, 0.35, 0.7))
box("br_pillow", (0.9, 0.45, 0.16), (BR - 1.7, 2.1, 0.7), WHITE, bevel=0.05)
box("br_desk", (0.9, 1.6, 0.08), (BR + 2.0, 1.4, 0.8), (0.55, 0.4, 0.25))
for dy in (0.7, 2.1):
    box("br_dleg", (0.08, 0.08, 0.8), (BR + 2.35, dy, 0.4), (0.3, 0.2, 0.12))
    box("br_dleg", (0.08, 0.08, 0.8), (BR + 1.65, dy, 0.4), (0.3, 0.2, 0.12))
box("br_clock", (0.42, 0.14, 0.2), (BR + 2.0, 1.55, 0.94), (0.05, 0.05, 0.06), bevel=0.02)
CLK = [text("br_c859", "8:59", (BR + 2.0, 1.475, 0.94), (math.radians(90), 0, 0), 0.12, (1, 0.15, 0.1), emit=8),
       text("br_c900", "9:00", (BR + 2.0, 1.475, 0.94), (math.radians(90), 0, 0), 0.12, (1, 0.15, 0.1), emit=8),
       text("br_c1200", "12:00", (BR + 2.0, 1.475, 0.94), (math.radians(90), 0, 0), 0.11, (1, 0.15, 0.1), emit=8)]
for i, c_ in enumerate(CLK):
    show(c_, 1, i == 0)
box("br_dlamp", (0.2, 0.2, 0.32), (BR + 2.15, 2.0, 1.0), (1, 0.85, 0.55), emit=3)
for (py, pc) in ((0.0, (0.9, 0.55, 0.15)), (1.3, (0.3, 0.7, 0.45))):
    box("br_poster", (0.03, 0.8, 1.0), (BR - 2.45, py, 1.8), pc)
BR_L = light("br_l", "POINT", (BR, 0.2, 2.55), 120, (1, 0.85, 0.6), 0.4)
BR_DL = light("br_dl", "POINT", (BR + 2.0, 1.8, 1.4), 40, (1, 0.75, 0.45), 0.2)

# ---- graveyard (x = GY)
box("gy_ground", (90, 90, 0.1), (GY, 0, -0.06), (0.26, 0.38, 0.18), kind="noise")
box("gy_path", (1.6, 16, 0.04), (GY, 4.5, 0.0), (0.5, 0.47, 0.4), kind="rough")
IRON = (0.07, 0.07, 0.08)
for (x0, x1, y0, y1) in ((-12, -1.3, 10.5, 10.5), (1.3, 12, 10.5, 10.5), (-12, -12, -12, 10.5), (12, 12, -12, 10.5)):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) / 0.32)
    for j in range(n + 1):
        x = x0 + (x1 - x0) * j / max(n, 1); y = y0 + (y1 - y0) * j / max(n, 1)
        box("gy_bar", (0.05, 0.05, 1.7), (GY + x, y, 0.85), IRON)
    for rz in (0.35, 1.5):
        box("gy_rail", (max(0.05, abs(x1 - x0)), max(0.05, abs(y1 - y0)), 0.06), (GY + (x0 + x1) / 2, (y0 + y1) / 2, rz), IRON)
for gx in (-1.4, 1.4):
    box("gy_gpost", (0.3, 0.3, 2.4), (GY + gx, 10.5, 1.2), (0.4, 0.4, 0.42), kind="rough")
random.seed(11)
for gx in range(-9, 10, 3):
    for gy in (6, 2, -2, -7, -10):
        if abs(gx) < 2 and gy > -8:
            continue
        g = box("gy_stone", (0.8, 0.22, 1.05), (GY + gx + random.uniform(-0.3, 0.3), gy + random.uniform(-0.3, 0.3), 0.5),
                random.choice([(0.55, 0.55, 0.56), (0.48, 0.48, 0.5), (0.6, 0.58, 0.55)]), bevel=0.12, kind="rough")
        g.rotation_euler = (random.uniform(-0.12, 0.12), random.uniform(-0.1, 0.1), random.uniform(-0.15, 0.15))
        box("gy_dirt", (0.8, 1.7, 0.06), (g.location.x, g.location.y - 1.0, 0.0), (0.3, 0.22, 0.15))
OLD = box("gy_old", (1.5, 0.32, 1.8), (GY, -5.0, 0.9), (0.68, 0.67, 0.64), bevel=0.18, kind="rough")
box("gy_oldbase", (1.8, 0.5, 0.2), (GY, -5.0, 0.1), (0.5, 0.5, 0.5))
for (t_, z_, s_) in (("WHOEVER OPENS", 1.48, 0.12), ("THE DOOR", 1.3, 0.12), ("TAKES ITS PLACE", 1.12, 0.11),
                     ("E. CROWE", 0.8, 0.16), ("1931 - 1976", 0.58, 0.12)):
    text("gy_txt", t_, (GY, -4.82, z_), (math.radians(90), 0, math.radians(180)), s_, (0.15, 0.14, 0.13))
for (tx, ty) in ((-7, 8), (8, -4), (-9, -9), (6, 8.5)):
    box("gy_dtrunk", (0.35, 0.35, 4.5), (GY + tx, ty, 2.25), (0.18, 0.13, 0.1), kind="rough")
    for k in range(4):
        b = box("gy_branch", (0.14, 0.14, 1.8), (GY + tx + random.uniform(-0.4, 0.4), ty + random.uniform(-0.3, 0.3), 3.2 + k * 0.4), (0.18, 0.13, 0.1))
        b.rotation_euler = (random.uniform(-0.9, 0.9), random.uniform(-0.9, 0.9), 0)
box("gy_chapel", (5, 7, 4.5), (GY + 8, -16, 2.25), (0.5, 0.49, 0.47), kind="rough")
prism("gy_croof", 5.6, 7.6, 2.6, (GY + 8, -16, 4.5), (0.22, 0.2, 0.2))
box("gy_cdoor", (1.3, 0.1, 2.3), (GY + 8, -12.45, 1.15), (0.25, 0.17, 0.1))
gmoon = ico("gy_moon", 4.0, (GY - 25, -120, 40), (0.95, 0.95, 1.0), sub=2, emit=6.0)
random.seed(7)


# ================================================================== actors + shots from the story JSON
STORYJ = json.load(open(_os.environ["STORY"]))
PI = math.pi
F = lambda s, x=0.0: fr(s, x)
E = fend
FT = int(round(T["total"] * FPS))
HIDDEN = (0, 0, -60)
LOOKS = {   # shirt, pants, hair, skin, long_hair, extra
    "boy": ((0.78, 0.1, 0.1), (0.15, 0.2, 0.4), (0.3, 0.18, 0.1), SKIN, False, None),
    "girl": ((0.5, 0.25, 0.65), (0.2, 0.2, 0.3), (0.45, 0.22, 0.1), SKIN, True, None),
    "man": ((0.2, 0.35, 0.55), (0.2, 0.2, 0.22), (0.15, 0.1, 0.08), SKIN, False, None),
    "woman": ((0.88, 0.68, 0.25), (0.25, 0.3, 0.5), (0.5, 0.15, 0.1), SKIN, True, None),
    "old_man": ((0.42, 0.28, 0.17), (0.3, 0.22, 0.15), (0.78, 0.78, 0.8), SKIN, False, "glasses"),
    "kid_green": ((0.45, 0.62, 0.2), (0.25, 0.3, 0.45), (0.55, 0.35, 0.15), SKIN, False, None),
    "kid_blue": ((0.25, 0.5, 0.8), (0.2, 0.2, 0.25), (0.12, 0.08, 0.06), (0.62, 0.45, 0.32), False, None),
    "kid_orange": ((0.95, 0.85, 0.75), (0.3, 0.45, 0.55), (0.85, 0.42, 0.12), SKIN, True, None),
    "shadow": ((0.03, 0.03, 0.035), (0.03, 0.03, 0.035), (0.02, 0.02, 0.02), (0.04, 0.04, 0.045), False, "shadow"),
}
ACTORS, BASEFACE = {}, {}


def make(name, look):
    sh, pa, ha, sk, lh, ex = LOOKS.get(look, LOOKS["boy"])
    c = Char(name, sh, pa, ha, skin=sk, long_hair=lh)
    if ex == "glasses":
        box(name + "_glasses", (0.5, 0.03, 0.1), (0, -0.33, 0.4), (0.1, 0.1, 0.1), c.head)
    if ex == "shadow":
        for e_ in c.eyes:
            box(name + "_glow", (0.14, 0.03, 0.12), (0, -0.012, 0), (1, 1, 1), e_, emit=12)
    BASEFACE[name] = "n"
    c.face(1, "n")
    c.place(1, HIDDEN, 0)
    return c


def mood(c, f, m):
    """brows + pupils + mouth for a mood (keys at f, CONSTANT)"""
    for i, b in enumerate(c.brows):
        sx = -1 if i == 0 else 1
        if m == "scared":
            loc, rot = 0.56, 0.25 * sx
        elif m == "angry":
            loc, rot = 0.49, -0.32 * sx
        else:
            loc, rot = 0.51, 0.0
        key(b, "location", f, (0.13 * sx, -0.316, loc), "CONSTANT")
        key(b, "rotation_euler", f, (0, rot, 0), "CONSTANT")
    for p in c.pupils:
        key(p, "scale", f, (0.6, 1, 0.6) if m in ("scared", "creepy") else (1, 1, 1), "CONSTANT")
    c.face(f, "o" if m == "scared" else ("s" if m in ("happy", "creepy") else "n"))


for who, look in STORYJ.get("cast", {"hero": "boy"}).items():
    ACTORS[who] = make(who, look)
for c in ACTORS.values():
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
    return math.atan2(d.x, -d.y) if (d.x * d.x + d.y * d.y) > 1e-6 else 0.0


def walk(c, f0, f1, p0, p1, rot, step=14):
    c.walk(f0, f1, tuple(p0), tuple(p1), rot, step)
    key(c.root, "location", f1, tuple(p1), "CONSTANT")


def arm(c, i, f, ang, interp="BEZIER", side=0.0):
    key(c.arms[i], "rotation_euler", f, (ang, side, 0), interp)


def talk(c, base, f0, f1, step=5):
    f, on = f0, True
    while f < f1:
        c.face(f, "o" if on else base); on = not on; f += step
    c.face(f1, base)


def reset(c, f):
    key(c.head, "rotation_euler", f, (0, 0, 0), "CONSTANT")
    for p in c.arms + c.legs:
        key(p, "rotation_euler", f, (0, 0, 0), "CONSTANT")


def cam_keys(s, st, cl0, lk0, cl1, lk1, lens):
    cam(s["id"], lens, [(0.0, tuple(cl0), tuple(lk0)), (1.0, tuple(cl1), tuple(lk1))])


LENS = {"wide": 22, "doors": 24, "grave": 42, "name": 38, "clock": 48, "pole": 36, "porch_high": 26, "front": 24}
TIME_LOOK = {   # sky colour, sky strength, sun energy, sun colour, window glow, lamps
    "day": ((0.22, 0.48, 0.95), 0.75, 4.2, (1, 0.94, 0.84), 0.4, 0),
    "dusk": ((0.85, 0.48, 0.35), 0.7, 1.4, (1, 0.6, 0.38), 2.5, 220),
    "night": ((0.012, 0.02, 0.055), 1.0, 0.22, (0.55, 0.65, 1.0), 4.0, 380),
}
bgn = world.node_tree.nodes["Background"]


def set_time(f, tm):
    sky, ss, se, sc, wg, lp = TIME_LOOK.get(tm, TIME_LOOK["day"])
    bgn.inputs["Color"].default_value = (*sky, 1)
    bgn.inputs["Color"].keyframe_insert("default_value", frame=f)
    bgn.inputs["Strength"].default_value = ss
    bgn.inputs["Strength"].keyframe_insert("default_value", frame=f)
    SUN.data.energy = se; SUN.data.keyframe_insert("energy", frame=f)
    SUN.data.color = sc; SUN.data.keyframe_insert("color", frame=f)
    for m_, v in ((WIN_MAT, wg), (LAMP_MAT, 6.0 if lp else 0.0)):
        n_ = m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        n_.default_value = v; n_.keyframe_insert("default_value", frame=f)
    sp = SKYPANE.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
    sp.default_value = (*[min(1, v * (1.0 if tm != "night" else 3)) for v in sky], 1); sp.keyframe_insert("default_value", frame=f)
    for l in LAMPS:
        l.data.energy = lp; l.data.keyframe_insert("energy", frame=f)
    for l in PORCH_L:
        l.data.energy = lp * 0.35; l.data.keyframe_insert("energy", frame=f)
    for l, dv, nv in ((BR_L, 160, 45), (BR_DL, 15, 55)):
        l.data.energy = dv if tm == "day" else nv; l.data.keyframe_insert("energy", frame=f)
    moon.hide_render = gmoon.hide_render = tm != "night"
    for o in (moon, gmoon):
        o.keyframe_insert("hide_render", frame=f)


def const_all():
    for o in list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.materials) + list(bpy.data.worlds):
        ad = getattr(o, "animation_data", None)
        if not ad and hasattr(o, "node_tree") and o.node_tree:
            ad = o.node_tree.animation_data
        for a in [ad, getattr(getattr(o, "node_tree", None), "animation_data", None)]:
            if a and a.action:
                for fc in a.action.fcurves:
                    if fc.data_path.endswith("default_value") or fc.data_path in ("energy", "color", "hide_render"):
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"


CROWD_N = [0]
for si, s in enumerate(STORYJ["shots"]):
    sid = s.setdefault("id", f"s{si + 1}")
    st = s["set"]
    f0, f1 = F(sid), E(sid)
    set_time(f0, s.get("time", "day"))
    if st == "bedroom":   # the desk clock shows the time the story asks for
        want = {"8:59": 0, "9:00": 1, "12:00": 2}.get(s.get("clock", ""), None)
        if want is not None:
            for i, c_ in enumerate(CLK):
                show(c_, f0, i == want)
            if s.get("clock_to") in ("9:00", "12:00"):
                w2 = {"9:00": 1, "12:00": 2}[s["clock_to"]]
                for i, c_ in enumerate(CLK):
                    show(c_, F(sid, 0.55), i == w2)
    used = set()
    pos = {}
    cam_def = K3.SETS[st]["cams"].get(s.get("cam"))
    cam_loc0 = O(st, (cam_def or next(iter(K3.SETS[st]["cams"].values())))[0][0])
    if s.get("scratches"):
        for sc_ in SCRATCH:
            show(sc_, f0, True)
    for a in s.get("actors", []):
        who = a["who"]
        if who not in ACTORS:
            continue
        p0 = spot(st, a["at"])
        p1 = spot(st, a["to"]) if a.get("to") and a.get("act") in ("walk", "run") else p0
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
            hp = p1 + Vector((0, 0, 2.3))
            side = Vector((math.cos(rot), math.sin(rot), 0)) * 0.22
            cam_keys(s, st, hp + fwd * 2.3 + side + Vector((0, 0, 0.1)), hp - Vector((0, 0, 0.12)),
                     hp + fwd * 1.85 + side * 0.8 + Vector((0, 0, 0.08)), hp - Vector((0, 0, 0.1)), 38)
        else:
            cam_keys(s, st, p0 - fwd * 4.0 + Vector((0.6, 0, 2.6)), p0 + fwd * 5 + Vector((0, 0, 1.6)),
                     p1 - fwd * 4.0 + Vector((0.6, 0, 2.6)), p1 + fwd * 5 + Vector((0, 0, 1.6)), 28)
    else:
        if not cam_def:
            cam_def = next(iter(K3.SETS[st]["cams"].values()))
        (c0, l0), (c1, l1) = cam_def
        cam_keys(s, st, O(st, c0), O(st, l0), O(st, c1), O(st, l1), LENS.get(cm, 28))
    if cm == "close" or s.get("time") == "night":
        kl = light("close_key", "POINT", tuple(cams[sid].location), 0, (0.85, 0.9, 1.0), 0.4)
        e_ = 120 if cm == "close" else 60
        key(kl.data, "energy", 1, 0, "CONSTANT"); key(kl.data, "energy", f0, e_, "CONSTANT"); key(kl.data, "energy", f1 + 1, 0, "CONSTANT")
    # ---- actors
    for a in s.get("actors", []):
        who = a["who"]
        if who not in pos:
            continue
        c = ACTORS[who]; used.add(who)
        p0, p1, rot = pos[who]
        act, md = a.get("act", "stand"), a.get("mood", "neutral")
        reset(c, f0)
        mood(c, f0, md)
        base = "o" if md == "scared" else ("s" if md in ("happy", "creepy") else "n")
        if act in ("walk", "run"):
            walk(c, f0, f1 if act == "walk" else max(f0 + 4, F(sid, 0.85)), p0, p1, rot, 16 if act == "walk" else 9)
        else:
            c.place(f0, tuple(p0), rot)
            key(c.root, "location", f1, tuple(p0 + Vector((math.sin(rot), -math.cos(rot), 0)) * 0.1), "CONSTANT")
            if act == "sit":
                for p in c.legs:
                    key(p, "rotation_euler", f0, (-1.45, 0, 0), "CONSTANT")
                key(c.root, "location", f0, tuple(p0 + Vector((0, 0, -0.45))), "CONSTANT")
                key(c.root, "location", f1, tuple(p0 + Vector((0, 0, -0.45))), "CONSTANT")
            if act == "point":
                arm(c, 1, F(sid, 0.3), 0); arm(c, 1, F(sid, 0.42), -1.6); arm(c, 1, F(sid, 0.85), -1.6); arm(c, 1, f1, 0)
            if act == "knock":
                f = F(sid, 0.1)
                while f < F(sid, 0.9):
                    arm(c, 1, f, -1.45); arm(c, 1, f + 4, -1.15); f += 9
                arm(c, 1, f1, 0)
            if act == "wave":
                f = F(sid, 0.15)
                arm(c, 1, f, -2.7, side=0.0)
                while f < F(sid, 0.85):
                    arm(c, 1, f + 6, -2.7, side=0.35); arm(c, 1, f + 12, -2.7, side=-0.35); f += 12
                arm(c, 1, f1, 0)
            if act == "turn_head":
                key(c.head, "rotation_euler", F(sid, 0.42), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.42) + 5, (0, 0, PI), "CONSTANT")
            if act == "look_back":
                key(c.head, "rotation_euler", F(sid, 0.35), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.5), (0, 0, 2.4), "CONSTANT")
            if act == "peek":
                fwd = Vector((math.sin(rot), -math.cos(rot), 0))
                key(c.root, "location", F(sid, 0.5), tuple(p0), "LINEAR")
                key(c.root, "location", F(sid, 0.8), tuple(p0 + fwd * 0.6 + Vector((0, 0, -0.15))), "CONSTANT")
                key(c.root, "location", f1, tuple(p0 + fwd * 0.6 + Vector((0, 0, -0.15))), "CONSTANT")
        if a.get("talk") or act == "talk":
            talk(c, base, F(sid, 0.08), F(sid, 0.92))
        if who == "hero":
            fl.parent = c.root
            key(fl.data, "energy", f0, 800 if a.get("flashlight") else 0, "CONSTANT")
    for who, c in ACTORS.items():
        if who not in used:
            c.place(f0, HIDDEN, 0)
    # ---- crowd (extra people for this shot only)
    cr = s.get("crowd")
    if isinstance(cr, dict) and cr.get("at"):
        lk_ = cr.get("look") or ["kid_green", "kid_blue", "kid_orange", "girl"]
        lk_ = lk_ if isinstance(lk_, list) else [lk_]
        for i, sp_ in enumerate(cr["at"]):
            CROWD_N[0] += 1
            c = make(f"crowd{CROWD_N[0]}", lk_[i % len(lk_)])
            p = spot(st, sp_)
            if cr.get("face") == "doors" and st == "street":
                r_ = yaw_to(p, p + Vector((1 if p.x > SX else -1, 0, 0)))
            elif cr.get("face") == "away" and cam_loc0 is not None:
                r_ = yaw_to(p, cam_loc0) + PI
            else:
                r_ = yaw_to(p, cam_loc0) if cam_loc0 is not None else 0
            c.place(f0, tuple(p), r_)
            mood(c, f0, cr.get("mood", "neutral"))
            if cr.get("act") == "knock":
                f = f0 + 3 * i
                while f < f1 - 6:
                    arm(c, 1, f, -1.45); arm(c, 1, f + 4, -1.15); f += 11
            if cr.get("heads"):
                key(c.head, "rotation_euler", F(sid, 0.45), (0, 0, 0))
                key(c.head, "rotation_euler", F(sid, 0.45) + 5, (0, 0, PI), "CONSTANT")
            c.place(f1 + 1, HIDDEN, 0)
const_all()

# ================================================================== camera handheld + render
scene.frame_start = 1
scene.frame_end = FT
SHAKY = {s["id"] for s in STORYJ["shots"] if s.get("cam") == "close" or any(a.get("act") == "run" for a in s.get("actors", []))}
for sid, c in cams.items():
    ad = c.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                m = fc.modifiers.new("NOISE")
                m.scale = 40
                m.strength = 0.03 if sid in SHAKY else 0.012
                m.phase = random.uniform(0, 100)

if MODE == "stills":
    R.image_settings.file_format = "PNG"
    only = [x for x in _os.environ.get("ONLY", "").split(",") if x]
    for si, s in enumerate(T["shots"]):
        if only and s["id"] not in only:
            continue
        if si % NPARTS != PART:
            continue
        for frac in (0.3,):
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
    if _os.environ.get("FRAMES"):   # render-fix.yml: only a piece of a part
        a_, b_ = (int(x) for x in _os.environ["FRAMES"].split("-"))
        scene.frame_start, scene.frame_end = a_, b_
    R.filepath = f"{OUTDIR}/p{PART}_"
    print("frames", scene.frame_start, scene.frame_end, flush=True)
    bpy.ops.render.render(animation=True)
print("done", flush=True)
