"""stator: 70 sheets, slot paper, 36 coils of real round wire (7 turns of 5 x 0.45 mm in hand, 35 wires a side, 0.50 over the enamel), lacing, links, tails.
The wires start on the lattice a winder aims at (rows 0.516 apart, 3 layers + 3 wires that mesh with the neighbour coil) and are then pushed apart by a contact solver, so where strands cross they really climb over each other."""
from kit import *
import layout as L
from scipy.spatial import cKDTree
from numba import njit
from scipy.interpolate import CubicHermiteSpline
@njit(cache=True, fastmath=True)
def settle(P, a, b, pi, pj, G, sd, inner, own, D, ks, ka, its, W, HC, RC, RW, C5, S5, zf, zr):
    """one wire at a time: tension, then every pair of segments closer than D is pushed apart, then the core, the neighbour's half of the slot, the crown height"""
    n = len(P); worst = 0.
    for it in range(its):
        if ks > 0:
            for i in range(1, n - 1):
                if sd[i]:
                    for c in range(3): P[i, c] += ka*(G[i, c] - P[i, c])
                elif inner[i]:
                    for c in range(3): P[i, c] += ks*(.5*(P[i - 1, c] + P[i + 1, c]) - P[i, c])
        worst = 0.
        for q in range(len(pi)):
            i, j = pi[q], pj[q]; i0, i1, j0, j1 = a[i], b[i], a[j], b[j]; A = E = F = B = C = 0.
            for c in range(3):
                d1 = P[i1, c] - P[i0, c]; d2 = P[j1, c] - P[j0, c]; r = P[i0, c] - P[j0, c]; A += d1*d1; E += d2*d2; F += d2*r; B += d1*d2; C += d1*r
            den = A*E - B*B; s = min(1., max(0., (B*F - C*E)/den)) if den > 1e-4*A*E else .5
            t = min(1., max(0., (B*s + F)/E)); s = min(1., max(0., (B*t - C)/A)); l = 0.; w0, w1, w2 = 0., 0., 0.
            w0 = P[i0, 0]*(1 - s) + P[i1, 0]*s - P[j0, 0]*(1 - t) - P[j1, 0]*t; w1 = P[i0, 1]*(1 - s) + P[i1, 1]*s - P[j0, 1]*(1 - t) - P[j1, 1]*t; w2 = P[i0, 2]*(1 - s) + P[i1, 2]*s - P[j0, 2]*(1 - t) - P[j1, 2]*t; l = math.sqrt(w0*w0 + w1*w1 + w2*w2)
            if l >= D: continue
            worst = max(worst, D - l)
            if l < 1e-5: w2 = 1.; l = 1.
            den = (1 - s)**2 + s*s + (1 - t)**2 + t*t; f = .8*(D - l)/l/den
            for c, w in ((0, w0), (1, w1), (2, w2)): P[i0, c] += f*w*(1 - s); P[i1, c] += f*w*s; P[j0, c] -= f*w*(1 - t); P[j1, c] -= f*w*t
        for i in range(n):
            x, y, z = P[i]; sy = 1. if y > 0 else -1.; sz = 1. if z > 0 else -1.; qy = abs(y) - (W - RC); qz = abs(z) - (HC - RC)
            if qy > 0 and qz > 0: o = math.hypot(qy, qz); e = max(0., RW + RC - o); y += sy*qy/o*e; z += sz*qz/o*e
            elif qy > qz: y += sy*max(0., RW + RC - qy)
            else: z += sz*max(0., RW + RC - qz)
            e = max(0., abs(y)*C5 - x*S5 + (-.03 if own[i] else RW - .012)); y -= (1. if y > 0 else -1.)*e; x = min(36.60, max(31.19, x)); z = min(zf, max(-zr, z)); rr = math.hypot(x, y)
            if rr > 36.70: x *= 36.70/rr; y *= 36.70/rr
            P[i, 0] = x; P[i, 1] = y; P[i, 2] = z
    return worst
S = Sub('stator'); R = np.random.default_rng(436)
ZM, HS = 13.935, 7.05                                   # middle of the stack, half stack
T5 = math.tan(math.radians(5)); C5, S5 = cos(5), sin(5)
WT, LN, IN, RC = 1.1605, .2, .40, .40                   # half tooth, slot paper, end insulator over the tooth, its corner radius
W = WT + LN; HC = HS + IN; RW = .25; PW = .516          # core of the coil (half width, half height); wire radius over enamel; row pitch
REAR, FRONT = ZM - HS, ZM + HS
# ------------------------------------------------------------ wires
NS, NA, NT = 4, 5, 4; M = 2*(NS + 2*NA + NT)           # intervals: along the slot, round a corner, across the tooth; per turn
def loop(u, d):
    """closed curve at distance d from the core; u in intervals, starts in the middle of the slot on the +y side going to +z.  -> y, z"""
    u = u % M; d = np.asarray(d, float); y = np.zeros_like(d); z = np.zeros_like(d); half = M/2; s = np.where(u < half, 1., -1.); v = u % half; r = RC + d; zc = HC - RC; yc = W - RC
    a = v <= NS/2; y = np.where(a, W + d, y); z = np.where(a, v/(NS/2)*zc, z)
    q = v - NS/2; b = (q > 0) & (q <= NA); t = q/NA*PI/2; y = np.where(b, yc + r*np.cos(t), y); z = np.where(b, zc + r*np.sin(t), z)
    q = v - NS/2 - NA; c = (q > 0) & (q <= NT); y = np.where(c, yc*(1 - 2*q/NT), y); z = np.where(c, HC + d, z)
    q = v - NS/2 - NA - NT; e = (q > 0) & (q <= NA); t = PI/2 + q/NA*PI/2; y = np.where(e, -yc + r*np.cos(t), y); z = np.where(e, zc + r*np.sin(t), z)
    q = v - NS/2 - 2*NA - NT; f = q > 0; y = np.where(f, -W - d, y); z = np.where(f, zc*(1 - q/(NS/2)), z)
    return s*y, s*z
X0 = 31.36; LD = .43                                    # innermost row, layer distance
def lattice(side):
    """35 places (radius, distance from the core) in the order in which they are filled; the last three mesh with the neighbour's"""
    a = [(X0 + PW*i, RW) for i in range(10, -1, -1)] + [(X0 + PW*(i + .5), RW + LD) for i in range(10)] + [(X0 + PW*i, RW + 2*LD) for i in range(10, -1, -1)]
    return np.array(a + [(X0 + PW*(i + .5), RW + 3*LD) for i in ((4, 6, 8) if side > 0 else (5, 7, 9))])
def wind(seed, wild=1.):
    g = np.random.default_rng(seed); hand = 1 if seed % 2 else -1; LA = {1: lattice(1), -1: lattice(-1)}; N = 7*M + 1; X = np.zeros((5, N, 3)); tgt = np.zeros((5, N, 3)); wt = np.zeros(N)
    def perm(p):                                         # strands inside one hand of five change places now and then
        p = p.copy()
        for _ in range(g.poisson(1.1*wild)): i = g.integers(0, 4); p[[i, i + 1]] = p[[i + 1, i]]
        return p
    p = np.arange(5); up, dn = [], []
    for t in range(7): p = perm(p); up.append(LA[1 if hand > 0 else -1][5*t + p]); p = perm(p); dn.append(LA[-1 if hand > 0 else 1][5*t + p])
    u = np.arange(N); half = M//2; kn = [NS/2]; A = []    # stations: side centre at multiples of half
    seq = [up[0]] + [q for t in range(7) for q in ((dn[t], up[t + 1]) if t < 6 else (dn[t], dn[t]))]; seq = np.array(seq)      # (15, 5, 2)
    k = np.minimum(u//half, 13); f = (u - k*half)/half; lo, hi = (NS/2 - .3)/half, 1 - (NS/2 - .3)/half; w = np.clip((f - lo)/(hi - lo), 0, 1)
    for j in range(5):
        c = np.clip(w*1.25 - .25*g.random(), 0, 1); c = c*c*(3 - 2*c); xd = seq[k, j]*(1 - c)[:, None] + seq[np.minimum(k + 1, 14), j]*c[:, None]
        d = xd[:, 1] + .10*np.sin(PI*w)*g.random(); y, z = loop(u.astype(float), d); X[j] = np.c_[xd[:, 0], y*hand, z]
    side = (f <= lo + 1e-6) | (f >= hi - 1e-6); X[..., 0] += g.normal(0, .018, X.shape[:2]); X[..., 1] += g.normal(0, .012, X.shape[:2]); tgt = X.copy(); mesh_y = np.repeat((np.arange(35) >= 32).reshape(7, 5), M, 0)   # which stations belong to the three outer wires
    own = np.vstack([mesh_y, mesh_y[-1:]]).T                                                # (5, N)
    a = np.array([(j*N + i) for j in range(5) for i in range(N - 1)]); b = a + 1; P = X.reshape(-1, 3); G = tgt.reshape(-1, 3); sd = np.tile(side, 5); inner = np.tile((u > 0) & (u < N - 1), 5); ownf = own.reshape(-1); D = 2*RW + .004
    bl = 48; e = 0.
    for q in range(bl):
        f_ = q/bl; Dn = D*min(1., .62 + .38*f_/.45); ks = .16*(1 - f_/.75) if f_ < .75 else 0.
        ln = np.linalg.norm(P[b] - P[a], axis=1); ks_ = np.maximum(1, np.ceil(ln/.75)).astype(int); own_ = np.repeat(np.arange(len(a)), ks_); fr = (np.arange(len(own_)) - np.repeat(np.cumsum(ks_) - ks_, ks_) + .5)/ks_[own_]; mid = P[a][own_]*(1 - fr)[:, None] + P[b][own_]*fr[:, None]
        pr = own_[cKDTree(mid).query_pairs(1.0, output_type='ndarray')]; pr = pr[(np.abs(pr[:, 0] - pr[:, 1]) > 3)]; pr = np.unique(np.sort(pr, 1), axis=0); pr = pr[np.random.default_rng(q).permutation(len(pr))]
        e = settle(P, a, b, pr[:, 0], pr[:, 1], G, sd, inner, ownf, Dn, ks, .10, 12, W, HC, RC, RW, C5, S5, 9.20, 9.14)
    return P.reshape(5, N, 3), max(0., e - .004)
def tubes(P, r, n):
    """rings of a round wire along P with a frame that does not twist -> (K, n, 3)"""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], (1., .2, .1)); V = np.zeros((len(P), n, 3)); A = np.linspace(0, 2*PI, n, endpoint=False)
    for i in range(len(P)): u = u - T[i]*(u@T[i]); u /= np.linalg.norm(u); V[i] = P[i] + r*(np.cos(A)[:, None]*u + np.sin(A)[:, None]*np.cross(T[i], u))
    return V
def skin(V):
    K, n = V.shape[:2]; i = np.arange(K - 1)[:, None]*n; j = np.arange(n)[None]; k = (j + 1) % n; a, b, c, d = i + j, i + k, i + n + k, i + n + j; q = np.arange(1, n - 1)
    T = np.vstack([np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()], np.c_[0*q, q + 1, q], np.c_[0*q, q, q + 1] + (K - 1)*n]); m = mesh(V.reshape(-1, 3), T); return m if m.volume() > 0 else mesh(V.reshape(-1, 3), T[:, ::-1])
def wire(P, r=RW, n=9): return skin(tubes(np.asarray(P, float), r, n))
def tooth(k, flip=False): return at(rz=5 + 10*k)@at(z=ZM)
# ------------------------------------------------------------ helpers for the rest
def clear(C, its=60):
    """keeps the spans between the solver's points off the rounded core too (tooth, paper, end insulator)"""
    C = C.copy()
    def deep(X):
        y, z = X[..., 1], X[..., 2]; qy, qz = np.abs(y) - (W - RC), np.abs(z) - (HC - RC); o = np.hypot(np.maximum(qy, 0), np.maximum(qz, 0)); e = np.maximum(0, RW + RC - (o + np.minimum(np.maximum(qy, qz), 0))); both = (qy > 0) & (qz > 0); oo = np.maximum(o, 1e-9)
        dg = (qz < 0) & (qy < 0); ny = np.where(both, qy/oo, np.where(dg, .7, (qy > qz)*1.)); nz = np.where(both, qz/oo, np.where(dg, .7, (qy <= qz)*1.)); return e, np.sign(y)*ny, np.sign(z)*nz
    w0 = 0.
    for it in range(its):
        for t in (.2, .4, .6, .8):
            X = C[:, :-1]*(1 - t) + C[:, 1:]*t; e, ny, nz = deep(X); w0 = max(w0, e.max()) if it == 0 else w0; g = e*.6/((1 - t)**2 + t*t)
            C[:, :-1, 1] += g*(1 - t)*ny; C[:, :-1, 2] += g*(1 - t)*nz; C[:, 1:, 1] += g*t*ny; C[:, 1:, 2] += g*t*nz
    w1 = max(deep(C[:, :-1]*(1 - t) + C[:, 1:]*t)[0].max() for t in (.25, .5, .75)); C[..., 2] = np.clip(C[..., 2], -9.18, 9.22); print('core bite %.3f -> %.3f mm' % (w0, w1), flush=True); return C
def fine(P, k=4, tol=.008, keep=()):
    """smooth curve through the solver's points, then only as many points as the bend needs; keep = indices that must stay"""
    P = np.asarray(P, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) + 1e-9)]; q = np.r_[np.concatenate([l[i] + (l[i + 1] - l[i])*np.arange(k)/k for i in range(len(P) - 1)]), l[-1]]; Q = CubicHermiteSpline(l, P, np.gradient(P, l, axis=0))(q) if k > 1 and len(P) > 2 else (P.copy() if k == 1 else spline(P, k)); n = len(Q); on = np.zeros(n, bool); on[[0, n - 1]] = True; on[[k*q for q in keep]] = True; st = list(zip(np.where(on)[0][:-1], np.where(on)[0][1:]))
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = Q[b] - Q[a]; r = Q[a + 1:b] - Q[a]; t = np.clip(r@d/(d@d + 1e-12), 0, 1); e = np.linalg.norm(r - t[:, None]*d, axis=1); m = int(e.argmax())
        if e[m] > tol: m += a + 1; on[m] = True; st += [(a, m), (m, b)]
    return Q[on], np.where(on)[0]
def yz(P, x0, x1): """profile in (y, z) of a tooth frame, extruded along x"""; return moved(ext(P, x0, x1), np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]))
def spun(m, n=36, a0=0.): return join([m.rotate((0, 0, a0 + 360*i/n)) for i in range(n)])
FLIP = np.diag([1., -1, -1, 1])
class Cloud:
    """height of what already lies on one end of the winding; things are draped over it like a taut string"""
    def __init__(s, sgn): s.sgn, s.Q, s.r = sgn, np.zeros((0, 3)), np.zeros(0); s.t = None
    def add(s, P, r):
        P = np.asarray(P, float); k = np.linspace(0, 1, 5)[:-1]; D = np.concatenate([P[:-1]*(1 - q) + P[1:]*q for q in k] + [P[-1:]]); D = D[D[:, 2]*s.sgn > 6.9]; s.Q = np.vstack([s.Q, D*[1, 1, s.sgn]]); s.r = np.r_[s.r, np.full(len(D), r)]; s.t = None
    def top(s, xy, r):
        s.t = s.t or cKDTree(s.Q[:, :2]); o = np.full(len(xy), 7.3)
        for i, ix in enumerate(s.t.query_ball_point(xy, r + .5)):
            if ix: ix = np.array(ix); d2 = ((s.Q[ix, :2] - xy[i])**2).sum(1); R_ = s.r[ix] + r; ok = d2 < R_**2; o[i] = max(o[i], (s.Q[ix, 2][ok] + np.sqrt(R_[ok]**2 - d2[ok])).max()) if ok.any() else o[i]
        return o
    def drape(s, xy, z0, z1, r, lim, step=.16, snug=1.):
        """taut line over the wires along the plan path xy from height z0 to z1 (heights from the middle of the stack, outward)"""
        xy = np.asarray(xy, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; n = max(8, int(l[-1]/step)); q = np.linspace(0, l[-1], n); xy = np.c_[np.interp(q, l, xy[:, 0]), np.interp(q, l, xy[:, 1])]; h = np.minimum(s.top(xy, r), lim); h[0], h[-1] = z0, z1; hull = [0]
        for i in range(1, n):
            while len(hull) > 1 and (h[hull[-1]] - h[hull[-2]])*(q[i] - q[hull[-2]]) <= (h[i] - h[hull[-2]])*(q[hull[-1]] - q[hull[-2]]): hull.pop()
            hull.append(i)
        z = np.interp(q, q[hull], h[hull]); z = np.minimum(z, lim)
        for _ in range(3): z[1:-1] = np.maximum((z[:-2] + 2*z[1:-1] + z[2:])/4, z[1:-1] - .03)
        return np.c_[xy, z*s.sgn]
def sleeve(mid, r0, r1, f0, f1):
    """shrunk skin over a ribbon of five strands (their centre lines mid, all sampled alike) from fraction f0 to f1: ribbed by the wires, tight at the ends"""
    n = 18; A = np.array([m_[np.linspace(0, len(m_) - 1, 41).astype(int)] for m_ in mid]); q = np.linspace(f0, f1, n)*40; k = np.minimum(q.astype(int), 39); w = (q - k)[None, :, None]; A = A[:, k]*(1 - w) + A[:, k + 1]*w; V = []
    c = A.mean(0); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    for i in range(n):
        u = A[4, i] - A[0, i]; u -= T[i]*(u@T[i]); u /= np.linalg.norm(u); v = np.cross(T[i], u); X_ = sorted((A[:, i] - c[i])@u); Z_ = (A[:, i] - c[i])@v; h = (r0 if 0 < i < n - 1 else r1) + .012*math.sin(i*2.3); Zo = Z_[np.argsort((A[:, i] - c[i])@u)]; R_ = [(X_[0] - h*cos(t), Zo[0] + h*sin(t)) for t in (-60, -20, 20, 60)]
        for a_ in range(5): R_ += [(X_[a_], Zo[a_] + h)] + ([((X_[a_] + X_[a_ + 1])/2, (Zo[a_] + Zo[a_ + 1])/2 + h*.80)] if a_ < 4 else [])
        R_ += [(X_[4] + h*cos(t), Zo[4] + h*sin(t)) for t in (60, 20, -20, -60)]
        for a_ in range(4, -1, -1): R_ += [(X_[a_], Zo[a_] - h)] + ([((X_[a_] + X_[a_ - 1])/2, (Zo[a_] + Zo[a_ - 1])/2 - h*.80)] if a_ > 0 else [])
        V.append([c[i] + x_*u + z_*v for x_, z_ in R_])
    return skin(np.array(V))
def pol(r, a): return np.array([r*cos(a), r*sin(a)])
def W3(P): return np.asarray(P) + [0, 0, ZM]
def main():
    t0 = time.time(); import hashlib, inspect
    NV = int(os.environ.get('NV', 6)); key = hashlib.md5((inspect.getsource(wind) + inspect.getsource(settle.py_func) + inspect.getsource(loop) + inspect.getsource(lattice) + repr((X0, LD, IN, RC, LN, RW, PW, M))).encode()).hexdigest()[:10]; C = []
    for s in range(NV):                                                                     # solved coils are kept in scratch; a changed solver makes new ones
        cf = f'{H}/../scratch/crew/stator_coil_{key}_{s}.npy'
        if not os.path.exists(cf): P, e = wind(100 + s, .6 + .15*s); np.save(cf, P); print('coil', s + 1, 'worst bite %.3f mm' % e, 'front %.2f rear %.2f' % (ZM + P[..., 2].max(), ZM + P[..., 2].min()), '%.1f s' % (time.time() - t0), flush=True)
        C.append(clear(np.load(cf)))
    # ---------------------------------------------------- 1. sheets
    cs = cad('stator'); plain, notched = cs.slice(8.).simplify(.004), cs.slice(20.5).simplify(.004); n = 70; p = 14.1/n; WA = [35, 95, 155, 215, 275, 335]
    og = CrossSection.batch_boolean([circle(.42, 38.23*cos(a), 38.23*sin(a), 20) for a in WA], mf.OpType.Add) + CrossSection.square((.7, .5), True).translate((38.2, 0)).rotate(15)       # weld grooves, index notch
    plain, notched = plain - og, notched - og
    def sheet(c, dimple=False):
        m = c.extrude(p - .028).translate((0, 0, .014)) + c.offset(-.018, mf.JoinType.Miter, 2.).extrude(p)
        if dimple: m = m - join([sector(37.22, 37.72, a - .9, a + .9, -.1, .1) for a in range(10, 370, 30)])
        return m
    zs = [REAR + p*i for i in range(n)]; T = lambda I: [at(z=zs[i]) for i in I]
    S.add('lamination, 0.2 mm cobalt-iron sheet', 'lamination', sheet(plain), at=T(range(1, 64)), why='carries the magnet flux; thin so that changing flux drives little loss current')
    S.add('lamination with three stop notches', 'lamination', sheet(notched), at=T(range(64, 70)), why='the notches take the stop teeth of the housing')
    S.add('rear end lamination with interlock marks', 'lamination', sheet(plain, True), at=T([0]), why='closes the stack; pressed marks lock sheet to sheet')
    bead = sweep(np.c_[np.full(48, 37.955), np.zeros(48), np.linspace(REAR + .02, FRONT - .02, 48)], .215 + .022*np.sin(np.arange(48)*2.1), 8)
    S.add('stack weld bead', 'steel_plain', bead, at=polar(6, angles=WA), why='holds the 70 sheets together until the resin has cured')
    # ---------------------------------------------------- 2. slot paper, wedge, end insulators
    hw = lambda x: 1.5475 + (x - 31.)*(2.065 - 1.5475)/(36.918 - 31.); prof = lambda c, x0: poly([(x0, -hw(x0) + c), (36.918 - c, -2.065 + c), (36.974 - c, -.7), (36.974 - c, .7), (36.918 - c, 2.065 - c), (x0, hw(x0) - c)]); u = prof(.012, 30.92) - prof(LN, 30.0)
    core = [(-W + 0, 0)] + [(-(W - RC) - RC*cos(t), IN - RC + RC*sin(t)) for t in range(0, 91, 15)] + [((W - RC) + RC*sin(t), IN - RC + RC*cos(t)) for t in range(0, 91, 15)] + [(W, 0)]
    core = [(y, max(z, -.9) if abs(y) < W else z - .9) for y, z in core]; keep = yz(core, 30, 37.).translate((0, 0, HS)); keep = keep.rotate((0, 0, 5)) + keep.rotate((0, 0, -5)) + ring(36.72, 37.3, HS - 1, HS + 1)
    ends = u.extrude(.5).translate((0, 0, HS - .002)) ^ keep; cuff = sector(36.78, 37.13, -2.9, 2.9, HS + .315, HS + .5, .0)
    lin = u.extrude(2*HS).translate((0, 0, -HS)) + ends + cuff + moved(ends + cuff, FLIP); slot = [at(rz=10*k)@at(z=ZM) for k in range(36)]
    S.add('slot liner, folded, with cuffs', 'nomex', lin, at=slot, why='keeps the wires off the sharp edges of the sheets; stands 0.5 proud at both ends')
    wd = ext([(30.13, -1.0), (30.52, -1.42), (30.86, -1.42), (30.86, 1.42), (30.52, 1.42), (30.13, 1.0)], -7.55, 7.55, .12); S.add('slot closing wedge', 'fr4', wd, at=[at(rz=10*k, z=ZM + R.uniform(-.09, .09)) for k in range(36)], why='closes the slot mouth so no strand can reach the rotor')
    cap = yz([(y, z) for y, z in [(-W + .004, 0)] + [(-(W - RC) - RC*cos(t), IN - RC + RC*sin(t)) for t in range(0, 91, 15)] + [((W - RC) + RC*sin(t), IN - RC + RC*cos(t)) for t in range(0, 91, 15)] + [(W - .004, 0)]], 30.3, 37.05)
    lip = yz([(-1.55, 0), (-1.55, .95), (-1.40, 1.25), (-1.05, 1.42), (1.05, 1.42), (1.40, 1.25), (1.55, .95), (1.55, 0)], 30.02, 30.84) - box(30.6, 31, -2, 2, 1.2, 2) - yz([(-.35, 1.5), (-.22, 1.12), (.22, 1.12), (.35, 1.5)], 29, 32)
    post = yz([(-1.5, 0), (-1.5, 1.55), (-1.25, 1.85), (-.6, 1.9), (-.42, 1.45), (.42, 1.45), (.6, 1.9), (1.25, 1.85), (1.5, 1.55), (1.5, 0)], 36.7, 38) ^ ring(36.965, 37.17, -1, 3)
    ins = spun(cap + lip + post, a0=5.) + ring(36.985, 37.17, 0, .30, .04); ins = ins ^ ring(30.0, 37.17, -.1, 3); ins = ins.translate((0, 0, HS)) - spun(lin)
    S.add('end insulator with winding posts', 'plastic_white', ins, at=[at(z=ZM), at(z=ZM)@FLIP], why='rounds the ends of the teeth for the wire; its posts and lips hold the end turns')
    # ---------------------------------------------------- 3. coils: hand of winding alternates in each phase group of six, no type next to itself
    pos = {k: (k - 1) % 6 for k in range(36)}; hand = {k: 1 if pos[k] % 2 else -1 for k in range(36)}; kind = []
    for k in range(36): fam = [s for s in range(NV) if (s % 2 == 0) == (hand[k] > 0)]; pool = [q for q in fam if q not in kind[-3:]]; kind.append(int(R.choice(pool or fam)))
    front, rear = Cloud(1), Cloud(-1); rz = lambda P, a: np.c_[P[:, 0]*cos(a) - P[:, 1]*sin(a), P[:, 0]*sin(a) + P[:, 1]*cos(a), P[:, 2]]
    for k in range(36):
        for j in range(5): Q = rz(C[kind[k]][j], 5 + 10*k); front.add(Q, RW); rear.add(Q, RW)
    for s in range(NV):
        TT = [tooth(k) for k in range(36) if kind[k] == s]
        if not TT: continue
        for j in range(5):
            Q, on = fine(C[s][j], tol=.018, keep=[t*M for t in range(8)]); V = tubes(Q, RW, 8); cut = [int(np.where(on == 4*t*M)[0][0]) for t in range(8)]
            for t in range(7): S.add(f'coil type {s + 1}, turn {t + 1}, strand {"abcde"[j]}', 'copper_enamel', skin(V[cut[t]:cut[t + 1] + 1]), at=TT, why='one turn of one 0.45 mm enamelled wire; seven turns of five in hand make a tooth coil')
    print('coils placed %.1f s' % (time.time() - t0))
    # ---------------------------------------------------- 4. links from coil to coil (rear): five bare strands side by side, over the odd coils; some in sleeving, three sleeved joints
    LIM = 9.83; LK = []; nl = 0; strands, sleeves, joints, ties = [], [], [], []
    for k0 in range(1, 37, 6):
        for q, (i, x) in enumerate(((1, 32.9), (1, 35.3), (3, 32.8), (3, 35.4), (5, 34.6))):
            k = k0 + i; a = 5 + 10*k; x = x + R.uniform(-.2, .2); xb = x + R.uniform(-.5, .5); mid = []
            for j in range(5):
                xs, xe = x + (j - 2)*.49, xb + (j - 2)*.49; xm = (x + xb)/2 + (j - 2)*.505 + R.normal(0, .02); y0, y1 = -xs*T5 + R.normal(0, .03), xe*T5 + R.normal(0, .03); P = rear.drape([(q_[0], q_[1]) for q_ in rz(np.array([(xs, y0, 0), (xm, y0*.45, 0), (xm, y1*.45, 0), (xe, y1, 0)]), a)], 7.55, 7.55, RW, LIM - RW - .07); mid.append(P); P, _ = fine(P, 2, .018); strands.append(wire(P, RW, 7)); LK.append(P)
            for P in mid: rear.add(P, RW)
            nl += 1; kindl = nl % 5
            if kindl in (1, 3):
                jt = kindl == 1 and q == 0; f0, f1 = (.24, .76) if jt else (.17 + R.uniform(0, .06), .80 + R.uniform(-.05, .05)); m_ = sleeve(mid, .335 if jt else .315, .30, f0, f1); (joints if jt else sleeves).append(m_)
            else:
                y = R.uniform(-.9, .9); xm = (x + xb)/2; o = rect(-1.36, 1.36, -.33, .33, .3) - rect(-1.24, 1.24, -.22, .22, .2); ties.append(moved(ext(o, y - .22, y + .22), np.array([[1., 0, 0, xm], [0, 0, 1, 0], [0, -1, 0, -(LIM - .335)], [0, 0, 0, 1]])).rotate((0, 0, a)))
    def lot(name, mat, ms, why):
        for i, m_ in enumerate(ms): S.add(f'{name} {i + 1}', mat, m_.translate((0, 0, ZM)), why=why)
    lot('coil link strand', 'copper_enamel', strands, 'joins one coil to the next in its phase group'); lot('link sleeving', 'ptfe', sleeves, 'keeps a link off the coil it crosses'); lot('sleeved link joint', 'heatshrink', joints, 'soldered joint between two coils under shrink sleeve'); lot('link binding', 'lace', ties, 'holds the five strands of a link flat')
    # ---------------------------------------------------- 5. tails: start and finish of each group of six, sleeved, end at z 4.1 r 33.6 (leads carries on)
    ts, tw = [], []
    for k0 in range(1, 37, 6):
        for a in (10*k0, 10*k0 + 50):
            for j in range(5):
                b = 72*j + 20; e = (33.6 + .47*cos(b), .47*sin(b)); P = spline([(33.6 + (j - 2)*.42, R.normal(0, .05), -7.3), (33.6 + (j - 2)*.38, R.normal(0, .05), -7.9), (33.6 + (e[0] - 33.6)*1.05, e[1]*.9, -8.7), (*e, -9.3), (*e, -9.83)], 4); P, _ = fine(P, 1, .02); tw.append(wire(rz(P, a), .225, 7))
            ts.append(sweep(rz(np.array([(33.6, 0, -8.75), (33.6, 0, -8.8), (33.6, 0, -9.3), (33.6, 0, -9.68)]), a), [.80, .85, .85, .84], 16))
    lot('phase tail strand', 'copper_enamel', tw, 'start or finish of a group of six coils, on its way to the bus bars'); lot('tail sleeve', 'ptfe', ts, 'insulates a tail where it leaves the winding')
    # ---------------------------------------------------- 6. lacing: one waxed cord round each end, down between the coils, slanting over each coil
    rc = .19
    def cord(P):
        """two-ply waxed cord along P (dense points): two lobes that turn once in 1.5 mm -> rings"""
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = 8; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; u = np.cross(T[0], (.3, .2, 1.)); V = np.zeros((len(P), n, 3)); A = np.linspace(0, 2*PI, n, endpoint=False)
        for i in range(len(P)): u = u - T[i]*(u@T[i]); u /= np.linalg.norm(u); v = np.cross(T[i], u); f = 2*PI*l[i]/1.5; q = rc*(.86 + .17*np.cos(2*A)); V[i] = P[i] + (q*np.cos(A + f))[:, None]*u + (q*np.sin(A + f))[:, None]*v
        return V
    def even(P, h): l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(3, int(round(l[-1]/h)) + 1); q = np.linspace(0, l[-1], n); return np.c_[[np.interp(q, l, P[:, c]) for c in range(3)]].T
    def soft(P, n, lim, sgn):                                                             # rounds the corners as a cord does
        P = P.copy()
        for _ in range(n): P[1:-1] = (P[:-2] + 2*P[1:-1] + P[2:])/4
        P[:, 2] = sgn*np.minimum(np.abs(P[:, 2]), lim); return P
    def lacing(cl, name, skip=()):
        A = []; knots = []; Dk = {}; run = [k for k in range(36) if k not in skip]
        for k in run:
            a0, a1 = 10*k, 10*k + 10; r0, r1 = 31.9 + R.uniform(-.3, .3), 35.8 + R.uniform(-.4, .3); z0, z1 = 8.15 + R.uniform(-.1, .1), 8.35 + R.uniform(-.1, .1); m0 = R.uniform(.25, .75)
            if k % 9 == 4 and not skip: r0, r1 = r1, r0                                     # a hand now and then goes back the other way
            Dk[k] = cl.drape([pol(r0, a0), pol(r0 + (r1 - r0)*m0 + R.uniform(-.3, .3), a0 + 5), pol(r1, a1)], z0, z1, rc, LIM - rc)
        def V_run(P, Q, a): r_ = [np.hypot(*P[-1][:2]), np.hypot(*Q[0][:2])]; z_ = [abs(P[-1][2]), abs(Q[0][2])]; return np.array([(*pol(r_[0] + (r_[1] - r_[0])*t, a + .5*math.sin(3*t + a)), cl.sgn*(z_[0] + (z_[1] - z_[0])*t - .25*math.sin(PI*t))) for t in np.linspace(.04, .96, 14)])
        if not skip:                                                                       # one cord right round, cut into its 36 stitches where they meet
            Z = np.vstack([np.vstack([Dk[k], V_run(Dk[k], Dk[(k + 1) % 36], 10*k + 10)]) for k in run]); Z = np.vstack([Z, Z[:3]]); Z = soft(even(Z, .10), 14, LIM - rc, cl.sgn); Z = even(Z, .235); V = cord(Z); c = np.linspace(0, len(V) - 1, 37).astype(int); A = [skin(V[c[i]:c[i + 1] + 1]) for i in range(36)]
        else:
            for k in run:                                                                  # single ties: over the coil, tucked down along both sides
                P = Dk[k]; e0, e1 = P[0], P[-1]; tail = lambda e, a, dr: np.array([(*pol(np.hypot(*e[:2]) + dr*t, a), e[2] - cl.sgn*.3*t) for t in np.linspace(.1, 1, 6)]); Z = np.vstack([tail(e0, 10*k, 1.4)[::-1], P, tail(e1, 10*k + 10, -1.5)]); A.append(skin(cord(even(soft(even(Z, .10), 10, LIM - rc, cl.sgn), .24))))
        for k in run:
            if k % 6 == 3 or skip:
                P = Dk[k]; i = len(P)//2; c = P[i]; t = P[i + 1] - P[i - 1]; t /= np.linalg.norm(t); n_ = np.cross((0, 0, cl.sgn), t); up = np.array([0, 0, cl.sgn*1.]); B = [c + (.27*math.sin(2*q))*t + (.24*math.sin(q))*n_ + (.10 + .12*math.cos(3*q))*up for q in np.linspace(0, 2*PI, 18, endpoint=False)]; K = sweep(np.clip(B, [-99, -99, -LIM + rc], [99, 99, LIM - rc]), rc*.9, 5, closed=True)
                for sg in (1, -1): E_ = c + sg*(n_*R.uniform(1.0, 1.5) + t*.45*R.uniform(-1, 1)); h = cl.top(np.array([E_[:2]]), rc)[0]; Y = spline([c + .1*up, c + sg*n_*.55 + .02*up, (*E_[:2], cl.sgn*min(h, LIM - rc))], 3); Y[:, 2] = cl.sgn*np.minimum(np.abs(Y[:, 2]), LIM - rc); K = K + sweep(Y, rc*.9, 5)
                knots.append(K)
        lot(name + ' lacing cord, stitch', 'lace', A, 'ties the end turns down so they cannot move and chafe'); lot(name + ' lacing knot', 'lace', knots, 'locks the stitch')
    lacing(front, 'front'); lacing(rear, 'rear', skip=[k for k in range(36) if pos[k] % 2 == 1])
    # ---------------------------------------------------- 7. phase separators in the V between two phases, resin in the V of the other slots
    sep = ext([(31.3, 7.7), (36.6, 7.7), (36.75, 8.9), (36.2, 9.5), (31.9, 9.35), (31.2, 8.7)], -.09, .09); sep = moved(sep, np.array([[1., 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])); sepr = moved(ext([(34.7, 7.7), (36.6, 7.7), (36.7, 8.8), (36.2, 9.3), (34.8, 9.2)], -.09, .09), np.array([[1., 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]))
    S.add('phase separator, front', 'nomex', sep, at=[at(rz=a + R.uniform(-.25, .25), z=ZM) for a in range(10, 370, 60)], why='paper between coils of two phases, where the voltage is highest'); S.add('phase separator, rear', 'nomex', sepr, at=[at(rz=a + R.uniform(-.2, .2), z=ZM)@FLIP for a in range(10, 370, 60)], why='the same at the lead side')
    def web(seed, top):
        g = np.random.default_rng(seed); X = np.linspace(31.0, 36.75, 9); V = []; F = []
        for i, x in enumerate(X):
            w_ = .62 + .1*(x - 31)/6; h = top + g.normal(0, .07) - .25*(i in (0, 8)); V += [(x, -w_, 6.4), (x, w_, 6.4), (x, w_, h + .34), (x, w_*.5, h + .08), (x, g.normal(0, .06), h), (x, -w_*.5, h + .08), (x, -w_, h + .34)]
        m7 = 7
        for i in range(len(X) - 1):
            for j in range(m7): a, b, c, d = i*m7 + j, i*m7 + (j + 1) % m7, (i + 1)*m7 + (j + 1) % m7, (i + 1)*m7 + j; F += [(a, b, c), (a, c, d)]
        F += [(0, j + 1, j) for j in range(1, 6)] + [((len(X) - 1)*m7, (len(X) - 1)*m7 + j, (len(X) - 1)*m7 + j + 1) for j in range(1, 6)]; m = mesh(V, F); return m if m.volume() > 0 else mesh(V, [f[::-1] for f in F])
    for i in range(4): S.add(f'varnish in the V between coils, form {i + 1}', 'varnish', web(i, 7.62), at=[at(rz=10*k, z=ZM) for k in range(i, 36, 4)], why='bonds the end turns to each other'); S.add(f'potting between coils, form {i + 1}', 'epoxy', web(10 + i, 7.85), at=[at(rz=10*k, z=ZM)@FLIP for k in range(i, 36, 4)], why='leads coil heat into the core and stops chafing')
    # the saw of the cutaway runs at 342 deg through one side of the coil on tooth 34 (345 deg): there the resin between the wires is real
    k = 34; m_ = box(30.95, 36.74, -2.12, -1.366, -7.3, 7.3)
    for j in range(5): m_ = m_ - skin(tubes(fine(C[kind[k]][j], tol=.018, keep=[t*M for t in range(8)])[0], RW + .003, 8))
    m_ = join([q for q in m_.decompose() if q.volume() > .004]); S.add('potting between the wires, sawn slot', 'epoxy', m_, at=[tooth(k)], why='fills the slot, so heat gets out of the copper and no wire can chafe')
    S.add('inspection dot', 'paint_mark', cyl(.38, 0, .03, .01, x=37.72), at=[at(rz=a, z=ZM)@FLIP@at(z=HS) for a in (17., 19.)], why='winding tested: resistance, surge')
    # ---------------------------------------------------- 8. two thermistors pushed between coils at the lead side
    bead = turn([(0, -.95), (.35, -.85), (.48, -.5), (.5, .2), (.42, .7), (.2, .95), (0, 1.)], 16)
    for nm, a, x, h in (('A', 30, 32.0, .5), ('B', 150, 35.8, .4)):                                          # wires end at z 4.10: r 31.5 and 32.5 at 30 deg, r 35.4 and 36.2 at 150 deg (agreed with leads)
        T2 = [at(rz=a)@at(x=x, z=ZM - 8.35)]; S.add(f'thermistor {nm} bead', 'glass', bead, at=T2, why='reads the copper temperature, the limit of the peak torque')
        ld = join([wire(np.array([(s_*.18, 0, -.6), (s_*.22, 0, -.8), (s_*(h - .06), 0, -1.05), (s_*h, 0, -1.25), (s_*h, 0, -1.485)]), .13, 8) for s_ in (-1, 1)]); S.add(f'thermistor {nm} lead pair', 'tinned', ld, at=T2, why='takes the signal out'); S.add(f'thermistor {nm} lead sleeves', 'ptfe', join([cyl(.35, -1.48, -1.02, .04, x=s_*h) - cyl(.125, -1.5, -1., x=s_*h) for s_ in (-1, 1)]), at=T2, why='insulates the lead')
    S.save()
    # ---------------------------------------------------- 9. the same winding for the sawn unit, turned by -3 deg so that both saw planes (243, 342) go through the middle of a tooth and show round wire ends; the stop notches stay at the housing's teeth
    TURN = -3.; S2 = Sub('stator_cut'); Q3 = at(rz=TURN); nk = notched_raw = cs.slice(8.).simplify(.004) - cs.slice(20.5).simplify(.004); nk = CrossSection.batch_boolean([q for q in nk.decompose() if q.area() > .3], mf.OpType.Add)
    for n_, mat, m_, TT, saw, why in S.P:
        if n_ == 'potting between the wires, sawn slot': continue
        if n_ == 'lamination with three stop notches': m_, TT = sheet(plain.rotate(TURN) - nk), [at(rz=-TURN)@t for t in TT]
        S2.add(n_, mat, m_, at=[Q3@t for t in TT], saw=saw, why=why)
    for k, a in ((24, 242), (34, 342)):
        for e, sg in (('front', 1), ('rear', -1)):
            g = np.random.default_rng(k + sg); ph = g.uniform(0, 6, 4)
            def men(v, ph=ph): v = np.array(v); t = v[:, 2] > 8.; v[t, 2] += .10*np.sin(2.1*v[t, 0] + ph[0]) + .08*np.sin(3.7*v[t, 1] + ph[1]) + .05*np.sin(6*v[t, 0] + ph[2]); return v
            m_ = box(31.0, 36.72, -1.3, 1.3, HC + .004, 8.55).refine_to_length(.5).warp_batch(men)
            m_ = m_ if sg > 0 else moved(m_, FLIP)
            for j in range(5): m_ = m_ - skin(tubes(fine(C[kind[k]][j], tol=.018, keep=[t*M for t in range(8)])[0], RW + .003, 8))
            S2.add(f'potting round the wire ends, {a} deg, {e}', 'epoxy', join([q for q in m_.decompose() if q.volume() > .002]), at=[Q3@tooth(k)], why='resin between the wires, wires subtracted; carries heat and stops chafing')
    S2.save()
if __name__ == '__main__': main()
