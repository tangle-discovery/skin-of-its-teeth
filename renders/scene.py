"""The photograph that is not one: Blender Cycles from our own solids.
python renders/mesh.py; blender -b -P renders/scene.py -- --cam wide --w 480 --spp 32 --out scratch/render/test.png [--seed 1] [--exr] [--save renders/hero.blend]
1 Blender unit = 10 mm.  Everything on the bench that is not the machine (granite plate, rule, dowel, room light) is scenery.  Surface marks (grinding, laminations, wires) are shaders at the true pitch; the shapes are the CAD's."""
import bpy, sys, os, math, argparse, numpy as np
from mathutils import Vector, Matrix, Euler
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); O = R + '/scratch/render/'
a = argparse.ArgumentParser(); a.add_argument('--cam', default='wide'); a.add_argument('--w', type=int, default=480); a.add_argument('--spp', type=int, default=32); a.add_argument('--out', default=O + 'test.png'); a.add_argument('--seed', type=int, default=0); a.add_argument('--exr', action='store_true'); a.add_argument('--save'); a.add_argument('--threads', type=int, default=0); a.add_argument('--crop', default='')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection

# ------------------------------------------------------------------ materials
class N:
    """a small node-tree writer"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.co = s.n('ShaderNodeTexCoord').outputs['Object']
    def n(s, kind, **k):
        q = s.t.nodes.new(kind)
        for i, v in k.items():
            if i.startswith('_'): setattr(q, i[1:], v)
            else: s.set(q.inputs[int(i[1:])] if i[0] == 'i' and i[1:].isdigit() else q.inputs[i.replace('_', ' ')], v)
        return q
    def set(s, sock, v):
        if hasattr(v, 'node'): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, x, y=0.): return s.n('ShaderNodeMath', _operation=op, i0=x, i1=y).outputs[0]
    def noise(s, scale, stretch=(1, 1, 1), detail=3.): return s.n('ShaderNodeTexNoise', Vector=s.n('ShaderNodeMapping', Vector=s.co, Scale=stretch).outputs[0], Scale=scale, Detail=detail).outputs['Fac']
    def ramp(s, f, lo, hi, a0=0., a1=1.): return s.n('ShaderNodeMapRange', Value=f, From_Min=lo, From_Max=hi, To_Min=a0, To_Max=a1).outputs[0]
    def mix(s, f, x, y): q = s.n('ShaderNodeMix', _data_type='RGBA'); s.set(q.inputs[0], f); s.set(q.inputs[6], x); s.set(q.inputs[7], y); return q.outputs[2]
    def finish(s, color, metallic, rough, bumps=(), bevel=.012, coat=0., coat_rough=.1, coat_tint=None):
        b = s.b; s.set(b.inputs['Base Color'], color); s.set(b.inputs['Metallic'], metallic); s.set(b.inputs['Roughness'], rough); s.set(b.inputs['Coat Weight'], coat); b.inputs['Coat Roughness'].default_value = coat_rough
        if coat_tint: b.inputs['Coat Tint'].default_value = coat_tint
        nrm = s.n('ShaderNodeBevel', _samples=3, Radius=bevel).outputs[0] if bevel else None
        for h, dist, strength in bumps:
            q = s.n('ShaderNodeBump', Height=h, Distance=dist, Strength=strength)
            if nrm: s.t.links.new(nrm, q.inputs['Normal'])
            nrm = q.outputs[0]
        if nrm: s.t.links.new(nrm, b.inputs['Normal'])
        return s.m
    def worn(s, r=.03, lo=.06, hi=.22):
        """1 on edges, 0 on faces, broken up by noise: where paint and oxide have gone"""
        g = s.n('ShaderNodeNewGeometry').outputs['Normal']; b = s.n('ShaderNodeBevel', _samples=3, Radius=r).outputs[0]; d = s.n('ShaderNodeVectorMath', _operation='DOT_PRODUCT', i0=g, i1=b).outputs['Value']
        return s.math('MULTIPLY', s.ramp(s.math('SUBTRACT', 1., d), lo*.5, hi*.5), s.ramp(s.noise(6., detail=6.), .38, .55))
    def radius(s): q = s.n('ShaderNodeSeparateXYZ', Vector=s.co); return s.math('SQRT', s.math('ADD', s.math('MULTIPLY', q.outputs[0], q.outputs[0]), s.math('MULTIPLY', q.outputs[1], q.outputs[1]))), q.outputs[2]
def rgb(*c): return (*c, 1.)
def metal(name, col, rough, marks='axial', amount=.25, var=.10, coat=0., bevel=.012):
    """bare metal with tool marks: axial = ground or broached along the axis, turned = rings round it, blast = none"""
    n = N(name); st = dict(axial=(1, 1, .03), turned=(.02, .02, 1), blast=(1, 1, 1))[marks]; f = n.noise(55., st, 4.); g = n.noise(1.3, detail=5.); r = n.math('ADD', n.ramp(g, .3, .7, rough - var*.5, rough + var*.5), n.ramp(f, .3, .7, -.03, .05))
    c = n.mix(n.ramp(g, .3, .75), rgb(*[v*.86 for v in col]), rgb(*col)); wet = n.math('MULTIPLY', n.ramp(n.noise(2.2), .5, .62), coat) if coat else 0.
    return n.finish(c, 1., r, [(f, .004, amount)], coat=wet, coat_rough=.04, bevel=bevel)
def anodised():
    n = N('hard anodised'); r_, z = n.radius(); f = n.noise(60., (.02, .02, 1), 3.); g = n.noise(1.1, detail=6.); p = n.noise(160., detail=2.)
    e = n.worn(.028); k = n.noise(1., (.05, .05, 38.), 5.); q = n.noise(26., (1, .06, .3), 2.)                       # k: turning marks, q: a few handling scratches
    return n.finish(n.mix(e, n.mix(n.ramp(k, .3, .7), rgb(.055, .058, .066), rgb(.090, .094, .104)), rgb(.60, .61, .63)), .75, n.math('ADD', n.ramp(k, .3, .7, .27, .40), n.ramp(g, .35, .7, -.02, .03)), [(k, .006, .40), (f, .003, .30), (n.ramp(q, .69, .73), -.002, .5)], bevel=.02)
def laminated():
    n = N('cobalt-iron sheets'); r_, z = n.radius(); k = n.math('DIVIDE', z, .02); w = n.n('ShaderNodeTexWhiteNoise', _noise_dimensions='1D', W=n.math('FLOOR', k)).outputs['Value']; fr = n.math('FRACT', k); gap = n.math('LESS_THAN', fr, .16); g = n.noise(1.6, detail=4.)
    col = n.mix(gap, n.mix(w, rgb(.30, .31, .335), rgb(.50, .51, .54)), rgb(.05, .045, .04)); return n.finish(col, .95, n.math('ADD', n.ramp(g, .3, .7, .30, .42), n.math('MULTIPLY', w, .1)), [(n.math('MULTIPLY', gap, -1.), .0025, .7)], bevel=.006)
def windings(cut=False):
    n = N('enamelled copper' + (' cut' if cut else '')); r_, z = n.radius(); d = .0516; no = n.n('ShaderNodeSeparateXYZ', Vector=n.n('ShaderNodeTexCoord').outputs['Normal']); po = n.n('ShaderNodeSeparateXYZ', Vector=n.co)
    nr = n.math('ABSOLUTE', n.math('DIVIDE', n.math('ADD', n.math('MULTIPLY', no.outputs[0], po.outputs[0]), n.math('MULTIPLY', no.outputs[1], po.outputs[1])), r_)); rf = n.math('GREATER_THAN', nr, .62)        # faces that look at the axis or away from it: there the turns lie one above the other along z
    q = n.math('ADD', n.math('ADD', n.math('MULTIPLY', z, rf), n.math('MULTIPLY', r_, n.math('SUBTRACT', 1., rf))), n.math('MULTIPLY', n.noise(1.6), .09)); fr = n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', q, d)), .5); h = n.math('SQRT', n.math('MAXIMUM', n.math('SUBTRACT', .25, n.math('MULTIPLY', fr, fr)), 0.))
    w = n.n('ShaderNodeTexWhiteNoise', _noise_dimensions='1D', W=n.math('FLOOR', n.math('DIVIDE', q, d))).outputs['Value']; dark = n.ramp(h, .16, .40)
    col = n.mix(dark, rgb(.035, .010, .004), n.mix(w, rgb(.56, .185, .060), rgb(.76, .30, .11))) if not cut else n.mix(dark, rgb(.10, .03, .012), rgb(.96, .53, .30))
    return n.finish(col, 1., .34 if not cut else .30, [(h, .045, 1.)], bevel=0, coat=.25 if not cut else 0., coat_rough=.08, coat_tint=rgb(.95, .55, .25))
def paint():
    n = N('section paint'); g = n.noise(9., detail=4.); p = n.noise(24., (.12, .12, 2.2), 3.); e = n.worn(.016, .05, .16); return n.finish(n.mix(e, n.mix(n.ramp(g, .3, .7), rgb(.150, .007, .007), rgb(.205, .010, .009)), rgb(.55, .55, .57)), e, n.ramp(g, .3, .7, .34, .46), [(p, .006, .45), (g, .004, .10)], coat=.12, coat_rough=.2, bevel=.008)
def plain(name, col, rough, metallic=0., coat=0.): return N(name).finish(rgb(*col), metallic, rough, coat=coat)
def granite():
    n = N('granite plate'); n.b.inputs['Specular IOR Level'].default_value = .22; v = n.n('ShaderNodeTexVoronoi', Vector=n.co, Scale=16., Randomness=1.); w = n.noise(9., detail=8.); s = n.noise(34., detail=5.); big = n.noise(.10, detail=5.)
    base = n.mix(n.ramp(s, .47, .60), rgb(.006, .0065, .007), rgb(.030, .031, .033)); base = n.mix(n.ramp(w, .60, .70), base, rgb(.038, .038, .039)); base = n.mix(n.math('MULTIPLY', n.ramp(v.outputs['Distance'], .09, .03), n.ramp(n.noise(2.6), .50, .72)), base, rgb(.085, .083, .080))
    wipe = n.noise(.9, (1, .25, 1), 6.); return n.finish(base, 0., n.math('ADD', n.ramp(wipe, .3, .72, .24, .36), n.ramp(big, .3, .7, -.03, .06)), [(s, .002, .10)], bevel=0)
M = dict(anod=anodised(), alu=metal('machined 7075', (.74, .75, .77), .29, 'turned', .35, .04), ti=metal('Ti-6Al-4V', (.53, .49, .455), .33, 'turned', .30, coat=.4), gear=metal('ground case-hardened steel', (.62, .62, .635), .17, 'axial', .30, .10, coat=.9),
    ring=metal('nitrided 31CrMoV9', (.34, .35, .375), .33, 'axial', .30, coat=.6), stator=laminated(), rotor=metal('cobalt-iron bar', (.46, .465, .48), .28, 'turned', .25), coil=windings(), coilcut=windings(True), mag=metal('nickel plate', (.70, .665, .61), .13, 'blast', .08, .08, bevel=0),
    brg=metal('bearing steel', (.68, .685, .70), .15, 'turned', .15, .06, coat=.5, bevel=0), bronze=metal('bronze', (.68, .40, .16), .30, 'turned', .25, bevel=0), black=metal('black oxide', (.045, .045, .05), .34, 'blast', .15, bevel=0), pcb=plain('solder mask', (.01, .10, .035), .30, coat=.5), gauge=plain('polyimide', (.45, .16, .02), .3, coat=.5), paint=paint())
def look(i):
    if i.startswith(('housing', 'output')): return 'anod'
    for k, v in (('plate', 'alu'), ('cover', 'alu'), ('lock', 'alu'), ('encoder', 'pcb'), ('stator', 'stator'), ('coil', 'coil'), ('mag', 'mag'), ('rotor', 'rotor'), ('shaft', 'alu'), ('stage1.sun', 'gear'), ('screw.output', 'black'), ('screw', 'black'), ('dowel', 'brg'), ('gauge', 'gauge'), ('stage2.carrier', 'ti'), ('stage1.ring', 'ring'), ('stage2.ring', 'ring'), ('tube', 'alu')):
        if i.startswith(k): return v
    if 'washer' in i: return 'bronze'
    return 'brg' if any(k in i for k in ('brg', 'pin', 'needles')) else 'gear'

# ------------------------------------------------------------------ the machine
def load(name, only=None, skip=()):
    z = np.load(O + name + '.npz'); e = bpy.data.objects.new(name, None); C.objects.link(e)
    for i in sorted({k.split('|')[0] for k in z.files}):
        if (only and not i.startswith(only)) or (skip and i.startswith(skip)): continue
        v, nr, t, c = (z[f'{i}|{q}'] for q in 'VNTC'); me = bpy.data.meshes.new(i); me.vertices.add(len(v)); me.vertices.foreach_set('co', (v*.1).astype('f4').ravel()); me.loops.add(len(t)*3); me.loops.foreach_set('vertex_index', t.astype('i4').ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(0, len(t)*3, 3, 'i4')); me.polygons.foreach_set('loop_total', np.full(len(t), 3, 'i4'))
        k = look(i); me.materials.append(M[k]); me.materials.append(M[{'coil': 'coilcut', 'stator': 'stator', 'mag': 'mag', 'rotor': 'rotor', 'brg': 'brg'}.get(k, 'paint')]); me.polygons.foreach_set('material_index', c.astype('i4')); me.update(); me.validate(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = bpy.data.objects.new(name + ' ' + i, me); o.parent = e; C.objects.link(o)
    return e
LEN = 5.622
cut = load('open'); cut.matrix_world = Matrix.Translation((3.6, -1.6, LEN)) @ Matrix.Rotation(math.radians(-90 + 108 - 4), 4, 'Z') @ Matrix.Rotation(math.pi, 4, 'X')      # rear up, wedge to the camera
if a.cam == 'wide':
    shut = load('closed', only=('housing', 'cover', 'lock', 'obrg', 'output', 'screw.output', 'screw.cover', 'stage2.carrier', 'stage2.pin', 'plate', 'stage2.planet', 'stage2.ring', 'tube'))
    yaw = math.radians(-32); axis = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi/2, 4, 'X') @ Matrix.Rotation(math.radians(12), 4, 'Z')                                          # lying on its side, output flange to the camera
    shut.matrix_world = Matrix.Translation((-5.5, 1.5, 4.0)) @ axis

# ------------------------------------------------------------------ scenery
def mesh_obj(name, verts, faces, mat): me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(mat); o = bpy.data.objects.new(name, me); C.objects.link(o); return o
B = 46; mesh_obj('surface plate', [(-B, -40, 0), (B, -40, 0), (B, 17, 0), (-B, 17, 0), (-B, -40, -6), (B, -40, -6), (B, 17, -6), (-B, 17, -6)], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], granite())
def rule(loc, ang):
    """a 150 mm steel rule, 19 x 0.9 mm, graduated in millimetres: the thing for scale"""
    from array import array
    W_, H_ = 3040, 380; px = np.ones((H_, W_), 'f4')*1.
    for mm in range(151):
        x = 10 + mm*20; h = 150 if mm % 10 == 0 else 112 if mm % 5 == 0 else 76; px[H_ - h:, x - 2:x + 2] = 0.
        if mm % 1 == 0: px[:(52 if mm % 5 else 80), x - 2:x + 2] = 0.
    im = bpy.data.images.new('rule', W_, H_, float_buffer=False); im.pixels.foreach_set(np.repeat(px.ravel(), 4)); im.pack()
    n = N('steel rule'); tx = n.n('ShaderNodeTexImage', _image=im, Vector=n.n('ShaderNodeTexCoord').outputs['UV']); f = n.noise(40., (.03, 1, 1), 4.); g = n.noise(.8, detail=6.); ink = tx.outputs['Color']; m = n.finish(n.mix(ink, rgb(.015, .015, .015), rgb(.36, .36, .365)), n.math('ADD', .25, n.math('MULTIPLY', ink, .75)), n.math('ADD', n.ramp(g, .3, .7, .24, .36), n.ramp(f, .3, .7, -.04, .05)), [(f, .003, .25), (ink, .003, .5)], bevel=.006)
    L_, W2, T = 15.2, 1.9, .09; o = mesh_obj('rule', [(0, 0, 0), (L_, 0, 0), (L_, W2, 0), (0, W2, 0), (0, 0, T), (L_, 0, T), (L_, W2, T), (0, W2, T)], [(4, 5, 6, 7), (0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m); uv = o.data.uv_layers.new(); co = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for p in o.data.polygons:
        for k, li in enumerate(p.loop_indices): uv.data[li].uv = co[k] if p.index == 0 else (.0005, .5)
    for mm in range(0, 151, 10):
        c = bpy.data.curves.new(f'n{mm}', 'FONT'); c.body = str(mm); c.size = .34; c.align_x = 'LEFT'; t = bpy.data.objects.new(f'n{mm}', c); c.materials.append(M['black']); t.parent = o; t.location = ((10 + mm*20)/20/10 + .035, W2 - 1.05, T + .0008); C.objects.link(t)
    o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(ang, 4, 'Z'); return o
def key(loc, ang):
    """a 4 mm hex key"""
    cu = bpy.data.curves.new('hex key', 'CURVE'); cu.dimensions = '3D'; s = cu.splines.new('BEZIER'); P = [(0, 0, 0), (5.6, 0, 0), (6.3, .7, 0), (6.3, 2.3, 0)]; s.bezier_points.add(3)
    for q, p in zip(s.bezier_points, P): q.co = p; q.handle_left_type = q.handle_right_type = 'VECTOR'
    s.bezier_points[1].handle_right_type = 'FREE'; s.bezier_points[1].handle_right = (6.0, 0, 0); s.bezier_points[2].handle_left_type = 'FREE'; s.bezier_points[2].handle_left = (6.3, .3, 0)
    cu.bevel_depth = .215; cu.bevel_resolution = 1; cu.use_fill_caps = True; cu.materials.append(M['black']); o = bpy.data.objects.new('hex key', cu); C.objects.link(o); o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(ang, 4, 'Z'); return o
rule((-.6, -8.3, 0), math.radians(6))
def pin(loc, ang, r=.5, l=3.2):
    """a ground dowel that keeps the round one from rolling"""
    k = 96; th = [2*math.pi*i/k for i in range(k)]; V = [(x, (r - (.05 if abs(x) == l/2 else 0))*math.cos(t), (r - (.05 if abs(x) == l/2 else 0))*math.sin(t)) for x in (-l/2, -l/2 + .05, l/2 - .05, l/2) for t in th]; F = [(j*k + i, j*k + (i + 1) % k, (j + 1)*k + (i + 1) % k, (j + 1)*k + i) for j in range(3) for i in range(k)] + [tuple(range(k))[::-1], tuple(range(3*k, 4*k))]
    o = mesh_obj('dowel', V, F, metal('ground dowel', (.60, .60, .615), .20, 'turned', .3)); [setattr(q, 'use_smooth', len(q.vertices) == 4) for q in o.data.polygons]; o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(ang, 4, 'Z')
if a.cam == 'wide': d_ = 2*math.sqrt(4.*.5); u = Vector((math.cos(yaw), math.sin(yaw), 0)); ax = Vector((-math.sin(yaw), math.cos(yaw), 0)); c_ = Vector((-5.5, 1.5, 0)); pin(c_ + u*d_ - ax*1.6 + Vector((0, 0, .5)), yaw + math.pi/2)

# ------------------------------------------------------------------ light, room, camera
def area(name, loc, to, size, power, col): l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); C.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('window, strong', (-24, 6, 30), (0, 0, 2.5), (22, 15), 30000, (1., .965, .91)); area('lamp, weak', (16, -36, 17), (1, -1, 3), (20, 13), 9500, (1., .78, .55)); area('strip', (-30, -14, 12), (-4, 1, 4), (1.6, 16), 5200, (1., .98, .95)); area('rim', (18, 30, 14), (1, 0, 3), (18, 4), 9000, (.80, .90, 1.))
W = bpy.data.worlds.new('room'); S.world = W; W.use_nodes = True; t = W.node_tree; env = t.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.dirname(bpy.app.binary_path) + '/4.2/datafiles/studiolights/world/interior.exr'); hs = t.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .30; t.links.new(env.outputs[0], hs.inputs['Color']); t.links.new(hs.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = .10
def camera(loc, to, lens, w, h, focus, stop): c = bpy.data.cameras.new('camera'); c.lens = lens; c.sensor_fit = 'HORIZONTAL'; o = bpy.data.objects.new('camera', c); C.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.dof.use_dof = True; c.dof.focus_distance = (Vector(focus) - Vector(loc)).length; c.dof.aperture_fstop = stop/100; c.dof.aperture_blades = 9; S.camera = o; S.render.resolution_x, S.render.resolution_y = w, h
if a.cam == 'wide': camera((3.4, -46., 24.5), (-1.25, -1.5, 2.35), 74, a.w, round(a.w*.625), (3.3, -2.6, 4.2), 16.)
else: camera((6.4, -42., 27.), (3.75, -6.4, 1.2), 158, a.w, round(a.w*2.1667), (3.6, -3., 4.2), 28.)
S.render.engine = 'CYCLES'; y = S.cycles; y.device = 'CPU'; y.samples = a.spp; y.seed = a.seed; y.use_adaptive_sampling = False; y.use_denoising = not a.exr; y.denoiser = 'OPENIMAGEDENOISE'; y.max_bounces = 5; y.glossy_bounces = 4; y.diffuse_bounces = 2; y.sample_clamp_indirect = 6.; y.blur_glossy = .5; y.caustics_reflective = y.caustics_refractive = False
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .55
if a.crop: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = map(float, a.crop.split(','))
if a.threads: S.render.threads_mode = 'FIXED'; S.render.threads = a.threads
if a.exr: S.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; v = S.view_layers[0]; v.cycles.denoising_store_passes = True; S.render.image_settings.color_depth = '16'
S.render.filepath = os.path.abspath(a.out)
if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
bpy.ops.render.render(write_still=True); print('written', a.out)
