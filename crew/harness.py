"""harness: every cable outside the actuator and the boards: hip connectors, trunk on the back flange, spare coil, loop behind the knee, breakouts to ankle and foot.  WORLD coordinates, knee bent by layout.FLEX."""
from kit import *; import layout as L
from scipy.optimize import minimize
S = Sub('harness'); rng = np.random.default_rng(41); nrm = lambda v: np.asarray(v, float)/np.linalg.norm(v)
sh = lambda P: np.array([L.put(L.SHIN, p) for p in np.atleast_2d(P)]); ft = lambda P: np.array([L.put(L.FOOT, p) for p in np.atleast_2d(P)]); SM, FM = np.asarray(L.SHIN), np.asarray(L.FOOT); SR, FR = SM[:3, :3], FM[:3, :3]
# ---------------------------------------------------------------- curved axes
def skin(W, m, n, closed):
    i, j = np.meshgrid(np.arange(m if closed else m - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); a, b, c, d = i*n + j, i*n + (j + 1) % n, ((i + 1) % m)*n + (j + 1) % n, ((i + 1) % m)*n + j; T = np.vstack([np.c_[a, b, c], np.c_[a, c, d]])
    if not closed: q = (m - 1)*n; T = np.vstack([T, [(0, k + 1, k) for k in range(1, n - 1)], [(q, q + k, q + k + 1) for k in range(1, n - 1)]])
    o = mesh(W, T); return o if o.volume() > 0 else mesh(W, T[:, ::-1])
def axes(p, z, x=(1, 0, 0), roll=0.):
    """placement at p with local z along z and local x as near to x as possible"""
    z = nrm(z); x = np.asarray(x, float); x = x - z*(x@z); x = nrm(x) if np.linalg.norm(x) > 1e-3 else nrm(np.cross(z, (.3, .5, .8))); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p; return m@at(rz=roll)
class Path:
    """a cable axis: arc length s, frames that do not twist"""
    def __init__(p, P, step=1.):
        P = np.asarray(P, float); k = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]; P = P[k]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; p.L = d[-1]; p.s = np.linspace(0, p.L, max(3, int(p.L/step) + 1)); p.P = np.c_[tuple(np.interp(p.s, d, P[:, i]) for i in range(3))]
        T = np.gradient(p.P, p.s, axis=0); p.T = T/np.linalg.norm(T, axis=1)[:, None]; u = np.cross(p.T[0], (0, 0, 1.)); u = np.array([1., 0, 0]) if np.linalg.norm(u) < .3 else u; U = []
        for t in p.T: u = u - t*(u@t); u = u/np.linalg.norm(u); U.append(u)
        p.U = np.array(U)
    def g(p, s):
        s = np.atleast_1d(np.asarray(s, float)); f = lambda A: np.c_[tuple(np.interp(s, p.s, A[:, i]) for i in range(3))]; P, T, U = f(p.P), f(p.T), f(p.U); T /= np.linalg.norm(T, axis=1)[:, None]; U -= T*(U*T).sum(1)[:, None]; U /= np.linalg.norm(U, axis=1)[:, None]
        P = P + T*np.minimum(s, 0)[:, None] + T*np.maximum(s - p.L, 0)[:, None]; return P, T, U, np.cross(T, U)
    def fr(p, s, ref=(1, 0, 0), roll=0.): P, T, _, _ = p.g(s); return axes(P[0], T[0], ref, roll)
    def near(p, q): return p.s[np.linalg.norm(p.P - np.asarray(q), axis=1).argmin()]
    def rev(p, prof, n=20, ds=1.5):
        """a closed profile of (s, r) carried round the axis: sleeve, label, boot"""
        Q = []
        for a, b in zip(prof, list(prof[1:]) + [prof[0]]): k = max(1, int(abs(b[0] - a[0])/ds)); Q += [(a[0] + (b[0] - a[0])*i/k, a[1] + (b[1] - a[1])*i/k) for i in range(k)]
        Q = np.array(Q); P, T, U, V = p.g(Q[:, 0]); A = np.arange(n)*2*PI/n; return skin((P[:, None] + Q[:, 1, None, None]*(np.cos(A)[None, :, None]*U[:, None] + np.sin(A)[None, :, None]*V[:, None])).reshape(-1, 3), len(Q), n, True)
    def sleeve(p, s0, s1, r0, r1, c=.35, n=20): return p.rev([(s0 + c, r1), (s1 - c, r1), (s1, r1 - c*.8), (s1, r0), (s0, r0), (s0, r1 - c*.8)], n)
    def print(p, txt, size, s, R, ref, h=.09):
        """lettering that follows the cable, facing ref"""
        P, T, U, V = [q[0] for q in p.g(s)]; f = math.atan2(np.dot(ref, V), np.dot(ref, U)); m = text(txt, size, h + .05).refine_to_length(1.)
        def w(v): v = np.asarray(v); P, T, U, V = p.g(s + v[:, 0]); a = f - v[:, 1]/R; q = (R - .05 + v[:, 2])[:, None]; return P + q*(np.cos(a)[:, None]*U + np.sin(a)[:, None]*V)
        return m.warp_batch(w)
    def strand(p, a, phi, pitch, r, s0=0., s1=None, n=8, wob=0., step=1.6):
        s1 = p.L if s1 is None else s1; s = np.linspace(s0, s1, max(4, int((s1 - s0)/step))); P, T, U, V = p.g(s); f = phi + 2*PI*s/pitch; ra = a + wob*np.sin(s*.13 + phi*3); return sweep(P + np.c_[ra*np.cos(f)]*U + np.c_[ra*np.sin(f)]*V, r, n)
    def cable(p, r, s0=0., s1=None, n=20, step=1.4): s1 = p.L if s1 is None else s1; return sweep(p.g(np.linspace(s0, s1, max(3, int((s1 - s0)/step))))[0], r, n)
    def braid(p, s0, s1, R, n=36, cells=12, step=.95, h=.34):
        """braided sleeve: the diamonds of the crossing strands stand proud"""
        s = np.linspace(s0, s1, max(4, int((s1 - s0)/step))); A = np.arange(n)*2*PI/n; P, T, U, V = p.g(s); f = lambda x: np.abs(x/(2*PI) % 1 - .5)*2; X = A[None]*cells; Y = (s*cells/R)[:, None]*.5; w = np.maximum(f(X/2 + Y), f(X/2 - Y + PI)) if cells % 2 == 0 else 0*X; r = R - h + h*w
        return skin((P[:, None] + r[..., None]*(np.cos(A)[None, :, None]*U[:, None] + np.sin(A)[None, :, None]*V[:, None])).reshape(-1, 3), len(s), n, False)
    def ribbon(p, s0, s1, R, pitch, w, t, k=22, phi=0.):
        """spiral wrap: a flat strip wound round the cable"""
        K = int((s1 - s0 - w)/pitch*k) + 1; s = np.linspace(s0 + w/2, s1 - w/2, K); f = phi + 2*PI*s/pitch; V_ = []; h = w/2; c = min(.3, w*.08)
        for ds, r in ((-h, R), (-h/3, R), (h/3, R), (h, R), (h, R + t - c), (h - c, R + t), (h/3, R + t), (-h/3, R + t), (-h + c, R + t), (-h, R + t - c)): P, T, U, V = p.g(s + ds); V_.append(P + r*(np.cos(f)[:, None]*U + np.sin(f)[:, None]*V))
        return skin(np.stack(V_, 1).reshape(-1, 3), K, 10, False)
def elastica(A, ta, B, tb, Len, n=90):
    """a loose cable between two clamps: the curve of least bending with the given length and end directions"""
    A, ta, B, tb = [np.asarray(v, float)[:2] for v in (A, ta, B, tb)]; a0, a1 = math.atan2(ta[1], ta[0]), math.atan2(tb[1], tb[0]); a1 = (a1 - a0 + PI) % (2*PI) - PI + a0; s = (np.arange(n) + .5)/n; K = np.arange(1, 9); B_ = np.sin(PI*np.outer(s, K)); th = lambda q: a0 + (a1 - a0)*s + B_@q
    c = lambda q: ((Len/n*np.c_[np.cos(th(q)), np.sin(th(q))].sum(0)) - (B - A))/10; r = minimize(lambda q: ((K*q)**2).sum(), np.r_[0, -.9, np.zeros(6)], constraints=[dict(type='eq', fun=c)], method='SLSQP', options=dict(maxiter=200)); t = th(r.x); return A + np.vstack([[0, 0], np.cumsum(Len/n*np.c_[np.cos(t), np.sin(t)], 0)]), Len/n/np.abs(np.diff(t)).max()
# ---------------------------------------------------------------- hardware in the frame of the cable: z along it, +x toward the surface it is screwed to
def pclip(R, wall):
    """rubber-lined P-clip: cable radius R, surface at x = wall; the tab leaves toward +y; -> strap, liner, y of the screw"""
    r1 = R + 1.2; y = wall + 4.4; w = 5.; st = ext(circle(wall) + rect(wall - 2.1, wall, 0, y + 4.4, .9) - rect(wall - 1.1, wall - 1., wall*.5, y + 9) - circle(r1), -w, w, .15) - cyl(1.65, -4, 4, n=20).rotate((0, 90, 0)).translate((wall, y, 0)); return st, turn([(R, -w - .9), (R + 1.9, -w - .9), (R + 2.1, -w - .06), (r1, -w - .06), (r1, w + .06), (R + 2.1, w + .06), (R + 1.9, w + .9), (R, w + .9)], 28), y
def tie(R, tail, w=2.5): return (ring(R, R + 1.05, -w/2, w/2, .15, n=26) + box(R + .1, R + 3.7, -2.5, 2.3, -w/2 - .85, w/2 + .85, .5, .25) + box(R + 1.35, R + 2.4, 2, 2.3 + tail, -w/2, w/2, 0, .12)) - box(R + 2.4, R + 2.75, -3, 3, -w/2 + .3, w/2 - .3) - cyl(R, -9, 9, n=26)
def lacing(R): return torus(R + .32, .34, -.33, 6) + torus(R + .32, .34, .33, 6) + sweep(np.array([(R + .5, -1.2, -.8), (R + 1.05, -.3, .5), (R + 1.2, .5, -.3), (R + .7, 1.1, .6), (R + .6, 2.6, 1.5)]), .34, 6) + sweep(np.array([(R + .5, 1.2, -.8), (R + 1.1, .3, .3), (R + 1.0, -.7, .1), (R + .6, -2.4, -1.3)]), .34, 6)
def knurl(R, z0, z1, n=44, d=.35, c=.3): return ext([((R if i % 2 else R - d)*cos(180*i/n), (R if i % 2 else R - d)*sin(180*i/n)) for i in range(2*n)], z0, z1, c)
tag = lambda t, size, R: wrap(text(t, size, .14).rotate((0, 0, 90)), R - .02)
X_ = lambda x, y, z: axes((x, y, z), (-1, 0, 0), (0, 1, 0))                                       # a screw standing on a surface that looks toward -x
SX = lambda x, y, z: SM@X_(x, y, z)
# ================================================================ 1 axes of the cables
RT = 4.9; XT = -26 - (RT + 2.2); ZT = 35.5                                                       # trunk: radius, distance, lane on the flange
HS, HP = np.array([-38., 337., 40.]), np.array([-38., 337., 14.5])                               # hip connectors on their shelf: signals, power
DU, DL = np.array([-sin(35.), -cos(35.), 0]), np.array([sin(42.), -cos(42.), 0])                  # the clamps are tilted 35 and 42 deg so that the tight bends stand still and only the wide one moves (DL in the shin frame)
KT = np.array([-43., 95., 28.]); KB = np.array([-44., -84., 28.])                                # clamp blocks above (thigh) and below (shin frame) the knee
RB = 4.4; RW = RB + .95; SJ = 27.                                                                # loop: bundle radius, over the spiral wrap; SJ: where the branch from the front bay joins
def need(A, B, r=61.):                                                                           # length that still passes round the actuator when the leg is straight
    a, b = np.hypot(*A[:2]), np.hypot(*B[:2]); return math.sqrt(a*a - r*r) + math.sqrt(b*b - r*r) + max(0, (math.atan2(B[1], B[0]) - math.atan2(A[1], A[0])) % (2*PI) - math.acos(r/a) - math.acos(r/b))*r
LA, LB = KT + DU*7, KB - DL*7; LL = need(LA, LB) + 3; p2, Rb = elastica(LA, DU, sh(LB)[0], SR@DL, LL); print(f'loop: {LL:.0f} long between the clamps, smallest bend radius {Rb:.0f} mm = {Rb/2/RB:.1f} bundle diameters = {Rb/2.4:.0f} wire diameters')
loop = Path(np.vstack([np.c_[p2, np.full(len(p2), 28.)], sh(KB + DL*7)]), 1.)
trunk = Path(np.vstack([spline([HS - (0, 14, 0), HS - (0, 23, .2), (XT - 1., 304, ZT + .9), (XT, 292, ZT), (XT, 268, ZT), (XT - .3, 215, ZT + .3), (XT, 185, ZT), (XT - .3, 156, ZT - .3), (XT, 136, ZT), (XT, 126, ZT - .2), (XT - .9, 116.5, ZT - 2.6), KT - DU*9 + (0, 0, .4), KT - DU*5], 10), [KT], loop.P[loop.s < SJ - 12.8]]), 1.)
jp, jt, _, _ = [q[0] for q in loop.g(SJ)]; BD = nrm(jt + np.array([-.15, .15, -.7])); BE = jp - BD*15                                  # the branch enters the breakout along BD
branch = Path(spline([(-14, 74, 44.5), (-14.6, 69, 49), (-18, 63.5, 55), (-25.5, 60.5, 57), (-37, 63, 56.2), BE - BD*8, BE], 12), .8)
EJ = loop.L - 7.                                                                                 # loop axis ends under the lower block
# ================================================================ 2 trunk in braided sleeve
S.add('trunk braided sleeve', 'braid', trunk.braid(0, trunk.L, RT, step=.8), why='carries data, foot and ankle sensor lines from the hip to the knee')
for i, (a, b) in enumerate(((-1., 14.), (trunk.L - 13.6, trunk.L + .5))): S.add(f'trunk heat-shrink end {i + 1}', 'heatshrink', trunk.sleeve(a, b, RT + .02, RT + .75), why='stops the braid from fraying')
sT = lambda y: trunk.s[np.abs(trunk.P[:, 1] - y).argmin()]
st, ln, hy = pclip(RT, -26 - XT); CY = [130., 185., 240., 295.]; TC = [trunk.fr(sT(y), (1, 0, 0)) for y in CY]
flat = lambda y: axes((XT, y, ZT if y > 140 else trunk.g(sT(y))[0][0][2]), (0, 1, 0), (1, 0, 0)); TC = [flat(y) for y in CY]     # +y of the clip = toward z 24
S.add('P-clip strap M3', 'stainless', st, TC, why='holds the trunk every 45 to 55 mm'); S.add('P-clip rubber lining', 'rubber', ln, TC, why='keeps the strap from cutting the braid')
H3 = [(T@np.array([-26 - XT - 2.1, hy, 0, 1]))[:3] for T in TC]; S.add('P-clip screw M3 x 6', 'steel_black', screw(3., 6.), [X_(p[0] - 1.16, p[1], p[2])@at(rz=rng.uniform(0, 60)) for p in H3], False, why='into the thigh flange'); S.add('P-clip spring washer 3', 'spring_steel', ring(1.6, 2.7, 0, .66, .06) - box(0, 4, -.25, .25, -1, 2).rotate((25, 0, 0)), [X_(p[0] - .5, p[1], p[2])@at(rz=rng.uniform(0, 360)) for p in H3], why='keeps the screw tight'); S.add('P-clip washer 3', 'stainless', washer(3., 7., .5), [X_(*p) for p in H3])
S.add('paint mark on P-clip screw', 'paint_mark', box(-.6, .6, 1.2, 4.6, 0, .12), [X_(p[0] - .5, p[1], p[2])@at(rz=rng.uniform(150, 220)) for p in H3], why='shows a screw that turned')
def ties(name, P, R, ss, ref=(-1, 0, 0), roll=(60, 120)):
    for k, s in enumerate(ss): S.add(f'{name} {k + 1}', 'tie', tie(R, rng.uniform(.6, 3.)), [P.fr(s, ref, rng.uniform(*roll))], why='binds the bundle')
ties('cable tie, trunk', trunk, RT, [sT(y) for y in (119, 146, 158, 170, 164.5, 198.5, 212, 226, 306)], roll=(-50, 75))
# ================================================================ 3 hip connectors
Y_ = lambda x, y, z, r=0.: axes((x, y, z), (0, 1, 0), (1, 0, 0), r); XM = np.array([[0, 0, 1, 0.], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])   # XM: drawing plane (y, z), thickness x
cs = [(a*7.4, b*7.4) for a in (-1, 1) for b in (-1, 1)]; q0 = 339.5; C2 = [Y_(HS[0], q0, HS[2]), Y_(HP[0], q0, HP[2])]
hb = moved(ext(rect(-50.5, -26, -52.5, -2.5, 2.5), -2.5, 0, .25), Y_(0, q0, 0)) + moved(ext(rect(304, q0, 2.5, 52.5, 2.5), -28., -26, .25), XM) + join([ext([(-27.5, 337.5), (-46, 337.5), (-27.5, 317)], z, z + 2., .2) for z in (3., 26.2, 50.)])
hb = hb - join([moved(cyl(7.6, -4, 1, n=48) + join([cyl(1.3, -4, 1, n=16, x=a, y=b) for a, b in cs]), C) for C in C2]) - join([moved(cyl(1.65, -3, 3, n=20), X_(-27, 309, z)) for z in (14., 42.)])
S.add('hip connector bracket', 'al_grey', hb, why='carries both hip connectors on the back flange'); S.add('bracket screw M3 x 8', 'steel_black', screw(3., 8., 'button'), [X_(-28.5 - .5*(z > 40), 309, z)@at(rz=q) for z, q in ((14., 11), (42., 37))], False); S.add('bracket washer 3', 'stainless', washer(3., 7., .5), [X_(-28., 309, z) for z in (14., 42.)])
body = ext(rect(-10., 10., -10., 10., 2.), 0, 2., .25) + ring(5.7, 7.5, -13, 14, .3, 48) + join([torus(7.5, .28, z, 6) for z in np.arange(4.2, 12.8, 1.15)]) - cyl(5.7, -20, 20, n=48) - join([cyl(1.3, -1, 4, n=16, x=a, y=b) for a, b in cs])
S.add('hip receptacle shell', 'al_clear', body, C2, why='square-flange circular receptacle, size 9'); S.add('receptacle screw M2.5 x 6', 'stainless', screw(2.5, 6., 'button'), [C@at(a, b, 2.4, rz=rng.uniform(0, 60)) for C in C2 for a, b in cs], False); S.add('receptacle washer 2.5', 'stainless', washer(2.5, 4.8, .4), [C@at(a, b, 2.) for C in C2 for a, b in cs]); S.add('torque paint on receptacle screw', 'paint_mark', box(-.45, .45, 1.6, 3.4, 0, .12), [C@at(a, b, 2.4, rz=rng.uniform(0, 360)) for C in C2 for a, b in cs], why='shows a screw that turned'); S.add('receptacle nut M2.5', 'stainless', nut(2.5, 1.6), [C@at(a, b, -4.1, rz=rng.uniform(0, 60)) for C in C2 for a, b in cs], False)
pn = [(0, 0)] + [(2.1*cos(a), 2.1*sin(a)) for a in range(0, 360, 60)] + [(4.1*cos(a + 15), 4.1*sin(a + 15)) for a in range(0, 360, 30)]
S.add('signal insert, 19 way', 'plastic_black', cyl(5.7, -12, 5, .2, n=48), [C2[0]], why='holds the contacts'); S.add('signal contact, gold', 'gold', cyl(.42, 5., 10.5, .2, n=10), [C2[0]@at(x, y) for x, y in pn], False, why='19 data and supply lines')
S.add('power insert, 2 way', 'plastic_white', cyl(5.7, -12, 5, .2, n=48), [C2[1]], why='keeps plus and minus apart'); S.add('power contact, gold', 'gold', cyl(1.5, 5., 11, .4, n=20), [C2[1]@at(x) for x in (-2.7, 2.7)], False, why='bus voltage')
capc = knurl(9.3, 3.2, 14.6, 40) + cyl(8.4, 14.5, 15.4, .4) - cyl(7.85, 2, 14.05, n=48) + cyl(1.4, 15.2, 17.8, .2) - moved(cyl(.6, -3, 3, n=12), at(z=16.7, rx=90))
DN = nrm((.5, -.85, 0)); EY = [np.array([-31.2, q0 + .8, 27.2]), np.array([-33., 332.5, 52.8])]; capA = C2[1]; LPB = np.array([-33., 332.5, 61.5]) + DN*17   # DN: straight down, the leg as it stands
capB = axes(LPB + DN*16.7, -DN, (0, 0, 1), 9); S.add('dust cap', 'al_clear', capc, [capA, capB], why='closes a connector while the leg is off the robot'); S.add('dust cap O-ring', 'fkm', torus(7.1, .7, 13.35, 10), [capB], why='seals the cap')
lk = sweep(np.array([(.9*cos(a) + (.7 if cos(a) > 0 else -.7), .9*sin(a), 0) for a in range(0, 360, 20)]), .26, 6, closed=True)
def chain(P): P = Path(P, .5); n = round(P.L/2.62); G = [p for p in zip(*P.g((np.arange(n) + .5)*P.L/n)[:2])]; return [axes(p, np.cross(t, (.2, .1, 1)), t)@at(rx=45 + 90*(i % 2) + rng.uniform(-14, 14)) for i, (p, t) in enumerate(G)]
ca, cb = [(C@np.array([0, 0, 16.7, 1]))[:3] for C in (capA, capB)]
S.add('dust cap chain link', 'stainless', lk, chain(spline([ca + (0, .6, .8), ca + (.2, 1.3, 4.5), ca + (.9, -.6, 10.2), ca + (3.6, -7., 11.6), EY[0] + (-.2, .9, 0)], 10)) + chain(spline([cb - DN*.8, cb - DN*6 + (0, 0, -1.6), EY[1] + DN*6 + (0, 0, 2.6), EY[1] + (0, 0, .9)], 10)), False, why='keeps the cap with its connector')
S.add('chain eyelet rivet', 'stainless', cyl(1.5, 0, .8, .2, n=16) + torus(.9, .35, 1.1, 8), [Y_(EY[0][0], q0, EY[0][2]), axes(EY[1] - (0, 0, .8), (0, 0, 1))])
def bshell(R, bore): return knurl(9.2, -12.6, -5.2, 40) + turn([(0, -20.6), (R + 1.4, -20.6), (R + 1.6, -20.2), (R + 1.6, -16.5), (8.4, -12.4), (0, -12.4)], 40) - cyl(bore, -30, -13., n=40) - cyl(7.52, -13.05, 3, n=48)
S.add('back shell, signals', 'al_grey', bshell(RT + .7, RT + .8), [C2[0]], why='strain relief of the trunk'); S.add('back shell, power', 'al_grey', bshell(4.9, 4.5), [C2[1]], why='strain relief of the bus pair')
def saddle(R): return ext((circle(R + 1.6) + rect(-R - 5.6, R + 5.6, .3, 2.7, .6) - circle(R)) ^ rect(-30, 30, .3, 30), -1.9, 1.9, .25) - join([moved(cyl(1.1, -9, 9, n=14), at(x=s*(R + 3.4), rx=90)) for s in (-1, 1)])
SD = [C@at(z=-22.55, rz=r) for C, r in ((C2[0], 90.), (C2[0], 270.), (C2[1], 90.), (C2[1], 270.))]; S.add('cable clamp half, signals', 'al_grey', saddle(RT + .8), SD[:2], why='grips the sleeve'); S.add('cable clamp half, power', 'al_grey', saddle(4.6), SD[2:], why='grips the bus pair')
S.add('clamp screw M2 x 6', 'stainless', screw(2., 6.), [C@at(z=-22.55, rz=90.)@at(x=s*(R + 3.4), y=2.7, rx=-90, rz=0) for C, R in ((C2[0], RT + .8), (C2[1], 4.6)) for s in (-1, 1)], False)
# ================================================================ 4 bus pair
red = Path(spline([(-35.8, 326, 14.5), (-35.8, 317, 14.2), (-35.6, 309.5, 11.4), (-33, 303., 4.6), (-26.5, 301.2, .5), (-18.5, 305.5, -1.3), (-11.5, 313.5, -.9), (-5, 320.5, 3), (1.6, 320.8, 8.6), (5.1, 314, 12.3), (5.5, 307, 13), (5.5, 300, 13)], 10), .8); blk = Path(spline([(-40.2, 326, 14.5), (-40.2, 316, 14.), (-39.8, 306, 10.9), (-36.8, 298.8, 4.), (-30.5, 295., .5), (-23.6, 296., .3), (-16.6, 299.6, -1.), (-11.8, 306.2, .4), (-8.2, 311, 5.2), (-6.2, 309.6, 10.4), (-5.5, 304.8, 13), (-5.5, 300, 13)], 10), .8)
S.add('bus cable, plus', 'wire_red', red.cable(2.), why='feeds the knee drive from the hip'); S.add('bus cable, minus', 'plastic_black', blk.cable(2.), why='return of the bus')
def tie2(d, r, tail): h = lambda q: CrossSection.batch_hull([circle(q, x=-d), circle(q, x=d)]); return (ext(h(r + 1.) - h(r), -1.25, 1.25, .15) + box(-2.5, 2.3, r + .1, r + 3.7, -2.1, 2.1, .5, .25) + box(2, 2.3 + tail, r + 1.35, r + 2.4, -1.25, 1.25, 0, .12)) - ext(h(r), -3, 3)
m1 = lambda s1, s2: ((red.g(s1)[0][0] + blk.g(s2)[0][0])/2, nrm(red.g(s1)[1][0] + blk.g(s2)[1][0]), red.g(s1)[0][0] - blk.g(s2)[0][0])
for k, (a, b) in enumerate(((13.8, 14.2),)): p, t, x = m1(a, b); S.add(f'cable tie, bus pair {k + 1}', 'tie', tie2(np.linalg.norm(x)/2, 2., 2.), [axes(p, t, x)])
S.add('flange edge protector', 'rubber', box(-27.3, -20.8, 291, 303.6, 2.7, 9., 1.) - box(-26.03, -21.95, 290, 312, 3.97, 12) - box(-24, -10, 290, 312, 6.2, 12), why='keeps the flange edge off the bus cables')
# ================================================================ 5 service lead: spare length, coiled
def yboot(P, s, R, d, r, l=15., L_=20.):
    """breakout: a sleeve round a cable with one leg leaving along d"""
    p, t = [q[0] for q in P.g(s)[:2]]; d = nrm(d); e = p + d*l; leg = Manifold.batch_hull([moved(cyl(R + .6, -4, 4, n=28), axes(p - t*2, t)), moved(cyl(r + 1.2, -2, 0, .3, n=20), axes(e, d))]); return P.sleeve(s - L_/2, s + L_/2, R, R + 1.6, .6, 28) + leg - P.cable(R, s - 14, s + 14, 28, 1.) - moved(cyl(r, -3.5, 1, n=16), axes(e, d)), e, d
b1, e1, d1 = yboot(trunk, sT(278.), RT + .02, (0, -.86, -.5), 1.8, 13., 17.); YC, ZC, RC = 257., 14.6, 12.4; hx = lambda f, x: np.array([x, YC + RC*sin(f), ZC + RC*cos(f)])
cq = [e1 - d1*3, e1, e1 + d1*3.5] + [hx(f, -28.4 - 3.75*k - 0) for f, k in ((70, 0.55), (30, .32), (-10, .12))]; tn = np.arange(-40, -360*2.55, -20.); cq += [hx(f + rng.uniform(-3, 3), -28.1 - 3.72*(-f - 40)/360 + rng.uniform(-.1, .1)) for f in tn]
cq += [(-38.2, 236.5, 27.) if False else hx(tn[-1] - 24, -37.4) + (0, -.8, .4)]; print('coil ends at', np.round(cq[-1], 1)); M8 = np.array([-31.2, 214., 12.5]); cq += [(-35., 240.5, 16.4), (-31.7, 235.5, 13.), (M8[0], 230, 12.6), (M8[0], 224, 12.5), (M8[0], 217.5, 12.5)]
serv = Path(spline(cq, 7), .8); S.add('service lead', 'wire_blue', serv.cable(1.8, 0, None, 18, 1.1), why='data line for the bench, spare length coiled'); S.add('breakout, service lead', 'heatshrink', b1, why='where the lead leaves the trunk')
def m8(ring_, bodyl=16., rc=2.5, bend_=9.):
    """M8 plug standing on z = 0, cable leaves toward +z"""
    return knurl(5.8, .0, 8., 30, .4, .5) + cyl(4.9, 7.9, 9.4, .2), turn([(0, 9.4), (4.6, 9.4), (4.9, 9.8), (4.6, bodyl), (0, bodyl)], 28) + join([ring(rc, 4.35 - .23*i, bodyl + .5 + 1.5*i, bodyl + 1.4 + 1.5*i, .1, 24) for i in range(6)]) + turn([(0, bodyl - .1), (3.7, bodyl - .1), (rc + .55, bodyl + 9.2), (0, bodyl + 9.2)], 24)
nt, bd = m8(0, 14.5, 1.8); cutc = lambda r: cyl(r, 12., 40, n=16); PM = axes((M8[0], 200., M8[2]), (0, 1, 0), (-1, 0, 0)); S.add('service plug ring M8', 'al_clear', nt - cyl(3.2, -1, 7), [PM], why='turned by hand'); S.add('service plug body', 'plastic_black', bd - cutc(1.8), [PM]); S.add('service plug cap', 'rubber', cyl(5.2, -4., -.02, .6) + cyl(3.1, -.1, 6.5, .3), [PM], why='keeps dirt out')
MX = 5.2; hu = CrossSection.batch_hull([circle(1.86, n=20), rect(2.3, 3.3, -1.9, 1.9, .3)])                  # tie mount in the frame of the cable: flange at +MX
tb = moved(ext(rect(-6.2, 6.2, -6.2, 6.2, 1.5), 0, 1.2, .2) + box(-4.4, 4.4, -4., 4., 1.1, 4.4, .8, .3), at(x=MX, ry=-90)) - cyl(1.9, -9, 9, n=20) - ext(hu.offset(1.03), -1.5, 1.5); TM = [serv.fr(serv.near((-31.2, 226.5, 12.6)), (1, 0, 0))]
TM = [axes((-26 - MX, 230.4, 12.6), (0, 1, 0), (1, 0, 0))]; S.add('glued tie mount', 'plastic_black', tb, TM, why='holds the service plug, no hole needed')
S.add('cable tie, service lead', 'tie', ext(hu.offset(1.) - hu, -1.25, 1.25, .12) + box(-5.4, -1.9, -2.4, 2.2, -2.1, 2.1, .5, .25) - cyl(1.86, -5, 5, n=20) + box(-3.9, -2.9, 2.1, 4.4, -1.25, 1.25, 0, .12), TM)
hv = CrossSection.batch_hull([circle(2.15, x, z, 16) for x in (-29.3, -40.2) for z in (2.0, 3.6)] + [circle(2.2, -38.4, 5.2, 16)] + [rect(-26, -21.96, 3.95, 8.5)]); vs = hv.offset(.5) - hv.offset(.03)      # hook-and-loop strap through the lightening slot, drawing plane (x, z)
S.add('hook-and-loop strap', 'braid', moved(ext(vs, -5, 5, .2), axes((0, 257, 0), (0, -1, 0), (1, 0, 0))) , why='ties the spare length to the flange through its slot'); S.add('strap end', 'braid', moved(ext((hv.offset(1.02) - hv.offset(.51)) ^ rect(-60, -31, 2.8, 30), -5, 5, .2), axes((0, 257, 0), (0, -1, 0), (1, 0, 0))))

# ================================================================ 6 loop behind the knee
colr = [('phase U1', 'wire_yellow'), ('phase V1', 'wire_blue'), ('phase W1', 'wire_red'), ('sensor pair white', 'wire_white'), ('phase U2', 'wire_yellow'), ('phase V2', 'wire_blue'), ('phase W2', 'wire_red'), ('sensor pair orange', 'wire_orange')]; s0, s1 = SJ + 11.5, EJ + 7
S.add('loop core cable', 'plastic_black', loop.strand(0, 0, 90, 1.88, s0, s1, 10), why='foot and ankle sensor lines')
for i, (n, m) in enumerate(colr): S.add(f'loop wire, {n}', m, loop.strand(3.14, i*PI/4, 82., 1.2, s0, s1, 9, .05), why='from the ankle drive to the ankle motors')
S.add('spiral wrap', 'plastic_black', loop.ribbon(s0 + 11.1, EJ - 15.1, RB + .02, 12.4, 10.9, .9, 30), why='guards the wires where they flex'); S.add('loop heat-shrink, upper', 'heatshrink', loop.sleeve(s0 + .1, s0 + 11, RB, RB + .85), why='holds the wrap end'); S.add('loop heat-shrink, lower', 'heatshrink', loop.sleeve(EJ - 15, s1, RB, RB + .85), why='under the clamp and at the wrap end')
leg = lambda a, da, ra, b, db, rb: Manifold.batch_hull([moved(cyl(ra, 0, 3., .4, n=32), axes(a, da)), moved(cyl(rb, -3, 0, .4, n=32), axes(b, db))])
def g1(P, s): return [q[0] for q in P.g(s)[:2]]
a0, d0 = g1(loop, SJ - 11.5); a9, d9 = g1(loop, s0); jb = leg(a0, d0, 6.6, a9, d9, 6.1) + leg(BE, BD, 5.0, a9 - d9*4, d9, 5.8) + join([moved(ring(3., 7.2, z, z + 1., .25, 32), axes(a0, d0)) for z in (1.2, 3.6)]) + join([moved(ring(3., 6.6, -z - 1., -z, .25, 32), axes(a9, d9)) for z in (1.2, 3.6)]) + join([moved(ring(3., 5.5, z, z + 1., .25, 28), axes(BE, BD)) for z in (1.2, 3.4)])
S.add('knee breakout boot', 'rubber', jb, why='trunk and front bay branch become one loop')
S.add('front bay branch sleeve', 'braid', branch.braid(0, branch.L, 3.75, 28, 8, .9, .3), why='six motor wires to the ankle'); S.add('branch heat-shrink', 'heatshrink', branch.sleeve(-1., 8, 3.7, 4.4), why='closes the braid at the plug'); ties('cable tie, branch', branch, 3.75, [branch.L - 7.], roll=(0, 40))
px = [(-14 + a, 42 + b) for a in (-3.5, 0, 3.5) for b in (-1.7, 1.7)]; pc = ['wire_yellow', 'wire_yellow', 'wire_blue', 'wire_blue', 'wire_red', 'wire_red']
P0, T0, U0, V0 = [q[0] for q in branch.g(0.)]
for i, ((x, z), m) in enumerate(zip(px, pc)): f = 60*i + 30; q = P0 + 2.5*(cos(f)*U0 + sin(f)*V0); q = min((P0 + 2.35*(cos(60*j + 15)*U0 + sin(60*j + 15)*V0) for j in ((3, 4, 5, 0, 1, 2) if False else range(6))), key=lambda w: abs(w[0] - (x*.66 - 14*.34)) + abs(w[2] - P0[2] - (z - 42))); S.add(f'plug wire {i + 1}', m, sweep(spline([(x, 86, z), (x, 82, z), q - T0*4., q - T0*2, q], 8), 1.12, 10), why='motor phase')
plug = box(-19.1, -8.9, 92.05, 98.4, 39.15, 44.85, .6, .2) + box(-20.2, -7.8, 84., 91.95, 37.9, 46.1, .8, .3) + box(-16.5, -11.5, 86, 98.2, 46., 47.2, .4, .2) + box(-16.5, -11.5, 97.4, 98.2, 44.8, 46.6, .2) - join([moved(cyl(1.15, 0, 4, n=14), axes((x, 83.5, z), (0, 1, 0))) for x, z in px]) - join([box(x - 1., x + 1., 92.1, 99, z - 1., z + 1.) + moved(cyl(2.02, -.95, .95, n=20), axes((x, 83.9, z), (0, -1, 0))) for x, z in px]) + join([box(-20.2, -7.8, y, y + .5, 46., 46.4) for y in (84.8, 86.4, 88.)])
S.add('ankle power plug, 6 way', 'plastic_white', plug, why='mates with the header of the front bay')
# ================================================================ 7 clamp blocks above and below the knee
def block(R, wall, w=12., cb=2.9):
    y = R + 3.9; hw = y + 3.6; o = rect(-R - 2.8, wall, -hw, hw, 1.6) - circle(R, n=40); slot = join([moved(cyl(q, -30, 30, n=20), at(y=s*y, ry=90)) for s in (-1, 1) for q in (1.6,)]); B = ext(o ^ rect(.2, 40, -40, 40), -w/2, w/2, .3) - slot - moved(cyl(cb, 0, R + .25 - 0, n=28) + cyl(1.65, 0, 40, n=20), at(ry=90)) - moved(turn([(0, 0), (2.9, 0), (1.6, 1.4), (0, 1.4)], 28), at(x=R + .24, ry=90)); return B, ext(o ^ rect(-40, -.2, -40, 40), -w/2, w/2, .3) - slot, y
RK = RT + .1; WU, WL = 9.2, 9.2; b_, c_, yk = block(RK + 1.05, WU); FT = axes(KT, DU, (1, -.5, 0)); RL = RB + .87; b2, c2, yl = block(RL + 1.05, WL); FL = SM@axes(KB, DL, (1, .8, 0))
bush = lambda R: ext(circle(R + 1.05, n=36) - circle(R, n=36) - rect(-20, 0, -.35, .35), -7.2, 7.2, .2) + sum((ring(R + .9, R + 1.7, z, z + .9, .15, 36) - box(-20, 0, -.35, .35, z - 1, z + 2) for z in (-7.2, 6.3)), Manifold())
for n, B, C, F, R, y, wl in (('upper', b_, c_, FT, RK, yk, WU), ('lower', b2, c2, FL, RL, yl, WL)):
    S.add(f'knee clamp base, {n}', 'al_black', B, [F], why='the loop starts and ends in a clamp'); S.add(f'knee clamp cap, {n}', 'al_black', C, [F]); S.add(f'knee clamp bush, {n}', 'rubber', bush(R), [F], why='grips without crushing')
    S.add(f'knee clamp screw M3 x 14, {n}', 'steel_black', screw(3., 14.), [F@at(x=-R - 1.05 - 3.3, y=s*y, ry=-90)@at(rz=rng.uniform(0, 60)) for s in (-1, 1)], False); S.add(f'knee clamp washer 3, {n}', 'stainless', washer(3., 6.4, .5), [F@at(x=-R - 1.05 - 2.8, y=s*y, ry=-90) for s in (-1, 1)]); S.add(f'knee clamp countersunk screw, {n}', 'stainless', screw(3., 8., 'csk'), [F@at(x=R + 1.05 + .25, ry=-90)], False)
    S.add(f'paint mark on knee clamp, {n}', 'paint_mark', box(-.6, .6, 1.4, 4.8, 0, .12), [F@at(x=-R - 3.85, y=s*y, ry=-90)@at(rz=rng.uniform(-30, 30)) for s in (-1, 1)])
def pedestal(poly_, z0, z1, F, wall, hole, h0, win):
    """tilted bracket: a milled wedge with a pad under the clamp and a foot on the leg"""
    m = ext(poly_, z0, z1, .3) + moved(box(wall, wall + 3., -13., 13., -6.8, 6.8, 0, 0) if False else ext(rect(-13., 13., -7., 7., 2.), 0, 3., .3), F@at(x=wall, ry=90)@at(rz=90)); return m - moved(cyl(1.65, -9, 9, n=20), hole) - moved(cyl(3.8, .0, 9, n=28), hole@at(z=h0)) - moved(cyl(1.52, -1, 9, n=20), F@at(x=wall, ry=90)) - join([moved(cyl(1.52, -1, 6, n=20), F@at(x=wall, y=s*y, ry=90)) for s in (-1, 1) for y in (yk if F is FT else yl,)]) - ext(win, z0 - 1, z1 + 1).translate((0, 0, 0))
n1 = np.array([cos(35.), -sin(35.), 0]); n2 = np.array([cos(42.), sin(42.), 0]); q = lambda K, d, n, a, b: tuple((K + d*a + n*b)[:2])
pu = pedestal([(-26, 87.5), (-26, 107), (-29.2, 107), (-29.2, 95.5), q(KT, DU, n1, -6.5, WU), q(KT, DU, n1, 6.5, WU)], 21.2, 34.8, FT, WU, X_(-26, 98, 28), 3.2, circle(1.7, -30.6, 90.3, 24)); S.add('upper clamp bracket', 'al_grey', pu, why='tilts the clamp so that the loop leaves in its natural direction')
S.add('upper bracket screw M3 x 7', 'steel_black', screw(3., 7., 'button'), [X_(-29.7, 98, 28)@at(rz=31.)], False); S.add('upper bracket washer 3', 'stainless', washer(3., 7., .5), [X_(-29.2, 98, 28)])
pl = pedestal([(-20, -107.5), (-20, -86), q(KB, DL, n2, -6.5, WL + 5), q(KB, DL, n2, -6.5, WL), q(KB, DL, n2, 6.5, WL), (-23.2, -89.5), (-23.2, -107.5)], 21.2, 34.8, np.linalg.inv(SM)@FL, WL, X_(-20, -100, 28), 3.2, circle(2.2, -27.6, -82.3, 24))
S.add('lower clamp bracket', 'al_grey', pl, [SM], why='brings the clamp clear of the flexion buffers'); S.add('bracket screw to shin M3 x 8', 'steel_black', screw(3., 8., 'button'), [SX(-23.7, -100, 28)@at(rz=17.)], False); S.add('bracket washer to shin', 'stainless', washer(3., 7., .5), [SX(-23.2, -100, 28)]); S.add('paint mark on shin bracket screw', 'paint_mark', box(-.6, .6, 1.2, 4.8, 0, .12), [SX(-23.7, -100, 28)@at(rz=205.)])
# ================================================================ 8 breakout to ankle and foot
G0 = KB + DL*7.05; dn = DL; fe, fd = np.array([-32., -102., 28.]), nrm((.42, -.9, 0)); ae = [(np.array([-43.5, -102.3, 28 + s*7.2]), nrm((-.36, -.82, s*.45))) for s in (-1, 1)]
y2 = leg(G0, dn, 6.2, fe, fd, 3.9) + sum((leg(G0, dn, 6.2, p, d, 4.0) for p, d in ae), Manifold()) + join([moved(ring(3., 6.7, z, z + 1., .25, 32), axes(G0, dn)) for z in (1.2, 3.6)]) + join([moved(ring(1.5, 4.5, -z - .9, -z, .2, 24), axes(p, d)) for p, d in ae + [(fe, fd)] for z in (.8, 2.8)])
for p, d in ae + [(fe, fd)]: y2 = y2 - moved(cyl(2.5, -3, 1, n=16), axes(p, d))
S.add('shin breakout boot', 'rubber', y2, [SM], why='the loop splits to two ankle motors and the foot')
for k, ((p, d), z) in enumerate(zip(ae, (13.7, 42.3))):
    P = Path(sh(spline([p - d*2.8, p, p + d*4.5, (-48.6, -112.5, z + (1.2 if k == 0 else -1.2)), (-50.4, -120.5, z), (-50.5, -127, z), (-50.5, -135, z)], 10)), .8); S.add(f'ankle cable {k + 1}', 'plastic_black', P.cable(2.5), why='motor phases and position sensor of one ankle actuator'); s = 11.5; S.add(f'ankle cable label {k + 1}', 'plastic_white', P.sleeve(s, s + 10, 2.5, 2.8, .1), why='tells the cables apart'); S.add(f'ankle cable label text {k + 1}', 'plastic_black', P.print(f'W04-3{k + 1}', 2.5, s + 5, 2.8, SR@np.array([-1., .3, -.5 if k == 0 else .5]))); S.add(f'ankle cable band {k + 1}', 'wire_yellow' if k == 0 else 'wire_blue', P.sleeve(s - 4.5, s - 1.5, 2.5, 2.85, .1), why='colour code of the actuator'); S.add(f'ankle cable band, lower {k + 1}', 'wire_yellow' if k == 0 else 'wire_blue', P.sleeve(P.L - 11.5, P.L - 9., 2.5, 2.85, .1), why='same colour at the plug end')
footpl = ft((-57, -13, 0))[0]; FP = FM@axes((-57., -13., 0.), (0, 1, 0), (-1, 0, 0)); fq = lambda y: ft((-57, y, 0))[0]
lower = np.vstack([sh([fe - fd*2.8, fe, fe + fd*4, (-27.6, -109, 28), (-26.1, -118, 28), (-25.8, -135, 28), (-25.2, -150, 28), (-24.4, -178, 28), (-23.4, -205, 28), (-22.3, -233, 28.1), (-21.4, -260, 28), (-20.4, -286, 27.9), (-19.6, -310, 28), (-20.8, -323, 28), (-28, -337, 28), (-41, -345, 28)]), [fq(26), fq(17), fq(8)]]); foot = Path(spline(lower, 10), 1.)
S.add('foot sensor cable', 'wire_orange', foot.cable(2.5, 0, None, 20, 2.), why='load cells of the foot to the hip'); nt, bd = m8(0, 14.5, 2.5); S.add('foot plug ring M8', 'al_clear', nt - cyl(4.05, -1, 5.2, n=32) - cyl(3.2, 5, 7), [FP], why='screws on the receptacle at the heel'); S.add('foot plug body', 'plastic_black', bd - cutc(2.5), [FP], why='moulded on the cable')
sf = lambda y: foot.near(sh((-22, y, 28))[0]); S.add('foot cable guard', 'plastic_black', foot.ribbon(sf(-316), foot.L - 13, 2.55, 6.2, 4., .7, 18), why='spiral guard where the ankle moves')
for k, (y, t) in enumerate(((-178., 'W04-330 FOOT'), (-286., 'W04-330'))): s = sf(y); S.add(f'foot cable label {k + 1}', 'plastic_white', foot.sleeve(s - 10, s + 10, 2.5, 2.8, .1)); S.add(f'foot cable label text {k + 1}', 'plastic_black', foot.print(t, 2.2, s, 2.8, SR@np.array([-1., 0, .1])))
ties('cable tie, foot cable', foot, 2.5, [sf(-238.), sf(-299.5)], SR@np.array([-1., 0, 0]), (-20, 20))
S.add('wire seal, power plug', 'fkm', ring(1.13, 2.0, 0, .9, .1, 20) + ring(1.13, 1.7, -.8, .05, .1, 20), [axes((x, 83.9, z), (0, -1, 0)) for x, z in px], why='keeps water out of the plug'); S.add('crimp contact, power plug', 'gold', box(-.98, .98, 92.2, 98., -.98, .98, 0, .15).translate((0, 0, 0)) - box(-.66, .66, 90, 99, -.66, .66), [at(x, 0, z) for x, z in px], False, why='grips the pin of the header')
S.add('paint mark on hip bracket screw', 'paint_mark', box(-.6, .6, 1.2, 4.6, 0, .12), [X_(-28.5 - .5*(z > 40), 309, z)@at(rz=q) for z, q in ((14., 200), (42., 165))]); S.add('paint mark on upper bracket screw', 'paint_mark', box(-.6, .6, 1.2, 4.6, 0, .12), [X_(-29.7, 98, 28)@at(rz=188)])
for k, sb in enumerate((branch.L*.27, branch.L*.45, branch.L*.7)): S.add(f'lacing knot, branch {k + 1}', 'lace', lacing(3.75), [branch.fr(sb, (-1, 0, .4), rng.uniform(-50, 50))])
for k, yb in enumerate((-140., -246., -303.)): S.add(f'lacing knot, foot cable {k + 1}', 'lace', lacing(2.5), [foot.fr(sf(yb), SR@np.array([-1., 0, 0]), rng.uniform(-20, 20))], why='marks the clip positions')
ties('cable tie, foot loop', foot, 3.27, [foot.L - 19.], SR@np.array([-1., 0, 0]), (-20, 20))
S.add('foot cable band, upper', 'wire_yellow', foot.sleeve(sf(-133.), sf(-133.) + 2.4, 2.5, 2.85, .1), why='same colour at the boot'); S.add('foot cable band', 'wire_yellow', foot.sleeve(foot.L - 12.6, foot.L - 10.2, 2.5, 2.85, .1), why='colour code of the foot'); S.add('service lead band', 'wire_yellow', join([serv.sleeve(q, q + 1.6, 1.8, 2.1, .1) for q in (serv.L - 13., serv.L - 15.6)]), why='colour code: service')
# ================================================================ 9 print, earth, interlock, lacing
S.add('print on the foot cable', 'plastic_black', join([foot.print('W04-330  6 x 0.14  SCREENED', 1.9, sf(y), 2.5, SR@np.array([-1., 0, .2])) for y in (-216., -268.)]), why='type of the cable'); S.add('print on the plus cable', 'silk', red.print('4 mm2  48 V', 1.7, 24.5, 2., (-.3, -.6, -1)), why='type of the cable'); S.add('print on the minus cable', 'silk', blk.print('4 mm2  0 V', 1.7, 27., 2., (-.3, -.6, -1)))
S.add('print on the service lead', 'silk', join([serv.print('CAN', 1.6, s, 1.8, (-1, 0, 0)) for s in (34., 75., 116., 158.)])); lb = sT(205.5); S.add('trunk label', 'plastic_white', trunk.sleeve(lb - 5.5, lb + 5.5, RT + .01, RT + .3, .1, 32), why='names the loom'); S.add('trunk label text', 'plastic_black', trunk.print('W04', 3.4, lb, RT + .3, (-1, 0, -.35)) )
el = np.array([-28.5, 309, 42.]); ew = Path(spline([(-33.2, 319.2, 45.2), (-31.6, 315.8, 46.6), (-30.2, 313.4, 46.), (-29.2, 311.2, 43.9)], 10), .5); S.add('screen earth lead', 'wire_yellow', ew.cable(.95, 0, ew.L - 1.5, 12, .5), why='earths the screen of the trunk at one end')
E_ = ew.fr(ew.L - 1.5, (1, 0, 0)); S.add('earth lead sleeve', 'heatshrink', ew.sleeve(ew.L - 4., ew.L, .96, 1.35, .15, 16))
ld = nrm(ew.P[-1] - el); lug = moved(ring(1.6, 3.2, 0, .5, .08, 28) + ext(rect(2.4, 5.4, -1.2, 1.2, .3), 0, .5, .08) - cyl(1.6, -1, 2, n=28), axes(el + (0, 0, 0), (-1, 0, 0), (0, ld[1], ld[2]))); S.add('earth ring lug M3', 'tinned', lug, why='under the bracket screw')
S.add('interlock pair', 'wire_white', (ilk := Path(spline([(-43.4, 319.6, 35.6), (-45.4, 314.8, 32.5), (-46.4, 312.6, 27.4), (-45.4, 314.8, 22.), (-43., 319.6, 18.6)], 12), .5)).strand(.62, 0, 7., .58, 0, None, 8, 0, .7), why='tells the robot that both hip plugs are home'); S.add('interlock pair, second wire', 'wire_orange', ilk.strand(.62, PI, 7., .58, 0, None, 8, 0, .7))
for k, y in enumerate((109.5, 121.8, 138, 152, 177, 192.6, 219.5, 232, 247.8, 265.)): S.add(f'lacing knot {k + 1}', 'lace', lacing(RT), [trunk.fr(sT(y), (-1, 0, 0), rng.uniform(-60, 60))], why='waxed cord, tied by hand')
S.save()
