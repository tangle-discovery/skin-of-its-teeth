"""The photographer.  Blender Cycles, our own solids, true scale; missing subsystems are skipped.
blender -b -P crew/shoot.py -- --shot hero --w 900 --spp 16 --out x.jpg [--seed 1] [--exr] [--threads 6] [--crop x0,x1,y0,y1] [--ground maple|white] [--save x.blend]
Shots: hero cutaway exploded leg close_gears close_windings close_board close_bearing test.   1 Blender unit = 10 mm.
Everything that is not in crew/out (bench, wall, lamps, test-rig post) is scenery.  Marks of tools and saw are shaders at true pitch; shapes are the builders'."""
import bpy, sys, os, math, argparse, json, time, numpy as np
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); X = R + '/scratch/crew/'; os.makedirs(X, exist_ok=True); sys.path.insert(0, H); sys.dont_write_bytecode = True
import layout as L
a = argparse.ArgumentParser(); A = a.add_argument
A('--shot', default='hero'); A('--w', type=int, default=900); A('--spp', type=int, default=16); A('--out', default=X + 'test.jpg'); A('--seed', type=int, default=0); A('--exr', action='store_true'); A('--save'); A('--threads', type=int, default=0); A('--crop', default=''); A('--ground', default='maple'); A('--src', default=H + '/out'); A('--exposure', type=float, default=None); A('--only', default=''); A('--raw', action='store_true'); A('--clay', action='store_true'); A('--both', action='store_true'); A('--limit', type=float, default=0); A('--h', type=int, default=0)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection; r3 = math.radians
PX = dict(hero=200., cutaway=150., exploded=390., leg=720., knee=260., close_gears=40., close_windings=36., close_board=46., close_bearing=36., test=226.)[a.shot]/a.w          # mm of the machine in one pixel
def fade(pitch): return min(1., pitch/(2.6*PX))**1.6                                          # a mark finer than the picture becomes sheen, never scribble
# ================================================================== materials
def rgb(*c): return (*c, 1.)
class N:
    """a small node-tree writer; coordinates are the part's own (1 = 10 mm), noises are shifted from piece to piece"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; tc = s.n('ShaderNodeTexCoord'); s.co, s.no = tc.outputs['Object'], tc.outputs['Normal']
        s.rnd = s.n('ShaderNodeObjectInfo').outputs['Random']; s.sh = s.n('ShaderNodeVectorMath', _operation='ADD', i0=s.co, i1=s.n('ShaderNodeCombineXYZ', X=s.math('MULTIPLY', s.rnd, 71.), Y=s.math('MULTIPLY', s.rnd, 37.), Z=s.math('MULTIPLY', s.rnd, 13.)).outputs[0]).outputs[0]
    def n(s, kind, **k):
        q = s.t.nodes.new(kind)
        for i, v in k.items():
            if i.startswith('_'): setattr(q, i[1:], v)
            else: s.set(q.inputs[int(i[1:])] if i[0] == 'i' and i[1:].isdigit() else q.inputs[i.replace('_', ' ')], v)
        return q
    def set(s, sock, v):
        if hasattr(v, 'node'): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, x, y=0., z=0.): return s.n('ShaderNodeMath', _operation=op, i0=x, i1=y, i2=z).outputs[0]
    def vec(s, op, x, y): return s.n('ShaderNodeVectorMath', _operation=op, i0=x, i1=y).outputs[0]
    def noise(s, scale, stretch=None, detail=2., shift=True): c = s.sh if shift else s.co; return s.n('ShaderNodeTexNoise', Vector=s.vec('MULTIPLY', c, stretch) if stretch else c, Scale=scale, Detail=detail).outputs['Fac']
    def line(s, w, scale, detail=1.): return s.n('ShaderNodeTexNoise', _noise_dimensions='1D', W=w, Scale=scale, Detail=detail).outputs['Fac']
    def ramp(s, f, lo, hi, a0=0., a1=1.): return s.n('ShaderNodeMapRange', Value=f, From_Min=lo, From_Max=hi, To_Min=a0, To_Max=a1).outputs[0]
    def mix(s, f, x, y): q = s.n('ShaderNodeMix', _data_type='RGBA'); s.set(q.inputs[0], f); s.set(q.inputs[6], x); s.set(q.inputs[7], y); return q.outputs[2]
    def xyz(s, v): return s.n('ShaderNodeSeparateXYZ', Vector=v).outputs
    def polar(s): q = s.xyz(s.co); return s.math('SQRT', s.math('ADD', s.math('MULTIPLY', q[0], q[0]), s.math('MULTIPLY', q[1], q[1]))), q[2]
    def feed(s):
        """the coordinate along which a lathe tool moved: z on walls, r on faces"""
        r, z = s.polar(); f = s.math('GREATER_THAN', s.math('ABSOLUTE', s.xyz(s.no)[2]), .7); return s.math('ADD', s.math('MULTIPLY', r, f), s.math('MULTIPLY', z, s.math('SUBTRACT', 1., f)))
    def flat(s):
        """(u, v) on the side a face looks to: for weaves"""
        q, m = s.xyz(s.co), s.xyz(s.no); ax = s.math('GREATER_THAN', s.math('ABSOLUTE', m[0]), .6); az = s.math('GREATER_THAN', s.math('ABSOLUTE', m[2]), .6); mx = lambda f, x, y: s.math('ADD', s.math('MULTIPLY', f, x), s.math('MULTIPLY', s.math('SUBTRACT', 1., f), y))
        return mx(ax, q[2], q[0]), mx(az, q[1], mx(ax, q[1], q[2]))
    def hoop(s): t = s.n('ShaderNodeVectorMath', _operation='CROSS_PRODUCT', i0=(0, 0, 1), i1=s.co).outputs[0]; return s.n('ShaderNodeVectorTransform', _vector_type='VECTOR', _convert_from='OBJECT', _convert_to='WORLD', i0=t).outputs[0]
    def finish(s, color, metallic, rough, bumps=(), bevel=0., coat=0., coat_rough=.1, coat_tint=None, aniso=0., spec=.5, tangent=None, sheen=0.):
        b = s.b; I = b.inputs
        for k, v in (('Base Color', color), ('Metallic', metallic), ('Roughness', rough), ('Coat Weight', coat), ('Coat Roughness', coat_rough), ('Anisotropic', aniso), ('Specular IOR Level', spec), ('Sheen Weight', sheen)): s.set(I[k], v)
        if coat_tint: I['Coat Tint'].default_value = coat_tint
        if aniso and tangent: s.set(I['Tangent'], tangent)
        nrm = getattr(s, 'bev', None) or (s.n('ShaderNodeBevel', _samples=4, Radius=bevel).outputs[0] if bevel*10 > .55*PX else None)
        for h, dist, strength in bumps:
            if strength < .04: continue
            q = s.n('ShaderNodeBump', Height=h, Distance=dist, Strength=strength)
            if nrm: s.t.links.new(nrm, q.inputs['Normal'])
            nrm = q.outputs[0]
        if nrm: s.t.links.new(nrm, I['Normal'])
        return s.m
    def worn(s, r=.016, lo=.05, hi=.22):
        """1 on edges, 0 on faces, broken up: where the colour has been rubbed off.  Its bevel also rounds the edge"""
        v = s.n('ShaderNodeBevel', _samples=4, Radius=r).outputs[0]; s.bev = v if r*10 > .8*PX else None; d = s.n('ShaderNodeVectorMath', _operation='DOT_PRODUCT', i0=s.n('ShaderNodeNewGeometry').outputs['Normal'], i1=v).outputs['Value']
        return s.math('MULTIPLY', s.ramp(s.math('SUBTRACT', 1., d), lo*.5, hi*.5), s.ramp(s.noise(3., detail=2.), .40, .62, .25, 1.))
    def film(s, tint, amount):
        """lets light through: a thin film or bead, cheap and free of noise"""
        t = s.t; o = t.nodes['Material Output']; tr = s.n('ShaderNodeBsdfTransparent', Color=tint); mx = s.n('ShaderNodeMixShader', Fac=amount); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(s.b.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return s.m
def metal(name, col, rough, marks='turned', pitch=.015, depth=.00016, var=.08, bevel=.010, aniso=.45, oil=0.):
    """bare metal.  turned = rings 0.15 mm apart, ground = fine lines along the axis, milled = straight feed lines, blast = none"""
    n = N(name); g = n.noise(1.1, detail=4.); f = n.noise(7., detail=3.); rr = n.math('ADD', n.ramp(g, .32, .68, rough - var*.5, rough + var*.5), n.ramp(f, .55, .72, 0., min(.04, var*.5))); c = n.mix(n.ramp(g, .3, .7), rgb(*[v*(.93 if marks in ('turned', 'milled') and not name.startswith('machined') else .985) for v in col]), rgb(*col)); B = []; tg = None
    if marks == 'turned': B = [(n.line(n.feed(), 1/pitch, 1.), depth, .8*fade(pitch*10))]; tg = n.hoop()
    if marks == 'ground': B = [(n.noise(90., (1, 1, .03), 1., False), depth, .7*fade(.12))]; aniso = 0.
    if marks == 'milled': B = [(n.noise(40., (1, .02, 1), 1.), depth*1.5, .6*fade(.25))]; aniso = 0.
    if marks == 'blast': B = [(n.noise(200., detail=0.), depth, .6*fade(.05 if depth < .002 else .5))]; aniso = 0.
    return n.finish(c, 1., rr, B, bevel=bevel, aniso=aniso, tangent=tg, coat=n.math('MULTIPLY', n.ramp(n.noise(1.7), .5, .64), oil) if oil else 0., coat_rough=.05)
def anodised(name, dark, rough=.40, turned=True, bare=(.62, .63, .65), wear=1.):
    """hard anodised: an even satin skin, hair-fine tool lines, bright only where an edge has been rubbed"""
    n = N(name); e = n.math('MULTIPLY', n.worn(), wear); g = n.noise(.55, detail=3.); p = n.noise(2.6, detail=5.); k = n.line(n.feed(), 66., 2.) if turned else .5
    w_ = .08*fade(.15); c = n.mix(n.ramp(k, .3, .7), rgb(*[v*(1 - w_) for v in dark]), rgb(*[v*(1 + w_) for v in dark])); touch = n.ramp(p, .56, .74, 0., .025 if turned else .012)          # finger marks live in the roughness only
    q = n.math('ADD', n.ramp(g, .3, .7, rough - .01, rough + .012), touch); return n.finish(n.mix(e, c, rgb(*bare)), n.math('ADD', .35, n.math('MULTIPLY', e, .65)), n.math('SUBTRACT', q, n.math('MULTIPLY', e, .12)), ([(k, .00014, .75*fade(.15))] if turned else []) + [(n.noise(210., detail=0.), .00012, .5*fade(.05))], aniso=.35 if turned else 0., tangent=n.hoop() if turned else None, spec=.45)
def laminated(cut=False):
    n = N('laminations' + ' cut'*cut); r_, z = n.polar(); k = n.math('DIVIDE', z, .02); w = n.n('ShaderNodeTexWhiteNoise', _noise_dimensions='1D', W=n.math('FLOOR', n.math('ADD', k, n.math('MULTIPLY', n.rnd, 99.)))).outputs['Value']; gap = n.math('LESS_THAN', n.math('FRACT', n.math('ADD', k, .08)), .17); d = (.36, .37, .39) if not cut else (.55, .55, .56)
    c = n.mix(gap, n.mix(w, rgb(*[v*.72 for v in d]), rgb(*d)), rgb(.06, .045, .035)); return n.finish(c, .92, n.math('ADD', .36, n.math('MULTIPLY', w, .12)), [(n.math('MULTIPLY', gap, -1.), .0016, .8*fade(.2)), (n.noise(60., (1, 1, 8), 1.), .0003, .5*fade(.15))])
def enamel():
    n = N('enamelled wire'); g = n.noise(3., detail=2.); w = n.math('ADD', n.math('MULTIPLY', n.rnd, .55), n.math('MULTIPLY', g, .45)); return n.finish(n.mix(w, rgb(.27, .055, .020), rgb(.47, .125, .042)), .85, .30, coat=1., coat_rough=.07, coat_tint=rgb(1., .80, .62))
def sawn(name, col, rough=.30, metallic=.6):
    """a face the saw has just made and a cutter has cleaned: the part's own metal, fine parallel mill lines, a thin bright edge"""
    n = N(name + ' sawn'); r_, z = n.polar(); s = n.math('ADD', z, n.math('MULTIPLY', r_, .05)); k = n.line(s, 42., 1.); d = n.line(s, 14., 1.); g = n.noise(2., detail=1.); w_, u_ = 1 - .12*fade(.24), 1 - .06*fade(.7)
    c = n.mix(n.ramp(k, .32, .68), rgb(*[v*w_ for v in col]), rgb(*col)); c = n.mix(n.ramp(d, .3, .7), rgb(*[v*w_*u_ for v in col]), c); e = n.worn(.018, .05, .2); n.bev = None; c = n.mix(e, c, rgb(*[min(1., v*1.3 + .12) for v in col])); return n.finish(c, metallic, n.math('ADD', n.ramp(g, .3, .7, rough - .02, rough + .03), n.ramp(d, .35, .65, -.01, .015)), [(k, .00015, .7*fade(.24))])
def soft(c, k=.70): l = .3*c[0] + .6*c[1] + .1*c[2]; return tuple(l + k*(v - l) for v in c)
def plain(name, col, rough, metallic=0., coat=0., coat_rough=.08, var=.12, bevel=0., grain=0., spec=.5, sheen=0., shade=.12):
    col = soft(col) if name.startswith('silicone') else col; n = N(name); g = n.noise(1.9, detail=4.); v = n.math('ADD', n.math('MULTIPLY', n.rnd, .5), n.math('MULTIPLY', g, .5)); c = n.mix(v, rgb(*[q*(1 - shade) for q in col]), rgb(*[min(1, q*(1 + shade)) for q in col])); return n.finish(c, metallic, n.ramp(g, .3, .7, max(.03, rough - var*.5), rough + var*.5), [(n.noise(70., detail=1.), .0008, grain*fade(.15))] if grain else (), coat=coat, coat_rough=coat_rough, bevel=bevel, spec=spec, sheen=sheen)
def clear(name, col, tint, amount, rough=.12, coat=.6, wave=0.):
    n = N(name); n.finish(rgb(*col), 0., rough, [(n.noise(4., detail=2.), .02, wave)] if wave else (), coat=coat, coat_rough=.04); return n.film(rgb(*tint), amount)
def twill(name='carbon twill', wrap=False):
    n = N(name); u, v = n.flat()
    if wrap: q = n.xyz(n.co); u, v = n.math('MULTIPLY', n.math('ARCTAN2', n.math('SUBTRACT', q[2], 2.8), q[0]), 3.), q[1]          # the cloth goes round the limb in one piece, warp along it
    w = .2; i, j = n.math('FLOOR', n.math('DIVIDE', u, w)), n.math('FLOOR', n.math('DIVIDE', v, w)); up = n.math('LESS_THAN', n.math('FLOORED_MODULO', n.math('ADD', i, j), 4.), 1.5); fu, fv = n.math('FRACT', n.math('DIVIDE', u, w)), n.math('FRACT', n.math('DIVIDE', v, w))
    across = n.math('ADD', n.math('MULTIPLY', up, fu), n.math('MULTIPLY', n.math('SUBTRACT', 1., up), fv)); h = n.math('SINE', n.math('MULTIPLY', across, math.pi)); fib = n.line(n.math('ADD', across, n.math('MULTIPLY', i, 3.7)), 26., 2.)
    c = n.mix(up, rgb(.010, .010, .011), rgb(.040, .041, .044)); c = n.mix(n.ramp(fib, .35, .7, 0., .5), c, rgb(.07, .07, .075)); return n.finish(c, .25, n.math('ADD', .34, n.math('MULTIPLY', up, .1)), [(h, .008, .5*fade(2.))], coat=1., coat_rough=.05)
def braid():
    n = N('braided sleeve'); u, v = n.flat(); p, q = n.math('MULTIPLY', n.math('ADD', u, v), 7.), n.math('MULTIPLY', n.math('SUBTRACT', u, v), 7.); k = n.math('GREATER_THAN', n.math('FLOORED_MODULO', n.math('ADD', n.math('FLOOR', p), n.math('FLOOR', q)), 2.), .5); f = n.math('ADD', n.math('MULTIPLY', k, n.math('FRACT', p)), n.math('MULTIPLY', n.math('SUBTRACT', 1., k), n.math('FRACT', q))); h = n.math('SINE', n.math('MULTIPLY', f, math.pi))
    return n.finish(n.mix(h, rgb(.004, .004, .004), n.mix(k, rgb(.030, .030, .032), rgb(.055, .055, .058))), 0., .42, [(h, .02, .9*fade(1.4)), (n.math('SINE', n.math('MULTIPLY', f, 25.)), .003, .5*fade(.15))])
def mask(name, col, line):
    """solder mask over copper: tracks show as a slightly lighter tone and a tiny step"""
    n = N(name); q = n.xyz(n.co); v = n.n('ShaderNodeTexVoronoi', _distance='MANHATTAN', Vector=n.co, Scale=5.); t = n.math('FRACT', n.math('MULTIPLY', v.outputs['Distance'], 5.)); k = n.math('MULTIPLY', n.math('GREATER_THAN', t, .42), n.math('GREATER_THAN', n.noise(1.4, shift=False), .42)); return n.finish(n.mix(k, rgb(*col), rgb(*line)), 0., .32, [(k, .0020, .6*fade(.3))], coat=.7, coat_rough=.10)
def maskplain(name, col): n = N(name); return n.finish(rgb(*col), 0., .32, coat=.7, coat_rough=.10)
def label_():
    n = N('foil label'); g = n.noise(2.); return n.finish(n.mix(g, rgb(.62, .62, .60), rgb(.74, .74, .72)), .25, .32, coat=.3)
def sole_():
    n = N('sole rubber'); g = n.noise(1.2, detail=5.); return n.finish(n.mix(n.ramp(g, .45, .72), rgb(.020, .020, .021), rgb(.085, .078, .068)), 0., .72, [(n.noise(45., detail=2.), .003, .5*fade(.3))], spec=.35)
def led_():
    n = N('LED'); return n.finish(rgb(.85, .82, .62), 0., .15, coat=1., coat_rough=.03)
AL, ST = (.80, .81, .825), (.60, .605, .62)
MK = dict(al_black=lambda t: anodised('hard anodised', (.021, .0215, .023), turned=t), al_grey=lambda t: anodised('grey anodised', (.115, .118, .125), .38, t), al_clear=lambda t: anodised('clear anodised', (.46, .465, .475), .40, t, wear=.4), al_machined=lambda t: metal('machined 7075', (.68, .70, .725), .36 if t else .38, 'turned' if t else 'blast', var=.02, bevel=.012), al_cast=lambda t: metal('cast skin', (.55, .555, .565), .48, 'blast', depth=.004, bevel=.03),
    ti=lambda t: metal('titanium', (.52, .485, .45), .34, 'turned' if t else 'milled'), steel_ground=lambda t: metal('ground gear steel', (.50, .505, .525), .28, 'none', var=.02, aniso=0.), steel_plain=lambda t: metal('turned steel', (.62, .62, .63), .24, 'turned'), steel_black=lambda t: metal('black oxide', (.052, .051, .054), .33, 'turned', var=.1, bevel=.006, aniso=.3), stainless=lambda t: metal('stainless', (.66, .65, .635), .22, 'turned', bevel=.006), bearing_steel=lambda t: metal('bearing steel', (.46, .465, .48), .27, 'none', var=.02, bevel=.008, aniso=0.),
    spring_steel=lambda t: metal('spring steel', (.24, .27, .34), .28, 'blast', depth=.0002, bevel=0), brass=lambda t: metal('brass', (.78, .56, .24), .27, 'turned', bevel=.006), bronze=lambda t: metal('bronze', (.66, .38, .16), .30, 'turned', bevel=.005), copper_enamel=lambda t: enamel(), copper_bare=lambda t: metal('copper', (.86, .43, .26), .28, 'blast', depth=.0004, bevel=0), tinned=lambda t: metal('tinned copper', (.70, .69, .66), .30, 'blast', depth=.0008, bevel=0), gold=lambda t: metal('gold flash', (.90, .64, .24), .22, 'blast', depth=.0002, bevel=0), solder=lambda t: metal('solder', (.66, .66, .665), .17, 'blast', depth=.0005, bevel=0), magnet=lambda t: metal('nickel plate', (.60, .575, .53), .20, 'ground', depth=.0004, bevel=.006),
    epoxy=lambda t: plain('potting', (.155, .145, .125), .34, coat=.25, coat_rough=.2, grain=.35), varnish=lambda t: clear('varnish', (.42, .17, .035), (.92, .66, .36), .32, .1, 1., .2), lamination=lambda t: laminated(), nomex=lambda t: plain('aramid paper', (.68, .60, .44), .62, grain=.5), fr4=lambda t: plain('glass epoxy', (.40, .42, .24), .48, coat=.2, grain=.4), pcb=lambda t: mask('solder mask green', (.004, .034, .016), (.008, .060, .027)), pcb_own=lambda t: maskplain('mask', (.004, .032, .015)), pcb_track=lambda t: maskplain('mask over copper', (.009, .066, .030)), pcb_black=lambda t: mask('solder mask black', (.006, .006, .007), (.018, .018, .019)), chip=lambda t: plain('moulded IC', (.020, .020, .021), .46, grain=.7, bevel=.004), ceramic=lambda t: plain('ceramic', (.36, .25, .15), .38, bevel=.003, shade=.3), silk=lambda t: plain('print', (.76, .76, .73), .55), led=lambda t: led_(),
    plastic_black=lambda t: plain('moulded black', (.018, .018, .019), .40, grain=.35, bevel=.01), plastic_white=lambda t: plain('natural nylon', (.70, .67, .58), .42, bevel=.01, grain=.2), peek=lambda t: plain('PEEK', (.46, .34, .20), .42, bevel=.008), ptfe=lambda t: plain('PTFE', (.80, .80, .78), .45), rubber=lambda t: plain('rubber', (.018, .018, .0185), .52, grain=.5, var=.18), fkm=lambda t: plain('FKM', (.075, .030, .016), .45, grain=.3), grease=lambda t: clear('grease', (.56, .47, .32), (.995, .955, .87), .17, .09, 1.), carbon=lambda t: twill(), carbon_wrap=lambda t: twill('carbon twill, wrapped', True), carbon_edge=lambda t: plain('carbon edge', (.016, .016, .017), .50, grain=.8), braid=lambda t: braid(),
    wire_red=lambda t: plain('silicone red', (.42, .016, .012), .40, coat=.15, coat_rough=.3), wire_black=lambda t: plain('silicone black', (.014, .014, .015), .42, coat=.15, coat_rough=.3), wire_blue=lambda t: plain('silicone blue', (.014, .075, .34), .40, coat=.15, coat_rough=.3), wire_yellow=lambda t: plain('silicone yellow', (.74, .46, .018), .40, coat=.15, coat_rough=.3), wire_white=lambda t: plain('silicone white', (.72, .71, .67), .42), wire_orange=lambda t: plain('silicone orange', (.74, .19, .012), .40), heatshrink=lambda t: plain('heat shrink', (.015, .015, .016), .34, grain=.15), lace=lambda t: plain('waxed cord', (.66, .56, .38), .55, grain=1.), tie=lambda t: plain('nylon black', (.016, .016, .017), .36), label=lambda t: label_(), paint_mark=lambda t: plain('torque paint', (.78, .56, .02), .30, coat=.4), threadlock=lambda t: clear('threadlock', (.02, .10, .50), (.3, .5, .95), .6), kapton=lambda t: clear('polyimide tape', (.42, .15, .010), (.95, .62, .16), .5, .2), thermal_pad=lambda t: plain('thermal pad', (.36, .30, .31), .62, grain=.4), glass=lambda t: clear('glass', (.5, .5, .5), (.95, .97, .96), .12, .03), sole=lambda t: sole_(), foam=lambda t: plain('foam', (.05, .05, .055), .85, grain=1.))
LT, SG = (.92, .925, .93), (.33, .335, .35)
CUTCOL = dict(al_black=LT, al_grey=LT, al_clear=LT, al_machined=LT, al_cast=(.72, .72, .73), ti=(.46, .43, .40), steel_ground=SG, steel_plain=SG, steel_black=(.40, .40, .41), stainless=(.52, .515, .505), bearing_steel=(.27, .275, .29), spring_steel=(.36, .36, .39), brass=(.86, .66, .32), bronze=(.78, .48, .24), copper_enamel=(.93, .50, .31), copper_bare=(.93, .50, .31), tinned=(.93, .52, .33), magnet=(.045, .045, .048), solder=(.7, .7, .7), gold=(.9, .7, .3))
CUTROUGH = {k: .25 for k in ('steel_ground', 'steel_plain', 'steel_black', 'bearing_steel', 'stainless', 'spring_steel')} | dict(magnet=.5)
_m = {}
def mat(k, turned=True, cut=False):
    q = (k, turned, cut)
    if q not in _m: _m[q] = (laminated(True) if k == 'lamination' else sawn(k, CUTCOL[k], CUTROUGH.get(k, .32), .2 if k == 'magnet' else .3 if k.startswith('al_') else .6) if k in CUTCOL else mat(k, turned)) if cut else MK.get(k, lambda t: plain(k, (.3, .3, .3), .5))(turned)
    return _m[q]
assert not set(L.MATERIALS) - set(MK), f'no material for {set(L.MATERIALS) - set(MK)}'
# ================================================================== the builders' subsystems
SOFT = {'copper_enamel', 'copper_bare', 'tinned', 'grease', 'varnish', 'solder', 'epoxy', 'rubber', 'fkm', 'braid', 'heatshrink', 'lace', 'tie', 'foam', 'sole', 'threadlock', 'paint_mark'}; FRAMES = dict(leads_leg='actuator', leads_bench='actuator', fixture='actuator', stand='actuator', props='bench'); MILLED = {'thigh', 'shin', 'foot', 'drive', 'power', 'ankle', 'harness'}
_z = {}; COUNT = {}
def stock(name, cut):
    """the subsystem's meshes, once: [(meta, mesh, placements)]"""
    if (name, cut) in _z: return _z[name, cut]
    p, sawn_file = f'{a.src}/{name}.npz', f'{a.src}/cut/{name}.npz'; use = sawn_file if cut and os.path.exists(sawn_file) else p; o = []; rough_cut = cut and use == p; b0, b1 = np.radians(L.CUT['a0']), np.radians(L.CUT['a1'])
    if not os.path.exists(use): print('skipped, not there yet:', name); _z[name, cut] = o; return o
    try: z = np.load(use); meta = json.loads(str(z['meta']))
    except Exception as e: print('skipped, unreadable:', name, e); _z[name, cut] = o; return o
    for i, q in enumerate(meta):
        try: v, t, m = z[f'{i}|V'], z[f'{i}|T'].astype('i4'), z[f'{i}|M'].reshape(-1, 4, 4).astype(float)
        except KeyError: continue
        if not len(t) or not len(m): continue
        c = z[f'{i}|C'].astype('i4').ravel() if f'{i}|C' in z.files else np.zeros(len(t), 'i4')
        if rough_cut and q['saw']:                                                   # no sawn version yet: simply open the wedge
            keep = []; an = lambda P: np.arctan2(P[..., 1], P[..., 0]); mid = v[t].mean(1); g = [an(mid@k[:3, :3].T + k[:3, 3]) for k in m]
            if len(m) == 1: s_ = ~((g[0] > b0) & (g[0] < b1)); t, c = t[s_], c[s_]
            else: m = m[[k for k in range(len(m)) if not b0 < np.median(g[k]) < b1]]
            if not len(t) or not len(m): continue
        me = bpy.data.meshes.new(f'{name} {q["name"]}'); me.vertices.add(len(v)); me.vertices.foreach_set('co', (v*.1).astype('f4').ravel()); me.loops.add(len(t)*3); me.loops.foreach_set('vertex_index', t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(0, len(t)*3, 3, 'i4')); me.polygons.foreach_set('loop_total', np.full(len(t), 3, 'i4'))
        k = q['mat']; tn = name not in MILLED
        if k == 'carbon' and name in ('thigh', 'shin'): k = 'carbon_wrap'
        if k == 'pcb' and name in ('cover', 'drive', 'power'): k = 'pcb_track' if q['name'].startswith('copper tracks') else 'pcb_own'
        me.materials.append(mat(k, tn))
        if c.any(): me.materials.append(mat(k, tn, True)); me.polygons.foreach_set('material_index', np.minimum(c, 1))
        me.polygons.foreach_set('use_smooth', np.ones(len(t), bool)); me.update(calc_edges=True); me.set_sharp_from_angle(angle=r3(62 if k in SOFT or k.startswith('wire_') else 34)); o.append((q, me, m))
    COUNT[name] = (sum(len(m) for _, _, m in o), len(o)); _z[name, cut] = o; return o
def M4(p): p = np.array(p, float); p[:3, 3] *= .1; return Matrix(p.tolist())
def place(name, W, cut=False, off=(0, 0, 0), skip=(), only=None, frame=True):
    """puts a subsystem into the scene; W = where the machine's origin stands (Blender units)"""
    F = L.FRAME.get(L.SUBS[name]['frame'] if name in L.SUBS else FRAMES.get(name, 'actuator'), np.eye(4)) if frame else np.eye(4); B = W@Matrix.Translation(Vector(off)*.1)@M4(F); n = 0
    if a.only and name not in a.only.split(','): return 0
    for q, me, ms in stock(name, cut):
        if any(k in q['name'] for k in skip) or (only and not q['name'].startswith(tuple(only))): continue
        for m in ms: o = bpy.data.objects.new(me.name, me); C.objects.link(o); o.matrix_world = B@M4(m); n += 1
    return n
def bounds(name, W=Matrix(), cut=False):
    P = []
    for q, me, ms in stock(name, cut):
        v = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        for m in ms: w = np.array(W@M4(L.FRAME.get(L.SUBS[name]['frame'], np.eye(4)) if name in L.SUBS else np.eye(4))@M4(m)); u = v@w[:3, :3].T + w[:3, 3]; P += [u.min(0), u.max(0)]
    return (np.min(P, 0), np.max(P, 0)) if P else None
ACT = ['housing', 'cover', 'stator', 'leads', 'rotor', 'stage1', 'stage2', 'output']; LEG = ['thigh', 'drive', 'power', 'shin', 'ankle', 'foot', 'harness', 'leads_leg']
# ================================================================== scenery
def obj(name, V, F, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(m); o = bpy.data.objects.new(name, me); C.objects.link(o)
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(F)); me.update(); me.set_sharp_from_angle(angle=r3(40))
    return o
def block(name, lo, hi, m, r=.05): (x, y, z), (u, v, w) = lo, hi; o = obj(name, [(x, y, z), (u, y, z), (u, v, z), (x, v, z), (x, y, w), (u, y, w), (u, v, w), (x, v, w)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m); b = o.modifiers.new('edge', 'BEVEL'); b.width = r; b.segments = 2; return o
def rod(name, p, q, r, m, k=64):
    p, q = Vector(p), Vector(q); d = (q - p).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); c = .04; J = [(p, r - c), (p + d*c, r), (q - d*c, r), (q, r - c)]; V = [tuple(x + (u*math.cos(2*math.pi*i/k) + w*math.sin(2*math.pi*i/k))*s) for x, s in J for i in range(k)]; F = [(j*k + i, j*k + (i + 1) % k, (j + 1)*k + (i + 1) % k, (j + 1)*k + i) for j in range(3) for i in range(k)] + [tuple(range(k))[::-1], tuple(range(3*k, 4*k))]; return obj(name, V, F, m, True)
def vnoise(rng, h, w, gy, gx):
    """smooth noise, h x w pixels from a gy x gx grid (cubic)"""
    G = rng.standard_normal((gy + 3, gx + 3)).astype('f4')
    def ax(n, g): t = np.linspace(0, g - .01, n, dtype='f4'); i = np.minimum(t.astype(int), g - 1); f = t - i; return i, np.stack([(1 - f)**3/6, (3*f**3 - 6*f*f + 4)/6, (-3*f**3 + 3*f*f + 3*f + 1)/6, f**3/6], 0).astype('f4')
    iy, wy = ax(h, gy); Q = sum(G[iy + k]*wy[k][:, None] for k in range(4)); ix, wx = ax(w, gx); return sum(Q[:, ix + k]*wx[k][None] for k in range(4))
def maple_picture():
    """a worn, oiled maple bench top, 500 x 380 mm at 0.085 mm: glued staves, growth lines, flecks, scratches, dents, old stains"""
    f = X + 'maple8.png'; g = X + 'maple8r.png'
    if os.path.exists(f) and os.path.exists(g): return f, g
    rng = np.random.default_rng(7); h, w, mm = 4470, 5880, .085; col = np.zeros((h, w, 3), 'f4'); rough = np.full((h, w), .44, 'f4'); y = 0
    pale, tan = np.array((.80, .665, .490)), np.array((.655, .490, .315)); fine = vnoise(rng, h, w, h//7, w//330); fine2 = vnoise(rng, h, w, h//2, w//90); big = vnoise(rng, h, w, 9, 11); warp = vnoise(rng, h, w, 60, 9)
    while y < h:
        sw = int(rng.uniform(34, 52)/mm); y1 = min(h, y + sw); x = 0; cut = [0] + sorted(rng.integers(0, w, int(rng.random() < .55)).tolist()) + [w]
        for x0, x1 in zip(cut, cut[1:]):
            if x1 - x0 < 5: continue
            yy = np.arange(y, y1, dtype='f4')[:, None]*mm; s = rng.uniform(2.2, 6.5); c0 = rng.uniform(-60, 60); v = (yy + warp[y:y1, x0:x1]*rng.uniform(3, 11) + ((np.arange(x0, x1) - rng.uniform(0, w))*mm*rng.uniform(-.02, .02))[None])/s + c0; k = v - np.floor(v); ringy = np.clip((k - .55)/.42, 0, 1)**2*(k < .97)
            t = np.clip(.30 + rng.uniform(-.16, .18) + ringy*rng.uniform(.14, .30) + fine[y:y1, x0:x1]*.06 + fine2[y:y1, x0:x1]*.04 + big[y:y1, x0:x1]*.12, 0, 1)[..., None]; col[y:y1, x0:x1] = pale*(1 - t) + tan*t
            if x0: col[y:y1, x0:x0 + 2] *= .55
        col[y1 - 2:y1] *= .62; y = y1
    n = 60000; fx, fy, fl = rng.integers(0, w - 40, n), rng.integers(1, h - 1, n), rng.integers(5, 32, n)                              # flecks along the grain
    for i in range(n): col[fy[i], fx[i]:fx[i] + fl[i]] *= .74 if i % 4 else .60
    for i in range(330):                                                               # scratches and knife marks
        p = np.array((rng.uniform(0, w), rng.uniform(0, h))); an = rng.normal(0, .5) if rng.random() < .6 else rng.uniform(0, 3.14); l = rng.lognormal(5.7, .8); k = np.arange(int(l)); q = rng.normal(0, .0006); px = (p[0] + k*np.cos(an + q*k)).astype(int); py = (p[1] + k*np.sin(an + q*k)).astype(int); s = (px >= 0) & (px < w - 1) & (py >= 0) & (py < h - 1); d = rng.uniform(.72, .92) if rng.random() < .7 else 1.12; col[py[s], px[s]] *= d
        if rng.random() < .55: col[py[s] + 1, px[s]] *= d 
        rough[py[s], px[s]] = .62
    Y, X_ = np.ogrid[:h, :w]
    for i in range(46):                                                                # dents and old spots
        cx, cy, r = rng.integers(0, w), rng.integers(0, h), rng.lognormal(2.5, .55); y0, y1, x0, x1 = max(0, int(cy - 3*r)), int(cy + 3*r), max(0, int(cx - 3*r)), int(cx + 3*r); D = np.hypot(Y[y0:y1] - cy, (X_[:, x0:x1] - cx)*.7)/r; col[y0:y1, x0:x1] *= (1 - rng.uniform(.12, .38)*np.exp(-D**4))[..., None][:col[y0:y1, x0:x1].shape[0], :col[y0:y1, x0:x1].shape[1]]
    n = 150000; fx, fy, fl = rng.integers(0, w - 40, n), rng.integers(1, h - 1, n), rng.integers(3, 15, n)          # pores: sharp, short, dark
    for i in range(n): col[fy[i], fx[i]:fx[i] + fl[i]] *= .52 if i % 5 == 0 else .72
    grime = np.clip(vnoise(rng, h, w, 26, 34)*.8 + vnoise(rng, h, w, 90, 70)*.35 - .35, 0, 1); col *= (1 - .16*grime)[..., None]; rough += np.clip(big*.03 + vnoise(rng, h, w, 40, 30)*.04, -.08, .1) - .05*grime
    def save(path, p):
        im = bpy.data.images.new('t', w, h, alpha=False); q = np.ones((h, w, 4), 'f4'); q[..., :3] = p if p.ndim == 3 else p[..., None]; im.pixels.foreach_set(np.clip(q, 0, 1).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    save(f, col); save(g, rough); print(f'maple made, {time.time() - T0:.0f} s'); return f, g
def bench(depth=(-46, 62), width=(-50, 50), kind=None):
    kind = kind or a.ground; (y0, y1), (x0, x1) = depth, width
    if kind == 'white': n = N('white table'); g = n.noise(.12, detail=3., shift=False); m = n.finish(rgb(.62, .62, .615), 0., n.ramp(g, .3, .7, .34, .42), spec=.4); o = obj('table', [(x0*3, y0*2, 0), (x1*3, y0*2, 0), (x1*3, y1*4, 0), (x0*3, y1*4, 0)], [(0, 1, 2, 3)], m); return o
    f, g = maple_picture(); n = N('worn maple'); uv = n.n('ShaderNodeTexCoord').outputs['UV']; im = bpy.data.images.load(f); rm = bpy.data.images.load(g); rm.colorspace_settings.name = 'Non-Color'
    c = n.n('ShaderNodeTexImage', _image=im, _extension='MIRROR', Vector=uv).outputs[0]; r_ = n.n('ShaderNodeTexImage', _image=rm, _extension='MIRROR', Vector=uv).outputs[0]; gl = n.math('MULTIPLY', n.n('ShaderNodeLightPath').outputs['Is Glossy Ray'], .72); q = n.n('ShaderNodeHueSaturation', Saturation=.18, Value=.72, Color=c).outputs[0]; ao = n.n('ShaderNodeAmbientOcclusion', _samples=3, Distance=.45).outputs['AO']; c = n.mix(n.ramp(ao, .25, .95), n.mix(1., c, n.n('ShaderNodeHueSaturation', Value=.22, Color=c).outputs[0]), c); m = n.finish(n.mix(gl, c, q), 0., r_, [(c, .004, .35)], spec=.38)          # metal mirrors the bench without turning gold
    o = obj('bench', [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, -4), (x1, y0, -4), (x1, y1, -4), (x0, y1, -4)], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m); u = o.data.uv_layers.new()
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; u.data[l.index].uv = ((v.x + 25 + v.z)/50, (v.y + 14)/38)
    return o
def area(name, loc, to, size, power, col=(1, 1, 1), fall=0.):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); C.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if fall:                                                                             # a soft box is brighter in its middle
        l.use_nodes = True; t = l.node_tree; g = t.nodes.new('ShaderNodeNewGeometry'); s = t.nodes.new('ShaderNodeVectorMath'); s.operation = 'DISTANCE'; s.inputs[1].default_value = (.5, .5, 0); t.links.new(g.outputs['Parametric'], s.inputs[0]); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .1; r.inputs[2].default_value = .72; r.inputs[3].default_value = 1.; r.inputs[4].default_value = 1 - fall; t.links.new(s.outputs['Value'], r.inputs[0]); t.links.new(r.outputs[0], t.nodes['Emission'].inputs['Strength'])
    return o
def world(sky=.10, low=.03, col=(1., .985, .96)):
    """a dim room: a little lighter above, dark at the height of the bench, so that metal has dark edges to show"""
    w = bpy.data.worlds.new('room'); S.world = w; w.cycles.sampling_method = 'NONE'; w.use_nodes = True; t = w.node_tree; g = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = -.05; r.inputs[2].default_value = .75; r.inputs[3].default_value = low; r.inputs[4].default_value = sky; r.interpolation_type = 'SMOOTHSTEP'; t.links.new(g.outputs['Generated'], s.inputs[0]); t.links.new(s.outputs[2], r.inputs[0]); b = t.nodes['Background']; b.inputs[0].default_value = rgb(*col); t.links.new(r.outputs[0], b.inputs[1])
def studio(k=1., c=(0, 0, 3)):
    """one 600 x 900 mm soft light high behind left, a white card right, nothing else but the dim room"""
    c = Vector(c); area('soft light', c + Vector((-46, 44, 62)), c, (90, 60), 105000*k, (1., .975, .94), .55); area('white card', c + Vector((52, -14, 20)), c + Vector((0, 0, 1)), (50, 40), 7600*k, (1., .985, .97), .3); area('front card', c + Vector((-30, -62, 34)), c, (44, 26), 5200*k, (.97, .985, 1.), .4); area('strip, left', c + Vector((-44, 15, 17)), c + Vector((0, 0, 1)), (5, 56), 20000*k, (1., .99, .97)); area('strip, right', c + Vector((44, 13, 17)), c + Vector((0, 0, 1)), (4, 50), 8000*k, (.95, .98, 1.)); world(.13, .03)
def camera(loc, to, lens, focus, stop, asp=.625, w=36.):
    c = bpy.data.cameras.new('camera'); c.lens = lens; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = w; c.clip_start = .5; c.clip_end = 5000; o = bpy.data.objects.new('camera', c); C.objects.link(o); loc = Vector(loc); d = (Vector(to) - loc).normalized(); o.location = loc; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.dof.use_dof = True; c.dof.focus_distance = (Vector(focus) - loc).dot(d); c.dof.aperture_fstop = stop/100; c.dof.aperture_blades = 9; S.camera = o; S.render.resolution_x, S.render.resolution_y = a.w, a.h or round(a.w*asp)
def T(x, y, z): return Matrix.Translation((x, y, z))
def Rz(d): return Matrix.Rotation(r3(d), 4, 'Z')
def Rx(d): return Matrix.Rotation(r3(d), 4, 'X')
exec(open(H + '/shots.py').read()) if os.path.exists(H + '/shots.py') and False else None
# ================================================================== the shots
STAND, LEN = .9, L.LEN*.1; WEDGE = (L.CUT['a0'] + L.CUT['a1'])/2
def motor_up(x, y, face=-90., z=0.): """rear side up, resting on its output flange, the opened wedge looking to `face` degrees"""; return T(x, y, z + LEN)@Rz(face + WEDGE)@Rx(180)
def motor_down(x, y, turn=0., z=STAND): """standing on its rear face on the three jacking feet"""; return T(x, y, z)@Rz(turn)
EXPO = .52
def loose(sub, k, i, x, y, turn=0.):
    """one single piece of a subsystem, laid on the bench at (x, y)"""
    if a.only: return
    for q, me, ms in stock(sub, False):
        if q['name'].startswith(k): v = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', v); w = np.array(Rz(turn)@M4(ms[i % len(ms)])); u = v.reshape(-1, 3)@w[:3, :3].T + w[:3, 3]; c = (u.min(0) + u.max(0))/2; o = bpy.data.objects.new(k, me); C.objects.link(o); o.matrix_world = T(x - c[0], y - c[1], -u[:, 2].min())@Rz(turn)@M4(ms[i % len(ms)]); return
def prop(k, dx=0., dy=0., turn=0., px=0., py=0.):
    """one thing from the tray of props, moved (cm) and turned round (px, py) of its own place"""; return place('props', T(dx, dy, 0)@T(px, py, 0)@Rz(turn)@T(-px, -py, 0), only=(k,))
OUTSIDE = ('window grommet', 'outside window grommet', 'outside moulded'); OPEN = [n for n in ACT if n not in ('cover', 'leads')]
def shot_hero():
    bench(); studio(); W = motor_up(3.9, -2.6, -108.); [place(n, W, True) for n in OPEN]; place('leads', W, True, only=OUTSIDE)
    V = motor_down(-4.6, 4.4, 236.); [place(n, V) for n in ACT + ['fixture', 'stand', 'leads_bench']]; prop('hexkey 4', 11.4, 5.6); loose('props', 'tray spare M3 shoulder', 1, -.6, -7.6, -25)
    camera((5, -64, 23.5), (-.35, -1.1, 3.75), 109, (3.7, -5.6, 3.6), 32)
def shot_cutaway():
    bench(); studio(); area('low card', (6, -40, 10), (0, 0, 3), (26, 12), 1500, (1., .985, .97)); W = motor_down(0, 0, -90 - WEDGE + 12); [place(n, W, True) for n in ACT]; [place(n, W) for n in ('stand', 'leads_bench')]; camera((3., -44, 21), (0, -.3, 3.1), 100, (0, -2.4, 3.6), 32)
APART = dict(cover=-214, leads=-180, stator=-152, rotor=-106, stage1=-60, housing=0, stage2=52, output=104)          # along the axis, in the order they go together
def shot_exploded():
    world(.10, .03); n = N('dark table'); obj('dark table', [(-900, -400, 0), (900, -400, 0), (900, 900, 0), (-900, 900, 0)], [(0, 1, 2, 3)], n.finish(rgb(.020, .021, .023), 0., .46, spec=.35)); area('soft light', (-46, 34, 84), (0, 0, 12), (110, 60), 190000, (1., .98, .95), .5); area('strip behind', (10, 66, 34), (0, 0, 12), (130, 10), 60000, (.94, .97, 1.)); area('front card', (-34, -90, 52), (0, 0, 12), (60, 40), 52000, (1., .99, .98)); area('white card', (74, -26, 24), (4, 0, 12), (40, 40), 26000)
    W = T(0, 0, 12.6)@Rz(-30)@Matrix.Rotation(r3(83), 4, 'Y')@T(0, 0, 2.7)@Rz(150); [place(n, W, off=(0, 0, APART[n])) for n in ACT]; camera((0, -139, 66), (0, 0, 11.6), 138, (0, -2, 12.6), 22, .52)
def bloom():
    S.use_nodes = True; t = S.node_tree; rl = next(q for q in t.nodes if q.type == 'R_LAYERS'); cp = next(q for q in t.nodes if q.type == 'COMPOSITE'); g = t.nodes.new('CompositorNodeGlare'); g.glare_type = 'FOG_GLOW'; g.threshold = 1.6; g.size = 7; g.mix = -.72; g.quality = 'MEDIUM'; t.links.new(rl.outputs['Image'], g.inputs[0]); t.links.new(g.outputs[0], cp.inputs[0])
def leg_scene(window=True, wall=.055):
    """the leg stands on its own foot on the bench, held at the hip by a slim post; returns the knee's place"""
    G = 21.; W0 = Matrix.Rotation(r3(-G), 4, 'Y')@Rx(90); fl = np.array(W0@M4(L.FOOT)@Vector((0, L.FOOT_['sole_y']*.1, 0))); W = T(0, 2.8, -fl[2] + .02)@W0; bench((-52, 30), (-50, 50)); [place(n, W, skip=('outside phase', 'outside signal', 'outside cable tie') if n == 'leads' else ()) for n in ACT + LEG]
    hip = W@Vector((0, 38., .2)); dk = plain('rig paint', (.030, .031, .033), .5, bevel=.03); hy = hip.y; rod('rig shaft', (hip.x, hy - .1, hip.z), (hip.x, hy + 6.5, hip.z), .95, mat('steel_ground')); rod('rig post', (hip.x, hy + 7.4, 0), (hip.x, hy + 7.4, hip.z + 5), 1.25, dk); block('rig clamp', (hip.x - 1.9, hy + 4.6, hip.z - 1.9), (hip.x + 1.9, hy + 9.2, hip.z + 1.9), dk, .2); block('rig foot', (hip.x - 6, hy + 2.6, 0), (hip.x + 6, hy + 13., 1.2), dk, .15)
    y = 260; obj('wall', [(-900, y, -200), (900, y, -200), (900, y, 700), (-900, y, 700)], [(0, 1, 2, 3)], plain('wall', (wall, wall*1.05, wall*1.14), .85)); em = N('window'); em.b.inputs['Emission Color'].default_value = rgb(.84, .92, 1.); em.set(em.b.inputs['Emission Strength'], em.ramp(em.xyz(em.co)[2], 60, 230, .5, 7.)); [block(f'pane {i}{j}', (-205 + i*62, y - 4, 45 + j*74), (-150 + i*62, y - 2, 113 + j*74), em.m, .1) for i in range(2) for j in range(3) if window]
    area('soft light', (-150, -70, 130), (0, 0, 42), (90, 150), 760000, (1., .975, .94), .5); area('white card', (120, -40, 60), (0, 0, 40), (70, 150), 70000, (1., .985, .97)); bloom(); area('edge light', (-60, 130, 120), (0, 0, 45), (90, 130), 420000, (.88, .95, 1.)); world(.10, .04); return W@Vector((0, 0, 2.8))
def shot_leg(): k = leg_scene(); camera((62, -200, 64), (k.x - 3.2, k.y, 40.6), 107, k, 4.5, 1.25)
def shot_knee():
    k = leg_scene(False, .085); up = Vector((0, 0, 2.4)); area('small card', (30, -34, 62), k + Vector((0, 0, 4)), (12, 30), 4600, (.98, .99, 1.)); area('bay light', (-24, -44, 78), k + Vector((-5, 0, 20)), (14, 10), 6500, (1., .99, .98)); area('strip', (34, 34, 56), k, (5, 60), 26000, (.95, .98, 1.)); area('fill', (-44, -60, 52), k, (30, 40), 9000, (.98, .99, 1.))
    camera(Vector((k.x + 32, k.y - 48.5, k.z + 13)) + up, Vector((k.x - 1.2, k.y, k.z + 2.2)) + up, 83, k + Vector((0, -3.7, 0)), 14., 1.25)
def stage(cut_n=ACT, W=None, **k): W = W or motor_up(0, 0, -90.); [place(n, W, True) for n in cut_n]; return W
def close_cam(tgt, dist, az, el, width, stop=165, lens=100):
    """a camera at `dist` from the target point, `az` from the front, `el` above level, the frame `width` wide there"""
    t = Vector(tgt); d = Vector((math.sin(r3(az))*math.cos(r3(el)), -math.cos(r3(az))*math.cos(r3(el)), math.sin(r3(el)))); camera(t + d*dist, t, lens, t, stop, w=width/dist*lens)
def shot_close_gears(): bench(); studio(); W = motor_up(0, 0, -112.); [place(n, W, True) for n in OPEN]; area('small card', (-7, -17, 7), (1, -2.5, 1.5), (9, 6), 420, (1, .985, .965)); close_cam((.85, -2.7, 1.45), 11., -20, 15, 4.)
def shot_close_windings(): bench(); studio(); W = motor_up(0, 0, 90.); [place(n, W) for n in OPEN]; area('small card', (-8, -18, 13), (0, -3, 5), (9, 6), 300, (1, .985, .965)); close_cam((.5, -3.3, 5.1), 12., 12, 36, 3.6, 130)
def shot_close_board(): bench(); studio(); place('cover', Rz(8)); area('small card', (-9, -14, 14), (0, 0, 0), (9, 6), 300, (1, .985, .965)); close_cam((.25, .25, .3), 14., -10, 46, 4.6, 140)
def shot_close_bearing(): bench(); studio(); W = motor_down(0, 0, -20.); [place(n, W, True) for n in ACT if n != 'leads']; place('stand', W); area('small card', (7, -17, 11), (-1, -2.5, 5), (9, 6), 420, (1, .985, .965)); close_cam((-1.75, -2.55, STAND + 4.75), 12., 22, 18, 3.6)
def shot_test(): bench(); studio(); place('mattest', Matrix()); camera((5, -61, 22), (0, -1.5, 1.6), 100, (0, -2, 1), 32)
globals()['shot_' + a.shot](); print('pieces, kinds:', COUNT, f'objects {len(bpy.data.objects)}, {time.time() - T0:.0f} s')
# ================================================================== film and development
if a.clay: S.view_layers[0].material_override = plain('clay', (.5, .5, .5), .5)
S.render.engine = 'CYCLES'; y = S.cycles; y.device = 'CPU'; y.samples = a.spp; y.time_limit = a.limit; y.seed = a.seed; y.use_adaptive_sampling = False; y.use_denoising = not (a.exr or a.raw); y.denoiser = 'OPENIMAGEDENOISE'; y.denoising_prefilter = 'ACCURATE'; y.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; y.max_bounces = 5; y.glossy_bounces = 4; y.diffuse_bounces = 2; y.transparent_max_bounces = 10; y.sample_clamp_indirect = 5.; y.sample_clamp_direct = 0.; y.blur_glossy = .6; y.caustics_reflective = y.caustics_refractive = False; y.use_light_tree = False
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = EXPO if a.exposure is None else a.exposure; S.render.use_persistent_data = False
if a.crop: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = map(float, a.crop.split(','))
if a.threads: S.render.threads_mode = 'FIXED'; S.render.threads = a.threads
if a.exr: S.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; S.view_layers[0].cycles.denoising_store_passes = True; S.render.image_settings.color_depth = '16'
else: S.render.image_settings.file_format = 'JPEG' if a.out.endswith('jpg') else 'PNG'; S.render.image_settings.quality = 93
S.render.filepath = os.path.abspath(a.out); os.makedirs(os.path.dirname(S.render.filepath), exist_ok=True)
if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
if a.both:                                                                                # the raw light first (noisy + denoised + passes), then the picture
    I_ = S.render.image_settings; S.view_layers[0].cycles.denoising_store_passes = True; I_.file_format = 'OPEN_EXR_MULTILAYER'; I_.color_depth = '16'; S.render.filepath = os.path.abspath(X + 'photo/' + os.path.basename(a.out).rsplit('.', 1)[0] + '.exr'); bpy.ops.render.render(write_still=True); print('raw light saved', S.render.filepath, f'{time.time() - T0:.0f} s', flush=True)
    I_.file_format = 'JPEG'; I_.color_mode = 'RGB'; I_.color_depth = '8'; I_.quality = 94; bpy.data.images['Render Result'].save_render(os.path.abspath(a.out), scene=S)
else: bpy.ops.render.render(write_still=True)
print(f'written {a.out}, {time.time() - T0:.0f} s')
