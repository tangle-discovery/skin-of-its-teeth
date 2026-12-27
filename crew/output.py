"""Output: titanium carrier 2, output flange, crossed roller bearing (60 x 76 x 8, full complement, sealed), centre tube.  Runs alone:  python crew/output.py"""
from kit import *
import layout as L
S = Sub('output'); rng = np.random.default_rng(208)
MID5 = [36., 108., 180., 252., 324.]; M5 = L.OUT_BOLTS['angles']; RB = 25.; RS = 18.8; TOP = 56.22; F0 = 54.22; CT = 54.17; ZERO = 90.; PL = L.GEAR2['planets_deg']; A2 = L.GEAR2['a']
xy = lambda r, a: (r*cos(a), r*sin(a))
# ---------------------------------------------------------------- tools of this file
def cone(r0, r1, z0, z1, x=0, y=0, n=None): return turn([(0, z0), (r0, z0), (r1, z1), (0, z1)], n or seg(max(r0, r1))).translate((x, y, 0))
def bevel(cs, z0, z1, c0=.25, c1=.25, eps=.012):
    """extrude with a true flat chamfer at both ends (every contour lofted to its own inset)"""
    cs = cs.simplify(eps); C = [np.asarray(q, float) for q in cs.to_polygons()]; V, T = [], []; base = 0; caps0, caps1 = [], []; O = []
    for q in C:
        n = len(q); a = q - np.roll(q, 1, 0); b = np.roll(q, -1, 0) - q; na = np.c_[-a[:, 1], a[:, 0]]/np.linalg.norm(a, axis=1)[:, None]; nb = np.c_[-b[:, 1], b[:, 0]]/np.linalg.norm(b, axis=1)[:, None]; m = na + nb; m /= np.maximum((m*nb).sum(1), .35)[:, None]
        lay = [(q + m*c0, z0), (q, z0 + c0), (q, z1 - c1), (q + m*c1, z1)]; O.append((base, n))
        for p, z in lay: V.append(np.c_[p, np.full(n, z)])
        for k in range(3):
            for i in range(n): j = (i + 1) % n; A, B, D, F = base + k*n + i, base + k*n + j, base + (k + 1)*n + j, base + (k + 1)*n + i; T += [(A, B, D), (A, D, F)]
        base += 4*n; caps0.append(lay[0][0]); caps1.append(lay[3][0])
    idx = lambda k: np.concatenate([b + k*n + np.arange(n) for b, n in O])
    t0 = np.asarray(mf.triangulate(caps0)); t1 = np.asarray(mf.triangulate(caps1)); T += [tuple(t) for t in idx(0)[t0][:, ::-1]] + [tuple(t) for t in idx(3)[t1]]
    return mesh(np.vstack(V), T)
def loft(cs, prof, eps=.012):
    """a cross-section carried up through [(outset, z), ...]: fillets at the feet of webs, chamfers"""
    cs = cs.simplify(eps); V, T = [], []
    for q in cs.to_polygons():
        q = np.asarray(q, float); n = len(q); a = q - np.roll(q, 1, 0); b = np.roll(q, -1, 0) - q; na = np.c_[a[:, 1], -a[:, 0]]/np.linalg.norm(a, axis=1)[:, None]; nb = np.c_[b[:, 1], -b[:, 0]]/np.linalg.norm(b, axis=1)[:, None]; m = na + nb; m /= np.maximum((m*nb).sum(1), .35)[:, None]
        P = [q + m*d for d, z in prof]; K = len(prof); W = np.vstack([np.c_[u, np.full(n, z)] for u, (d, z) in zip(P, prof)]); i = np.arange(n); j = (i + 1) % n; F = [np.r_[np.c_[k*n + i, k*n + j, (k + 1)*n + j], np.c_[k*n + i, (k + 1)*n + j, (k + 1)*n + i]] for k in range(K - 1)]
        F += [np.asarray(mf.triangulate([P[0]]))[:, ::-1], np.asarray(mf.triangulate([P[-1]])) + (K - 1)*n]; T.append(mesh(W, np.vstack(F)))
    return join(T)
def flare(r, z, f, k=6, up=1, n=None):
    """concave fillet of radius f at the foot of a round boss of radius r standing on the plane z (up=-1: hanging under it)"""
    A = np.linspace(0, 90, k + 1); P = [(r - .3, z - .05*up)] + [(r + f, z - .05*up)] + [(r + f - f*sin(a), z + up*(f - f*cos(a))) for a in A] + [(r - .3, z + up*f)]; return turn(P if up > 0 else P[::-1], n or seg(r))
def inflare(r, z, f, k=6): A = np.linspace(0, 90, k + 1); return turn([(r + .3, z - .05), (r + .3, z + f)] + [(r - f + f*sin(a), z + f - f*cos(a)) for a in A[::-1]] + [(r - f, z - .05)])
def arc_text(s, size, r, a, h, z, sp=1.12, inward=False):
    """letters standing on a circle of radius r, middle of the word at angle a; read from outside the unit"""
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    fp = FontProperties(family='DejaVu Sans', weight='bold'); w = [TextPath((0, 0), c, size=size, prop=fp).get_extents().width if c != ' ' else size*.35 for c in s]; w = [max(v, size*.22) for v in w]; gap = size*.16; tot = sum(w) + gap*(len(s) - 1); x = -tot/2; o = []
    for c, v in zip(s, w):
        if c != ' ':
            t = math.degrees((x + v/2)/r); hgt = TextPath((0, 0), '0', size=size, prop=fp).get_extents().height; b = TextPath((0, 0), c, size=size, prop=fp).get_extents(); dy = (b.y0 + b.y1)/2 - hgt/2; g = text(c, size, h, z)
            o.append(g.rotate((0, 0, 180)).translate((0, r - dy, 0)).rotate((0, 0, a - 90 + t)) if inward else g.translate((0, r + dy, 0)).rotate((0, 0, a - 90 - t)))
        x += v + gap
    return join(o)
# ================================================================ carrier 2, titanium
C = cad('stage2.carrier'); web = C.slice(39.).offset(-.45, mf.JoinType.Round, 2., 28).offset(.45, mf.JoinType.Round, 2., 28); fA = np.linspace(0, 90, 6); fw = .45
C = C - ring(0.001, 40, 33.5, 45.) + loft(web, [(fw, 33.48)] + [(fw - fw*sin(a), 33.5 + fw - fw*cos(a)) for a in fA] + [(fw - fw*cos(a), 45. - fw + fw*sin(a)) for a in fA] + [(fw, 45.02)]); FL = 48.; holes = []; add = []
for a in M5: x, y = xy(RB, a); add += [flare(4.7, FL, .8).translate((x, y, 0))]
for a in MID5: x, y = xy(RS, a); add += [flare(3., FL, .8).translate((x, y, 0))]
add += [inflare(28.42, FL, .9)]
DOW = [36., 180.]; RD = 25.6
for a in DOW: x, y = xy(RD, a); add += [cyl(2.1, 46.5, CT, x=x, y=y)]
C = C + (join(add) ^ ring(0.01, 30., 46.2, CT))
for a in M5:
    x, y = xy(RB, a); holes += [cyl(3., 49.67, 55, x=x, y=y, n=72), cyl(2.9, 46.2, 49.7, x=x, y=y, n=48), cone(2.99, 3.35, CT - .3, CT + .06, x, y, 72)]
for a in MID5: x, y = xy(RS, a); holes += [cyl(1.522, 46.2, 55, x=x, y=y, n=32), cone(1.5, 1.86, CT - .3, CT + .06, x, y, 32)]
for a in DOW: x, y = xy(RD, a); holes += [cyl(1., 50.9, 55, x=x, y=y, n=28), cone(1., 1.24, CT - .2, CT + .04, x, y, 28)]
for a in PL: x, y = xy(A2, a); holes += [cone(5., 5.32, FL - .25, FL + .07, x, y, 64) - cyl(4.99, 40, 60, x=x, y=y, n=64), cone(3.82, 3.5, 30.44, 30.76, x, y, 48)]                         # pin holes: lead-in at both ends
edge = lambda r, z, c, s: turn([(r + .5, z - s*.01), (r + .5, z + s*(c)), (r + .001, z + s*c), (r - c - .01, z - s*.01)][::(1 if s < 0 else 1)])
def brk(r, z, c, up):
    """breaks an outer edge of radius r at height z; up=True: the part lies below z"""
    return turn([(r - c, z), (r + .02, z - c - .02), (r + 1, z - c - .02), (r + 1, z + .5), (r - c, z + .5)]) if up else turn([(r - c, z), (r - c, z - .5), (r + 1, z - .5), (r + 1, z + c + .02), (r + .02, z + c + .02)])
holes += [brk(31.6, 45., .3, False), brk(26.44, 30.5, .3, False), brk(26.44, 33.5, .25, True), turn([(28.4 - .3, CT + .1), (28.4 - .3, CT), (28.42, CT - .28), (28.72, CT), (28.72, CT + .1)]) - join([cyl(4.72, 40, 60, x=xy(RB, a)[0], y=xy(RB, a)[1]) for a in M5] + [cyl(2.12, 40, 60, x=xy(RD, a)[0], y=xy(RD, a)[1]) for a in DOW])]
holes += [brk(30., CT, .22, True), cone(13.2, 12.9, 30.49, 30.8), cone(12.88, 13.12, 33.27, 33.52)]
holes += [ring(30.02, 31.7, 46.05, 46.3)]                                                                          # seat of the shim under the inner ring
holes += [turn([(29.3, 49.1), (30.1, 49.1), (30.1, 50.4), (29.3, 50.4)])]                                           # O-ring groove in the spigot
# engraving on the milled floor, seen through the bore of the flange
ENG = .1; f1 = arc_text('K04-208  Ti-6Al-4V', 1.9, 8.6, 90, 1, FL - ENG); f2 = arc_text('CARRIER 2  A', 1.6, 9.2, 270, 1, FL - ENG, inward=True); holes += [f1, f2]
rings = join([ring(r - .06, r + .06, FL - .05, FL + 1) for r in (3.4, 5.6)]); holes += [rings]
free = circle(28.4) - C.slice(48.4); paths = CrossSection()
for d in (1.9, 3.9, 5.9): k = free.offset(-d, mf.JoinType.Round, 2., 24); paths += k - k.offset(-.09, mf.JoinType.Round, 2., 24)
holes += [(paths - circle(11.)).extrude(1).translate((0, 0, FL - .035))]                                             # where the end mill went round the bosses
holes += [cone(.05, .75, FL - .6, FL, n=24)]                                                                        # centre hole of the lathe
dm = np.random.default_rng(4).random((12, 12)) < .5; dm[:, 0] = True; dm[0, :] = True; dm[-1, :] = np.arange(12) % 2 == 0; dm[:, -1] = np.arange(12) % 2 == 0; DM = join([box(.26*i - 1.56 + .01, .26*i - 1.3 - .01, .26*j - 1.56 + .01, .26*j - 1.3 - .01, FL - ENG, FL + 1).translate((-4.6, -1.2, 0)) for i in range(12) for j in range(12) if dm[j, i]]); sn = text('04-0017', 1.25, 1, FL - ENG).translate((2.6, -1.2, 0)); holes += [DM, sn]
rear = arc_text('K04-208', 1.7, 14.6, 90, 1, 30.5 - .9, inward=True).mirror((1, 0, 0)); holes += [rear] + [text(str(i + 1), 1.7, 1).mirror((1, 0, 0)).translate((0, 0, 29.6)).rotate((0, 0, a - 90)).translate((*xy(24.35, a), 0)) for i, a in enumerate(PL)]
dim = [cone(.9, .05, 30.49, 31.1, *xy(24.4, a), 24) for a in (31., 43.)]; holes += dim                                 # two drilled spots: balance
gh = np.random.default_rng(5); mark = [text(str(i + 1), 1.7, 1, FL - ENG).rotate((0, 0, a - 90)).translate((*xy(11.9, a), 0)) for i, a in enumerate(PL)]
hand = [text('ABAAB'[i], 1.25, 1, FL - .06).rotate((0, 0, a - 90 + gh.uniform(-14, 14))).translate((*xy(12. + gh.uniform(-.2, .2), a + 9. + gh.uniform(-1, 1)), 0)) for i, a in enumerate(PL)]; holes += hand        # size group of each pin, written by hand
RIM = join([wrap(text(t, 1.05, 1.).translate((0, 32., -.08)), 26.44).rotate((0, 0, a)) for t, a in (('K04-208   04-0017', -66.), ('K04-208   04-0017', 114.))]); TIM = join([box(26.34, 28, -.09, .09, 31.1, 32.9).rotate((0, 0, a)) for a in PL]); holes += [RIM, TIM]; holes += [join(mark)]
C = C - join(holes); C = max(C.decompose(), key=lambda m: m.volume())
ETCH = (join([f1, f2, *mark, DM, sn]) ^ cyl(20, FL - ENG, FL - .03)) + (join(hand) ^ cyl(20, FL - .06, FL - .02)) + (RIM ^ ring(20, 26.41, 30, 34, n=160))
S.add('laser marks of the carrier', 'steel_black', ETCH, saw=False, why='part number, material, pin numbers, data code')
S.add('carrier 2 with output spigot', 'ti', C, saw=False, why='carries the five planet pins and turns the shank; one piece of Ti-6Al-4V')
# thread inserts
INS = helix(2.72, .2, .8, 3.1, 46.5, n=7, k=20); INS = INS + sweep([(2.72, 0, 46.5), (1.9, .05, 46.42)], .17, 6)
INS = helix(2.72, .2, .8, 3.6, 46.45, n=7, k=20)
S.add('thread insert M5', 'stainless', INS, polar(10, RB, angles=M5), saw=False, why='steel thread for the shank screws, titanium would seize')
# ================================================================ output flange
sec = cad('output').slice(54.3); sec = CrossSection([max((np.asarray(p) for p in sec.to_polygons()), key=lambda p: abs(poly(p).area()))])       # outside contour only
sec = circle(31.9, n=160) - CrossSection()
wo = math.pi/5 - max((3 + 2.2)/25 + (3 + 2.4)/25, 3.8/18.8); wo = math.degrees(wo)
win = sum((poly([(r*cos(a), r*sin(a)) for r, a in [(12., q - wo), *[(28.1, q + t) for t in np.linspace(-wo, wo, 17)], (12., q + wo)]]) for q in PL), CrossSection())
body = circle(31.9, n=160) - circle(15., n=96) - win
body = body.offset(1.2, mf.JoinType.Round, 2., 32).offset(-1.2, mf.JoinType.Round, 2., 32) ^ circle(31.9, n=160); body = body.offset(-.5, mf.JoinType.Round, 2., 32).offset(.5, mf.JoinType.Round, 2., 32)
body = body - sum((circle(3.1, *xy(RB, a), n=72) for a in M5), CrossSection())
O = bevel(body, F0, TOP, .2, .25)
HZ = TOP - .05; cut = []                                                                                           # plane of the screw heads
for a in MID5: x, y = xy(RS, a); cut += [cyl(1.6, 50, 60, x=x, y=y, n=32), cone(1.515, 2.80, HZ - 1.56, HZ - .18, x, y, 40), cyl(2.80, HZ - .19, 60, x=x, y=y, n=40), cone(2.80, 3.0, TOP - .15, TOP + .05, x, y, 40)]
for a in DOW: x, y = xy(RD, a); cut += [cyl(1., 50, 60, x=x, y=y, n=28), cone(1., 1.25, TOP - .2, TOP + .05, x, y, 28)]
def tick(r0, r1, w, h, z): return box(r0, r1, -w/2, w/2, z, z + h)
T5 = [a for a in np.arange(0, 360, 5) if a % 10 and a != ZERO]; T10 = [a for a in np.arange(0, 360, 10) if a % 30 and a != ZERO]; T30 = [a for a in np.arange(0, 360, 30) if a != ZERO]; GR = .12
for A, r0 in ((T5, 30.5), (T10, 30.15), (T30, 29.8)): cut += [tick(r0, 31.45, .2, 1, TOP - GR).rotate((0, 0, a)) for a in A]
num = lambda a: str(int((a - ZERO + 180) % 360 - 180)).replace('-180', '180')
nums = {a: arc_text(num(a), 1.35, 28.95, a, .1, TOP - GR) for a in np.arange(0, 360, 30)}; cut += [m.scale((1, 1, 1)).translate((0, 0, 0)) + m.translate((0, 0, .06)) for m in nums.values()]
cut += [tick(29.75, 31.6, .5, 1, TOP - GR).rotate((0, 0, ZERO))]
LUG = []
for a, s in ((108., 'K04'), (252., '210'), (324., 'OUT')): LUG += [text(s, 1.35, 1, TOP - .1).rotate((0, 0, a - 90 + (180 if a > 180 else 0))).translate((*xy(26.6, a), 0))]
cut += LUG
O = O - join(cut)
S.add('output flange', 'al_grey', O, saw=False, why='clamps the inner ring and gives the shank a flat face')
S.add('degree mark, 5', 'silk', tick(30.52, 31.43, .17, .09, TOP - GR), polar(1, angles=T5), saw=False, why='white fill of the engraved scale')
S.add('degree mark, 10', 'silk', tick(30.17, 31.43, .17, .09, TOP - GR), polar(1, angles=T10), saw=False)
S.add('degree mark, 30', 'silk', tick(29.82, 31.43, .17, .09, TOP - GR), polar(1, angles=T30), saw=False)
S.add('degree numbers', 'silk', join([m.scale((1, 1, .9)) if False else m ^ cyl(40, TOP - GR, TOP - .03) for m in nums.values()]), saw=False, why='output angle, counted from the straight leg')
S.add('flange lettering', 'silk', join(LUG) ^ cyl(40, TOP - .1, TOP - .03), saw=False, why='part number and side')
S.add('zero line', 'wire_red', tick(29.77, 31.58, .46, .1, TOP - GR), polar(1, angles=[ZERO]), saw=False, why='red: zero of the output against the mark on the housing')
SC = screw(3, 8, 'csk')
SCREWS = [at(*xy(RS, a), HZ, rz=a + t) for a, t in zip(MID5, rng.uniform(0, 60, 5))]
S.add('flange screw M3x8 countersunk', 'steel_black', SC, SCREWS, saw=False, why='holds the flange until the shank is bolted on')
S.add('dowel 2x5', 'steel_ground', cyl(1., 51., 56.0, .18, n=28) - cyl(.35, 55.3, 57, n=12), polar(1, RD, angles=DOW), saw=False, why='sets the flange to the carrier so that the scale stays true')
# ================================================================ crossed roller bearing
rm, zc, q = 34., 50.2, 1.9; e = q*math.sqrt(2); lipI, lipO = 33.5, 34.5; z0, z1 = 46.2, 54.2
gi = [(lipI, zc - (e - .5)), (rm - e + .25, zc - .25), (rm - e - .12, zc - .22), (rm - e - .12, zc + .22), (rm - e + .25, zc + .25), (lipI, zc + (e - .5))]                                  # vee with a grinding relief in its bottom
IN = turn([(30.3, z0), (32.75, z0), (32.75, z0 + .95), (lipI - .08, z0 + .95), (lipI, z0 + 1.03), *gi, (lipI, z1 - 1.03), (lipI - .08, z1 - .95), (32.75, z1 - .95), (32.75, z1), (30.3, z1), (30., z1 - .3), (30., z0 + .3)], 160)
IN = IN - arc_text('CRB 60x76x8 UU', 1.25, 31.2, 200, 1, z1 - .08)
S.add('bearing inner ring', 'bearing_steel', IN, saw=False, why='one piece, clamped between carrier and flange')
def half(s):
    P = [(37.55, z0), (35.35, z0), (35.35, z0 + .95), (lipO + .08, z0 + .95), (lipO, z0 + 1.03), (lipO, zc - (e - .5)), (rm + e - .25, zc - .25), (rm + e + .12, zc - .22), (rm + e + .12, zc), (37.86, zc), (38., zc - .14), (38., z0 + .55), (37.86, z0 + .2)]
    return turn([(r, z if s < 0 else 2*zc - z) for r, z in P], 160)
RV = [70., 190., 310.]; RR = 37.42; rh = join([cyl(.36, 40, 60, x=xy(RR, a)[0], y=xy(RR, a)[1], n=16) + cone(.55, .36, z0 - .01, z0 + .4, *xy(RR, a), 16) + cone(.36, .55, z1 - .4, z1 + .01, *xy(RR, a), 16) for a in RV])
PA = 157.; plug_hole = cyl(2.06, 0, 6, n=40).rotate((0, 90, 0)).translate((34., 0, zc)).rotate((0, 0, PA)); pinh = cyl(.4, zc - 3.1, zc + 5, x=xy(37.25, PA)[0], y=xy(37.25, PA)[1], n=16)
OA, OB = half(-1), half(1); vee = OA + OB
OA = OA - rh - plug_hole - pinh; MM = join([box(37.95, 39, -.11 + d, .11 + d, zc - 1.6, zc + 1.6) for d in (0., .55)]).rotate((0, 0, 48.)) + wrap(text('K04-B60  04', 1.7, .3).translate((0, zc - 2.4, -.06)), 38.).rotate((0, 0, 62.)); OA = OA - MM
BT = arc_text('CRB 60x76x8 UU   K04-B60', 1.25, 36.35, 285, 1, z1 - .08, inward=True) + arc_text('FULL COMPLEMENT  54', 1.25, 36.35, 100, 1, z1 - .08); OB = OB - rh - plug_hole - pinh - BT - MM
S.add('bearing lettering', 'steel_black', BT ^ cyl(40, z1 - .08, z1 - .02), why='size and number, etched')
S.add('bearing outer ring, rear half', 'bearing_steel', OA, why='carries the lower rows of the vee')
S.add('bearing outer ring, front half', 'bearing_steel', OB, why='split at the middle so that the vee can be ground')
S.add('ring rivet', 'steel_plain', cyl(.36, z0 + .02, z1 - .02, n=16) + cone(.55, .36, z0 + .02, z0 + .4, n=16) + cone(.36, .55, z1 - .4, z1 - .02, n=16), polar(1, RR, angles=RV), why='keeps the two halves together until the bearing is clamped')
PLUG = (cyl(2.05, 0, 6, n=40).rotate((0, 90, 0)).translate((34., 0, zc)) ^ vee) - cyl(.4, zc - 3.1, zc + 5, x=37.25, n=16); PLUG = max(PLUG.decompose(), key=lambda m: m.volume())
S.add('filling plug', 'bearing_steel', PLUG, polar(1, angles=[PA]), why='closes the hole through which the rollers go in')
S.add('plug pin', 'steel_plain', cone(.36, .4, zc - 3., z1 - .02, n=16), polar(1, 37.25, angles=[PA]), why='taper pin, holds the filling plug')
N = 54; RO = turn([(0, -1.80), (.6, -1.808), (1.1, -1.832), (1.5, -1.87), (1.7, -1.87), (1.9, -1.67), (1.9, 1.67), (1.7, 1.87), (1.5, 1.87), (1.1, 1.832), (.6, 1.808), (0, 1.80)], 96)                 # ends dished 0.07, edge chamfer 0.2
S.add('crossed roller, leaning in', 'bearing_steel', RO, [at(rz=360*k/N)@at(x=rm, z=zc, ry=45) for k in range(0, N, 2)], saw=False, why='carries force one way along the axis')
S.add('crossed roller, leaning out', 'bearing_steel', RO, [at(rz=360*k/N)@at(x=rm, z=zc, ry=-45) for k in range(1, N, 2)], saw=False, why='carries force the other way')
def seal(s):
    f = lambda z: z if s > 0 else 2*zc - z
    P = [(35.35, z1 - .95), (35.35, z1 - .12), (35.24, z1 - .02), (34.75, z1 - .02), (34.62, z1 - .16), (34.42, z1 - .16), (34.3, z1 - .04), (34.05, z1 - .04), (33.6, z1 - .22), (33.0, z1 - .05), (32.75, z1 - .12), (32.75, z1 - .4), (33.05, z1 - .42), (33.55, z1 - .62), (33.95, z1 - .8), (34.5, z1 - .95)]
    return turn([(r, f(z)) for r, z in P], 160)
core = lambda s: turn([(r, z if s > 0 else 2*zc - z) for r, z in [(34.05, z1 - .62), (35.2, z1 - .62), (35.2, z1 - .44), (34.05, z1 - .44)]], 160)
S.add('seal stiffener, front', 'steel_plain', core(1), why='sheet ring inside the rubber'); S.add('seal stiffener, rear', 'steel_plain', core(-1), why='sheet ring inside the rubber')
S.add('bearing seal, front', 'rubber', seal(1) - core(1), why='UU: lip on the inner ring, keeps the grease in'); S.add('bearing seal, rear', 'rubber', seal(-1) - core(-1), why='UU: the same lip towards the gears')
# dust lip between flange and lock ring: root on the lock ring, two ribs, soft lip on the flange
D = [(35.2, 54.24), (35.2, 55.72), (35.05, 55.86), (34.75, 55.86), (34.62, 55.7), (34.4, 55.62), (34.22, 55.72), (34.02, 55.72), (33.86, 55.54), (33.5, 55.44), (32.7, 55.62), (32.1, 55.9), (31.9, 55.86), (31.9, 55.62), (32.35, 55.28), (32.9, 55.02), (33.5, 54.9), (34.3, 54.7), (34.55, 54.24)]
S.add('dust lip', 'rubber', turn(D, 160), why='black rubber, closes the gap round the turning flange')
S.add('moulding nib of the dust lip', 'rubber', cyl(.22, 55.3, 55.72, .04, n=12), polar(5, 33.5, a0=14), why='where the rubber was fed into the mould')
S.add('spigot O-ring', 'fkm', turn([(29.3, 49.35), (29.42, 49.2), (29.88, 49.2), (30., 49.35), (30., 50.12), (29.88, 50.28), (29.42, 50.28), (29.3, 50.12)], 160), saw=False, why='squeezed flat in its groove, keeps grease from creeping out under the ring')
S.add('shim 0.15', 'spring_steel', ring(30.05, 31.55, 46.05, 46.2), saw=False, why='sets the pinch of the inner ring')
# grease in the bearing: a wet bead under each seal, a wedge between neighbouring rollers
def bead(r, z, w, h, n=120, seed=1, amp=1.):
    g = np.random.default_rng(seed); a = np.linspace(0, 2*PI, n, endpoint=False); f = 1 + amp*(.22*np.sin(5*a + g.uniform(0, 6)) + .16*np.sin(13*a + g.uniform(0, 6)) + .1*np.sin(29*a + g.uniform(0, 6))); return sweep(np.c_[r*np.cos(a), r*np.sin(a), np.full(n, z)], h*np.maximum(f, .25)/1.48, 8, closed=True)
for t, z, k in (('lower', 47.56, 5), ('upper', 52.84, 6)): S.add(f'grease ridge on the {t} lip', 'grease', bead(33.5, z, .3, .24, 200, k, 1.9) - IN, saw=False, why='pushed out of the vee by the rollers')
S.add('grease bead, front', 'grease', bead(34., 52.85, .4, .36, seed=2) - seal(1), saw=True, why='grease pushed out of the vee, held by the seal'); S.add('grease bead, rear', 'grease', bead(34., 47.55, .4, .36, seed=3) - seal(-1), saw=True)
gz = np.random.default_rng(11)
def wedge(sg, q):
    a, b, c, dx, dz, tl = q; pr = [RO.rotate((0, sg*45, 0)).translate((rm, 0, zc)), RO.rotate((0, -sg*45, 0)).translate((rm, 0, zc)).rotate((0, 0, 360/N))]; g = (Manifold.sphere(1., 32).scale((a, .62, b)) + Manifold.sphere(1., 24).scale((a*.6, .5, b*.5)).translate((c, 0, .75*b*sg))).rotate((tl, 0, 0)).translate((rm + dx, 0, zc + dz*sg)).rotate((0, 0, 180/N)) - pr[0] - pr[1]; return join([m for m in g.decompose() if m.volume() > 1e-3])
VAR = [(1.3, 1.15, .2, -.1, .12, 5), (1.0, 1.45, .35, .05, -.2, -8), (1.55, .8, -.1, -.1, .3, 12), (1.15, 1.7, .1, -.25, 0., 3)]; pick = gz.permutation(np.arange(N) % 4)
for sg, side, k0 in ((1, 'a', 0), (-1, 'b', 1)):
    for v in range(4):
        T_ = [at(rz=360*k/N) for k in range(k0, N, 2) if pick[k] == v]
        if T_: S.add(f'grease between rollers {side}{v + 1}', 'grease', wedge(sg, VAR[v]), T_, saw=False, why='film between rollers that turn against each other')
drop = join([Manifold.sphere(1., 20).scale((.62, .4, .26)), Manifold.sphere(1., 16).scale((.3, .24, .16)).translate((.62, .2, 0)), Manifold.sphere(1., 16).scale((.4, .2, .14)).translate((-.5, -.16, 0))]) ^ cyl(5, -.02, 5)
S.add('grease drop', 'grease', drop, [at(*xy(gz.uniform(28.9, 31.0), a + gz.uniform(-9, 9)), 45, rx=180, rz=gz.uniform(0, 360)) for a in np.arange(8)*45.] + [at(*xy(gz.uniform(23., 25.4), a), 33.5, rz=gz.uniform(0, 360)) for a in (27., 44., 98., 171., 187., 243., 262., 316., 331.)], saw=False, why='thrown off the planets on to the carrier plates')
# ================================================================ centre tube
T = turn([(1.5, 4.0), (1.62, 3.8), (1.88, 3.8), (2., 3.92), (2., 43.35), (1.82, 43.35), (1.82, 43.8), (2., 43.8), (2., 46.85), (1.85, 47.), (1.65, 47.), (1.5, 46.85)], 48) - cyl(.45, -3, 3, n=14).rotate((0, 90, 0)).translate((0, 0, 30.)) - join([box(1.92, 2.2, -.12, .12, 8, 9.2)]) - wrap(text('K04-214', 1.3, .3).rotate((0, 0, 90)).translate((0, 36., -.07)), 2.).rotate((0, 0, -60))
S.add('centre tube', 'al_clear', T, saw=False, why='brings the output angle to the sensor board through both suns')
B = lambda a, b: turn([(2., a), (2.85, a), (2.97, a + .12), (2.97, b - .12), (2.85, b), (2., b)], 48) - join([box(2.55, 3.2, -.28, .28, a - 1, b + 1).rotate((0, 0, t)) for t in (0, 120, 240)])
S.add('steady bush, rear', 'ptfe', B(3.8, 5.8), saw=False, why='PTFE, bonded to the tube, runs in the hollow sun'); S.add('steady bush, middle', 'ptfe', B(25.9, 27.9), [at(rz=37)], saw=False, why='second support, stops the tube from ringing')
S.add('tube retaining ring', 'spring_steel', circlip(4., .4, b=.7), [at(z=43.37, rz=20)], saw=False, why='stops the tube from sliding to the rear')
SE = turn([(2., 40.2), (2.35, 39.95), (3.2, 40.3), (4.6, 40.3), (4.9, 39.9), (5.9, 39.9), (6.03, 40.05), (6.03, 41.7), (5.9, 41.85), (5.1, 41.85), (4.9, 41.3), (3.2, 41.0), (2.5, 40.75), (2., 40.55)], 56)
S.add('tube seal', 'fkm', SE, saw=False, why='tiny lip seal between the tube and the bore of sun 2: no grease reaches the sensor')
S.add('tube bond', 'epoxy', turn([(2., 45.), (3.1, 45.), (2.6, 44.86), (2.25, 44.6), (2., 44.15)], 40), saw=False, why='epoxy fillet where the tube sits in the carrier')
# ================================================================ marks of the hands that built it
def stripe(a, g, sc):
    w = 1.1 + g.uniform(-.15, .3); r0, r1 = 1.45 + g.uniform(-.1, .1), 4.1 + g.uniform(-.4, .5); t = g.uniform(-24, 24); u = np.linspace(0, 1, 12); up = w/2*(1 + .08*np.sin(9*u + g.uniform(0, 6)))*np.minimum(1, .66 + 7*np.minimum(u, (1 - u)*.55)); dn = w/2*(1 + .08*np.sin(8*u + g.uniform(0, 6)))*np.minimum(1, .66 + 7*np.minimum(u, (1 - u)*.55)); x = r0 + (r1 - r0)*u
    flat = poly(np.r_[np.c_[x, -dn], np.c_[x, up][::-1]]); m = (flat ^ circle(2.86, n=40)).extrude(.4).translate((0, 0, HZ - .35)) + (flat - circle(2.84, n=40)).extrude(.4).translate((0, 0, TOP - .385)); m = m.rotate((0, 0, a + 90*(1 if g.random() < .5 else -1) + 180*0 + t)).translate((*xy(RS, a), 0))
    return m
PA_ = join([stripe(a, rng, SC) for a in MID5]) - O - join([moved(SC, T) for T in SCREWS]) - C - cyl(3., 0, HZ - .3).translate((0, 0, 0)); PA_ = join([m for m in PA_.decompose() if m.bounding_box()[5] > HZ + .01 and m.volume() > 2e-3])
S.add('torque paint', 'paint_mark', PA_, saw=False, why='shows at a glance that a screw has turned')
gc = np.random.default_rng(21); PC = []
for a in PL:
    u = np.linspace(0, 2*PI, 72, endpoint=False); f = 1 + .3*np.sin(3*u + gc.uniform(0, 6)) + .22*np.sin(7*u + gc.uniform(0, 6)); PC.append(sweep(np.c_[5.02*np.cos(u), 5.02*np.sin(u), np.full(72, FL - .03)], .24*f, 8, closed=True).translate((*xy(A2, a), 0)))
PC = join(PC) - C - join([cyl(5., 40, 60, x=xy(A2, a)[0], y=xy(A2, a)[1], n=96) for a in PL]); PC = join([m for m in PC.decompose() if m.bounding_box()[5] > FL - .02 and m.volume() > 2e-3])
S.add('retaining compound round the pins', 'threadlock', PC, saw=False, why='squeezed out when the cold pins went in')
S.add('inspection dot', 'threadlock', cyl(.7, FL, FL + .05, .03, n=20), [at(*xy(12.6, 40)), at(*xy(12.2, 181))], saw=False, why='bearing play measured')
S.save()
