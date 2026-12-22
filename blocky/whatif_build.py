"""New channel test (22 Dec 2026): "What If?" 3D space Shorts. Story module blocky/whatif_moon.py. Test only.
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





# ================================================================== WHAT IF? space scene (new channel test, 22 Dec 2026)
bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
bg.inputs["Strength"].default_value = 0.0
scene.view_settings.exposure = 0.2
PI = math.pi
F = lambda s, x=0.0: fr(s, x)
E = fend
FT = int(round(T["total"] * FPS))


def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def sphere(name, r, loc, mat, seg=96, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


# ---- Earth: ocean / land / ice from noise, clouds, glowing atmosphere
ER = 2.0
m, N, L, b = node_mat("earth")
tc = N.new("ShaderNodeTexCoord")
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 9; nz.inputs["Roughness"].default_value = 0.62
L.new(tc.outputs["Object"], nz.inputs["Vector"])
rp = N.new("ShaderNodeValToRGB"); el = rp.color_ramp.elements
el[0].position, el[0].color = 0.50, (0.02, 0.12, 0.38, 1)
el[1].position, el[1].color = 0.70, (0.36, 0.30, 0.17, 1)
e2 = el.new(0.535); e2.color = (0.09, 0.27, 0.07, 1)
e3 = el.new(0.515); e3.color = (0.03, 0.14, 0.38, 1)
L.new(nz.outputs["Fac"], rp.inputs["Fac"])
sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(sep.outputs["Z"], ab.inputs[0])
gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = ER * 0.86; L.new(ab.outputs[0], gt.inputs[0])
mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
L.new(gt.outputs[0], mx.inputs["Factor"]); L.new(rp.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (0.9, 0.93, 0.97, 1)
L.new(mx.outputs[2], b.inputs["Base Color"])
rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.5; rr.inputs["From Max"].default_value = 0.53
rr.inputs["To Min"].default_value = 0.25; rr.inputs["To Max"].default_value = 0.85
L.new(nz.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
earth_piv = empty("earth_tilt", (0, 0, 0))
earth = sphere("earth", ER, (0, 0, 0), m, parent=earth_piv)
mc, N, L, b = node_mat("clouds")
tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 6
L.new(tc.outputs["Object"], nz.inputs["Vector"])
rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.55; rp.color_ramp.elements[1].position = 0.72
L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Alpha"])
b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Roughness"].default_value = 0.9
clouds = sphere("clouds", ER * 1.015, (0, 0, 0), mc, parent=earth)
ma = bpy.data.materials.new("atmo"); ma.use_nodes = True
N, L = ma.node_tree.nodes, ma.node_tree.links
for n in list(N):
    if n.type != "OUTPUT_MATERIAL":
        N.remove(n)
out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2; L.new(lw.outputs["Facing"], pw.inputs[0])
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.55, 1.0, 1); em.inputs["Strength"].default_value = 2.2
tr = N.new("ShaderNodeBsdfTransparent")
ms = N.new("ShaderNodeMixShader"); L.new(pw.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
L.new(ms.outputs[0], out.inputs["Surface"])
atmo = sphere("atmo", ER * 1.06, (0, 0, 0), ma, parent=earth_piv)

# ---- Moon on an orbit
mm, N, L, b = node_mat("moon")
tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 10
L.new(tc.outputs["Object"], nz.inputs["Vector"])
vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9; L.new(tc.outputs["Object"], vo.inputs["Vector"])
rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.22, 0.22, 0.23, 1); rp.color_ramp.elements[1].color = (0.62, 0.61, 0.6, 1)
mxm = N.new("ShaderNodeMath"); mxm.operation = "MULTIPLY"; L.new(nz.outputs["Fac"], mxm.inputs[0]); L.new(vo.outputs["Distance"], mxm.inputs[1])
add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.inputs[1].default_value = 0.25; L.new(mxm.outputs[0], add.inputs[0])
L.new(add.outputs[0], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
orbit = empty("moon_orbit", (0, 0, 0))
MR, MD = 0.8, 6.2
moon = sphere("moon", MR, (MD, 0, 0.6), mm, parent=orbit)
for f, a in ((1, 0.2), (FT, 0.2 + 0.9)):
    key(orbit, "rotation_euler", f, (0, 0, a), "LINEAR")
# flash when it vanishes
fm = bpy.data.materials.new("flash"); fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]; fb.inputs["Emission Color"].default_value = (1, 0.95, 0.85, 1); fb.inputs["Emission Strength"].default_value = 30
flash = sphere("flash", MR * 0.5, (MD, 0, 0.6), fm, seg=32, parent=orbit)
key(flash, "scale", 1, (0.001,) * 3, "CONSTANT")

# ---- Sun and stars
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 5.5; sun.color = (1, 0.96, 0.9); sun.angle = math.radians(0.6)
so = bpy.data.objects.new("sun", sun); col.objects.link(so)
so.rotation_mode = "QUATERNION"; so.rotation_quaternion = Vector((0.55, 0.78, -0.22)).to_track_quat("-Z", "Y")   # light from the camera's left-front
fill = bpy.data.lights.new("fill", "SUN"); fill.energy = 0.08; fill.color = (0.5, 0.6, 1.0)
fo = bpy.data.objects.new("fill", fill); col.objects.link(fo); fo.rotation_euler = (math.radians(-60), 0, math.radians(70))
stm = bpy.data.materials.new("star"); stm.use_nodes = True
sb = stm.node_tree.nodes["Principled BSDF"]; sb.inputs["Base Color"].default_value = (0, 0, 0, 1)
sb.inputs["Emission Color"].default_value = (1, 1, 1, 1); sb.inputs["Emission Strength"].default_value = 14
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.25, location=(0, 0, -500))
star0 = bpy.context.active_object; star0.data.materials.append(stm)
for i in range(1400):
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() * random.uniform(150, 190)
    s = bpy.data.objects.new("star", star0.data); col.objects.link(s)
    s.location = v; k = random.uniform(0.4, 1.6); s.scale = (k, k, k)

# ---- tidal bulge (seen in 'tides') and the spin axis (seen in 'tilt')
tm = bpy.data.materials.new("tide"); tm.use_nodes = True
N, L = tm.node_tree.nodes, tm.node_tree.links
for n in list(N):
    if n.type != "OUTPUT_MATERIAL":
        N.remove(n)
out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.2, 0.75, 1.0, 1); em.inputs["Strength"].default_value = 1.6
tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.13
L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
tide = sphere("tide", ER * 1.01, (0, 0, 0), tm, seg=64)
key(tide, "scale", 1, (0.001,) * 3, "CONSTANT")
am = bpy.data.materials.new("axis"); am.use_nodes = True
ab_ = am.node_tree.nodes["Principled BSDF"]; ab_.inputs["Emission Color"].default_value = (1, 0.85, 0.2, 1); ab_.inputs["Emission Strength"].default_value = 6
bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=ER * 3.2, location=(0, 0, 0))
axis = bpy.context.active_object; axis.data.materials.append(am); axis.parent = earth_piv
key(axis, "scale", 1, (0.001,) * 3, "CONSTANT")

# ---- moonlit ocean (seen in 'ocean'), far from the planet
OX = 600
om, N, L, b = node_mat("ocean")
b.inputs["Base Color"].default_value = (0.0, 0.02, 0.05, 1); b.inputs["Roughness"].default_value = 0.12
wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.2; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 4
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
L.new(wv.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
bpy.ops.mesh.primitive_plane_add(size=400, location=(OX, 0, 0))
ocean = bpy.context.active_object; ocean.data.materials.append(om)
mdm = bpy.data.materials.new("moondisc"); mdm.use_nodes = True
mdb = mdm.node_tree.nodes["Principled BSDF"]; mdb.inputs["Base Color"].default_value = (0, 0, 0, 1)
mdb.inputs["Emission Color"].default_value = (0.95, 0.95, 1.0, 1); mdb.inputs["Emission Strength"].default_value = 12
mdisc = sphere("moondisc", 4.0, (OX, 120, 22), mdm, seg=48)
ml = bpy.data.lights.new("moonlight", "SUN"); ml.energy = 0.0; ml.color = (0.7, 0.8, 1.0)
mlo = bpy.data.objects.new("moonlight", ml); col.objects.link(mlo); mlo.rotation_euler = (math.radians(-80), 0, 0)
key(mdisc, "location", 1, (OX, 120, 22), "CONSTANT")

# ================================================================== shots
# 1. the Moon vanishes in a flash
s = "vanish"
cam(s, 30, [(0.0, (3.2, -13.5, 2.6), (3.0, 0.6, 0.3)), (1.0, (3.0, -11.8, 2.3), (3.0, 0.6, 0.3))])
fv = F(s, 0.6)
key(moon, "scale", 1, (1, 1, 1), "CONSTANT")
key(moon, "scale", fv - 2, (1, 1, 1)); key(moon, "scale", fv + 3, (0.001,) * 3, "CONSTANT")
key(flash, "scale", fv - 2, (0.001,) * 3); key(flash, "scale", fv + 2, (4, 4, 4)); key(flash, "scale", fv + 10, (0.001,) * 3, "CONSTANT")
# 2. darker nights: the night side of Earth
s = "dark"
cam(s, 40, [(0.0, (-5.5, 6.5, 1.5), (0, 0, 0)), (1.0, (-4.6, 5.6, 1.2), (0, 0, 0.1))])
key(fill, "energy", F(s), 0.08, "CONSTANT")
# 3. tides shrink: a glowing bulge flattens
s = "tides"
cam(s, 32, [(0.0, (0.5, -10.5, 1.2), (0, 0, 0)), (1.0, (0.4, -9.5, 1.0), (0, 0, 0))])
key(tide, "scale", F(s), (1.22, 1.0, 1.0), "CONSTANT")
key(tide, "scale", F(s, 0.3), (1.22, 1.0, 1.0)); key(tide, "scale", F(s, 0.85), (1.07, 1.0, 1.0))
key(tide, "scale", E(s) + 1, (0.001,) * 3, "CONSTANT")
key(fill, "energy", F(s), 0.25, "CONSTANT")
# 4. tilt goes wild: the glowing axis wobbles
s = "tilt"
cam(s, 30, [(0.0, (0.0, -11.5, 0.8), (0, 0, 0)), (1.0, (0.4, -10.5, 0.7), (0, 0, 0))])
key(axis, "scale", F(s), (1, 1, 1), "CONSTANT"); key(axis, "scale", E(s) + 1, (0.001,) * 3, "CONSTANT")
t23 = math.radians(23.4)
key(earth_piv, "rotation_euler", 1, (0, t23, 0), "CONSTANT")
key(earth_piv, "rotation_euler", F(s, 0.3), (0, t23, 0))
key(earth_piv, "rotation_euler", F(s, 0.55), (math.radians(8), math.radians(48), 0))
key(earth_piv, "rotation_euler", F(s, 0.78), (math.radians(-6), math.radians(4), 0))
key(earth_piv, "rotation_euler", E(s), (0, math.radians(30), 0))
key(earth_piv, "rotation_euler", E(s) + 1, (0, t23, 0), "CONSTANT")
# Earth's spin for the whole film; faster in 'spin'
f, a = 1, 0.0
key(earth, "rotation_euler", 1, (0, 0, 0), "LINEAR")
for sid in [x["id"] for x in T["shots"]]:
    a += (2.4 if sid == "spin" else 0.35) * T["shots"][[x["id"] for x in T["shots"]].index(sid)]["dur"] / 3
    key(earth, "rotation_euler", E(sid), (0, 0, a), "LINEAR")
# 5. the spin
s = "spin"
cam(s, 26, [(0.0, (6.5, -9.0, 4.0), (0, 0, 0)), (1.0, (-2.0, -10.8, 2.5), (0, 0, 0))])
# 6. moonlit ocean fades to black
s = "ocean"
cam(s, 28, [(0.0, (OX, -6, 2.2), (OX, 60, 6)), (1.0, (OX, -4, 1.9), (OX, 60, 6))])
key(ml, "energy", 1, 0.0, "CONSTANT"); key(ml, "energy", F(s), 0.6, "CONSTANT")
key(ml, "energy", F(s, 0.45), 0.6); key(ml, "energy", F(s, 0.85), 0.0, "CONSTANT")
_es = mdb.inputs["Emission Strength"]
_es.default_value = 12; _es.keyframe_insert("default_value", frame=F(s, 0.45))
_es.default_value = 0; _es.keyframe_insert("default_value", frame=F(s, 0.85))
_es.default_value = 12; _es.keyframe_insert("default_value", frame=1)
# 7. the Moon comes back, slowly drifting; camera pulls out
s = "back"
key(moon, "scale", F(s), (0.001,) * 3); key(moon, "scale", F(s, 0.25), (1, 1, 1), "CONSTANT")
cam(s, 28, [(0.0, (2.0, -11.0, 2.0), (2.5, 0, 0.2)), (1.0, (6.0, -22.0, 5.0), (3.0, 0, 0.3))])

# ================================================================== render settings for this scene
scene.frame_start = 1
scene.frame_end = FT
F_END = FT
for sid, c in cams.items():
    c.data.clip_end = 600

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

