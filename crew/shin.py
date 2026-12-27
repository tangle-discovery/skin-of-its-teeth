"""shin: knuckle (output plate and swan-neck arm in one 7075 part), milled H-section blade with the ankle fork, carbon guard.  SHIN frame: y -380 = ankle, z 28 = middle plane."""
from kit import *
import layout as L
import sys; S = Sub('shin'); rng = np.random.default_rng(41); AY = -380.; M = 28.
RC = mf.JoinType.Round
def lerp(T, y): T = sorted(T); return float(np.interp(y, [t[0] for t in T], [t[1] for t in T]))
def smooth(T, y, w=9.): return float(np.mean([lerp(T, y + d) for d in np.linspace(-w, w, 13)]))
def rsec(u0, u1, v0, v1, r, k=4):
    """rounded rectangle as k points a corner, always the same count"""
    o = []
    for cx, cy, a0 in ((u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180), (u1 - r, v0 + r, 270)): o += [(cx + r*cos(a0 + 90*i/(k - 1)), cy + r*sin(a0 + 90*i/(k - 1))) for i in range(k)]
    return np.array(o)
def loft(R):
    """closed solid through rings of equal point count"""
    R = [np.asarray(q, float) for q in R]; n = len(R[0]); K = len(R); V = np.vstack(R); T = []
    for i in range(K - 1):
        for j in range(n): a, b, c, d = i*n + j, i*n + (j + 1) % n, (i + 1)*n + (j + 1) % n, (i + 1)*n + j; T += [(a, b, c), (a, c, d)]
    T += [(0, j + 1, j) for j in range(1, n - 1)] + [((K - 1)*n, (K - 1)*n + j, (K - 1)*n + j + 1) for j in range(1, n - 1)]
    m = mesh(V, T); return m if m.volume() > 0 else mesh(V, [t[::-1] for t in T])
def along_x(cs, x0, x1, c=0.):  # cross-section drawn in (y, z), pushed along x
    return ext(cs, x0, x1, c).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
def strip(p, q, w): p, q = np.array(p, float), np.array(q, float); d = (q - p)/np.linalg.norm(q - p); n = np.array([-d[1], d[0]])*w/2; p, q = p - 3*d, q + 3*d; return poly([p + n, p - n, q - n, q + n])
def cells(region, ribs, r):  # pockets left between ribs, corners as the cutter leaves them
    for a, b, w in ribs: region = region - strip(a, b, w)
    return [c.offset(-r, RC, 2., 32).offset(r, RC, 2., 32) for c in region.decompose() if c.offset(-r, RC, 2., 32).area() > 4]
def pocket(cs, z0, z1, rf=0., ch=0., out=9., neg=False):
    """cutter for a milled pocket: bull-nose radius rf at the floor z0, edge break ch at the face z1, then straight out"""
    P = max(cs.simplify(.015).to_polygons(), key=len); a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P; nn = lambda e: np.c_[e[:, 1], -e[:, 0]]/np.linalg.norm(e, axis=1)[:, None]; na, nb = nn(a), nn(b); n = na + nb; n /= np.maximum(.35, (n*na).sum(1))[:, None]
    lv = ([(z0 + rf*(1 - cos(t)), -rf*(1 - sin(t))) for t in (0, 22.5, 45, 67.5, 90)] if rf else [(z0, 0.)]) + ([(z1 - ch, 0.), (z1, ch), (z1 + out, ch)] if ch else [(z1 + out, 0.)])
    N, K = len(P), len(lv); V = np.vstack([np.c_[P + n*o, np.full(N, z)] for z, o in lv]); T = [t for i in range(K - 1) for j in range(N) for t in ((i*N + j, i*N + (j + 1) % N, (i + 1)*N + (j + 1) % N), (i*N + j, (i + 1)*N + (j + 1) % N, (i + 1)*N + j))]
    C = np.asarray(mf.triangulate([P])); T += [tuple(t[::-1]) for t in C] + [tuple(t + (K - 1)*N) for t in C]; m = mesh(V, T); m = m if m.volume() > 0 else mesh(V, [t[::-1] for t in T]); return m
both = lambda m: m + m.mirror((0, 0, 1)).translate((0, 0, 2*M))                                  # the same cut from the other face of the blade
AX = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)
FX = lambda x, y, z: at(x, y, z, ry=90)                                                          # things modelled along z that point to the front (+x)
BX = lambda x, y, z: at(x, y, z, ry=-90)                                                         # ... to the back (-x)
DN = lambda x, y, z: at(x, y, z, rx=180)                                                         # ... to -z
# ================================================================ 1. knuckle
BA = L.OUT_BOLTS_SHIN; B = [(25*cos(a), 25*sin(a)) for a in BA]; Z0, Z1, ZT = 56.22, 61.22, 63.4; dT = ZT - 62.      # heads sit 2.2 deep in counterbores; the plate stays 5 thick under them
hull = CrossSection.batch_hull([circle(8., x, y, 48) for x, y in B])
plate = ext(hull, Z0, ZT, .6)
OUTC = [(-6, ZT - .1), (-34, ZT), (-49, ZT), (-60, 61.6), (-72, 57.2), (-84, 51.7), (-92, 48.8), (-98, 48.)]
INC = [(-6, 57.), (-34, 57.), (-48.2, 57.), (-51., 52.), (-58, 39.), (-66, 26.5), (-75, 16.), (-85, 10.), (-98, 8.)]
XB = [(-6, -31.6), (-16, -31), (-26, -28.), (-38, -22.8), (-50, -19.3), (-64, -17.8), (-78, -18.2), (-98, -20.)]; XF = [(-6, 31.6), (-16, 31), (-26, 27.5), (-38, 21.8), (-50, 18.2), (-64, 16.8), (-78, 17.4), (-98, 19.2)]
def arc(P, n):  # points at equal arc length on a smoothed polyline
    P = np.array(P, float); P = spline(P, 8); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
def neck(o=0., n=44, d=0.):
    """the swan neck; o = offset inward, d = outer face lowered by d"""
    A, C = arc(OUTC, n), arc(INC, n); R = []
    for i, (p, q) in enumerate(zip(A, C)):
        y = (p[0] + q[0])/2; e = p - q; h = np.linalg.norm(e); e /= h; h -= d; r = min(2.2, h*.3); k = .45*(i == n - 1)
        if i == n - 1: s = rsec(lerp(XB, -97.5) + o, lerp(XF, -97.5) - o, o, 40. - o - d, 2.2); R.append(np.c_[s[:, 0], np.full(len(s), -97.5), 8 + s[:, 1]])
        s = rsec(lerp(XB, y) + k + o, lerp(XF, y) - k - o, k + o, h - k - o, r); R.append(np.c_[s[:, 0], q[0] + e[0]*s[:, 1], q[1] + e[1]*s[:, 1]])
    return loft(R)
A_, C_ = arc(OUTC, 60), arc(INC, 60); side = poly(np.vstack([A_, C_[::-1]]))
tongue = box(-14, 13.2, -124, -96, 13, 43, 2., .5)
kn = join([plate, neck(), tongue])
kn += ring(11.2, 14.98, 54.75, Z0 + .1, .25)                                                    # pilot spigot in the output flange bore (r 15)
kn -= turn([(0, 54), (11.2, 54), (11.2, 60.6 + dT), (12.4, 60.6 + dT), (12.4, 66), (0, 66)])                # bore and cap seat
kn -= ring(32.1, 47.9, 50, 57.)                                                                  # runs clear of the standing lock ring and seal
kn -= join([cyl(3.01, 50, 70, x=x, y=y) + cyl(5.15, Z1, 70, x=x, y=y) for x, y in B]); kn -= join([turn([(0, ZT - .3), (5.15, ZT - .3), (5.5, ZT + .05), (0, ZT + .05)], 48).translate((x, y, 0)) for x, y in B])              # ten fitted holes, spot faces
for a, r0, r1, w in ((36, 17.6, 29.2, 13.), (108, 17.6, 29.2, 13.), (180, 17.6, 29.2, 13.), (252, 17.6, 25.5, 11.), (324, 17.6, 27.5, 12.)):   # windows between the screw pairs
    c = CrossSection([np.array([(r1*cos(q), r1*sin(q)) for q in np.linspace(a - w, a + w, 14)] + [(r0*cos(q), r0*sin(q)) for q in np.linspace(a + w, a - w, 14)])]).offset(-2, RC, 2., 32).offset(2, RC, 2., 32)
    kn -= pocket(c, 50, ZT, 0, .5); WIN = c if a == 36 else WIN + c
BUF = [(-80., 15.6), (-80., 41.)]
reg = (side.offset(-4., RC, 2., 32) ^ rect(-94.5, -52, 0, 60)) - circle(6.4, -80, 41) - circle(6.6, -80, 15.6)   # side pockets of the neck, a 5 mm keel left at x 0
for c in cells(reg, [((-94, 44), (-60, 34), 2.6), ((-78, 60), (-66, 24), 2.6), ((-100, 30), (-70, 40), 2.6), ((-96, 12), (-78, 34), 2.6)], 1.8):
    q = pocket(c, 2.5, 40, 1.2).transform(AX); kn -= q + q.mirror((1, 0, 0)); w = c.offset(-2.6, RC, 2., 32)
    if w.area() > 12: q = pocket(w, -1, 2.5, 0, .3, .4).transform(AX); kn -= q + q.mirror((1, 0, 0))
# truss pocketed 2.3 deep into the outer face of the neck: ribs run from the screw bosses to the corners of the joint box
low = neck(0., 44, 2.3); lip = neck(0., 44, .35)
plan = (poly([(lerp(XF, y), y) for y in np.arange(-16., -94.1, -3)] + [(lerp(XB, y), y) for y in np.arange(-94., -15.9, 3)]).offset(-3.2, RC, 2., 32) ^ rect(-40, 40, -92.5, -20)) - WIN.offset(2.4, RC, 2., 32) - circle(19.) - CrossSection.batch_boolean([circle(7.4, x, y) for x, y in B], mf.OpType.Add)
NC = cells(plan, [((-17, -95), (14.5, -70), 2.4), ((14.5, -70), (-17, -49), 2.4), ((-17, -49), (2.6, -24.9), 2.4), ((-17, -49), (24, -36), 2.4)], 2.)
for c in NC: kn -= ext(c, 44, 80) - low; kn -= ext(c.offset(.35, RC, 2., 32), 44, 80) - lip
def onneck(m, x, y, dep):  # lay engraving on the lowered face at y
    i = int(np.argmin(abs(A_[:, 0] - y))); q = A_[i]; t = A_[i - 2] - A_[i + 2]; return m.rotate((math.degrees(math.atan2(t[1], t[0])), 0, 0)).translate((x, q[0], q[1] - dep))
kn -= (text('K04-301', 3.3, 40., 42.).rotate((0, 0, 90)).translate((-8.6, -70., 0)) + text('LEFT', 2.6, 40., 42.).rotate((0, 0, 90)).translate((-3.4, -70., 0))) - neck(0., 44, 2.44)      # cut parallel to the curved floor, 0.14 deep
kn -= box(-9.4, 8.8, -125, -94, 17.6, 38.4, 2.5)                                                 # hollow tongue
JS = [(-9., -105.), (8.6, -105.), (-9., -119.), (8.6, -119.)]                                     # joint screws, each side
hole = lambda r, z0, z1: join([cyl(r, z0, z1, x=x, y=y) for x, y in JS])
kn -= hole(2.02, 38, 44) + hole(2.02, 12, 18); kn -= cyl(2., 38, 50, x=0, y=-112) + cyl(2., 5, 18, x=0, y=-112)
for y, z in BUF: kn -= moved(cyl(2.02, 0, 12), BX(-8, y, z)); kn -= moved(cyl(5.4, 0, 6), BX(-17.7, y, z))
for a in range(-60, 61, 5): w = .11 if a % 15 == 0 else .08; kn -= moved(box(30.0 if a % 15 == 0 else 31., 40, -w, w, ZT - .12, 70), at(rz=90 + a))
S.add('knuckle: output plate and swan-neck arm, one part', 'al_machined', kn, why='carries 140 N.m from the output flange round the actuator into the middle plane of the leg')
# ================================================================ 2. blade
XBb = [(-98, -20.), (-130, -20.), (-150, -19.2), (-205, -17.4), (-260, -15.4), (-310, -13.6), (-335, -13.), (-352, -13.), (-372, -13.6)]
XFb = [(-98, 19.2), (-130, 19.8), (-165, 20.4), (-205, 19.4), (-260, 16.4), (-310, 13.4), (-335, 12.7), (-352, 12.8), (-372, 13.6)]
HB = [(-98, 20.), (-127, 20.), (-141, 15.), (-313, 15.), (-343, 24.), (-372, 24.)]
xb = lambda y: smooth(XBb, y, 6) if -345 < y < -106 else lerp(XBb, y); xf = lambda y: smooth(XFb, y, 14) if -345 < y < -114 else lerp(XFb, y); hz = lambda y: smooth(HB, y, 4.5) if -365 < y < -110 else lerp(HB, y)
ys = np.r_[-98, -98.45, np.arange(-101, -345, -3.), np.arange(-345, -373, -4.)]
def bsec(y): k = .45*(y == -98); s = rsec(xb(y) + k, xf(y) - k, M - hz(y) + k, M + hz(y) - k, float(np.interp(y, [-330, -312, -142, -128], [2., 1.1, 1.1, 2.2]))); return np.c_[s[:, 0], np.full(len(s), y), s[:, 1]]
bl = loft([bsec(y) for y in ys]) + cyl(14, 4, 52, .5, y=AY)
prof = poly([(xf(y), y) for y in np.arange(-131, -331, -3.)] + [(xb(y), y) for y in np.arange(-329, -131, 3.)])
reg = prof.offset(-3.8, RC, 2., 32) ^ rect(-30, 30, -322, -134.5)
yn = [-134, -166, -196, -225, -252, -277, -300, -322]; node = [((xf(y) - 2 if i % 2 else xb(y) + 2), y) for i, y in enumerate(yn)]   # truss: diagonals meet on the flanges, shorter bays where the section is slimmer
CE = sorted(cells(reg, [(p, q, 2.6) for p, q in zip(node, node[1:])], 2.6), key=lambda c: -np.mean(c.to_polygons()[0][:, 1]))
bl -= both(pocket(reg, M + 12.4, M + 15, .8, .35))                                               # ribs stand 2.6 below the flanges
for i, c in enumerate(CE):
    bl -= both(pocket(c, M + 1.2, M + 12.4, 1.3, .4)); w = c.offset(-2.8, RC, 2., 32)
    if i not in (1, 4) and w.area() > 15: bl -= both(pocket(w, M - 1, M + 1.2, 0, .3, .4))
    if i == 4: g = np.mean(w.to_polygons()[0], 0); bl -= join([text(q, h, 1).translate((g[0] + 1.2, g[1] + dy, M + 1.08)) for q, h, dy in (('K04-302', 3., 2.4), ('7075-T6', 2.2, -2.))])
CLIP = [-100., -150., -205., -260., -310.]
for y0, y1 in zip(CLIP[1:], CLIP[2:]):                                                              # slots in front and back flange, either side of the web
    for ya, yb in ((y0 - 8, (y0 + y1)/2 + 2), ((y0 + y1)/2 - 2, y1 + 8)):
        for s in (-7.6, 7.6): q = rect(yb, ya, M + s - 2.8, M + s + 2.8, 2.75); q2 = q.offset(.4, RC, 2., 32); fl = ext(reg.offset(.3, RC), 0, 60); bl -= (along_x(q, -30, -4) + along_x(q, 4, 30)) - fl; bl -= along_x(q2, -30, -4) - ext(prof.offset(-.35, RC), 0, 60)
bl -= box(-14, 13.2, -126, -90, 13, 43, 2.)                                                          # socket of the knuckle tongue
bl -= hole(2.25, 0, 60) + hole(4., 45.2, 60) + hole(4., -4, 10.8); bl -= cyl(2., 0, 60, x=0, y=-112)
bl -= along_x(rect(-420, -347.6, 13.5, 42.5, 7.), -40, 40); bl -= box(-40, 40, -420, -358, 13.5, 42.5)   # fork: crotch, window between the legs of the Y, bearing bores
bl -= along_x(poly([(-326.5, M - 1.6), (-326.5, M + 1.6), (-343, M + 11), (-343, M - 11)]).offset(-1.2, RC, 2., 24).offset(1.8, RC, 2., 24), -40, 40); yw = poly([(-326.5, M - 1.6), (-326.5, M + 1.6), (-343, M + 11), (-343, M - 11)]).offset(-1.2, RC, 2., 24).offset(2.3, RC, 2., 24); bl -= along_x(yw, 12.3, 40) + along_x(yw, -40, -12.6)
for z in (47.,): bl -= moved(cyl(1.27, -7, 5), BX(-13., -338.5, z)); bl -= moved(cyl(4.4, 0, 4), BX(-12.8, -338.5, z))
p = poly([(8.6, -331), (9.4, -357), (4, -364.4), (-4.3, -364.4), (-9.6, -357), (-9, -331)]).offset(-2, RC, 2., 32).offset(2, RC, 2., 32) - strip((0, -325), (0, -370), 2.2)
bl -= ext(p, 49.2, 70) + ext(p, -14, 6.8)                                                            # cheek pockets, outer faces
bl -= (cyl(11, 0, 12.5) + cyl(9., 0, 60) + cyl(11, 43.5, 60) + turn([(0, 51.6), (10.99, 51.6), (11.5, 52.1), (0, 52.1)]) + turn([(0, 4.4), (10.99, 4.4), (11.5, 3.9), (0, 3.9)])).translate((0, AY, 0))
g_ = poly([(-23.4, -112.5), (-20.5, -111.6), (-20.5, -124.4), (-23.4, -123.5)]).offset(-.8, RC).offset(.8, RC)
for z in (14., 42.):                                                                                # rod lugs with gussets
    lug = circle(8., -31, -118, 48) + poly([(-31, -110.2), (-19, -107.5), (-15, -107.5), (-15, -128.5), (-19, -128.5), (-31, -125.8)])
    bl += ext(lug, z - 4.5, z + 4.5, .3) - box(-14, 20, -130, -100, z - 6, z + 6); bl -= cyl(5., z - 10, z + 10, x=-31, y=-118) + ext(g_, z + 2., z + 6) + ext(g_, z - 6, z - 2.)
for y in CLIP: bl -= moved(cyl(1.52, -8, 5), BX(xb(y), y, M)); bl -= moved(cyl(4.6, 0, 4), BX(xb(y) + .25, y, M))
GQ = [(-152., 9.), (-152., -9.), (-224., 8.6), (-224., -8.6), (-296., 8.), (-296., -8.)]               # guard studs (y, z - 28)
for y, z in GQ: bl -= moved(cyl(2.02, -6, 5), FX(xf(y), y, M + z)); bl -= moved(cyl(4.1, 0, 5), FX(xf(y) - .25, y, M + z))
# panel for the data plate on the front of the joint box; bare lands and spot faces (skimmed after anodising) are set 0.04 into the body
bl -= box(18.4, 30, -127.2, -101.4, 14., 42.); bl -= join([moved(cyl(.76, -1.7, 2), FX(18.4, -114.3 + y, M + z)) for y in (-10.1, 10.1) for z in (-11.2, 11.2)]) ; bl -= along_x(rect(-127.6, -101., 13.6, 42.4, 2.9), 19.35, 30)
land = (prof.offset(-1.25, RC, 2., 32) - prof.offset(-3.45, RC, 2., 32)) ^ rect(-30, 30, -311, -143)
LAND = [ext(c, M + 14.96, M + 15.001) for c in land.decompose()] ; LAND = join(LAND); LD = [EYE, at(0, 0, 2*M, rx=180)@np.diag([1, -1, 1, 1.])]
bl -= ext(land, M + 14.96, 45) + ext(land, 10, M - 14.96)
bl -= hole(3.95, 45.16, 46) + hole(3.95, 10, 10.84); ck = circle(13.3, n=64) - circle(11.6, n=64); bl -= (ext(ck, 51.96, 53) + ext(ck, 3, 4.04)).translate((0, AY, 0))
for z in (9., 47.): bl -= moved(cyl(1.55, 10.5, 16), at(0, AY, z, rz=30 if z > 28 else -20)@at(ry=90))
bl -= cyl(2.1, 20, 36, x=8.2, y=-166.); bl -= cyl(1.02, 25, 31, x=-11.5, y=-152.9) + cyl(1.02, 25, 31, x=5.2, y=-160.6)                    # grommet hole and two tapped holes for the amplifier
S.add('shin blade with ankle fork, milled from 7075 bar', 'al_grey', bl, why='H-section: flanges carry bending, the 2.4 mm web and diagonal ribs carry shear and torque')
S.add('bare datum land, front side', 'al_machined', LAND, why='skimmed after anodising: the blade lies on these lands while the bearing bores are cut')
S.add('bare datum land, back side', 'al_machined', ext(land, M - 15.001, M - 14.96))
S.add('bare spot face under joint screw', 'al_machined', ring(2.3, 3.93, 0, .04), [at(x, y, z) for x, y in JS for z in (45.16, 10.8)], why='no paint or oxide under a clamped head')
S.add('bare ring round fork bearing', 'al_machined', ext(ck, 0, .04), [at(0, AY, 51.96), at(0, AY, 4.)], why='faced with the bearing bore')
# ================================================================ 3. shank screws, joint screws, dowels, cap
tl = L.OUT_BOLTS['thread_len']; sl = 11.4
hexa = lambda af, z0, z1: cyl(af/math.sqrt(3), z0, z1, n=6)
KH = 3.3; kc = CrossSection([np.array([((4.72 if j % 2 else 4.52)*cos(3.6*j), (4.72 if j % 2 else 4.52)*sin(3.6*j)) for j in range(100)])])       # knurled head
sh = (ext(kc, .35, KH - .45) + turn([(0, 0), (4.3, 0), (4.5, .2), (4.5, KH - .4), (4.1, KH), (0, KH)], 48)) - hexa(4.6, 1.1, 5) - turn([(0, KH - .5), (2.55, KH - .5), (3.05, KH + .01), (0, KH + .01)], 32) - turn([(0, .75), (2.3, 1.12), (0, 1.12)], 24) + cyl(3., -sl, .01, .2) + cyl(2.05, -sl - .8, -sl + .01, n=20) + thread(5., -sl - tl, -sl - .5)
tw = [rng.uniform(0, 60) for _ in B]
S.add('shank screw, shoulder 6 x 11.4, M5', 'steel_black', sh, [at(x, y, Z1, rz=t) for (x, y), t in zip(B, tw)], saw=False, why='shoulder takes the torque in shear, thread only clamps')
pa = [math.degrees(math.atan2(y, x)) + q + rng.uniform(-8, 8) for (x, y), q in zip(B, (-38, 12, 40, -5, -30, 33, 4, -52, 25, -14))]
pr2 = np.random.default_rng(7)
def stroke(r0, r1, w):
    """one brush stroke along +x seen from above: about w wide, never quite straight, thinner where the brush lifts"""
    x = np.linspace(r0, r1, 26); u = (x - r0)/(r1 - r0); f = lambda k, a: sum(a/(q + 1)*np.sin(2*PI*((q + 1)*u*k + pr2.random())) for q in range(3)); c = pr2.uniform(-.25, .25) + (u - .3)*pr2.uniform(-.5, .5) + f(.8, .09); h = (w/2*pr2.uniform(.88, 1.12) + f(1.3, .05))*np.clip(np.minimum((u + .03)/.07, (1.03 - u)/.16), .25, 1)**.5
    return ext(np.vstack([np.c_[x, c - h], np.c_[x, c + h*pr2.uniform(.9, 1.1)][::-1]]), -4, 9)
def paint(T, a, prof_, head, body, up, r0, r1, w=1.):  # head skin and gap from a turned profile, the rest a 0.05 film on the body: one closed stroke
    k = moved(stroke(r0, r1, w), T@at(rz=a)); return ((k ^ moved(turn(prof_, 56), T)) + (k ^ body.translate((0, 0, up)))) - head - body
hp = ZT - Z1; PS = [(2.8, KH - .6), (4.4, KH - .6), (4.4, hp - .5), (5.45, hp - .5), (5.45, hp + .05), (4.95, hp + .12), (4.8, hp + .3), (4.8, KH - .38), (4.13, KH + .05), (2.8, KH + .05)]
for k, ((x, y), t, a) in enumerate(zip(B, tw, pa)):
    S.add(f'torque paint stroke, shank screw {k + 1}', 'paint_mark', paint(at(x, y, Z1), a, PS, moved(sh, at(x, y, Z1, rz=t)), kn, .05, 3.45 + pr2.uniform(0, .35), pr2.uniform(7.2, 9.)), why='one stroke from head to plate: a broken line would show a loosened screw')
S.add('burnished ring at the socket mouth', 'steel_plain', ring(3.06, 3.32, KH, KH + .02), [at(x, y, Z1) for x, y in B], saw=False, why='where the key has rubbed the black oxide off')
j4 = screw(4., 6.4, 'low'); JT = [(at(x, y, 45.2, rz=rng.uniform(0, 60)), DN(x, y, 10.8)) for x, y in JS]
S.add('joint screw M4 low head', 'steel_black', j4, [t for q in JT for t in q], saw=False, why='pulls the blade on to the knuckle tongue')
S.add('joint dowel 4 x 9', 'steel_ground', cyl(2., 0, 9, .4), [at(0, -112, 38.8), at(0, -112, 8.2)], saw=False, why='places the blade on the tongue without play')
PJ = [(1.6, 1.3), (3.98, 1.3), (3.98, 2.6), (4.3, 2.6), (4.3, 2.85), (3.88, 2.85), (3.88, 1.68), (3.4, 1.65), (1.6, 1.65)]
for k, (T, a) in enumerate(zip([t for q in JT for t in q], pr2.uniform(-70, 70, 8))): S.add(f'torque paint stroke, joint screw {k + 1}', 'paint_mark', paint(T, a, PJ, moved(j4, T), bl, .05 if k % 2 == 0 else -.05, 2.05, pr2.uniform(5.9, 7.2), .95))
S.add('thread insert M4 in the tongue', 'stainless', insert(4., 4.2), [at(x, y, 43.) for x, y in JS] + [DN(x, y, 13.) for x, y in JS], saw=False, why='steel thread in aluminium')
S.add('thread lock on shank screw', 'threadlock', ring(2.2, 2.56, 0, 1.2, .1), [at(x, y, Z1 - sl - 2.3) for x, y in B], saw=False)
S.add('cap O-ring', 'rubber', torus(11.25, .42, 60.02 + dT), why='seals the cap')
S.add('dust cap of the plate bore', 'al_black', (turn([(0, 59.2), (10.2, 59.2), (10.2, 59.6), (10.8, 59.6), (10.8, 60.4), (11.15, 60.4), (11.15, 60.6), (12.3, 60.6), (12.3, 61.5), (11.9, 61.9), (0, 61.9)]) - text('K04', 5, 1).translate((0, 1.2, 61.78)) - text('ZERO', 1.8, 1).translate((0, -5, 61.78))).translate((0, 0, dT)), why='keeps dirt out of the hollow shaft')
# ================================================================ 4. rod bushes, fork bearings, axle
fb = turn([(4., -5.1), (6.6, -5.1), (6.6, -4.5), (5., -4.5), (5., 0), (4., 0)], 40)
S.add('rod boss bush, flanged half', 'bronze', fb, [at(-31, -118, z, rx=r) for z in (14., 42.) for r in (0, 180)], why='bearing for the ankle actuator pins')
FK = [at(0, AY, 0), at(0, AY, 56, rx=180)]                                                             # both cheeks, mirrored
nn = 24; S.add('fork needle bush, drawn cup', 'bearing_steel', turn([(10.1, 6.2), (11, 6.2), (11, 12.5), (8.4, 12.5), (8.4, 12.1), (10.1, 12.1)], 56), FK, why='carries the ankle axle')
S.add('fork needle 2 x 5.4', 'bearing_steel', cyl(1.02, 6.5, 11.9, .15, n=12), [f@at(9.04*cos(a), 9.04*sin(a)) for f in FK for a in np.arange(nn)*360/nn], saw=False)
S.add('fork lip seal', 'rubber', turn([(8.02, 4.7), (8.5, 4.35), (10.98, 4.35), (10.98, 6.1), (9.2, 6.1), (9.2, 5.3), (8.02, 5.3)], 56), FK, why='keeps grease in and grit out')
S.add('ankle axle, hollow, ground', 'steel_ground', turn([(0, 46), (3.9, 44), (4., 4.4), (4.4, 4.), (7.6, 4), (8, 4.4), (8, 51.6), (7.6, 52), (0, 52)], 64).translate((0, AY, 0)) - cyl(1.52, 45.5, 53, y=AY), saw=False, why='the ankle turns on it')
S.add('axle end cap', 'al_machined', (turn([(0, 2.), (11.6, 2.), (12.2, 2.5), (12.2, 3.7), (7.4, 3.7), (7.4, 4.), (3.9, 4.), (3.9, 9), (0, 9)], 56) - cyl(1.7, 0, 20) - turn([(0, 1.9), (3.1, 1.9), (3.1, 2.1), (1.6, 3.7), (0, 3.7)], 28)).translate((0, AY, 0)), why='holds the axle along z')
S.add('axle cap screw M3', 'steel_black', screw(3., 10, 'csk'), [DN(0, AY, 2.05)], saw=False)
S.add('thrust washer 16 x 25 x 0.3', 'bronze', ring(8.05, 12.8, 13.5, 13.8, .05), FK, why='runs between fork cheek and cross piece')
gn = turn([(0, -2.6), (1.5, -2.6), (1.5, 0), (2.3, 0), (2.3, .9), (1.2, 1.1), (1., 1.6), (1.35, 2.), (1.2, 2.6), (.6, 2.9), (0, 2.9)], 20)
S.add('grease nipple', 'brass', gn, [at(0, AY, z, rz=a)@at(x=13.9, ry=90) for z, a in ((9., -20.), (47., 30.))], saw=False, why='greases the needle bush')
# ================================================================ 5. carbon guard
GY0, GY1, GT = -136., -313., 1.5
def gpt(y, t, o):
    a, b, cx = 17.6 + o, 13. + o, xf(y) + 3.4 - 13.; f = min(abs(t)/.72, 1.)*90; sg = 1 if t >= 0 else -1; x = cx + b*max(cos(f), 0)**(2/2.6); z = a*sin(f)**(2/2.6)*sg
    if abs(t) > .72: x -= 11*(abs(t) - .72)/.28
    return (x, y, M + z)
Ny, Nt = 60, 41; et = np.sin(np.linspace(-1, 1, Ny)*PI/2)*.9995; env = lambda e: .30 + .70*(1 - abs(e)**3.2)**(1/2.2)
yy = [GY0 + (GY1 - GY0)*(e + 1)/2 for e in et]; tt = [[u*env(e) for u in np.linspace(-1, 1, Nt)] for e in et]
def gsolid():
    V = [gpt(y, t, o) for o in (0., GT) for y, r in zip(yy, tt) for t in r]; n = Ny*Nt; I = lambda k, i, j: k*n + i*Nt + j; T = []
    for i in range(Ny - 1):
        for j in range(Nt - 1): a, b, c, d = I(0, i, j), I(0, i, j + 1), I(0, i + 1, j + 1), I(0, i + 1, j); T += [(a, b, c), (a, c, d), (a + n, c + n, b + n), (a + n, d + n, c + n)]
    E_ = [(i, 0) for i in range(Ny)] + [(Ny - 1, j) for j in range(1, Nt)] + [(i, Nt - 1) for i in range(Ny - 2, -1, -1)] + [(0, j) for j in range(Nt - 2, 0, -1)]
    for (i, j), (k, l) in zip(E_, E_[1:] + E_[:1]): a, b = I(0, i, j), I(0, k, l); T += [(a, b, b + n), (a, b + n, a + n)]
    m = mesh(V, T); m = m if m.volume() > 0 else mesh(V, [t[::-1] for t in T]); return m, np.array([(np.array(gpt(yy[i], tt[i][j], 0)) + np.array(gpt(yy[i], tt[i][j], GT)))/2 for i, j in E_])
gd, edge = gsolid()
def gfull(o): return loft([[gpt(y, t, o) for t in np.linspace(-1, 1, 41)] for y in np.linspace(GY0 + 4, GY1 - 4, 40)])
gi, go = gfull(0.), gfull(GT)
for y, z in GQ: gd -= moved(cyl(2.3, -5, 9), FX(xf(y), y, M + z))
slot = [(-176., 0.), (-200., 0.), (-248., 0.), (-272., 0.)]
for y, z in slot: gd -= moved(ext(rect(-2.4, 2.4, -8.5, 8.5, 2.35), -4, 12), FX(xf(y), y, M + z))
gm = gfull(GT - .09); gp = gfull(GT + .05)
for k in range(9):                                                                                 # hairline scratches where a shin meets a table edge
    y, a, l = rng.uniform(-300, -205), rng.uniform(-28, 28), rng.uniform(5, 15); gd -= moved(box(-l/2, l/2, -.09, .09, -3, 12), FX(xf(y), y, M + rng.uniform(-13, 13))@at(rz=a + 8)) - gm
an = math.degrees(math.atan((xf(-252) - xf(-192))/60.))
tx = moved(text('K04  LEFT SHIN', 4.4, 20), at(xf(-222) - 13.6, -222, M + 8, rz=90 - an)) + moved(text('K04  LEFT SHIN', 4.4, 20), at(xf(-222) - 13.6, -222, M - 8, rx=180)@at(rz=-90 + an)); pr = tx ^ (gp - go)
S.add('print on the guard', 'silk', pr, why='left and right guards differ')
S.add('shin guard, twill carbon', 'carbon', gd, why='takes knocks so that the milled blade does not')
S.add('guard edge trim', 'rubber', sweep(edge, 1.55, 10, closed=True) - gd, why='hides the cut edge, stops rattle')
for k, (y, z) in enumerate(GQ[::2]):
    P = [(xf(y), y, M + z), (xf(y), y, M - z)]; x0 = P[0][0]
    for j, q in enumerate(P):
        nm = f'{k + 1}{"ab"[j]}'; S.add(f'guard stand-off {nm}', 'al_machined', (moved(cyl(4., -.25, 8) - cyl(1.9, 1., 9), FX(*q)) + moved(cyl(2., -5, 0, .3), FX(*q))) ^ (gi + box(-20, x0 + .5, -400, 0, 0, 60)))
        S.add(f'guard cup washer {nm}', 'plastic_black', moved(turn([(2.1, 1.5), (5.6, 1.5), (5.6, 4.4), (5.2, 4.9), (2.1, 4.9)], 36), FX(*q)) - go)
qt = turn([(0, 1.2), (1.85, 1.2), (1.85, 4.9), (4.4, 4.9), (4.4, 5.6), (3.7, 6.3), (0, 6.3)], 36) - box(-.6, .6, -3.6, 3.6, 5.3, 7)
S.add('quarter-turn stud', 'stainless', qt, [FX(xf(y), y, M + z)@at(rz=rng.uniform(-12, 12)) for y, z in GQ], saw=False, why='guard comes off without a tool set')
# ================================================================ 6. buffers, clips, ties
S.add('flexion buffer', 'rubber', turn([(0, .8), (4.9, .8), (5.1, 1.2), (4.8, 7.3), (3.9, 8.3), (0, 8.8)], 40), [BX(-17.7, y, z) for y, z in BUF], why='meets the back flange of the thigh at full bend')
S.add('buffer plate and stud M4', 'steel_plain', cyl(5.2, 0, .8, .15) + thread(4., -8.5, 0), [BX(-17.7, y, z) for y, z in BUF])
LH = 6.25                                                                                         # cable centre above the spot face (harness: r 2.4)
al = np.linspace(-20, 200, 26); lp = np.array([(-1.6, 1.45), (1.6, 1.45), (3.0, 2.2), (3.25, 3.6)] + [(2.93*cos(a), LH + 2.93*sin(a)) for a in al] + [(-3.25, 3.6), (-3.0, 2.2)]); lp3 = np.c_[lp[:, 0], np.zeros(len(lp)), lp[:, 1]]
tie = lambda w, h: sweep(lp3, 1, closed=True, flat=(w, h))
tb = tie(2.4, .9); tb = tb if tb.bounding_box()[4] < 1.4 and tb.bounding_box()[4] > 1. else tie(.9, 2.4)
sd = box(-3.1, 3.1, -4.4, 4.4, 0, 5.2, 1., .25) - moved(cyl(2.42, -9, 9), at(0, 0, LH, rx=90)) - box(-9, 9, -1.4, 1.4, 1., 1.95) - cyl(1.65, -1, 9) - cyl(3.05, 1.0, 9) - tie(2.7, 1.1) - tie(1.1, 2.7)
CP = [BX(xb(y) + .25, y, M) for y in CLIP[1:]]; CP2 = [c@at(y=rng.uniform(-.15, .15), rz=0 if k % 2 else 180) for k, c in enumerate(CP)]
S.add('loom saddle', 'plastic_black', sd, CP, why='carries the ankle loom down the back between the actuators')
S.add('saddle screw M3', 'steel_black', screw(3., 7, 'csk'), [c@at(z=1.) for c in CP], saw=False)
S.add('saddle tie', 'tie', tb, CP2, saw=False, why='holds the cable down in its saddle')
hd = box(-2.1, 2.1, -1.8, 1.8, LH + 3.36, LH + 5.7, .5, .25); S.add('saddle tie head', 'tie', hd, CP2, saw=False)
for k, c in enumerate(CP2): q = rng.uniform(.8, 2.2); S.add(f'saddle tie tail {k + 1}', 'tie', box(-.45, .45, -1.2, 1.2, LH + 5.7, LH + 5.7 + q), [c@at(x=rng.uniform(-.5, .5))], saw=False)
# ================================================================ 7. strain bridge on the web, amplifier, pigtail into the loom
zf, zb = M + 1.2, M - 1.2; GP = [at(-8., -157.6, zb, rx=180)@at(rz=45), at(-8., -175.4, zb, rx=180)@at(rz=-45)]
gr = join([box(-3.6, 1.9, -1.9 + .42*j, -1.72 + .42*j, .05, .1) for j in range(10)] + [box(1.75 if j % 2 else -3.6, 1.9 if j % 2 else -3.45, -1.9 + .42*j, -1.3 + .42*j, .05, .1) for j in range(9)] + [box(1.85, 4.4, -1.9, -.5, .05, .1), box(1.85, 4.4, .5, 2.06, .05, .1)])
S.add('strain gauge carrier', 'kapton', box(-5.2, 5.2, -3., 3., 0, .06, .5), GP, why='measures shank torque for the balance controller')
S.add('strain gauge foil', 'copper_bare', gr, GP); S.add('strain gauge solder', 'solder', turn([(0, 0), (.65, 0), (.5, .3), (.2, .45), (0, .48)], 16), [g@at(x, y, .09) for g in GP for x, y in ((3.4, -1.2), (3.3, 1.3))])
S.add('gauge cover coat', 'varnish', ext(rect(-4.6, 1.6, -2.6, 2.8, 1.2), .1, .22), GP, why='keeps damp off the gauge')
TB = at(1.6, -166.4, zb, rx=180)@at(rz=90); S.add('bondable terminal strip', 'fr4', box(-3.4, 3.4, -1.3, 1.3, 0, .5, .3), [TB]); TX = [-2.4, -.8, .8, 2.4]
S.add('terminal pad with solder', 'solder', turn([(0, .5), (.62, .5), (.5, .8), (.2, 1.), (0, 1.02)], 16), [TB@at(x) for x in TX])
wp = lambda T, *q: (T@np.array([*q, 1.]))[:3]; GH = np.array([8.2, -166., zb])
for k, (nm, mat) in enumerate((('red', 'wire_red'), ('white', 'wire_white'), ('blue', 'wire_blue'), ('yellow', 'wire_yellow'))):
    g = GP[k//2]; a = wp(g, 3.4, (-1.2, 1.3)[k % 2], .4); tk = TX[k]; b = wp(TB, tk, .45, .85)
    m1 = a + (b - a)*.35 + (rng.uniform(-.4, .4), rng.uniform(-.6, .6), -1.5); m2 = a + (b - a)*.75 + (0, 0, -1.3)
    S.add(f'gauge wire {nm}', mat, sweep(spline([a, m1, m2, b], 7), .24, 7))
    b2 = wp(TB, tk, 0, .85) + (.5, 0, 0); c = GH + (-.55 + 1.1*(k % 2), (.55 if b2[1] > GH[1] else -.55), 0); e = np.array([2.0, -166. + 1.4*(1.5 - k), zf + 3.6])
    S.add(f'bridge wire {nm}', mat, sweep(spline([b2, b2 + (1.6, 0, -.9), c + (-.8, 0, -2.6 - .25*k), c + (0, 0, -.6), c + (0, 0, 2.6), c + (-.5, 0, 5.2), np.array([5.2, (e[1] + c[1])/2, e[2] + 1.1 + .2*k]), e], 7), .32, 8))
S.add('web grommet', 'rubber', turn([(1.35, -2.1), (3., -2.1), (3., -1.22), (2.08, -1.22), (2.08, 1.22), (3., 1.22), (3., 2.1), (1.35, 2.1)], 28).translate((8.2, -166., M)), why='wires do not chafe on the web')
bs = rect(-14.3, 2.8, -175.5, -156.6, 1.4); am = ext(bs, zf, zf + 6.4, .25) + ext(CrossSection.batch_hull([circle(2.4, -11.5, -152.9), rect(-13.9, -8.5, -158, -157)]) + CrossSection.batch_hull([circle(2.4, 5.2, -160.6), rect(1, 2, -164, -157.4)]), zf, zf + 1.6, .15)
LS = [(-12.7, -158.2), (1.2, -158.2), (-12.7, -173.9), (1.2, -173.9)]
am -= cyl(1.15, 20, 50, x=-11.5, y=-152.9) + cyl(1.15, 20, 50, x=5.2, y=-160.6) + join([cyl(.8, zf + 3, 50, x=x, y=y) for x, y in LS]) + box(1.2, 4, -168.9, -163.1, zf + 2.6, zf + 4.6, .6) + box(-11.2, -4.8, -176, -171.8, zf + 1.6, zf + 5.2)
S.add('bridge amplifier housing', 'al_black', am, why='amplifies the strain bridge beside the gauges')
lid = ext(bs.offset(-.15, RC), zf + 6.4, zf + 7.4, .2) - join([turn([(0, 0), (.82, 0), (.82, .5), (1.55, 1.02), (0, 1.02)], 20).translate((x, y, zf + 6.39)) for x, y in LS]) - moved(join([text('BRIDGE AMP', 1.7, .4).translate((0, 1.6, 0)), text('K04-318', 1.7, .4).translate((0, -1.6, 0))]), at(-5.7, -166.2, zf + 7.3, rz=-90))
S.add('amplifier lid', 'al_clear', lid); S.add('lid screw M1.6', 'stainless', screw(1.6, 3., 'csk'), [at(x, y, zf + 7.38, rz=rng.uniform(0, 60)) for x, y in LS], saw=False)
S.add('amplifier screw M2', 'steel_black', screw(2., 4.2), [at(-11.5, -152.9, zf + 1.6), at(5.2, -160.6, zf + 1.6)], saw=False)
S.add('wire inlet seal', 'rubber', box(1.25, 3.1, -168.85, -163.15, zf + 2.65, zf + 4.55, .5) - join([sweep([(-1, -166 + 1.4*j, zf + 3.6), (5, -166 + 1.4*j, zf + 3.6)], .33, 8) for j in (-1.5, -.5, .5, 1.5)]))
S.add('4-way socket', 'plastic_white', box(-11.1, -4.9, -177.6, -171.9, zf + 1.7, zf + 5.1, .4) - box(-10.5, -5.5, -178, -173, zf + 2.2, zf + 4.6)); S.add('4-way plug', 'plastic_white', box(-10.4, -5.6, -181.6, -173.4, zf + 2.3, zf + 4.5, .3) + box(-8.8, -7.2, -180.6, -175.8, zf + 4.4, zf + 5.6, .2) ^ box(-12, -4, -190, -170, zf, zf + 5.6))
cc = lambda y: np.array([xb(y) - 6., y, M]); zp = zf + 3.4
pg = spline([(-8, -180.8, zp), (-8, -183.4, zp + .5), (-10.6, -186., zp + 1.9), (-15, -186.8, 35.4), (-19.6, -187., 34.9), (-22.3, -188.8, 32.4), cc(-191.6) + (.4, 0, 2.9), cc(-195.) + (.2, 0, 2.2)], 8)
S.add('amplifier cable', 'wire_black', sweep(pg, 1.15, 12), saw=False, why='takes the torque signal into the ankle loom')
S.add('cable band, printed', 'label', sweep(pg[18:25], 1.32, 12) - sweep(pg[14:29], 1.16, 12))
YB = np.linspace(-189.2, -199., 13); core = sweep([cc(y) for y in np.linspace(-184, -204, 21)], 2.42, 16)
S.add('branch boot', 'heatshrink', sweep([cc(y) + (0, 0, .5*math.exp(-((y + 193)/3.)**2)) for y in YB], [2.7 + .8*math.exp(-((y + 193)/3.)**2) for y in YB], 20) - core - sweep(pg, 1.16, 12), why='seals the branch and relieves the pull')
# data plate on the front of the joint box
LB = np.array([[0, 0, 1, 18.4], [0, 1, 0, -114.3], [-1, 0, 0, M], [0, 0, 0, 1.]])
S.add('data plate', 'label', box(-12.7, 12.7, -11.6, 11.6, 0, .3, 1.2, .05), [LB]); S.add('data plate print', 'plastic_black', join([text(q, h, .03).translate((x, y, .3)) for q, h, x, y in (('LEFT SHANK', 2.7, 0, 7.), ('KNEE 04', 3.6, -1.4, 1.6), ('K04-300', 2.1, -4.4, -3.4), ('S/N 004', 2.1, -4.4, -7.2))] + [box(-10.6, 10.6, 4.2, 4.45, .3, .33)] + [box(3.6 + .8*i, 4.4 + .8*i, -8.6 + .8*j, -7.8 + .8*j, .3, .33) for i in range(9) for j in range(9) if i == 0 or j == 0 or (i == 8 and j % 2) or (j == 8 and i % 2) or rng.random() < .45]), [LB])
S.add('data plate drive rivet', 'stainless', turn([(0, -1.6), (.75, -1.6), (.75, 0), (1.25, 0), (1.15, .3), (.7, .6), (0, .7)], 18).translate((0, 0, .3)), [LB@at(x, y) for x in (-11.2, 11.2) for y in (-10.1, 10.1)], saw=False)
# guide for the ankle sensor cable, standing off the back of the fork
cp = spline([(-26.8, -330, 44.95), (-26.6, -340, 46.35), (-25.6, -350, 48.4)], 8); gd2 = join([Manifold.hull(moved(box(-3.2, 3.2, -4., 4., 0, 1.6, 1.), BX(-12.8, -338.5, 47)) + moved(box(-2.2, 2.2, -2.6, 2.6, 0, 3.), BX(-12.8, -338.5, 47))), Manifold.hull(moved(box(-1.6, 1.6, -4., -1.2, 0, 3), BX(-12.8, -338.5, 47)) + sweep([(-24, -341.6, 46.5), (-24, -339.2, 46.2)], 1.3, 12)), sweep(cp[6:11], 2.3, 18)])
gd2 -= sweep(cp, 1.06, 14) + moved(cyl(1.35, -1, 20) + cyl(2.6, 2., 20), BX(-12.8, -338.5, 47)) + moved(box(-.35, .35, -8, 8, 0, 6), at(-26.6, -340, 46.4, ry=-60))
S.add('stand-off guide for the ankle sensor cable', 'plastic_black', gd2, why='keeps the cable off the rod end'); S.add('guide screw M2.5', 'steel_black', screw(2.5, 7, 'low'), [BX(-14.8, -338.5, 47)], saw=False)
S.save()
