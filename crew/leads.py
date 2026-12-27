"""Phase bus, star point, lead joints, grommet, leads and plugs.   One phase: lead -> crimp -> bus arc -> start of its two coil groups (6 coils each); their finishes -> sleeved returns -> star crimp at -18 deg.
Coil tails come from stator.py at r 33.6, z 4.10: starts B 10, 190  C 70, 250  A 130, 310; finishes B 60, 240  C 120, 300  A 180, 0; thermistors at 30 (r 31.5, 32.5) and 150 (r 35.4, 36.2).
Stack behind the coil ends, z: star returns 1.6..2.5 | paper | arc B 2.62..2.96 | paper | arc C 3.06..3.40 | paper | arc A 3.50..3.84 | paper 3.94."""
from kit import *
import layout as L
R = np.random.default_rng(4); W0 = 25.714; WX = at(rz=W0); COLS = [('B', 'wire_blue', -3.3), ('A', 'wire_yellow', -1.1), ('C', 'wire_red', 1.1)]
def pol(r, a, z): return np.array([r*cos(a), r*sin(a), z])
def loc(x, t, z): return (WX@np.array([x, t, z, 1.]))[:3]                                  # window coordinates: x outward, t along the rim
def arcpts(r, a0, a1, z, step=.9): k = max(3, int(abs(a1 - a0)*math.radians(1)*r/step) + 2); return [pol(r, a, z) for a in np.linspace(a0, a1, k)]
def over(P): P = np.asarray(P, float); return np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]])      # a path a little longer at both ends, for bores
def tube(path, ro, ri, n=16): return sweep(path, ro, n) - sweep(over(path), ri, n)
def cutpath(P, s0, s1):                                                                      # the piece of a path between two arc lengths (s1 <= 0 counts from the end)
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s1 = d[-1] + s1 if s1 <= 0 else s1; s0 = d[-1] + s0 if s0 < 0 else s0; S_ = np.r_[s0, d[(d > s0 + .12) & (d < s1 - .12)], s1]; return np.c_[[np.interp(S_, d, P[:, i]) for i in range(3)]].T
def length(P): return np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
def frame_at(P, s, up=(0, 0, 1)):                                                            # placement whose z runs along the path at arc length s and whose x looks to `up`
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = lambda q: np.array([np.interp(q, d, P[:, i]) for i in range(3)]); t = f(min(s + .3, d[-1])) - f(max(s - .3, 0)); t /= np.linalg.norm(t); x = np.asarray(up, float); x = x - t*(x@t); x /= np.linalg.norm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(t, x), t, f(s); return m
def strands(P, n, d, lay=9.):                                                                # n twisted strands of diameter d, laid 1 + 6 + 12
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; F = [frame_at(P, q) for q in s]; J = [(rr, 360*i/c + 11*c) for c, rr in ((1, 0.), (6, d*1.02), (12, d*1.97)) for i in range(c)]
    return join([sweep(np.array([(F[i]@np.array([rr*cos(a + 360*s[i]/lay), rr*sin(a + 360*s[i]/lay), 0, 1]))[:3] for i in range(len(P))]), d/2*.99, 6) for rr, a in J[:n]])
def mark(txt, size, r, h=.05):
    """print running along a sleeve of radius r (axis z), on its x side; fine facets, so that no stroke sinks into the sleeve"""
    m = text(txt, size, h + .06).rotate((0, 0, 90)).translate((0, 0, -.06)).refine_to_length(.3); f = lambda v: np.c_[(r + v[:, 2])*np.cos(v[:, 0]/r), (r + v[:, 2])*np.sin(v[:, 0]/r), v[:, 1]]; m = m.warp_batch(f); return m
def ziptie(x0, x1, z0, z1, w=2.4, t=1.):
    """flat cable tie round a bundle (cross-section x, z), strap w wide along y, head with its pawl slot and the cut tail"""
    q = min(x1 - x0, z1 - z0); b = rect(x0 - t, x1 + t, z0 - t, z1 + t, q*.42).extrude(w) - rect(x0, x1, z0, z1, q*.40).extrude(w + 2).translate((0, 0, -1)); m = (z0 + z1)/2
    hd = box(x1 + t - .5, x1 + t + 2.4, m - 2, m + 2, -.7, w + .7, .5, .2) - box(x1 + t + .3, x1 + t + 1.5, m - 9, m + 9, .3, w - .3) + box(x1 + t + .35, x1 + t + 1.35, m - 2.6, m + 3.1, .35, w - .35); return (b + hd).translate((0, 0, -w/2)).rotate((90, 0, 0))
OUTX = [-4.9, -1.7, 1.45, 4.95]; PATH, ENDS = {}, {}
XG = 37.5                                                                                   # the grommet's inner face: here every lead is divided into an inside and an outside piece
def outside(ti, to): return [loc(40.6, ti, 3.), loc(42., ti + .15*(to - ti), 3.), loc(45., ti + .8*(to - ti), 3.), loc(48., to, 3.), loc(52., to, 2.95), loc(56.5, to + .35, 2.8), loc(61., to + 1.35, 2.5), loc(65., to + 2.9, 2.1)]
def radius(P, r1): x = P@loc(1, 0, 0); return np.interp(x, [40.6, 42., 45.5, 47.], [1.03, 1.12, r1*.92, r1])       # leads grow from the inner sleeve to their outside diameter inside the strain relief
def pwire(P, k=5): return spline([pol(*q) for q in P], k)                                     # smooth path through points given as (radius, angle, height)
def inside():
    S = Sub('leads'); LANE = dict(B=33.85, A=31.85, C=29.8); LAY = dict(B=(2.62, 2.96), C=(3.06, 3.40), A=(3.50, 3.84)); ZL = 2.86; JA = dict(B=12., A=-11.5, C=-9.2); TON = {}; solid = []; cu, st = [], []
    for (n, mat, t0), to in zip(COLS, OUTX):
        q = LANE[n]; zl = 2.6 if n == 'B' else ZL; Rb = dict(B=3., A=5.2, C=7.4)[n]; arc = [loc(36.3 - Rb*sin(a), -6.3 + Rb*cos(a), 3. - (3. - zl)*a/82) for a in np.linspace(0, 82, 12)]
        a0 = math.degrees(math.atan2(arc[-1][1], arc[-1][0])); lane = arcpts(q, a0 - (1. if n == 'B' else 2.2), JA[n], zl); inn = np.array([loc(XG, t0, 3.), *arc, *lane]); ou = spline(outside(t0, to), 6); PATH[n] = ou; ol = np.vstack([[loc(XG, t0, 3.), loc(39., t0, 3.)], ou])
        o0 = sweep(inn, 1., 18); o1 = sweep(ol, radius(ol, 1.5), 22); solid += [o1]
        S.add(f'phase {n} lead, inner insulation', mat, o0 - sweep(over(inn), .66, 12), why='thin wall insulation inside the housing, 2 mm across'); S.add(f'phase {n} lead, copper core', 'copper_bare', sweep(inn, .655, 12), why='1.5 mm2 of fine strands')
        S.add(f'outside phase {n} lead', mat, o1 - sweep(over(ol), .71, 14), why='flexible silicone lead, 3 mm across'); S.add(f'outside phase {n} lead copper', 'copper_bare', sweep(ol[:-2], .70, 14), why='1.5 mm2 of fine strands')
        d = ou[-1] - ou[-2]; d /= np.linalg.norm(d); sd = np.cross((0, 0, 1.), d); m0 = R.uniform(-.12, .12); L0 = 5.6 + R.uniform(-.3, .5); tip = np.array([ou[-2], ou[-1]] + [ou[-1] + d*x + sd*m0*x*x*.12 for x in np.linspace(.5, L0, 14)]); S.add(f'outside phase {n} bare strands', 'copper_bare', strands(tip, 19, .28, 11.), why='stripped 5.6 mm, twisted'); tt = cutpath(tip, -2.3, 0)
        S.add(f'outside phase {n} tinned tip', 'solder', sweep(np.vstack([tt, tt[-1] + d*.12]), np.r_[np.linspace(.60, .735, len(tt)), .5], 16), why='tinned so that no strand strays')
        if n == 'B': continue
        a1 = JA[n]; am = math.degrees(1/q); S.add(f'phase {n} strands in the joint', 'tinned', strands(arcpts(q, a1, a1 - 6.2*am, ZL, .5), 19, .245), why='stripped end of the lead')
        fer = np.array(arcpts(q, a1 - 1.6*am, a1 - 12.*am, ZL, .5)); S.add(f'phase {n} crimp ferrule', 'tinned', tube(fer, .84, .645, 18) - join([moved(cyl(.42, .74, 1.2, n=12), frame_at(fer, 2.4 + 5.4*i, (0, 0, -1))@at(ry=90)) for i in (0, 1)]), why='joins lead and bus arc')
        zc = sum(LAY[n])/2; aj = a1 - 7.*am; g = lambda f, k, z: pol(q + (30.8 - q)*f, aj - k*am, z); TON[n] = (np.array([g(0, 0, ZL), g(0, 3.5, ZL), g(0, 5.4, ZL), g(.12, 6.6, ZL + (zc - ZL)*.5), g(.3, 7.8, zc), g(.8, 10., zc), g(1, 12., zc)]), aj - 11.*am)
        shr = np.array(arcpts(q, a1 + .9*am, a1 - 10.4*am, ZL, .5)); u = np.linspace(0, 1, len(shr)); u2 = np.r_[0, u, 1]
        S.add(f'phase {n} joint heat shrink', 'heatshrink', sweep(shr, np.interp(u, [0, .1, .2, .9, 1], [1.02, 1.02, .97, .97, .9]), 20) - sweep(over(shr), np.interp(u2, [0, .10, .2, 1], [1.0, 1.0, .845, .845]), 20), why='insulates the crimp'); S.add(f'phase {n} joint mark', 'silk', moved(mark(n, 1.3, .97, .03), frame_at(shr, length(shr)*.55, (0, 0, -1))), why='printed on the heat shrink')
    # ---- joint of phase B right behind the window: lead, first coil tail (10 deg) and bus strip in one crimp
    q, am = LANE['B'], math.degrees(1/LANE['B']); P = np.array([pol(q, a, z) for a, z in ((12., 2.6), (11., 2.55), (10., 2.44), (9., 2.36), (7.5, 2.34), (6., 2.34), (4.5, 2.34), (2.6, 2.34))]); S.add('phase B strands in the joint', 'tinned', strands(P, 19, .22), why='stripped end of the lead')
    for i in range(5): h = 72*i + 20; w = 18 + 36*i; st.append(sweep(pwire([(33.6 + .42*cos(h), 10 + .42*sin(h)/.586, 4.14), (33.6 + .42*cos(h), 9.9 + .42*sin(h)/.586, 3.9), (33.75 + .6*cos(w), 8.7 + .1*i, 3.0 + .5*sin(w)), (q + .59*cos(w), 7.2, 2.62 + .57*sin(w)), (q + .59*cos(w), 5., 2.62 + .57*sin(w)), (q + .59*cos(w), 2.4 + R.uniform(-.2, .4), 2.62 + .57*sin(w))]), np.interp(np.linspace(0, 1, 26), [0, .5, .8, 1], [.225, .22, .2, .2]), 8))
    fer = np.array(arcpts(q, 7.9, 2.3, 2.6, .5)); S.add('phase B crimp ferrule', 'tinned', tube(fer, .95, .81, 20) - moved(cyl(.45, .85, 1.3, n=12), frame_at(fer, 1.7, (0, 0, -1))@at(ry=90)), why='joins lead, first coil group and bus strip'); shr = np.array(arcpts(q, 6.9, 1.2, 2.6, .4)); S.add('phase B joint heat shrink', 'heatshrink', tube(shr, 1.05, .955, 20), why='insulates the crimp'); S.add('phase B joint mark', 'silk', moved(mark('B', 1.3, 1.05, .03), frame_at(shr, 1.7, (0, 0, -1))), why='printed on the heat shrink')
    strip = pwire([(q, 2.9, 2.6), (q, 1.2, 2.6), (q, -.2, 2.45), (q, -2., 2.2), (q, -5, 2.2), (q, -10, 2.2), (q, -15, 2.2), (q, -20., 2.25), (33.8, -24., 2.6), (33.2, -27., 2.79), (31.6, -31., 2.79), (30.8, -34., 2.79)], 4); sl = strip[3:-13]
    S.add('phase B strip sleeve', 'kapton', sweep(sl, 1, flat=(1.62, .56)) - sweep(over(sl), 1, flat=(1.42, .35)), why='insulates the strip between the star point and the other leads')
    # ---- flat copper arcs with ears, one layer per phase
    RUN = dict(B=[190], C=[70, 250], A=[130, 310]); END = dict(B=[60, 240], C=[120, 300], A=[180]); D = 6.; TAILS = []
    ear = lambda a, z0, z1: (box(32.3, 34.75, -1.35, 1.35, z0, z1, .4) - cyl(.35, z0 - 1, z1 + 1, x=32.95, n=12)).rotate((0, 0, a))
    for n, As in RUN.items():
        z0, z1 = LAY[n]; b = sector(29.05, 32.6, As[0] + D - 2.6, 360 + (-32.5 if n == 'B' else TON[n][1]), z0, z1) + join([ear(a + D, z0, z1) for a in As]) + (sweep(strip, 1, flat=(1.4, .34)) if n == 'B' else sweep(TON[n][0], 1, flat=(1.05, z1 - z0)))
        for a in np.arange(As[0] + 20., 322., 15.): b -= cyl(.5, z0 - 1, z1 + 1, x=30.8*cos(a), y=30.8*sin(a), n=14) if 0 else Manifold()
        S.add(f'phase {n} bus arc', 'copper_bare', b, why='carries the phase current from the lead to the starts of its coil groups'); TAILS += [(a, z0) for a in As]
    for i, (z0, z1) in enumerate([(2.52, 2.62), (2.96, 3.06), (3.40, 3.50), (3.84, 3.94)]): S.add(f'bus insulator {i + 1}', 'nomex', sector(28.88, 32.85, 71. - .6*i, 331. + .5*(i % 2), z0, z1), why='0.1 mm aramid paper between the layers')
    S.add('bus spacer, lower', 'fr4', sector(29.05, 32.6, 72., 193., *LAY['B']), why='fills the layer where phase B ends'); S.add('bus spacer, upper', 'fr4', sector(29.05, 32.6, 71.6, 133., *LAY['A']), why='fills the layer where phase A ends')
    # ---- coil starts: five wires in hand turn under the ear; claws and solder hold them
    so, cl = [], []
    for a, z0 in TAILS:
        zt = z0 - .235; e = a + D
        for i in range(5):
            h = 72*i + R.uniform(0, 40); f = (i - 2)*.455; c, d = .42*cos(h), .42*sin(h)/.586; st.append(sweep(pwire([(33.6 + c, a + d, 4.14), (33.6 + c, a + d + .2, 4.14 - .25*(4.14 - zt)), (33.62 + .6*c + .3*f, a + 1.5 + .5*d, zt + .32*(4.14 - zt) + .12*sin(h)), (33.65 + .8*f, a + 3. + .2*d, zt + .03), (33.7 + f, e - 1.8, zt), (33.7 + f, e, zt), (33.7 + f, e + 1.6 + R.uniform(-.2, 1.1), zt)]), .225, 8))
        so.append((Manifold.sphere(1., 20).scale((1.22, 1.0, .42)) ^ box(-2, 2, -2, 2, -.46, .235)).translate((33.75, 0, zt)).rotate((0, 0, e + R.uniform(-.9, .3)))); cl.append((box(32.55, 34.95, -.55, .55, zt - .32, zt - .225, .2) + box(34.78, 34.95, -.55, .55, zt - .32, z0 + .1)).rotate((0, 0, e - 1.75)))
    # ---- star point: five sleeved returns and the last tail (0 deg) in one crimp at -18 deg
    CS = (36.15, 2.75); stt, stf, RET = [], [], []; hexa = lambda k, f=1.: (CS[0] + f*.655*cos(-60*k), CS[1] + f*.655*sin(-60*k))
    for k, (a, r, n) in enumerate([(240, 34.42, 'B'), (300, 33.42, 'C'), (180, 32.0, 'A'), (120, 30.88, 'C'), (60, 29.76, 'B')]):
        h1, h2 = hexa(k, 1.45), hexa(k); near = r > 33; x0 = 312. + k; x1 = 322.5 + 1.7*k
        P = [(33.52, a + 2.6, 2.06), (33.47, a + 4.5, 2.05), (33.4 + .25*(r - 33.4), a + 6.5, 2.04), (33.4 + .8*(r - 33.4), a + 9., 2.04)] + [(r, b, 2.04) for b in np.linspace(a + 11.5, x0, max(2, int((x0 - a - 11.5)/6)))] + [(r + .5*(h1[0] - r), (x0 + x1)/2, 2.04), (h1[0] - .1*(h1[0] - r), x1, 2.04 + .15*(h1[1] - 2.04)), (h1[0], max(330.5, x1 + 1.6), h1[1]), (h1[0], 333.6, h1[1]), (h2[0], 336.8, h2[1]), (h2[0], 341., h2[1]), (h2[0], 346., h2[1])]
        C = pwire(P, 4); RET.append((n, a, cutpath(C, 2.6, -7.2))); stt.append(sweep(C, .31, 10)); stf.append(tube(cutpath(C, .001, 3.0), .62, .48, 16))
        for i in range(5): h = 72*i + R.uniform(0, 40); c, d = cos(h), sin(h)/.586; st.append(sweep(pwire([(33.6 + .42*c, a + .42*d, 4.14), (33.6 + .42*c, a + .42*d + .1, 3.6), (33.58 + .38*c, a + .5 + .3*d, 2.95 + .1*sin(h)), (33.55 + .3*c, a + 1.5 + .1*d, 2.3 + .2*sin(h)), (33.52 + .25*c, a + 2.7, 2.06 + .25*sin(h)), (33.5 + .24*c, a + 3.9, 2.06 + .24*sin(h))]), .2, 8))
    e = hexa(5)
    for i in range(5): h = 72*i + 10; c, d = cos(h), sin(h); st.append(sweep(pwire([(33.6 + .42*c, .42*d/.586, 4.14), (33.62 + .42*c, -.5 + .5*d, 3.88), (33.8 + .4*c, -2.2 + .3*d, 3.42 + .2*d), (34.1 + .36*c, -4.4, 3.27 + .36*d), (34.55 + .36*c, -6.6, 3.2 + .36*d), (35.6 + .36*c, -9.2, 3.2 + .36*d), (e[0] + .2*c, -12., e[1] + .2*d), (e[0] + .17*c, -14., e[1] + .17*d), (e[0] + .17*c, -21., e[1] + .17*d)]), np.interp(np.linspace(0, 1, 41), [0, .7, .85, 1], [.225, .21, .15, .15]), 8))
    for n, a, body in RET: S.add(f'star return {n} {a}', dict((c[0], c[1]) for c in COLS)[n], tube(body, .45, .32, 12), why='sleeved return from the finish of a coil group to the star point')
    T3 = join(stt); J = join(st); S.add('star return wires', 'copper_bare', T3, why='solid copper'); S.add('coil group tails', 'copper_enamel', J - T3, why='five wires in hand, coming down from the coils'); S.add('return ferrules', 'tinned', join(stf), why='join tail and return'); S.add('solder on the bus ears', 'solder', join(so) - J - join(cl), why='wets wires and ear'); S.add('ear claws', 'copper_bare', join(cl), why='folded over the wires before soldering')
    sc = np.array(arcpts(CS[0], 337.0, 345.6, CS[1], .45)); S.add('star point crimp', 'tinned', tube(sc, 1.13, .99, 24) - join([moved(cyl(.45, 1.0, 1.4, n=12), frame_at(sc, b, (0, 0, -1))@at(ry=90)) for b in (1.7, 3.8)]), why='the star point: all three phases meet here'); S.add('star point solder', 'solder', sweep(cutpath(sc, .25, -.25), .988, 24) - T3 - J, why='fills the crimp')
    cap = np.array(arcpts(CS[0], 335.4, 347.8, CS[1], .4)); u = np.linspace(0, 1, len(cap)); u2 = np.r_[0, u, 1]; S.add('star point sleeve', 'heatshrink', sweep(cap, np.interp(u, [0, .1, .16, .80, .9, 1], [1.27, 1.27, 1.22, 1.22, 1.08, 1.02]), 24) - sweep(over(cap), np.interp(u2, [0, .16, .82, .9, 1], [1.14, 1.135, 1.135, .97, .92]), 24), why='heat shrink over the star point'); S.add('star point mark', 'silk', moved(mark('N', 1.5, 1.22, .03), frame_at(cap, length(cap)*.35, (0, 0, -1))), why='neutral')
    # ---- lacing round the stack, blocks to the cover tabs, lacing round the three leads
    def loop(x0, x1, z0, z1, w, t=.1): return (rect(x0 - t, x1 + t, z0 - t, z1 + t, .35).extrude(w) - rect(x0, x1, z0, z1, .28).extrude(w + 2).translate((0, 0, -1))).rotate((90, 0, 0)).translate((0, w/2, 0))
    lac = loop(28.86, 32.87, 1.57, 3.945, .75); knot = join([torus(.3, .13, 0, 8).rotate((70, 0, 20)), torus(.28, .13, 0, 8).rotate((20, 60, 0)).translate((.1, .12, 0)), sweep(spline([(0, 0, 0), (.3, .5, .1), (.2, 1.1, .3)], 4), .12, 6), sweep(spline([(0, 0, 0), (.35, -.4, .1), (.5, -1., .25)], 4), .12, 6)]).translate((33.05, 0, 2.05)); kn2 = knot.mirror((0, 1, 0)).rotate((0, 0, 0)).translate((0, 0, .5))
    LA = [81.5, 89, 98, 107, 142, 150, 158, 167, 203, 211, 219, 227, 246, 264, 272, 281, 289, 307]; J_ = [a + R.uniform(-1, 1) for a in LA]; S.add('bus lacing', 'lace', lac, [at(rz=a) for a in J_] + [at(rz=a + 1.9 + R.uniform(-.3, .3)) for a in J_[:-1:2]], why='waxed cord holds the stack together'); S.add('bus lacing knots', 'lace', knot, [at(rz=a) for a in J_[:-1:2]], why='two half hitches'); S.add('bus lacing knots, left hand', 'lace', kn2, [at(rz=a) for a in J_[1:-1:2]], why='two half hitches')
    S.add('bus locating blocks', 'plastic_white', box(32.87, 34.97, -1.6, 1.6, 2.75, 3.9, .3, .1) - box(33.35, 34.45, -.9, .9, 1, 5, .25), [at(rz=a) for a in (64.9, 115., 175., 235., 295.)], why='stand between the stack and the cover tabs, keep the ring centred')
    S.add('lead lacing', 'lace', loop(28.79, 34.90, 1.60, 3.87, .7), [at(rz=a) for a in (13.9, 12.7, -3.6, -4.8)], why='ties the three leads side by side'); S.add('lead lacing knots', 'lace', knot.translate((-1.15, 0, -.5)), [at(rz=13.3), at(rz=-4.2)], why='two half hitches')
    S.add('stack end tape', 'kapton', loop(28.80, 32.93, 1.50, 3.96, 3.2, .06), [at(rz=a) for a in (74.6, 93.5, 238.4, 324.)], why='tape over the paper edges'); fr = join([box(36.6, 37.6, -1.2, 1.2, 24, 26, .3).rotate((0, 0, a)) for a in np.arange(0, 360, 30)] + [cyl(.9, 24, 26, x=33.7*cos(a), y=33.7*sin(a), n=16) for a in np.arange(15, 375, 30)])
    S.add('front insulating washer', 'nomex', ring(30.2, 37.15, 24.76, 25., n=160) - fr, why='aramid paper on the bulkhead, keeps the front end turns off the metal')
    bands = []
    for k, (n, a, body) in enumerate(RET):
        for f in np.linspace(.12, .9, max(2, int(length(body)/38))): c = cutpath(body, f*length(body), f*length(body) + 2.2); bands.append(tube(c, .50, .455, 14))
    S.add('return marker bands', 'silk', join(bands), why='count bands: which coil group a return belongs to')
    # ---- signals: six wires from the board, thermistor pairs, boot, signal cable
    C = spline([loc(29.07, 0, 3.), loc(29.8, .45, 2.95), loc(30.9, 1.7, 2.8), loc(32., 2.85, 2.7), loc(33.2, 3.3, 2.75), loc(34.2, 3.3, 2.8)], 5); N = np.gradient(C, axis=0); N /= np.linalg.norm(N, axis=1)[:, None]; sd = np.cross((0, 0, 1.), N); wires = []
    for i, c in enumerate(['wire_white', 'wire_orange', 'wire_blue', 'wire_black', 'wire_yellow', 'wire_red']): wires.append(S.add(f'signal wire {i + 1}', c, sweep(C + sd*(i % 3 - 1)*.52 + np.array([0, 0, 1.])*(i//3 - .5)*.52, .25, 8), why='encoder supply and bus from the board'))
    S.add('signal loom sleeve', 'heatshrink', sweep(cutpath(C, 0, 1.1), .98, 16) - join(wires), why='collects the six wires of the board connector'); th = []
    for r, w in ((31.5, [(32.2, 2.75, 3.72), (33.2, 2.95, 3.55), (34.3, 2.95, 3.4)]), (32.5, [(33.0, 3.3, 3.75), (33.7, 3.65, 3.6), (34.5, 3.65, 3.4)])): p = pol(r, 30., 4.13); b = pol(r, 29.9, 3.95); th.append(S.add(f'thermistor 1 wire {"ab"[len(th)]}', 'wire_white', sweep(spline([p, b, *[loc(*x) for x in w]], 6), .33, 10), why='winding temperature, joins the signal cable'))
    turnA = lambda a: np.interp(a, [38, 52, 67, 113, 127, 146], [0, 0, 0, 900, 900, 1260]); A_ = np.r_[np.linspace(144.5, 38., 120)]
    for s_, r in ((-1, 35.4), (1, 36.2)):
        P = [pol(r, 150., 4.13), pol(r, 149.8, 3.95), pol(r, 148.3, 3.5)] + [pol(35.8 + s_*.4*cos(turnA(a)), a, np.interp(a, [45, 52, 67, 72, 108, 113, 127, 132], [3.5, 3.6, 3.6, 3.3, 3.3, 3.6, 3.6, 3.35]) + .38*sin(turnA(a))*s_) for a in A_] + [loc(35.05 + s_*.36, 5.9, 3.3), loc(34.75 + s_*.35, 4.6, 3.1), loc(34.7 + s_*.35, 3.6, 3.)]
        th.append(S.add(f'thermistor 2 wire {"ab"[s_ > 0]}', 'wire_white', sweep(np.array(P), .33, 9), why='winding temperature, twisted, runs over the cover tabs to the signal cable'))
    bt = np.array([loc(x, 3.3, z) for x, z in zip(np.linspace(33.4, 36.4, 12), np.linspace(2.88, 3., 12))]); u = np.linspace(0, 1, 12); S.add('signal breakout boot', 'heatshrink', (sweep(bt, np.interp(u, [0, .12, .5, .7, 1], [1.12, 1.16, 1.12, 1.09, 1.02]), 20) + sweep(np.array([loc(34.75, 3.4, 3.), loc(34.77, 4.6, 3.05), loc(34.82, 5.1, 3.12)]), .82, 16)) - sweep(np.array([loc(35.3, 3.3, 3.), loc(37, 3.3, 3.)]), .98, 18) - join(wires + th), why='where the cores enter one jacket')
    ou = spline(outside(3.3, OUTX[3]), 6); PATH['S'] = ou; ol = np.vstack([[loc(XG, 3.3, 3.), loc(39., 3.3, 3.)], ou]); o1 = sweep(ol, radius(ol, 1.75), 22); solid += [o1]; S.add('signal cable, inner jacket', 'wire_black', sweep(np.array([loc(35.3, 3.3, 3.), loc(XG, 3.3, 3.)]), .98, 18), why='screened, eight cores')
    d = ou[-1] - ou[-2]; d /= np.linalg.norm(d); sd = np.cross((0, 0, 1.), d); up = np.cross(d, sd); S.add('outside signal cable', 'wire_black', o1 - sweep(np.array([ou[-1] - d*2., ou[-1] + d]), 1.42, 18), why='3.5 mm screened signal cable')
    S.add('outside signal cable screen', 'tinned', sweep(np.array([ou[-1] - d*2., ou[-1] + d*.9]), 1.41, 20) - join([sweep(np.array([ou[-1] - d*2.1 + 1.47*(sd*cos(h) + up*sin(h))] + [ou[-1] + d*x + 1.47*(sd*cos(h + g*60*(x + 2)) + up*sin(h + g*60*(x + 2))) for x in np.linspace(-1.5, 1.1, 7)]), .09, 5) for h in range(0, 360, 36) for g in (-1, 1)]), why='tinned braid, cut back'); tips = []
    for i, c in enumerate(['wire_white', 'wire_orange', 'wire_blue', 'wire_black', 'wire_yellow', 'wire_red', 'wire_white', 'wire_white']):
        h = 360*i/7 if i < 7 else 0; e = (sd*cos(h) + up*sin(h))*(0 if i == 7 else 1); L0 = 5.2 + R.uniform(0, 1.); Q = np.array([ou[-1] + d*(.9 + x) + e*(.90 + .035*x*x*R.uniform(.7, 1.1)*(1 if e@up > -.6 else .4)) for x in np.linspace(0, L0, 7)]); S.add(f'outside signal core {i + 1}', c, sweep(Q, .36, 9), why='one of the eight cores'); g = Q[-1] - Q[-2]; g /= np.linalg.norm(g); tips.append(sweep(np.array([Q[-1], Q[-1] + g*1.5, Q[-1] + g*1.62]), [.19, .2, .1], 9))
    S.add('outside signal core tips', 'solder', join(tips), why='stripped and tinned')
    # ---- grommet and moulded strain relief (built with the window on +x, then turned)
    B = join(solid).rotate((0, 0, -W0)); lens = lambda w, z0, z1, r: rect(-w, w, z0, z1, r).extrude(9).rotate((90, 0, 0)).rotate((0, 0, 90)).translate((36, 0, 0))
    g = (lens(4.5, 1.7, 4.3, .3) ^ ring(38.19, 39.43, 0, 6, n=360)) + (lens(5.0, 1.32, 4.08, .5) ^ ring(37.5, 38.217, 0, 6, n=360)) + (lens(5.9, .45, 5.6, .9) ^ ring(39.417, 40.6, 0, 6, .25, n=360)); S.add('outside window grommet', 'rubber', (g - B).rotate((0, 0, W0)), why='fills the 9 x 2.6 window: seals and saves the insulation')
    p = poly([(40.4, -5.2), (42., -5.4), (47.6, -7.1), (47.6, 7.4), (42., 5.6), (40.4, 5.2)]).offset(-.6, mf.JoinType.Round, 2., 20).offset(.6, mf.JoinType.Round, 2., 20); bt = ext(p, .75, 5.25, .5) - ring(30, 40.601, -1, 9, n=360)
    gr = join([box(x, x + .75, -9, 9, -1, 1.2) + box(x, x + .75, -9, 9, 4.8, 7) + box(x, x + .75, -9, -4.95 - (x - 41)*.28, -1, 9) + box(x, x + .75, 5.1 + (x - 41)*.3, 9, -1, 9) for x in (42.4, 43.9, 45.4)]); S.add('outside moulded strain relief', 'rubber', (bt - gr - B).rotate((0, 0, W0)), why='bends the four cables gently, 7 mm long')
    S.add('outside cable tie at the strain relief', 'tie', ziptie(-6.45, 6.75, 1.24, 4.76, 2.4, .8).rotate((0, 0, 90)), [WX@at(x=50.2)@at(rz=0)], why='takes the pull off the grommet')
    for (n, mat, _), o in zip(COLS, OUTX):
        P = PATH[n]; s0 = length(P) - 9.8; S.add(f'outside phase {n} label', 'label', tube(cutpath(P, s0, s0 + 6.5), 1.62, 1.505, 20), why='printed heat-shrink label')
        for k, z in ((0, -1), (1, 1)): S.add(f'outside phase {n} label print {k + 1}', 'plastic_black', moved(mark(f'M4 {n}', 1.7, 1.62, .03), frame_at(P, s0 + 3.2, (0, 0, z))), why='phase mark')
    S.save(); return S
# ================================================================ the way on: up the leg, or over the bench
RP = dict(A=1.5, B=1.5, C=1.5, S=1.75); TIN = dict(B=-3.3, A=-1.1, C=1.1, S=3.3); MAT = dict(B='wire_blue', A='wire_yellow', C='wire_red', S='wire_black')
def onward(n, pts, k=8):                                                                      # continues a cable of the actuator through more points, then relaxes it as a real cable would
    i = 'BACS'.index(n); o = outside(TIN[n], OUTX[i]); P = spline([o[-2], o[-1], 1.6*o[-1] - .6*o[-2], *[np.asarray(p, float) for p in pts]], k)[k:]; P = cutpath(P, 0, 0); q = np.linspace(0, length(P), int(length(P)/1.1)); P = np.array([frame_at(P, x)[:3, 3] for x in q]); d = o[-1] - o[-2]; d /= np.linalg.norm(d); P[1] = P[0] + 1.1*d; P[2] = P[0] + 2.2*d
    for _ in range(60): P[3:-3] += .5*((P[2:-4] + P[4:-2])/2 - P[3:-3])
    return P
def cable(S, n, P):
    """the lead after its splice with the stripped end of the actuator's own 25 mm: the crimp or the row of core splices sits under a heat-shrink sleeve"""
    r = RP[n]; fat = .95 if n == 'S' else 0.; J_ = cutpath(P, .001, 9.6); K_ = cutpath(P, .4, 6.8); u = np.linspace(0, 1, 26); ov = np.vstack([P[0] + 2*(P[0] - P[1]), P]); Q_ = np.array([frame_at(ov, x)[:3, 3] for x in np.linspace(.4, 13.6, 26)]); P = cutpath(P, 7.6, 0)
    if n != 'S': S.add(f'phase {n} splice crimp', 'tinned', tube(K_, 1.12, .80, 18), saw=False, why='butt splice on the stripped lead'); S.add(f'phase {n} splice filler', 'copper_bare', sweep(cutpath(J_, 6.3, 7.6), .655, 10), saw=False, why='strands of the lead that goes on')
    S.add(f'{"signal" if n == "S" else "phase " + n} splice sleeve', 'heatshrink', sweep(Q_, r + np.interp(u, [0, .05, .16, .24, .5, .76, .84, .95, 1], [.10, .19, .20, .32 + fat, .34 + fat, .32 + fat, .20, .19, .10]), 24) - sweep(over(Q_), np.r_[r + .012, r + np.interp(u, [0, .16, .26, .74, .84, 1], [.012, .012, .16 + fat, .16 + fat, .012, .012]), r + .012], 24), saw=False, why='heat shrink over the splice')
    if n == 'S': S.add('signal cable', 'wire_black', sweep(P, r, 18), saw=False, why='3.5 mm screened signal cable, eight cores')
    else: S.add(f'phase {n} lead', MAT[n], sweep(P, r, 18) - sweep(over(P), .66, 10), saw=False, why='silicone lead, 1.5 mm2, 3 mm across'); S.add(f'phase {n} lead copper', 'copper_bare', sweep(P, .655, 10), saw=False, why='fine strands')
def comb(Ps, s):                                                                              # a frame across the cables: x normal to the row, y along the row, z along the cables; and where each cable is in it
    C = [frame_at(P, x) for P, x in zip(Ps, s)]; c = np.mean([m[:3, 3] for m in C], 0); y = C[0][:3, 3] - C[-1][:3, 3]; y /= np.linalg.norm(y); t = np.mean([m[:3, 2] for m in C], 0); t -= y*(t@y); t /= np.linalg.norm(t); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, t), y, t, c; I = np.linalg.inv(m); return m, [(I@np.r_[q[:3, 3], 1])[:2] for q in C]
def leg():
    """one laced bundle, two by two, from the strain relief close round the collar, under the rear edge of the thigh flange and up inside the neck to the drive.
    It carries its own leads from the grommet on: with the leg, leave out of Sub('leads') what is called 'outside phase ..', 'outside signal ..' and 'outside cable tie ..'"""
    S = Sub('leads_leg'); C = spline([loc(47.2, 0, 3.), loc(49.4, .1, 3.1), loc(52.6, 2.0, 3.5), loc(53.7, 5.9, 4.2), loc(52.2, 10.9, 5.8), (36.2, 38.8, 8.6), (30.6, 45.2, 11.), (24.8, 51.6, 11.3), (19.6, 58.4, 11.2), (17.6, 64., 11.2), (16.6, 71., 10.8)], 10)
    F = [frame_at(C, x) for x in np.arange(0, length(C), 1.1)]; n4 = len(F); w = np.clip(np.arange(n4)/9., 0, 1); w = w*w*(3 - 2*w); wv = np.clip(np.arange(n4)/4.6, 0, 1); wv = wv*wv*(3 - 2*wv); OFF = dict(S=(-1.72, -1.72), C=(-1.53, 1.62), A=(1.53, 1.62), B=(1.56, -1.60)); LAST = dict(B=[(18.3, 79., 9.6), (18.1, 86.5, 9.9), (18., 92., 10.)], A=[(14.3, 79.5, 11.3), (14., 87., 10.2), (14., 92., 10.)], C=[(10.8, 79., 11.2), (10., 87., 10.2), (10., 92., 10.)], S=[(6.5, 74.5, 9.2), (-4.5, 78., 8.8), (-11., 85.5, 9.), (-12., 92., 9.)]); P, solid = {}, []
    for n, to in zip('BACS', OUTX):
        o = outside(TIN[n], to); h = spline([loc(XG, TIN[n], 3.), loc(39., TIN[n], 3.), *o[:4]], 5); h = h[h@loc(1, 0, 0) < 47.7]; e = n4 - (8 if n == 'S' else 1); wh = w; b = [(F[k]@np.array([OFF[n][1]*wv[k], (1 - wh[k])*(-to) + wh[k]*OFF[n][0], 0, 1]))[:3] for k in range(2, e)]; tail_ = spline([b[-2], b[-1], *LAST[n]], 9)[10:]; q = np.vstack([h, b, tail_]); k0 = len(h) - 1
        for _ in range(5): q[k0:-3] += .5*((q[k0 - 1:-4] + q[k0 + 1:-2])/2 - q[k0:-3])
        P[n] = q; r = np.where(q@loc(1, 0, 0) < 47.8, radius(q, RP[n]), RP[n]); r[len(h):] = RP[n]; m = sweep(q, r, 20); solid.append(m)
        if n == 'S': S.add('signal cable', 'wire_black', m, saw=False, why='3.5 mm screened signal cable, eight cores')
        else: S.add(f'phase {n} lead', MAT[n], m - sweep(over(q), .66, 10), saw=False, why='silicone lead, 1.5 mm2, 3 mm across'); S.add(f'phase {n} lead copper', 'copper_bare', sweep(q, .655, 10), saw=False, why='fine strands')
    def hull(m, names='BACS'):                                                                # outline of the bundle in the plane of the frame m (x up, y to the right)
        I = np.linalg.inv(m); cs = []
        for n in names:
            v = np.c_[P[n], np.ones(len(P[n]))]@I.T; k = [i for i in range(len(v) - 1) if v[i, 2]*v[i + 1, 2] <= 0 and np.hypot(*v[i, :2]) < 9]
            if k: a, b = v[k[0]], v[k[0] + 1]; f = a[2]/(a[2] - b[2] + 1e-12); cs.append(circle(RP[n] + .01, *(a + f*(b - a))[:2], n=28))
        return CrossSection.batch_hull(cs)
    kn = join([torus(.42, .2, 0, 8).rotate((70, 0, 20)), torus(.4, .19, 0, 8).rotate((20, 60, 0)).translate((.1, .2, 0)), sweep(spline([(0, 0, 0), (.3, .8, .2), (.2, 1.9, .6)], 4), .17, 6), sweep(spline([(0, 0, 0), (.4, -.6, .1), (.7, -1.6, .4)], 4), .17, 6)]); tot = length(C); lace, knots = [], []
    for x in (6.5, 13.2, 20.4, 27.2, 34.6, 41.5, 47.6):
        x += R.uniform(-.5, .5); m = frame_at(C, x)@at(rx=R.uniform(-4, 4)); h = hull(m)
        for d, t in ((-.55, .27), (.5, .30)): lace.append(moved((h.offset(t, mf.JoinType.Round, 2., 24) - h).extrude(.95).translate((0, 0, d - .47)), m))
        b = h.bounds(); knots.append(moved(kn.rotate((0, 90, R.uniform(-20, 20))), m@at(x=b[0] - .3, y=(b[1] + b[3])/2 + R.uniform(-.6, .6))))
    S.add('bundle lacing', 'lace', join(lace), saw=False, why='waxed cord, a double turn every 7 mm: one tight bundle'); S.add('bundle lacing knots', 'lace', join(knots), saw=False, why='two half hitches each')
    # P-clip with rubber liner under the rear edge of the flange
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (0, .204, .979), (1, 0, 0), (0, .979, -.204), (17.6, 64., 11.2); h = hull(m); li = h.offset(.9, mf.JoinType.Round, 2., 28); so = li.offset(.7, mf.JoinType.Round, 2., 28); y1 = h.bounds()[3]; T = lambda q: moved(q, m)
    tab = rect(2.36, 3.06, 0., 10.2); tab2 = rect(1.64, 2.34, 1.5, 10.2); up_ = lambda q: q.extrude(7.).translate((0, 0, -3.5)); bore = cyl(1.65, -9, 9, n=24).rotate((0, 90, 0)).translate((0, 6.7, 0)); S.add('P-clip liner', 'rubber', T(up_(li - h) ^ box(-20, 20, -20, 20, -4, 4)), saw=False, why='grips the bundle without cutting it')
    S.add('P-clip strap', 'stainless', T(up_((so + tab + tab2) - li) - bore), saw=False, why='holds the bundle to the thigh flange'); down = m@at(x=1.64, y=6.7)@at(ry=-90); S.add('P-clip washer', 'stainless', washer(3., 6.4, .5), [down], saw=False); S.add('P-clip screw M3 x 8', 'stainless', screw(3., 8., 'button'), [down@at(z=.5, rz=25)], saw=False, why='into the flange'); S.add('paint mark on the clip screw', 'paint_mark', box(-.45, .45, 1.55, 3.0, .5, .56, .2), [down@at(rz=60)], saw=False, why='shows a turned screw')
    for n in 'BAC':
        s0 = length(P[n]) - 9.6 - 1.2*'BAC'.index(n); S.add(f'phase {n} label', 'label', tube(cutpath(P[n], s0, s0 + 6.6), 1.61, 1.505, 22), saw=False, why='printed heat-shrink label'); S.add(f'phase {n} label print', 'plastic_black', moved(mark(f'K04 {n}', 1.5, 1.61, .04), frame_at(P[n], s0 + 3.3, (0, 0, -1))), saw=False, why='phase mark')
    s0 = length(P['S']) - 24.; S.add('signal cable label', 'label', tube(cutpath(P['S'], s0, s0 + 11.), 1.87, 1.755, 22), saw=False, why='printed heat-shrink label'); S.add('signal cable label print', 'plastic_black', moved(mark('K04-ENC 8x', 1.7, 1.87, .04), frame_at(P['S'], s0 + 5.5, (0, 0, -1))), saw=False, why='what the cable is')
    a = np.vstack([P[n] for n in 'BACS']); a = a[a[:, 1] < 60]; print('furthest from the knee axis', round(float(np.hypot(a[:, 0], a[:, 1]).max()), 1)); S.save()
def bullet():
    """3.5 mm bullet plug, axis z, cable enters at z 0, contact points to +z"""
    barrel = turn([(1.0, 0), (2.2, 0), (2.3, .1), (2.3, 5.2), (2.1, 5.4), (2.1, 6.2), (2.55, 6.4), (2.55, 7.3), (2.35, 7.5), (1.35, 7.5), (1.35, 6.), (.7, 5.8), (1.0, 5.6)], 32) - cyl(.45, 0, 4, n=12).rotate((0, 90, 0)).translate((.5, 0, 3.2)) - cyl(1.51, -1, 2.8, n=24)
    pin = turn([(0, 5.95), (1.3, 5.95), (1.3, 14.6), (1.15, 15.), (.5, 15.2), (0, 15.2)], 24); q = np.linspace(0, 1, 9); leaf = sweep(np.array([(1.33 + .42*math.sin(PI*t)**.8 if 0 < t < 1 else 1.33, 0, 7.9 + 6.*t) for t in q]), 1, flat=(.72, .1)); return barrel, pin, join([ring(1.3, 1.5, 7.5, 8., n=24), ring(1.3, 1.5, 13.8, 14.3, n=24)] + [leaf.rotate((0, 0, a)) for a in range(0, 360, 45)])
def round_plug():
    """M12-like signal plug, axis z, cable enters at z 0: boot, back nut, body, knurled ring, insert, eight pins"""
    o = {}; boot = turn([(1.78, 0), (2.5, 0), (2.9, 2.), (3.6, 9.), (3.9, 11.), (1.78, 11.)], 32) - join([sector(2.35 + .13*i, 9, a + 90*(i % 2), a + 100 + 90*(i % 2), 1.4 + 1.7*i, 2.3 + 1.7*i) for i in range(5) for a in (0, 180)]); o['bend relief'] = ('rubber', boot)
    o['clamp nut'] = ('al_black', turn([(1.8, 11.), (4.4, 11.), (4.9, 11.5), (4.9, 15.6), (4.6, 16.), (1.8, 16.)], 48) ^ cyl(5.3, 11, 16, n=6)); o['back shell'] = ('al_clear', turn([(1.8, 16.), (4.5, 16.), (4.7, 16.2), (4.7, 22.6), (4.2, 23.), (4.2, 33.), (3.95, 33.3), (3.6, 33.3), (3.6, 23.), (1.8, 21.)], 48) - box(-.5, .5, 3.4, 5., 27., 40.))
    k = turn([(4.25, 23.4), (5.3, 23.4), (5.7, 23.8), (5.7, 30.6), (5.3, 31.), (5.05, 31.2), (5.05, 32.2), (4.25, 32.2)], 72); o['knurled ring'] = ('al_machined', k - join([cyl(.24, 23, 30.61, n=4).translate((5.78, 0, 0)).rotate((0, 0, a)) for a in range(0, 360, 9)]) - ring(5.62, 9, 26.7, 27.7, n=72))
    o['index dot'] = ('paint_mark', cyl(.55, 0, .08, n=16).rotate((0, 90, 0)).translate((4.67, 0, 19.2))); Q = [(2.35*cos(a), 2.35*sin(a)) for a in np.arange(7)*360/7 + 15] + [(0, 0)]; o['insert'] = ('plastic_black', cyl(3.59, 23., 27.6, .2, n=48) - cyl(.7, 26.6, 30, x=0, y=-3.3, n=12) - join([cyl(.42, 22, 29, x=x, y=y, n=12) for x, y in Q]))
    o['pins'] = ('gold', join([turn([(0, 23.5), (.42, 23.5), (.42, 31.2), (.2, 31.8), (0, 31.8)], 12).translate((x, y, 0)) for x, y in Q])); return o
def bench():
    S = Sub('leads_bench'); ZB = -9.
    W = dict(B=[(69.5, 34.5, -1.), (79., 30., -6.4), (83.5, 17., -7.37), (82.5, 1., -7.37), (77., -14., -7.37), (71.5, -27., -7.0), (68.2, -36., -6.5), (66.4, -41.4, -6.44)],
             A=[(68.5, 38.6, -.8), (81., 34.4, -6.2), (88., 20., -7.37), (88.8, 3., -7.37), (85.6, -14., -7.37), (82.4, -30., -7.1), (81.4, -40., -6.5), (81.2, -46., -6.44)],
             C=[(67., 42.4, -.8), (81.5, 40.4, -6.), (92.5, 26., -7.37), (95.4, 8., -7.37), (94.6, -9., -7.37), (95.2, -25., -7.2), (97.2, -35., -6.5), (98.8, -40.6, -6.44)],
             S=[(65., 47., -.6), (81., 48.6, -5.6), (97., 36.5, -7.11), (103.6, 18., -7.11), (107.5, 1.5, -7.0), (113.5, -11.5, -4.9), (119.6, -19.8, -3.06), (123.2, -24.4, -3.0)])
    P = {n: onward(n, w) for n, w in W.items()}; [cable(S, n, P[n]) for n in 'BACS']; print('from the window, mm:', {n: round(length(P[n]) + 27) for n in P}); b, pin, cage = bullet(); T = [frame_at(P[n], length(P[n]) - .001) for n in 'BAC']
    for t, n in zip(T, 'BAC'): t[:3, 3] = P[n][-1] - 2.8*t[:3, 2]
    S.add('bullet plug barrel', 'gold', b, T, saw=False, why='3.5 mm plug to the drive or the test bench'); S.add('bullet plug pin', 'gold', pin, T, saw=False, why='contact'); S.add('bullet plug spring cage', 'gold', cage, T, saw=False, why='eight leaves press on the socket')
    for t, n in zip(T, 'BAC'): S.add(f'phase {n} plug sleeve', 'heatshrink', moved(turn([(1.515, -7.), (1.72, -7.), (1.78, -2.4), (2.5, -.7), (2.5, 6.05), (2.31, 6.05), (2.31, -.05), (1.515, -.05)], 28), t), saw=False, why='insulates the soldered barrel')
    t = frame_at(P['S'], length(P['S']) - .001); t[:3, 3] = P['S'][-1] - 11.*t[:3, 2]
    for k, (mat, m) in round_plug().items(): S.add(f'signal plug {k}', mat, m, [t], saw=False, why='round eight-way plug of the encoder cable')
    for n in 'BAC':
        s0 = length(P[n]) - 24. - 3*'BAC'.index(n); S.add(f'phase {n} label', 'label', tube(cutpath(P[n], s0, s0 + 7.), 1.62, 1.505, 20), saw=False, why='printed heat-shrink label'); S.add(f'phase {n} label print', 'plastic_black', moved(mark(f'K04 {n}', 1.6, 1.62, .03), frame_at(P[n], s0 + 3.5, (0, 0, 1))), saw=False, why='phase mark')
    s0 = 74.; S.add('signal cable label', 'label', tube(cutpath(P['S'], s0, s0 + 11.), 1.87, 1.755, 20), saw=False, why='printed label'); S.add('signal cable label print', 'plastic_black', moved(mark('K04-ENC 8x', 1.7, 1.87, .03), frame_at(P['S'], s0 + 5.5, (0, 0, 1))), saw=False, why='what the cable is')
    cc = np.array([113.5, -36., ZB]); cap = turn([(0, 0), (6.1, 0), (6.4, .3), (6.4, 9.2), (6.1, 9.5), (5.75, 9.5), (5.75, 1.6), (0, 1.6)], 64) - join([cyl(.3, .8, 8.6, n=4).translate((6.5, 0, 0)).rotate((0, 0, a)) for a in range(0, 360, 12)]); S.add('dust cap', 'plastic_black', cap, [at(*cc)], saw=False, why='closes the signal plug when it is not mated')
    t2 = lambda x, y, z: (t@np.array([x, y, z, 1.]))[:3]; ring_ = np.array([t2(4.95*cos(a), 4.95*sin(a), 22.) for a in np.linspace(0, 345, 28)]); S.add('dust cap cord loop', 'rubber', sweep(np.array([t2(5.05*cos(a), 5.05*sin(a), 22.) for a in np.linspace(0, 360, 36, endpoint=False)]), .38, 8, closed=True), saw=False, why='holds the cap to the plug')
    e0 = min((t2(5.4*cos(a), 5.4*sin(a), 22.) for a in range(0, 360, 10)), key=lambda q: q[2] + .15*q[0]); S.add('dust cap cord', 'rubber', sweep((lambda q: np.c_[q[:, :2], np.maximum(q[:, 2], ZB + .42)])(cutpath(spline([e0, e0 + np.array([-2.2, -1., -.6]), e0 + np.array([-5.5, -3.5, -1.6]) if e0[2] > -7 else e0 + np.array([-5., -3., 0]), cc + np.array([-9.5, 5.5, .45]), cc + np.array([-9., -1.5, .45]), cc + np.array([-6.2, -1.2, .9])], 8), 0, 0)), .4, 8), saw=False, why='holds the cap to the plug'); S.add('dust cap cord rivet', 'stainless', cyl(.9, 0, .8, .1, n=20).rotate((0, -90, 0)).translate((-6.3, 0, 1.0)), [at(*cc)], saw=False)
    s1 = length(P['A']) - 62.; f = frame_at(P['A'], s1, (0, 0, 1))@at(rz=-57); S.add('flag label', 'label', (moved(tube(np.array([(0, 0, -5.), (0, 0, 0), (0, 0, 5.)]), 1.6, 1.503, 24), f) + moved(box(-.09, .09, 1.5, 20., -5., 5.), f)), saw=False, why='wrapped round the lead, says which motor this is')
    for z, side in ((1, .085), ): S.add('flag label print', 'plastic_black', moved(join([text(q, sz, .035).translate((0, y, 0)) for q, sz, y in (('KNEE 04', 2.6, 2.2), ('K04-301  A B C', 1.7, -.9), ('MOTOR LEADS', 1.7, -3.3))]).rotate((0, 0, 0)).transform(np.array([[0, 0, 1., side], [1., 0, 0, 11.2], [0, 1., 0, 0]])), f), saw=False, why='printed')
    low = sorted((round(float((np.asarray(q)[:3, :3]@m.to_mesh().vert_properties[:, :3].T + np.asarray(q)[:3, 3:])[2].min()), 2), n) for n, _, m, TT, _, _ in S.P for q in TT)[:6]; print('lowest points, bench at', ZB, low); S.save()
if __name__ == '__main__':
    for f in (sys.argv[1:] or ['inside', 'leg', 'bench']): globals()[f]()
