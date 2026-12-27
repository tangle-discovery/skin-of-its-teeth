"""stage2: second planetary stage.  Sun 2, five planets on needles, ring gear 2, bulkhead plate, its 20 screws and 10 dowels, mid bearing, grease."""
from kit import *; import layout as L
from kit import text as txt
RG = np.random.default_rng(204); S = Sub('stage2'); G = L.GEAR2; A5 = G['planets_deg']; ACC = G['a']; Z0, Z1 = G['z']; FACE = Z1 - Z0
# ---------------------------------------------------------------- helpers
def outline(m, z, eps=.001):
    """outer or inner contour with most points, simplified"""
    q = m.translate((0, 0, -z)).slice(0.).simplify(eps); return max(q.to_polygons(), key=len)
def ccw(P): P = np.asarray(P, float); a = P[:, 0]@np.roll(P[:, 1], -1) - P[:, 1]@np.roll(P[:, 0], -1); return P if a > 0 else P[::-1]
def off(P, c):
    """each corner moved outward by c along its mitre: keeps the number of points, so a chamfer can be lofted"""
    P = ccw(P); e = np.roll(P, -1, 0) - P; e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; m = n + np.roll(n, 1, 0); m /= np.maximum((m*n).sum(1), .5)[:, None]; return P + c*m
def loft(P, levels):
    """solid through copies of one outline: levels = [(z, outward offset), ...] from bottom to top: true sloping chamfers"""
    P = ccw(P); n = len(P); Q = [off(P, c) if c else P for z, c in levels]; V = np.vstack([np.c_[q, np.full(n, z)] for q, (z, c) in zip(Q, levels)]); i = np.arange(n); j = (i + 1) % n; T = []
    for k in range(len(levels) - 1): a, b = k*n, (k + 1)*n; T += [np.c_[a + i, a + j, b + j], np.c_[a + i, b + j, b + i]]
    t = np.asarray(mf.triangulate([P])); T += [t[:, ::-1], t + (len(levels) - 1)*n]; return mesh(V, np.vstack(T))
def grid(Rr, Zz, th):
    """ring-like body: Rr, Zz arrays (angles x section points) of closed sections, th = angles in radians"""
    n, m = Rr.shape; V = np.stack([Rr*np.cos(th)[:, None], Rr*np.sin(th)[:, None], Zz], -1).reshape(-1, 3); I, J = np.meshgrid(np.arange(n), np.arange(m), indexing='ij'); a = (I*m + J).ravel(); b = (I*m + (J + 1) % m).ravel(); c = (((I + 1) % n)*m + (J + 1) % m).ravel(); d = (((I + 1) % n)*m + J).ravel()
    T = np.r_[np.c_[a, b, c], np.c_[a, c, d]]; o = mesh(V, T); return o if o.volume() > 0 else mesh(V, T[:, ::-1])
def noise(seed, waves, rows=0):
    """smooth random function of angle (periodic) and height, about -1..1"""
    g = np.random.default_rng(seed); k = g.integers(waves[0], waves[1], 7); p = g.uniform(0, 6.283, 7); q = g.uniform(-1, 1, 7)*rows; w = g.uniform(.5, 1, 7); w /= w.sum()*.62
    return lambda th, z=0.: sum(w[i]*np.sin(k[i]*th + p[i] + q[i]*z) for i in range(7))
def arc_text(s, size, R, z, h, a0=90., step=None):
    """letters standing round a circle, feet inward"""
    st = step or math.degrees(size*.83/R); n = len(s); return join([txt(c, size, h).translate((0, R, z)).rotate((0, 0, a0 - 90 - (i - (n - 1)/2)*st)) for i, c in enumerate(s) if c != ' '])
def phase(P, n, tip=True): r = np.hypot(*P.T); A = np.arctan2(P[:, 1], P[:, 0]); s = r > r.max() - .006 if tip else r < r.min() + .006; return np.angle(np.exp(1j*A[s]*n).mean())/n                  # angle of one tip (or of one root), radians
clean = lambda m, v=.004, e=.004: join([q for q in m.simplify(e).decompose() if q.volume() > v])
thin = lambda P, e=.0008: max(poly(P).simplify(e).to_polygons(), key=len)                                                  # coarser outline for the grease only
# ---------------------------------------------------------------- gears: flanks from the engineering CAD, edges broken by a true 45 degree chamfer
c = .1; sunP = outline(cad('stage2.sun'), 39.); plaP = outline(cad('stage2.planet.0').translate((-ACC, 0, 0)), 39.); plaP = plaP@np.array([[1, 0], [0, 1.]]); rinP = outline(cad('stage2.ring'), 39., .002)
J_ = mf.JoinType; longest = lambda c_: max(c_.simplify(.0008).to_polygons(), key=len); broken = lambda P, q=.12: longest(poly(P).offset(-q, J_.Miter, 4.).offset(q, J_.Round, 2., 28)); broken_in = lambda P, q=.12: longest(poly(P).offset(q, J_.Miter, 4.).offset(-q, J_.Round, 2., 28))
sunP, plaP, rinP = broken(sunP), broken(plaP), broken_in(rinP)                                                                   # 0.12 along every tooth tip
ends = lambda z0, z1, s=-1: [(z0, s*c), (z0 + c, 0), (z1 - c, 0), (z1, s*c)]
SUNZ = (33.7, 44.6); rt = np.hypot(*sunP.T).max(); sb = 6.04
sun = (loft(sunP, ends(*SUNZ)) ^ turn([(0, 33.7), (rt - .2, 33.7), (rt + .02, 33.92), (rt + .02, 44.38), (rt - .2, 44.6), (0, 44.6)], 160)) - turn([(0, 33.6), (sb + .3, 33.6), (sb + .3, 33.7), (sb, 34.), (sb, 44.2), (sb + .4, 44.6), (sb + .4, 44.7), (0, 44.7)], 96)
sun = sun - ring(sb - .1, sb + .35, 41.9, 42.5, 0, 96)                                                                            # groove of the snap ring that keeps the shield of the hollow shaft
S.add('sun gear 2, 22 teeth', 'steel_ground', sun, saw=False, why='driven by carrier 1; turns the five planets')
S.add('laser mark on sun 2', 'steel_black', arc_text('K04-204', 1.05, 7.05, 44.595, .012, 250.), saw=False, why='part number')
rp = np.hypot(*plaP.T).max(); PB = 7.
planet = (loft(plaP, ends(Z0, Z1)) ^ turn([(0, Z0), (rp - .2, Z0), (rp + .02, Z0 + .22), (rp + .02, Z1 - .22), (rp - .2, Z1), (0, Z1)], 160)) - turn([(0, Z0 - 1), (PB + .25, Z0 - 1), (PB + .25, Z0), (PB, Z0 + .25), (PB, Z1 - .25), (PB + .25, Z1), (PB + .25, Z1 + 1), (0, Z1 + 1)], 96)
PH = []                                                                                                                              # each planet stands where the CAD meshes it
for i in range(5): a = A5[i]; q = outline(cad(f'stage2.planet.{i}').translate((-ACC*cos(a), -ACC*sin(a), 0)), 39.); PH.append(math.degrees(phase(q, 25) - phase(plaP, 25)))
PT = [at(ACC*cos(a), ACC*sin(a), 0, rz=PH[i]) for i, a in enumerate(A5)]; tipa = math.degrees(phase(plaP, 25))
for s, z in ((1, Z1), (-1, Z0)): planet -= cyl(.28, z - .1, z + .1, x=9.55*cos(tipa), y=9.55*sin(tipa), n=16)                      # timing dot on one tooth, both faces
S.add('planet gear 2, 25 teeth', 'steel_ground', planet, PT, saw=False, why='five share the load between sun 2 and ring 2; laser dot = timing tooth')
for i in range(5):
    m = join([txt(str(i + 1), 1.05, .012).rotate((0, 0, -90)).translate((9.6, 0, Z1 - .004)).rotate((0, 0, tipa + 14.4)), txt('ABABA'[i], .9, .012).rotate((0, 0, -90)).translate((9.6, 0, Z1 - .004)).rotate((0, 0, tipa - 14.4))]); S.add(f'laser number on planet {i+1}', 'steel_black', m, [PT[i]], saw=False, why='mounting position and size group')
# ---- ring gear 2: rebuilt from its own measures, with fillets, true chamfers and engraved numbers
rr1 = np.hypot(*rinP.T).max(); rr0 = np.hypot(*rinP.T).min(); fil = lambda x, y, r, a0, a1, k=5: [(x + r*cos(a), y + r*sin(a)) for a in np.linspace(a0, a1, k)]
blank = turn([(23.21, 28.), (32.61, 28.), (32.86, 28.25), *fil(33.21, 33.65, .35, 180, 90)[:], (33.31, 34.), (33.56, 34.25), (33.56, 38.9), (33.41, 39.05), (33.41, 39.35), (33.56, 39.5), (33.56, 44.25), (33.31, 44.5), (28.5, 44.5), (28.5, 34.), (31.66, 34.), *fil(31.66, 33.6, .4, 90, 0)[1:], (32.06, 30.6), *fil(31.46, 30.6, .6, 0, -90)[1:], (23.21, 30.), (22.96, 29.75), (22.96, 28.25)], 200)
teeth = loft(rinP, [(Z0 - 1, c + 1), (Z0, c), (Z0 + c, 0), (Z1 - c, 0), (Z1, c), (Z1 + 1, c + 1)]) if False else loft(rinP, [(Z0 - .02, c + .02), (Z0 + c, 0), (Z1 - c, 0), (Z1 + .02, c + .02)])
RS, R2 = 25.965, [9 + 18*i for i in range(20)]; DW = [18 + 36*i for i in range(10)]; RD = 29.465; RJ, AJ = 26.36, [36*i for i in range(10)]
seat = turn([(0, 27), (1.6, 27), (1.6, 28.05), (1.55, 28.1), (1.55, 28.6), (2.85, 29.9), (2.95, 30.), (2.95, 31), (0, 31)], 40); dh = turn([(0, 27), (2.15, 27), (2.15, 28.), (2., 28.15), (2., 29.85), (2.15, 30.), (2.15, 31), (0, 31)], 40); jh = cyl(.815, 27, 31, n=20) + turn([(0, 29.85), (.815, 29.85), (.965, 30), (.965, 31), (0, 31)], 20)
put_ = lambda m, r, AA: join([m.translate((r, 0, 0)).rotate((0, 0, a)) for a in AA])
gear = blank - teeth - turn([(0, Z0 - 1), (rr0 + .2, Z0 - 1), (rr0 + .2, Z0), (rr0 - .02, Z0 + .22), (0, Z0 + .22)], 160) - turn([(0, Z1 + 1), (rr0 + .2, Z1 + 1), (rr0 + .2, Z1), (rr0 - .02, Z1 - .22), (0, Z1 - .22)], 160)
gear = gear - put_(seat, RS, R2) - put_(dh, RD, DW) - put_(jh, RJ, AJ) - arc_text('K04-205  z73 m0.8', 1.5, 32.1, Z1 - .08, 1, 250.) - arc_text('SN 0007', 1.5, 32.1, Z1 - .08, 1, 70.) - cyl(.4, Z1 - .15, Z1 + 1, x=32.3*cos(18), y=32.3*sin(18), n=16)
gear = gear.simplify(.0008); S.add('ring gear 2, 73 teeth, with neck and screw flange', 'steel_ground', gear, why='holds the reaction; its thin neck carries the strain gauges')
# ---------------------------------------------------------------- bulkhead plate
PW = [18 + 36*i for i in range(10)]; pk = []
for i, a in enumerate(PW):
    h = 180/10; A = np.linspace(-1, 1, 15); r0, r1 = 15.69, 23.36; w = 1.75; o0 = h - math.degrees(math.asin(w/r0)) + .0; o1 = h - math.degrees(math.asin(w/r1)); cs = poly([(r1*cos(t*o1), r1*sin(t*o1)) for t in A] + [(r0*cos(t*o0), r0*sin(t*o0)) for t in A[::-1]]).offset(-1.2, mf.JoinType.Round, 2., 24).offset(1.2, mf.JoinType.Round, 2., 24)
    P = max(cs.simplify(.004).to_polygons(), key=len); m = loft(P, [(26.3 + .5*(1 - cos(t)), -.5*(1 - sin(t))) for t in (0, 18, 36, 54, 72, 90)] + [(27.85, 0), (28.02, .17)]) + loft(P, [(28.01, .17), (28.6, .17)]); pk.append(m.rotate((0, 0, a)))
PORT_A, PORT_R = 90., 19.4; RO = 32.875; OG = (26.05, 27.4)                                                                      # lubricant port in the pocket at 90; O-ring groove in the rim
prof = [(13.5, 25.), (22.34, 25.), (22.34, 25.81), (24.63, 25.81), (24.63, 25.), (32.6, 25.), (RO, 25.25), (RO, OG[0]), (32.15, OG[0]), (32.15, OG[1]), (RO, OG[1]), (RO, 27.75), (32.6, 28.), (15.3, 28.), *fil(15.3, 28.4, .4, 270, 180), (14.9, 29.7), (14.7, 29.9), (12.7, 29.9), (12.5, 29.75), (12.5, 29.55), (13.52, 29.55), (13.5, 29.1), (13.5, 25.2)]
boss = cyl(3.1, 26.2, 28., .2, x=PORT_R).rotate((0, 0, PORT_A)); plate = turn(prof, 200) - join(pk) + boss; TW = [float(x) for x in RG.uniform(0, 360, 20)]; TW[[k for k, a in enumerate(R2) if a == 243][0]] = 0.
tap = cyl(1.52, 24.5, 28.5, n=24) + turn([(0, 24.9), (1.7, 24.9), (1.7, 25.), (1.5, 25.2), (0, 25.2)], 24) + turn([(0, 27.8), (1.5, 27.8), (1.72, 28.02), (1.72, 28.5), (0, 28.5)], 24)
true_tap = thread(3., 24.4, 29., fit=-.05) + cyl(1.23, 24.5, 28.5, n=24) + turn([(0, 24.9), (1.7, 24.9), (1.7, 25.), (1.2, 25.5), (0, 25.5)], 24) + turn([(0, 27.6), (1.3, 27.6), (1.72, 28.02), (1.72, 28.5), (0, 28.5)], 24); rh = turn([(0, 24), (2.2, 24), (2.2, 25.), (2.004, 25.2), (2.004, 27.85), (2.15, 28.), (2.15, 29), (0, 29)], 40)
plate = plate - join([(true_tap if a == 243 else tap).translate((RS, 0, 0)).rotate((0, 0, a)) for a in R2]) - put_(rh, RD, DW) - put_(cyl(1.27, 24, 27.7, n=24) + turn([(0, 24.9), (1.45, 24.9), (1.45, 25), (1.27, 25.18), (0, 25.18)], 24) + turn([(0, 27.65), (1.27, 27.65), (0, 27.9)], 24), 26.923, AJ)
plate = plate - (cyl(1.52, 24, 29, n=24) + turn([(0, 27.6), (1.5, 27.6), (2., 28.1), (0, 28.1)], 24)).translate((PORT_R, 0, 0)).rotate((0, 0, PORT_A)) - box(31.2, 34, -1.6, 1.6, 24, 25.9, .5).rotate((0, 0, 25.714))
plate = plate - txt('K04-201', 1.5, 1).rotate((0, 0, -90)).translate((19.5, 0, 26.2)).rotate((0, 0, 126)) - txt('7075', 1.4, 1).rotate((0, 0, -90)).translate((19.5, 0, 26.2)).rotate((0, 0, 162)) - txt('OIL', 1.3, 1).rotate((0, 0, -90)).translate((22.2, 0, 26.2)).rotate((0, 0, PORT_A - 9))
plate = plate.simplify(.002); S.add('bulkhead plate', 'al_machined', plate, why='wall between motor and output stage; both ring gears and the carrier bearing sit in it')
S.add('O-ring 63 x 1, bulkhead rim', 'fkm', turn([(32.16 + .72*x, 26.72 + .66*y) for x, y in [(0, -.75), (.1, -.92), (.5, -1), (.9, -.92), (1, -.6), (1, .6), (.9, .92), (.5, 1), (.1, .92), (0, .75)]], 160), why='keeps the grease out of the motor; squeezed flat on both sides')
S.add('potting in the gauge wire notch', 'epoxy', (box(31.25, 32.85, -1.55, 1.55, 25.05, 25.88, .45) - Manifold.sphere(3, 40).translate((32., 0, 22.3))).rotate((0, 0, 25.714)), why='seals the notch where the gauge wires are laid in')
grub = lambda d, l: (thread(d, -l, 0) + cyl(d/2*.8, -l + .05, -.02, n=20)) - cyl(d*.5/math.sqrt(3), -min(.5*l, .6*d), 1, n=6) - turn([(0, -.5*d*.5), (d*.31, .02), (0, .02)], 20)
S.add('lubricant port plug M3', 'steel_black', grub(3., 2.2), [at(rz=PORT_A)@at(x=PORT_R, z=27.7, rz=40)], why='closes the filling hole between the two gear chambers'); S.add('sealing washer under the port plug', 'copper_bare', ring(.6, 1.45, 25.2, 25.5, .04), [at(rz=PORT_A)@at(x=PORT_R)], why='seat of the plug')
S.add('thread seal ring at the port plug', 'ptfe', torus(1.56, .1, 27.62, 8), [at(rz=PORT_A)@at(x=PORT_R)], why='tape squeezed out of the thread')
# ---------------------------------------------------------------- the 20 screws and 10 dowels the saw goes through
hx = 1/math.sqrt(3); top = 29.95
def csk_m3():
    b = turn([(0, 28.35), (1.32, 28.35), (1.46, 28.5), (1.5, 28.55), (2.68, 29.73), (2.72, 29.78), (2.72, 29.87), (2.64, top), (0, top)], 40) + cyl(1.24, 28., 28.6, n=24) + thread(3., 25.15, 28.3); return b - cyl(2.02*hx, 28.75, 31, n=6) - turn([(0, 28.45), (2.*hx*.95, 28.8), (0, 28.8)], 24) - turn([(0, top - .5), (1.32, top + .02), (0, top + .02)], 24)
scr = csk_m3(); SP = [at(rz=a)@at(x=RS, rz=TW[k]) for k, a in enumerate(R2)]
S.add('screw M3 x 5 countersunk, ring 2', 'steel_black', scr, SP, why='clamps ring 2 to the bulkhead'); S.add('thread-lock bead, screw M3', 'threadlock', turn([(1.02, 25.02), (1.5, 25.0), (1.51, 25.22), (1.3, 25.24), (1.05, 25.17)], 20), SP, why='squeezed out at the thread exit')
for v in range(5):
    g = np.random.default_rng(40 + v); X = [(.9 + .4*g.random(), top), (1.7, top), (2.6, top), (3., 30.), (3.5, 30.), (3.9 + .5*g.random(), 30.)]; y = g.uniform(-.25, .25); O = []; bow = g.uniform(-.12, .12)
    for i, (x, z) in enumerate(X): w = (.3, .52, .56, .55, .5, .22)[i]*g.uniform(.85, 1.15); yy = y + bow*(i - 2.5)**2/3; O.append(Manifold.hull_points([(x + g.uniform(-.06, .06), yy + sg*w*k, z + h) for sg in (-1, 1) for k, h in ((1, -.03), (1, .008), (.55, .035))]))
    m = join([Manifold.batch_hull([O[i], O[i + 1]]) for i in range(5)]) - cyl(2.02*hx, 28.75, 31, n=6); S.add(f'witness paint on ring screws, stroke {v+1}', 'paint_mark', m, [at(rz=R2[k])@at(x=RS, rz=float(30*g.uniform(-1, 1) + 180*(g.random() < .3))) for k in range(v, 20, 5)], why='shows a screw that turned')
dow = turn([(0, 25.2), (1.55, 25.2), (1.85, 25.32), (1.998, 25.6), (1.998, 29.62), (1.7, 29.92), (1.2, 29.95), (0, 29.95)], 48) - box(1.86, 3, -2, 2, 24, 31) - cyl(.32, 29.8, 31, n=12)
S.add('shear dowel 4 x 4.75 m6', 'steel_ground', dow, [at(rz=a)@at(x=RD, rz=float(t)) for a, t in zip(DW, RG.choice([60, 90, 120, 240, 270, 300], 10))], why='carries the torque of ring 2 into the bulkhead in shear; flat lets the air out')
S.add('retaining compound at the dowel', 'threadlock', turn([(1.99, 25.02), (2.12, 25.03), (2.02, 25.27), (1.9, 25.3), (1.75, 25.24)], 24), [at(rz=a)@at(x=RD) for a in DW], why='second safety of the press fit')
S.add('jacking screw M1.6, ring 2', 'stainless', grub(1.6, 1.8), [at(rz=a)@at(x=RJ, z=29.88, rz=float(t)) for a, t in zip(AJ, RG.uniform(0, 60, 10))], why='pushes ring 2 off its dowels when it is taken apart')
# ---------------------------------------------------------------- mid bearing with its preload
B = bearing(20, 27, 4, 17); S.bearing('mid bearing 61704', B, at(z=25.1, rz=5))
S.add('shim 0.1, mid bearing', 'steel_plain', ring(12.52, 13.48, 29.1, 29.2), why='sets the end play'); t = np.linspace(0, 2*PI, 121)[:-1]
S.add('wave spring, mid bearing', 'spring_steel', sweep(np.c_[13.*np.cos(t), 13.*np.sin(t), 29.375 + .1*np.sin(5*t)], 1, closed=True, flat=(.86, .14)), why='takes the play out of the bearing'); S.add('retaining compound at the outer ring', 'threadlock', turn([(13.36, 25.02), (13.62, 25.0), (13.52, 25.13), (13.36, 25.11)], 96), why='holds the outer ring in the bulkhead')
# ---------------------------------------------------------------- planet pins, needles, cages, washers
pin = turn([(3.5, 31.2), (3.7, 31.), (4.7, 31.), (5., 31.3), (5., 48.2), (4.7, 48.5), (3.7, 48.5), (3.5, 48.3)], 72) - radial(cyl(.6, 0, 7, n=20) + turn([(0, 4.7), (.6, 4.7), (.95, 5.05), (.95, 6), (0, 6)], 20), 180, 0, 37.2) - radial(cyl(.6, 0, 7, n=20) + turn([(0, 4.7), (.6, 4.7), (.95, 5.05), (.95, 6), (0, 6)], 20), 0, 0, 41.3) - ring(4.2, 4.32, 48.42, 49, 0, 48) - cyl(.25, 48.4, 49, x=4.6*cos(30), y=4.6*sin(30), n=12) - ring(4.96, 5.2, 34.6, 34.8, 0, 72)
QP = [at(ACC*cos(a), ACC*sin(a), 0, rz=a + float(t)) for a, t in zip(A5, RG.uniform(-15, 15, 5))]; S.add('planet pin 2, hollow', 'steel_ground', pin, QP, saw=False, why='carries a planet; two cross holes feed grease to the needles')
plug = turn([(0, 0), (3.2, 0), (3.5, .3), (3.5, 1.5), (3.3, 1.7), (3., 1.7), (3., .75), (2.7, .45), (0, .45)], 48); S.add('grease plug in the pin bore', 'steel_plain', plug, [q@at(z=31.6) for q in QP] + [q@at(z=48.0, rx=180) for q in QP], saw=False, why='closes the grease store of the pin')
nd = turn([(0, 35.05), (.7, 35.05), (.93, 35.17), (.997, 35.45), (.997, 43.05), (.93, 43.33), (.7, 43.45), (0, 43.45)], 20); S.add('needle roller 2 x 8.4', 'bearing_steel', nd, [q@at(6*cos(a), 6*sin(a), 0) for q in QP for a in np.arange(10)*36.], saw=False, why='rolls between pin and planet')
cage = turn([(5.24, 34.4), (5.34, 34.3), (6.65, 34.3), (6.75, 34.4), (6.75, 34.95), (6.6, 35.3), (6.6, 43.2), (6.75, 43.55), (6.75, 44.1), (6.65, 44.2), (5.34, 44.2), (5.24, 44.1), (5.24, 43.55), (5.45, 43.2), (5.45, 35.3), (5.24, 34.95)], 60) - join([cyl(1.03, 35., 43.5, .1, x=6*cos(a), y=6*sin(a), n=20) for a in np.arange(10)*36.]); S.add('needle cage K 10 x 14 x 10, polyamide', 'plastic_black', cage, QP, saw=False, why='keeps the ten needles apart')
wsh = ring(5.02, 8.6, -.15, .15, .05, 72) - join([box(4.5, 9, -.35, .35, .07, 1, 0).rotate((0, 0, a)) for a in (0, 90, 180, 270)]) - join([torus(6.8, .16, .2, 6)]); S.add('thrust washer 0.3 bronze', 'bronze', wsh, [q@at(z=44.75, rz=45 + 7*i) for i, q in enumerate(QP)] + [q@at(z=33.75, rx=180, rz=20 + 11*i) for i, q in enumerate(QP)], saw=False, why='keeps the planet off the titanium; slots and groove hold grease')
# ---------------------------------------------------------------- # grease: wedges in the tooth roots, ridges pushed to the ends, a hollow film where flanks meet, a thin thrown line round the ring
sink = .002; steel = lambda P, s=1: loft(P, [(Z0 - .0 + sink, -s*(c + sink)), (Z0 + c, -s*sink), (Z1 - c, -s*sink), (Z1 - sink, -s*(c + sink))])
rot = lambda P, a, x=0, y=0: P@np.array([[cos(a), sin(a)], [-sin(a), cos(a)]]) + (x, y)
plaC, sunC, rinC = thin(plaP), thin(sunP), thin(rinP); PP = [rot(plaC, PH[i], ACC*cos(a), ACC*sin(a)) for i, a in enumerate(A5)]; pst = [steel(P) for P in PP]; pall = join(pst); sst = loft(sunC, [(33., -sink), (Z1 + .1 - sink, -sink)]); rst = ring(rr0 - 2, 37.5, Z0 + sink, Z1 - sink, 0, 160) - loft(rinC, [(Z0 - 1, sink), (Z1 + 1, sink)])
def wedges(root, sgn, n, ph, seed, zr, depth, back, cols=10, ext_=.17):
    """thin wedge of grease in the bottom of every tooth space (sgn +1 outside teeth, -1 inside teeth), a small bead at its two mouths; flanks stay bare; no two alike"""
    th = np.arange(n*cols)*2*PI/(n*cols); w = (th - ph)*n/(2*PI); u = (w*2 + 1) % 2 - 1; gap = np.round(w).astype(int) % n; g = np.random.default_rng(seed); A, B0, B1 = g.uniform(.3, 1.1, n)[gap], np.clip(g.uniform(-.5, 1.1, n), 0, 1)[gap], np.clip(g.uniform(-.5, 1.1, n), 0, 1)[gap]
    f1, f2 = noise(seed, (3, 40), .9), noise(seed + 1, (40, 160), 1.3); mouth = np.clip(1 - (np.abs(u)/.62)**2, -.4, 1); za = zr[0] + .06 - (ext_ + .06)*B0*mouth; zb = zr[1] - .06 + (ext_ + .06)*B1*mouth
    s = np.r_[0, .008, .02, .036, .055, .08, .12, .18, .27, .38, .5, .62, .73, .82, .88, .92, .945, .964, .98, .992, 1.]; R_, Z_ = [], []
    for k in s:
        z = za + (zb - za)*k; e = np.minimum(z - za, zb - z); rnd = .2*(1 - np.sqrt(np.clip(1 - (1 - np.clip(e/.2, 0, 1))**2, 0, 1))); m = np.where(k < .5, B0, B1); h = depth*(A*(.8 + .3*f1(th, z)) + .12*f2(th, z) + 1.1*m*np.exp(-((e - .2)/.45)**2)) + 1.0*depth*(np.abs(u)/.5)**2.2*(.5 + .5*A); R_.append(root + sgn*(np.clip(h, -.03, .55) - rnd)); Z_.append(z)
    R_ += [root - sgn*back*np.ones_like(th)]*2; Z_ += [zb - .02, za + .02]; return grid(np.stack(R_, 1), np.stack(Z_, 1), th)
def bridge(P, Q, at_, rad, rho, seed):
    """capillary closing between two flanks: fills every crevice narrower than 2 rho with a hollow meniscus, then roughens the free surface along the tooth"""
    J = mf.JoinType.Round; w = circle(rad, *at_, n=48); a, b = P ^ w, Q ^ w; g = ((a + b).offset(rho, J, 2., 28).offset(-rho, J, 2., 28) ^ circle(rad - .5, *at_, n=48)) - a.offset(-sink) - b.offset(-sink); g = CrossSection([p for p in g.simplify(.006).to_polygons() if len(p) > 2]); m = g.extrude(FACE + .3, 9).translate((0, 0, Z0 - .15)); f = noise(seed, (1, 3), 1.4)
    def wv(v): v = np.asarray(v); q = f(v[:, 0]*1.3 + v[:, 1]*.9, v[:, 2]); return np.c_[v[:, 0] + .05*q, v[:, 1] + .05*np.roll(q, 1)*0 + .04*f(v[:, 1]*1.7, v[:, 2] + 3), v[:, 2] + .12*q]
    return m.warp_batch(wv)
ringCS = circle(38., n=160) - poly(rinC); sunCS = poly(sunC); plCS = [poly(P) for P in PP]
import hashlib; KEY = hashlib.md5((open(os.path.abspath(__file__)).read().split('# grease: ' + 'wedges')[1].split('# end of ' + 'grease')[0] + str((rinP.round(4).sum(), plaP.round(4).sum(), sunP.round(4).sum(), PH))).encode()).hexdigest(); CF = os.path.dirname(H) + f'/scratch/crew/stage2_grease.npz'; old = np.load(CF) if os.path.exists(CF) else {}
if 'key' in old and str(old['key']) == KEY: Gr, Gs, *PG = [mesh(old[f'{i}|V'], old[f'{i}|T']) for i in range(7)]                  # slow booleans, kept between runs as long as this section stays the same
else:
    gr = [wedges(rr1, -1, 73, phase(rinP, 73), 11, (Z0, Z1), .135, .16)] + [bridge(ringCS, plCS[i], (29.6*cos(a), 29.6*sin(a)), 7.2, .11, 60 + i) for i, a in enumerate(A5)]
    keep = ring(20, 31.35, 33, 46, 0, 160); Gr = clean((join(gr) ^ keep) - rst - pall)
    gs = [wedges(np.hypot(*sunP.T).min(), 1, 22, phase(sunP, 22, False), 21, (Z0, Z1), .12, .16, 14, .12)] + [bridge(sunCS, plCS[i], (8.9*cos(a), 8.9*sin(a)), 4.5, .1, 70 + i) for i, a in enumerate(A5)]
    Gs = clean(join(gs) - sst - pall)
    PG = []; near = Gr + Gs; rp0 = np.hypot(*plaP.T).min()
    for i, a in enumerate(A5):
        w = wedges(rp0, 1, 25, phase(plaP, 25, False) + math.radians(PH[i]), 30 + 5*i, (Z0, Z1), .125, .16, 12).translate((ACC*cos(a), ACC*sin(a), 0)); PG.append(clean(w - pst[i] - rst - sst - near))
    os.makedirs(os.path.dirname(CF), exist_ok=True); o = dict(key=np.array(KEY))
    for i, m in enumerate([Gr, Gs, *PG]): q = m.to_mesh(); o[f'{i}|V'] = np.asarray(q.vert_properties, 'f4')[:, :3]; o[f'{i}|T'] = np.asarray(q.tri_verts, 'u4')
    np.savez(CF, **o)
# end of grease
S.add('grease in ring 2, thin wedges in the roots', 'grease', Gr, why='polyglycol grease as the teeth leave it: flanks wiped bare, a wedge in each root, a bead at its mouth')
S.add('grease on sun 2', 'grease', Gs, saw=False, why='wedges in the roots of sun 2, bridges to the planets')
for i in range(5): S.add(f'grease on planet {i+1}', 'grease', PG[i], saw=False, why='wedges in the roots, ridges beside the teeth')
def line(r, z, w, h, seed, up, side, cols=260):
    """thrown line: a wavy bead with drops that lies on a face (up = +-1 along z) or on a wall (side = -1: inner wall, stands inward)"""
    th = np.arange(cols)*2*PI/cols; f, g_, d = noise(seed, (3, 22)), noise(seed + 1, (15, 70)), noise(seed + 2, (9, 31)); amp = np.clip(.55 + .4*f(th) + .3*g_(th) + 1.1*np.clip(d(th) - .45, 0, 1), .12, 1.7); b = np.linspace(0, 180, 8); R_, Z_ = [], []
    for t in b:
        if side == 0: R_.append(r + .5*f(th + 1)*w + amp*w*cos(t)); Z_.append(z + up*(h*amp*sin(t) - .015))
        else: R_.append(r + side*(h*amp*sin(t) - .015)); Z_.append(z + .8*f(th + 1)*w + amp*w*cos(t))
    return grid(np.stack(R_, 1), np.stack(Z_, 1), th)
S.add('thrown grease line on the neck of ring 2', 'grease', line(32.06, 32.1, .24, .08, 90, 0, -1), why='flung off the planet carrier, stands round the inner wall'); S.add('thrown grease line on the face of ring 2', 'grease', line(31.6, Z1, .16, .1, 95, 1, 0), why='pushed out of the mesh, a ridge round the front face')
S.add('thrown grease line on the bulkhead', 'grease', line(15.45, 28.0, .16, .1, 99, 1, 0), why='creeps out of the mid bearing round its boss')
S.add('grease at the balls of the mid bearing', 'grease', line(11.03, 28.5, .16, .09, 120, 0, 1, 200), saw=False, why='third of the free space is filled')
S.add('grease shield in the hollow sun', 'stainless', turn([(2.35, 42.2), (2.55, 42.2), (2.7, 41.75), (5.7, 41.75), (6.0, 41.6), (6.035, 41.65), (6.035, 41.9), (2.85, 41.95), (2.65, 42.4), (2.35, 42.4)], 64), saw=False, why='keeps gear grease away from the centre tube and the angle magnet')
S.add('snap ring behind the shield', 'spring_steel', (ring(5.5, 6.32, 41.95, 42.42, .05, 64) - box(0, 8, -1.1, 1.1, 41, 43)).rotate((0, 0, 205)), saw=False, why='holds the shield in its groove')
S.save()
