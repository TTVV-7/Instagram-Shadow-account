"""World Drive Reel shots rendered in Blender (Cycles, CPU, headless bpy): a modelled suspension bridge at golden hour,
hazy headlands, ocean, and the game's hypercar with airfoil wings. Four shots: A head-on hero, B chase under the deck,
C past the tower, D flyby (frames 28-60).

Setup (once per container):
  python3 -m venv ~/bl && ~/bl/bin/pip install bpy
  # the bpy wheel has no meshopt decoder, so decode the game GLB first:
  npx -y @gltf-transform/cli@4 copy ../Neptune-digital-twin/drive/public/cars/hypercar.glb /tmp/bl/hypercar-q.glb
  npx -y @gltf-transform/cli@4 dequantize /tmp/bl/hypercar-q.glb /tmp/bl/hypercar.glb
Usage:  ~/bl/bin/python tools/blender/bridge_scene.py -- 0 <anim|many|one|dbg> <res 0..1> <samples> <A|B|C|D>
  many = 3 test stills per shot to /tmp/bl/br_<shot>_NNN.jpg (check these before a full render)
  anim = frames to /tmp/bl/shot<shot>/fNNNN.jpg; 0.75 res, 24 samples is ~25 s a frame on 4 cores (~95 min for all four)
Cut: link shotA..D as clip-0..3 in a capture dir and run tools/punchy_edit.py with plans/blender-golden-gate-edit.json.
Lessons: a volume fog slab went black and 10x slower (use the per-material camera-distance haze); keep the car within
~30 m of camera or it reads as a dot; Google 3D tiles must never be pulled into Blender, model scenery instead.
"""
import bpy, bmesh, math, sys, mathutils
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FR = int(args[0]) if args else 90
MODE = args[1] if len(args) > 1 else 'anim'   # anim | one | many
RES = float(args[2]) if len(args) > 2 else 0.5
import bpy, bmesh, math, sys, mathutils
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FR = int(args[0]) if args else 90
MODE = args[1] if len(args) > 1 else 'anim'   # anim | one | many
RES = float(args[2]) if len(args) > 2 else 0.5
SPP = int(args[3]) if len(args) > 3 else 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, col, rough=0.5, metal=0.0, emit=None, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m

def box(name, loc, size, m, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    o.data.materials.append(m)
    if parent: o.parent = parent
    return o

HAZE = (0.95, 0.72, 0.52)
def haze(m, dist):
    nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']
    cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'DIVIDE'; mr.inputs[1].default_value = -dist
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*HAZE, 1); em.inputs[1].default_value = 1.15
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cd.outputs['View Distance'], mr.inputs[0]); nt.links.new(mr.outputs[0], ex.inputs[0]); nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
ORANGE = mat('orange', (0.42, 0.055, 0.012), 0.5)
DARK = mat('steel', (0.18, 0.04, 0.012), 0.7)
haze(ORANGE, 4000); haze(DARK, 4000)
CONC = mat('concrete', (0.13, 0.125, 0.12), 0.85); haze(CONC, 4000)
WET = mat('wet', (0.025, 0.025, 0.022), 0.3); haze(WET, 4000)
FOAM = bpy.data.materials.new('foam'); FOAM.use_nodes = True; _n = FOAM.node_tree
_b = _n.nodes['Principled BSDF']; _b.inputs['Base Color'].default_value = (0.9, 0.92, 0.95, 1); _b.inputs['Roughness'].default_value = 0.6
_t = _n.nodes.new('ShaderNodeTexNoise'); _t.inputs['Scale'].default_value = 9; _t.inputs['Detail'].default_value = 8
_g = _n.nodes.new('ShaderNodeTexGradient'); _g.gradient_type = 'SPHERICAL'
_m = _n.nodes.new('ShaderNodeMath'); _m.operation = 'MULTIPLY'
_r = _n.nodes.new('ShaderNodeValToRGB'); _r.color_ramp.elements[0].position = 0.16; _r.color_ramp.elements[1].position = 0.34
_tc = _n.nodes.new('ShaderNodeTexCoord'); _n.links.new(_tc.outputs['Object'], _g.inputs['Vector'])
_n.links.new(_t.outputs['Fac'], _m.inputs[0]); _n.links.new(_g.outputs['Fac'], _m.inputs[1]); _n.links.new(_m.outputs[0], _r.inputs['Fac'])
_n.links.new(_r.outputs['Color'], _b.inputs['Alpha'])

# ---------- Bridge: deck runs along X at y=0; towers at x=+-SPAN/2 ----------
SPAN, DECKZ, TOWER, HW = 640.0, 67.0, 225.0, 15.0
deck = box('deck', (0, 0, DECKZ), (SPAN * 2.2, 2 * HW + 2, 2.0), ORANGE)
# Stiffening truss: two side girders + cross-beams underneath.
for s in (-1, 1):
    box('girder', (0, s * HW, DECKZ - 4.5), (SPAN * 2.2, 1.2, 7.5), ORANGE)
xb = box('xbeam', (-SPAN * 1.1, 0, DECKZ - 7.6), (1.0, 2 * HW, 1.2), DARK)
ar = xb.modifiers.new('a', 'ARRAY'); ar.count = int(SPAN * 2.2 / 9); ar.relative_offset_displace = (9.0, 0, 0)
db = box('diag', (-SPAN * 1.1, 0, DECKZ - 4.5), (0.6, 2 * HW * 1.05, 0.6), DARK)
db.rotation_euler = (0, 0, math.radians(30))
ar = db.modifiers.new('a', 'ARRAY'); ar.count = int(SPAN * 2.2 / 9); ar.use_relative_offset = False; ar.use_constant_offset = True; ar.constant_offset_displace = (9.0, 0, 0)
for s in (-1, 1):
    v = box('vert', (-SPAN * 1.1, s * HW, DECKZ - 4.5), (0.5, 0.5, 7.5), DARK)
    ar = v.modifiers.new('a', 'ARRAY'); ar.count = int(SPAN * 2.2 / 4.5); ar.use_relative_offset = False; ar.use_constant_offset = True; ar.constant_offset_displace = (4.5, 0, 0)
    w = box('web', (-SPAN * 1.1, s * HW, DECKZ - 4.5), (0.35, 0.35, 8.7), DARK)
    w.rotation_euler = (0, math.radians(31), 0)
    ar = w.modifiers.new('a', 'ARRAY'); ar.count = int(SPAN * 2.2 / 4.5); ar.use_relative_offset = False; ar.use_constant_offset = True; ar.constant_offset_displace = (4.5, 0, 0)

# Towers: stepped art-deco legs with portal struts.
def tower(x):
    for s in (-1, 1):
        z0, w, d = 0.0, 11.0, 9.0
        for h in (70, 55, 45, 35, 20):
            box('leg', (x, s * (HW + 2), z0 + h / 2), (d, w, h), ORANGE)
            # recessed panel grooves for detail
            box('rib', (x + d / 2 + 0.05, s * (HW + 2), z0 + h / 2), (0.3, w * 0.25, h * 0.9), DARK)
            box('rib', (x - d / 2 - 0.05, s * (HW + 2), z0 + h / 2), (0.3, w * 0.25, h * 0.9), DARK)
            z0 += h; w *= 0.9; d *= 0.9
        box('cap', (x, s * (HW + 2), TOWER + 1.5), (d * 1.15, w * 1.15, 3), ORANGE)
    for zz, hh in ((DECKZ + 22, 9), (120, 8), (160, 7), (196, 7), (TOWER - 6, 8)):
        box('portal', (x, 0, zz), (6.5, 2 * HW + 4, hh), ORANGE)
    box('pier', (x, 0, 5.5), (22, 2 * HW + 14, 5), CONC)
    box('pier2', (x, 0, 1.5), (27, 2 * HW + 19, 4.2), WET)
    box('fender', (x, 0, 0.6), (34, 2 * HW + 26, 2.4), WET)
    for s2 in (-1, 1):
        box('plinth', (x, s2 * (HW + 2), 9.5), (12.5, 14.5, 3), CONC)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 0, 0.12)); fo = bpy.context.object; fo.scale = (46, 2 * HW + 40, 1); fo.data.materials.append(FOAM)
tower(-SPAN / 2); tower(SPAN / 2)

# Main cables (parabolic sag) and suspenders.
def cable(points, r):
    cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(points) - 1)
    for p, c in zip(sp.points, points): p.co = (*c, 1)
    o = bpy.data.objects.new('cable', cu); sc.collection.objects.link(o); o.data.materials.append(ORANGE)
    return o
SAG_LOW = DECKZ + 4
for s in (-1, 1):
    y = s * (HW + 2)
    pts = []
    for i in range(121):
        x = -SPAN / 2 + SPAN * i / 120
        t = (x / (SPAN / 2)) ** 2
        pts.append((x, y, SAG_LOW + (TOWER - SAG_LOW) * t))
    cable(pts, 0.9)
    for side in (-1, 1):  # side spans down to anchorages
        x0 = side * SPAN / 2; x1 = side * SPAN * 1.05
        cable([(x0 + (x1 - x0) * k / 20, y, TOWER + (DECKZ + 2 - TOWER) * (k / 20) ** 1.3) for k in range(21)], 0.9)
    # suspenders every 15 m
    x = -SPAN / 2 + 15
    while x < SPAN / 2 - 5:
        top = SAG_LOW + (TOWER - SAG_LOW) * (x / (SPAN / 2)) ** 2
        cable([(x, y, DECKZ + 1), (x, y, top)], 0.18)
        x += 15

# ---------- Sea ----------
bpy.ops.mesh.primitive_plane_add(size=2)
sea = bpy.context.object
oc = sea.modifiers.new('ocean', 'OCEAN'); oc.geometry_mode = 'GENERATE'; oc.size = 4; oc.spatial_size = 90; oc.repeat_x = 16; oc.repeat_y = 16; oc.resolution = 9
oc.wave_scale = 1.4; oc.choppiness = 1.4; oc.wind_velocity = 16
sea.location = (-720, -1000, 0)
sm = bpy.data.materials.new('sea'); sm.use_nodes = True; snt = sm.node_tree
sb = snt.nodes['Principled BSDF']; sb.inputs['Base Color'].default_value = (0.004, 0.03, 0.05, 1); sb.inputs['Roughness'].default_value = 0.08
tc = snt.nodes.new('ShaderNodeTexCoord'); nz = snt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 10
bp = snt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.45
snt.links.new(tc.outputs['Object'], nz.inputs['Vector']); snt.links.new(nz.outputs['Fac'], bp.inputs['Height']); snt.links.new(bp.outputs['Normal'], sb.inputs['Normal'])
sea.data.materials.append(sm)
# Far water plane to the horizon.
bpy.ops.mesh.primitive_plane_add(size=20000, location=(0, 0, -0.6)); far = bpy.context.object; far.data.materials.append(sm)

# ---------- Headlands (dark hills in haze) ----------
def hill(loc, size, seed):
    from mathutils import noise
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=90, size=2, location=loc)
    o = bpy.context.object; me = o.data
    m = max(abs(v.co.x) for v in me.vertices)
    for v in me.vertices:
        x, y = v.co.x / m, v.co.y / m
        r = min(1.0, (x * x + y * y) ** 0.5)
        n = noise.fractal(Vector((x * 3 + seed * 7, y * 3, 0)), 0.6, 2.0, 5)
        v.co = (x * size[0] / 2, y * size[1] / 2, max(0.0, size[2] * (1 - r ** 1.3) * (0.88 + 0.15 * n)))
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(LAND)
LAND = mat('land', (0.06, 0.07, 0.035), 0.9); haze(LAND, 1400)
hill((-SPAN * 1.25, 120, -20), (520, 700, 260), 1)
hill((SPAN * 1.3, 260, -20), (560, 800, 200), 2)
hill((150, 2600, -30), (2600, 900, 380), 3)

# ---------- Low fog: thin volume slab over the water ----------
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 600, 22)); fog = bpy.context.object; fog.scale = (5000, 5000, 44)
fm = bpy.data.materials.new('fog'); fm.use_nodes = True; fn = fm.node_tree
fn.nodes.remove(fn.nodes['Principled BSDF'])
vol = fn.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = float(__import__('os').environ.get('FOG','0.0005')); vol.inputs['Color'].default_value = (1, 0.92, 0.85, 1)
fn.links.new(vol.outputs[0], fn.nodes['Material Output'].inputs['Volume'])
fog.data.materials.append(fm)
fog.hide_render = True

# ---------- Sky + golden-hour sun, low and ahead of the camera ----------
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
nt = wd.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
SUN_EL, SUN_ROT = math.radians(5.5), math.radians(25)
sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_ROT
try: sky.air_density = 1.6; sky.aerosol_density = 3.0
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.5
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.color = (1.0, 0.72, 0.45); sun.data.angle = math.radians(1.0)
sun.rotation_euler = (math.radians(90) - SUN_EL, 0, SUN_ROT + math.radians(180) - math.radians(90))
# Blender sky: sun_rotation 0 = +Y? Aim the lamp from the sky direction instead.
sd = Vector((math.sin(SUN_ROT) * math.cos(SUN_EL), math.cos(SUN_ROT) * math.cos(SUN_EL), math.sin(SUN_EL)))
sun.rotation_euler = (-sd).to_track_quat('-Z', 'Y').to_euler()

# ---------- Car + wings ----------
before = set(sc.objects)
bpy.ops.import_scene.gltf(filepath='/tmp/bl/hypercar.glb')
car = bpy.data.objects.new('car', None); sc.collection.objects.link(car)
for o in list(sc.objects):
    if o not in before and o is not car and o.parent is None: o.parent = car
# Shinier paint.
for m in bpy.data.materials:
    if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes and m.name not in ('orange', 'steel', 'concrete', 'sea', 'land', 'fog'):
        b = m.node_tree.nodes['Principled BSDF']
        if b.inputs['Metallic'].default_value < 0.95: b.inputs['Coat Weight'].default_value = 0.8; b.inputs['Coat Roughness'].default_value = 0.03

WING = mat('wing', (0.85, 0.87, 0.9), 0.22, 0.6, coat=0.5)
GLOW = mat('glow', (0.1, 0.5, 0.6), 0.3, emit=((0.25, 0.9, 1.0), 12))
def paint_mat():
    best, score = WING, -1
    for o in car.children_recursive:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if m and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                c = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
                sc_ = c[1] - max(c[0], c[2])
                if sc_ > score: best, score = m, sc_
    print('ACCENT', best.name, score)
    return best
ACCENT = mat('accent', (0.07, 0.32, 0.02), 0.3, 0.5, coat=1.0)
def wing(side):
    # Lofted airfoil wing: swept, tapered, thin; leading third in the car's paint, rest pearl white.
    N, M = 10, 14                      # span stations, points around the section
    root, tip, span, sweep, t0, t1, dihedral = 2.5, 0.85, 3.1, 1.7, 0.20, 0.06, 0.10
    bm = bmesh.new(); rings = []
    for i in range(N + 1):
        u = i / N; c = root + (tip - root) * u; th = t0 + (t1 - t0) * u
        le = 1.25 - sweep * u ** 1.15          # leading edge y (car nose is +y)
        x = side * (span * u); z = dihedral * span * u
        ring = []
        for j in range(M):
            a = 2 * math.pi * j / M; xc = (1 - math.cos(a)) / 2          # 0 at LE .. 1 at TE
            yt = 5 * th * (0.2969 * xc ** 0.5 - 0.126 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)
            zz = yt if math.sin(a) >= 0 else -yt
            ring.append(bm.verts.new((x, le - xc * c, z + zz * c / 1.0 * 0.5 / max(th, 1e-3) * th)))
        rings.append(ring)
    for i in range(N):
        for j in range(M):
            a0, a1, b0, b1 = rings[i][j], rings[i][(j + 1) % M], rings[i + 1][j], rings[i + 1][(j + 1) % M]
            f = bm.faces.new((a0, a1, b1, b0) if side > 0 else (a0, b0, b1, a1))
            jj = min(j, M - j); f.material_index = 1 if jj <= 3 else 0
    bm.faces.new(rings[0][::-1] if side > 0 else rings[0]); bm.faces.new(rings[-1] if side > 0 else rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('wing'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('wing', me); sc.collection.objects.link(o); o.data.materials.append(WING); o.data.materials.append(ACCENT)
    for p in me.polygons: p.use_smooth = True
    o.location = (side * 0.9, -0.1, 0.42); o.parent = car
    # LED strip along the leading edge
    pts = [Vector((side * span * u, 1.25 - sweep * u ** 1.15 + 0.01, dihedral * span * u)) for u in (0.04, 1.0)]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=1.0)
    g = bpy.context.object; g.data.materials.append(GLOW)
    a3 = pts[0] + o.location; b3 = pts[1] + o.location
    g.location = (a3 + b3) / 2; g.scale = (1, 1, (b3 - a3).length); g.rotation_euler = (b3 - a3).to_track_quat('Z', 'Y').to_euler(); g.parent = car
    # Swept winglet at the tip
    bm = bmesh.new(); tipy = 1.25 - sweep; base = Vector((side * span, tipy, dihedral * span)) + o.location
    q = [base + Vector(v) for v in ((0, 0, 0), (0, -tip, 0), (side * 0.12, -tip - 0.15, 0.62), (side * 0.12, -tip * 0.45, 0.62))]
    f = bm.faces.new([bm.verts.new(v) for v in q]); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(side * 0.05, 0, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    me2 = bpy.data.meshes.new('winglet'); bm.to_mesh(me2); bm.free()
    wl = bpy.data.objects.new('winglet', me2); sc.collection.objects.link(wl); wl.data.materials.append(ACCENT); wl.parent = car
    bv = wl.modifiers.new('b', 'BEVEL'); bv.width = 0.02; bv.segments = 2
wing(1); wing(-1)
# Thruster glow at the back.
for s in (-0.45, 0.45):
    t = box('thr', (s, -2.35, 0.55), (0.35, 0.05, 0.18), GLOW, car)

# ---------- Flight + camera (shots) ----------
SHOT = args[4] if len(args) > 4 else 'A'
fps = 30
XF = -250.0          # flight line, 70 m inside the left tower
sc.frame_start = 1
def key(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
def linear(o):
    try:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    except Exception:
        try:
            for l in o.animation_data.action.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        except Exception as e: print('interp', e)
R = math.radians
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 20000; cam.data.dof.use_dof = True; cam.data.dof.focus_object = car; cam.data.dof.aperture_fstop = 8
aim = bpy.data.objects.new('aim', None); sc.collection.objects.link(aim)
tr = cam.constraints.new('TRACK_TO'); tr.target = aim; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
rig = bpy.data.objects.new('rig', None); sc.collection.objects.link(rig)
HEAD = R(180)   # nose toward -Y: flying out from under the bridge toward the camera side
if SHOT == 'A':   # hero: camera just ahead of the car, bridge behind; car overtakes the camera
    FR = 75
    key(car, 1, (XF, 40, 16), (R(-3), R(-7), HEAD)); key(car, FR, (XF + 1, -105, 12), (R(2), R(5), HEAD))
    rig.constraints.new('COPY_LOCATION').target = car
    cam.parent = rig; cam.data.lens = 24
    key(cam, 1, (2.0, -12.5, -0.8)); key(cam, FR, (10.0, 0.5, 1.2))
    aim.parent = rig; key(aim, 1, (0, 0, 2.2)); key(aim, FR, (0, -1, 1.2))
elif SHOT == 'B':  # chase just behind, deck sweeping overhead
    FR = 60
    key(car, 1, (XF, 70, 22), (0, R(-5), HEAD)); key(car, FR, (XF + 1, -80, 20), (0, R(6), HEAD))
    rig.constraints.new('COPY_LOCATION').target = car
    cam.parent = rig; cam.data.lens = 18
    key(cam, 1, (3.5, 11, -1.0)); key(cam, FR, (-2.5, 9, -0.5))
    aim.parent = rig; key(aim, 1, (0, -12, 4)); key(aim, FR, (0, -12, 3))
elif SHOT == 'C':  # side tracking with the tower behind
    FR = 60
    key(car, 1, (XF, 60, 18), (0, R(-14), HEAD)); key(car, FR, (XF - 4, -60, 21), (0, R(-6), HEAD))
    rig.constraints.new('COPY_LOCATION').target = car
    cam.parent = rig; cam.data.lens = 28
    key(cam, 1, (15, 6, 1.5)); key(cam, FR, (14, -4, 3.0))
    aim.parent = rig; key(aim, 1, (-2, -2, 1.5)); key(aim, FR, (-2, 1, 1.5))
else:              # D: flyby past a camera on the water, tower behind
    FR = 60
    key(car, 1, (XF, 110, 22), (0, R(-6), HEAD)); key(car, FR, (XF + 2, -95, 12), (0, R(10), HEAD))
    cam.location = (XF + 40, -125, 6); cam.data.lens = 30
    aim.parent = car; aim.location = (0, 0, 4)
linear(car); linear(cam) if cam.animation_data else None; linear(aim) if aim.animation_data else None
sc.frame_end = FR
if SHOT == 'D': sc.frame_start = 28

r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.volume_step_rate = 4.0; sc.cycles.max_bounces = 6; sc.cycles.volume_bounces = 0
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(RES * 100)
r.use_motion_blur = True; r.motion_blur_shutter = 0.5; r.fps = fps
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.6
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93
if MODE == 'dbg':
    sc.frame_set(FR // 2); dg = bpy.context.evaluated_depsgraph_get()
    print('CAM', cam.matrix_world.translation, 'CAR', car.matrix_world.translation, 'world', sc.world.node_tree.nodes.keys())
    import time
    for o in sc.objects:
        if o.type=='MESH':
            ev=o.evaluated_get(dg); bb=[ev.matrix_world @ Vector(c) for c in ev.bound_box]
            mn=Vector([min(c[i] for c in bb) for i in range(3)]); mx=Vector([max(c[i] for c in bb) for i in range(3)])
            p=cam.matrix_world.translation
            if all(mn[i]<=p[i]<=mx[i] for i in range(3)): print('INSIDE', o.name, mn, mx)
    sys.exit(0)
if MODE == 'one' or MODE == 'many':
    frames = [FR // 2] if MODE == 'one' else [1, FR // 2, FR]
    for f in frames:
        sc.frame_set(f); r.filepath = '/tmp/bl/br_%s_%03d.jpg' % (SHOT, f); bpy.ops.render.render(write_still=True)
else:
    r.filepath = '/tmp/bl/shot%s/f' % SHOT; bpy.ops.render.render(animation=True)
