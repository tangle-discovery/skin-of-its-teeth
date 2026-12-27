"""Shared toolkit of the crew: closed solids, fast.   Units mm, degrees.  Actuator frame: z = 0 rear face, output at +z, angle 0 = +x, UP = +y (thigh), DOWN = -y (shin, straight leg).
    from kit import *
    S = Sub('stator')                                          # one subsystem = one file crew/<name>.py = one output crew/out/<name>.npz
    S.add('tooth wedge', 'fr4', solid, at=polar(36, a0=5), saw=True, why='closes the slot')      # one named solid, placed many times: every placement counts as one piece
    S.save()                                                   # prints pieces, kinds, triangles, seconds; refuses solids that are empty or not closed
Solids are manifold3d.Manifold: a + b joins, a - b cuts, a ^ b intersects, .translate((x,y,z)), .rotate((rx,ry,rz)), .volume(), .bounding_box().
saw: True = the cutaway's wedge saws it (housings, windings, rings); False = stays whole in the cutaway (gears, shafts, pins, balls, screws)."""
import os, sys, json, math, time; os.environ.setdefault('OMP_NUM_THREADS', '1'); os.nice(max(0, 8 - os.nice(0)))          # builders step aside for the pictures
import numpy as np, manifold3d as mf
from manifold3d import Manifold, CrossSection
H = os.path.dirname(os.path.abspath(__file__)); OUT = H + '/out'; os.makedirs(OUT, exist_ok=True); PI = math.pi; cos = lambda a: math.cos(math.radians(a)); sin = lambda a: math.sin(math.radians(a))
def seg(r): return int(min(160, max(12, 8*round(PI*r/.9/8 + 1))))                                    # facets of a circle of radius r: 0.9 mm, 12 to 160
sys.path.insert(0, H); import slot; slot.hold('geo')                                              # see slot.py
# ---------------------------------------------------------------- profiles and solids
def circle(r, x=0, y=0, n=None): return CrossSection.circle(r, n or seg(r)).translate((x, y))
def poly(P): c = CrossSection([np.asarray(P, float)]); return c if c.area() > 0 else CrossSection([np.asarray(P, float)[::-1]])
def rect(x0, x1, y0, y1, r=0.):                                                                       # r rounds the corners
    c = CrossSection.square((x1 - x0 - 2*r, y1 - y0 - 2*r)).translate((x0 + r, y0 + r)); return c.offset(r, mf.JoinType.Round, 2., 24) if r > 0 else c
def _ext_steps(cs, z0, z1, c=0.):
    """extrude a cross-section or a list of points; c breaks the edges at both ends by a chamfer"""
    cs = cs if isinstance(cs, CrossSection) else poly(cs)
    if c <= 0: return cs.extrude(z1 - z0).translate((0, 0, z0))
    k = 3; i = cs.offset(-c, mf.JoinType.Miter, 2.); m = cs.extrude(z1 - z0 - 2*c).translate((0, 0, z0 + c))
    return m + sum((cs.offset(-c*(j + .5)/k, mf.JoinType.Miter, 2.).extrude(z1 - z0 - 2*c*(1 - (j + 1)/k)).translate((0, 0, z0 + c*(1 - (j + 1)/k))) for j in range(k)), Manifold())
def ext(cs, z0, z1, c=0.):
    """extrude a cross-section or a list of points; c breaks the edges at both ends by a true 45 degree chamfer (small steps where a contour is too fine for it)"""
    cs = cs if isinstance(cs, CrossSection) else poly(cs)
    if c <= 0: return _ext_steps(cs, z0, z1)
    O, I = [], []
    for P in cs.simplify(.003).to_polygons():
        P = np.asarray(P, float); e = np.roll(P, -1, 0) - P; n = np.c_[-e[:, 1], e[:, 0]]/np.linalg.norm(e, axis=1)[:, None]; m = np.roll(n, 1, 0); k = 1 + (n*m).sum(1); Q = P + c*(n + m)/np.maximum(k, .25)[:, None]
        if ((np.roll(Q, -1, 0) - Q)*e).sum(1).min() <= 0: return _ext_steps(cs, z0, z1, c)
        O.append(P); I.append(Q)
    T = np.asarray(mf.triangulate(I)); N = sum(map(len, O)); o, i = np.vstack(O), np.vstack(I); V = np.vstack([np.c_[a, np.full(N, z)] for a, z in ((i, z0), (o, z0 + c), (o, z1 - c), (i, z1))]); F = [T[:, ::-1], T + 3*N]; b = 0
    for P in O:
        a = b + np.arange(len(P)); d = np.roll(a, -1); b += len(P)
        for r in range(3): F += [np.c_[a + r*N, d + r*N, d + r*N + N], np.c_[a + r*N, d + r*N + N, a + r*N + N]]
    m = mesh(V, np.vstack(F)); ref = cs.area()*(z1 - z0); return m if m.status() == mf.Error.NoError and .8*ref < m.volume() <= 1.001*ref else _ext_steps(cs, z0, z1, c)
def turn(P, n=None): """revolve a closed profile [(r, z), ...] round z; draw your chamfers and fillets into it"""; P = np.asarray(P, float); return poly(P).revolve(n or seg(P[:, 0].max()))
def cyl(r, z0, z1, c=0., x=0, y=0, n=None):
    m = turn([(0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)] if c > 0 else [(0, z0), (r, z0), (r, z1), (0, z1)], n or seg(r)); return m.translate((x, y, 0)) if x or y else m
def ring(r0, r1, z0, z1, c=0., n=None): return turn([(r0 + c, z0), (r1 - c, z0), (r1, z0 + c), (r1, z1 - c), (r1 - c, z1), (r0 + c, z1), (r0, z1 - c), (r0, z0 + c)] if c > 0 else [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], n)
def box(x0, x1, y0, y1, z0, z1, r=0., c=0.): return ext(rect(x0, x1, y0, y1, r), z0, z1, c)
def sector(r0, r1, a0, a1, z0, z1, c=0.):
    k = max(2, int(abs(a1 - a0)*math.radians(1)*r1/.8) + 2); A = np.linspace(a0, a1, k); return ext([(r1*cos(a), r1*sin(a)) for a in A] + [(r0*cos(a), r0*sin(a)) for a in A[::-1]], z0, z1, c)
def torus(R, r, z=0, n=14): return turn([(R + r*cos(a), z + r*sin(a)) for a in np.linspace(0, 360, n, endpoint=False)])                                     # O-ring, bead
def join(L): return Manifold.batch_boolean(list(L), mf.OpType.Add)
def radial(m, a, r=0., z=0.): """a solid modelled standing on z (its +z) pointing outward at angle a, from radius r, height z"""; return m.rotate((0, 90, 0)).translate((r, 0, z)).rotate((0, 0, a))
def mesh(V, T): return Manifold(mf.Mesh(np.asarray(V, 'f4'), np.asarray(T, 'u4')))
def sweep(path, r, n=10, closed=False, flat=None):
    """round wire, cable or pipe along points (n x 3); r may be a list, one per point; flat=(w, h) makes a strip.  Use bend() for bends with a true radius."""
    P = np.asarray(path, float); K = len(P); r = np.broadcast_to(r, K); T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    u = np.cross(T[0], (0, 0, 1.)); u = np.cross(T[0], (1., 0, 0)) if np.linalg.norm(u) < .2 else u; u /= np.linalg.norm(u); V = []; U = []
    for i in range(K): u = u - T[i]*(u@T[i]); u /= np.linalg.norm(u); U.append(u.copy())
    tw = 0.
    if closed: e = U[-1] - T[0]*(U[-1]@T[0]); e /= np.linalg.norm(e); tw = math.atan2(np.cross(e, U[0])@T[0], e@U[0])
    A = np.linspace(0, 2*PI, n, endpoint=False) if flat is None else None; Q = np.c_[np.cos(A), np.sin(A)] if flat is None else np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])*np.array(flat)/2; m = len(Q)
    for i in range(K): c, s = math.cos(tw*i/K), math.sin(tw*i/K); a = U[i]*c + np.cross(T[i], U[i])*s; b = np.cross(T[i], a); V.append(P[i] + (r[i] if flat is None else 1.)*(Q[:, :1]*a + Q[:, 1:]*b))
    V = np.vstack(V); F = [(i*m + j, i*m + (j + 1) % m, ((i + 1) % K)*m + (j + 1) % m, ((i + 1) % K)*m + j) for i in range(K if closed else K - 1) for j in range(m)]; T_ = [t for a, b, c, d in F for t in ((a, b, c), (a, c, d))]
    if not closed: T_ += [(0, j + 1, j) for j in range(1, m - 1)] + [((K - 1)*m, (K - 1)*m + j, (K - 1)*m + j + 1) for j in range(1, m - 1)]
    o = mesh(V, T_); return o if o.volume() > 0 else mesh(V, [t[::-1] for t in T_])
def bend(P, R=3., step=.6):
    """polyline with rounded corners of radius R (as a pipe bender makes them) -> points for sweep"""
    P = [np.asarray(p, float) for p in P]; o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u/lu, v/lv; th = math.acos(max(-1, min(1, u@v)))
        if th > 3.1: continue
        d = min(R/math.tan(th/2), lu*.48, lv*.48); k = max(3, int((PI - th)*d*math.tan(th/2)/step) + 2)
        for t in np.linspace(0, 1, k): o.append((1 - t)**2*(b + u*d) + 2*t*(1 - t)*b + t*t*(b + v*d))
    return np.array(o + [P[-1]])
def spline(P, k=8): """smooth curve through points (Catmull-Rom): loose cables"""; P = np.asarray(P, float); Q = np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]]); return np.array([.5*(2*Q[i] + (Q[i+1] - Q[i-1])*t + (2*Q[i-1] - 5*Q[i] + 4*Q[i+1] - Q[i+2])*t*t + (3*Q[i] - Q[i-1] - 3*Q[i+1] + Q[i+2])*t**3) for i in range(1, len(Q) - 2) for t in np.linspace(0, 1, k, endpoint=False)] + [P[-1]])
def helix(R, r, pitch, turns, z0=0., n=10, k=28): t = np.linspace(0, turns, int(turns*k) + 1); return sweep(np.c_[R*np.cos(2*PI*t), R*np.sin(2*PI*t), z0 + pitch*t], r, n)       # coil spring, lacing
def text(s, size, h, z=0., center=True):
    """raised letters lying in the xy plane, h high (subtract them to engrave)"""
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    P = [np.asarray(q, float)[:-1] for q in TextPath((0, 0), s, size=size, prop=FontProperties(family='DejaVu Sans', weight='bold')).to_polygons() if len(q) > 3]; c = CrossSection.even_odd(P); b = c.bounds(); return (c.translate((-(b[0] + b[2])/2, -(b[1] + b[3])/2)) if center else c).extrude(h).translate((0, 0, z))
def wrap(m, r):
    """bends a flat solid (x = along the circumference, y = along the axis, z = height) round a cylinder of radius r; its middle goes to angle 0, y to z.  For engraving: housing - wrap(text(...).translate((0, z, -.2)), 40)"""
    m = m.refine_to_length(1.2)
    def f(v): v = np.asarray(v); a = v[:, 0]/r; q = r + v[:, 2]; return np.c_[q*np.cos(a), q*np.sin(a), v[:, 1]]
    m = m.warp_batch(f); return m if m.volume() > 0 else m
# ---------------------------------------------------------------- hardware
PITCH = {1.: .25, 1.2: .25, 1.4: .3, 1.6: .35, 2.: .4, 2.5: .45, 3.: .5, 4.: .7, 5.: .8, 6.: 1., 8.: 1.25}
def thread(d, z0, z1, p=None, fit=0.): """external thread with a true helix, major diameter d - fit; ends run out"""; p = p or PITCH[d]; R = d/2 - fit/2; h = .6*p; n = 20; L = z1 - z0; P = [((R - h*abs(1 - 2*i/n))*cos(360*i/n), (R - h*abs(1 - 2*i/n))*sin(360*i/n)) for i in range(n)]; t = CrossSection([np.array(P)]).extrude(L, max(2, int(L/p*12)), 360*L/p).translate((0, 0, z0)); return t ^ cyl(R + .01, z0, z1, min(h, L/3), n=24)
HEAD = dict(socket=lambda d: (.75*d + .75*(d < 2) * .1, d), button=lambda d: (.875*d, .55*d), csk=lambda d: (.93*d, .52*d), hex=lambda d: (.9*d, .65*d), low=lambda d: (.9*d, .4*d))
def screw(d, l, head='socket', shoulder=None):
    """metric screw: under-head plane at z = 0, shank down to z = -l, head above (csk: head top flush at z = 0, l over all).  Hex socket, chamfered head, true thread; shoulder=(diameter, length) makes a shoulder screw"""
    R, k = HEAD[head](d); af = dict(socket=.83*d, button=.62*d, csk=.62*d, hex=0, low=.65*d)[head]; e = .08*d; hexa = lambda a, z0, z1: cyl(a/math.sqrt(3), z0, z1, n=6)
    if head == 'csk': b = turn([(0, -k), (d/2, -k), (R, -.06*d), (R, 0), (0, 0)], 32); top, deep = 0., .7*k
    elif head == 'hex': b = hexa(1.65*d, 0, k) ^ turn([(0, 0), (R*1.1, 0), (R*1.1, k*.8), (R*.88, k), (0, k)], 32); top, deep = k, 0
    elif head == 'button': b = turn([(0, 0), (R, 0), (R, .1*d), (R*.86, k*.62), (R*.55, k), (0, k)], 32); top, deep = k, .6*k
    else: b = turn([(0, 0), (R - e*.4, 0), (R, e*.4), (R, k - e), (R - e, k), (0, k)], 32); top, deep = k, .55*k
    if af: b = b - hexa(af, top - deep, top + 1) - turn([(0, top - .5*af), (af*.62, top + .02), (0, top + .02)], 24)
    zs = -k if head == 'csk' else 0.; s = cyl(d/2*.985, zs - .6*PITCH.get(d, .2*d), zs + .01, n=24)
    if shoulder: D, q = shoulder; b = b + cyl(D/2, -q, .01, .15); return b + cyl(d/2*.84, -q - .4*d, -q + .01, n=20) + thread(d, -q - l, -q - .3*d)
    return b + s + thread(d, -l, zs - .3*PITCH.get(d, .2*d))
def washer(d, D=None, t=None): D = D or 2.*d + .5; t = t or max(.3, .17*d); return ring(d*.535, D/2, 0, t, min(.06, t/5))
def spring_washer(d): t = .22*d; a = np.linspace(8, 352, 40); return sweep(np.c_[.8*d*np.cos(np.radians(a)), .8*d*np.sin(np.radians(a)), t/2 + .5*t*(a - 180)/360], 1, flat=(.42*d, t))
def nut(d, h=None): h = h or .8*d; return (cyl(1.65*d/math.sqrt(3), 0, h, n=6) ^ turn([(0, 0), (.86*d, 0), (.95*d, .1*d), (.95*d, h - .1*d), (.86*d, h), (0, h)], 32)) - cyl(d*.46, -1, h + 1, n=20)
def insert(d, l): """wire thread insert (Helicoil) for a hole of size d, from z = 0 down"""; p = PITCH[d]; return helix(d/2 + .08*p, .36*p, p, l/p - .7, -l + .4*p, n=6, k=18)
def circlip(d, t=None, inner=False, b=None):
    """retaining ring for a shaft (or bore) of diameter d, ears with holes, gap at angle 0, thickness t from z = 0"""
    t = t or max(.4, .04*d + .3); b = b or max(.6, .1*d); R = d/2; r0, r1 = (R - .04*d, R - .04*d + b) if not inner else (R + .04*d - b, R + .04*d); s = 1 if not inner else -1; re = r1 + .35*b if not inner else r0 - .35*b; e = .75*b; a = math.degrees((e + .35*b)/re)
    m = circle(r1) - circle(r0) - poly([(0, 0), (3*R*cos(a), -3*R*sin(a)), (3*R*cos(a), 3*R*sin(a))]); m += sum((circle(e, re*cos(q), re*sin(q)) for q in (a, -a)), CrossSection()); m -= sum((circle(e*.42, re*cos(q), re*sin(q)) for q in (a, -a)), CrossSection()); return ext(m, 0, t, min(.05, t/6))
def bearing(d, D, w, n, ball=None, shield=False):
    """deep-groove ball bearing from z = 0 to w -> dict of (material, solid, placements, saw): rings with real grooves, n balls, pressed cage in two halves, rivets, shields"""
    pm = (d + D)/4; b = ball or .31*(D - d); t = .17*(D - d); z = w/2; g = b*.52; c = min(.2, w*.06); ri, ro = pm - b*.36, pm + b*.36; rec = lambda s: cyl(D, z + s*w*.36 if s > 0 else -1, w + 1 if s > 0 else z - w*.36)
    I = ring(d/2, ri, 0, w, c) - torus(pm, g, z, 20); O = ring(ro, D/2, 0, w, c) - torus(pm, g, z, 20)
    wv = [(pm + 0*a, a) for a in np.linspace(0, 360, n*12, endpoint=False)]; half = lambda s: join([ring(pm - b*.16, pm + b*.16, z + s*b*.06 - .001, z + s*b*.06 + .09*b + .001) if s > 0 else ring(pm - b*.16, pm + b*.16, z + s*b*.06 - .09*b - .001, z + s*b*.06 + .001)] + [((Manifold.sphere(b*.62, 20) - Manifold.sphere(b*.53, 20)) ^ ring(pm - b*.16, pm + b*.16, z - (b if s < 0 else 0) + s*b*.06, z + (b if s > 0 else 0) + s*b*.06).translate((-pm, 0, -z))).translate((pm, 0, z)).rotate((0, 0, 360*i/n)) for i in range(n)]) - join([cyl(b*.5, z - .3*b, z + .3*b, x=pm*cos(360*i/n), y=pm*sin(360*i/n)) ^ cyl(D, z + s*b*.0, z + s*b*.155) if s > 0 else cyl(b*.5, z - .155*b, z + .001, x=pm*cos(360*i/n), y=pm*sin(360*i/n)) for i in range(n)])
    o = dict(inner=('bearing_steel', I, [EYE], False), outer=('bearing_steel', O, [EYE], True), balls=('bearing_steel', Manifold.sphere(b/2, 24), [at(pm*cos(a), pm*sin(a), z) for a in np.arange(n)*360/n], False), cage_a=('brass', half(1), [EYE], False), cage_b=('brass', half(-1), [EYE], False), rivets=('steel_plain', cyl(.09*b, -.2*b, .2*b, n=10), [at(pm*cos(a), pm*sin(a), z) for a in (np.arange(n) + .5)*360/n], False))
    if shield: s = ring(ri + .04*(D - d), ro + .001, 0, .06*w + .05, .02); o.update(shield_a=('stainless', s, [at(z=.01)], True), shield_b=('stainless', s, [at(z=w - .06*w - .06)], True))
    return o
# ---------------------------------------------------------------- placements: 4 x 4 matrices
EYE = np.eye(4)
def at(x=0, y=0, z=0, rx=0, ry=0, rz=0):
    """rotate about x, then y, then z (degrees), then move"""
    m = np.eye(4)
    for ax, a in ((0, rx), (1, ry), (2, rz)):
        if a: q = np.eye(4); i, j = ((1, 2), (2, 0), (0, 1))[ax]; q[i, i] = q[j, j] = cos(a); q[i, j] = -sin(a); q[j, i] = sin(a); m = q@m
    m[:3, 3] = x, y, z; return m
def polar(n, r=0., a0=0., z=0., spin=True, angles=None): """n placements round the axis: moved out by r along +x, then turned (spin=False keeps their orientation)"""; return [at(rz=a)@at(x=r, z=z) if spin else at(r*cos(a), r*sin(a), z) for a in (angles if angles is not None else a0 + np.arange(n)*360/n)]
def outward(n, r, z, a0=0., angles=None): """for things modelled along z that must point outward (screws in the rim: head at radius r)"""; return [at(rz=a)@at(x=r, z=z, ry=90) for a in (angles if angles is not None else a0 + np.arange(n)*360/n)]
def moved(m, T): return m.transform(np.asarray(T)[:3, :4])
_cad = None
def cad(i):
    """a solid of the engineering CAD (crew/cad.npz) by its id, e.g. cad('housing'); several bodies come joined.  cad_bodies(i) gives them one by one.  cad_ids() lists them"""
    global _cad; _cad = _cad or np.load(H + '/cad.npz'); return mesh(_cad[i + '|V'], _cad[i + '|T'])
def cad_bodies(i): return cad(i).decompose()
def cad_ids(): np_ = np.load(H + '/cad.npz'); return sorted({k.split('|')[0] for k in np_.files})
class Sub:
    def __init__(s, name): s.name, s.P, s.t0 = name, [], time.time()
    def add(s, name, mat, solid, at=None, saw=True, why=''):
        import layout; assert mat in layout.MATERIALS, f'{name}: unknown material {mat}; see layout.MATERIALS'
        assert solid is not None and not solid.is_empty() and solid.status() == mf.Error.NoError and solid.volume() > 0, f'{s.name}: "{name}" is empty or not a closed solid ({solid.status() if solid is not None else None})'; assert name not in [p[0] for p in s.P], f'two parts called {name}'
        s.P.append((name, mat, solid, [EYE] if at is None else list(at), bool(saw), why)); return solid
    def bearing(s, name, b, place=None, **skip):
        for k, (mat, m, T, saw) in b.items(): s.add(f'{name} {k}', mat, m, [(place if place is not None else EYE)@t for t in T], saw)
    def save(s):
        o, meta = {}, []
        for i, (n, mat, m, T, saw, why) in enumerate(s.P): q = m.to_mesh(); o[f'{i}|V'] = np.asarray(q.vert_properties, 'f4')[:, :3]; o[f'{i}|T'] = np.asarray(q.tri_verts, 'i4'); o[f'{i}|M'] = np.asarray(T, 'f4'); meta.append(dict(name=n, mat=mat, n=len(T), saw=saw, why=why))
        o['meta'] = np.array(json.dumps(meta)); np.savez_compressed(f'{OUT}/{s.name}.tmp.npz', **o); os.replace(f'{OUT}/{s.name}.tmp.npz', f'{OUT}/{s.name}.npz'); print(f"{s.name}: {sum(q['n'] for q in meta)} pieces of {len(meta)} kinds, {sum(len(o[f'{i}|T']) for i in range(len(meta)))} triangles stored, {time.time() - s.t0:.1f} s")
