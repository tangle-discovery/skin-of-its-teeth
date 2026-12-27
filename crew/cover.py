"""Rear cover and the sensor board with every chip.  Board: top side at z 2.4, 0.8 thick; x, y are the actuator's."""
from kit import *; import layout as L
S = Sub('cover'); rng = np.random.default_rng(204); ZB, ZT = 1.6, 2.4; AW = L.HOUSING['exit_deg']; SCR = [45., 135., 225., 315.]; RS = 24.5
mir = lambda m: m.mirror((1, 0, 0))                                                      # for what is read from behind


# ------------------------------------------------------------------ fasteners with a six-lobe socket
def lobe(A, z0, z1): t = np.arange(48)*7.5; r = A/2*(.862 + .138*np.cos(np.radians(6*t))); return ext(np.c_[r*np.cos(np.radians(t)), r*np.sin(np.radians(t))], z0, z1)
def pan(d, l, R, k, A):
    b = turn([(0, 0), (R - .04, 0), (R, .05), (R, .45*k), (R*.93, .75*k), (R*.75, k), (0, k)], 40) - lobe(A, .4*k, k + 1) - turn([(0, k - .32*A), (A*.55, k + .02), (0, k + .02)], 24)
    return b + cyl(d/2*.97, -.45*PITCH[d], .01, n=24) + thread(d, -l, -.25*PITCH[d])
def flat(d, l, R, k, A):
    b = turn([(0, -k), (d/2 - .02, -k), (R - .02, -.04), (R - .04, 0), (0, 0)], 40) - lobe(A, -.62*k, 1) - turn([(0, -.32*A), (A*.55, .02), (0, .02)], 24)
    return b + cyl(d/2*.97, -k - .5*PITCH[d], -k + .01, n=24) + thread(d, -l, -k - .25*PITCH[d])


# ------------------------------------------------------------------ rear cover
TAB = [0., 60., 120., 180., 240., 300.]; FING = [60., 180., 300.]
c = cad('cover')
c -= join([cyl(1.75, 1.2, 2, x=RS*cos(a), y=RS*sin(a)) + cyl(1.25, .42, 2, x=RS*cos(a), y=RS*sin(a)) for a in SCR])                       # CAD posts out, bores for pressed standoffs
c += join([cyl(1.25, .40, .42, x=RS*cos(a), y=RS*sin(a)) for a in SCR])
fr = lambda x0, z0, r: poly([(x0 + .05, z0 - .05), (x0 - r, z0 - .05)] + [(x0 - r + r*sin(t), z0 + r - r*cos(t)) for t in np.linspace(0, 90, 7)] + [(x0 + .05, z0 + r)]).extrude(7.2).translate((0, 0, -3.6)).rotate((90, 0, 0))
c += join([(fr(34.98, 1.2, .4) + fr(37.18, 3.15, .4)).rotate((0, 0, a)) for a in TAB])                                                        # fillets at the feet of the tabs
c -= join([turn([(38.05, 6.8), (38.3, 6.8), (38.3, 6.53)], 160), turn([(37.1, 6.8), (37.37, 6.8), (37.1, 6.5)], 160), turn([(34.9, 3.17), (35.25, 3.17), (34.9, 2.8)], 160)])
c += join([sector(26.8, 34.5, a + 6.8, a + 53.2, .85, 1.2) for a in TAB])                                                                     # the CAD pockets with corners a cutter can make
def inner(a, g=0): A = np.linspace(a + 7.45, a + 52.55, 40); return poly([(34.32*cos(q), 34.32*sin(q)) for q in A] + [(27*cos(q), 27*sin(q)) for q in A[::-1]]).offset(-1.2, mf.JoinType.Round, 2., 24).offset(1.2 + g, mf.JoinType.Round, 2., 24).simplify(.015)
c -= join([inner(a).extrude(1).translate((0, 0, .9)) + inner(a, .12).extrude(1).translate((0, 0, 1.1)) for a in TAB]); c -= text('K04-201  7075-T6  26-51', 1.5, .2, .8).translate((0, -30.2, 0))
c -= join([radial(cyl(1.02, 0, 6), a, 34., 1.95) for a in TAB])                                                                             # tapped holes of the six tabs at the major diameter
rim = ring(38.3, 39.2, -.5, .3); c -= turn([(38.3, -.01), (39, -.01), (39, .69)], 160)                                                      # 0.3 edge
# outside pockets between twelve ribs, 0.4 deep, corners of a 3 mm cutter
RIB, D = .7, .4
def cell(r0, r1, a0, a1, r=1.4):
    k = 26; A = np.linspace(a0, a1, k); p = poly([(r1*cos(a), r1*sin(a)) for a in A] + [(r0*cos(a), r0*sin(a)) for a in A[::-1]]); return p.offset(-RIB - r, mf.JoinType.Round, 2., 32).offset(r, mf.JoinType.Round, 2., 32)
boss = sum((circle(3.1, RS*cos(a), RS*sin(a)) for a in SCR), CrossSection())
VENT = (30.6*cos(90), 30.6*sin(90)); pocket = CrossSection()
for i in range(12):
    a0 = 30*i; pocket += cell(12.0, 21.6, a0, a0 + 30) + cell(21.6, 34.8, a0, a0 + 30)
pad_name = poly([(r*cos(a), r*sin(a)) for r, A in ((34., range(61, 120, 2)), (12.8, range(119, 60, -2))) for a in A])                                 # the sector 60..120 stays full: lettering
pad_lab = poly([(r*cos(a), r*sin(a)) for r, A in ((34., range(241, 300, 2)), (12.8, range(299, 240, -2))) for a in A])
lab = rect(-9.2, 9.2, -29.6, -19.4, 1.)
pocket = (pocket - boss.offset(0) - pad_name - pad_lab) ; pocket = pocket.offset(-.7, mf.JoinType.Round, 2., 24).offset(.7, mf.JoinType.Round, 2., 24).simplify(.02)
c -= pocket.extrude(D + .01).translate((0, 0, -.01)); c -= join([pocket.offset(q, mf.JoinType.Round, 2., 24).simplify(.015).extrude(.28 - q + .01).translate((0, 0, -.01)) for q in (.07, .14, .21)]); c -= (pocket ^ circle(21., n=96)).offset(-1.0, mf.JoinType.Round, 2., 24).offset(.3).extrude(.62).translate((0, 0, -.01))                               # pockets with a broken edge
c -= lab.extrude(.21).translate((0, 0, -.01))
# hub: turned recess, centre mark, vent
c -= ring(8.6, 9.6, -.01, .25); c -= turn([(0, -.01), (.9, -.01), (0, .55)], 32)
c -= cyl(2.6, -.01, .55, x=VENT[0], y=VENT[1]); c -= join([cyl(.45, -.1, 2, x=VENT[0] + 1.2*cos(a), y=VENT[1] + 1.2*sin(a), n=16) for a in range(0, 360, 60)] + [cyl(.45, -.1, 2, x=VENT[0], y=VENT[1], n=16)])
# pin-wrench / puller holes: two shallow tapped jack holes, each closed by a set screw
JACK = [(31.2*cos(a), 31.2*sin(a)) for a in (0., 180.)]
# bearing seat: bare aluminium skin (masked before anodising), ledge lowered for shim and spring
c -= join([sector(6.0, 7.62, a - 47, a + 47, 2.25, 6) for a in FING])
c -= join([ring(8.75, 9.3, 5.55, 6, n=160)] + [turn([(8.8, 5.81), (9.2, 5.81), (9.2, 5.4)], 160)])
# lettering: engraved, then filled white
def arc(s, r, size, h, z, mid=0., under=False):
    """letters round a circle, read from behind; mid = 0 top, clockwise as the reader sees it"""
    from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
    f = FontProperties(family='DejaVu Sans', weight='bold'); w = [TextPath((0, 0), 'n' + q + 'n', size=size, prop=f).get_extents().width - TextPath((0, 0), 'nn', size=size, prop=f).get_extents().width for q in s]; x = -sum(w)/2; o = []
    base = text('H', size, h).bounding_box(); H2 = base[4]
    for q, ww in zip(s, w):
        if q != ' ':
            m = text('H' + q, size, h, z, center=False) if 0 else text(q, size, h, z, center=False); b = m.bounding_box(); m = m.translate((-(b[0] + b[3])/2, -H2, 0)); ph = math.degrees((x + ww/2)/r); m = m.translate((0, r, 0)).rotate((0, 0, -ph - mid)) if not under else m.translate((0, -r, 0)).rotate((0, 0, ph + mid))
            o.append(m)
        x += ww
    return mir(join(o))
_text = text
def text(s, size, h, z=0., center=True):                                                                          # small print: fewer points on the curves
    m = _text(s, size, h, 0., center); return m.slice(h/2).simplify(.012*size).extrude(h).translate((0, 0, z))
def line(s, size, x, y, h, z): return mir(text(s, size, h, z).translate((-x, y, 0)))
def letters(h, z): return join([line('KNEE 04', 4.6, 0, 24.6, h, z), line('REAR COVER', 1.9, 0, 20.4, h, z), line('K04-201', 1.9, 0, 17.4, h, z), arc('MADE BY A SMALL WORKSHOP', 36.4, 1.7, h, z, 0) if 0 else arc('N 0042', 36.5, 1.8, h, z, 30), arc('RATIO 22.67:1', 36.5, 1.8, h, z, -30), arc('DO NOT OPEN: ENCODER INSIDE', 36.5, 1.8, h, z, 0, under=True), join([mir(sector(10.7, 11.5 if i % 3 else 12.1, 90 + 10*i - .55, 90 + 10*i + .55, z, z + h)) for i in range(36)]), line('0', 1.7, 0, 13.4, h, z) if 0 else line('ZERO', 1.3, 0, 8.0, h, z), mir((poly([(-2.6, 0), (2.6, 0), (0, 4.5)]) - poly([(-1.95, .38), (1.95, .38), (0, 3.75)]) + poly([(.1, 3.0), (-.75, 1.55), (-.05, 1.6), (-.25, .6), (.7, 1.95), (.02, 1.9)])).scale((.82, .82)).extrude(h).translate((0, -5.4, z))), line('ESD', 1.2, 0, 5.0 - 13.2, h, z) if 0 else arc('BLEED STATIC FIRST', 7.9, .95, h, z, 0, under=True)])
ltr = letters(.13, -.01); c -= ltr
c += Manifold()
S.add('rear cover, turned and milled', 'al_black', c, why='closes the rear, carries the rear rotor bearing and the sensor board')
S.add('paint fill of the engraved letters', 'silk', letters(.05, .07), why='readable name and number')
S.add('bare bearing seat (masked before anodising)', 'al_machined', sector(7.505, 7.62, -47, 47, 2.8, 5.55), polar(3, angles=FING), why='press seat of the rear rotor bearing at size')
S.add('shim ring 0.1 under the bearing', 'stainless', ring(6.5, 7.5, 2.7, 2.8), why='sets the air gap of the encoder')
a = np.radians(np.linspace(0, 360, 121)[:-1]); S.add('wave spring behind the bearing', 'spring_steel', sweep(np.c_[7.02*np.cos(a), 7.02*np.sin(a), 2.475 + .125*np.cos(4*a)], 1, closed=True, flat=(.8, .2)), why='keeps the bearing on its shim side without rattle')
S.add('sintered bronze vent disc', 'bronze', cyl(2.6, .12, .55, .06, x=VENT[0], y=VENT[1]), why='lets the housing breathe, keeps dust out')
S.add('foil label', 'label', rect(-8.8, 8.8, -29.2, -19.8, .8).extrude(.08).translate((0, 0, .12)), why='part and serial number for the scanner')
bars, x = [], -7.6
while x < 7.2: w = rng.choice([.16, .16, .32, .48]); bars.append(box(x, x + w, -24.6, -20.8, .1, .125)); x += w + rng.choice([.18, .18, .36])
S.add('bar code on the label', 'plastic_black', join(bars), why='bar code')
S.add('print on the label', 'plastic_black', join([line('K04-201-0042', 1.5, 0, -25.9, .025, .1), line('LOT 26-51', 1.25, -3.0, -28, .025, .1), mir(join([box(5.2 + .28*i, 5.485 + .28*i, -28.9 + .28*j, -28.615 + .28*j, .1, .125) for i in range(8) for j in range(8) if (i == 0 or j == 0 or (i == 7 and j % 2 == 0) or (j == 7 and i % 2 == 0) or (i < 7 and j < 7 and rng.random() < .5))]))]), why='text and matrix code')
# six cover screws, radial, countersunk, M2 x 4
sc = flat(2., 4.0, 1.9, 1.15, 1.7)
S.add('cover screw M2x4, countersunk, six-lobe', 'steel_black', sc, [at(rz=a)@at(x=39.97, z=1.95, ry=90)@at(rz=q) for a, q in zip(TAB, rng.uniform(0, 60, 6))], why='hold the cover in the housing')
S.add('thread-lock bead, cover screws', 'threadlock', torus(.82, .17, -4.02, 8), [at(rz=a)@at(x=39.97, z=1.95, ry=90) for a in TAB], why='keeps the screws in')

# ------------------------------------------------------------------ board
sl = [sector(6.25, 9.25, a - 49, a + 49, 0, 1) for a in FING]
out = circle(28.2, n=160)
for i in range(24):
    a = 15*i + 7.5
    if abs((a - AW + 180) % 360 - 180) > 9: out -= circle(.75, 28.35*cos(a), 28.35*sin(a), 20)
NOTCH = rect(26.5, 30, -1.5, 1.5, .6).rotate(AW); out -= NOTCH
slot = sum((s.slice(.5).offset(-.4, mf.JoinType.Round, 2., 16).offset(.4, mf.JoinType.Round, 2., 16) for s in sl), CrossSection())
holes = sum((circle(.85, RS*cos(a), RS*sin(a), 24) for a in SCR), CrossSection()); lh = sum((circle(.35, 25.9*cos(AW + q), 25.9*sin(AW + q), 14) for q in (-3.6, 3.6)), CrossSection())
outline = out - slot - holes - lh
# occupancy on a 0.1 mm grid
G = .1; NG = 600; occ = np.zeros((NG, NG), bool); gx = (np.arange(NG) - NG/2 + .5)*G; XX, YY = np.meshgrid(gx, gx, indexing='ij'); RR = np.hypot(XX, YY); TH = np.degrees(np.arctan2(YY, XX))
def loc(x, y, rot): c_, s_ = cos(rot), sin(rot); return (XX - x)*c_ + (YY - y)*s_, -(XX - x)*s_ + (YY - y)*c_
def area(x, y, w, l, rot=0):
    q = np.hypot(w, l)/2 + .1; i0, i1, j0, j1 = (int(max(0, min(NG, (v + NG*G/2)/G))) for v in (x - q, x + q, y - q, y + q)); W = (slice(i0, i1 + 1), slice(j0, j1 + 1)); c_, s_ = cos(rot), sin(rot); dx, dy = XX[W] - x, YY[W] - y
    return W, (np.abs(dx*c_ + dy*s_) < w/2) & (np.abs(dy*c_ - dx*s_) < l/2)
def mark(m): occ[m[0]] |= m[1]
occ |= (RR > 27.6) | ((RR > 9.3) & (RR < 9.9)) | (RR < 9.9)
for a in SCR: occ |= np.hypot(XX - RS*cos(a), YY - RS*sin(a)) < 2.1
occ |= (np.abs(loc(0, 0, AW)[1]) < 4.4) & (loc(0, 0, AW)[0] > 16.6)
B = lambda x, y, rot=0, z=ZT: at(x, y, z, rz=rot)
pads = CrossSection(); silk = []; parts = {}; pins = []                                                           # pads: gold; pins: starts for the traces (x, y, direction)
PADS = []; CUR = ['']; BODY = []
def pad(x, y, w, l, rot=0, X=0, Y=0):                                                                              # one pad of a part that stands at X, Y turned by rot
    global pads; r = rect(x - w/2, x + w/2, y - l/2, y + l/2).rotate(rot).translate((X, Y)); pads += r
    PADS.append((CUR[0], x*cos(rot) - y*sin(rot) + X, x*sin(rot) + y*cos(rot) + Y, w, l, rot)); p = np.array([x*cos(rot) - y*sin(rot) + X, x*sin(rot) + y*cos(rot) + Y]); pins.append((*p, rot + math.degrees(math.atan2(y, x)))); return p
def put(kind, x, y, rot=0): parts.setdefault(kind, []).append((x, y, rot))
def name(s, x, y, rot=0, size=.85): silk.append(text(s, size, .04, ZT).rotate((0, 0, rot)).translate((x, y, 0)))
def frame(x, y, w, l, rot=0): r = rect(-w/2, w/2, -l/2, l/2, .1); silk.append((r - r.offset(-.12)).extrude(.04).translate((0, 0, ZT)).rotate((0, 0, rot)).translate((x, y, 0)))
def gull(h, reach, w, zb, t=.13, foot=.45):
    """one leg: leaves the body at x = 0 and height zb, comes down to the pad at x = reach"""
    P = [(-.15, zb + t), (reach - foot - .02, zb + t), (reach - foot + .13, zb), (reach - foot + .2, t), (reach, t), (reach, 0), (reach - foot, 0), (reach - foot - .05, zb - .06), (reach - foot - .15, zb), (-.15, zb)]
    return poly(P).extrude(w).translate((0, 0, -w/2)).rotate((90, 0, 0))
def fillet(w, r=.16): return poly([(-.02, 0), (r, 0), (.35*r, .35*r), (-.02, r)]).extrude(w).translate((0, 0, -w/2)).rotate((90, 0, 0))
def body(w, l, h, z0=.08, dot=True):
    m = turn([(0, 0), (1, 0), (1, 1), (0, 1)], 4) if 0 else None; b = .09*min(h, 1); mid = z0 + (h - z0)*.5; f = lambda k: rect(-w/2 + k, w/2 - k, -l/2 + k, l/2 - k)
    o = Manifold.hull_points(np.array([(sx*(w/2 - k), sy*(l/2 - k), z) for sx in (-1, 1) for sy in (-1, 1) for k, z in ((b, z0), (0, mid - .04), (0, mid + .04), (b, h))]))
    if dot: o -= cyl(.09*min(w, l) + .08, h - .05, h + 1, x=-w/2 + .16*min(w, l) + .2, y=-l/2 + .16*min(w, l) + .2, n=20)
    return o
OPEN = {'U9', 'Q1', 'U6'}                                                                                            # the saw meets the first two: they get an inside
def ic(ref, label, x, y, w, l, h, legs, pitch, reach, lw, rot=0, sides=2, mat='chip', small=.7):
    """chip with gull-wing legs; legs per side, on the +-x sides (sides = 2) or all four"""
    global occ; CUR[0] = ref; T = B(x, y, rot); bd = body(w, l, h)
    if ref in OPEN:
        zf = .42*h + .02; pd = box(-.27*w, .27*w, -.36*l, .36*l, zf, zf + .13, .1); di = box(-.19*w, .19*w, -.26*l, .26*l, zf + .13, zf + .33); bw = join([sweep(np.c_[np.linspace(ss*.16*w, ss*.41*w, 7), np.linspace((i - (legs - 1)/2)*.45*l/legs, (i - (legs - 1)/2)*pitch, 7), zf + .30 + np.array([0, .16, .2, .17, .08, -.06, -.19])], .02, 5) for ss in (-1, 1) for i in range(legs)]); fg = join([box(*sorted((ss*.36*w, ss*(w/2 - .14))), (i - (legs - 1)/2)*pitch - lw*.6, (i - (legs - 1)/2)*pitch + lw*.6, zf, zf + .13) for ss in (-1, 1) for i in range(legs)])
        bd = bd - pd - di - bw - fg; S.add(f'{ref} copper paddle and lead frame', 'copper_bare', pd + fg, [T], why='carries the die, takes its heat'); S.add(f'{ref} silicon die', 'bearing_steel', di, [T], why='the circuit itself'); S.add(f'{ref} bond wires', 'gold', bw - di - fg, [T], why='die to lead frame')
    S.add(f'{ref} {label[0]}', mat, bd, [T], saw=True, why=label[1])
    leg = gull(h, reach, lw, .42*h + .02); f1 = fillet(lw*1.05); PL = []
    for s in range(sides):
        ang = (180*s if sides == 2 else 90*s); hw = (w if (sides == 2 or s % 2 == 0) else l)/2
        for i in range(legs):
            v = (i - (legs - 1)/2)*pitch; Q = T@at(rz=ang)@at(x=hw, y=v); PL.append(Q); u = (hw + reach - .1); ca, sa = cos(ang), sin(ang); pad(u*ca - v*sa, u*sa + v*ca, (reach*.75 if ca else lw*1.3), (lw*1.3 if abs(ca) > .5 else reach*.75), rot, x, y) if abs(ca) > .5 else pad(u*ca - v*sa, u*sa + v*ca, lw*1.3, reach*.75, rot, x, y)
    S.add(f'{ref} legs', 'tinned', leg, PL, why='gull-wing legs'); S.add(f'{ref} solder at the toes', 'solder', f1, [q@at(x=reach - .01) for q in PL], why='joint'); W, Q_ = w + 2*reach, (l if sides == 2 else l + 2*reach)
    S.add(f'{ref} print', 'silk', join([text(t, small if i == 0 else small*.8, .012, h).translate((0, (.55 - i)*small*1.35 - .1, 0)) for i, t in enumerate(label[2]) if t]), [T], why='type and date code')
    mark(area(x, y, W + .5, Q_ + .5, rot)); return T
def dfn(ref, label, x, y, w, l, h, n, pitch, rot=0, sides=2, small=.6):
    global occ; CUR[0] = ref; T = B(x, y, rot); m = box(-w/2, w/2, -l/2, l/2, .02, h, 0, .03) - cyl(.18, h - .04, h + 1, x=-w/2 + .5, y=l/2 - .5, n=20); PL = []
    for s in range(sides):
        ang = 180*s if sides == 2 else 90*s; hw = (w if (sides == 2 or s % 2 == 0) else l)/2
        for i in range(n):
            v = (i - (n - 1)/2)*pitch; PL.append(T@at(rz=ang)@at(x=hw, y=v)); ca, sa = cos(ang), sin(ang); u = hw + .1; pad(u*ca - v*sa, u*sa + v*ca, *((.55, .28) if abs(ca) > .5 else (.28, .55)), rot, x, y)
    S.add(f'{ref} {label[0]}', 'chip', m, [T], why=label[1]); S.add(f'{ref} side pads', 'tinned', box(-.3, .012, -.12, .12, 0, .2), PL, why='terminals'); S.add(f'{ref} solder', 'solder', fillet(.27, .2), PL, why='joint')
    S.add(f'{ref} print', 'silk', join([text(t, small if i == 0 else small*.8, .012, h).translate((0, (.55 - i)*small*1.35 - .1, 0)) for i, t in enumerate(label[2]) if t]), [T], why='type and date code'); mark(area(x, y, w + .8, l + (.4 if sides == 2 else .8), rot)); return T

EM = 13.6
dfn('U1', ('rotor angle sensor', 'reads the two tracks of the code ring', ('K04-U1', '26 51')), EM, 0, 5, 5, .78, 8, .5); frame(EM, 0, 5.9, 5.5)
dfn('U2', ('second rotor angle sensor', 'reads the code ring on the other side: takes out runout', ('K04-U1', '26 51')), -EM, 0, 5, 5, .78, 8, .5); frame(-EM, 0, 5.9, 5.5)
dfn('U3', ('output angle sensor on the axis', 'reads the magnet in the centre tube', ('U3', '26 50')), 0, 0, 3, 3, .8, 4, .5, 0, 4, .55)
ic('U4', ('microcontroller', 'joins the angles and the torque, talks to the drive', ('K04-U4', '32K 26 49')), -21.3, 0, 5, 5, 1.1, 8, .5, 1.0, .2, 0, 4, small=.75)
ic('U5', ('bus transceiver', 'drives the pair to the knee drive', ('U5 485', '26 44')), .3, 21.3, 3.9, 4.6, 1.45, 4, 1.27, 1.05, .4, 90, 2, small=.7)
ic('U6', ('24 bit converter', 'reads the four strain gauges', ('U6 ADC', '26 47')), -19.2, 9.1, 4.4, 4.9, 1.0, 8, .6, 1.0, .22, 90, 2, small=.7)
# regulator, inductor, surge diode, capacitors, crystal
def heavy(ref, what, x, y, w, l, h, legsL, legsR, rot, mat, prt, why, sz=.8):
    """moulded body with a few wide legs: legs = [(offset, width), ...] on the -x and +x side"""
    global occ; CUR[0] = ref; T = B(x, y, rot); S.add(f'{ref} {what}', mat, body(w, l, h, .06, False), [T], why=why); LG, SO = [], []
    for ang, LL in ((180, legsL), (0, legsR)):
        for v, lw, reach in LL:
            q = at(rz=ang)@at(x=w/2, y=v); LG.append(moved(gull(h, reach, lw, .4*h, .2, .55), q)); SO.append(moved(fillet(lw*1.04, .24), q@at(x=reach - .01))); s = 1 if ang == 0 else -1; pad(s*(w/2 + reach - .2), s*v, 1.0, lw + .3, rot, x, y)
    S.add(f'{ref} legs', 'tinned', join(LG), [T], why='terminals'); S.add(f'{ref} solder', 'solder', join(SO), [T], why='joint'); S.add(f'{ref} print', 'silk', join([text(t, sz if i == 0 else sz*.8, .012, h).rotate((0, 0, 90)).translate(((i - .5)*sz*1.35 + .05, 0, 0)) for i, t in enumerate(prt) if t]), [T], why='type and date code')
    R_ = max(q[2] for q in legsL + legsR); mark(area(x, y, w + 2*R_ + .6, l + .5, rot))
heavy('U7', 'voltage regulator with tab', 0, -21.35, 3.5, 6.5, 1.6, [(-2.3, .7, 1.5), (0, .7, 1.5), (2.3, .7, 1.5)], [(0, 3.0, 1.5)], -90, 'chip', ('U7 3V3', '26 40'), 'makes the 3.3 V of the board')
heavy('D1', 'surge diode', 11.4, -18.1, 4.3, 2.6, 2.1, [(0, 1.45, .5)], [(0, 1.45, .5)], -30, 'chip', ('D1', '26V'), 'takes surges of the supply')
heavy('C1', 'tantalum capacitor', -6.7, -20.9, 3.3, 2.7, 1.8, [(0, 2.0, .16)], [(0, 2.0, .16)], 90, 'wire_yellow', ('106', '16'), 'buffers the 3.3 V')
heavy('C2', 'tantalum capacitor, input', 6.6, 20.4, 3.3, 2.7, 1.8, [(0, 2.0, .16)], [(0, 2.0, .16)], 90, 'wire_yellow', ('226', '10'), 'buffers the supply')
S.add('polarity bar of the tantalum capacitors', 'silk', box(-1.45, -1.1, -1.2, 1.2, 1.8, 1.812), [B(-6.7, -20.9, 90), B(6.6, 20.4, 90)], why='plus side')
T = B(5.9, -21.0, 0)
S.add('inductor ferrite drum', 'chip', turn([(0, .1), (1.45, .1), (1.45, .4), (.8, .42), (.8, 1.2), (1.45, 1.22), (1.45, 1.55), (1.4, 1.6), (0, 1.6)], 40), [T], why='core of the input filter'); S.add('inductor winding', 'copper_enamel', join([torus(.8 + .1 + .19*k, .1, .52 + .195*j, 10).scale((1, 1, 1)) for k in range(3) for j in range(4)]), [T], why='turns')
S.add('inductor end pads', 'tinned', join([box(s*1.0 - .35, s*1.0 + .35, -.9, .9, 0, .1) for s in (-1, 1)]), [T], why='terminals'); S.add('inductor solder', 'solder', join([fillet(1.7, .22).rotate((0, 0, 0 if s > 0 else 180)).translate((s*1.35, 0, 0)) for s in (-1, 1)]), [T], why='joint')
CUR[0] = 'L1'; pad(-1.1, 0, 1.0, 2.0, 0, 5.9, -21.0); pad(1.1, 0, 1.0, 2.0, 0, 5.9, -21.0); mark(area(5.9, -21., 3.5, 3.3))
T = B(-19.6, -6.1, 0); S.add('crystal base', 'ceramic', box(-1.6, 1.6, -1.25, 1.25, 0, .3, .1), [T], why='carries the quartz'); S.add('crystal can', 'stainless', ext(rect(-1.45, 1.45, -1.1, 1.1, .3), .3, .75, .1), [T], why='clock of the microcontroller'); S.add('crystal print', 'plastic_black', join([text('12.000', .62, .012, .75).translate((0, .35, 0)), text('2648', .5, .012, .75).translate((0, -.45, 0))]), [T], why='frequency')
CUR[0] = 'Y1'; BODY.append((-19.6, -6.1, 3.0, 2.6, 0)); CP = [T@at(rz=0 if sx > 0 else 180)@at(x=1.6, y=sy*.8*(1 if sx > 0 else -1)) for sx in (-1, 1) for sy in (-1, 1)]; S.add('crystal solder', 'solder', fillet(.75, .22), CP, why='joint'); [pad(sx*1.35, sy*.8, .9, .8, 0, -19.6, -6.1) for sx in (-1, 1) for sy in (-1, 1)]; mark(area(-19.6, -6.1, 4.1, 3.0))
# light diodes: green for power, red for fault
for i, (x, y) in enumerate([(-6.6, 21.6), (-8.6, 20.9)]): CUR[0] = f'LED{i}'; put('LED', x, y, 90); pad(-.75, 0, .7, .8, 90, x, y); pad(.75, 0, .7, .8, 90, x, y); mark(area(x, y, 1.3, 2.6))
name('PWR', -6.6, 23.4, 0, .75); name('ERR', -8.9, 22.7, 0, .75); mark(area(-7.7, 23.2, 4.6, 1.2))
name('K04-203 C', 0, -11.2, 0, 1.15); name('26 51', 0, -12.8, 0, .85); mark(area(0, -11.9, 8.4, 3.2)); name('TOP', 23.6, -9.9, 0, .8); mark(area(23.6, -9.9, 2.2, 1.1))
ic('U9', ('operational amplifier, four channels', 'lifts the strain signal', ('U9 AMP', '26 43')), 21.0, -5.9, 4.4, 4.2, 1.0, 7, .6, .95, .22, 0, 2, small=.7)
ic('U8', ('memory', 'keeps the calibration of this one actuator', ('M8', '')), -21.3, -11.7, 1.6, 2.9, 1.05, 3, .95, .6, .38, 0, 2, small=.75)
ic('Q1', ('reverse polarity switch', 'saves the board from swapped wires', ('Q1', '')), -12.2, -19.3, 1.6, 2.9, 1.05, 3, .95, .6, .38, 90, 2, small=.75)
ic('U12', ('voltage reference', 'steady level for the converter', ('R2V5', '')), -13.0, 12.6, 1.3, 2.1, .78, 3, .65, .45, .24, 0, 2, small=.45)
dfn('U10', ('magnet field monitor', 'warns when the code ring drifts', ('U10', '26 38')), 10.4, 9.7, 3, 3, .72, 4, .65, 0, 2, .55); dfn('U11', ('watchdog', 'restarts a hung microcontroller', ('U11', '26 41')), -10.2, -9.9, 2.6, 2.6, .72, 4, .5, 0, 2, .5); dfn('U13', ('clock buffer', 'shares one clock among the sensors', ('U13', '26 45')), 10.3, -10.2, 2.6, 2.6, .72, 4, .5, 0, 2, .5)
CUR[0] = 'x'
# programming pads, fiducials, test points
PRG = [(-11.9 + 1.27*i, 17.0 + 1.27*j) for i in range(3) for j in range(2)]
for x, y in PRG: pads += circle(.42, x, y, 20); PADS.append((f'P{len(PADS)}', x, y, .8, .8, 0))
mark(area(-10.63, 17.63, 4.0, 2.7)); frame(-10.63, 17.63, 3.9, 2.5); name('PROG', -10.6, 19.45, 0, .8); mark(area(-10.6, 19.5, 3, 1))
FID = [(0., 26.4), (23.2, -12.7), (-26.2, -5.)]; fidm = sum((circle(.9, x, y, 28) for x, y in FID), CrossSection())
for x, y in FID: pads += circle(.45, x, y, 24); occ |= np.hypot(XX - x, YY - y) < 1.1
TP = [(26.4, 3.4), (26.6, .9), (26.6, -1.7), (12.9, 23.4), (-12.6, -22.8), (-3.2, 25.9), (3.2, 25.9), (15.4, -22.1), (-26.0, 4.6)]
for i, (x, y) in enumerate(TP): pads += circle(.55, x, y, 24); PADS.append((f'TP{i}', x, y, 1.0, 1.0, 0)); silk.append((circle(.82, x, y, 24) - circle(.7, x, y, 24)).extrude(.04).translate((0, 0, ZT))); occ |= np.hypot(XX - x, YY - y) < 1.0
# passives in rows: near their chip first, then where there is room
SZ = dict(C0402=(1.0, .5, .5), R0402=(1.0, .5, .35), C0603=(1.6, .8, .8), R0603=(1.6, .8, .45)); WANT = dict(C0402=58, R0402=54, C0603=15, R0603=9); CNT = dict(C=2, R=0)
def fits(m): return m[1].any() and not (occ[m[0]] & m[1]).any()
def chipput(k, x, y, rot):
    global occ; CUR[0] = 'rc%d' % len(PADS); BODY.append((x, y, .6*SZ[k][0], SZ[k][1] + .2, rot)); w, l, h = SZ[k]; put(k, x, y, rot); e = w*.5; [pad(s*e, 0, .55*l + .25, l + .06, rot, x, y) for s in (-1, 1)]; mark(area(x, y, w + .7, l + .3, rot)); CNT[k[0]] += 1; n_ = f'{k[0]}{CNT[k[0]]}'
    for dx, dy, r_ in ((0, l/2 + .62, 0), (0, -l/2 - .62, 0), (w/2 + .35 + .28*len(n_), 0, 0), (-w/2 - .35 - .28*len(n_), 0, 0)):
        X, Y = x + dx*cos(rot) - dy*sin(rot), y + dx*sin(rot) + dy*cos(rot); tr = rot % 180; m = area(X, Y, .56*len(n_) + .1, .8, tr)
        if fits(m): name(n_, X, Y, tr, .72); mark(m); break
def row(k, x, y, rot, n):
    w, l, h = SZ[k]; p = l + .55; q = [(x + (-sin(rot))*p*i, y + cos(rot)*p*i) for i in range(n)]
    if all(fits(area(a_, b_, w + .9, l + .3, rot)) and np.hypot(a_, b_) < 27 for a_, b_ in q): [chipput(k, a_, b_, rot) for a_, b_ in q]; return n
    return 0
ANCH = [(21, -6), (10.4, 9.7), (-10.2, -9.9), (10.3, -10.2), (EM, 0), (-EM, 0), (-21.3, 0), (0, 21.3), (-19.2, 9.1), (0, -21.3), (0, 13.5), (0, -13.5)]
for t_ in range(4200):
    left = [k for k in WANT if len(parts.get(k, [])) < WANT[k]]
    if not left: break
    k = left[rng.integers(len(left))]; r_ = rng.choice([0, 90]); n = int(rng.choice([1, 2, 3, 4]))
    if t_ < 1500: ax, ay = ANCH[rng.integers(len(ANCH))]; x, y = ax + rng.uniform(-5.5, 5.5), ay + rng.uniform(-5.5, 5.5)
    else: a = rng.uniform(0, 360); q = rng.uniform(10.5, 27); x, y = q*cos(a), q*sin(a)
    if (k == 'C0603' and np.hypot(x, y) < 17.8 + 1): continue
    row(k, round(x*4)/4, round(y*4)/4, r_, min(n, WANT[k] - len(parts.get(k, []))))
for k, (w, l, h) in SZ.items():
    J_ = rng.normal(0, 1, (len(parts.get(k, [])), 3)); P_ = [B(x + .02*j[0], y + .02*j[1], r + .9*j[2]) for (x, y, r), j in zip(parts.get(k, []), J_)]        # as the oven left them
    if not P_: continue
    e = .22*w; nm = ('capacitor ' if k[0] == 'C' else 'resistor ') + k[1:]
    S.add(nm + ' body', 'ceramic' if k[0] == 'C' else 'plastic_white', box(-w/2 + e, w/2 - e, -l/2 + .01, l/2 - .01, .02, h - .01 - (.05 if k[0] == 'R' else 0)), P_, why='smooths a supply' if k[0] == 'C' else 'sets a level')
    if k[0] == 'R': S.add(nm + ' resistive film', 'chip', box(-w/2 + e, w/2 - e, -l/2 + .05, l/2 - .05, h - .06, h - .005), P_, why='the resistor itself')
    S.add(nm + ' end caps', 'tinned', join([box(s*(w/2 - e/2) - e/2, s*(w/2 - e/2) + e/2, -l/2, l/2, 0, h, 0, .03) for s in (-1, 1)]), P_, why='terminals'); S.add(nm + ' solder', 'solder', join([fillet(l*.98, .2 + .1*h).scale((1, 1, 1.25)).rotate((0, 0, 0 if s > 0 else 180)).translate((s*w/2, 0, 0)) for s in (-1, 1)]), P_, why='joints')
P_ = [B(*q) for q in parts['LED']]; S.add('light diode base', 'plastic_white', box(-.8, .8, -.4, .4, 0, .3), P_, why='body'); S.add('light diode lens', 'led', ext(rect(-.5, .5, -.38, .38, .08), .3, .7, .08), P_, why='power and fault lamp'); S.add('light diode solder', 'solder', join([fillet(.78, .24).rotate((0, 0, 0 if s > 0 else 180)).translate((s*.8, 0, 0)) for s in (-1, 1)]), P_, why='joints')
# connector, six ways, pitch 0.8, wires leave towards the window
C = at(rz=AW)@at(z=ZT); PY = [(i - 2.5)*.8 for i in range(6)]
hd = box(17.9, 21.4, -3.2, 3.2, .0, 2.4, .15, .08) - box(18.6, 22, -2.72, 2.72, .36, 2.04) - box(19.6, 22, -1.3, 1.3, 1.9, 3) - box(18.5, 19.4, -1.05, 1.05, 1.9, 3); hd -= join([box(17.8, 18.7, y - .16, y + .16, 1.04, 1.36) for y in PY]); hd -= join([box(18.9, 20.9, s*3.2 - .18, s*3.2 + .18, .9, 1.5) for s in (-1, 1)])
S.add('connector header', 'plastic_white', hd, [C], why='takes the plug of the signal loom'); pn = poly([(20.7, 1.35), (17.75, 1.35), (17.6, 1.2), (17.6, .13), (17.1, .13), (17.1, 0), (17.62, 0), (17.9, .12), (17.9, 1.05), (20.7, 1.05), (20.85, 1.12), (20.85, 1.28)]).extrude(.3).translate((0, 0, -.15)).rotate((90, 0, 0))
S.add('connector pins', 'gold', pn, [C@at(y=y) for y in PY], why='contacts'); S.add('connector pin solder', 'solder', fillet(.34, .22).rotate((0, 0, 180)), [C@at(x=17.11, y=y) for y in PY], why='joints')
S.add('connector solder ears', 'tinned', box(18.9, 20.9, 0, .17, 0, 1.5) + box(18.9, 20.9, 0, .75, 0, .15), [C@at(y=3.03), C@at(y=-3.03)@at(x=39.8, rz=180)], why='hold the header against pull'); S.add('connector ear solder', 'solder', fillet(1.9, .3).rotate((0, 0, 90)).translate((19.9, .75, 0)), [C@at(y=3.03), C@at(y=-3.03)@at(x=39.8, rz=180)], why='joints')
for i, y in enumerate(PY): CUR[0] = f'J{i}'; pad(17.2, y, .75, .42, AW)
CUR[0] = 'ear'
for s in (-1, 1): pad(19.9, s*3.5, 2.2, 1.2, AW)
pg = box(18.95, 22.8, -2.64, 2.64, .42, 1.98, .1, .06); pg -= join([box(18, 21.62, y - .28, y + .28, .92, 1.48) + cyl(.36, 21.6, 23).rotate((0, 90, 0)).translate((0, y, 1.2)) + box(21.75, 22.45, y - .24, y + .24, 1.4, 3) for y in PY]); lt = join([box(19.75, 22.3, -1.0, 1.0, 2.03, 2.2, 0, .03), box(21.95, 22.35, -1.0, 1.0, 1.95, 2.21), box(19.5, 19.8, -.95, .95, 1.95, 2.32)])
S.add('plug housing with latch', 'plastic_black', pg + lt, [C], why='holds the six crimps, snaps into the header')
S.add('crimp terminals', 'tinned', (box(19.1, 21.6, -.27, .27, .93, 1.47) - box(19, 20.95, -.155, .155, 1.045, 1.355)) + (cyl(.35, 21.58, 22.55, n=16) - cyl(.29, 21.8, 23, n=16)).rotate((0, 90, 0)).translate((0, 0, 1.2)), [C@at(y=y) for y in PY], why='crimped on the wire ends')
UP = L.PORT['signals']['p'][2] - ZT; order = [0, 1, 2, 3, 4, 5]; ringpos = {0: 200, 1: 128, 5: -16, 4: 56, 3: -88}; Rp = float(np.hypot(*L.PORT['signals']['p'][:2]))
for i, (col, ey, ez) in enumerate((('wire_black', -1, 1), ('wire_white', -1, -1), ('wire_yellow', 0, 1), ('wire_orange', 0, -1), ('wire_red', 1, 1), ('wire_blue', 1, -1))):   # rows and colours as leads.py takes them over
    def bun(x): return (x, .52*ey, UP + .26*ez)
    w_ = [(21.85, PY[i], 1.2), (22.6, PY[i], 1.2), (23.1, PY[i]*.985 + rng.normal(0, .02), 1.21 + rng.normal(0, .03))] + [bun(x) for x in np.linspace(25.6, Rp, 6)]
    S.add(f'signal wire {i + 1}', col, sweep(spline(w_, 7), np.interp(np.arange(len(w_)*7 - 6), [0, 20, 40], [.275, .27, .25]), 12), [C], why='from the crimp to port signals')
S.add('heat shrink over the loom', 'heatshrink', ring(.835, .95, 0, 1.75, .03).rotate((0, 90, 0)).translate((26.85, 0, UP)), [C], why='gathers the six wires')
cr = [(-1.6, -.93), (-1.6, .15), (-1.12, .75), (-.72, 1.27), (0, 1.6), (.72, 1.27), (1.12, .75), (1.6, .15), (1.6, -.93)]; S.add('lacing cord', 'lace', sweep([(25.9, y, z) for y, z in spline(np.array(cr), 5)[:, :2]], .15, 8) + sweep([(25.9, 1.6, -.93), (25.9, 0, -.95), (25.9, -1.6, -.93)], .14, 8) + join([Manifold.sphere(.3, 12).translate((25.9 + .12*s, .35 + .22*s, 1.66)) for s in (-1, 1)]) + sweep([(25.9, .3, 1.7), (26.3, .9, 1.72), (26.8, 1.0, 1.5)], .13, 8), [C], why='ties the loom to the board: takes the pull off the crimps')
# standoffs, screws, washers, sheet
RP = [at(RS*cos(a), RS*sin(a)) for a in SCR]; kn = circle(1.24, n=24) + sum((rect(-.14, .14, -1.33, 1.33).rotate(q) for q in range(0, 180, 15)), CrossSection()); kn = kn ^ circle(1.25, n=24)
S.add('standoff, pressed in', 'brass', (ext(kn, .42, 1.2) + ring(.5, 1.75, 1.2, 1.6, .05)) - cyl(.82, .5, 2, n=24), RP, why='carries the board 0.4 above the cover'); S.add('washer M1.6', 'stainless', ring(.86, 1.75, ZT, ZT + .22, .03), RP, why='spreads the head')
sp = pan(1.6, 2.0, 1.5, .85, 1.5); S.add('board screw M1.6x2, six-lobe', 'stainless', sp, [T@at(z=ZT + .22, rz=q) for T, q in zip(RP, (11, 47, 23, 34))], why='hold the board'); S.add('dot of thread lock on the board screws', 'threadlock', Manifold.sphere(.34, 14).scale((1, 1.5, .7)), [T@at(rz=q)@at(x=1.5, z=ZT + .3) for T, q in zip(RP, (200, 120, 310, 75))], why='keeps the screw from turning')
sh = circle(27.9, n=160) - slot.offset(.25) - sum((circle(2.0, RS*cos(a), RS*sin(a), 32) for a in SCR), CrossSection()); S.add('insulating sheet under the board', 'kapton', sh.extrude(.1).translate((0, 0, 1.2)), why='keeps the solder side off the metal')
# copper, mask, print
#ROUTE
from numba import njit
import heapq
@njit(cache=True)
def dijkstra(cop, a, b, src, goal, lim):
    """shortest track on the grid with 45 degree corners only; cop: 0 free, a and b the two pads, anything else blocked"""
    n = cop.shape[0]; dx = (1, 1, 0, -1, -1, -1, 0, 1); dy = (0, 1, 1, 1, 0, -1, -1, -1); D = np.full(n*n*8, 1e9); F = np.full(n*n*8, -1); h = [(0., -1)]; h.pop()
    for c in src:
        for d in range(8): D[c*8 + d] = 0.; heapq.heappush(h, (0., c*8 + d))
    k = 0
    while h:
        q, s = heapq.heappop(h)
        if q > D[s]: continue
        k += 1; c = s//8; d = s % 8; i = c//n; j = c % n
        if goal[i, j] and q > 0:
            o = [c]
            while F[s] >= 0: s = F[s]; o.append(s//8)
            return o
        if k > lim: break
        for t in (-1, 0, 1):
            e = (d + t) % 8; x = i + dx[e]; y = j + dy[e]
            if x < 1 or y < 1 or x >= n - 1 or y >= n - 1: continue
            v = cop[x, y]
            if v != 0 and v != a and v != b: continue
            w = q + (1.414 if e % 2 else 1.) + (1.2 if t else 0.); m = (x*n + y)*8 + e
            if w < D[m]: D[m] = w; F[m] = s; heapq.heappush(h, (w, m))
    return [-1]
gs = .2; gn = 300; g1 = (np.arange(gn) - gn/2 + .5)*gs; GX, GY = np.meshgrid(g1, g1, indexing='ij'); GR = np.hypot(GX, GY); cop = np.zeros((gn, gn), np.int64)
def inside(x, y, w, l, rot): u = (GX - x)*cos(rot) + (GY - y)*sin(rot); v = -(GX - x)*sin(rot) + (GY - y)*cos(rot); return (np.abs(u) < w/2) & (np.abs(v) < l/2)
cop[GR > 27.4] = -1
for i in range(24): a = 15*i + 7.5; cop[np.hypot(GX - 28.35*cos(a), GY - 28.35*sin(a)) < 1.35] = -1
ga = np.degrees(np.arctan2(GY, GX)); cop[(GR > 5.9) & (GR < 9.6) & np.any([np.abs((ga - a + 180) % 360 - 180) < 52 for a in FING], axis=0)] = -1; cop[(GR > 2.6) & (GR < 6.0)] = 0
for a in SCR: cop[np.hypot(GX - RS*cos(a), GY - RS*sin(a)) < 2.05] = -1
for x, y in FID: cop[np.hypot(GX - x, GY - y) < 1.1] = -1
cop[inside(23.4*cos(AW), 23.4*sin(AW), 11.2, 7.4, AW)] = -1
for q in BODY: cop[inside(*q)] = -1
for i, q in enumerate(PADS): cop[inside(q[1], q[2], q[3] + .26, q[4] + .26, q[5])] = i + 1
used = set(); TRK = []; VIA = []; TW = []
def go(i, goal, b=-9, lim=250000):
    src = np.flatnonzero(cop.ravel() == i + 1); near = np.hypot(GX.ravel()[src] - PADS[i][1], GY.ravel()[src] - PADS[i][2]); src = src[near < near.min() + .15] if len(src) else src
    if not len(src): return None
    o = dijkstra(cop, i + 1, b, src, goal, lim); return None if o[0] < 0 else np.array([(GX.ravel()[k], GY.ravel()[k]) for k in o[::-1]])
def lay(P, i, j=None):
    ij = np.round(P/gs + gn/2 - .5).astype(int)
    for u, v in ij: w = cop[u-1:u+2, v-1:v+2]; w[w == 0] = -2
    P = P.copy(); P[0] = PADS[i][1:3]
    if j is not None: P[-1] = PADS[j][1:3]
    d = np.diff(P, axis=0); keep = [0] + [k for k in range(1, len(P) - 1) if abs(d[k-1][0]*d[k][1] - d[k-1][1]*d[k][0]) > 1e-6] + [len(P) - 1]; TRK.append(P[keep]); FAT = ('J0', 'J1', 'C1', 'C2', 'D1', 'L1', 'Q1', 'U7'); TW.append(.13 if PADS[i][0] in FAT or (j is not None and PADS[j][0] in FAT) else .075); used.add(i); used.add(j)
def link(A, B_, n):
    """joins n pad pairs of two parts, the nearest first"""
    ia = [i for i, q in enumerate(PADS) if q[0] == A and i not in used]; ib = [i for i, q in enumerate(PADS) if q[0].startswith(B_) and i not in used]
    for _ in range(n):
        c_ = sorted((math.hypot(PADS[i][1] - PADS[j][1], PADS[i][2] - PADS[j][2]), i, j) for i in ia for j in ib if i not in used and j not in used)
        for _, i, j in c_[:6]:
            P = go(i, cop == j + 1, j + 1)
            if P is not None and len(P) < 260: lay(P, i, j); break
for A, B_, n in (('U4', 'Y1', 2), ('U2', 'U4', 4), ('U6', 'U4', 4), ('U3', 'U1', 3), ('U3', 'U2', 3), ('J2', 'U5', 1), ('J3', 'U5', 1), ('J0', 'C2', 1), ('U1', 'U9', 3), ('U5', 'U4', 3), ('U6', 'U9', 2), ('U1', 'U4', 4), ('U8', 'U4', 2), ('Q1', 'C1', 1), ('U7', 'C1', 1), ('L1', 'D1', 1), ('L1', 'U7', 1), ('U10', 'U1', 2), ('U11', 'U4', 2), ('U13', 'U9', 2), ('U12', 'U6', 2), ('LED0', 'U5', 1), ('LED1', 'U4', 1)): link(A, B_, n)
for i in [i for i, q in enumerate(PADS) if q[0][0] == 'P']: c_ = [j for j, q in enumerate(PADS) if q[0] == 'U4' and j not in used]; P = go(i, np.isin(cop, np.array(c_) + 1), -9) if 0 else None
IC = [j for j, q in enumerate(PADS) if q[0][0] in 'UQCDL' and q[0] != 'ear']
for i, q in enumerate(PADS):                                                                                        # every small part goes to the nearest chip
    if q[0][:2] in ('rc', 'TP') or q[0][0] == 'P':
        if i in used: continue
        for _, j in sorted((math.hypot(q[1] - PADS[j][1], q[2] - PADS[j][2]), j) for j in IC if j not in used)[:3]:
            if math.hypot(q[1] - PADS[j][1], q[2] - PADS[j][2]) > 9: break
            P = go(i, cop == j + 1, j + 1, 60000)
            if P is not None and len(P) < 70: lay(P, i, j); break
for i, q in enumerate(PADS):                                                                                        # the rest dive to an inner layer through a via
    if i in used or q[0] in ('ear', 'x'): continue
    f = (cop == 0); f = f & np.roll(f, 1, 0) & np.roll(f, -1, 0) & np.roll(f, 1, 1) & np.roll(f, -1, 1) & (GR < 27) & (np.hypot(GX - q[1], GY - q[2]) > .75); P = go(i, f, -9, 60000)
    if P is None or len(P) > 40: continue
    lay(P, i); VIA.append(tuple(P[-1])); cop[np.hypot(GX - P[-1][0], GY - P[-1][1]) < .5] = -2
for r_, st in ((26.95, 3.4), (10.35, 9.)):                                                                              # ground stitching along the edges
    for a in np.arange(0, 360, st):
        k = tuple(np.round(np.array([r_*cos(a), r_*sin(a)])/gs + gn/2 - .5).astype(int))
        if cop[k] == 0 and fits(area(r_*cos(a), r_*sin(a), .5, .5)): VIA.append((r_*cos(a), r_*sin(a)))
SG = []
for P, W_ in zip(TRK, TW):
    for u, v in zip(P, P[1:]): L_ = np.linalg.norm(v - u); SG.append(rect(0, L_, -W_, W_).rotate(math.degrees(math.atan2(*(v - u)[::-1]))).translate(tuple(u)))
    SG += [circle(W_, *u, n=8) for u in P[1:-1]]
trk = CrossSection.batch_boolean(SG, mf.OpType.Add) - pads - sum((circle(.2, x, y, 10) for x, y in VIA), CrossSection())
top = outline.offset(-.18, mf.JoinType.Round, 2., 16).simplify(.01) - pads.offset(.05, mf.JoinType.Miter, 2.) - fidm
cu = outline.offset(-.12, mf.JoinType.Miter, 2.).simplify(.01); CUZ = [ZB + .03, ZB + .22, ZT - .255, ZT - .065]; cul = join([cu.extrude(.035).translate((0, 0, z)) for z in CUZ]); S.add('copper layers in the board, four', 'copper_bare', cul, why='ground, supply and signals; seen where the saw cuts the edge')
S.add('board, glass-fibre core', 'fr4', outline.simplify(.006).extrude(ZT - ZB - .06).translate((0, 0, ZB + .03)) - cul, why='carries every chip and the copper'); S.add('solder mask, top', 'pcb', top.extrude(.03).translate((0, 0, ZT - .03)), why='insulates the copper'); S.add('solder mask, bottom', 'pcb', outline.offset(-.18).extrude(.03).translate((0, 0, ZB)), why='insulates the copper')
S.add('copper tracks under the mask', 'pcb', trk.simplify(.004).extrude(.032).translate((0, 0, ZT - .01)), why='join the chips; seen through the lacquer as ridges'); S.add('gold pads and test points', 'gold', ((pads ^ outline)).extrude(.035).translate((0, 0, ZT - .03)), why='where parts are soldered and probes touch'); S.add('via', 'gold', ring(.13, .27, ZT, ZT + .012, n=14), [at(x, y) for x, y in VIA], why='joins the copper layers')
S.add('silkscreen', 'silk', join(silk), why='names of the parts')
cc = (outline.offset(-.32, mf.JoinType.Round, 2., 16) - outline.offset(-.52, mf.JoinType.Round, 2., 16)); S.add('conformal coat edge', 'varnish', cc.extrude(.03).translate((0, 0, ZT)), why='edge of the clear coat, where the brush stopped')
print({k: len(v) for k, v in parts.items()}, 'vias', len(VIA), 'pads', len(PADS), 'tracks', len(TRK)); print(sorted(((p[2].num_tri(), p[0]) for p in S.P), reverse=True)[:8])
S.save()
