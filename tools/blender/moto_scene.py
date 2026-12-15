"""World Drive Reel shots rendered in Blender (Cycles, CPU, headless bpy): the game's sport bike, with the game's
Blender rider figure posed on it, carving a cliff road above the sea at golden hour. Generic coast (cliff road,
rock arch, sea stacks), all modelled here: no map data, no outside models.

Setup (once per container; see bridge_scene.py for the bpy venv):
  npx -y @gltf-transform/cli@4 copy  ../Neptune-digital-twin/drive/public/cars/sport-bike.glb /tmp/bl/sport-bike-q.glb
  npx -y @gltf-transform/cli@4 dequantize /tmp/bl/sport-bike-q.glb /tmp/bl/sport-bike.glb
  npx -y @gltf-transform/cli@4 copy  ../Neptune-digital-twin/drive/public/rides/figure.glb /tmp/bl/fig-q.glb
  npx -y @gltf-transform/cli@4 dequantize /tmp/bl/fig-q.glb /tmp/bl/figure.glb
Usage:  ~/bl/bin/python tools/blender/moto_scene.py -- <anim|many|one> <res 0..1> <samples> <A|B|C|D>
  many = 3 stills per shot to /tmp/bl/moto/m_<shot>_NNN.jpg; anim = frames to /tmp/bl/moto/shot<shot>/fNNNN.jpg
The rider is posed like the game's (src/drive-app/cars.js sport-bike rider: hips at the seat, hands on the bars,
feet on the pegs) with IK on the figure's own bones; the bike leans into each bend as atan(v^2 k / g).
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, noise
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = args[0] if args else 'many'
RES = float(args[1]) if len(args) > 1 else 0.25
SPP = int(args[2]) if len(args) > 2 else 16
SHOT = args[3] if len(args) > 3 else 'A'
OUT = os.environ.get('OUT', '/tmp/bl/moto')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
R = math.radians

# ---------- materials ----------
HAZE = (0.98, 0.70, 0.48)
def haze(m, dist):
    nt = m.node_tree; out = nt.nodes['Material Output']
    src = out.inputs['Surface'].links[0].from_socket
    cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'DIVIDE'; mr.inputs[1].default_value = -dist
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*HAZE, 1); em.inputs[1].default_value = 1.1
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cd.outputs['View Distance'], mr.inputs[0]); nt.links.new(mr.outputs[0], ex.inputs[0]); nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])

def mat(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m

def rock_mat(name, rock=(0.13, 0.092, 0.068), grass=(0.085, 0.08, 0.03), scale=1.0, hz=1600):
    """Layered rock on steep faces (strata, cracks, colour noise), dry scrub on the flats."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.88
    tc = nt.nodes.new('ShaderNodeTexCoord'); V_ = tc.outputs['Object']
    def tex(kind, sc_, **kw):
        n = nt.nodes.new(kind); n.inputs['Scale'].default_value = sc_ * scale
        for k, v in kw.items(): n.inputs[k].default_value = v
        L.new(V_, n.inputs['Vector']); return n
    big = tex('ShaderNodeTexNoise', 0.04, Detail=6)
    mid = tex('ShaderNodeTexNoise', 0.6, Detail=10, Roughness=0.6)
    fine = tex('ShaderNodeTexNoise', 6.0, Detail=6)
    crk = tex('ShaderNodeTexVoronoi', 0.9); crk.feature = 'DISTANCE_TO_EDGE'
    dn = tex('ShaderNodeTexNoise', 1.2, Detail=4); vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = (0.6, 0.6, 0.6)
    L.new(dn.outputs['Color'], vm.inputs[0]); L.new(V_, vm.inputs[2]); L.new(vm.outputs[0], crk.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 0.09 * scale
    wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 4; L.new(V_, wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].color = (rock[0] * 0.55, rock[1] * 0.55, rock[2] * 0.6, 1); e[1].color = (rock[0] * 1.35, rock[1] * 1.3, rock[2] * 1.25, 1)
    e.new(0.5).color = (rock[0] * 0.9, rock[1] * 0.75, rock[2] * 0.6, 1)
    cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'MULTIPLY_ADD'; L.new(wv.outputs['Fac'], cm.inputs[0]); cm.inputs[1].default_value = 0.45; L.new(mid.outputs['Fac'], cm.inputs[2])
    L.new(cm.outputs[0], cr.inputs['Fac'])
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; L.new(big.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = 0.5; L.new(sep.outputs['Z'], add.inputs[2])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.95; mr.inputs['From Max'].default_value = 1.05; L.new(add.outputs[0], mr.inputs['Value'])
    gc = nt.nodes.new('ShaderNodeValToRGB'); gc.color_ramp.elements[0].color = (grass[0] * 0.6, grass[1] * 0.6, grass[2] * 0.5, 1); gc.color_ramp.elements[1].color = (grass[0] * 1.8, grass[1] * 1.55, grass[2] * 1.2, 1)
    L.new(fine.outputs['Fac'], gc.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(mr.outputs[0], mix.inputs['Factor']); L.new(cr.outputs['Color'], mix.inputs[6]); L.new(gc.outputs['Color'], mix.inputs[7])
    # darken the cracks
    cd = nt.nodes.new('ShaderNodeMapRange'); cd.inputs['From Min'].default_value = 0.0; cd.inputs['From Max'].default_value = 0.05; cd.inputs['To Min'].default_value = 0.72
    L.new(crk.outputs['Distance'], cd.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    L.new(mix.outputs[2], mul.inputs[6]); L.new(cd.outputs['Result'], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs['Base Color'])
    bh = nt.nodes.new('ShaderNodeMath'); bh.operation = 'MULTIPLY_ADD'; L.new(crk.outputs['Distance'], bh.inputs[0]); bh.inputs[1].default_value = 1.2; L.new(mid.outputs['Fac'], bh.inputs[2])
    bh2 = nt.nodes.new('ShaderNodeMath'); bh2.operation = 'MULTIPLY_ADD'; L.new(fine.outputs['Fac'], bh2.inputs[0]); bh2.inputs[1].default_value = 0.3; L.new(bh.outputs[0], bh2.inputs[2])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.9; bp.inputs['Distance'].default_value = 0.25
    L.new(bh2.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    haze(m, hz)
    return m

LAND = rock_mat('land')
STACK = rock_mat('stack', rock=(0.15, 0.10, 0.07), scale=0.7, hz=1800)

# ---------- the road: centreline as x = xc(y) ----------
def xc(y): return 30 * math.sin(y / 60.0) + 6 * math.sin(y / 23.0 + 1)
def zr(y): return 46 + 5 * math.sin(y / 140.0)
def dxc(y, e=0.05): return (xc(y + e) - xc(y - e)) / (2 * e)
HALF = 4.2          # road half width (asphalt)
SHELF = 6.5         # flat shoulder each side
Y0, Y1 = -60.0, 820.0

def H(x, y):
    d = x - xc(y); z0 = zr(y)
    n = noise.fractal(Vector((x * 0.035, y * 0.035, 0.3)), 0.6, 2.1, 5)
    n2 = noise.fractal(Vector((x * 0.12, y * 0.12, 4.1)), 0.55, 2.0, 3)
    if abs(d) <= SHELF: return z0 - 0.05
    if d > 0:   # inland: steep rock rising to a rolling top
        t = d - SHELF
        bank = min(t, 3.0) * 0.5
        u = max(0.0, t - 3.0)
        rise = bank + 150 * (1 - math.exp(-u / 55.0)) + 0.1 * u
        return z0 + rise * (0.88 + 0.14 * n) + 2.0 * n2 * min(1, t / 8)
    t = -d - SHELF   # seaward: a short scrub verge, then the cliff down to the sea
    verge = min(t, 3.0) * 0.35
    drop = max(0.0, t - 3.0)
    z = z0 - verge - (z0 + 6) * (1 - math.exp(-drop / (9 + 5 * n))) - 0.04 * drop
    return z + 2.0 * n2 * min(1, t / 5)

def terrain(x0, x1, y0, y1, step):
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    bm = bmesh.new(); vs = []
    for j in range(ny):
        y = y0 + j * step
        for i in range(nx):
            x = x0 + i * step
            vs.append(bm.verts.new((x, y, H(x, y))))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            bm.faces.new((vs[a], vs[a + 1], vs[a + nx + 1], vs[a + nx]))
    me = bpy.data.meshes.new('land'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('land', me); sc.collection.objects.link(o); o.data.materials.append(LAND)
    return o
LANDO = terrain(-150, 260, Y0, Y1, 1.6)

# Scrub: low bushes scattered where the slope lets them grow (a vertex-group density map).
BUSH = bpy.data.materials.new('bush'); BUSH.use_nodes = True; _bn = BUSH.node_tree
_bb = _bn.nodes['Principled BSDF']; _bb.inputs['Roughness'].default_value = 0.8
_oi = _bn.nodes.new('ShaderNodeObjectInfo'); _cr = _bn.nodes.new('ShaderNodeValToRGB')
_cr.color_ramp.elements[0].color = (0.035, 0.05, 0.015, 1); _cr.color_ramp.elements[1].color = (0.09, 0.085, 0.03, 1)
_bn.links.new(_oi.outputs['Random'], _cr.inputs['Fac']); _bn.links.new(_cr.outputs['Color'], _bb.inputs['Base Color'])
_bb.inputs['Subsurface Weight'].default_value = 0.1
haze(BUSH, 1600)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, -500))
bush = bpy.context.object; bush.name = 'bush'
for v in bush.data.vertices:
    n_ = noise.noise(v.co * 2.3); v.co *= 0.75 + 0.35 * n_
    v.co.z = v.co.z * 0.6 + 0.25
for pg in bush.data.polygons: pg.use_smooth = True
bush.data.materials.append(BUSH)
vg = LANDO.vertex_groups.new(name='scrub')
LANDO.data.calc_normals_split() if hasattr(LANDO.data, 'calc_normals_split') else None
for v in LANDO.data.vertices:
    d = v.co.x - xc(v.co.y)
    if abs(d) < SHELF + 0.8 or v.co.z < 3: continue
    nz = v.normal.z
    w = max(0.0, min(1.0, (nz - 0.45) / 0.3)) * (0.5 + 0.5 * noise.noise(Vector((v.co.x * 0.04, v.co.y * 0.04, 2))))
    if w > 0.02: vg.add([v.index], w, 'REPLACE')
ps = LANDO.modifiers.new('scrub', 'PARTICLE_SYSTEM').particle_system
pst = ps.settings; pst.type = 'HAIR'; pst.use_advanced_hair = True; pst.count = int(os.environ.get('BUSHES', '60000')); pst.hair_length = 1
pst.render_type = 'OBJECT'; pst.instance_object = bush; pst.particle_size = 0.7; pst.size_random = 0.7
pst.use_rotations = True; pst.rotation_mode = 'NOR'; pst.phase_factor_random = 2.0
ps.vertex_group_density = 'scrub'
bush.hide_render = False

# Road ribbon with UVs in metres (u along, v across) for the markings.
ROAD = bpy.data.materials.new('road'); ROAD.use_nodes = True; nt = ROAD.node_tree; L = nt.links
b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.62
uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
def m_(op, a=None, bb=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    if a is not None:
        if isinstance(a, float): n.inputs[0].default_value = a
        else: L.new(a, n.inputs[0])
    if bb is not None:
        if isinstance(bb, float): n.inputs[1].default_value = bb
        else: L.new(bb, n.inputs[1])
    return n.outputs[0]
av = m_('ABSOLUTE', sp.outputs['Y'])
centre = m_('LESS_THAN', av, 0.09)
dash = m_('LESS_THAN', m_('FRACT', m_('DIVIDE', sp.outputs['X'], 9.0)), 0.45)
cdash = m_('MULTIPLY', centre, dash)
edge = m_('LESS_THAN', m_('ABSOLUTE', m_('SUBTRACT', av, HALF - 0.35)), 0.09)
paint = m_('MAXIMUM', cdash, edge)
an = nt.nodes.new('ShaderNodeTexNoise'); an.inputs['Scale'].default_value = 3.0; an.inputs['Detail'].default_value = 10
tc = nt.nodes.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], an.inputs['Vector'])
ar = nt.nodes.new('ShaderNodeValToRGB'); ar.color_ramp.elements[0].color = (0.018, 0.018, 0.019, 1); ar.color_ramp.elements[1].color = (0.06, 0.058, 0.055, 1)
L.new(an.outputs['Fac'], ar.inputs['Fac'])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(paint, mx.inputs['Factor']); L.new(ar.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (0.75, 0.74, 0.7, 1)
L.new(mx.outputs[2], b.inputs['Base Color'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.1; bp.inputs['Distance'].default_value = 0.01
an2 = nt.nodes.new('ShaderNodeTexNoise'); an2.inputs['Scale'].default_value = 60; L.new(tc.outputs['Object'], an2.inputs['Vector'])
L.new(an2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
haze(ROAD, 1600)

def frame_at(y):
    """Point on the centreline, unit forward and right vectors."""
    p = Vector((xc(y), y, zr(y)))
    f = Vector((dxc(y), 1.0, (zr(y + 0.05) - zr(y - 0.05)) / 0.1)).normalized()
    r = Vector((f.y, -f.x, 0)).normalized()
    return p, f, r

def ribbon(name, offs, m, step=1.0, z=0.0, uv=True):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); rows = []; u = 0.0; prev = None
    y = Y0
    while y <= Y1:
        p, f, r = frame_at(y)
        if prev is not None: u += (p - prev).length
        prev = p
        rows.append(([bm.verts.new(p + r * o + Vector((0, 0, z if not isinstance(z, list) else z[k]))) for k, o in enumerate(offs)], u))
        y += step
    for (ra, ua), (rb, ub) in zip(rows, rows[1:]):
        for k in range(len(offs) - 1):
            f = bm.faces.new((ra[k], ra[k + 1], rb[k + 1], rb[k]))
            if uv:
                for lp, (uu, vv) in zip(f.loops, ((ua, offs[k]), (ua, offs[k + 1]), (ub, offs[k + 1]), (ub, offs[k]))): lp[uvl].uv = (uu, vv)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    return o
ribbon('road', [-HALF, -HALF / 2, 0, HALF / 2, HALF], ROAD, step=0.8, z=0.012)
GRAVEL = rock_mat('gravel', rock=(0.10, 0.09, 0.08), grass=(0.09, 0.085, 0.07), scale=14.0)
ribbon('shoulderL', [-SHELF - 0.3, -HALF], GRAVEL, step=1.0, z=0.0, uv=False)
ribbon('shoulderR', [HALF, SHELF + 0.3], GRAVEL, step=1.0, z=0.0, uv=False)

# Guardrail on the sea side: steel posts and a W-beam ribbon.
STEEL = mat('steel', (0.55, 0.56, 0.57), 0.35, 0.9); haze(STEEL, 1600)
ribbon('rail', [0, 0.0001], STEEL, step=1.0, z=[0.55, 0.88], uv=False) if False else None
bm = bmesh.new(); rows = []
y = Y0
while y <= Y1:
    p, f, r = frame_at(y); base = p + r * (-SHELF + 0.6)
    rows.append([bm.verts.new(base + Vector((0, 0, h)) + r * dd) for h, dd in ((0.52, 0.0), (0.62, -0.08), (0.72, 0.0), (0.82, -0.08), (0.9, 0.0))])
    y += 1.0
for ra, rb in zip(rows, rows[1:]):
    for k in range(4): bm.faces.new((ra[k], ra[k + 1], rb[k + 1], rb[k]))
y = Y0
while y <= Y1:
    p, f, r = frame_at(y); base = p + r * (-SHELF + 0.72)
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(base + Vector((0, 0, 0.42))) @ Matrix.Rotation(-math.atan2(f.x, f.y), 4, 'Z') @ Matrix.Diagonal((0.12, 0.12, 0.86, 1)))
    y += 4.0
me = bpy.data.meshes.new('rail'); bm.to_mesh(me); bm.free()
rail = bpy.data.objects.new('rail', me); sc.collection.objects.link(rail); rail.data.materials.append(STEEL)
rail.modifiers.new('s', 'SOLIDIFY').thickness = 0.02

# Reflector posts on the inland edge.
WHITE = mat('post', (0.8, 0.8, 0.78), 0.5); haze(WHITE, 1600)
bm = bmesh.new(); y = Y0 + 2
while y <= Y1:
    p, f, r = frame_at(y); base = p + r * (SHELF - 0.5)
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(base + Vector((0, 0, 0.5))) @ Matrix.Rotation(-math.atan2(f.x, f.y), 4, 'Z') @ Matrix.Diagonal((0.1, 0.1, 1.0, 1)))
    y += 25.0
me = bpy.data.meshes.new('posts'); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new('posts', me); sc.collection.objects.link(o); o.data.materials.append(WHITE)

# ---------- rocks: arch over the road, sea stacks ----------
def rocky(o, strength=2.0, size=6.0, voxel=0.6, seed=0):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    rm = o.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel
    tex = bpy.data.textures.new('rk%d' % seed, 'VORONOI'); tex.noise_scale = size; tex.distance_metric = 'DISTANCE'
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tex; d.strength = strength; d.mid_level = 0.6; d.texture_coords = 'GLOBAL'
    tex2 = bpy.data.textures.new('rc%d' % seed, 'CLOUDS'); tex2.noise_scale = size * 0.35; tex2.noise_depth = 4
    d2 = o.modifiers.new('d2', 'DISPLACE'); d2.texture = tex2; d2.strength = strength * 0.6; d2.texture_coords = 'GLOBAL'
    sm = o.modifiers.new('s', 'SMOOTH'); sm.iterations = 2; sm.factor = 0.5
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.clear(); o.data.materials.append(STACK)
    o.select_set(False)
    return o

AY = 300.0
def arch():
    p, f, r = frame_at(AY)
    bm = bmesh.new(); rings = []; NS, NC = 40, 20
    for i in range(NS + 1):
        u = i / NS
        lat = 18 - 36 * u                                     # inland foot -> seaward foot
        hgt = 14.5 * (1 - (2 * u - 1) ** 2) ** 0.6 - (0 if u < 0.6 else 70 * (u - 0.6) ** 1.6)
        c = p + r * lat + Vector((0, 0, hgt - 3))
        rad_f = 7.5 + 6 * abs(2 * u - 1) ** 3                 # along the road
        rad_z = 3.6 + 5 * abs(2 * u - 1) ** 3
        tang = (r * -36 + Vector((0, 0, 1)) * (14.5 * 0.6 * 2 * (1 - 2 * u))).normalized()
        nrm = tang.cross(f).normalized()
        ring = []
        for k in range(NC):
            a = 2 * math.pi * k / NC
            ring.append(bm.verts.new(c + f * math.cos(a) * rad_f + nrm * math.sin(a) * rad_z))
        rings.append(ring)
    for i in range(NS):
        for k in range(NC):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % NC], rings[i + 1][(k + 1) % NC], rings[i + 1][k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('arch'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('arch', me); sc.collection.objects.link(o)
    return rocky(o, strength=1.6, size=4.0, voxel=0.45, seed=1)
arch()
def stack(x, y, h, rx, ry, seed):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1, depth=1, location=(x, y, h / 2 - 8))
    o = bpy.context.object; o.scale = (rx, ry, h + 16)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5], cuts=8)
    for v in bm.verts:
        t = v.co.z + 0.5; k = 1.0 - 0.35 * t + 0.25 * math.sin(t * 7 + seed)
        v.co.x *= k; v.co.y *= k
    bm.to_mesh(o.data); bm.free()
    bpy.ops.object.transform_apply(scale=True)
    return rocky(o, strength=3.0, size=9.0, voxel=1.0, seed=seed)
for i, (dx, y, h, rx, ry) in enumerate(((-70, 130, 48, 14, 11), (-120, 205, 70, 20, 16), (-62, 520, 40, 11, 13), (-150, 600, 85, 24, 19), (-95, 700, 55, 15, 12), (-200, 380, 60, 22, 18), (-58, 380, 26, 8, 9))):
    stack(xc(y) + dx, y, h, rx, ry, i + 2)

# ---------- sea + far headlands ----------
bpy.ops.mesh.primitive_plane_add(size=2)
sea = bpy.context.object
oc = sea.modifiers.new('ocean', 'OCEAN'); oc.geometry_mode = 'GENERATE'; oc.size = 4; oc.spatial_size = 100; oc.repeat_x = 6; oc.repeat_y = 10; oc.resolution = 9
oc.wave_scale = 1.5; oc.choppiness = 1.3; oc.wind_velocity = 15; oc.use_foam = False
sea.location = (-480, -100, 0)
sm = bpy.data.materials.new('sea'); sm.use_nodes = True; snt = sm.node_tree
sb = snt.nodes['Principled BSDF']; sb.inputs['Base Color'].default_value = (0.006, 0.035, 0.05, 1); sb.inputs['Roughness'].default_value = 0.07
stc = snt.nodes.new('ShaderNodeTexCoord'); nz = snt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.5; nz.inputs['Detail'].default_value = 10
sbp = snt.nodes.new('ShaderNodeBump'); sbp.inputs['Strength'].default_value = 0.4
snt.links.new(stc.outputs['Object'], nz.inputs['Vector']); snt.links.new(nz.outputs['Fac'], sbp.inputs['Height']); snt.links.new(sbp.outputs['Normal'], sb.inputs['Normal'])
sea.data.materials.append(sm)
bpy.ops.mesh.primitive_plane_add(size=30000, location=(0, 0, -0.5)); bpy.context.object.data.materials.append(sm)
# surf line along the cliff foot
FOAM = mat('foam', (0.85, 0.87, 0.88), 0.7); haze(FOAM, 1800)

FAR = rock_mat('far', rock=(0.10, 0.08, 0.06), grass=(0.06, 0.06, 0.025), scale=0.05, hz=900)
def hill(loc, size, seed):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80, size=2, location=loc)
    o = bpy.context.object; me = o.data
    for v in me.vertices:
        x, y = v.co.x, v.co.y; rr = min(1.0, (x * x + y * y) ** 0.5)
        n = noise.fractal(Vector((x * 3 + seed * 7, y * 3, 0)), 0.6, 2.0, 5)
        v.co = (x * size[0] / 2, y * size[1] / 2, max(0.0, size[2] * (1 - rr ** 1.4) * (0.85 + 0.2 * n)))
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(FAR)
hill((60, 1700, -15), (1300, 900, 330), 1)
hill((-500, 2600, -15), (1600, 900, 260), 2)
hill((-200, -1500, -15), (1500, 900, 300), 3)
hill((-1400, 900, -15), (700, 500, 140), 4)

# ---------- sky + sun: low over the sea, behind the riders' start ----------
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wnt = wd.node_tree; sky = wnt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
SUN_EL, SUN_AZ = R(6.0), R(float(os.environ.get('SUN_AZ', '205')))   # azimuth from +Y toward +X
sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_AZ
try: sky.air_density = 1.6; sky.aerosol_density = 3.0
except Exception: pass
wnt.links.new(sky.outputs[0], wnt.nodes['Background'].inputs[0]); wnt.nodes['Background'].inputs[1].default_value = 0.5
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.4; sun.data.color = (1.0, 0.74, 0.47); sun.data.angle = R(1.0)
sd = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
sun.rotation_euler = (-sd).to_track_quat('-Z', 'Y').to_euler()

# ---------- bike + rider ----------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moto_rider import load_bike
bike, wheels, arm = load_bike()
for m in bpy.data.materials:
    nm = m.name.split('.')[0]
    if nm in ('Fairing_Material',) and m.use_nodes:
        bb = m.node_tree.nodes.get('Principled BSDF')
        if bb: bb.inputs['Coat Weight'].default_value = 1.0; bb.inputs['Coat Roughness'].default_value = 0.03; bb.inputs['Roughness'].default_value = 0.25

# ---------- motion ----------
fps = 30; V = float(os.environ.get('V', '31'))   # m/s (~110 km/h)
LANE = 1.9
def bike_at(y):
    p, f, r = frame_at(y)
    yaw = -math.atan2(f.x, f.y)
    e = 0.5; ya = -math.atan2(dxc(y + e), 1.0); yb = -math.atan2(dxc(y - e), 1.0)
    k = (ya - yb) / (2 * e)                   # yaw per metre (+ = turning left)
    roll = -math.atan(V * V * k / 9.81)       # lean into the turn
    roll = max(-R(48), min(R(48), roll))
    return p + r * LANE, f, r, yaw, roll
def key(o, fr, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=fr)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=fr)
for w in wheels.values(): w.rotation_mode = 'XYZ'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 30000; cam.data.clip_start = 0.1
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
aim = bpy.data.objects.new('aim', None); sc.collection.objects.link(aim)
tr = cam.constraints.new('TRACK_TO'); tr.target = aim; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
cam.data.dof.focus_object = aim

SH = {  # y start, frames, lens, camera(fr 0..1) -> (forward, right, up) offsets from the bike / or fixed, aim offset
    'A': dict(y0=118, n=60, lens=24),
    'B': dict(y0=AY - 36, n=54, lens=21),
    'C': dict(y0=420, n=54, lens=28),
    'D': dict(y0=578, n=48, lens=26),
}[SHOT]
y0, N = SH['y0'], SH['n']; cam.data.lens = SH['lens']
roll_cam = 0.0
for i in range(N + 1):
    fr = i + 1; t = i / N
    y = y0 + V * i / fps
    pos, f, r, yaw, roll = bike_at(y)
    key(bike, fr, pos, (0, roll, yaw))
    dist = V * i / fps
    for nm, w in wheels.items():
        rad = 0.31 if 'rear' in nm else 0.30
        key(w, fr, None, (-dist / rad, 0, 0))
    up = Vector((0, 0, 1))
    if SHOT == 'A':     # hero: low, ahead, the bike overtakes the camera's slow retreat
        cpos = pos + f * (3.4 - 3.0 * t) + r * (3.6 - 0.4 * t) + up * (0.5 + 0.1 * t)
        apos = pos + up * 0.75 + f * 0.3
    elif SHOT == 'B':   # chase under the arch, a little right and above
        cpos = pos + f * -3.7 + r * (1.0 - 1.6 * t) + up * (1.3 + 0.25 * t)
        apos = pos + f * 6 + up * 1.0
    elif SHOT == 'C':   # side track from the sea side, cliff wall behind
        cpos = pos + f * (2.5 - 5.0 * t) + r * 6.5 + up * (3.2 - 0.6 * t)
        apos = pos + up * 0.6 + r * -1.0
    else:               # D: fixed camera out past the guardrail, above the drop; bike sweeps by, cliff behind
        if i == 0:
            yc = y0 + V * N / fps * 0.5
            pc, fc, rc = frame_at(yc)[:3]
            CAMFIX = pc + rc * -(SHELF - 0.6) + up * 1.4
        cpos = CAMFIX
        apos = pos + up * 0.7
    key(cam, fr, cpos); key(aim, fr, apos)
sc.frame_start, sc.frame_end = 1, N + 1

r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(RES * 100)
r.use_motion_blur = True; r.motion_blur_shutter = 0.5; r.fps = fps
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.5'))
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93
os.makedirs(OUT, exist_ok=True)
if MODE in ('one', 'many'):
    frames = [int(os.environ.get('FRAME', N // 2 + 1))] if MODE == 'one' else [1, N // 2 + 1, N + 1]
    for fr in frames:
        sc.frame_set(fr); r.filepath = '%s/m_%s_%03d.jpg' % (OUT, SHOT, fr); bpy.ops.render.render(write_still=True)
else:
    r.filepath = '%s/shot%s/f' % (OUT, SHOT); bpy.ops.render.render(animation=True)
