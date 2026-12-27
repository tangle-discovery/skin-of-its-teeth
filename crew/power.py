"""POWER: the front bay of the thigh, seen from +z.  From the bottom (y 92) up: ankle drive module (two channels), capacitor bank, bus bars with blade fuse and shunt, inertial sensor on rubber, communications board."""
from kit import *
import layout as L
from collections import defaultdict
rng = np.random.default_rng(204); S = Sub('power'); J = lambda s=1.: float(rng.normal(0, s))
TOP = 38.1; BOT = 36.5; FL = 34.; SEAT = 32.                          # board top and underside, tray floor, web face
PL = defaultdict(list)                                                 # placements gathered from several boards: key -> matrices
# ================================================================ small library
_box = box; _text = text
def text(t, size, h, z=0., center=True): m = _text(t, size, h, 0., center); return Manifold(m.to_mesh()).translate((0, 0, z))
def box(x0, x1, y0, y1, z0, z1, r=0., c=0.): q = min(x1 - x0, y1 - y0); r = min(r, .4*q); return _box(x0, x1, y0, y1, z0, z1, r, min(c, .3*q, .3*(z1 - z0)))
def leg(out, h, w, t=.15, foot=.55):                                   # gull-wing leg: leaves the body at x = 0, height h, its foot lies on z = 0
    k = out - foot; P = [(-.2, h), (.28*k, h), (k*.75, 0), (out, 0), (out, t), (k*.75 + .12, t), (.28*k + .12, h + t), (-.2, h + t)]; return ext(P, -w/2, w/2).rotate((90, 0, 0))
def body(w, d, z0, h, c=.12, dot=True, label=None, size=1., second=None):
    m = box(-w/2, w/2, -d/2, d/2, z0, z0 + h, .08, c)
    if dot: m -= cyl(min(.3, w*.07), z0 + h - .08, z0 + h + 1, x=-w/2 + min(.8, w*.18), y=-d/2 + min(.8, w*.18), n=14)
    return m
def lug(d, D, l, rb, t=.8):                                            # ring lug, ring centre at the origin, underside z = 0, barrel along +y
    w = 2*rb + .4; m = ext((circle(D/2) + poly([(-w/2, 0), (w/2, 0), (rb, l*.55), (-rb, l*.55)])) - circle(d/2), 0, t, .1)
    b = (cyl(rb + .45, 0, l*.5, .08) - cyl(rb*.93, -1, l*.5 + 1)).rotate((-90, 0, 0)).translate((0, l*.5, rb + .45)); dent = Manifold.sphere(.8, 16).translate((0, l*.74, 2*rb + 1.35)); return (m + b) - dent
def header(n, pitch, depth, h, wall=.7, back=1.2):                    # shrouded header, mouth at y = 0 facing -y, body to +y, floor z = 0
    w = (n - 1)*pitch + 2*wall + 2.4; m = box(-w/2, w/2, 0, depth, 0, h, .25, .12) - box(-w/2 + wall, w/2 - wall, -1, depth - back, wall, h - wall, .15); m -= box(-1.1, 1.1, -1, 3.2, h - wall - 1, h + 1); return m
def hexpost(af, z0, z1): return cyl(af/math.sqrt(3), z0, z1, .15, n=6)
def tie(w, h, b=2.4, t=.9, tail=2.5):                                  # cable tie round a bundle w x h (in x, z), lying across y; head on +x side top
    r = min(w, h)*.45; o = rect(-w/2 - t, w/2 + t, -h/2 - t, h/2 + t, r + t) - rect(-w/2, w/2, -h/2, h/2, r); m = o.extrude(b).translate((0, 0, -b/2)).rotate((90, 0, 0)); m += box(w*.12, w*.12 + 3.6, -b/2 - .71, b/2 + .73, h/2 + .13, h/2 + 2.31, .3, .2); m += _box(w*.12 + 3.41, w*.12 + 3.63 + tail, -b/2 + .03, b/2 - .04, h/2 + .71, h/2 + 1.32); return m
# ================================================================ 1. tray: one machined part, heat spreader of the bay
slot = rect(-8., 8., 251.5, 260.5, 4.4)
o = rect(-21.4, 21.4, 92.6, 299.6, 2.5); tray = ext(o, SEAT, 36.2, .25) - ext(rect(-20.1, 20.1, 93.9, 298.3, 1.6), FL, 40)
tray += join([cyl(4.2, SEAT, FL + .01, x=x, y=y) for x, y in L.THIGH['tapped']['front']]) + join([cyl(4.6, SEAT, FL + .6, .25, x=-9., y=292.5)])
tray = tray ^ ext(o, SEAT, 40)
tray -= join([cyl(1.65, 30, 40, x=x, y=y) for x, y in L.THIGH['tapped']['front']])
rib = lambda x0, x1, y0, y1: box(x0, x1, y0, y1, 33.1, 40, 1.4)          # shallow pockets that leave ribs, corner radius 1.4
tray -= rib(-15., -1.5, 124, 137) + rib(1.5, 9., 124, 137) + rib(-19., -9., 238, 249) + rib(-19., -11., 252.5, 260) + rib(11., 19., 252.5, 260) + rib(-3.5, 6., 284.5, 297.5) + rib(-19., -1., 172, 194) + rib(-19., -1., 196.5, 218)
tray -= ext(slot, 30, 40) + join([ext(rect(sx*20.75 - 2, sx*20.75 + 2, y - 5, y + 5, 1.2), 34.6, 40) for sx in (-1, 1) for y in (110, 128, 146, 182, 196, 210, 240, 272)])
HP = np.array([(8, 104, FL + 1.1), (8, 160, FL + 1.1), (12, 172, FL + 1.1), (12, 227.4, FL + 1.1)]); tray -= sweep(bend(HP - (0, 0, .4), 9), 1, flat=(5.2, 2.6))
SCR = [(18.6, 107.), (-18.6, 107.), (18.6, 139.7), (-18.6, 139.7), (18.6, 152.), (-18.6, 152.), (0., 170.6), (0., 219.4), (18.6, 264.8), (-.6, 282.8), (18.4, 280.5)]  # board screws M2.5
IM = [(-18.9, 264.6), (-6.3, 264.6), (-18.9, 281.4), (-6.3, 281.4)]
tray -= join([cyl(2.9, FL, 40, x=x, y=y) for x, y in SCR + IM]) + join([cyl(3.4, FL, 40, x=x, y=y) for x, y in L.THIGH['tapped']['front']])
tray -= join([cyl(1.27, 30, 40, x=x, y=y, n=20) for x, y in SCR + IM]) + cyl(2.02, 30, 40, x=-9, y=292.5, n=24)
tray -= text('K04-201', 2.6, 1, FL - .12).translate((8., 295.6, 0)) + text('B', 2.6, 1, FL - .12).translate((17, 258, 0))
S.add('tray, heat spreader', 'al_clear', tray, why='carries every board and takes their heat into the web')
pipe = sweep(bend(HP, 9), 1, flat=(4.8, 2.1)); S.add('flat heat pipe', 'copper_bare', pipe, why='carries heat from the transistors up the tray')
S.add('tray screw M3', 'steel_black', screw(3., 6., 'button'), at=[at(x, y, FL + .5 + .1, rz=rng.uniform(0, 60)) for x, y in L.THIGH['tapped']['front']], why='holds the tray to the web')
S.add('tray washer M3', 'stainless', washer(3., 6.4, .6), at=[at(x, y, FL) for x, y in L.THIGH['tapped']['front']])
gr = ext(rect(-9.2, 9.2, 250.3, 261.7, 5.5), FL, FL + 1.1, .3) + ext(slot.offset(-.02), 28., FL + .01); gr -= join([cyl(1.52, 20, 40, x=x, y=256) for x in (-4.5, 4.5)]) + box(-2.85, 2.85, 255.8, 256.2, 20, 40)
S.add('slot grommet', 'rubber', gr, why='lets the bus jumpers and the flat cable through the web without chafing')
# ================================================================ 2. boards
def board(o, holes, r=1.35): return ext(o, BOT, TOP, .08) - join([cyl(r, 30, 50, x=x, y=y, n=20) for x, y in holes])
corner = lambda x, y: rect(min(x, x*1.5), max(x, x*1.5), y - 4.5, y + 4.5, 0)
db = rect(-20.9, 20.9, 94., 166., 1.) - corner(13.6, 98) - corner(13.6, 162) - corner(-13.6, 162)
S.add('ankle drive board', 'pcb', board(db, SCR[:6]), why='two motor channels for the ankle')
cb = rect(-20.9, 20.9, 168.3, 221.7, 1.) - sum((rect(q - 2., q + 2., y0, y0 + .85) for q in (-18.2, 18.2) for y0 in (168.4, 220.75)), CrossSection()); S.add('capacitor board', 'pcb', board(cb, SCR[6:8]) - join([cyl(.45, 30, 40, x=sx*3.8, y=y + q, n=10) for sx in (-1, 1) for y in (175.5, 188.5, 201.5, 214.5) for q in (-2.5, 2.5)]), why='joins the eight cans to the bus')
nb = rect(-3.4, 20.9, 262.2, 298.9, 1.) - rect(14.6, 25, 285.5, 300); S.add('communications board', 'pcb_black', board(nb, SCR[8:]), why='bus gateway of the leg')
KEEP = defaultdict(list)                                              # occupied rectangles on each board
def keep(b, x, y, w, d): KEEP[b].append((x - w/2, x + w/2, y - d/2, y + d/2))
for x, y in SCR: keep('d' if y < 160 else 'n', x, y, 5.2, 5.2)
S.add('hex standoff', 'brass', hexpost(4.5, FL, BOT) - cyl(1.3, 0, 60, n=20), at=[at(x, y, rz=rng.uniform(0, 60)) for x, y in SCR], why='boards stand 2.5 mm off the tray')
S.add('board screw M2.5', 'stainless', screw(2.5, 5.6), at=[at(x, y, TOP + .45, rz=rng.uniform(0, 60)) for x, y in SCR[:2] + SCR[6:]])
S.add('board washer M2.5', 'stainless', washer(2.5, 5., .45), at=[at(x, y, TOP) for x, y in SCR[:2] + SCR[6:]])
# ---- transistors: 5 x 6 packages with four gull-wing leads (three source, one gate) and a drain tab
XT = [-14.75 + 5.9*i for i in range(6)]; ROW = [(x, 112., 0) for x in XT] + [(x, 145.2, 180) for x in XT]
T5 = [at(x + J(.03), y + J(.03), TOP, rz=r + J(.4)) for x, y, r in ROW]
tb = body(4.9, 4.4, .12, .98, .14, label=1); S.add('transistor laser mark', 'silk', text('K04', 1.05, .015, 1.1).translate((.2, .6, 0)) + text('N100', .8, .015, 1.1).translate((.2, -.8, 0)), at=T5)
S.add('power transistor', 'chip', tb, at=T5, why='half-bridge switch, twelve of them'); S.add('transistor drain tab', 'tinned', box(-2.1, 2.1, 1.9, 3.1, .02, .3, .2, .05), at=T5)
S.add('transistor lead', 'tinned', leg(.95, .45, .5).rotate((0, 0, -90)).translate((0, -2.2, 0)), at=[t@at(x=q) for t in T5 for q in (-1.9, -.63, .63, 1.9)], why='gate and source')
S.add('solder at transistor', 'solder', ext([(-2.3, 0), (2.3, 0), (2.1, .6), (-2.1, .6)], 0, .1).translate((0, 3., 0)), at=T5)
for x, y, r in ROW: keep('d', x, y, 5.4, 6.8)
SH = [(x, 106.6) for x in (-9.6, 0, 9.6)] + [(x, 151.8) for x in (-12., 0, 12.)]
sb = box(-2.3, 2.3, -1.6, 1.6, .06, .62, .1, .08); S.add('phase shunt print', 'silk', text('R001', 1.35, .015, .62), at=[at(x, y, TOP) for x, y in SH]); S.add('phase shunt 2512', 'chip', sb, at=[at(x, y, TOP, rz=J(.6)) for x, y in SH], why='measures the phase current')
S.add('phase shunt end', 'tinned', box(-3.2, -2.2, -1.6, 1.6, 0, .66, .08, .06), at=[at(x, y, TOP, rz=a) for x, y in SH for a in (0, 180)])
for x, y in SH: keep('d', x, y, 7., 3.8)
# ---- controller, gate drivers, other ICs.  One leg solid serves all
def ic(name, x, y, w, d, nx, ny, p, h=1.2, brd='d', lab=('K04', 'M7'), rot=0, out=1.0, lw=.24, size=None):
    s = size or w*.17; m = body(w, d, .12, h, .15); T = at(x, y, TOP, rz=rot + J(.3)); S.add(name, 'chip', m, at=[T]); S.add(name.split(',')[0] + ' laser mark', 'silk', text(lab[0], s, .015, .12 + h).translate((0, s*.55, 0)) + text(lab[1], s*.8, .015, .12 + h).translate((0, -s*.8, 0)), at=[T])
    Q = [at(x=(i - (nx - 1)/2)*p, y=s_*d/2, rz=90*s_) for i in range(nx) for s_ in (-1, 1)] + [at(x=s_*w/2, y=(i - (ny - 1)/2)*p, rz=0 if s_ > 0 else 180) for i in range(ny) for s_ in (-1, 1)]
    PL['leg fine' if lw < .3 else 'leg wide'] += [T@q for q in Q]; keep(brd, x, y, *((w + 2.6, d + 2.6) if rot % 180 == 0 else (d + 2.6, w + 2.6)))
ic('motor controller, 64 legs', -5.2, 128.6, 10, 10, 16, 16, .5, 1.3, lab=('K04-212', 'V3 26-51'), size=1.6)
ic('gate driver A', 6.3, 124.7, 6.2, 4.4, 9, 0, .65, .95, lab=('GD6', 'A'), size=1.3); ic('gate driver B', 6.3, 132., 6.2, 4.4, 9, 0, .65, .95, lab=('GD6', 'B'), size=1.3)
ic('bus transceiver', 14.2, 273.5, 4.9, 3.9, 4, 0, 1.27, 1.4, 'n', ('CAN', '2x'), lw=.4, size=1.2)
ic('network processor, 48 legs', 13.2, 281., 7, 7, 12, 12, .5, 1.2, 'n', ('K04-232', 'V1'), size=1.2) if False else None
S.add('ferrite bead core', 'chip', (box(-1.6, 1.6, -.8, .8, .02, 1., .15, .1)), at=[at(-10.9, 164., TOP), at(-10.9, 160.8, TOP)]); keep('d', -10.9, 162.4, 4, 6)
# ---- electrolytic cans, standing on the drive board
def can(r, h):
    g = .55; al = turn([(0, .6), (r*.9, .6), (r - .1, .9), (r, 1.4), (r, 2.0), (r - g, 2.5), (r - g, 2.9), (r, 3.4), (r, h - .5), (r - .5, h), (r*.72, h), (r*.70, h - .12), (0, h - .12)], 48)
    for a in (0, 60, 120): al -= box(-r*.62, r*.62, -.12, .12, h - .32, h + 1).rotate((0, 0, a))
    return al
CB = [(-16.2, 121.4), (16.2, 121.4), (15.3, 0)][:2]; K8 = can(4., 10.6); S.add('smd electrolytic can', 'al_machined', K8, at=[at(x, y, TOP, rz=30 + J(4)) for x, y in CB], why='smooths the bus at the transistors')
S.add('smd can base', 'plastic_black', ext(poly([(-4.2, -4.2), (3., -4.2), (4.2, -3.), (4.2, 3.), (3., 4.2), (-4.2, 4.2)]), 0, .9, .1) - cyl(3.93, .58, 2), at=[at(x, y, TOP, rz=90) for x, y in CB])
S.add('smd can mark', 'plastic_black', ((circle(3.3) ^ rect(1.3, 5, -5, 5)).extrude(.03).translate((0, 0, 10.48))) , at=[at(x, y, TOP, rz=30 + J(4)) for x, y in CB])
S.add('smd can print', 'plastic_black', text('220', 1.9, .03, 10.48).translate((-.9, .9, 0)) + text('63V', 1.6, .03, 10.48).translate((-.9, -1.3, 0)), at=[at(x, y, TOP) for x, y in CB])
for x, y in CB: keep('d', x, y, 8.8, 8.8)
# ---- choke of the board supply: open drum with visible turns
S.add('supply choke core', 'chip', ring(1.75, 3.05, .75, 3.0, .25).translate((15.6, 131.6, TOP)), why='step-down converter')
tw = []; NT = 13; CI, CO, C0, C1_ = 1.50, 3.30, .50, 3.25
for i in range(NT):
    for f, r_, z_ in ((0, CO, C0 + .3), (.22, CO, C1_ - .3), (.30, CO - .35, C1_), (.45, CI + .35, C1_), (.53, CI, C1_ - .3), (.75, CI, C0 + .3), (.83, CI + .35, C0), (.95, CO - .35, C0)):
        a_ = 20 + (i + (f if f < .5 else .5 + (f - .5)))*318/NT; tw.append((15.6 + r_*cos(a_), 131.6 + r_*sin(a_), TOP + z_ + J(.02)))
S.add('supply choke winding', 'copper_enamel', sweep([tuple(np.array(tw[0]) - (0, 0, .7))] + tw, .2, 8), why='turns seen from above'); S.add('supply choke base', 'plastic_black', box(-3.6, 3.6, -3.6, 3.6, .1, .32, .8, .05), at=[at(15.6, 131.6, TOP)]); S.add('choke foot', 'tinned', box(-3.3, 3.3, -.9, .9, 0, .12), at=[at(15.6, 134.1, TOP), at(15.6, 129.1, TOP)]); keep('d', 15.6, 131.6, 7.4, 7.6)
# ---- crystal cans, light-emitting diodes, buttons
xt = [at(-15.3, 129.2, TOP, rz=90), at(9.4, 281.6, TOP)]; S.add('crystal can', 'stainless', box(-1.6, 1.6, -1.25, 1.25, .25, .85, .4, .15) + box(-1.5, 1.5, -1.15, 1.15, 0, .3, .3) - text('25', 1., 1, .81), at=xt); keep('d', -15.3, 129.2, 3.4, 4.); keep('n', 9.4, 281.6, 4, 3.4)
LED = [(-19.3, 130.0), (-19.3, 132.2), (19.2, 270.4), (19.2, 272.6), (19.2, 274.8)]; S.add('status light', 'led', box(-.5, .5, -.4, .4, .02, .7, .1, .08), at=[at(x, y, TOP, rz=90) for x, y in LED]); S.add('status light end', 'gold', box(-.85, -.5, -.4, .4, 0, .35), at=[at(x, y, TOP, rz=a) for x, y in LED for a in (90, 270)])
for x, y in LED: keep('d' if y < 200 else 'n', x, y, 1.6, 2.2)
# ================================================================ 3. connectors of the drive board
P = L.PORT['power_out']['p']                                           # (-14, 92, 42), mouth faces -y
hb = box(-6.3, 6.3, 92., 104.4, TOP, 46.1, .4, .2) - box(-5.3, 5.3, 90, 99., 38.9, 45.1, .3) - box(-1.6, 1.6, 90, 95.5, 44, 47) - join([box(x - .5, x + .5, 90, 96.5, 44.8, 45.6) for x in (-4.3, 4.3)]); hb = hb.translate((P[0], 0, 0))
hb -= box(P[0] - 2.65, P[0] + 2.65, 90, 98.5, 45.95, 47) + box(P[0] - 2.65, P[0] + 2.65, 97.2, 98.5, 44, 47) + join([box(P[0] + dx - .6, P[0] + dx + .6, 90, 104.6, z - .4, z + .4) for dx in (-3.5, 0, 3.5) for z in (40.3, 43.7)]); S.add('ankle connector print', 'silk', text('ANKLE', 1.9, .04, 46.1).translate((P[0], 101.7, 0))); S.add('ankle connector body', 'plastic_black', hb, why='all power and signals of the ankle leave here'); keep('d', P[0], 98, 13.4, 13.6)
PIN = [(P[0] + dx, z) for dx in (-3.5, 0, 3.5) for z in (40.3, 43.7)]; S.add('ankle connector pin', 'gold', (box(-.6, .6, 95., 104.5, -.4, .4, .05, .15)), at=[at(x, 0, z) for x, z in PIN])
S.add('ankle connector solder tail', 'tinned', box(-.28, .28, 104.3, 105.9, TOP, TOP + .35, .1, .05) , at=[at(P[0] + dx, 0, 0) for dx in (-1.8, -.95, -.1, .75)]); keep('d', P[0], 105, 13., 2.4)
sp = header(8, 1.5, 9., 6.).translate((3.6, 92.8, TOP)); S.add('spare port body', 'plastic_white', sp, why='second sensor port, closed by a blanking plug'); keep('d', 3.6, 97.6, 14.6, 11.)
S.add('spare port blanking plug', 'rubber', box(-6.3, 6.3, 91.9, 99.4, .85, 5.15, .4, .2).translate((3.6, 0, TOP))); S.add('spare port print', 'silk', text('SPARE', 1.9, .05).rotate((90, 0, 0)).translate((3.6, 91.9, TOP + 3)))
S.add('spare port solder tail', 'tinned', leg(1.2, .6, .5, .2).rotate((0, 0, 90)).translate((0, 101.8, TOP)), at=[at(3.6 - 5.25 + 1.5*i) for i in range(8)])
# ================================================================ 4. finned lid over channel B, with gasket, pads and captive screws
LX = 20.9; ld = box(-LX, LX, 137.2, 156.8, TOP + .5, 44., 1., .25) - box(-19.3 + 2.6, 19.3 - 2.6, 138.6, 155.4, 30, 41.2, 1.2) - box(-19.7, 19.7, 142.3, 149.4, 30, 41.2, 1.)
ld += join([box(x - .65, x + .65, 143.4, 156.8, 43.9, 52.3, .3, .2) for x in np.arange(-19.6, 20, 2.8)]) - join([cyl(3., 43., 60, x=x, y=152.) for x in (-18.6, 18.6)])
ld += join([cyl(2.9, TOP + .02, 44., x=x, y=y) ^ box(-LX, LX, 137.2, 156.8, 0, 60) for x, y in SCR[2:6]]); ld -= join([cyl(1.4, 30, 60, x=x, y=y, n=20) + cyl(2.5, 43., 60, x=x, y=y) for x, y in SCR[2:6]])
lt = text('ANKLE DRIVE', 2.5, 1, 43.88).translate((2.6, 141.45, 0)) + text('2 CH   48 V   K04-210', 1.45, 1, 43.88).translate((2.6, 138.8, 0)); ld -= lt
S.add('lid lettering', 'silk', lt ^ box(-20, 20, 137, 144, 43.87, 43.99), why='white fill in the engraving'); tri = poly([(-15.1, 138.), (-9.5, 138.), (-12.3, 142.9)]).offset(.25, mf.JoinType.Round, 2., 16)
S.add('hot surface label', 'paint_mark', ext(tri, 44., 44.06), why='warns of the hot lid'); S.add('hot surface sign', 'plastic_black', (ext(tri - tri.offset(-.4), 44.05, 44.09) + text('!', 3.2, .04, 44.05).translate((-12.3, 139.75, 0))))
S.add('finned lid', 'al_black', ld, why='cools and covers the second channel')
gk = (rect(-LX + .3, LX - .3, 137.5, 156.5, .8) - rect(-19.3, 19.3, 138.7, 155.3, .8)) - sum((circle(3.1, x, y) for x, y in SCR[2:6]), CrossSection()); S.add('lid gasket', 'foam', ext(gk, TOP, TOP + .5), why='keeps dust out')
S.add('lid captive screw M2.5', 'stainless', screw(2.5, 9.6), at=[at(x, y, 43.45, rz=rng.uniform(0, 60)) for x, y in SCR[2:6]]); S.add('lid screw retaining washer', 'plastic_white', ring(1.27, 2.4, 43., 43.45, .05), at=[at(x, y) for x, y in SCR[2:6]], why='keeps the screw in the lid when it is loose')
S.add('thermal pad on transistors', 'thermal_pad', box(-17.4, 17.4, 142.8, 147.6, TOP + 1.1, 41.2, .3, .1)); S.add('thermal pad to tray', 'thermal_pad', box(-17., 5.2, -3.2, 3.2, FL, BOT, .3, .1), at=[at(y=111.9), at(y=145.2)])
KEEP['d'].append((-21, 21, 137., 157.)); keep('d', -6.2, 162, 6.4, 6.4); keep('d', 6.2, 162, 6.4, 6.4)
# ================================================================ 5. capacitor bank: eight cans lying on the board, leads to the middle
YC = [175.5, 188.5, 201.5, 214.5]; R, LC, ZC = 6.25, 15., TOP + .35 + 6.25; CT = []
for y in YC:
    for s in (1, -1): CT.append((at(s*(5.5 + abs(J(.12))), y + J(.05), ZC, ry=90*s), (180 if s > 0 else 0) + J(7), s))
TT = [t@at(rz=a) for t, a, s in CT]
S.add('bank can sleeve', 'plastic_black', turn([(R - .35, .5), (R - .1, .3), (R, .7), (R, 1.7), (R - .45, 2.2), (R - .45, 2.6), (R, 3.1), (R, LC - .5), (R - .2, LC - .1), (R - .9, LC + .02), (R - .9, LC - .12), (R - .35, LC - .3)], 56), at=TT, why='bulk capacitor, printed shrink sleeve')
ca = turn([(0, .9), (R - .6, .9), (R - .36, 1.1), (R - .36, 1.6), (R - .8, 2.2), (R - .8, 2.6), (R - .36, 3.2), (R - .36, LC - .32), (R - .9, LC - .13), (R - 1.2, LC - .2), (0, LC - .2)], 48) - join([box(-.13, 4., -.13, .13, LC - .4, LC + 1).rotate((0, 0, a)) for a in (90, 210, 330)]); S.add('bank can', 'al_machined', ca, at=TT)
S.add('bank can rubber bung', 'rubber', cyl(R - .75, .35, .9, .1) + cyl(1.1, .15, .5, .1, y=2.5) + cyl(1.1, .15, .5, .1, y=-2.5), at=TT)
tx = text('1000µF', 2.7, .06).translate((0, 1.7, 0)) + text('63V 105°C', 1.75, .06).translate((0, -1.5, 0)); tx = text('1000µF', 1.72, .06).translate((0, 1.5, 0)) + text('63V 105°C', 1.16, .06).translate((0, -.55, 0)) + text('K04-C 26/48', .85, .06).translate((0, -2.3, 0))
for nme, sg in (('right', 1), ('left', -1)): S.add(f'bank can print, {nme}', 'silk', wrap(tx.rotate((0, 0, 90*sg)).translate((0, 6.95, -.02)), R), at=[t@at(rz=J(3)) for t, c in zip(TT, CT) if c[2] == sg])
st = sector(R - .02, R + .035, 62, 92, 3.3, LC - .7); mn = join([sector(R - 1, R + 1, 70, 84, z, z + .55) for z in (5, 8, 11)]); S.add('bank can minus stripe', 'al_clear', st - mn, at=TT)
ld1 = sweep(bend([(0, 0, .7), (0, 0, -1.7), (ZC - BOT + .5, 0, -1.7)], .9, .3), .4, 10)     # local +x is world -z for ry = 90
S.add('bank can lead', 'tinned', ld1, at=[t@at(y=q) if s > 0 else t@at(rz=180)@at(y=q) for t, a, s in CT for q in (-2.5, 2.5)], why='bent down into the board')
S.add('bank solder cone', 'solder', turn([(0, 0), (1.05, 0), (.75, .25), (.5, .8), (.42, 1.1), (0, 1.1)], 20), at=[at(t[0, 3] - s*1.7, t[1, 3] + q, TOP) for t, a, s in CT for q in (-2.5, 2.5)])
for i, y in enumerate(YC[:-1]):
    for s in (1, -1): PL['bead'].append(at(s*(11.6 + J(.8)), y + 6.5, TOP, rz=J(.3)))
gl = ((box(-6.2, 6.2, -3., 3., 0, 4.6, .5) - join([cyl(R + .02, -20, 20).rotate((0, 90, 0)).translate((0, q, ZC - TOP)) for q in (-6.5, 6.5)])) ); S.add('bank adhesive bead', 'plastic_white', gl.decompose()[0] if len(gl.decompose()) else gl, at=PL.pop('bead'), why='silicone that keeps the cans from shaking')
# two steel straps over the bank, screwed to the tray rim side
import itertools
def strap(x0, x1):
    yy = [168.9] + [y for y in YC] + [221.1]; o = sum((circle(R + .75, y, ZC) for y in YC), CrossSection()); i = sum((circle(R + .05, y, ZC) for y in YC), CrossSection()); up = rect(160, 230, ZC + 3.4, 60); band = (o - i) ^ up
    brid = sum((poly([(a + 2.6, ZC + 5.72), (b - 2.6, ZC + 5.72), (b - 2.6, ZC + 6.42), (a + 2.6, ZC + 6.42)]) for a, b in zip(YC, YC[1:])), CrossSection()); prof = band ^ rect(160, 230, ZC + 5.72, 60); prof += brid
    a, b = YC[0], YC[-1]; prof += (circle(R + .75, a, ZC) - circle(R + .05, a, ZC)) ^ rect(160, a, ZC, 60); prof += (circle(R + .75, b, ZC) - circle(R + .05, b, ZC)) ^ rect(b, 230, ZC, 60)
    prof += rect(a - R - .75, a - R - .05, BOT - .78, ZC + .01) + rect(b + R + .05, b + R + .75, BOT - .78, ZC + .01) + rect(a - R - .75, a - R + 2., BOT - .78, BOT - .08) + rect(b + R - 2., b + R + .75, BOT - .78, BOT - .08); return prof.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))
sp_ = strap(16.4, 20.); S.add('bank strap', 'spring_steel', sp_ , at=[at(), at(-36.4)], why='holds four cans down')
# ================================================================ 6. laminated bus bars, insulator, terminals
Zn, Zi, Zp, Zt = 43.6, 44.8, 45.1, 46.3
hole = lambda c, H_: c - sum((circle(1.65, x, y) for x, y in H_), CrossSection())
neg = poly([(-3, 158.4), (8.6, 158.4), (9.5, 159.3), (9.5, 165.2), (8.6, 166.1), (3, 166.1), (3, 223.4), (14, 223.4), (18.2, 227.6), (18.2, 235.6), (5.2, 235.6), (5.2, 229), (-3, 229)]) - circle(1.95, 17.4, 236.); pos = poly([(-9.5, 159.3), (-8.6, 158.4), (3, 158.4), (3, 238), (-3.6, 238), (-3.6, 231), (-3, 230.4), (-3, 166.1), (-8.6, 166.1), (-9.5, 165.2)])
S.add('bus bar minus', 'copper_bare', ext(hole(neg, [(6.2, 162), (8.6, 232), (15., 232)]), Zn, Zi, .2), why='lower bar of the laminated pair'); S.add('bus bar plus', 'copper_bare', ext(hole(pos, [(-6.2, 162), (-.3, 234)]), Zp, Zt, .2))
S.add('bus bar insulator', 'kapton', ext(poly([(-3.7, 157.9), (3.8, 157.9), (3.4, 166.9), (3.4, 229.8), (-3.4, 229.8), (-3.4, 166.9), (-3.7, 166.5)]), Zi, Zp), why='film between the bars')
S.add('bus bar sleeve', 'heatshrink', ext(rect(-3.85, 3.85, Zn - .4, Zt + .4, .5) - rect(-3.42, 3.42, Zn - .01, Zt + .01, .1), 0, 9.).rotate((90, 0, 0)).translate((0, 9., 0)), at=[at(y=172.6), at(y=209.)], why='insulates and holds the pair together')
S.add('bus sleeve print', 'silk', text('BUS', 1.9, .03, Zt + .4), at=[at(-.6, 177.1), at(-.6, 213.5)]); S.add('bus bar plus mark', 'silk', text('+', 3.4, .04, Zt).translate((-.6, 226, 0)) + text('48 V', 1.9, .04, Zt).rotate((0, 0, 90)).translate((0, 195, 0)))
S.add('bus terminal post', 'brass', cyl(2.9, 0, Zn - TOP, .2) - cyl(1.52, 1.5, 20, n=20), at=[at(6.2, 162, TOP)]); S.add('bus terminal post, tall', 'brass', cyl(2.9, 0, Zp - TOP, .2) - cyl(1.52, 1.5, 20, n=20), at=[at(-6.2, 162, TOP)])
BS = [(-6.2, 162, Zt), (6.2, 162, Zi), (8.6, 232, Zi), (15., 232, Zi), (-.3, 234, Zt), (-.3, 246, Zp + .8), (11.8, 247.4, 43.6 + .8)]
S.add('bus screw M3', 'steel_plain', screw(3., 5., 'hex'), at=[at(x, y, z + 1.16, rz=rng.uniform(0, 60)) for x, y, z in BS]); S.add('bus washer M3', 'stainless', washer(3., 6., .5), at=[at(x, y, z) for x, y, z in BS]); S.add('bus spring washer M3', 'spring_steel', spring_washer(3.) ^ box(-9, 9, -9, 9, 0, .66), at=[at(x, y, z + .5, rz=rng.uniform(0, 360)) for x, y, z in BS])
S.add('torque mark on bus screw', 'paint_mark', box(1., 4.4, -.45, .45, -.02, .05, .2) + box(.4, 2.2, -.45, .45, 1.95, 2.02, .2), at=[at(x, y, z + 1.16 - 1.13 + .0, rz=rng.uniform(20, 340)) for x, y, z in BS][:0] or [at(x, y, z, rz=rng.uniform(20, 340)) @ at(z=.03) for x, y, z in BS[2:4]])
# ================================================================ 7. blade fuse in its holder, current shunt
fh = box(-10.2, 3.4, 230.2, 250.2, FL, 45.1, .8, .25) - box(-20, -4.4, 227, 253, 44.4, 60) - join([cyl(1.52, 38, 50, x=-.3, y=y, n=20) for y in (234, 246)]) - box(-4.2, 4, 239.2, 240.8, 42, 60) - join([box(-11, -3.6, y - 2.9, y + 2.9, 40.9, 43.1) for y in (232.95, 247.05)]) - box(-30, -9.4, 235.6, 244.4, 40.6, 43.4)
fl_ = text('FUSE  48 V', 1.7, .05, 44.38); S.add('fuse holder print', 'silk', fl_.rotate((0, 0, 90)).translate((-7.2, 240, 0))); fh -= text('F', .1, .01, 60).rotate((0, 0, 90)).translate((-7.2, 240, 0)); S.add('fuse holder', 'plastic_black', fh - join([cyl(2.62, 44.98, 60, x=-.3, y=y) for y in (234, 246)]), why='takes one blade fuse, feeds the plus bar')
Fz = 42.; fb = box(-20.6, -10.3, 230.45, 249.55, Fz - 2.5, Fz + 2.5, .8, .35) - box(-19.6, -12.4, 233.4, 246.6, Fz + 1.6, Fz + 3, .5) ; S.add('blade fuse number', 'silk', text('40', 4.4, .06, Fz + 1.6).rotate((0, 0, 90)).translate((-16., 240, 0))); fb += join([box(-11.9, -10.7, y - 1.1, y + 1.1, Fz + 2.4, Fz + 2.75, .3, .1) for y in (232.95, 247.05)]) + box(-20.9, -20.4, 236, 244, Fz - 1.6, Fz + 1.6, .1); fb -= join([box(-11.62, -10.98, y - .75, y + .75, Fz + 1., 60, .1) for y in (232.95, 247.05)]); S.add('fuse test point', 'tinned', box(-.3, .3, -.72, .72, Fz + .2, Fz + 1.9), at=[at(-11.3, y) for y in (232.95, 247.05)]); S.add('blade fuse body', 'wire_orange', fb, why='40 A, protects the leg wiring')
S.add('fuse blade', 'tinned', box(-10.6, -4.2, -2.6, 2.6, Fz - .33, Fz + .33, .4, .15), at=[at(y=232.95), at(y=247.05)]); S.add('fuse holder clip', 'spring_steel', box(-9.2, -4.3, -2.7, 2.7, -.28, .28, .3, .08), at=[at(y=y, z=Fz + s*.62) for y in (232.95, 247.05) for s in (-1, 1)])
S.add('fuse holder insert', 'brass', ring(1.52, 2.6, 39.5, 45.12, .1) + ring(2.5, 3., 41, 42) if False else ring(1.53, 2.6, 45.0, 45.1, .02), at=[at(-.3, y) for y in (234, 246)])
SF = (-14.8, 256.4); S.add('spare fuse', 'wire_orange', box(-4.6, 4.6, -1.0, 4.4, .75, 4.35, .5, .3) - box(-3.4, 3.4, .3, 3.2, 3.9, 9, .4), at=[at(*SF, FL + .35)], why='spare in a clip, one size for the whole leg'); S.add('spare fuse blade', 'tinned', box(-1.05, 1.05, -4.7, -.6, 2.15, 2.8, .3, .1), at=[at(SF[0] + q, SF[1], FL + .35) for q in (-3., 3.)])
S.add('spare fuse number', 'silk', text('40', 2.4, .05, 3.9).translate((0, 1.75, 0)), at=[at(*SF, FL + .35)]); S.add('spare fuse clip', 'plastic_black', box(-5.2, 5.2, -4.9, 4.6, 0, .75, .5, .1) + box(-5.2, -4.62, -.6, 3.6, .5, 4.9, .1, .1) + box(4.62, 5.2, -.6, 3.6, .5, 4.9, .1, .1), at=[at(*SF, FL + .0)])
S.add('shunt base', 'plastic_black', box(5.4, 18.4, 228.6, 250.2, FL + 2.3, 39.6, .8, .25) + box(6.4, 17.4, 229.8, 249., FL, FL + 2.4, .8) - text('K04-221', 1.6, 1, 60) if False else box(5.4, 18.4, 229.3, 250.2, FL, 39.6, .8, .25))
blk = box(5.8, 18., 0, 7.2, 39.6, 43.6, .4, .3); S.add('current shunt block, lower', 'brass', blk.translate((0, 229.6, 0)) - join([cyl(1.52, 38, 50, x=x, y=232, n=20) for x in (8.6, 15.)]) - cyl(.82, 41, 50, x=17., y=235.8, n=14), why='measures the current of the whole leg')
S.add('current shunt block, upper', 'brass', blk.translate((0, 242.8, 0)) - cyl(1.52, 38, 50, x=11.8, y=247.4, n=20) - cyl(.82, 41, 50, x=17., y=243.8, n=14))
for i, z in enumerate((40.3, 41.35, 42.4)): S.add(f'shunt resistance strip {i + 1}', 'ti', ext(rect(6.6, 17.2, 236.7, 242.9, 0) - rect(16.4 - .5*i, 18, 239.2, 239.9, .2) - rect(6, 7.1 + .4*i, 240., 240.5, .1), z, z + .6))
S.add('shunt sense screw M1.6', 'steel_plain', screw(1.6, 2., 'button'), at=[at(17., y, 43.6 + .45, rz=q) for y, q in ((235.8, 11), (243.8, 40))]); S.add('shunt sense eyelet', 'tinned', lug(1.75, 3., 2.6, .45, .4), at=[at(17., y, 43.6, rz=-68) for y in (235.8, 243.8)])
for i, (y, c) in enumerate(((235.8, 'wire_white'), (243.8, 'wire_blue'))): S.add(f'shunt sense wire {i + 1}', c, sweep(spline([(18.2, y + .5, 44.45), (19.3, y + .95, 44.3), (19.75, y + 2.6, 42.6 - i)] + [(19.45 + .45*cos(q*70 + 180*i), q, 40.2 - (q - 246)*.13 + .45*sin(q*70 + 180*i)) for q in np.arange(247.8, 259.5, 1.3)] + [(19.2 + .5*i, 261.5, 36.6 - .4), (18.6 + 1.*i, 264.0 - 3.5*0, 35.4)], 5), .42, 8), why='carries the shunt voltage to the communications board' if i == 0 else '')
S.add('shunt print', 'silk', text('0.5 mΩ', 1.5, .03, 43.6).translate((8.8, 243.9, 0)))
# ================================================================ 8. bus jumpers from the slot, lugs, flat cable
lr = lug(3.2, 6.6, 7.6, 1.5); LUG = [at(-.3, 246, Zp, rz=J(1)), at(11.8, 247.4, 43.6, rz=-22)]; S.add('ring lug M3', 'tinned', lr, at=LUG, why='crimped on the bus jumper')
def jump(T, x): e = (T@np.array([0, 7.4, 1.95, 1]))[:3]; f = (T@np.array([0, 9.6, 2.0, 1]))[:3]; b = (T@np.array([0, 4.8, 1.95, 1]))[:3]; return np.vstack([[b], spline([e, f, (x + (f[0] - x)*.45, 258.7, f[2] - 1.2), (x + (f[0] - x)*.08, 258.0, 40.2), (x, 256.2, 35.2), (x, 256, 28.)], 9)])
for nme, T, x, c in (('plus', LUG[0], -4.5, 'wire_red'), ('minus', LUG[1], 4.5, 'wire_black')): p = jump(T, x); S.add(f'bus jumper {nme}', c, sweep(p, np.r_[1.2, np.full(len(p) - 1, 1.5)], 14)); S.add(f'lug sleeve {nme}', 'heatshrink', sweep([(0, 5.2, 1.95), (0, 7.7, 1.95), (0, 8., 1.95), (0, 9.4, 1.98)], [2.25, 2.25, 1.85, 1.8], 18) - sweep([(0, 5., 1.95), (0, 9.8, 1.98)], 1.5, 14) - lr, at=[T])
fc = spline([(0, 256, 28), (0, 256, 34), (0, 256.4, 37.6), (0, 258.6, 40.0), (0, 261, 39.7), (0, 263.6, 39.3)], 7) + (0., 0, 0); S.add('flat cable between the bays', 'plastic_white', sweep(fc, 1, flat=(.22, 5.5)), why='signals to the knee drive'); S.add('flat cable stiffener', 'kapton', sweep(fc[-9:] + (0, 0, .2), 1, flat=(.16, 5.5)))
S.add('flat cable connector', 'plastic_white', box(-3.35, 3.4, 262.3, 266., TOP, TOP + 2.1, .2, .1) - box(-2.85, 2.85, 260, 264.6, TOP + .9, TOP + 1.65) - box(-4, 4, 264.75, 267, TOP + 1.48, TOP + 3)); S.add('flat cable latch', 'plastic_black', box(-3.3, 3.35, 264.8, 266.05, TOP + 1.5, TOP + 2.5, .3, .2)); keep('n', 0, 264.6, 7.4, 5.4)
# ================================================================ 9. communications board: two M8 connectors with caps, coin cell, processor
MX = [1.3, 10.3]; mb = box(-4.3, 4.3, 283.8 + 2.6, 292.6, 0, 9.6, .5, .25) + cyl(3.95, 0, 5.4, .4).rotate((-90, 0, 0)).translate((0, 292.2, 5.)) - cyl(.74, 7., 12, x=2.7, y=290.6, n=14); S.add('M8 connector body', 'stainless', mb, at=[at(x, 0, TOP) for x in MX], why='sockets for the leg bus and for service')
capk = turn([(0, 292.75), (4.35, 292.75), (4.55, 293.), (4.55, 299.3), (4.05, 299.85), (0, 299.85)], 40); capk -= join([box(4.35, 5, -.18, .18, 293.2, 299.2).rotate((0, 0, a)) for a in range(0, 360, 12)]); capk -= cyl(4., 290, 297.65); S.add('M8 dust cap, knurled', 'al_black', capk.rotate((-90, 0, 0)), at=[at(x, 0, TOP + 5.)@at(ry=J(8)) for x in MX])
S.add('M8 cap lanyard', 'rubber', sweep(spline([(-.6, 296.2, 4.45), (.6, 295., 5.5), (2.9, 293.6, 5.7), (3.4, 292.2, 5.2), (3., 291.2, 5.0)], 8), .5, 8) , at=[at(x, 0, TOP + 5.) for x in MX]); S.add('M8 cap lanyard eye', 'rubber', ring(.7, 1.6, 0, .8, .1), at=[at(x + 2.7, 290.6, TOP + 9.6) for x in MX]); S.add('lanyard screw M1.4', 'stainless', screw(1.4, 1.8, 'button'), at=[at(x + 2.7, 290.6, TOP + 10.4) for x in MX])
S.add('M8 port names', 'plastic_black', text('SERVICE', 1.3, .03, TOP + 9.6).translate((MX[0] - .1, 287.8, 0)) + text('LEG BUS', 1.3, .03, TOP + 9.6).translate((MX[1] - .1, 287.8, 0)))
S.add('M8 connector solder tail', 'tinned', box(-.3, .3, 284.6, 286.6, 0, .35, .05, .04), at=[at(x + q, 0, TOP) for x in MX for q in (-3, -1, 1, 3)])
for x in MX: keep('n', x, 288.4, 8.8, 8.2)
S.add('clock cell', 'stainless', turn([(0, 0), (5.2, 0), (5.35, .5), (6.2, .55), (6.25, .8), (6.25, 1.9), (6.05, 2.1), (0, 2.1)], 48) - text('+ 3V', 2.2, 1, 2.), at=[at(4.5, 272.95, TOP + .4, rz=25)]); S.add('clock cell holder', 'plastic_black', (cyl(6.8, 0, 2., .15) - cyl(6.3, .4, 3) - box(-9, 9, -2.2, 2.2, .8, 3)), at=[at(4.5, 272.95, TOP, rz=45)]); S.add('clock cell spring', 'gold', box(-6.8, 1., -1.1, 1.1, 2.5, 2.7, .3, .05) + box(-6.8, -6.5, -1.1, 1.1, .8, 2.7), at=[at(4.5, 272.95, TOP, rz=45)]); keep('n', 4.5, 272.95, 14., 14.)
sj = box(-3.6, 3.6, 0, 5.4, 0, 4.4, .25, .15) - join([box(q - .55, q + .55, -1, 2, 1.4, 3.) for q in (-2.25, -.75, .75, 2.25)]); S.add('signal connector on communications board', 'plastic_white', sj, at=[at(12.4, 262.3, TOP)]); keep('n', 12.4, 265.2, 7.8, 6.2)
# ================================================================ 10. inertial sensor on rubber
fl = ext(rect(-21.1, -4.1, 262.4, 283.6, 2.) - sum((circle(1.7, x, y) for x, y in IM), CrossSection()), 38.6, 40.1, .15); cs = box(-20., -5.2, 267., 279., 40.0, 49.6, 1.2, .35)
AX = ext(poly([(0, -.16), (3.2, -.16), (3.2, -.55), (4.3, 0), (3.2, .55), (3.2, .16), (0, .16)]), 0, 1); ax = AX.translate((-18.2, 268.6, 49.5)) + AX.rotate((0, 0, 90)).translate((-18.2, 268.6, 49.5)) + (cyl(.75, 49.5, 51, x=-18.2, y=268.6) - cyl(.5, 40, 60, x=-18.2, y=268.6)) + text('X', 1.4, 1, 49.5).translate((-12.9, 268.7, 0)) + text('Y', 1.4, 1, 49.5).translate((-18.1, 274.4, 0))
S.add('inertial sensor case', 'al_black', fl + cs - ax - text('IMU', 2.7, 1, 49.5).translate((-10.6, 276.2, 0)) - text('K04-240', 1.45, 1, 49.5).translate((-10.6, 273.3, 0)), why='tells the leg which way is down'); it_ = text('IMU', 2.7, 1, 49.5).translate((-10.6, 276.2, 0)) + text('K04-240', 1.45, 1, 49.5).translate((-10.6, 273.3, 0)); S.add('inertial sensor mark fill', 'silk', (ax + it_) ^ box(-30, 0, 260, 290, 49.4, 49.56))
S.add('sensor rubber mount', 'rubber', turn([(1.3, 34), (2.4, 34), (2.4, 38.), (2.2, 38.55), (1.65, 38.6), (1.65, 40.1), (2.2, 40.15), (2.4, 40.6), (2.3, 41.2), (1.3, 41.2)], 28), at=[at(x, y) for x, y in IM], why='keeps gear noise out of the sensor'); S.add('sensor mount screw M2.5', 'stainless', screw(2.5, 8.6), at=[at(x, y, 41.65 + .65*(x > -10 and y > 270), rz=rng.uniform(0, 60)) for x, y in IM]); S.add('sensor mount washer', 'stainless', washer(2.5, 4.8, .45), at=[at(x, y, 41.2) for x, y in IM])
S.add('sensor cable', 'braid', sweep(spline([(-5.15, 273.6, 43.2), (-3.6, 273.6, 43.4), (-2.6, 276.4, 42.6), (-1.9, 279.2, 41.2), (.2, 280.6, 40.6), (2.6, 280.7, 39.2)], 9), .8, 10)); S.add('sensor cable gland', 'rubber', (cyl(1.6, 0, 1.45, .2) - cyl(.8, -1, 3)).rotate((0, 90, 0)), at=[at(-5.2, 273.6, 43.2)]); S.add('sensor cable plug', 'plastic_white', box(2.2, 5.2, 279.8, 281.8, TOP, TOP + 2.2, .2, .15) - cyl(.82, 0, 1, n=12).rotate((0, 90, 0)).translate((1.9, 280.7, 39.2))); keep('n', 3.4, 280.7, 3.8, 2.8)
cm = np.random.default_rng(7).random((9, 9)) < .5; cm[0, :] = cm[:, 0] = True; cm[-1, ::2] = True; cm[::2, -1] = True; cm[-1, 1::2] = False; cm[1::2, -1] = False; u = .36
S.add('code label', 'label', box(-1.95, 1.95, -1.95, 1.95, 0, .05, .3), at=[at(-7.8, 269.4, 49.6, rz=1.5)]); S.add('code label print', 'plastic_black', join([box(-1.62 + u*i - .001, -1.62 + u*(i + 1) + .001, -1.62 + u*j - .001, -1.62 + u*(j + 1) + .001, .049, .07) for i in range(9) for j in range(9) if cm[i, j]]), at=[at(-7.8, 269.4, 49.6, rz=1.5)], why='serial number, readable by machine')
S.add('inspection dot', 'paint_mark', turn([(0, 0), (.75, 0), (.6, .06), (0, .09)], 18), at=[at(-1.9, 131.9, TOP + 1.42), at(-6.8, 278.2, 49.6)], why='passed the bench test')
# ================================================================ 11. ground stud with its lug and bond wire
G0 = (-9., 292.5); g = FL + .6; S.add('ground stud M4', 'brass', thread(4., 29.5 + 3, 48.) + cyl(1.6, 32.4, 33.5, n=16), at=[at(*G0)], why='earth point of the thigh'); st_ = [('ground lug', 'tinned', lug(4.2, 8., 8., 1.1), g + .7), ('ground washer', 'stainless', washer(4., 9., .7), g), ('ground nut M4', 'brass', nut(4.), g + 3.0)]
S.add('ground washer', 'stainless', washer(4., 9., .7), at=[at(*G0, g), at(*G0, g + 1.5)]); GL = at(*G0, g + .7, rz=141); S.add('ground lug', 'tinned', lug(4.2, 8., 8., 1.1), at=[GL]); S.add('ground spring washer', 'spring_steel', spring_washer(4.), at=[at(*G0, g + 2.42)]); S.add('ground nut M4', 'brass', nut(4.), at=[at(*G0, g + 3.5, rz=14), at(*G0, g + 6.72, rz=41)])
G2 = at(-6.3, 281.4, 41.65, rz=82); S.add('bond lug M2.5', 'tinned', lug(2.7, 5.2, 6.4, .9, .65), at=[G2]); e1, f1, e2, f2 = [(T@np.array([0, q, 1.5 if T is GL else 1.3, 1]))[:3] for T, q in ((GL, 5.6), (GL, 8.4), (G2, 4.2), (G2, 6.8))]
S.add('bond wire of the sensor', 'wire_yellow', sweep(spline([e1, f1, (-17.0, 285.4, 38.6), (-17.2, 285.1, 41.2), (-15.6, 283.4, 43.1), f2, e2], 8), [.85]*49, 12) if False else sweep(spline([e1, f1, (-17.0, 285.4, 38.6), (-17.2, 285.1, 41.2), (-15.6, 283.4, 43.1), f2, e2], 8), .85, 12), why='grounds the sensor case, which stands on rubber')
print('objects before boards', len(S.P), time.time() - S.t0)
# ================================================================ 12. internal loom from drive to communications board
VH = (11.4, 161.9); S.add('internal loom header', 'plastic_white', box(-2.1, 2.1, -4.2, 4.2, 0, 4.4, .25, .15) , at=[at(*VH, TOP)]); keep('d', *VH, 4.6, 8.8); S.add('internal loom plug', 'plastic_black', box(-1.7, 1.7, -3.8, 3.8, 4.4, 8.2, .25, .15) - box(-3, 3, -.6, .6, 7.4, 9), at=[at(*VH, TOP)])
W = ['wire_yellow', 'wire_white', 'wire_blue', 'wire_black']; off = [(0, 0), (1.12, .1), (.35, 1.05), (1.4, 1.15)]
ctr = spline([(8.2, 168.0, 50.4), (5.2, 171.5, 51.0), (4.1, 178, 48.75), (3.9, 190, 48.5), (4.1, 202, 48.6), (3.9, 214, 48.5), (4.3, 224, 48.2), (4.75, 233, 47.5), (4.7, 242, 47.6), (5.6, 249.5, 49.4), (8.6, 255.2, 50.4)], 9); tg = np.gradient(ctr, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; n1 = np.cross(tg, (0, 0, 1.)); n1 /= np.linalg.norm(n1, axis=1)[:, None]; n2 = np.cross(n1, tg); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ctr, axis=0), axis=1))]
WW = [ctr + .765*(np.cos(ph)[:, None]*n1 + np.sin(ph)[:, None]*n2) for ph in (al/19.*2*PI + i*PI/2 + 2.2 for i in range(4))]; r0 = np.argsort(np.argsort([w[0, 1] - .4*w[0, 0] for w in WW])); r1 = np.argsort(np.argsort([w[-1, 0] - w[-1, 1]*.4 for w in WW]))
for i, c in enumerate(W):
    q = -2.4 + 1.6*r0[i]; w_ = WW[i]; xe = 12.4 - 2.25 + 1.5*r1[i]
    h0 = spline([(VH[0], VH[1] + q, TOP + 7.8), (VH[0], VH[1] + q, TOP + 9.6), (VH[0] - .5, VH[1] + q*.8 + 1.2, TOP + 11.6 + .3*i % .7), w_[0], w_[2]], 6)[:-7]; h1 = spline([w_[-3], w_[-1], (xe - .6, 259.4, 49.4 + .3*(i % 2)), (xe, 261.25, 45.4), (xe, 261.5, TOP + 2.7), (xe, 263.9, TOP + 2.2)], 6)[6:]
    S.add(f'internal loom wire {i + 1}', c, sweep(np.vstack([h0, w_[:-1], h1]), .52, 8), why='bus and enable lines between the two boards' if i == 0 else '')
S.add('loom tie', 'tie', tie(2.6, 2.6, 1.9, .5, 1.6), at=[at(x, y, z, rz=J(4), ry=J(10)) for x, y, z in ctr[[int(np.argmin(abs(ctr[:, 1] - yy))) for yy in (181.9, 208.1, 239.5)]]])
# ================================================================ 13. passives by hand-like placing: rows and clusters where there is room
def solids(l, w, h, e): return box(-l/2 + e, l/2 - e, -w/2, w/2, .03, h, 0, .03), box(-l/2, -l/2 + e, -w/2 - .01, w/2 + .01, .01, h + .02, .04, .03), ext([(0, 0), (.42, 0), (.1, h*.35), (0, h*.7)], -w/2, w/2).rotate((90, 0, 0)).rotate((0, 0, 180)).translate((-l/2, 0, 0))
def place(b, out, n, sizes, step=.55, tries=9000):
    done = 0; x0, y0, x1, y1 = out.bounds(); rows = list(np.arange(y0 + 1.2, y1 - 1, 1.3)); rng.shuffle(rows)
    for y in rows:
        x = x0 + 1.2 + rng.uniform(0, 1)
        while x < x1 - 1 and done < n:
            k = sizes[int(rng.integers(len(sizes)))]; l, w = dict(c4=(1., .5), r4=(1., .5), c6=(1.6, .8), r6=(1.6, .8))[k]; rot = 90 if rng.random() < .3 and k[1] == '4' else 0; W_, D_ = (l + .9, w + .45) if rot == 0 else (w + .45, l + .9); r_ = (x - W_/2, x + W_/2, y - D_/2, y + D_/2)
            ok = all(r_[1] < a or r_[0] > b_ or r_[3] < c or r_[2] > d for a, b_, c, d in KEEP[b]) and (rect(r_[0], r_[1], r_[2], r_[3]) - out).area() < 1e-6
            if ok: PL[k].append(at(x, y, TOP, rz=rot + J(1.) + (180 if rng.random() < .5 else 0))); KEEP[b].append(r_); done += 1; x += W_*1.02 + (rng.random() < .14)*1.6
            else: x += .5
    return done
for x, y, w, d in ((-6., 104.4, 3., 2.), (0, 115.9, 19, 1.9), (-11.6, 135.4, 2.6, 1.6), (-6.2, 157.6, 6., 1.9), (6.2, 157.6, 6., 1.9), (3., 136., 15., 1.6)): keep('d', x, y, w, d)
keep('n', 20.1, 278, 1.6, 9.); keep('n', 7.8, 263.6, 2.2, 1.4)
C1 = [(x, 118.7) for x in np.arange(-9.9, 10, 3.3)]
for x, y in C1: keep('d', x, y, 3., 4.); PL['c12'].append(at(x + J(.05), y, TOP, rz=90 + J(1)))
TP = [(-6.2, 97.4), (-6.2, 100.2), (12., 104.4), (14.6, 104.4), (-19.6, 124.2 + 2.9), (11.9, 136.2), (13.9, 136.2)]
for x, y in TP: keep('d', x, y, 1.7, 1.7)
S.add('test point', 'gold', cyl(.62, -.01, .05, n=20), at=[at(x, y, TOP) for x, y in TP], why='for the probes of the test bench')
nd = place('d', db.offset(-.5), 170, ['c4', 'r4', 'c6', 'r6', 'c4']); nn = place('n', nb.offset(-.5), 60, ['c4', 'r4', 'c6', 'r6', 'r4'])
for k, nme, dim, m in (('c4', 'capacitor 0402', (1., .5, .5, .24), 'ceramic'), ('r4', 'resistor 0402', (1., .5, .35, .2), 'chip'), ('c6', 'capacitor 0603', (1.6, .8, .8, .34), 'ceramic'), ('r6', 'resistor 0603', (1.6, .8, .45, .28), 'chip'), ('c12', 'capacitor 1210', (3.2, 2.5, 1.9, .5), 'ceramic')):
    if not PL[k]: continue
    a, b, c = solids(*dim); a = a - text('103', .5, 1, dim[2] - .03) if k == 'r6' else a; T = PL.pop(k); E = [t@at(rz=q) for t in T for q in (0, 180)]; S.add(nme, m, a, at=T); S.add(nme + ' end', 'tinned', b, at=E); S.add(nme + ' solder', 'solder', c, at=E)
S.add('chip leg, fine', 'tinned', leg(1., .55, .22), at=PL.pop('leg fine')); S.add('chip leg, wide', 'tinned', leg(1.05, .6, .4), at=PL.pop('leg wide'))
# ---- vias, test points, silkscreen
V = []
for b, out in (('d', db.offset(-.6)), ('n', nb.offset(-.6))):
    x0, y0, x1, y1 = out.bounds(); c = 0
    for _ in range(4000):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if c >= (110 if b == 'd' else 60): break
        if (circle(.4, x, y, 8) - out).area() < 1e-6 and all(x + .4 < a or x - .4 > b_ or y + .4 < c_ or y - .4 > d for a, b_, c_, d in KEEP[b]): V.append(at(x, y, TOP)); KEEP[b].append((x - .4, x + .4, y - .4, y + .4)); c += 1
S.add('via', 'gold', ring(.14, .32, -.01, .03, n=12), at=V)
sd = text('J1', 1.3, .03).translate((-20.0 + 14, 104.0, 0)) + text('48V+', 1.6, .03).translate((-6.2, 157.9, 0)) + text('48V-', 1.6, .03).translate((6.2, 157.9, 0)) + text('PH A  PH B  PH C', 1.1, .03).translate((0, 116.05, 0)) + text('U1', 1.1, .03).translate((-11.6, 135.4, 0)) + text('K04-211 REV B', 1.05, .03).translate((3., 136.25, 0)); S.add('silkscreen, drive board', 'silk', sd.translate((0, 0, TOP)))
sc = join([text(t, 1.7, .03).translate((x, y, TOP)) for t, x, y in (('-', 1.6, 172.6), ('+', 1.6, 178.6), ('C1', -4.3, 182), ('C2', 4.3, 182), ('C3', -4.3, 195), ('C4', 4.3, 195), ('C5', -4.3, 208), ('C6', 4.3, 208))]); S.add('silkscreen, capacitor board', 'silk', sc)
S.add('silkscreen, communications board', 'silk', (text('K04-231', 1.2, .03).rotate((0, 0, 90)).translate((20.0, 278, 0)) + text('J4', 1., .03).translate((9.0 - 1.2, 263.6, 0))).translate((0, 0, TOP)))
S.save()
