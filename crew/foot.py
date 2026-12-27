"""foot: rubber sole with tread, foam, carbon plate, milled foot plate, force and torque sensor, ankle clevis with roll bearings, rod-end tower, four load cells, cables.
Modelled in a plan frame: X = toes, Y = left (= -z of the FOOT frame), Z = up (= y of the FOOT frame), origin in the ankle; U turns it into the FOOT frame."""
from kit import *
import layout as L
S = Sub('foot'); U = at(rx=-90); rng = np.random.default_rng(310); sph = Manifold.sphere
def add(name, mat, m, at_=None, saw=True, why=''): return S.add(name, mat, m, [U@t for t in (at_ if at_ is not None else [EYE])], saw, why)
def addb(name, b, places):
    for k, (mat, m, T, saw) in b.items(): add(f'{name} {k}', mat, m, [p@t for p in places for t in T], saw)
def alongX(m): return m.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))      # section (Y, Z) extruded along +X
def alongY(m): return m.rotate((90, 0, 0))                                                         # section (X, Z) extruded along -Y
MX = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
def cs(L_): return CrossSection.batch_boolean(list(L_), mf.OpType.Add)
def pm(L_): return [q for x, y in L_ for q in ((x, y), (x, -y))]
def ev(m): m.volume(); return m                                                                       # evaluate now (long lazy trees crash the kernel)
def spin(): return rng.uniform(0, 360)
RD = mf.JoinType.Round
# ---- heights
G, RB, R1, F1, C1, PF, PT, ST = -62., -58.5, -55.5, -52., -50., -47.5, -42., -28.                    # ground, tread root, rubber top, foam top, carbon top, plate floor, sensor seat, sensor top
def wz(x): x = np.asarray(x, float); return 10*np.clip((x - 100)/42, 0, None)**2 + 3.*np.clip((-x - 46)/22, 0, None)**2      # toe spring and heel bevel
def ws(x): return (float(wz(x + .01)) - float(wz(x - .01)))/.02
def on(x, y, z, rz=0., **k): return at(x, y, z + float(wz(x)), ry=-math.degrees(math.atan(ws(x))))@at(rz=rz, **k)
def warp(m, ref=6., f=None):
    m = m.refine_to_length(ref)
    def g(v): v = np.array(v); v[:, 2] += wz(v[:, 0]) + (f(v) if f else 0); return v
    return ev(m.warp_batch(g)).simplify(.012)
def top(x): return np.interp(x, [-70, -50, -37, 38, 108, 142], [-43.5, -43.5, -42, -42, -43.5, -43.5])  # tops of the ribs of the foot plate
def lid(m):                                                                                         # height 0 follows the rib tops
    def g(v): v = np.array(v); v[:, 2] += top(v[:, 0]); return v
    return m.refine_to_length(9.).warp_batch(g)
# ---- outline
HW = [(-68, 0), (-67, 11), (-62.5, 21), (-54, 28.5), (-42, 33), (-20, 37.5), (0, 40.2), (25, 42.6), (50, 44.6), (72, 45.8), (90, 45.8), (106, 43.4), (121, 36.5), (132, 26.5), (139, 14), (142, 0)]
_h = spline(np.c_[np.array(HW, float), np.zeros(len(HW))], 6)[:, :2]; _h[:, 1] = np.clip(_h[:, 1], 0, 46)
OUTL = poly(np.vstack([_h, (_h*[1, -1])[::-1][1:-1]])); IN = OUTL.offset(-2.7, RD, 2., 32).simplify(.02); hw = lambda x: float(np.interp(x, _h[:, 0], _h[:, 1]))
per = np.vstack([_h, (_h*[1, -1])[::-1][1:]]); _d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(per, axis=0), axis=1))]; along = lambda s: (np.interp(s, _d, per[:, 0]), np.interp(s, _d, per[:, 1]))
def strip(a, b, w): a, b = np.array(a, float), np.array(b, float); d = (b - a)/np.linalg.norm(b - a); n = np.array([-d[1], d[0]])*w/2; return poly([a - n, b - n, b + n, a + n])
half = lambda x0, x1: rect(x0, x1, -60, 60)
# ---- places
CELL = pm([(96, 27)]) + pm([(-49, 14.5)])                                                            # four load cells: ball of the foot and heel
RIMS = pm([(x, hw(x) - 7.2) for x in (-38, 22, 46, 71)])                                             # clamp screws from above
TOES = pm([(119, hw(119) - 6.6), (133, 11)])                                                         # toe cap screws
CSK = [(21*cos(a), 21*sin(a)) for a in (45, 135, 225, 315)] + pm([(62, 16.5), (110, 14)]) + [(-36.6, 0)]   # sole screws from below
def drill(m, L_): return ev(m - ev(join([moved(t, M) for t, M in L_])))                                       # holes made after the plate is bent, square to it
DRAIN = pm([(51.7, 19.5), (77, 19.5), (122, 5.5)]); A3 = (60, 180, 300)
HEEL = [on(-62, y, -46.2)@at(x=-4.05, ry=-90) for y in (-3.4, 3.4)]; CP = [on(x, y, PF, rz=180 if x > 0 else 0) for x, y in CELL]; CSC = [c@at(7.5*cos(a), 7.5*sin(a), 0) for c in CP for a in A3]
# ================================================================ sole
bump = cs([circle(.65, *along(s), n=4) for s in np.arange(1.5, _d[-1], 5.2)]); side = (OUTL - bump).simplify(.02)
gro = []
for i, x in enumerate(np.arange(-64, 150, 12.4)):
    k = 0 if x < -22 else 7.5; w = 3.4 + .25*(i % 2); gro += [strip((x, 0), (x + k, 50), w), strip((x, 0), (x + k, -50), w)]
gro += [strip((-80, 0), (150, 0), 2.8)] + [strip((-80, s*q), (150, s*(q + 6)), 2.6) for s in (1, -1) for q in (20,)]
well = cs([circle(6.4, x, y) for x, y in CSK]); wellr = cs([circle(8.2, x, y) for x, y in CSK])
lug = (OUTL.offset(-.9, RD) - cs(gro)).offset(-.9, RD, 2., 8).offset(.9, RD, 2., 8) - wellr; lug = cs([c for c in lug.decompose() if c.area() > 9]).simplify(.07)
sipe = cs([strip((x - 3.4, y - 1), (x + 3.4, y + 1.), .7) for x in np.arange(29, 128, 12.4) for y in (-31, -10, 10, 31)])
tread = ext(lug, G + .45, RB + .3) + ext(lug.offset(-.4), G, G + .5) - ext(sipe, G - 1, G + 1.8) + ext(wellr - well, RB - 1.6, RB + .2, .3)
sole = ext(OUTL.offset(-.6), RB, -57.4) + ext(side, -57.6, -50.2, .25) + ext(OUTL.offset(-.35), -50.4, -48.5, .3) + tread - ext(IN, R1, -40) - ext(well, G - 1, R1 + 1)
sole = sole - ext(OUTL.offset(3) - OUTL.offset(-.5), -53.6, -53.1) - ext(OUTL.offset(3) - OUTL.offset(-.5), -55.4, -55.1)
def wear(v): t = np.clip((RB - v[:, 2])/(RB - G), 0, 1); return t*(1.7*np.exp(-((v[:, 0] + 62)/17)**2 - ((v[:, 1] + 14)/26)**2) + .8*np.exp(-((v[:, 0] - 92)/22)**2 - ((v[:, 1] - 12)/30)**2))     # heel strike on the outer corner, rubbed ball
add('moulded rubber sole with chevron tread', 'sole', warp(sole, 9., wear), why='grip and damping; heel lugs worn by use')
foam = ext(IN, R1, F1) - ext(well, -70, -40) - ext(cs([circle(7.55, x, y) for x, y in CELL]), PF - 5.7, -51) - ext(cs([circle(4.4, x, y) for x, y in RIMS]), F1 - 1.5, -51) - ext(cs([circle(2.2, x, y) for x, y in RIMS]), -54.4, -51)
foam = drill(warp(foam, 7.), [(cyl(7.52, -5.75, -3), M) for M in CP]); add('foam layer', 'foam', foam, why='spreads the landing load')
HOLE = [(cyl(2.03, -14, 14), on(x, y, PF)) for x, y in CSK + RIMS] + [(cyl(3.1, -9, 9), M) for M in CP] + [(cyl(1.96, -9, 9), on(x, y, PF)) for x, y in DRAIN]
carb = drill(warp(ext(IN, F1, C1, .15), 7.), HOLE + [(turn([(0, -1), (3.78, -1), (3.78, .1), (1.75, 2.15), (0, 2.15)], 24), on(x, y, F1)) for x, y in CSK])
add('carbon sole plate', 'carbon', carb, why='spring under the milled plate')
add('bond line round the sole', 'epoxy', warp(ext((IN.offset(.55) - IN) ^ half(-46.9, 108.9), -48.5, -48.15, .1), 7.), why='glue pressed out between rubber and plate')
# ================================================================ foot plate
rib = [strip((20, s*14), (128, s*14), 3) for s in (1, -1)] + [strip((x, -60), (x, 60), 3) for x in (82, 111)] + [strip((-37, -60), (-37, 60), 3), strip((-70, 0), (-20, 0), 3), strip((47, -14), (47, 14), 3)]
for s in (1, -1): rib += [strip((24, s*20), (82, s*41), 2.6), strip((111, s*14), (130, s*26), 2.6), strip((47, s*14), (47, s*29), 2.6)]
boss = cs([circle(4.4, x, y) for x, y in RIMS] + [circle(4.2, x, y) for x, y in TOES] + [circle(5., x, y) for x, y in CSK] + [circle(36.6)])
keep = cs(rib) + boss + (IN - IN.offset(-3.1, RD, 2., 32)) + rect(-63, -55.6, -6.5, 6.5)
pock = (IN - keep).offset(-1.8, RD, 2., 24).offset(1.8, RD, 2., 24); pock = cs([c for c in pock.decompose() if c.area() > 25] + [circle(9.7, x, y) for x, y in CELL])
plate = ext(IN, C1, -41.5) - lid(ext(half(-90, 160), 0, 9)) - ext(pock, PF, -30, .7) - ext(circle(17.5), PF, -30, .8)
for o, h in ((.1, -.3), (.2, -.2), (.3, -.1)): plate -= lid(ext(cs([pock.offset(o), half(-90, 160) - IN.offset(-o - .05)]), h, 8))
plate -= ext(cs([circle(1.52, 31*cos(a), 31*sin(a)) for a in np.arange(10)*36]), -49, -30)
JB = (52., 80., -11., 11.); z0 = PF + .85; WIRES = []                                                # amplifier box in the bay between the long ribs; load cell wires on the floor and through the ribs
for x, y in CELL:
    s = np.sign(y); WIRES.append(spline([(88.4, y, PF + 2.85), (86.3, y - .4*s, PF + 2.5), (84.9, 22*s, z0), (86, 16*s, z0), (87, 11*s, z0), (87, 7.5*s, z0), (84.6, 4.3*s, z0 + .4), (79.4, 3.6*s, z0 + 1.6)] if x > 0 else
        [(-41.4, y, PF + 2.85), (-39.2, 14.2*s, PF + 2.3), (-36.5, 12.6*s, z0), (-32, 9.2*s, z0), (-26, 8*s, z0), (0, 8*s, z0), (30, 8*s, z0), (46, 8*s, z0), (52.6, 8*s, z0 + 1.6)], 5))
plate -= join([sweep(w, 1.3, 8) for w in WIRES]); CLIP = [(87, 8.4*s) for s in (1, -1)]
plate -= join([cyl(.8, -49.4, -40, x=x + 3.4, y=y) for x, y in CLIP]) + text('K04-310', 4., 1).translate((64.5, 25.5, PF - .12)) + text('7075', 4., 1).translate((64.5, -25.5, PF - .12))
plate = drill(warp(plate, 7.), HOLE + [(cyl(1.52, -7.2, 9), on(x, y, -42.4)) for x, y in TOES] + [(cyl(9.55, 0, 5), M) for M in CP[2:]] + [(cyl(1.01, -2.1, 4), M) for M in CSC] + [(cyl(1.52, -9, 9), M) for M in HEEL])
def flank(x, s, out): d = 1.; t = (hw(x + d) - hw(x - d))/2/d; n = np.array([-t, 1.])/math.hypot(t, 1); p = np.array([x, hw(x)]) - n*(2.7 - out); return at(p[0], s*p[1], -45.75)@at(rz=s*math.degrees(math.atan2(n[1], n[0])))@MX      # a point on the side of the plate, local z outward
SKID = [flank(x, s, 1.7) for x in (15, 43, 71) for s in (1, -1)]; plate = ev(plate - ev(join([moved(cyl(1.02, -5, 0), M) for M in SKID])))
add('milled foot plate', 'al_clear', plate, why='one piece of 7075: ribs, floor 2.5 mm, seat of the sensor, toe spring')
skid = ev(ext((IN.offset(1.7) - IN) ^ half(8, 78), -47.85, -43.65, .35)) - ev(join([moved(cyl(1.1, -3, 1) + turn([(0, -1.05), (1.05, -1.05), (1.95, -.05), (1.95, 1), (0, 1)], 20), M) for M in SKID]))
for i in range(12): a = rng.uniform(10, 66); z = rng.uniform(-47.2, -44.3); s_ = rng.choice((-1, 1)); skid -= ext((IN.offset(3) - IN.offset(1.5)) ^ rect(a, a + rng.uniform(4, 16), min(0, 60*s_), max(0, 60*s_)), z, z + rng.uniform(.12, .3))
add('side skid strip', 'plastic_black', skid.simplify(.01), why='slides along kerbs and stairs; scratched'); add('side skid screw M2', 'stainless', screw(2, 4.6, 'csk'), [M@at(rz=spin()) for M in SKID], False)
add('drain eyelet', 'plastic_black', turn([(1.35, -4.3), (1.95, -4.3), (1.95, 0), (3, 0), (3, .35), (2.7, .6), (1.35, .6)], 20), [on(x, y, PF) for x, y in DRAIN], why='water leaves the pockets')
# ---- screws of the layers
add('clamp screw M4 button', 'steel_black', screw(4, 12, 'button'), [on(x, y, top(x) + .68 + .6*(i == 1), rz=spin()) for i, (x, y) in enumerate(RIMS)], False, 'clamps plate, carbon and nut plate')
add('clamp washer', 'stainless', washer(4), [on(x, y, top(x)) for x, y in RIMS], False)
add('nut plate for the clamp screw', 'steel_plain', cyl(4.4, -1.5, 0, .2) - cyl(1.9, -3, 1), [on(x, y, F1) for x, y in RIMS], why='bonded under the carbon')
add('countersunk sole screw M4', 'stainless', screw(4, 9.6, 'csk'), [on(x, y, F1)@at(rx=180, rz=spin()) for x, y in CSK], False, 'holds the carbon to the milled plate, reached through the sole')
# ================================================================ toe cap and heel bumper
capo = OUTL ^ half(109, 150); capi = OUTL.offset(-13.) ^ half(100, 150); gr = lambda z, d=.75, h=.6: ext(OUTL.offset(2) - OUTL.offset(-d), z, z + h)
cap = drill(warp(ext(capo - IN, -48.4, -42.5, .25) + ext(capo - capi, -43.5, -41.3, .4) - gr(-47.2) - gr(-45.6) - gr(-44.) , 5.), [(cyl(1.6, -9, 3) + cyl(3.1, 0, 5), on(x, y, -42.4)) for x, y in TOES])
for i in range(11):                                                                                  # scuffs where the toe hits stairs
    a, y = rng.uniform(-30, 30), rng.uniform(-17, 17); cap -= moved(box(-rng.uniform(3, 8), 5, -.16, .16, -.25, 1).rotate((0, 0, a)), on(138.6 - .012*y*y, y, -41.3))
add('toe cap', 'rubber', cap, why='takes the knocks at the toes')
add('toe cap screw M3', 'stainless', screw(3, 6, 'button'), [on(x, y, -42.4, rz=spin()) for x, y in TOES], False)
bum = ext((OUTL ^ half(-80, -47)) - IN, -48.4, -41.2, .5) + ext((OUTL ^ half(-80, -51)) - OUTL.offset(-5.5), -43.5, -40.6, .5) - gr(-47.3, .9) - gr(-45.7, .9) - gr(-43., .9)
bum = drill(warp(bum, 5.), [(cyl(1.52, -20, 2) + cyl(3.1, 0, 9), M) for M in HEEL])
add('heel bumper', 'rubber', bum, why='heel strike and stairs')
add('heel bumper screw M3', 'stainless', screw(3, 7.5, 'button'), [M@at(rz=33*i + 12) for i, M in enumerate(HEEL)], False)
# ================================================================ force and torque sensor
A10 = np.arange(10)*36.; B6 = [62, 90, 118, 242, 270, 298]; r5 = lambda a: (20.5*cos(a), 20.5*sin(a)); PZ = -33.6
low = turn([(24.5, -42), (34.6, -42), (35, -41.6), (35, -38.4), (34.6, -38), (28, -38), (27.3, -37.7), (27, -37), (27, -31.8), (26.7, -31.5), (24.5, -31.5)], 128)
hub = turn([(0, -39), (8, -39), (8, -34), (23.6, -34), (23.6, -30.8), (27, -30.8), (27.5, -30.4), (27.5, -28.3), (27.2, -28), (0, -28)], 128)
beam = cs([rect(-25.2, 25.2, -2.6, 2.6), rect(-2.6, 2.6, -25.2, 25.2), circle(9.5) ^ rect(-9, 9, -9, 9)])
body = ev(ev(low + hub) + ev(ext(beam, -39, -35.2, .2)))
body = ev(body - ev(join([cyl(1.62, -50, -30, x=31*cos(a), y=31*sin(a)) + cyl(3.05, -38.6, -30, x=31*cos(a), y=31*sin(a)) for a in A10])))
body = ev(body - ev(join([cyl(2.52, -33.6, -20, x=r5(a)[0], y=r5(a)[1]) for a in B6] + [cyl(2, -33, -20, x=x) for x in (-21.2, 21.2)])))
body = ev(body - ev(join([radial(cyl(2.35, 0, 6), a, 23, PZ) for a in (18, 162)])))
ticks = [(i*5, 1.3 if i % 6 == 0 else .7) for i in range(72)]
body = ev(body - ev(join([box(26.88, 28, -.09, .09, -32. - l, -31.9).rotate((0, 0, a)) for a, l in ticks])))
body -= wrap(text('K04-320  6 AXIS', 2.4, .5).translate((0, -35., -.12)), 27).rotate((0, 0, 270))
add('force and torque sensor body', 'al_black', body, why='six axes: rim, cross of four beams and upper flange in one part')
add('sensor scale, white', 'silk', join([box(26.88, 27.005, -.09, .09, -32. - l, -31.9).rotate((0, 0, a)) for a, l in ticks] + [wrap(text(t, 2.4, .12).translate((0, -35, -.1)), 27).rotate((0, 0, a)) for t, a in (('+X', 0), ('+Y', 90))]))
add('sensor gap seal', 'fkm', ring(24.7, 26.75, -31.5, -30.8, .15), why='keeps dirt out of the measuring gap')
GA = [at(rz=a)@at(16.5, 0, z, rx=r) for a in range(0, 360, 90) for z, r in ((-35.2, 0), (-39., 180))]
add('strain gauge', 'kapton', box(-2.6, 2.6, -1.8, 1.8, 0, .12, .3), GA, why='measures the bending of the beams')
add('strain gauge foil', 'copper_bare', join([box(-1.9, 1.7, y - .09, y + .09, .11, .16) for y in np.linspace(-1.2, 1.2, 8)] + [box(1.4, 2.2, -1.3, -.5, .1, .18), box(1.4, 2.2, .5, 1.3, .1, .18)]), GA)
add('sensor board', 'pcb', cyl(23.8, -41.3, -40.5), why='amplifies and digitises inside the puck'); add('sensor board spacer', 'brass', cyl(1.6, -42, -41.3, n=6), [at(21*cos(a), 21*sin(a)) for a in (20, 110, 200, 290)])
CH = ((12, 12, 0), (-12, 11, 90), (-11, -13, 0), (12, -12, 45)); add('sensor chip', 'chip', box(-2.5, 2.5, -2.5, 2.5, -40.5, -39.7, .1, .12), [at(x, y, 0, rz=r) for x, y, r in CH])
add('sensor board capacitor', 'ceramic', box(-.8, .8, -.4, .4, -40.5, -39.8, 0, .05), [at(r*cos(a), r*sin(a), 0, rz=q) for r, a, q in zip(rng.uniform(11, 21.5, 40), np.arange(40)*9 + 4, rng.choice([0, 90, 45], 40)) if all(math.hypot(r*cos(a) - x, r*sin(a) - y) > 4.4 for x, y, _ in CH)])
add('sensor flange screw M3', 'steel_black', screw(3, 7), [at(31*cos(a), 31*sin(a), -38.6, rz=spin()) for a in A10], False, 'sensor to foot plate')
add('witness paint on sensor screws', 'paint_mark', box(1.2, 3.9, -.4, .4, 0, .07, .3), [at(31*cos(a), 31*sin(a), -35.62, rz=a + 180 + rng.uniform(-25, 25)) for a in A10[::2]], why='shows a screw that turned')
add('sensor dowel', 'steel_ground', cyl(2, -33, -23.2, .4), [at(x) for x in (-21.2, 21.2)], False, 'carries the torque between sensor and clevis')
# ================================================================ ankle clevis
xz = lambda c, y0, y1, ch=.35: alongY(ext(c, -y1, -y0, ch)); BY = -18.
base = ext(cs([circle(27.5), rect(-51, -10, -13, 13, 1.5), rect(10, 29, -13, 13, 1.)]), ST, BY, .35)
for s in (1, -1): base -= alongX(ext([(s*10, BY), (s*30, BY - 6.9), (s*30, BY + 3), (s*10, BY + 3)], -33, 33)) - box(18.99, 40, -13.01, 13.01, -30, 0) - box(-60, -18.99, -13.01, 13.01, -30, 0)
post = lambda x0, x1: alongX(ext(cs([rect(-13, 13, BY - 1, 0), circle(13.3)]), x0, x1, .4)); f = 1.6
fil = lambda x, s: poly([(x - s*.3, BY - .5), (x - s*.3, BY + f), (x, BY + f)] + [(x + s*(f - f*cos(a)), BY + f - f*sin(a)) for a in range(15, 91, 15)] + [(x + s*f, BY - .5)])
clev = ev(base + post(19, 29) + post(-29, -19) + xz(cs([rect(-50, -34, BY - 1, 8), circle(8, -42, 8)]), -13, 13) + xz(rect(-36, -27, BY - 1, -13.6), -5, 5, .2) + xz(cs([fil(19, -1), fil(-19, 1)]), -12.6, 12.6, .3))
clev = ev(clev - ev(join([alongY(ext(rect(-46.93, -37.11, -14.52, -1.03, 2.), a, b)) for a, b in ((4., 20), (-20, -4.))])))   # the tower is an I-section
clev = ev(clev - ev(alongX(cyl(8.2, -29.5, -18.9)) + alongX(cyl(8.2, 18.9, 40)) + alongX(cyl(9.5, 21.5, 40)) + alongX(cyl(9.5, -29.5, -21.5)) + alongY(cyl(4., -20, 20, x=-42, y=8))))
clev = ev(clev - ev(join([cyl(2.7, -40, 0, x=r5(a)[0], y=r5(a)[1]) + cyl(4.75, -25, -5, x=r5(a)[0], y=r5(a)[1]) for a in B6]) + cyl(2, -30, -23, x=21.2) + cyl(2, -30, -23, x=-21.2)))
CS4 = [(11.35*cos(a), 11.35*sin(a)) for a in (45, 135, 225, 315)]
clev = ev(clev - ev(join([alongX(cyl(1.02, a, b, x=y, y=z)) for y, z in CS4 for a, b in ((24.5, 40), (-29.5, -24.5))]) + join([alongX(cyl(1.52, -52, -45, x=y, y=-24)) for y in (-7.5, 7.5)])))
clev = ev(clev - ev(text('K04-330', 3.0, .5).translate((0, 0, BY - .12)) + text('FWD', 2.6, .5).translate((7.5, 6, BY - .12)) + poly([(12, 5), (15.5, 6), (12, 7)]).extrude(.5).translate((0, 0, BY - .12))))
clev = ev(clev - ev(alongY(cyl(1.52, 7, 14, x=-39, y=-21.6)))); clev = ev(clev - ev(join([alongY(ext(rect(x0, x1, -13.5, -10.5, 1.45), a, b)) for x0, x1 in ((21.2, 26.8), (-26.8, -21.2)) for a, b in ((11.6, 20), (-20, -11.6))])))   # shallow lightening slots in the post sides
clev = ev(clev - ev(join([box(23.9, 24.1, -.15, .15, 13.15, 14), box(-24.1, -23.9, -.15, .15, 13.15, 14)] + [box(20.5, 27.5, y - w, y + w, 12.3, 14).rotate((a, 0, 0)) for y, w, a in ((0, .12, 0), (0, .08, 10), (0, .08, -10), (0, .08, 20), (0, .08, -20))]) ^ alongX(ring(13.17, 14, 15, 30))))
add('ankle clevis', 'al_machined', clev, why='two bearing posts on the roll axis and the tower for the rod ends, one milled part')
add('clevis screw M5 low head', 'steel_black', screw(5, 8, 'low'), [at(*r5(a), -25, rz=spin()) for a in B6], False, 'clevis to sensor')
add('witness paint on clevis screws', 'paint_mark', box(1.8, 4.4, -.5, .5, 0, .07, .3), [at(*r5(a), -23.02, rz=spin()) for a in B6])
FR, RE = at(x=21.5)@MX, at(rz=180)@at(x=21.5)@MX
addb('roll bearing 61800', bearing(10, 19, 5, 11), [FR, RE])
capr = turn([(7, 5), (9.45, 5), (9.45, 7.5), (12.9, 7.5), (13.2, 7.8), (13.2, 9.2), (12.9, 9.5), (8, 9.5), (7, 8.6)], 64) - join([cyl(1.15, 0, 20, x=x, y=y) + turn([(0, 8.4), (1.05, 8.4), (2.05, 9.4), (2.05, 10), (0, 10)], 20).translate((x, y, 0)) for x, y in CS4])
add('bearing cap', 'al_black', capr, [FR, RE], why='clamps the outer race of the roll bearing')
add('bearing cap screw M2', 'stainless', screw(2, 5.5, 'csk'), [M@at(x, y, 9.45, rz=spin()) for M in (FR, RE) for x, y in CS4], False)
add('roll bearing felt seal', 'fkm', ring(6.6, 8.2, -1.85, -.3, .15), [FR, RE], why='keeps grit from the balls')
# ================================================================ rod-end tower: through bolt with two balls
yax = at(-42, 0, 8, rx=90)                                                                           # local z = +z of the FOOT frame
add('rod-end shoulder bolt M6', 'steel_ground', cyl(3, -25.1, 25, .2) + turn([(0, -28.6), (4.4, -28.6), (4.9, -28.1), (4.9, -25), (0, -25)], 32) - cyl(2.9, -30, -26.8, n=6) + thread(6, 24.8, 31.4), [yax], False, 'one bolt carries both ankle rods')
add('tower bush, bronze', 'bronze', turn([(3, 0), (5.6, 0), (5.6, 1), (4, 1), (4, 11), (3.2, 11), (3, 10.8)], 40).translate((0, 0, -14)), [yax, yax@at(rx=180)], False)
add('rod-end ball 12', 'bearing_steel', (sph(6, 72) ^ cyl(9, -4, 4)) - cyl(3, -9, 9), [yax@at(z=z) for z in (-20, 20)], False, 'the rod end of the ankle actuator swivels on it')
add('misalignment spacer', 'steel_plain', turn([(3, 0), (5.2, 0), (5.2, .5), (4.2, 2), (3, 2)], 32), [yax@at(z=14), yax@at(z=-14, rx=180)], False)
add('outer spacer', 'steel_plain', turn([(3, 0), (4.2, 0), (5.2, 1), (3, 1)], 32), [yax@at(z=24), yax@at(z=-24, rx=180)], False)
add('rod bolt lock nut M6', 'steel_plain', nut(6, 5) + ring(2.76, 4.6, 4.9, 6., .25), [yax@at(z=25, rz=11)], False)
# ================================================================ load cells
cell = turn([(0, -4.55), (2.6, -4.55), (3, -4.15), (3, 0), (9.2, 0), (9.4, .2), (9.4, 1.5), (9.2, 1.7), (6, 1.7), (5.5, 2.2), (5.5, 3.8), (5.1, 4.2), (2.2, 4.2), (1.8, 3.8), (0, 3.8)], 48) - join([cyl(1.1, -1, 5, x=7.5*cos(a), y=7.5*sin(a)) for a in A3])
add('load cell', 'stainless', cell, CP, False, 'four of them tell where the ground pushes')
add('load cell screw M2', 'steel_black', screw(2, 3, 'low'), [M@at(z=1.7, rz=spin()) for M in CSC], False)
add('load pad under the cell', 'steel_plain', cyl(7.5, -5.75, -4.55, .3), CP, False, 'spreads the load into the foam')
add('load cell cable boot', 'plastic_black', alongX(turn([(0, 5.3), (1.1, 5.3), (1.1, 6.8), (.95, 8), (0, 8)], 16)).translate((0, 0, 2.85)), CP)
for i, w in enumerate(WIRES): w = w.copy(); w[:, 2] += wz(w[:, 0]); add(f'load cell cable {i + 1}', ('wire_white', 'wire_yellow', 'wire_blue', 'wire_red')[i], sweep(w, .8, 10), why='cell to amplifier')
clip = (alongX(ring(.8, 1.6, -1.6, 1.6, .15)) ^ box(-3, 3, -3, 3, -.85, 3)) + box(-1.6, 1.6, 1.2, 5., -.85, -.05, .4) - alongX(cyl(.8, -3, 3)) - cyl(.85, -3, 3, y=3.4)
add('cable clip on the plate', 'plastic_black', clip, [at(x, y, z0, rz=-90) for x, y in CLIP], why='holds the cell cable to the floor'); add('cable clip screw M1.6', 'stainless', screw(1.6, 2.4, 'low'), [at(x + 3.4, y, z0 - .05, rz=spin()) for x, y in CLIP], False)
# ---- amplifier box
x0, x1, y0, y1 = JB; SC = [(x, y) for x in (x0 + 2.6, x1 - 2.6) for y in (y0 + 2.6, y1 - 2.6)]; TZ = -38.6
jb = box(x0, x1, y0, y1, PF, -40.6, 2.2, .3) - box(x0 + 1.4, x1 - 1.4, y0 + 1.4, y1 - 1.4, PF + 1.2, -40, 1.) + join([cyl(2.4, PF + 1, -40.6, x=x, y=y) for x, y in SC]) - join([cyl(1.02, PF + 1, -30, x=x, y=y) for x, y in SC])
add('amplifier box', 'plastic_black', jb, why='joins the four load cells')
add('amplifier box lid', 'al_black', box(x0 - .2, x1 + .2, y0 - .2, y1 + .2, -40.2, TZ, 2.4, .35) - join([cyl(1.1, -50, -30, x=x, y=y) + turn([(0, TZ - 1.05), (1.05, TZ - 1.05), (2.1, TZ + .05), (2.1, TZ + 1), (0, TZ + 1)], 20).translate((x, y, 0)) for x, y in SC]))
add('amplifier lid gasket', 'fkm', box(x0 + .2, x1 - .2, y0 + .2, y1 - .2, -40.6, -40.2, 2.) - box(x0 + 1.3, x1 - 1.3, y0 + 1.3, y1 - 1.3, -41, -40, 1.)); add('amplifier lid screw M2', 'stainless', screw(2, 6, 'csk'), [at(x, y, TZ, rz=spin()) for x, y in SC], False)
add('amplifier board', 'pcb', box(x0 + 1.4, x1 - 1.4, y0 + 1.4, y1 - 1.4, -45, -44.2, 1.) - join([cyl(2.5, -50, -30, x=x, y=y) for x, y in SC])); add('amplifier chip', 'chip', box(-2, 2, -1.5, 1.5, -44.2, -43., .1, .1), [at(x, y) for x, y in ((60, 3), (66, 3), (72, 3), (60, -4), (68, -4))])
add('amplifier label', 'label', box(x0 + 7, x1 - 7, -6.5, 6.5, TZ, TZ + .08, .6)); add('amplifier label print', 'heatshrink', join([text('K04-340', 2.6, .03).translate((66, 3.4, TZ + .07)), text('CH 1-4', 2., .03).translate((66, -.2, TZ + .07))] + [box(61 + 1.05*i, 61 + 1.05*i + (.35 if (i*7) % 3 else .7), -5.2, -2.8, TZ + .07, TZ + .1) for i in range(10)]))
add('amplifier cable gland', 'plastic_black', alongX(cyl(2.3, 49.9, 52, .25) - cyl(1.3, 40, 60)).translate((0, 2, -43.6)))
# ================================================================ plugs and cables of the sensor
PL = [at(rz=a)@at(z=PZ)@MX for a in (18, 162)]; rp = lambda a, r, z=PZ: (r*cos(a), r*sin(a), z)
add('sensor receptacle', 'brass', turn([(0, 23.5), (2.33, 23.5), (2.33, 26.9), (2.8, 26.9), (2.8, 28.3), (3.2, 28.3), (3.2, 34), (0, 34)], 28), PL, why='four pins into the puck')
add('sensor plug ring, knurled', 'stainless', ext(cs([circle(4.05, n=40)] + [rect(3.9, 4.3, -.22, .22).rotate(i*15) for i in range(24)]), 28.6, 34.4, .25) - cyl(3.2, 20, 40), PL)
add('sensor plug body', 'plastic_black', turn([(0, 34), (3.2, 34), (3.2, 34.4), (3.7, 34.4), (3.7, 38), (2.9, 39), (2.7, 42.5), (0, 42.5)], 28) - join([ring(2.35, 5, z, z + .5) for z in (39.8, 40.9)]), PL)
c1 = spline([rp(162, 42), rp(162, 47.5), (-52.8, 15.6, -33.8), (-59, 12, -33.8), (-61.2, 5.6, -32.8), (-59.6, 1.2, -30.2), (-57, 0, -26.6), (-57, 0, -24.4)], 7); add('sensor cable', 'wire_black', sweep(c1, 1.6, 12), why='from the puck to the connector at the heel')
c2 = spline([rp(18, 42), (43.8, 13.4, -34.4), (47.3, 9.6, -38.2), (49, 4.6, -41.9), (50.2, 2.2, -43.5), (52.6, 2, -43.6)], 7); add('amplifier cable', 'wire_black', sweep(c2, 1.3, 12), why='amplifier to puck')
add('cable tie', 'tie', ring(1.6, 2.2, -.9, .9, .1) + box(1.8, 4., -1.4, 1.4, -1.2, 1.2, 0, .2) + box(3, 7.2, -.45, .45, .2, 1.0), [PL[1]@at(z=44.6, rz=70)])
# ---- heel connector on its bracket
br = xz(cs([rect(-52.1, -51, -27.4, -17.5), rect(-64, -51, -18.6, -17.5)]), -11, 11, .15) - cyl(3.9, -30, 0, x=-57) - join([alongX(cyl(1.62, -60, -45, x=y, y=-24)) for y in (-7.5, 7.5)]); br = br ^ (ext(rect(-64, -40, -11, 11, 2.5), -40, 0) + box(-54, -40, -11, 11, -40, 0))
add('heel connector bracket', 'stainless', br, why='carries the plug of the leg loom'); add('bracket screw M3', 'steel_black', screw(3, 6, 'button'), [at(-52.1, y, -24, ry=-90)@at(rz=y*9) for y in (-7.5, 7.5)], False)
m8 = cyl(3.6, -16.2, -8, .2) + thread(8, -16.2, -8.2, 1.) + turn([(0, -17.5), (5.6, -17.5), (5.6, -16.4), (5.3, -16.1), (0, -16.1)], 32) + cyl(3.88, -22.6, -17) - cyl(2.9, -12.5, 0)
add('M8 receptacle', 'brass', m8, [at(-57)], False, 'the harness plug screws on here'); add('receptacle insert', 'plastic_black', cyl(2.9, -12.5, -9.6, .15), [at(-57)]); add('receptacle pin', 'gold', cyl(.5, -9.7, -8.3, .15), [at(-57 + 1.6*cos(a), 1.6*sin(a)) for a in (45, 135, 225, 315)], False)
add('receptacle panel nut', 'brass', (cyl(4.9, 0, 2.2, n=6) ^ turn([(0, 0), (4.5, 0), (4.9, .4), (4.9, 1.8), (4.5, 2.2), (0, 2.2)], 32)) - cyl(3.88, -1, 4), [at(-57, 0, -20.8, rz=30)], False)
add('heat-shrink boot', 'heatshrink', turn([(0, -26.8), (2.15, -26.8), (2.4, -25.2), (4.25, -23.6), (4.25, -21.2), (3.88, -21.2), (3.88, -22.6), (0, -22.6)], 28) - cyl(1.6, -30, -24.4), [at(-57)])
# ---- labels, dirt
SL = [on(98, 0, PF)@at(rz=90)]; add('serial label', 'label', box(-10, 10, -3.2, 3.2, 0, .07, .5), SL); add('serial label print', 'heatshrink', text('FOOT K04-300', 1.8, .03).translate((0, 1.1, .055)) + text('SN 0004', 1.8, .03).translate((0, -1.5, .055)), SL)
gp = []
while len(gp) < 26:
    x, y = rng.uniform(-60, 128), rng.uniform(-38, 38); c = circle(1.25, x, y, 12)
    if abs(y) < hw(x) - 5 and (c ^ (lug + wellr + well)).area() < .35: gp.append((x, y))
add('grit caught in the tread', 'ceramic', sph(1.3, 10).scale((1.1, .9, .8)).rotate((20, 35, 10)), [on(x, y, RB - .75, rz=spin()) for x, y in gp], why='it has walked')
blob = lambda c, n, spread, r0, r1: cs([circle(rng.uniform(r0, r1), c[0] + rng.normal(0, spread[0]), c[1] + rng.normal(0, spread[1]), 14) for _ in range(n)]).offset(-.6, RD).offset(.6, RD)
free = OUTL.offset(-1.2) - lug - wellr
mud = [ev(ext(cs([c for c in (free ^ blob(p, n, sp, 1.6, 4.2)).decompose() if c.area() > 2]), RB - h, RB + .05)) for p, n, sp, h in (((-48, -9), 34, (9, 12), .9), ((88, 8), 40, (14, 15), .7), ((30, -20), 9, (12, 8), .5))]
add('dried mud in the tread', 'epoxy', warp(ev(mud[0] + mud[1] + mud[2]), 7.), why='sits behind the lugs that land first')
skin = OUTL.offset(.1) - OUTL.offset(-.9); dust = [ev(ext(cs([c for c in (skin ^ blob((x, y), n, (7, 4), 1.2, 3.4)).decompose() if c.area() > .6]), z, z + h)) for x, y, n, z, h in ((-60, -20, 9, -58.2, 2.6), (-50, 28, 7, -58.2, 1.7), (124, 32, 9, -58.2, 2.2), (134, -18, 8, -58.2, 3.), (60, -45, 8, -58.2, 1.2), (20, 42, 7, -58.2, 1.5))]
add('mud splashed on the side of the sole', 'epoxy', warp(join(dust), 7.))
# ---- bonding strap past the sensor
add('bonding strap, tinned braid', 'tinned', sweep(spline([(-39, -13.75, -25.3), (-39, -13.9, -28.5), (-39.2, -15.4, -34.5), (-38.8, -19, -39.6), (-38.2, -22.8, -40.95)], 6), 1, flat=(.9, 4.)), why='earths the foot past the glued sensor')
sx, sy = RIMS[1]; LG = ring(2.15, 4.1, 0, .6, .1) + box(-2., 2., 3.2, 5.6, 0, .6) + box(-2.35, 2.35, 4.4, 6.6, -.1, 1.5, 0, .2)
add('strap lug on the plate', 'tinned', LG, [on(sx, sy, top(sx) + .68)]); add('strap lug on the clevis', 'tinned', ring(1.6, 3.3, 0, .6, .1) + box(-1.7, 1.7, 2.6, 4.6, 0, .6) + box(-2.35, 2.35, 2.9, 5., -.0, 1.5, 0, .2), [at(-39, -13, -21.6, rx=90)@at(rz=180)])
add('strap screw M3', 'stainless', screw(3, 6, 'button'), [at(-39, -13.6, -21.6, rx=90)], False)
S.save()
