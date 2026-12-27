"""Subsystem `housing`: the body the leg bolts to.  One turned and milled 7075 part (bulkhead ring, 14 ears, 14 forward webs), its lock ring, seals, marks and the strain gauges on ring 2.
Built from the numbers of cad/actuator.py v3.2 (bores, seats, faces unchanged).  Pockets are cut as a ball-nose mill cuts them: flat plan, true floor radius, broken top edge, then bent round the axis."""
from kit import *
import layout as L
def ev(m): m.num_tri(); return m                                                                                                                                 # evaluate at once: long lazy trees run out of memory
def join(l): return ev(Manifold.batch_boolean([ev(m) for m in l], mf.OpType.Add))
S = Sub('housing'); RNG = np.random.default_rng(1404); N = 252
P14 = 360/14; EAR = [P14*(i + .5) for i in range(14)]; GAPS = [P14*i for i in range(14)]; ZT = L.THIGH_BOLTS['z']; CH = P14                                  # CH: channel of the gauge cable
R0 = 40.; WALL = 39.417; ZERO = 90.                                                                                                                              # ZERO: the red line of the output flange stands at +y
def u(a, r=R0): return math.radians(a)*r
# ---------------------------------------------------------------- milling: convex plan (u, z) -> cutter solid in flat coordinates, h = radius - 40
def hullz(layers): return Manifold.hull_points(np.vstack([np.c_[np.vstack(c.to_polygons()), np.full(sum(len(p) for p in c.to_polygons()), h)] for c, h in layers]))
def rr(x0, x1, y0, y1, r): return rect(x0 + r, x1 - r, y0 + r, y1 - r).offset(r, mf.JoinType.Round, 2., 36)
def off(c, d): return c.offset(d, mf.JoinType.Round, 2., 28) if abs(d) > 1e-6 else c
def pocket(plan, floor, top, R=1.5, ch=.25, k=9):
    """material a ball-nose mill takes out: plan at the top edge, floor radius `floor`, corner radius R, edge at radius `top` broken by ch"""
    A = np.linspace(0, 90, k); lay = [(off(plan, -R*(1 - sin(a))), floor - R0 + R*(1 - cos(a))) for a in A]
    m = hullz(lay + [(plan, max(top - R0 + 1., lay[-1][1] + .5))]); return m + hullz([(off(plan, -.02), top - R0 - ch), (off(plan, ch), top - R0), (off(plan, ch + .6), top - R0 + .6)])
def pad(plan, foot, top, R=1., ch=.25, k=6):
    """raised pad: fillet of radius R at the foot, broken top edge"""
    h = top - foot; R = min(R, h - ch*.5); A = np.linspace(0, 90, k); lay = [(off(plan, R*(1 - sin(a))), foot - R0 + R*(1 - cos(a))) for a in A]; o = [hullz([(lay[0][0], foot - R0 - .3), (lay[0][0], foot - R0 + .001)])]
    o += [hullz([a, b]) for a, b in zip(lay, lay[1:])] + [hullz([(plan, foot - R0 + R - .001), (plan, max(top - R0 - ch, foot - R0 + R)), (off(plan, -ch), top - R0)])]; return join(o)
def bent(m, a=0., fine=1.2):
    m = ev(ev(m).refine_to_length(fine)) if fine else ev(m)
    def f(v): v = np.asarray(v); t = v[:, 0]/R0 + math.radians(a); q = R0 + v[:, 2]; return np.c_[q*np.cos(t), q*np.sin(t), v[:, 1]]
    return ev(m.warp_batch(f))
def rad(profile, a, z, n=36): return turn(profile, n).rotate((0, 90, 0)).rotate((0, 0, a)).translate((0, 0, z))                                     # revolve [(r, distance from the axis)] placed radially
def arc(cx, cz, R, a0, a1, k=6): return [(cx + R*cos(a), cz + R*sin(a)) for a in np.linspace(a0, a1, k)]
# ---------------------------------------------------------------- 1 the turned blank
fins = []; Z0, PF, NF = 7.4, 1.95, 7
for i in range(NF):
    z = Z0 + i*PF; fins += [(WALL, z - .55), (WALL + .13, z - .47), (WALL + .22, z - .38), (39.86, z - .36), (39.95, z - .27), (39.95, z + .27), (39.86, z + .36), (WALL + .22, z + .38), (WALL + .13, z + .47), (WALL, z + .55)]
WEB = 39.1; NECK = 37.5
outer = [(WALL - .25, 0), (WALL, .25)] + fins + [(WALL, 22.6)] + arc(WALL + .6, 22.6, .6, 180, 100, 5)[1:] + [(R0 - .25, 23.21), (R0, 23.46), (R0, 31.05), (R0 - .25, 31.3), (WEB, 31.3), (WEB, 44.3), (R0 - .12, 45.08), (R0, 45.3),
         (R0, 46.75), (R0 - .18, 46.9), (R0 - .18, 47.05), (R0, 47.2), (R0, 56.22 - .3), (R0 - .3, 56.22)]
inner = [(39.25, 56.22), (39., 55.97), (39., 54.2), (38., 54.2), (38., 46.55), (37.8, 46.2), (36.55, 46.2), (36.3, 45.95), (36.3, 28.5)] + arc(35.8, 28.5, .5, 0, -90, 4)[1:] + [(34.457, 28.), (34.457, 29.8), (34.257, 30.), (32.875, 30.), (32.875, 25.), (37.717, 25.)] + arc(37.717, 24.5, .5, 90, 0, 4)[1:] + \
        [(38.217, 22.185), (37.317, 22.185), (37.217, 22.085), (37.217, 21.085), (37.317, 20.985), (38.217, 20.985), (38.217, 1.3), (38.317, 1.2), (38.617, 1.2), (38.617, .76), (39.0, .72), (39.0, .32), (38.617, .28), (38.717, 0)]
B = turn(outer + inner, N)
B.num_tri()
ped = join([sector(33.36, 34.6, a - 6.6, a + 6.6, 29.5, 30.3, .1) + sector(34.2, 36.6, a - 6.6, a + 6.6, 27.9, 31.3, .2) for a in EAR + [8*P14]])                          # inside of each ear and behind the earth screw: metal round the thread, clear of ring 2
stops = join([box(38.217 - .70, 38.4, -1.5, 1.5, 19.785, 21.2, 0, .12).rotate((0, 0, a)) for a in L.STATOR['stop_teeth']]); B = ev(B + ped) + stops
# ---------------------------------------------------------------- 2 the milling between the ears, webs left standing in line with every ear
ue, uw, up = 4.6, 1.15, u(P14)/2; W1 = up - ue; W2 = up - uw
p1 = pocket(rr(-W1, W1, 25.75, 45.2, 2.1), NECK, R0, 1.5, .25)
p2 = pocket(rr(-W2, W2, 31.3, 45.2, 2.1), NECK, WEB, 1.5, .2)
RC = 1.1; A_ = np.linspace(0, 90, 9); cz = 31.3 - RC                                                                                                             # front corners of the ears: radius 1.1, the foot fillet runs round them
co = turn([(0, -4)] + [(RC + 1.5*(1 - sin(a)), NECK + .002 - R0 + 1.5*(1 - cos(a))) for a in A_] + [(RC, -.25), (RC - .25, 0), (RC - .25, .8), (0, .8)], 48)
corner = lambda s: (box(0, 2.62, 0, 2.62, NECK + .002 - R0, .7) - co).rotate((0, 0, 0 if s > 0 else 90)).translate((s*(ue - RC), cz, 0))
mill = (p1 + p2) ^ hullz([(rect(-up, up, 20, 44.05), -5), (rect(-up, up, 20, 45.4), 1.5)])
B = B - join([bent(mill, a) for a in GAPS])
B = ev(B) - join([bent(corner(q), a) for a in EAR for q in (-1, 1)])
B.num_tri()
# ---------------------------------------------------------------- 3 rear rim: six pads for the cover screws, flats for plate, sensor window and channel, all left or cut in one setting
CP = [60.*i for i in range(6)]
clearfin = lambda w, z0, z1: hullz([(off(rr(-w, w, z0, z1, 1.6), .55*(1 - math.sqrt(1 - q*q))), -.6 + .55*q) for q in (0, .3, .55, .75, .9)] + [(off(rr(-w, w, z0, z1, 1.6), .45), .2)])
B = B - bent(clearfin(4.6, 5.2, 21.9), CH)                                                                                                                       # channel floor
B.num_tri()
B = B + (join([bent(pad(rr(-3.6, 3.6, -3, 4.3, 1.5), WALL, R0, .55, .22), a) for a in CP]) ^ ring(38.8, 41, 0, 30, n=N))
B.num_tri()
B = B + join([bent(pad(rr(q*2.05 - .35, q*2.05 + .35, 5.9, 23.4, .3), WALL, 39.88, .3, .1), CH) for q in (-1, 1)]) - bent(pocket(rr(-1.6, 1.6, 20.5, 27.5, .7), WALL, R0, .5, .2), CH)      # rails; the cable crosses the shoulder in a notch
B.num_tri()
DP = 214.; B = B - bent(clearfin(12.2, 6.6, 21.4), DP)
B = B - join([ext(rect(39.65, 41.5, -7, 7), 47.9, 52.7).rotate((0, 0, a)) for a in (88., 268.)])                                                               # two spanner flats, 79.3 across
B.num_tri()
# ---------------------------------------------------------------- 4 drilling
B = B - join([rad([(0, 33.), (1.82, 33.35), (1.82, 37.), (2., 37.), (2., 39.72), (2.28, 40.), (2.28, 41), (0, 41)], a, ZT, 40) for a in EAR])
B.num_tri()
B = B - join([rad([(0, 38.), (1., 38.), (1., 38.85), (1.93, 40.), (1.93, 43), (0, 43)], a, 1.95, 32) for a in CP])
B.num_tri()
WN = rr(-4.5, 4.5, 1.7, 4.3, .8); B = B - bent(hullz([(WN, -4), (WN, 1)]) + hullz([(WN, WALL - R0 - .25), (off(WN, .5), WALL - R0 + .25)]), CH)
B = B - rad([(0, 35), (1.1, 35), (1.1, 41), (0, 41)], CH, L.HOUSING['sensor_exit_z'], 28) - bent(hullz([(rr(-1.3, 1.3, 5.7, 6.5, .35), -3), (rr(-1.3, 1.3, 5.7, 6.5, .35), 1)]), CH)
B.num_tri()
VA, VZ = 7*P14, 38.2                                                                                                                                              # vent: raised boss in one pocket, behind it the space round ring 2
B = B + bent(pad(circle(3.2, 0, VZ, 40), NECK, 38.9, .9, .2), VA) - rad([(0, 35.), (.8, 35), (.8, 37.7), (2., 37.7), (2., 38.7), (2.2, 38.95), (2.2, 40), (0, 40)], VA, VZ, 32)
B.num_tri()
EA, EZ = 8*P14, 28.8; B = B - rad([(0, 33.2), (1.27, 33.6), (1.27, 37.3), (1.5, 37.7), (0, 37.7)], EA, EZ, 28)                                                   # earth screw
RV = [DP - math.degrees(10.3/R0), DP + math.degrees(10.3/R0)]; B = B - join([rad([(0, 38.5), (.55, 38.5), (.55, 41), (0, 41)], a, 14., 16) for a in RV])
# ---------------------------------------------------------------- 5 thread of the lock ring, true helix 0.75 both sides
def thr(R, depth, z0, z1, p, inner, back, n=240):
    """threaded ring: inner=False external thread (crest R), inner=True internal thread (root R); back = radius of the plain side"""
    zs = np.linspace(z0, z1, int((z1 - z0)/p*8) + 1); V, T = [], []; m = len(zs)
    for i in range(n):
        a = 360*i/n; f = np.abs(((zs - p*i/n)/p) % 1. - .5)*2.; f = np.clip((f - .12)/.76, 0, 1); e = np.minimum(1, np.minimum(zs - z0, z1 - zs)/(.6*depth))
        r = np.minimum(R - depth*f, R - depth*(1 - e)) if not inner else np.maximum(R - depth*(1 - f), R - depth*e)
        for q, z in zip(r, zs): V.append((q*cos(a), q*sin(a), z))
        V += [(back*cos(a), back*sin(a), z0), (back*cos(a), back*sin(a), z1)]
    k = m + 2
    for i in range(n):
        A, C = i*k, ((i + 1) % n)*k
        for j in range(m - 1): T += [(A + j, C + j, C + j + 1), (A + j, C + j + 1, A + j + 1)]
        T += [(A + m, C + m + 1, C + m), (A + m, A + m + 1, C + m + 1), (A + m - 1, C + m - 1, C + m + 1), (A + m - 1, C + m + 1, A + m + 1), (A, C + m, C), (A, A + m, C + m)]
    s = mesh(V, T); assert s.status() == mf.Error.NoError, s.status(); return s if s.volume() > 0 else mesh(V, [t[::-1] for t in T])
TD = .42; B = B + thr(38.995, TD, 54.35, 55.95, .75, True, 39.3)
lk = turn([(35.2, 54.22), (38.4, 54.22), (38.4, 56.22), (35.4, 56.22), (35.2, 56.02)], N) + thr(38.95, TD, 54.22, 56.2, .75, False, 38.2).rotate((0, 0, 180))                                              # half a turn = half a pitch: its crests stand in the housing's grooves
PIN = [60.*i + 11. for i in range(6)]; GS = [41., 221.]; RP = 36.79
lk = lk - join([turn([(0, 54.67), (.9, 54.9), (.9, 56.0), (1.12, 56.22), (1.12, 57), (0, 57)], 24).translate((RP*cos(a), RP*sin(a), 0)) for a in PIN]) - join([(cyl(1.02, 54, 57, n=24) + turn([(0, 55.92), (1.02, 55.92), (1.27, 56.22), (1.27, 57), (0, 57)], 24)).translate((RP*cos(a), RP*sin(a), 0)) for a in GS])
# ---------------------------------------------------------------- 6 engraving 0.12 deep, most of it filled with white paint
eng, fill = [], []; ED = .12
def mark(c, a, z, r, white=True, dep=ED, fine=0):                                                                                                                # letters are narrow enough to stay flat, long shapes are refined
    c = c.simplify(.004); eng.append(bent(c.extrude(dep + .3).translate((0, z, r - dep - R0)), a, fine))
    if white: fill.append(bent(c.offset(-.012, mf.JoinType.Miter, 2.).extrude(dep - .035).translate((0, z, r - dep - R0)), a, fine))
def T2(s, size): return text(s, size, 1.).project()
def line(x0, x1, y0, y1): return rect(x0, x1, y0, y1)
def arrow(w, h=.45): return poly([(-w/2, -h/2), (w/2 - 1.6, -h/2), (w/2 - 1.6, -1.05), (w/2, 0), (w/2 - 1.6, 1.05), (w/2 - 1.6, h/2), (-w/2, h/2)])
CAP = 1/.729                                                                                                                                                     # font size for a capital 1 mm high
for a in (-67.5, 118.): mark(T2('KNEE 04', 2.5*CAP), a, 51.4, R0); mark(T2('22.67:1   140 N·m CALC.', 1.15*CAP), a, 48.6, R0)
for a in (206., 5.): mark(T2('SN K04-0001', 1.5*CAP), a, 51.2, R0); mark(T2('K04-101 REV C  7075', 1.0*CAP), a, 48.8, R0)
for a in (-32., 151., 243.): mark(arrow(9.), a, 50.4, R0, fine=1.5); mark(T2('+', 2.6), a - 9.2, 50.4, R0)
def stamp(): return circle(1.75, n=40) - circle(1.5, n=40) + T2('QC', 1.05*CAP).translate((0, .25)) + line(-.8, .8, -.95, -.75)
for a in (178., 32.): mark(stamp(), a, 50.4, R0)
tick = {5: .8, 10: 1.25, 30: 1.9}
for q in range(0, 360, 5):
    h = tick[30] if q % 30 == 0 else tick[10] if q % 10 == 0 else tick[5]; mark(line(-.09, .09, 55.8 - h, 55.8), q, 0, R0)
mark(poly([(-.75, 52.9), (.75, 52.9), (0, 53.75)]), ZERO, 0, R0)
for q in range(0, 360, 30): mark(T2(str(q), .85*CAP), ZERO + q + 2.3 + .35*len(str(q)), 54.1, R0)                                                                  # degrees from the zero mark
mark(line(-.12, .12, .1, 1.1) + line(-.9, .9, -.1, .12) + line(-.6, .6, -.55, -.33) + line(-.3, .3, -1., -.78), EA + 13.5, 51.0, R0)                             # earth sign
mark(T2('U V W', 1.*CAP), CH + 11.8, 3.0, WALL); mark(T2('SIG', 1.*CAP), CH - 10.6, 3.0, WALL)
for i, a in enumerate(EAR): mark(T2(str(i + 1), .9*CAP), a, 24.55, R0)                                                                                           # ears numbered in tightening order
B = ev(B - join(eng)); print('housing', B.num_tri(), round(time.time() - S.t0, 1), flush=True); S.add('housing', 'al_black', B, why='carries stator, ring gears and output bearing; the thigh bolts to its 14 ears')
S.add('paint in the engraving', 'silk', join(fill), why='legible marks')
lm2 = [T2(c, 1.45*CAP).simplify(.004).rotate(-90).translate((RP, 0)).rotate(a0 - j*2.55 + (.5 if c == '.' else 0)) for s, a0 in (('M78x0.75', 159.), ('LOCK', 294.), ('K04-104', 62.)) for j, c in enumerate(s)]
lm2 += [poly([((RP + dr)*cos(q), (RP + dr)*sin(q)) for q, dr in [(276 - t, .16) for t in np.linspace(0, 14, 9)] + [(262, .75), (259, 0), (262, -.75)] + [(262 + t, -.16) for t in np.linspace(0, 14, 9)]])]; lm2 = [m.rotate(180) for m in lm2]
S.add('lock ring M78x0.75', 'al_machined', ev(lk) - join([m.extrude(1).translate((0, 0, 56.12)) for m in lm2]), why='clamps the outer ring of the output bearing')
S.add('ink in the lock ring marks', 'plastic_black', join([m.offset(-.012, mf.JoinType.Miter, 2.).extrude(.07).translate((0, 0, 56.12)) for m in lm2]), why='thread size, part number, tightening direction')
# ---------------------------------------------------------------- 7 small parts
S.add('thread insert M3x4, thigh screws', 'stainless', helix(1.655, .145, .5, 7.2, -3.8, n=6, k=18), outward(14, 37., ZT, angles=EAR), why='steel thread in the aluminium ear')
S.add('O-ring of the cover', 'fkm', torus(38.795, .205, .52, 12), why='seals the rear cover against the housing')
gs = turn([(0, 0), (.6, 0), (.96, .3), (.96, 1.25), (.8, 1.38), (0, 1.38)], 24) - cyl(.5, .6, 2, n=6)
S.add('grub screw M2 of the lock ring', 'steel_black', gs, [at(RP*cos(a), RP*sin(a), 54.72, rz=RNG.uniform(0, 60)) for a in GS], why='stops the lock ring from turning back')
S.add('nylon pellet under the grub screw', 'plastic_white', cyl(.95, 54.2, 54.72, .1, n=20), [at(RP*cos(a), RP*sin(a)) for a in GS], why='presses on the bearing ring without marking it')
wp = []
for a in (72., 251.):
    m = ext(poly([(38.0, -.55), (38.9, -.6), (39.65, -.5), (39.68, .45), (38.8, .62), (37.9, .5), (37.5, .1)]), 56.215, 56.275).rotate((0, 0, a)); wp.append(m + bent(hullz([(rr(-.5, .45, 54.6, 55.95, .25), -.005), (rr(-.45, .4, 54.65, 55.9, .2), .06)]), a - .1))
S.add('witness paint, lock ring to housing', 'paint_mark', join(wp), why='shows at a glance if the lock ring has turned')
pl = rr(-11.6, 11.6, 7.2, 20.8, 1.2) - circle(.62, -10.3, 14.) - circle(.62, 10.3, 14.)
S.add('data plate', 'label', bent(ext(pl, WALL - R0, WALL - R0 + .22), DP), why='type, ratio, voltage, serial number')
tx = [T2('KNEE ACTUATOR 04', 1.25*CAP).translate((0, 18.9)), *[line(-9.2 + i, -8.2 + i, 17.55, 17.67) for i in range(18)]] + [T2(s, .92*CAP).translate((0, 16.4 - 1.72*i)) for i, s in enumerate(('140 N·m CALC.  22.67:1', '48 V   0.997 kg', 'GREASE NLGI 1   8 g', 'SN K04-0001', 'HOT WHEN RUNNING'))]
S.add('print on the data plate', 'plastic_black', bent(sum(tx, CrossSection()).simplify(.004).extrude(.03).translate((0, 0, WALL - R0 + .215)), DP, 0), why='what the plate says')
S.add('drive rivet of the data plate', 'al_machined', turn([(0, -.85), (.4, -.85), (.55, -.6), (.55, 0), (1.05, 0), (1.05, .12), (.8, .36), (.4, .48), (0, .5)], 24), outward(2, WALL + .22, 14., angles=RV), why='holds the data plate')
S.add('earth screw M2.5', 'stainless', screw(2.5, 4.2, 'low'), [at(rz=EA)@at(x=NECK + .85, z=EZ, ry=90)@at(rz=22)], why='bonds the housing to the leg')
S.add('toothed washer, earth screw', 'spring_steel', ring(1.36, 2.35, 0, .3, .05, 40) - join([box(1.9, 3, -.16, .16, -1, 1).rotate((0, 0, i*36)) for i in range(10)]), [at(rz=EA)@at(x=NECK + .05, z=EZ, ry=90)], why='bites through the anodising')
S.add('earth tag, blade 2.8', 'tinned', ext(circle(2.5) + rect(-8.2, 0, -1.4, 1.4, .5) - circle(1.32) - circle(.65, -6.7, 0), 0, .5, .06), [at(rz=EA)@at(x=NECK + .35, z=EZ, ry=90)], why='blade for the bonding lead')
S.add('vent disc, sintered bronze', 'bronze', join([cyl(1.99, 37.7, 38.62, .1, n=32)] + [Manifold.sphere(.17, 6).translate((r*cos(a), r*sin(a), 38.58)) for r, a in zip(1.75*np.sqrt(RNG.random(90)), RNG.uniform(0, 360, 90))]).rotate((0, 90, 0)), [at(rz=VA, z=VZ)], why='lets the housing breathe, keeps dust out')
def bead(R, z, r, s, n=180):
    k = .65 + .7*np.convolve(np.tile(RNG.random(n), 3), np.ones(7)/7, 'same')[n:2*n]; V, T = [], []
    for i in range(n): a = 2*PI*i/n; q = r*k[i]; V += [((R - x)*math.cos(a), (R - x)*math.sin(a), z + s*y) for x, y in ((-.02, -.02), (q, -.02), (q*.45, q*.45), (-.02, q))]
    for i in range(n):
        for j in range(4): a, b, c, d = 4*i + j, 4*i + (j + 1) % 4, 4*((i + 1) % n) + (j + 1) % 4, 4*((i + 1) % n) + j; T += [(a, b, c), (a, c, d)]
    m = mesh(V, T); return m if m.volume() > 0 else mesh(V, [t[::-1] for t in T])
S.add('retaining compound, stator rear edge', 'epoxy', bead(38.217, 6.885, .5, -1), why='squeezed out when the stator was shrunk in')
# ---------------------------------------------------------------- 8 strain gauges on the neck of ring 2, wires to the exit
GA = [11.25 + 90*i for i in range(4)]; RG = 32.87; GP = polar(4, angles=GA)
S.add('strain gauge', 'kapton', bent(ext(rr(-1.95, 1.95, 30.5, 33.5, .3), RG - R0, RG - R0 + .06), 0., .6), GP, why='torque from the twist of ring 2')
gr = sum([rect(-1., 1., 31.05 + i*.24, 31.15 + i*.24) + rect(*((-1., -.88) if i % 2 else (.88, 1.)), 31.05 + i*.24, 31.15 + min(i + 1, 7)*.24) for i in range(8)], CrossSection())
S.add('gauge grid', 'copper_bare', bent(ext(gr, 0, .03).translate((-.35, 0, RG - R0 + .058)), 0., .6), GP, why='the foil that stretches')
S.add('terminal pad of the gauge', 'fr4', bent(ext(rr(2.6, 4.8, 31.0, 33.2, .2), RG - R0, RG - R0 + .2), 0., .6), GP, why='solder point between gauge and wire')
QT = math.degrees(3.7/R0)
S.add('solder on the terminals', 'solder', join([Manifold.sphere(.34, 14).translate((RG + .2, 0, 0)).rotate((0, 0, QT)).translate((0, 0, z)) for z in (31.45, 32.1, 32.75)]), GP, why='joins hair wire and gauge')
S.add('jumper, gauge to terminal', 'copper_bare', join([sweep([((RG + h)*cos(q), (RG + h)*sin(q), z) for q, h in ((1.0, .1), (2.0, .4), (3.2, .55), (4.6, .45), (QT, .3))], .05, 6) for z in (31.45, 32.75)]), GP, why='strain relief between gauge and terminal')
ZH = L.HOUSING['sensor_exit_z']; wires = {'wire_red': [], 'wire_black': [], 'wire_white': []}
for g, ga in enumerate(GA):                                                                                                                                       # three hair wires each, laid round the ring to the exit
    for w, col in enumerate(wires):
        q0 = ga + QT; d_ = (CH - q0 + 180) % 360 - 180; n = max(8, int(abs(d_)/3)); f = np.linspace(0, 1, n); A = q0 + d_*f
        r_ = 34.45 + .33*g + .06*np.sin(f*13 + 2*w + g); zz = 31.6 + .62*w + .10*np.sin(f*9 + g + w) + .04*g; e = g*3 + w; tx_ = -1.54 + .28*e; x, y = .5*math.cos(e*2.4)*math.sqrt(e/12), .5*math.sin(e*2.4)*math.sqrt(e/12)
        P = [((RG + .35)*cos(q0), (RG + .35)*sin(q0), 31.45 + .65*w)] + [(r_[i]*cos(A[i]), r_[i]*sin(A[i]), zz[i]) for i in range(1, n - 1)] + [(q*cos(CH) - x_*sin(CH), q*sin(CH) + x_*cos(CH), z_) for q, x_, z_ in ((36.2, x, ZH + y), (38.2, x, ZH + y), (38.95, x + .2*tx_, ZH - .45 + .6*y), (38.75, .7*tx_, 32.1), (37.95, tx_, 31.45), (37.78, tx_, 31.0), (37.78, tx_, 30.6))]
        wires[col].append(sweep(spline(P, 4), .12, 6))
for c, m in wires.items(): S.add(f'gauge wire {c[5:]}', c, join(m), why='gauge signal to the exit beside the ears')
S.add('lacing tie of the gauge wires', 'lace', join([sweep([((34.95 + .8*math.cos(t))*cos(a), (34.95 + .8*math.cos(t))*sin(a), 32.35 + .98*math.sin(t)) for t in np.linspace(0, 2*PI, 20, endpoint=False)], .12, 6, closed=True) for a in (62., 87., 126., 158., 331., 356., 302.)]), why='keeps the wires off ring 2')
S.add('coating over the gauge', 'grease', bent(pad(rr(-1.7, 1.7, 30.8, 33.3, .8), RG + .1, RG + .4, .2, .1), 0., .8), GP, why='keeps grease and damp off the gauge')
S.add('grommet of the gauge cable', 'rubber', turn([(.68, 36.0), (1.6, 36.0), (1.6, 36.25), (1.1, 36.3), (1.1, 37.52), (1.75, 37.55), (1.7, 37.95), (1.3, 38.2), (.68, 38.2)], 28).rotate((0, 90, 0)), [at(rz=CH, z=ZH)], why='no sharp edge on the wires')
def ribbon(path, w, t, x0=0., lift=0.):
    e = np.array([-sin(CH), cos(CH), 0.]); n = np.array([cos(CH), sin(CH), 0]); Q = np.asarray(path); d = np.gradient(Q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.c_[-d[:, 1], d[:, 0]]; Q = Q + m*lift*np.sign(m[0, 0]); V = [p[0]*n + np.array([0, 0, p[1]]) + (x0 + s*w/2)*e for q in (Q + m*t/2, Q - m*t/2) for p in q for s in (-1, 1)]; K = len(Q); T = []; I = lambda k, i, s: 2*K*k + 2*i + s
    for i in range(K - 1): T += [t_ for a, b, c, d_ in ((I(0, i, 0), I(0, i, 1), I(0, i+1, 1), I(0, i+1, 0)), (I(1, i, 1), I(1, i, 0), I(1, i+1, 0), I(1, i+1, 1)), (I(0, i, 1), I(1, i, 1), I(1, i+1, 1), I(0, i+1, 1)), (I(1, i, 0), I(0, i, 0), I(0, i+1, 0), I(1, i+1, 0))) for t_ in ((a, b, c), (a, c, d_))]
    for i, f in ((0, 1), (K - 1, -1)): q = (I(0, i, 1), I(0, i, 0), I(1, i, 0), I(1, i, 1))[::f]; T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    m_ = mesh(V, T); assert m_.status() == mf.Error.NoError, m_.status(); return m_ if m_.volume() > 0 else mesh(V, [t_[::-1] for t_ in T])
FZ = bend([(r, 0, z) for r, z in [(37.60, 30.4), (37.60, 27.9), (38.6, 26.5), (39.53, 25.0), (39.53, 22.), (39.53, 14.), (39.53, 6.9), (39.2, 6.12), (38.4, 6.08), (37.8, 6.), (37.6, 5.5), (37.55, 4.6)]], .8, .5)[:, [0, 2]]
tail = bent(ext(rr(-1.85, 1.85, 30.0, 31.6, .3) + poly([(-1.85, 30.3), (-1.15, 29.2), (1.15, 29.2), (1.85, 30.3)]), 37.535 - R0, 37.665 - R0), CH)
S.add('flat cable of the gauges', 'kapton', ribbon(FZ, 2.3, .13) + tail, why='gauge signals to the sensor board')
S.add('conductors of the flat cable', 'copper_bare', join([ribbon(FZ, .16, .02, x0=-.9 + .3*i, lift=.075) for i in range(7)]), why='seven printed tracks')
S.add('solder pads of the flat cable', 'solder', join([Manifold.sphere(1., 12).scale((.13, .125, .34)).translate((37.70, -1.54 + .28*e, 30.72)).rotate((0, 0, CH)) for e in range(12)]), why='hair wires soldered to the flat cable')
S.add('tape over the flat cable', 'kapton', join([bent(ext(rr(-1.62, 1.62, z, z + 3.2, .1), 39.60 - R0, 39.66 - R0), CH) for z in (9.6, 17.9)]), why='holds the flat cable down in its channel')
# ---------------------------------------------------------------- 9 labels on the pocket floors
def datamatrix(cw, n=12):
    """ECC 200 symbol n x n (12: 5 data + 7 check codewords) -> dark modules"""
    ex, lg, v = [0]*512, [0]*256, 1
    for i in range(255): ex[i] = ex[i + 255] = v; lg[v] = i; v = v << 1 if v < 128 else (v << 1) ^ 0x12D
    mul = lambda a, b: 0 if not a or not b else ex[lg[a] + lg[b]]; k = {10: 5, 12: 7}[n]; gen = [1]
    for i in range(1, k + 1): gen = [x ^ mul(y, ex[i]) for x, y in zip(gen + [0], [0] + gen)]
    rem = list(cw) + [0]*k
    for i in range(len(cw)):
        f = rem[i]
        for j, q in enumerate(gen): rem[i + j] ^= mul(q, f)
    W = list(cw) + rem[-k:]; m = n - 2; A = np.zeros((m, m), int); D = np.zeros((m, m), int)
    def mod(r, c, ch, bit):
        if r < 0: r += m; c += 4 - (m + 4) % 8
        if c < 0: c += m; r += 4 - (m + 4) % 8
        A[r, c] = 1; D[r, c] = (W[ch] >> (8 - bit)) & 1
    ch, r, c = 0, 4, 0; ut = ((-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0))
    def ut_(r, c, ch): [mod(r + a, c + b, ch, i + 1) for i, (a, b) in enumerate(ut)]
    C1 = ((-1, 0), (-1, 1), (-1, 2), (0, -2), (0, -1), (1, -1), (2, -1), (3, -1)); C2 = ((-3, 0), (-2, 0), (-1, 0), (0, -4), (0, -3), (0, -2), (0, -1), (1, -1))
    cor = lambda C, ch: [mod(a % m, b % m, ch, i + 1) for i, (a, b) in enumerate(C)]
    while r < m or c < m:
        if r == m and c == 0: cor(C1, ch); ch += 1
        if r == m - 2 and c == 0 and m % 4: cor(C2, ch); ch += 1
        while True:
            if r < m and c >= 0 and not A[r, c]: ut_(r, c, ch); ch += 1
            r -= 2; c += 2
            if not (r >= 0 and c < m): break
        r += 1; c += 3
        while True:
            if r >= 0 and c < m and not A[r, c]: ut_(r, c, ch); ch += 1
            r += 2; c -= 2
            if not (r < m and c >= 0): break
        r += 3; c += 1
    if not A[m - 1, m - 1]: D[m - 1, m - 1] = D[m - 2, m - 2] = 1
    assert ch == len(W), (ch, len(W)); G = np.zeros((n, n), int); G[1:-1, 1:-1] = D; G[:, 0] = 1; G[-1, :] = 1; G[0, ::2] = 1; G[1::2, -1] = 1; return G
G = datamatrix([ord('K') + 1, 130 + 4, ord('-') + 1, 130 + 0, 130 + 1]); q = .36; F0 = NECK - R0 + .012                                                     # K04-0001
sq = sum([rect(j*q - 2.16 + .012, (j + 1)*q - 2.16 - .012, 41.9 - (i + 1)*q, 41.9 - i*q - .0) for i in range(12) for j in range(12) if G[i, j]], CrossSection()).simplify(.002)
LB = bent(ext(rr(-3.0, 3.0, 34.9, 42.5, .5), F0, F0 + .06), 0.); lbp = [0., 12*P14]
S.add('serial label with matrix code', 'label', LB, [at(rz=a) for a in lbp], why='serial number for a scanner')
S.add('print of the serial label', 'plastic_black', bent((sq + T2('K04-0001', .72*CAP).simplify(.004).translate((0, 36.1))).extrude(.025).translate((0, 0, F0 + .055)), 0., 0), [at(rz=a) for a in lbp], why='serial number for a scanner')
TL = bent(ext(rr(-6.2, 6.2, 36.3, 41.7, .5), F0, F0 + .06), 0.); tlp = [2*P14, 9*P14]; dots = [(-4.6, 82), (-1.55, 93), (1.5, 104), (4.55, 116)]
S.add('temperature strip', 'plastic_white', TL, [at(rz=a) for a in tlp], why='dots turn black for good above their temperature')
S.add('print of the temperature strip', 'plastic_black', bent((sum([(circle(1.12, x, 39.7, 28) - circle(1.0, x, 39.7, 28)) + T2(str(t), .85*CAP).simplify(.004).translate((x, 37.35)) for x, t in dots], CrossSection()) + T2('°C', .7*CAP).simplify(.004).translate((5.3, 41.2))).extrude(.025).translate((0, 0, F0 + .055)), 0., 0), [at(rz=a) for a in tlp], why='degrees')
S.add('dots of the temperature strip', 'paint_mark', bent(sum([circle(.94, x, 39.7, 24) for x, t in dots], CrossSection()).extrude(.02).translate((0, 0, F0 + .055)), 0., 0), [at(rz=a) for a in tlp], why='heat indicator, unused')
S.save()
