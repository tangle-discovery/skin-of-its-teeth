"""drive: the knee's motor drive in the rear bay of the thigh.  Modelled in a BOARD frame as a viewer behind the leg sees it: X right (= -x world), Y up (= y world), Z towards the viewer, Z 0 = rear face of the web (world z 24).
Ports kept: phase wires end at y 92 (world x 10, 14, 18, z 10), signal cable y 92 (world x -12, z 9), bus cables y 300 (world x +-5.5, z 13), jumpers and ribbon to the front bay meet the front bay's at world z 28.0 (x +-4.5 and 0, y 256)."""
from kit import *
import layout as L
rng = np.random.default_rng(4); S = Sub('drive'); W = at(z=24, ry=180)
def A(name, mat, m, T=None, why='', saw=True): return S.add(name, mat, m, [W@t for t in (T if T is not None else [EYE])], saw, why)
B0, B1 = 5.2, 6.8                                                   # board bottom and top
M3S = [(x, y) for x in (-18., 18.) for y in (98., 162.)]; M3L = [(x, y) for x in (-18., 18.) for y in (226., 290.)]; M25 = [(3.2, 117.), (0., 163.)]; M25L = [(-7., 223.6), (7., 223.6)]
hole = lambda P, r, z0, z1: join([cyl(r, z0, z1, x=x, y=y) for x, y in P])
PERM = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
def prof(P, w): return moved(ext(poly(P), -w/2, w/2), PERM)         # a profile drawn in (y, z), w wide in x
def txt(s, size, x=0, y=0, rot=0):
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    P = [np.asarray(q, float)[:-1] for q in TextPath((0, 0), s, size=size, prop=FontProperties(family='DejaVu Sans', weight='bold')).to_polygons() if len(q) > 3]; c = CrossSection.even_odd(P).simplify(size*.02); b = c.bounds()
    return c.translate((-(b[0] + b[2])/2, -(b[1] + b[3])/2)).rotate(rot).translate((x, y))
uni = lambda C: CrossSection.batch_boolean(list(C), mf.OpType.Add)
# ------------------------------------------------------------------ who sits where on the board
OCC = []; PADS = []; SILK = []
def take(x, y, w, h): OCC.append((x - w/2, x + w/2, y - h/2, y + h/2))
def free(x, y, w, h, g=.12):
    a, b, c, d = x - w/2 - g, x + w/2 + g, y - h/2 - g, y + h/2 + g
    return a > -19.8 and b < 19.8 and c > 94 and d < 298 and not any(a < q[1] and b > q[0] and c < q[3] and d > q[2] for q in OCC)
for x, y in M3S + M3L: take(x, y, 6.8, 6.8)
for x, y in M25: take(x, y, 5., 5.)
for x, y in M25L: take(x, y, 5., 5.)
take(0, 256, 16.4, 9.4)
for x0, x1, y0, y1 in ((-21, 21, 219.4, 221.1), (-21, 21, 274.4, 276.1)): take((x0 + x1)/2, (y0 + y1)/2, x1 - x0, y1 - y0)
# ------------------------------------------------------------------ tray, pads, board
slot = lambda z0, z1, g=0.: box(-8 - g, 8 + g, 251.5 - g, 260.5 + g, z0, z1, 4.4)
A('graphite interface sheet', 'thermal_pad', box(-21.2, 21.2, 92.5, 299.5, 0, .2, 2) - hole(M3S + M3L, 2., -1, 1) - slot(-1, 1, .62), why='carries heat from the drive into the thigh web')
FETX = (-12.7, 0., 12.7); LOW, HIGH = (127., 139.5), (174.5, 187.)
tray = box(-21.4, 21.4, 92.3, 299.7, .2, 6.8, 2.2, .25) - box(-20.1, 20.1, 93.6, 298.4, 3.2, 9, 1.6)  # rim top = board top: washers and lid sit on both
tray += join([box(x - 5.6, x + 5.6, a, b, 3.1, 4.2, 1., .2) for x in FETX for a, b in ((120.8, 145.8), (168.2, 193.4))])
tray += join([cyl(3.2, 3.1, B0, .2, x, y) for x, y in M3S + M3L] + [cyl(2.4, 3.1, B0, .2, x, y) for x, y in M25 + M25L]) + join([box(-20.2, 20.2, y - .6, y + .6, 3.1, 3.9) for y in (108., 151., 205., 248., 283.)])
tray -= hole(M3S + M3L, 1.65, -1, 9) + hole(M25 + M25L, 1.27, .8, 9) + slot(-1, 9, .6)
tray -= join([box(s*21.4 - .35, s*21.4 + .35, y, y + 1.1, -1, 5.6) for s in (-1, 1) for y in np.arange(104, 290, 2.6)])          # fine cooling grooves along both edges
A('machined heat spreader tray', 'al_black', tray, why='milled from 7 mm plate: carries the board, takes the heat of the transistors to the thigh')
A('gap pad under a transistor pair', 'thermal_pad', box(-5.3, 5.3, -12.2, 12.2, 4.2, 5.2, .4) , [at(x, y) for x in FETX for y in (133.25, 180.75)], 'soft pad between board and tray')
outline = rect(-19.9, 19.9, 93.8, 298.2, 1.5); holes = uni([circle(1.7, x, y) for x, y in M3S + M3L] + [circle(1.4, x, y) for x, y in M25 + M25L] + [rect(-8.2, 8.2, 251.3, 260.7, 4.4)])
A('board core, 1.6 mm', 'fr4', ext(outline - holes, B0, B1 - .05), why='glass-epoxy, eight copper layers')
# ------------------------------------------------------------------ building blocks for parts
def gull(l2, out, z, t, w): return prof([(l2 - .15, z - t/2), (l2 + .12, z - t/2), (l2 + .26, 0), (out, 0), (out, t), (l2 + .3 + t, t), (l2 + .14 + t, z + t/2), (l2 - .15, z + t/2)], w)
def toe(out, t, w): return prof([(out - .35, 0), (out + .3, 0), (out + .08, t*.8), (out - .04, t*1.35), (out - .35, t*1.2)], w)
def body(w, l, h, dot=True, z0=.08):
    b = Manifold.batch_hull([box(-w/2 + .12, w/2 - .12, -l/2 + .12, l/2 - .12, z0, h), box(-w/2, w/2, -l/2, l/2, h*.45, h*.55)])
    return b - cyl(min(.32, w*.09), h - .08, h + 1, x=-w/2 + min(.85, w*.16), y=-l/2 + min(.85, w*.16), n=14) if dot else b
def package(name, w, l, h, T, n, p, lw, out, four=False, label=(), size=.8, t=.15, why=''):
    """moulded package with gull-wing legs on its +-y sides (four: on all sides)"""
    P = [at(x, y, B1, rz=r) for x, y, r in T]; A(f'{name} body', 'chip', body(w, l, h), P, why)
    legs = [at(rz=q)@at(x=(i - (n - 1)/2)*p) for q in ((0, 90, 180, 270) if four else (0, 180)) for i in range(n)]
    A(f'{name} leg', 'tinned', gull(l/2, out, h*.5, t, lw), [a@b for a in P for b in legs]); A(f'{name} solder toe', 'solder', toe(out, t, lw*1.25), [a@b for a in P for b in legs])
    if label: A(f'{name} laser mark', 'epoxy', join([text(s, size, .015, h) .translate((0, (len(label)/2 - .5 - k)*size*1.35, 0)) for k, s in enumerate(label)]), P)
    for x, y, r in T:
        q = 2*out + .8; a, b = (q, q) if four else ((w, q) if r % 180 == 0 else (q, w)); take(x, y, a + .3, b)
        PADS.extend(rect(-lw*.7, lw*.7, out - .6, out + .4).translate(((i - (n - 1)/2)*p, 0)).rotate(k + r).translate((x, y)) for k in ((0, 90, 180, 270) if four else (0, 180)) for i in range(n))
        SILK.append((rect(-w/2 - .25, w/2 + .25, -l/2 + .2, l/2 - .2) - rect(-w/2 - .1, w/2 + .1, -l, l)).rotate(r).translate((x, y)) if not four else circle(.25, -w/2 - .2, -w/2 - .2).translate((x, y)))
def passive(name, w, l, h, mat, T, mark=None, fillet=.18, e=None):
    """two-terminal chip part, long along y"""
    e = e or l*.2; P = [at(x, y, B1 + .02, rz=r) for x, y, r in T]; A(f'{name}', mat, box(-w/2 + .02, w/2 - .02, -l/2 + e - .01, l/2 - e + .01, .02, h - .02, 0, min(.05, h*.08)), P)
    A(f'{name} end cap', 'tinned', join([box(-w/2, w/2, s*l/2 if s < 0 else l/2 - e, -l/2 + e if s < 0 else l/2, 0, h, 0, min(.06, h*.1)) for s in (-1, 1)]), P)
    A(f'{name} solder', 'solder', join([prof([(s*(l/2 - .05), -.02), (s*(l/2 + fillet*1.5), -.02), (s*(l/2 + fillet*.35), h*.3), (s*(l/2 - .05), h*.62)], w*1.05) for s in (-1, 1)]), P)
    if mark: A(f'{name} print', 'silk', text(mark, w*.62, .012, h).rotate((0, 0, 90)), P)
# ------------------------------------------------------------------ power stage: 12 transistors, 3 shunts, 3 drivers, 3 current sensors
FT = [(x, y, 180) for x in FETX for y in LOW] + [(x, y, 0) for x in FETX for y in HIGH]; FP = [at(x + rng.normal(0, .05), y + rng.normal(0, .06), B1, rz=r + rng.normal(0, .35)) for x, y, r in FT]
fb = Manifold.batch_hull([box(-4.75, 4.75, -4.65, 5., .02, 2.3), box(-4.95, 4.95, -4.85, 5.2, .9, 1.1)]) - cyl(.45, 2.2, 3, x=-3.9, y=-3.9, n=18) - box(-3.6, 3.6, 4.9, 6, .7, 3, .2) - box(-4.82, 4.82, 4.38, 9, -1, .52)
A('power transistor body', 'chip', fb, FP, 'half bridges: two in parallel for each switch')
A('power transistor drain tab', 'tinned', box(-4.8, 4.8, 4.4, 5.85, 0, .5, 0, .04) - box(-3, -1.6, 5.4, 7, -1, 1) - box(1.6, 3, 5.4, 7, -1, 1) , FP, 'heat and drain current leave here')
A('power transistor drain solder', 'solder', prof([(5.84, .01), (6.35, .01), (6.02, .22), (5.84, .42)], 9.9), FP)
lx = [(i - 3.5)*1.2 for i in range(8)]
A('power transistor source leg', 'tinned', gull(4.85, 5.85, 1., .5, .72).rotate((0, 0, 180)), [f@at(x=x) for f in FP for x in lx[1:]], 'seven legs carry the source current'); A('power transistor gate leg', 'tinned', gull(4.85, 5.85, 1., .5, .5).rotate((0, 0, 180)), [f@at(x=lx[0]) for f in FP], 'one leg for the gate')
A('power transistor leg solder', 'solder', toe(5.85, .4, .9).rotate((0, 0, 180)), [f@at(x=x) for f in FP for x in lx])
A('power transistor laser mark', 'epoxy', text('K04-T80', 1.35, .015, 2.3).translate((0, .9, 0)) + text('N 048', 1.05, .015, 2.3).translate((0, -1.1, 0)) + ext(rect(-3.6, 3.6, -2.25, -2.12), 2.3, 2.315), FP)
for x, y, r in FT: take(x, y, 10.6, 12.7)
for i, (x, y, r) in enumerate(FT): PADS.append(rect(-5.1, 5.1, -6.5, 6.6).translate((x, y)))
SH = [(x, 149.6, 90) for x in FETX]
passive('current shunt, metal strip', 3.2, 6.4, .9, 'al_grey', SH, 'R001', .3, 1.3)
for x, y, r in SH: take(x, y, 7.4, 3.5); PADS.append(rect(x - 3.9, x + 3.9, y - 1.8, y + 1.8))
package('gate driver', 5., 4.4, 1.5, [(x, 156.3, 0) for x in (-10.8, 0., 10.8)], 7, .65, .28, 3.2, label=('GD 04', '3107'), size=.95, why='switches one half bridge')
STX = (-17., -9.9, -2.8); STY = 109.
package('current sensor', 4.9, 3.9, 1.6, [(x, 116.9, 0) for x in (-15.6, -9., -2.4)], 4, 1.27, .45, 3., label=('CS 50', 'K04'), size=.95, t=.2, why='measures the current of one phase')
package('bus transceiver', 4.9, 3.9, 1.6, [(12.6, 118., 90)], 4, 1.27, .45, 3., label=('TR 485',), size=.85, t=.2, why='speaks with the joint sensor')
# ------------------------------------------------------------------ bus capacitors
CX = [-17.2 + 4.3*i for i in range(9)]; passive('ceramic bus capacitor 1812', 3.2, 4.5, 2.5, 'ceramic', [(x, 196.9, rng.normal(0, .8)) for x in CX], None, .35, .6)
for x in CX: take(x, 196.9, 3.5, 5.5); PADS.append(rect(x - 1.7, x + 1.7, 194., 199.8))
CAN = [(x, y) for x in (-11.6, 0., 11.6) for y in (231.8, 243.4)]; a = np.linspace(0, 90, 6); cr = 5.
can = turn([(0, .6), (cr - .5, .6), (cr - .1, 1.), (cr, 1.5), (cr, 2.3), (cr - .45, 2.7), (cr - .45, 3.), (cr, 3.4), *[(cr - .7 + .7*cos(q), 12. + .7*sin(q)) for q in a], (cr - .9, 12.7), (cr - 1.1, 12.55), (0, 12.55)], 56)
can -= join([box(-3.6, 3.6, -.09, .09, 12.43, 13).rotate((0, 0, q)) for q in (0, 60, 120)])
CP = [at(x, y, B1, rz=rng.normal(0, 3.)) for x, y in CAN]
A('electrolytic can', 'al_clear', can, CP, 'holds the bus steady; the scored lid opens before the can bursts')
A('electrolytic can polarity print', 'plastic_black', ext((circle(4., n=48) - rect(-9, 2.35, -9, 9)), 12.55, 12.565), CP); A('electrolytic can value print', 'plastic_black', text('180', 1.7, .015, 12.55).rotate((0, 0, -90)).translate((-1.9, 0, 0)) + text('63 V', 1.35, .015, 12.55).rotate((0, 0, -90)).translate((.2, 0, 0)), CP)
A('electrolytic can base', 'plastic_black', ext(poly([(-5.1, -5.1), (3.6, -5.1), (5.1, -3.6), (5.1, 3.6), (3.6, 5.1), (-5.1, 5.1)]), 0, 1.5, .1) - can, CP)
A('electrolytic can tab', 'tinned', join([box(-.4, .4, s*5. if s > 0 else -6.1, 6.1 if s > 0 else -5., 0, .2) for s in (-1, 1)]), CP); A('grommet round a can', 'rubber', ring(5., 5.75, 15.2, 17.9, .2), [at(x, y) for x, y in CAN], 'damps the can against the lid')
for x, y in CAN: take(x, y, 10.6, 12.6)
# ------------------------------------------------------------------ control: processor, crystal, regulators, coil, header, LEDs
MX, MY = -9., 210.6
package('motor processor', 10., 10., 1.4, [(MX, MY, 0)], 16, .5, .22, 6., True, ('KNEE 04', 'K04-U1', '2612'), 1.25, .13, 'closes the current loop')
A('crystal base', 'ceramic', box(-1.25, 1.25, -1.6, 1.6, 0, .5), [at(-18.3, 206.6, B1)]); A('crystal lid', 'stainless', box(-1.05, 1.05, -1.4, 1.4, .5, .85, .3, .05), [at(-18.3, 206.6, B1)], 'the clock'); take(-18.3, 206.6, 2.8, 3.6); PADS.append(rect(-19.7, -16.9, 204.9, 208.3))
IX, IY = 13.6, 211.3                                                # toroid with its visible turns
A('ring core', 'chip', ring(2.5, 5., .55, 3.75, .35, 48), [at(IX, IY, B1)], 'filters the supply of the logic')
nt = 17; t = np.linspace(0, 1, nt*22 + 1); ph = np.radians(28 + 304*t); th = 2*PI*nt*t; se = lambda v: np.sign(v)*np.abs(v)**.45; w = np.sin(np.arange(len(t))*.021)*.05
rw = A('ring core winding', 'copper_enamel', sweep(np.c_[(3.75 + (1.62 + w*.5)*se(np.cos(th)))*np.cos(ph + w), (3.75 + 1.62*se(np.cos(th)))*np.sin(ph + w), 2.25 + 1.95*se(np.sin(th))], .3, 8), [at(IX, IY, B1)], '17 turns by hand')
A('ring core lead', 'copper_enamel', sweep(bend([(0, 0, 2.1), (.5, 0, 2.1), (1.1, 0, 1.6), (1.1, 0, .1)], .4, .25), .3, 8), [at(IX, IY, B1)@at(rz=q)@at(x=5.3) for q in (28, -28)]); A('ring core lead solder', 'solder', turn([(0, 0), (.85, 0), (.45, .3), (.34, .6), (0, .6)], 16), [at(IX, IY, B1)@at(rz=q)@at(x=6.4) for q in (28, -28)])
A('adhesive under the ring core', 'epoxy', turn([(0, 0), (5.7, 0), (5.45, .3), (5.05, 1.1), (4.7, .56), (0, .56)], 40) - rw - ring(2.5, 5., .55, 3.75, .35, 48), [at(IX, IY, B1)], 'keeps it still when the leg lands'); take(IX, IY, 13.2, 12.2)
HX, HY = .7, 209.; hp = [at(HX + 1.27*(i - .5), HY + 1.27*(j - 2), B1) for i in range(2) for j in range(5)]
A('programming header pin', 'gold', Manifold.batch_hull([box(-.2, .2, -.2, .2, 0, 4.6), box(-.1, .1, -.1, .1, 0, 4.9)]), hp); A('programming header', 'plastic_black', join([box(-.62, .62, -.62, .62, 0, 1.6, 0, .12).translate((HX + 1.27*(i - .5), HY + 1.27*(j - 2), B1)) for i in range(2) for j in range(5)] + [box(HX - 1.2, HX + 1.2, HY - 3.1, HY + 3.1, B1, B1 + 1.4)]) - join([box(-.19, .19, -.19, .19, 1, 9).translate((HX + 1.27*(i - .5), HY + 1.27*(j - 2), 0)) for i in range(2) for j in range(5)]), why='loads the program; closed by the lid label in service'); take(HX, HY, 3.2, 7.2)
def regulator(name, x, y, r, label):
    P = [at(x, y, B1, rz=r)]; A(f'{name} body', 'chip', body(6.4, 3.5, 1.6), P); A(f'{name} tab', 'tinned', gull(1.75, 3.5, .8, .28, 3.), P, 'cools it'); A(f'{name} leg', 'tinned', gull(1.75, 3.5, .8, .28, .7).rotate((0, 0, 180)), [P[0]@at(x=q) for q in (-2.3, 0, 2.3)]); A(f'{name} solder', 'solder', toe(3.5, .25, 3.2), P)
    A(f'{name} leg solder', 'solder', toe(3.5, .25, .9).rotate((0, 0, 180)), [P[0]@at(x=q) for q in (-2.3, 0, 2.3)]); A(f'{name} mark', 'epoxy', text(label, 1.1, .015, 1.6), P); take(x, y, *((7, 8) if r % 180 == 0 else (8, 7)))
regulator('5 V regulator', 16., 201.6, 90, '5V0') if free(16., 201.6, 8, 7) else regulator('5 V regulator', 14.9, 268., 0, '5V0'); regulator('12 V regulator', -14.4, 251.6, 0, '12V0'); regulator('3.3 V regulator', 14.4, 251.6, 0, '3V3')
# ------------------------------------------------------------------ phase terminals: post, stud, lug, nut, wire to y 92
def lug(R, d, tk, ro, ri, y1, Lb, zb):
    """crimp lug: ring round the origin, barrel along +y with its axis at height zb"""
    n = ext(circle(R, n=40) + rect(-R*.62, R*.62, 0, y1 - .6, .2), 0, tk, .08); tr = Manifold.batch_hull([box(-R*.62, R*.62, y1 - 1.9, y1 - 1.7, 0, tk), cyl(ro, 0, .2, n=28).rotate((-90, 0, 0)).translate((0, y1, zb))])
    b = cyl(ro, 0, Lb, .12, n=28).rotate((-90, 0, 0)).translate((0, y1, zb)); m = n + tr + b - cyl(ri, 1., 90, n=28).rotate((-90, 0, 0)).translate((0, y1, zb)) - cyl(d/2 + .12, -1, tk + 1, n=32) - cyl(R*.93, tk, 9, n=40)
    return m - box(-.55, .55, y1 + Lb*.32, y1 + Lb*.62, zb + ro - .4, zb + ro + 1, .2)
FAN = (3., 14.5, 29.); Z1 = 10.; post = box(-3.05, 3.05, -3.05, 3.05, 0, Z1 - B1, .6, .25) - cyl(1.52, .5, 9, n=24); SP = [at(x, STY) for x in STX]
A('phase terminal post', 'brass', post, [at(x, STY, B1) for x in STX], 'soldered block that takes a phase lug'); A('phase terminal solder', 'solder', ext(rect(-3.65, 3.65, -3.65, 3.65, .9), 0, .12) + Manifold.batch_hull([ext(rect(-3.6, 3.6, -3.6, 3.6, .9), .05, .12), ext(rect(-3.1, 3.1, -3.1, 3.1, .6), .5, .6)]) - box(-3.05, 3.05, -3.05, 3.05, -1, 2, .6), [at(x, STY, B1) for x in STX])
A('M3 phase stud', 'steel_plain', thread(3., B1 + .6, 15.3), SP); plug = lug(2.95, 3., .7, 1.7, 1.15, 4.4, 4.8, 1.55); A('M3 phase lug', 'tinned', plug, [at(x, STY, Z1, rz=180 - q) for x, q in zip(STX, FAN)], 'crimped to the motor lead')
A('M3 washer', 'stainless', washer(3., 6., .5), [at(x, STY, Z1 + .7) for x in STX]); A('M3 spring washer', 'steel_plain', spring_washer(3.), [at(x, STY, Z1 + 1.2, rz=rng.uniform(0, 360)) for x in STX]); NA = [rng.uniform(0, 60) for _ in STX]
A('M3 phase nut', 'steel_plain', nut(3.), [at(x, STY, Z1 + 1.95, rz=a) for x, a in zip(STX, NA)]); A('phase nut paint mark', 'paint_mark', (box(1.5, 2.47, -.4, .42, 2.39, 2.45) + box(2.44, 2.53, -.4, .35, .2, 2.42) + box(2.3, 2.93, -.45, .3, -.76, -.69)).rotate((0, 0, 30)), [at(x, STY, Z1 + 1.95, rz=a) for x, a in zip(STX, NA)], 'shows if it turns')
for x in STX: take(x, STY, 7.0, 7.4)
WX = (-18., -14., -10.); COL = ('blue', 'yellow', 'red')
for x, wx, c, q in zip(STX, WX, COL, FAN):
    F = at(x, STY, Z1 + 1.55, rz=-q); f = lambda y, X=0., Z=0.: (F@np.array([X, -y, Z, 1.]))[:3]; e = f(9.95); d = f(1.) - f(0.)
    P = spline([f(9.25), e, (e + 2.2*d)*.5 + np.array([wx, 96.8, 13.2])*.5, (wx, 94.2, 13.9), (wx, 92., 14.)], 7)
    A(f'phase lead, {c}', f'wire_{c}', sweep(P, 1.5, 24), why='silicone, 1.5 mm2: motor lead from the port into its lug'); A(f'phase strands, {c}', 'copper_bare', join([cyl(.33, 0, 3.84, n=8).rotate((90, 0, 0)).translate((.74*cos(k), -5.45, .74*sin(k))) for k in range(0, 360, 60)] + [cyl(.4, 0, 3.84, n=8).rotate((90, 0, 0)).translate((0, -5.45, 0))]), [F])
    A(f'phase lug sleeve, {c}', 'heatshrink', moved(sweep(np.array([(0, y, 0) for y in np.linspace(-6.6, -9.9, 8)]), np.array([1.78, 1.86, 1.86, 1.82, 1.74, 1.72, 1.72, 1.68]), 26) - cyl(1.7, 0, 2.72, n=28).rotate((90, 0, 0)).translate((0, -6.5, 0)), F) - sweep(P, 1.5, 24), why='seals the crimp')
def tie(name, x0, x1, z0, z1, y, r):
    q = rect(x0, x1, z0, z1, r); out = moved(ext(q.offset(.55, mf.JoinType.Round, 2., 24) - q, -1.2, 1.2), PERM@np.eye(4)); R = np.array([[1, 0, 0, 0], [0, 0, 1, y], [0, 1, 0, 0], [0, 0, 0, 1.]])    # ring lies in x-z
    m = ext(q.offset(.55, mf.JoinType.Round, 2., 24) - q, -1.2, 1.2).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y], [0, 1, 0, 0]], float)); xm = (x0 + x1)/2 + 2.
    A(name, 'tie', m + box(xm - 1.9, xm + 1.9, y - 1.9, y + 1.9, z1 + .4, z1 + 2.5, .3, .15) + box(xm - .45, xm + .45, y - 1.1, y + 1.1, z1 + 2.4, z1 + 4.1), why='holds the leads together')
tie('cable tie on the phase leads', -19.62, -8.38, 12.34, 15.5, 94.2, 1.5)
# ------------------------------------------------------------------ signal connector, plug, cores, jacket
sx = 10.; P2 = [(sx + 1.5*(i - 2), 8.7 + 1.6*j) for j in range(2) for i in range(5)]
hd = box(5.3, 14.7, 107., 114., B1, 12.6, .3, .15) - box(5.85, 14.15, 106, 112.4, 7.35, 12.05) - box(8.5, 11.5, 106, 110.2, 11.9, 13); hd += box(4.4, 5.4, 109, 112.5, B1, 8.4, 0, .12) + box(14.6, 15.6, 109, 112.5, B1, 8.4, 0, .12)
A('10-way header', 'plastic_white', hd, why='board side of the latching signal connector'); A('10-way header contact', 'gold', box(-.25, .25, 107.8, 114.2, -.25, .25, 0, .06), [at(x, 0, z) for x, z in P2])
A('10-way header tail', 'tinned', sweep(bend([(0, 113.8, 0), (0, 114.9, 0), (0, 114.9, -1.5), (0, 115.3, -1.75), (0, 115.9, -1.78)], .35, .3), 1, flat=(.5, .3)), [at(x, 0, 8.7) for x, z in P2[:5]] ); A('10-way header upper tail', 'tinned', sweep(bend([(0, 113.8, 0), (0, 114.5, 0), (0, 114.5, -3.1), (0, 114.55, -3.38)], .35, .3), 1, flat=(.4, .3)), [at(x + .75, 0, 10.3) for x, z in P2[:5]])
A('header solder tab', 'tinned', box(-.6, .6, 109.4, 112.1, B1, B1 + .3), [at(x=3.9 + .3), at(x=15.8)]); take(10., 111.8, 13., 9.8)
pg = box(5.9, 14.1, 100.4, 112., 7.4, 11.95, .2, .12) - join([box(x - .5, x + .5, 107.6, 113, z - .5, z + .5) for x, z in P2] + [cyl(.52, 0, 5, n=14).rotate((-90, 0, 0)).translate((x, 100., z)) for x, z in P2]) + box(8.7, 11.3, 100.8, 109.8, 12.0, 12.55, .2, .1) + box(8.7, 11.3, 104., 106., 11.8, 12.1) + box(8.7, 11.3, 100.8, 103., 12.4, 13., .3, .12)
pg += prof([(107.6, 12.5), (109.7, 12.5), (108.6, 13.05), (107.6, 13.05)], 2.6).translate((10., 0, 0)); A('10-way plug with latch', 'plastic_black', pg, why='crimp housing; its tongue snaps under the header')
CO = ['red', 'black', 'blue', 'yellow', 'white', 'orange', 'white', 'black']; jx, jz = 12., 15.
for i, c in enumerate(CO):
    x, z = P2[i + (i > 4)]; q = 202.5 + 45*i if i < 4 else 157.5 - 45*(i - 4); e = np.array([jx + 1.08*cos(q), 94.9, jz + 1.08*sin(q)])
    A(f'signal core {i + 1}, {c}', f'wire_{c}', sweep(spline([e - (0, 1.2, 0), e, (.6*e[0] + .4*x + rng.normal(0, .15), 96.6, .72*e[2] + .28*z + rng.normal(0, .15)), (.15*e[0] + .85*x, 98.8, .1*e[2] + .9*z), (x, 100.5, z), (x, 102.6, z)], 5), .39, 8), why='sensor supply, clock, data and winding temperature' if i == 0 else '')
A('blanking pin in a free way', 'plastic_white', cyl(.52, 0, 3., .1, n=14).rotate((-90, 0, 0)), [at(P2[j][0], 99.7, P2[j][1]) for j in (5, 9)], 'keeps dirt out of unused ways')
A('signal cable jacket', 'rubber', cyl(1.75, 0, 2.6, .1, n=24).rotate((-90, 0, 0)).translate((jx, 92, jz)), why='from the port'); A('signal cable end sleeve', 'heatshrink', (cyl(1.95, 0, 2.6, .15, n=24) - cyl(1.75, -1, 1.6, n=24) - join([cyl(.42, 1., 9, n=8).translate((1.08*cos(45*i + 22.5), -1.08*sin(45*i + 22.5), 0)) for i in range(8)])).rotate((-90, 0, 0)).translate((jx, 93., jz)))
rg = circle(2.75, n=36) - circle(1.95, n=32) - poly([(0, 0), (4*cos(125), 4*sin(125)), (0, 9), (4*cos(55), 4*sin(55))])
sad = ext(rg, 0, 2.6, .15).rotate((90, 0, 0)).translate((jx, 96.6, jz)) + Manifold.batch_hull([box(jx - 2., jx + 2., 94., 96.6, 7.6, 7.8), box(jx - 1.1, jx + 1.1, 94., 96.6, jz - 2.6, jz - 2.2)]) + box(jx - 2.6, jx + 2.6, 93.9, 97.3, B1, B1 + 1., .5, .15); A('snap-in cable saddle', 'plastic_white', sad, why='takes the pull before the connector does'); take(jx, 95.8, 5.6, 4)
# ------------------------------------------------------------------ bus terminals, fuse, surge diode
BY = 288.4; BP = [(-5.5, 'red'), (5.5, 'black')]; Z2 = 8.6
A('bus terminal post', 'brass', box(-4.1, 4.1, -4., 4., 0, Z2 - B1, .8, .25) - cyl(2.02, .4, 9, n=28), [at(x, BY, B1) for x, c in BP]); A('M4 bus stud', 'steel_plain', thread(4., B1 + .5, 15.6), [at(x, BY) for x, c in BP]); A('bus terminal solder', 'solder', Manifold.batch_hull([ext(rect(-4.7, 4.7, -4.6, 4.6, 1), 0, .08), ext(rect(-4.12, 4.12, -4.02, 4.02, .8), .5, .6)]) - box(-4.1, 4.1, -4., 4., -1, 2, .8), [at(x, BY, B1) for x, c in BP])
A('M4 bus lug', 'tinned', lug(4.0, 4., .9, 2.1, 1.5, 5.3, 4., 11. - Z2), [at(x, BY, Z2) for x, c in BP], 'crimped to the battery cable'); A('M4 washer', 'stainless', washer(4., 7.6, .6), [at(x, BY, Z2 + .9) for x, c in BP]); A('M4 spring washer', 'steel_plain', spring_washer(4.), [at(x, BY, Z2 + 1.5, rz=rng.uniform(0, 360)) for x, c in BP]); A('M4 bus nut', 'steel_plain', nut(4., 3.), [at(x, BY, Z2 + 2.5, rz=a) for (x, c), a in zip(BP, (12, 41))]); A('bus nut paint mark', 'paint_mark', (box(2., 3.28, -.5, .55, 2.99, 3.05) + box(3.26, 3.36, -.5, .45, .3, 3.02) + box(3.2, 3.75, -.5, .4, -1.01, -.93)).rotate((0, 0, 30)), [at(x, BY, Z2 + 2.5, rz=a) for (x, c), a in zip(BP, (12, 41))])
for x, c in BP:
    A(f'bus cable, {c}', f'wire_{c}', cyl(2., 0, 2.6, n=28).rotate((-90, 0, 0)).translate((x, 297.4, 11.)), why='4 mm cable, meets the harness at y 300'); A(f'bus strands, {c}', 'copper_bare', cyl(1.5, 0, 2.4, n=20).rotate((-90, 0, 0)).translate((x, 295., 11.))); A(f'bus lug boot, {c}', 'heatshrink', (turn([(2.1, 0), (2.42, .1), (2.5, .9), (2.42, 2.4), (2.25, 4.1), (2., 4.2)], 30) + ring(2., 2.4, 1.9, 4.)).rotate((-90, 0, 0)).translate((x, 295.6, 11.)) - cyl(2.1, 0, 2.1, n=28).rotate((-90, 0, 0)).translate((x, 295.6, 11.)), why='shrunk over crimp and cable')
    take(x, BY, 9.8, 9.6)
take(0, 296, 18, 5)
A('fuse body', 'ceramic', box(-3.4, 3.4, -1.6, 1.6, .1, 3.2, .1, .1), [at(-7.4, 280.3, B1)], 'opens if a transistor shorts the battery'); A('fuse end cap', 'tinned', box(-1.2, 1.2, -1.75, 1.75, 0, 3.35, .15, .12), [at(-7.4 + s*4.1, 280.3, B1) for s in (-1, 1)]); A('fuse print', 'silk', text('T 40 A', 1.35, .015, 3.2), [at(-7.4, 280.3, B1)]) ; A('fuse solder', 'solder', prof([(-1.9, 0), (1.9, 0), (1.72, .5), (-1.72, .5)], 3.5), [at(-7.4 + s*4.1, 280.3, B1) for s in (-1, 1)]); take(-7.4, 280.3, 12., 4.4); PADS.append(rect(-13.2, -1.6, 278, 282.6))
A('surge diode body', 'chip', body(5.9, 6.6, 2.3, False), [at(6.6, 280., B1, rz=90)], 'eats the voltage when the knee brakes'); A('surge diode tab', 'tinned', join([box(-1.5, 1.5, 3.2 if s > 0 else -4., 4. if s > 0 else -3.2, 0, 1.2, .1) for s in (1, -1)]), [at(6.6, 280., B1, rz=90)]); A('surge diode band', 'silk', box(-2.7, 2.7, 1.9, 2.6, 2.3, 2.315), [at(6.6, 280., B1, rz=90)]); take(6.6, 280., 9., 6.2)
vd = turn([(0, -1.5), (3.6, -1.5), (4.3, -1.15), (4.6, -.4), (4.6, .4), (4.3, 1.15), (3.6, 1.5), (0, 1.5)], 48).rotate((0, 90, 0)) + Manifold.batch_hull([box(-.8, .8, -3.2, -1.8, -5.4, -4.2), box(-.8, .8, -3., -2., -2, -1)]) + Manifold.batch_hull([box(-.8, .8, 1.8, 3.2, -5.4, -4.2), box(-.8, .8, 2., 3., -2, -1)])
A('varistor disc', 'wire_blue', vd, [at(-12.2, 289.6, B1 + 6.3, rz=2.5)], 'eats the spikes of the battery cable'); A('varistor lead', 'tinned', cyl(.32, 0, 1.6, n=10), [at(-12.2 + d, 289.6 + q, B1 - .3) for d, q in ((.1, -2.5), (-.1, 2.5))]); A('varistor print', 'silk', text('V 60', 1.7, .02, 0).rotate((90, 0, 90)).rotate((0, 0, 2.5)), [at(-12.2 + 1.495, 289.6, B1 + 6.4)])
A('film capacitor', 'plastic_white', box(-1.75, 1.75, -5.4, 5.4, .3, 9., .15, .2) + join([box(-1.5, 1.5, q - .5, q + .5, 0, .4) for q in (-4.6, 4.6)]), [at(12.35, 290.4, B1, rz=-1.2)], 'feeds the fast edges'); A('film capacitor print', 'plastic_black', text('4u7  100 V', 1.35, .02, 9.).rotate((0, 0, 90)).translate((-.05, 0, 0)), [at(12.35, 290.4, B1, rz=-1.2)])
A('film capacitor lead', 'tinned', cyl(.35, 0, .6, n=10), [at(12.35, 290.4 + q, B1 - .3) for q in (-3.75, 3.75)]); A('radial lead solder', 'solder', turn([(0, 0), (.95, 0), (.5, .22), (.36, .55), (0, .55)], 16), [at(-12.1, 287.1, B1), at(-12.3, 292.1, B1)]); take(-12.2, 289.6, 3.6, 9.8); take(12.35, 290.4, 4., 11.4)
A('code label', 'label', box(-2.1, 2.1, -2.1, 2.1, 0, .08, .3), [at(0, 294.7, B1 + .001, rz=1.6)]); mr = np.random.default_rng(12).random((10, 10)) < .5; mr[:, 0] = True; mr[0, :] = True; mr[-1, :] = np.arange(10) % 2 == 0; mr[:, -1] = np.arange(10) % 2 == 1
A('code label print', 'plastic_black', ext(uni([rect(-1.75 + .35*i, -1.75 + .35*i + .351, -1.75 + .35*j, -1.75 + .35*j + .351) for i in range(10) for j in range(10) if mr[i, j]]), .08, .095), [at(0, 294.7, B1 + .001, rz=1.6)], 'our own serial number, machine-read')
take(6.9, 217.6, 1.8, 1.1); take(17.2, 202.4, 4.6, 4.2); take(18.75, 172.7, 2.1, 2.); take(-11.2, 296.7, 6., 1.7); take(11., 297.0, 4., 1.5); take(-.6, 97., 12.4, 4.4); take(-7.4, 283.6, 0.1, .1)
# ------------------------------------------------------------------ through the web to the front bay
A('web slot grommet', 'rubber', slot(-3.98, .2, -.02) + slot(.1, 3., .5) - box(-3.05, 3.05, 255.55, 256.45, -9, 9) - cyl(1.5, -9, 9, x=4.5, y=256) - cyl(1.5, -9, 9, x=-4.5, y=256), why='guards ribbon and jumpers in the web slot')
for x, c in ((4.5, 'red'), (-4.5, 'black')): A(f'jumper to the front bay, {c}', f'wire_{c}', sweep(bend([(x, 256, -4), (x, 256, 11.), (x*1.9, 266.5, 11.4), (x*1.9, 266.5, 7.6)], 3., .6), 1.5, 14), why='feeds the front bay'); A(f'jumper solder, {c}', 'solder', turn([(0, 0), (2.4, 0), (1.9, .4), (1.55, 1.5), (0, 1.5)], 20), [at(x*1.9, 266.5, B1)]); take(x*1.9, 266.5, 5, 5)
rb = [(0, 256, -4), (0, 256, 9.3), (0, 262, 10.2), (0, 264.6, 9.4)]; rib = bend(rb, 2.5, .6); A('ribbon to the front bay', 'wire_white', join([sweep(rib + (-2.6 + .743*i, 0, 0), .41, 8) for i in range(1, 8)]), why='joint data to the front bay'); A('ribbon marked core', 'wire_red', sweep(rib + (-2.62, 0, 0), .4, 8)); A('ribbon connector', 'plastic_black', box(-4.6, 4.6, 264., 269.5, B1, 11.2, .2, .15)); take(0, 266.8, 9.6, 6)
# ------------------------------------------------------------------ lid
Zp, Zt, Zf = 15.5, 17.2, 20.9
fr = rect(-21.4, 21.4, 219.5, 276., 2.); inn = rect(-20.1, 20.1, 221., 274.5, 1.2)
lid = ext(fr, 7.4, Zt, .3) - ext(inn, 7., Zp) + join([box(min(s*14.8, s*21.4), max(s*14.8, s*21.4), 274., 294.4, 12.3, Zp, 1.6, .25) + cyl(3.3, B1, 13, .2, s*18, 290., 56) + cyl(3.55, 7.4, Zp + .1, x=s*17.8, y=226., n=48) + cyl(3.05, 7.4, Zp + .1, x=s*7, y=223.6, n=40) + Manifold.batch_hull([box(min(s*15.4, s*20.8), max(s*15.4, s*20.8), 275., 276, 12.5, 17), box(min(s*15.4, s*20.8), max(s*15.4, s*20.8), 275., 279, 12.5, 15.4)]) for s in (-1, 1)])
fins = join([Manifold.batch_hull([box(x - .62, x + .62, 219.9, 275.6, Zt - .1, Zt), box(x - .4, x + .4, 220.6, 274.9, Zf - .1, Zf)]) for x in np.linspace(-20.4, 20.4, 15)]); FD = (-14.2, 14.2, 259.6, 273.6)
fins = fins - box(FD[0] - .9, FD[1] + .9, FD[2] - .9, 280, 0, 30) - join([cyl(6.35, 0, 30, x=x, y=y) for x, y in CAN] + [cyl(3.7, 0, 30, x=x, y=y) for x, y in M3L[::2]] + [cyl(3.1, 0, 30, x=x, y=y) for x, y in M25L]) + box(*FD, Zt - .1, 18.6, 1., .2)
wt = text('CAUTION  48 V', 2.5, .3, 18.5).translate((0, 270.6, 0)) + text('CAPACITORS HOLD CHARGE', 1.45, .3, 18.5).translate((0, 267.3, 0))
cb = join([box(x - 5.45, x + 5.45, y - 5.45, y + 5.45, 6, 8.7, 1.) for x, y in CAN]); lid = lid + fins - cb - join([cyl(5.76, 10, 30, x=x, y=y) for x, y in CAN]) - hole(M3L, 1.7, 0, 40) - hole(M25L, 1.4, 0, 40) - hole(M3L, 3.35, Zp, 40) - hole(M25L, 2.7, Zp, 40) - wt; A('finned lid', 'al_black', lid, why='milled; stiffens the board and cools it, the can tops look through')
A('lid warning, filled engraving', 'silk', wt ^ box(-20, 20, 250, 280, 18.5, 18.57)); A('lid gasket', 'rubber', ext(fr.offset(-.05) - rect(-20.3, 20.3, 220.7, 274.8, 1.2) - uni([circle(3.6, x, y) for x, y in M3L]) + uni([circle(3.4, x, 226.) - circle(1.8, x, 226.) for x in (-17.9, 17.9)]), B1, 7.4) - cb, why='keeps sweat and dust out')
lw, lh = 26., 5.4; A('foil label', 'label', box(-lw/2, lw/2, 260.3, 260.3 + lh, 18.6, 18.66, .5)); bar = []; x = -12.2
while x < -4.4: w = rng.choice([.14, .28, .42]); bar.append(rect(x, x + w, 261., 265.)); x += w + rng.choice([.16, .3])
A('foil label print', 'plastic_black', ext(uni(bar + [txt('KNEE DRIVE', 1.75, 4.2, 264.2), txt('K04-203  48 V DC', 1.25, 4.2, 261.7)]), 18.66, 18.675), why='type and part number')
# ------------------------------------------------------------------ screws
sA = [rng.uniform(0, 60) for _ in range(12)]; w3, s3 = washer(3., 6.4, .5), spring_washer(3.); zs = B1 + .5 + .75
A('M3 board screw, button head', 'stainless', screw(3., 11.4, 'button'), [at(x, y, zs, rz=a) for (x, y), a in zip(M3S, sA)], 'clamps board and tray to the thigh web', False)
A('M3 flat washer', 'stainless', w3, [at(x, y, B1) for x, y in M3S] + [at(x, y, Zp) for x, y in M3L]); A('M3 split washer', 'steel_plain', s3, [at(x, y, B1 + .5, rz=rng.uniform(0, 360)) for x, y in M3S] + [at(x, y, Zp + .5, rz=rng.uniform(0, 360)) for x, y in M3L])
A('M3 long lid screw', 'steel_black', screw(3., 7., 'socket', shoulder=(2.94, 13.2)), [at(x, y, Zp + 1.25, rz=a) for (x, y), a in zip(M3L, sA[4:])], 'goes through lid, board and tray into the web', False)
A('M2.5 board screw', 'stainless', screw(2.5, 5.2, 'socket'), [at(x, y, B1 + .45, rz=a) for (x, y), a in zip(M25, sA[8:])], saw=False); A('M2.5 washer', 'stainless', washer(2.5, 4.8, .45), [at(x, y, B1) for x, y in M25] + [at(x, y, Zp) for x, y in M25L]); A('M2.5 lid screw', 'steel_black', screw(2.5, 5., 'socket', shoulder=(2.45, 9.4)), [at(x, y, Zp + .45, rz=a) for (x, y), a in zip(M25L, sA[10:])], saw=False)
A('screw paint mark', 'paint_mark', box(1.5, 2.06, -.42, .5, 2.98, 3.05) + sector(2.2, 2.31, -10, 11, .5, 2.8) + box(2.7, 3.15, -.5, .45, -.76, -.69), [at(x, y, Zp + 1.25, rz=q) for (x, y), q in zip(M3L, (200, 35, 118, 300))], 'hand-drawn: shows if it turns')
# ------------------------------------------------------------------ small parts: real groups first, then the free ground filled in rows
for x in (-6.35, 6.35):
    for y in (133.5, 180.9): take(x, y, 1.2, 17.4)
KP = dict(r0402=[], c0402=[], c0603=[], r0603=[], c0805=[]); DIM = dict(r0402=(.5, 1., .35), c0402=(.5, 1., .5), c0603=(.8, 1.6, .8), r0603=(.8, 1.6, .45), c0805=(1.25, 2., 1.25)); NM = dict(r='R', c='C'); cnt = dict(r=10, c=20); REF = []
def put(k, x, y, r=0, ref=True):
    w, l, h = DIM[k]; a, b = (w, l + .5) if r % 180 == 0 else (l + .5, w)
    if not free(x, y, a, b): return False
    take(x, y, a, b); KP[k].append((x, y, r + rng.normal(0, 1.1))); cnt[k[0]] += 1; PADS.append(rect(-w*.55, w*.55, -l/2 - .3, l/2 + .3).rotate(r).translate((x, y)))
    if ref: REF.append((NM[k[0]] + str(cnt[k[0]]), x, y, a, b, r))
    return True
for gx in (-10.8, 0., 10.8):
    for j, k in enumerate(('r0603', 'c0603', 'r0402', 'c0805', 'r0402', 'c0603', 'r0603')): put(k, gx - 4.4 + 1.5*j, 161.4 + .1*(j % 2))
    for j, k in enumerate(('r0402', 'r0402', 'c0402', 'c0603', 'r0402', 'r0402')): put(k, gx - 3.6 + 1.35*j, 165.4, 0)
    put('c0805', gx - 3.7, 155.6); put('r0603', gx + 3.6, 155.); put('r0603', gx + 3.6, 157.6)
for q in range(4):
    for j in range(5): v = at(MX, MY, rz=90*q)@np.array([-4.4 + 2.2*j, 7.9, 0, 1]); put('c0402' if j % 2 else 'r0402', v[0], v[1], 90*(q % 2))
for j in range(7): put('r0402' if j % 3 else 'c0402', 5.6, 204.6 + 1.5*j, 90)
for y, ks, x0, x1, st, r in ((201.2, ('c0603', 'r0402', 'c0402', 'r0402', 'c0805'), -19, 19, 1.35, 0), (217.9, ('r0402', 'c0402', 'c0603', 'r0603'), -16, 7, 1.3, 0), (103.4, ('c0402', 'r0402'), -14, 4, 1.2, 0), (120.3, ('c0402', 'r0402'), 2, 19, 1.3, 90)):
    for j, x in enumerate(np.arange(x0, x1, st)): put(ks[(j*3 + j//4) % len(ks)], x, y, r)
for x in (-6.35, 6.35):
    for y in (123.5, 143.5, 171., 190.8): put('c0603', x, y); 
for x in (-18.9, 18.9):
    for y in np.arange(123., 146, 2.6): put('r0402' if int(y) % 2 else 'c0402', x, y)
    for y in np.arange(171., 194, 2.6): put('c0402' if int(y) % 2 else 'r0402', x, y)
LEDS = [(3.3, 204.2), (18.7, 218.2), (12.6, 113. + 9.6)]; LEDS = [(x, y) for x, y in ((17.6, 104.2), (17.6, 106.6), (17.6, 109.), (0.8, 215.4)) if free(x, y, 1.9, 1.)]
for x, y in LEDS: take(x, y, 2.1, 1.1); PADS.append(rect(x - 1.05, x + 1.05, y - .45, y + .45))
A('LED base', 'plastic_white', box(-.8, .8, -.4, .4, 0, .25), [at(x, y, B1 + .03) for x, y in LEDS]); A('LED lens', 'led', box(-.55, .55, -.38, .38, .25, .65, .1, .06), [at(x, y, B1 + .03) for x, y in LEDS], 'power, run and fault')
TP = []
for x, y in [(x, y) for y in (100., 105.6, 113.2, 147.6, 151.6, 160.2, 167., 203.4, 206., 216.2, 278., 284.3) for x in np.arange(-18.6, 19, 3.1)]:
    if free(x, y, 1.6, 1.6) and len(TP) < 20: TP.append((x, y)); take(x, y, 1.5, 1.5)
A('test point', 'gold', cyl(.55, B1, B1 + .04, n=20), [at(x, y) for x, y in TP], 'where the probe touches'); FID = [(x, y) for x, y in ((-18.6, 103.6), (16.9, 112.6), (18.6, 281.6), (-18.6, 283.)) if free(x, y, 1.4, 1.4)]
for x, y in FID: take(x, y, 2, 2)
A('fiducial', 'gold', cyl(.5, B1 - .03, B1 + .01, n=20), [at(x, y) for x, y in FID])
for x, y in [(x, y) for y in (278.2, 280.1, 282, 283.9, 285.8, 287.7, 294., 295.6) for x in np.arange(-14.2, 14.4, 1.3)]: put(rng.choice(['c0603', 'r0603', 'c0402', 'c0805', 'r0402']), x, y, 90*rng.integers(0, 2), rng.random() < .5)
for y in [q for q in np.arange(94.8, 219, 1.9)]:                                 # the free ground: rows, with gaps where tracks run
    for x in np.arange(-19, 19.2, 1.45):
        if rng.random() < .62 and sum(len(v) for v in KP.values()) < 390: put(rng.choice(['r0402', 'c0402', 'r0402', 'c0603', 'r0603']), x + .1*rng.integers(-2, 3), y, 90 if int(y/7) % 2 else 0, rng.random() < .3)
for k, v in KP.items(): passive({'r': 'resistor ', 'c': 'ceramic capacitor '}[k[0]] + k[1:], *DIM[k], 'chip' if k[0] == 'r' else 'ceramic', v, mark={'r0603': '103'}.get(k), fillet=.12 if '402' in k else .16)
# ------------------------------------------------------------------ copper relief, solder lanes, vias, print, coating
def track(P, w): return uni([CrossSection.batch_hull([circle(w/2, *a, n=10), circle(w/2, *b, n=10)]) for a, b in zip(P, P[1:])])
TR = []
for i in range(9): x = -13. + 1.*i; y = 203.; TR.append(track([(x, y + 1.6), (x, y - 1.2 - .5*abs(i - 4)), (-8. + 2*i, 192.), (-8 + 2*i, 170)], .3))
for gx in (-10.8, 0., 10.8):
    for j in range(7): x = gx - 1.95 + .65*j; TR.append(track([(x, 160), (x, 161.5 + .3*j), (x + 1.2*(j - 3), 163. + .8*abs(j - 3)), (x + 1.2*(j - 3), 169.)], .25)); TR.append(track([(x, 152.8), (x, 151.8), (x + .8*(j - 3), 151.), (x + .8*(j - 3), 146.)], .25))
for i in range(6): TR.append(track([(13.6 + .55*i, 121.8), (13.6 + .55*i, 113.6 - .5*i), (17.4 + .42*i, 109.6 - .5*i), (17.4 + .42*i, 103. + .4*i)], .24))
for i in range(5): TR.append(track([(5.6 + .5*i, 204.), (5.6 + .5*i, 200.), (4. - 2.*i, 198.2 - .4*i), (4. - 2.*i, 194.)], .25))
for s in (-1, 1): TR.append(track([(s*18.9, 120), (s*18.9, 194)], .9)); TR.append(track([(s*18.7, 201), (s*18.7, 220)], .7))
mask = outline.offset(-.12) - holes; pads = uni(PADS) ^ mask; gnd = uni([circle(3.1, x, y) for x, y in M3S + M3L] + [circle(2.3, x, y) for x, y in M25 + M25L]) - holes
A('solder mask with its tracks', 'pcb', ext(mask - pads - gnd, B1 - .05, B1) + ext((uni(TR) ^ mask) - pads - gnd, B1 - .001, B1 + .035), why='green lacquer; the tracks show through as ridges'); A('solder pads', 'solder', ext(pads - gnd, B1 - .05, B1 + .02)); A('screw ground ring', 'gold', ext(gnd ^ mask, B1 - .05, B1))
A('tinned power lane', 'solder', Manifold.batch_hull([box(-.55, .55, -8.6, 8.6, 0, .02, .3), box(-.2, .2, -8.2, 8.2, .05, .32, .1)]) , [at(x, y, B1) for x in (-6.35, 6.35) for y in (133.5, 180.9)], 'extra solder on the copper for 40 A')
VI = []
for x in np.arange(-19.2, 19.4, .8):
    for y in list(np.arange(95., 218, .8)) + list(np.arange(277., 297.6, .8)):
        if rng.random() < .3 and free(x, y, .55, .55, .05) and len(VI) < 700: VI.append((x, y))
A('via', 'tinned', ring(.13, .27, B1, B1 + .042, 0, 10), [at(x, y) for x, y in VI], 'ties the copper layers')
for x, y, s, q, r in [(-17., 103.9, 'B', 1.5, 0), (-9.9, 103.9, 'A', 1.5, 0), (-2.8, 103.9, 'C', 1.5, 0), (-11.2, 296.7, '+48 V', 1.35, 0), (11., 297., '0 V', 1.2, 0), (-.6, 98., 'KNEE DRIVE', 1.6, 0), (-.6, 95.8, 'K04-203  REV C', 1.05, 0), (14.2, 105.6, 'J1', 1., 0), (.7, 213.6, 'J2', .8, 0), (-15.6, 216.3, 'U1', .9, 0), (-18.3, 209.2, 'Y1', .8, 0), (6.9, 217.6, 'L1', .8, 0), (13.9, 203.2, 'J3', .8, 90), (-6.35, 149.6, 'R1', .8, 90), (6.35, 149.6, 'R2', .8, 90), (-5.4, 156.3, 'U4', .85, 90), (5.4, 156.3, 'U5', .85, 90), (-12.4, 283.7, 'F1', .9, 0), (12.6, 283.6, 'D1', .9, 0)]:
    if q: SILK.append(txt(s, q, x, y, r))
SILK.extend(txt(f'TP{i + 1}', .55, x + (1.35 if x < 17 else -1.35), y + .0, 90) for i, (x, y) in enumerate(TP)); n = 0
for s, x, y, a, b, r in REF:
    for dx, dy, q in ((a/2 + .45, 0, 90), (-a/2 - .45, 0, 90), (0, b/2 + .45, 0), (0, -b/2 - .45, 0)):
        if n < 90 and free(x + dx, y + dy, .55 if q else 1.6, 1.6 if q else .55, 0): SILK.append(txt(s, .58, x + dx, y + dy, q)); take(x + dx, y + dy, .55 if q else 1.6, 1.6 if q else .55); n += 1; break
for x, y, r in FT: SILK.append((rect(-5.25, 5.25, -4.6, 4.9) - rect(-5.1, 5.1, -9, 9)).rotate(r).translate((x, y)))
for x in STX: SILK.append(rect(x - 3.6, x + 3.6, STY - 3.95, STY + 3.95, .4) - rect(x - 3.45, x + 3.45, STY - 3.8, STY + 3.8, .4))
A('white board print', 'silk', ext((uni(SILK) ^ mask) - pads - gnd, B1 - .001, B1 + .05), why='names every part for the one who repairs it')
wv = lambda x0, x1, y0, y1: poly([(x0 + (x1 - x0)*u + .35*math.sin(9*u + 1) , y0 + .3*math.sin(17*u)) for u in np.linspace(0, 1, 30)] + [(x1 + .25*math.sin(15*u), y0 + (y1 - y0)*u) for u in np.linspace(.05, .95, 16)] + [(x0 + (x1 - x0)*u, y1 + .3*math.sin(13*u + 2)) for u in np.linspace(1, 0, 30)] + [(x0 + .3*math.sin(12*u), y0 + (y1 - y0)*u) for u in np.linspace(.95, .05, 16)])
oc = uni([rect(a + .1, b - .1, c + .1, d - .1) for a, b, c, d in OCC if b - a > .5 and d - c > .5])
cz = uni([wv(-19.2, 6.8, 201.2, 218.6), wv(-15.4, 15.2, 152., 167.2)]); A('conformal coat', 'glass', ext((cz ^ mask) - oc - holes, B1 + .036, B1 + .07), why='brushed clear lacquer over the logic'); A('conformal coat edge', 'varnish', ext(((cz - cz.offset(-.16)) ^ mask) - oc - holes, B1 + .03, B1 + .11), why='the bead where the brush stopped, its line wanders')
def blob(a, b, c, k): m = turn([(0, 0), (1.05, 0), (1., .3), (.86, .62), (.6, .86), (.3, .97), (0, 1.)], 22).refine(2).scale((a, b, c)); m = m.warp_batch(lambda v: np.asarray(v)*(1 + .13*np.sin(np.asarray(v)[:, [1, 0, 0]]*2.3 + k))); return m ^ box(-9, 9, -9, 9, 0, 9)
A('staking bead', 'ptfe', blob(1.1, .8, 1.5, 1.), [at(-14.1, 285.6, B1, rz=20), at(9.9, 284.6, B1, rz=70), at(-15.6 + 1.2, 203.9 + 0, B1, rz=40)], 'white silicone, by hand: tall parts must not shake'); A('staking bead at the ring core', 'ptfe', blob(1.5, .9, 1.3, 2.), [at(IX + 5.2*cos(q), IY + 5.2*sin(q), B1, rz=q + 90) for q in (118, 238)])
tp = min(TP, key=lambda q: math.hypot(q[0] - 17., q[1] - 112.5)); lg = (15.75, 118. - 1.905); jw = spline([(tp[0], tp[1], B1 + .1), (tp[0] + .5, tp[1] + .5, B1 + .55), (18.95, .5*(tp[1] + lg[1]), B1 + .75), (17.6, lg[1] + .35, B1 + .7), (lg[0] + .4, lg[1], B1 + .35), (lg[0], lg[1], B1 + .3)], 8)
A('hand-soldered jumper wire', 'wire_blue', sweep(jw, .17, 8), why='a late change to the board, as every prototype has'); A('jumper solder dot', 'solder', blob(.5, .42, .45, .3), [at(tp[0], tp[1], B1), at(lg[0], lg[1], B1 + .1)])
# ------------------------------------------------------------------ thermistor on the hot side, its two leads twisted by hand along the edge
c0 = spline([(17.2, 200.6, 9.), (17.2, 200.1, 9.15), (17.3, 199., 10.1), (17.8, 196.6, 10.3), (18.5, 194., 9.9), (18.95, 191.4, 8.6), (18.98, 187., 8.2), (18.72, 182.5, 8.3), (18.95, 178., 8.2), (18.85, 175., 8.1), (18.7, 173.2, 7.75)], 14)
T = np.gradient(c0, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n1 = np.cross(T, (0, 0, 1.)); n1 /= np.linalg.norm(n1, axis=1)[:, None]; n2 = np.cross(n1, T); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c0, axis=0), axis=1))]; ph = 2*PI*np.clip(u - .9, 0, None)/(5.2 + .7*np.sin(u*.31)); am = np.interp(u, [0, .9, 2.4], [.62, .6, .345])
for k, c in enumerate(('white', 'black')): A(f'thermistor lead, {c}', f'wire_{c}', sweep(c0 - n1*(am*np.cos(ph + PI*k))[:, None] - n2*(am*np.sin(ph + PI*k))[:, None], .33, 9), why='tells how hot the transistors run' if k == 0 else '')
A('thermistor bead', 'epoxy', blob(.95, 1.15, 1.6, .4), [at(18.62, 172.8, B1)]); A('glue tack on the thermistor leads', 'ptfe', blob(.95, .7, 1.75, 1.4), [at(18.95, 187.2, B1, rz=8), at(18.8, 179.6, B1, rz=-14)])
A('2-way header', 'plastic_white', box(-2.2, 2.2, -1.5, 2., 0, 3.5, .15, .12) - box(-1.75, 1.75, -9, .6, .5, 3.05) - box(-.5, .5, -9, .2, 2.5, 9), [at(17.2, 202.4, B1)], 'takes the thermistor plug'); A('2-way plug', 'plastic_black', box(-1.72, 1.72, -2.1, .58, .52, 3.03, 0, .08) - join([cyl(.4, -3, -.4, n=12).rotate((90, 0, 0)).translate((q, -2.6 + .1, 2.2)) for q in (-.62, .62)]) + box(-.45, .45, -2., 0, 3., 3.3), [at(17.2, 202.4, B1)])
A('2-way header tail', 'tinned', box(-.25, .25, 1.9, 3., .0, .3), [at(17.2 + q, 202.4, B1) for q in (-.62, .62)]); A('2-way header tab', 'tinned', box(-.35, .35, -1.2, .6, 0, 1.1), [at(17.2 + q, 202.4, B1) for q in (-2.5, 2.5)])
S.save()
