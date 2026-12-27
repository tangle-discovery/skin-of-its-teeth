"""bench: what stands with the actuator on the photographer's bench.  Three outputs: fixture, stand (actuator frame) and props (own frame, bench top z = 0).
Names start with the thing they belong to ('thigh ring ...', 'shank ...', 'caliper ...'): the picture-maker can move or leave out one thing by its prefix."""
from kit import *; import layout as L
RNG = np.random.default_rng(404); Rd, Mi = mf.JoinType.Round, mf.JoinType.Miter
soft = lambda c, r: c.offset(r, Rd, 2., 48).offset(-2*r, Rd, 2., 48).offset(r, Rd, 2., 48)                 # milled look: radius r in every corner of a profile, inside and outside
def shoulder_screw(D, l, d, lt, R, k, af, fl=None, kn=(.55, .07)):
    """ISO 7379 style: under-head plane z 0, shoulder D x l below, undercut, true thread d x lt; head R, k high with knurled rim, hex socket"""
    p = PITCH[d]; fl = k*.42 if fl is None else fl; g = kn[1]*1.8
    h = turn([(0, 0), (R*.93, 0), (R, .12), (R, k - .13*R), (R - .13*R, k), (0, k)], 72) - join([cyl(g, .15*k, k*.8, x=(R + g - kn[1])*cos(a), y=(R + g - kn[1])*sin(a), n=6) for a in np.arange(0, 359.9, 360/round(2*PI*R/kn[0]))])
    h = h - cyl(af/math.sqrt(3), fl, k + 1, n=6) - turn([(0, k - .58*af), (af*.63, k + .02), (0, k + .02)], 24) - turn([(0, fl - .3*af), (.5*af, fl + .001), (0, fl + .001)], 24)
    s = turn([(0, .01), (D/2, .01), (D/2, -.15), (D/2 - .07, -.25), (D/2 - .07, -.5), (D/2, -.6), (D/2, -l + .2), (D/2 - .2, -l), (0, -l)], 48)
    return h + s + cyl(d/2 - .68*p, -l - 1.2*p, -l + .01, n=24) + thread(d, -l - lt, -l - .9*p, p)
def stripe(R, k, Rw, tw, reach, w):
    """hand-drawn torque paint: over the head, down its side, over the washer, on to the part (z 0 = part face, head from tw up)"""
    z = tw + k; return sweep(bend([(R*.60, 0, z + .03), (R - .13*R, .05, z + .03), (R + .03, .05, z - .13*R), (R + .03, 0, tw + .03), (Rw + .03, -.05, tw + .03), (Rw + .03, -.05, .03), (Rw + reach, .1, .03)], .12, .1), 1, flat=(w, .09))
def grub(d, l): af = {3.: 1.5, 4.: 2.}[d]; return thread(d, -l, 0) - cyl(af/math.sqrt(3), -.55*l, 1, n=6)
# ------------------------------------------------------------------------------------------------ fixture
def fixture():
    S = Sub('fixture'); T = L.THIGH_BOLTS; R0, R1 = L.THIGH['collar_r']; Z0, Z1 = L.THIGH['collar_z']; zb = T['z']; A = T['angles']; SF = R1 - .5
    # thigh ring: one piece, clevis on top (+y), a flat with two tapped holes at 0 and 180 degrees
    o = circle(R1, n=200) + rect(5.6, 14.4, 30, 67) + rect(-14.4, -5.6, 30, 67) + rect(-49.4, 49.4, -6.6, 6.6)
    o = o.offset(2.4, Rd, 2., 64).offset(-2.4, Rd, 2., 64); o = o.offset(-1., Rd, 2., 64).offset(1., Rd, 2., 64)
    q = ext(o, Z0, Z1, .25) - turn([(0, Z0 - 1), (R0 + .5, Z0 - 1), (R0 + .5, Z0), (R0, Z0 + .5), (R0, Z1 - .5), (R0 + .5, Z1), (R0 + .5, Z1 + 1), (0, Z1 + 1)], 200)
    up = lambda m, a, r=0.: m.rotate((0, 90, 0)).rotate((0, 0, a)).translate((r*cos(a), r*sin(a), zb))
    hole = cyl(2.01, 38, 50, n=48) + turn([(0, SF), (4.15, SF), (4.15, 51), (0, 51)], 48) + turn([(0, SF - .25), (2.01, SF - .25), (2.26, SF + .001), (0, SF + .001)], 48)
    q = q - join([up(hole, a) for a in A])
    # lightening pockets milled between the screws, 1.8 deep, corner radius 2; none where flats and clevis stand
    pk = ext(rect(-4.4, 4.4, -4.6, 4.6, 2.), R1 - 1.8, 51); mid = [a + 12.857 for a in A]; free = [a for a in mid if min(abs((a - b + 180) % 360 - 180) for b in (0., 180., 77.143, 102.857)) > 5]
    q = q - join([up(pk, a) for a in free])
    # clevis: cross hole with a flanged bush in each cheek, 45 degree corners by the milling cutter
    he = (Z1 - Z0)/2
    q = q - (box(-30, 30, 60, 80, Z0 - 1, Z1 + 1) - cyl(he - .02, -31, 31, n=96).rotate((0, 90, 0)).translate((0, 60, zb))) - cyl(4.8, -20, 20, n=64).rotate((0, 90, 0)).translate((0, 60, zb))
    flat_holes = [(s, y) for s in (0, 180) for y in (-3.4, 3.4)]
    q = q - join([up(cyl(1.52, 42.5, 60, n=32) + turn([(0, 48.9), (1.52, 48.9), (2.02, 49.401), (2.02, 51), (0, 51)], 32), 0).translate((0, y, 0)).rotate((0, 0, s)) for s, y in flat_holes])
    face = lambda s, a, r, size, h=1: text(s, size, h, Z1 - .12).rotate((0, 0, a - 90)).translate((r*cos(a), r*sin(a), 0))
    gr = lambda h: join([face('K04-310', 128.5, 42.5, 1.9, h), face('0', 270, 42.9, 1.6, h)] + [box(R1 - (2.4 if i % 3 == 0 else 1.4), R1 - .3, -.09, .09, Z1 - .12, Z1 - .12 + h).rotate((0, 0, a)) for i, a in enumerate(range(210, 331, 5)) if a != 270]) + sector(41.6, 41.75, 205, 335, Z1 - .12, Z1 - .12 + h)
    q = q - gr(1.); S.add('thigh ring lettering', 'steel_black', gr(.1), why='engraved scale and part number, dark fill')
    S.add('thigh ring', 'al_clear', q, why='stands in for the thigh: carries the actuator by its 14 ears')
    sc = shoulder_screw(4., 7.9, 3., 2.9, 3.5, 3., 2.); tw = [float(x) for x in RNG.uniform(0, 360, 14)]; TB = [at(rz=a)@at(x=R1, z=zb, ry=90) for a in A]
    S.add('thigh shoulder screw 4 x M3', 'steel_black', sc, [t@at(rz=w) for t, w in zip(TB, tw)], why='shear and torque from ear to ring; shoulder 3 deep in the ear')
    S.add('thigh screw washer', 'stainless', ring(2.06, 3.95, 0, .5, .06, 48), [at(rz=a)@at(x=SF, z=zb, ry=90) for a in A], why='spreads the head on the spot face')
    for i in range(3):                                                                                       # three hands of paint, not one stamp
        m = stripe(3.5, 3., 3.95, .5, .75 + .35*i, 1.1 + .16*i); S.add(f'thigh screw paint {i + 1}', 'paint_mark', m, [at(rz=a)@at(x=SF, z=zb, ry=90)@at(rz=(0 if j % 2 else 180) + float(RNG.uniform(-16, 16))) for j, a in enumerate(A) if j % 3 == i], why='shows that the screw has not moved')
    FL = [at(rz=s)@at(x=49.0, y=y, z=zb, ry=90) for s, y in flat_holes]
    S.add('thigh ring set screw M3', 'steel_black', grub(3., 5.), [t@at(rz=float(RNG.uniform(0, 60))) for t in FL], why='closes the spare mounting thread')
    S.add('thigh ring thread insert M3', 'stainless', insert(3., 4.5), [t@at(z=.0) for t in FL], why='steel thread in the aluminium')
    # shank plate: disc on the flange, lever towards 180 degrees, one piece; 5 thick under the heads, 6.8 between them, 8 at the ribs of the lever
    B = L.OUT_BOLTS; z0 = B['face_z']; zt = z0 + 5; zp = zt + 1.8; ex = -84.; er = 11.5
    o = circle(33., n=160) + (circle(20., -14, 0) + circle(er, ex, 0)).hull(); o = o.offset(9., Rd, 2., 96).offset(-9., Rd, 2., 96)
    q = ext(o, z0, zt, .3) + (ext(o, z0, zp, .3) ^ box(-36.9, 40, -40, 40, 0, 99))
    rim = (o - o.offset(-2.6, Rd, 2., 64)) + circle(8.6, ex, 0); rim = rim ^ rect(-120, -30, -40, 40)
    web = [rect(-74, -30, -1.3, 1.3), poly([(-62., -1.2), (-62, 1.2), (-37, 15), (-37, 12)]), poly([(-62., 1.2), (-37, -12), (-37, -15), (-62, -1.2)])]
    ribs = soft((sum(web, rim) ^ o), .01); ribs = ribs.offset(1., Rd, 2., 48).offset(-1., Rd, 2., 48)
    lev = ext(o, z0, zt + 3., .3) ^ box(-120, -36.5, -40, 40, 0, 99); lev = lev - ext(o.offset(3., Mi, 2.) - ribs, zt, zt + 9) - ext(o.offset(-2.6 + .22, Rd, 2., 64) - ribs.offset(-.22, Rd, 2., 48) - circle(8.4, ex, 0), zt + 2.78, zt + 9)
    ramp = ext([(-46, 3.01), (-37.4, 1.8), (-30, 1.8), (-30, 9), (-46, 9)], -50, 50).rotate((90, 0, 0)).translate((0, 0, zt)); q = q + (lev - ramp)                      # ribs run out into the disc
    inner = o.offset(-2.6, Rd, 2., 64); cells = (inner - ribs.offset(.0, Rd) - circle(36.2, n=120)) ^ rect(-74, -30, -40, 40)
    cells = cells.offset(-1.4, Rd, 2., 48).offset(1.4, Rd, 2., 48)                                             # milled corners radius 1.4
    q = q - ext(cells.offset(-1.1, Rd, 2., 48), z0 - 1, zt + 4)                                                  # windows through the lever, a 1.1 land stays on the floor
    win = soft(poly([(r*cos(a), r*sin(a)) for r, a in [(19.6, x) for x in np.linspace(-8., 8., 12)] + [(29.4, x) for x in np.linspace(10., -10., 16)]]), 1.6)
    chw = lambda c, b=z0 - 1, w=.3: ext(c, b, zp + 1) + ext(c.offset(w, Rd, 2., 48), zp - w, zp + 2, w)            # cutter that leaves a broken edge
    q = q - join([chw(win).rotate((0, 0, a)) for a in (0, 72, 144, 216, 288)])
    q = q - turn([(0, z0 - 1), (15.4, z0 - 1), (15.4, z0), (15., z0 + .4), (15., zp - .4), (15.4, zp), (15.4, zp + 1), (0, zp + 1)], 96)
    XY = [(25*cos(a), 25*sin(a)) for a in B['angles']]; bh = cyl(3.01, z0 - 1, zt + 1, n=48) + cyl(5.05, zt - .5, zt + 1, n=48) + turn([(0, z0 - .01), (3.25, z0 - .01), (3.01, z0 + .23), (0, z0 + .23)], 48); q = q - join([bh.translate((x, y, 0)) for x, y in XY])
    q = q - join([chw((circle(5.1, *XY[i], 64) + circle(5.1, *XY[i + 1], 64)).hull(), zt, .25) for i in range(0, 10, 2)])
    q = q - cyl(6., z0 - 1, zt + 4, x=ex, n=64)
    zero = box(30.7, 34, -.2, .2, zp - .15, zp + 1); arc = lambda t_, h_, a, h, r=17.35: text(t_, h_, h, zp - .12).rotate((0, 0, -90)).translate((r, 0, 0)).rotate((0, 0, a))
    DM = np.array([[1, 0, 1, 0, 1, 0, 1, 0], [1, 1, 0, 1, 0, 0, 1, 1], [1, 0, 0, 1, 1, 0, 0, 0], [1, 1, 1, 0, 0, 1, 1, 1], [1, 0, 1, 1, 0, 1, 0, 0], [1, 0, 0, 1, 1, 0, 1, 1], [1, 1, 0, 0, 1, 1, 0, 0], [1]*8])   # looks like a matrix code, says nothing
    code = lambda h: join([box(.36*c - 1.44, .36*c - 1.075, 1.08 - .36*r, 1.445 - .36*r, zp - .12, zp - .12 + h) for r in range(8) for c in range(8) if DM[r, c]])
    way = lambda h: sector(17.2, 17.45, 199, 221, zp - .12, zp - .12 + h) + ext([(17.32*cos(226), 17.32*sin(226)), (18.05*cos(220.5), 18.05*sin(220.5)), (16.6*cos(220.5), 16.6*sin(220.5))], zp - .12, zp - .12 + h) + arc('+', 2., 193, h)
    gr = lambda h: join([box(33 - (2.6 if d % 30 == 0 else 1.7), 32.66, -.09, .09, zp - .12, zp - .12 + h).rotate((0, 0, d)) for d in range(-120, 121, 5) if d != 0] + [arc('K04-320', 2.3, 108, h), arc('No 04-0017', 1.75, 288, h), arc('M5  6 N.m', 1.75, 0, h), way(h), code(h).rotate((0, 0, -90)).translate((17.4, 0, 0)).rotate((0, 0, 58)), arc('3', 1.5, 151, h), sector(1.55, 1.7, 0, 359.9, zp - .12, zp - .12 + h).translate((17.35*cos(151), 17.35*sin(151), 0))]); q = q - gr(1.) - zero
    sb = 8.5/70; cb = math.sqrt(1 - sb*sb); M = np.array([[cb, 0, -sb, 0], [-sb, 0, -cb, 0], [0, 1., 0, 0]])                              # flank of the lever that faces the camera: x along it, y up, z outward
    fk = [gr(.1)]
    for t_, x_, h_, u_ in (('KNEE 04  TEST LEVER', 25., 2.5, 4.), ('84 mm', 51., 2., 2.7)):
        M[:, 3] = np.array([ex, 0, 0]) + er*M[:, 2] + x_*M[:, 0] + (0, 0, z0 + u_); q = q - text(t_, h_, 2., -.12).transform(M); fk.append(text(t_, h_, .1, -.12).transform(M))
    S.add('shank lettering', 'steel_black', join(fk), why='degree scale, name and part number, dark fill')
    S.add('shank plate', 'al_machined', q, why='stands in for the shank: takes the torque off the output flange')
    S.add('shank zero line', 'wire_red', box(30.8, 32.6, -.19, .19, zp - .15, zp - .02), why='zero mark of the output, filled with red paint')
    sc = shoulder_screw(*B['shoulder'], B['thread'], B['thread_len'], 4.5, 3.1, 4., .7, (.8, .16)); SA = [float(x) for x in RNG.uniform(0, 360, 10)]
    S.add('shank shoulder screw 6 x M5', 'steel_black', sc, [at(x, y, zt, rz=w) for (x, y), w in zip(XY, SA)], why='carries 140 N.m in shear by its shoulder; low head in a milled pocket')
    S.add('shank screw washer', 'stainless', ring(3.06, 4.95, 0, .5, .06, 56), [at(x, y, zt - .5) for x, y in XY], why='spreads the head on the spot face')
    # torque paint, one brush stroke 1 mm wide: over the rim of the head, then on over the plate; away from the partner screw, no two alike
    PA = [float(x) for x in RNG.uniform(-22, 78, 10)]; R, k = 4.5, 3.1
    for i, (r0, w, r1) in enumerate(((2.55, 1.0, 7.3), (2.9, 1.15, 6.7), (2.4, .92, 7.9), (3.1, 1.08, 6.9), (2.7, .97, 7.5))):
        m = sweep(bend([(r0, .1, k + .03), (R - .13*R, .04, k + .03), (R + .03, 0, k - .13*R), (R + .03, -.02, .25)], .12, .1), 1, flat=(w, .09)) + sweep(np.array([(5.42, 0, 1.83), (6.2, .06, 1.83), (r1, .16 - .07*i, 1.825)]), 1, flat=(w*.95, .09))
        S.add(f'shank screw paint {i + 1}', 'paint_mark', m, [at(*XY[j], zt, rz=B['angles'][j] + (PA[j] if j % 2 else -PA[j])) for j in (i, i + 5)], why='shows that the screw has not moved')
    # lever end: spherical bearing with its circlip, bolt, washers and nut
    zc = z0 + 4; S.add('shank eye bearing outer', 'steel_ground', turn([(4.6, zc - 2.6), (5.8, zc - 2.6), (6., zc - 2.4), (6., zc + 2.4), (5.8, zc + 2.6), (4.6, zc + 2.6)], 64).translate((ex, 0, 0)) - Manifold.sphere(5.3, 64).translate((ex, 0, zc)), why='spherical bearing, so that the test load pulls straight')
    S.add('shank eye bearing ball', 'bearing_steel', (Manifold.sphere(5.28, 64) ^ cyl(9, -3.6, 3.6)).translate((ex, 0, zc)) - cyl(3.02, 0, 90, x=ex), why='tilts 8 degrees')
    S.add('shank eye bolt M6', 'steel_plain', screw(6., 16., 'socket').rotate((0, 0, 17)).translate((ex, 0, zc + 4.6)), why='holds the eye of the test load')
    S.add('shank eye washer', 'stainless', washer(6., 12., 1.), [at(ex, 0, zc + 3.6), at(ex, 0, zc - 4.6)], why='keeps the ball free'); S.add('shank eye nut M6', 'steel_plain', nut(6.) , [at(ex, 0, zc - 9.4, rz=11)], why='locks the eye bolt')
    S.save()
# ------------------------------------------------------------------------------------------------ stand
def stand():
    """three ground jacking feet under the closed rim of the cover, clear of the saw sector (-117..-18) and of the cable window (25.7): 120 degrees apart, bench at z -9"""
    S = Sub('stand'); AN = (-8., 112., 232.); R = 34.6; hs = [float(x) for x in RNG.uniform(0, 360, 3)]; P = lambda z, spin=0: [at(rz=a)@at(x=R, z=z, rz=w*spin) for a, w in zip(AN, hs)]
    kn = lambda r, z0, z1, n, d=.16: join([cyl(d*1.5, z0, z1, x=(r + d*.75)*cos(a), y=(r + d*.75)*sin(a), n=5) for a in np.arange(n)*360/n])                           # straight knurl
    base = turn([(0, -8.6), (7.9, -8.6), (8.2, -8.3), (8.2, -5.9), (7.6, -5.3), (6.6, -5.1), (5.6, -4.9), (5.2, -4.9), (0, -4.9)], 96) - cyl(3.05, -7.9, 0, n=40) - turn([(0, -4.89), (3.4, -4.89), (3.05, -5.25), (0, -5.25)], 40) - kn(8.2, -8.1, -6.1, 88)
    base = base - join([cyl(.8, 5.2, 9, n=20).rotate((0, 90, 0)).rotate((0, 0, a)).translate((0, 0, -7.1)) for a in (45, 135, 225, 315)])
    S.add('jack foot body', 'steel_black', base, P(0, 1), why='carries a third of the weight each'); S.add('jack foot felt', 'foam', ring(2.6, 7.4, -9., -8.6, .1, 64), P(0), why='keeps the stone unscratched')
    S.add('jack foot tommy pin', 'steel_plain', cyl(.79, 5.4, 13.2, .2, n=20).rotate((0, 90, 0)).rotate((0, 0, 45)).translate((0, 0, -7.1)), P(0, 1), why='turns the body while the ring is held')
    S.add('jack spindle M6 fine', 'steel_ground', thread(6., -7.8, -2.1, .5) + cyl(2.2, -2.2, -1.35, n=32), P(0), why='sets the height')
    S.add('jack lock ring', 'brass', (cyl(5.4, -4.85, -3.15, .2, n=72) - kn(5.4, -4.6, -3.4, 60, .14)) - cyl(2.85, -9, 0, n=40), P(0, 1), why='locks the spindle')
    S.add('jack swivel pad', 'steel_ground', turn([(0, -1.3), (2.25, -1.3), (2.25, -2.1), (3.6, -2.1), (4.4, -1.4), (4.4, -.62), (4.25, -.5), (0, -.5)], 64), P(0), why='levels itself on the ball of the spindle')
    S.add('jack pad face', 'ptfe', turn([(0, -.5), (4.2, -.5), (4.2, -.1), (4.1, 0), (0, 0)], 64), P(0), why='soft face, so that the anodising stays whole')
    S.save()
# ------------------------------------------------------------------------------------------------ props: own frame, bench top z = 0, camera side = -y.  Move one thing by its PLACE
PLACE = dict(caliper=at(-128, -112, 0, rz=8), hexkey=at(-30, -138, 0, rz=0), torque=at(60, -122, 0, rz=12), tray=at(-124, 20, 0, rz=-9), syringe=at(-164, 112, 0, rz=55), rule=at(-60, -160, 0, rz=-3), cloth=at(-16, 138, 0, rz=7), vblock=at(100, 170, 0, rz=-64))
VAX = 61.19                                                                             # height of the axis of the actuator that lies in the V-blocks
SIDE = PLACE['vblock']@at(-28.11, 0, VAX, ry=90)@at(rz=90)                             # actuator frame -> props frame for the second actuator: output face towards the camera, its ears at 240 and 300 deg in the V
def seat(m, x, y, z=0., rx=0., ry=0., rz=0.):
    """placement that lets a solid lie on the height z after turning"""
    T = at(0, 0, 0, rx, ry, rz); return at(x, y, z - moved(m, T).bounding_box()[2], rx, ry, rz)
def marks(L_): return join([box(x - w/2, x + w/2, y0, y1, 0, .03) for x, y0, y1, w in L_])
def props():
    S = Sub('props'); add = lambda g, name, mat, m, T=None, why='': S.add(f'{g} {name}', mat, m, [PLACE[g]@t for t in (T or [EYE])], why=why)
    ink = 'steel_black'
    # ---- vernier calipers, 150 mm, 0.05 mm: they hold a spare planet and really read its size
    pl = cad('stage2.planet.0'); b = pl.bounding_box(); pl = pl.translate((-19.44, 0, -b[2])); b = pl.bounding_box(); s = math.ceil((b[3] - b[0])*20 - .2)/20; g = 'caliper'; d0 = 14.
    beam = ext(soft(rect(-21, 206, 0, 16) + poly([(-21, 16), (-21, -5), (-15, -14), (-6.5, -41), (0, -41), (0, 16)]), .4) + poly([(0, 15), (0, 33.5), (1.6, 33.5), (8.5, 18.5), (8.5, 15)]), 1.6, 5.1, .2)
    beam = beam - ext([(-2.6, -42), (-2.6, -12), (.0, -12), (1, -12), (1, -42)], 1, 2.3) - ext([(-2.6, -42), (-2.6, -12), (0, -12), (1, -12), (1, -42)], 4.4, 6) - box(-1, 215, 6.3, 9.7, 1, 3.3) - box(.6, 9, 17.5, 40, 3.4, 9) - box(-.7, .7, -11.5, -.5, 1, 9)
    add(g, 'beam', 'stainless', beam, why='fixed jaw and main scale in one piece')
    add(g, 'main scale', ink, marks([(d0 + i, 4.45, 4.45 + (5.4 if i % 10 == 0 else 4.3 if i % 5 == 0 else 3.1), .16) for i in range(151)]) .translate((0, 0, 5.095)), why='150 lines, 1 mm apart')
    add(g, 'main numbers', ink, join([text(str(i), 2.5, .03).translate((d0 + 10*i, 11.6, 5.095)) for i in range(16)]) + text('0.05 mm', 2.6, .03).translate((188, 6.5, 5.095)) + text('K04-T07', 2.2, .03).translate((-11, 4, 5.095)))
    sl = ext(soft(rect(0, 63, -3.2, 19.2) + poly([(0, 0), (0, -41), (6.5, -41), (15, -14), (22, -3.2), (22, 0)]), .4) + poly([(0, 17), (0, 33.5), (-1.6, 33.5), (-8.5, 18.5), (-8.5, 17)]), 1.6, 5.1, .2) + ext(soft(rect(1., 63, -3.2, 19.2), 1.2), 0, 6.5, .25)
    sl = sl - box(-1, 70, -.04, 16.04, 1.56, 5.14) - box(-1, 70, 6.6, 9.4, 1.4, 3) - ext(rect(7, 57, 4.4, 14.4, .8), 4, 9) - ext([(5.14, 4.5), (6.6, 4.5), (6.6, .2)], 7, 57).transform(np.array([[0, 0, 1., 0], [0, 1., 0, 0], [1., 0, 0, 0]])) - box(-9, -.6, 17.5, 40, 1, 3.5) - box(-1, 2.6, -42, -12, 1, 2.3) - box(-1, 2.6, -42, -12, 4.4, 6)
    sl = sl - box(25.9, 40.1, -9, -1.4, .88, 5.64) - cyl(1.02, -3.4, 1, n=24).rotate((-90, 0, 0)).translate((44, 19.2, 3.3))
    MV = at(s); add(g, 'slider', 'stainless', sl, [MV], 'moving jaws')
    vt = join([box(d0 + 1.95*i - .08, d0 + 1.95*i + .08, -(3.2 if i % 10 == 0 else 2.6 if i % 2 == 0 else 1.9), -.05, 0, .03) for i in range(21)]) + join([text(str(i), 1.15, .03).translate((d0 + 3.9*i, -3.72, 0)) for i in range(0, 11)])
    add(g, 'vernier scale', ink, vt, [MV@at(0, 4.5, 5.13)@at(rx=-math.degrees(math.atan2(1.46, 4.3)))@at(z=.004)], why='20 lines on 39 mm: reads 0.05 mm'); add(g, 'slider lettering', ink, text('150 x 0.05', 1.9, .03).translate((46, 17., 6.495)) + text('mm', 1.9, .03).translate((6, 17., 6.495)), [MV])
    add(g, 'thumb roller', 'steel_plain', cyl(4.2, 1.2, 5.2, .3, n=56) - cyl(1.05, 0, 9, n=20) - join([cyl(.28, 0, 9, x=4.3*cos(a), y=4.3*sin(a), n=5) for a in range(0, 360, 10)]), [MV@at(33, -5.7)], 'fine feed for the thumb'); add(g, 'roller pin', 'steel_plain', cyl(1.04, .9, 5.6, .1, n=20) + box(-6.9, 6.9, 1.2, 3.4, .9, 1.19) + box(-6.9, 6.9, 1.2, 3.4, 5.21, 5.6), [MV@at(33, -5.7)])
    lk = cyl(3., 1.8, 6.6, .3, n=48) - join([cyl(.22, 1, 9, x=3.05*cos(a), y=3.05*sin(a), n=5) for a in range(0, 360, 12)]) + cyl(1., -2., 1.9, n=20); add(g, 'lock screw', 'steel_plain', lk.rotate((-90, 0, 0)), [MV@at(44, 19.2, 3.3)], 'holds the reading')
    add(g, 'depth rod', 'stainless', box(60, 205.5, 6.65, 9.35, 1.75, 3.25), [MV], 'moves with the slider'); add(g, 'end screws', 'steel_plain', cyl(1.1, 0, .5, .1, n=20) - box(-2, 2, -.17, .17, .22, 1), [at(203, y, 5.08, rz=w) for y, w in ((3, 25), (13, 70))])
    add(g, 'measured planet', 'steel_ground', pl, [at(-b[0] + (s - b[3] + b[0])/2, -27, 0)], 'spare stage 2 planet, 25 teeth, between the jaws')
    # ---- keys
    g = 'hexkey'
    def key(af, a, c): P = bend([(0, c, 0), (0, 0, 0), (a, 0, 0)], af*1.7, .5); r = np.full(len(P), af/math.sqrt(3)); P = np.vstack([P[0] + (0, .001, 0), P[0] - (0, .12*af, 0), P[1:-1], P[-1] - (.12*af, 0, 0), P[-1]]); r = np.r_[.84*r[0], r[0], r[1:-1], r[0], .84*r[0]]; return sweep(P, r, 6)
    add(g, '2 mm', 'steel_black', key(2., 52, 17), [at(9, 7.5, 1.34, rz=7)], 'fits the M3 shoulder screws'); add(g, '4 mm', 'steel_black', key(4., 72, 25), [at(0, -1.5, 2.68, rz=2)], 'fits the M5 shoulder screws')
    for q, (af, a, x, y, w) in dict(sleeve_2=(2., 52, 9, 7.5, 7), sleeve_4=(4., 72, 0, -1.5, 2)).items(): add(g, f'{q.replace("_", " ")} mm', 'wire_red' if af == 2 else 'wire_blue', cyl(af*.67, .42*a, .72*a, .12, n=28) - cyl(af/math.sqrt(3), 0, 99, n=6).rotate((0, 0, 30)), [at(x, y, af*.67, rz=w)@at(ry=90)], 'colour code of the size')
    g = 'torque'; ax = at(0, 0, 14.6, ry=90)
    hd = turn([(0, 0), (9, 0), (11.5, 1.6), (12.6, 5), (12.9, 14), (12.2, 34), (10.4, 47), (10.4, 52), (13.4, 55), (13.4, 64), (12, 66), (0, 66)], 96) - join([cyl(1.7, 5, 45, x=13.6*cos(a), y=13.6*sin(a), n=16) for a in range(0, 360, 30)])
    add(g, 'handle', 'plastic_black', hd, [ax], 'slips at the set torque'); add(g, 'collar', 'plastic_black', ext(soft(CrossSection.circle(16.86, 6), 1.5), 66, 73, .5).rotate((0, 0, 30)) , [ax], 'six flats: it does not roll off the bench'); add(g, 'grip ring', 'wire_red', ring(10.41, 11.6, 48, 51, .3, 72), [ax]); add(g, 'end cap', 'al_clear', turn([(0, -2.2), (5, -2.2), (6.4, -1), (6.4, 0), (0, 0)], 48) - box(-4, 4, -.6, .6, -3, -1.2), [ax], 'closes the setting screw')
    add(g, 'chuck', 'steel_plain', turn([(0, 73), (6, 73), (6, 84), (4.4, 87), (3.2, 88), (0, 88)], 56) - join([cyl(.2, 74.5, 82, x=6.03*cos(a), y=6.03*sin(a), n=5) for a in range(0, 360, 9)]), [ax]); add(g, 'blade 2 mm', 'steel_black', cyl(2.0, 88, 118, .3, n=6) + cyl(2/math.sqrt(3), 117.5, 146, .25, n=6), [ax], 'hexagon for the M3 shoulder screws')
    pr = wrap(text('1.2 N.m', 4.2, .1).translate((0, 0, -.03)), 13.4); add(g, 'print', 'silk', pr, [ax@at(0, 0, 59.5)@at(rz=w) for w in (180, 60)], 'tightening torque of the 14 thigh screws')
    # ---- tray with spares
    g = 'tray'; tw = 1.1; o = rect(-52, 52, -33, 33, 7.); fl = 1.6
    t = ext(o, .4, 11.6, .3) - ext(o.offset(-tw, Rd, 2., 48), fl, 20) + ext(o.offset(1.9, Rd, 2., 48) - o.offset(-.4, Rd, 2., 48), 10.6, 11.6, .2); fe = ext(rect(-46, 46, -27, 27, 4.), 0, .41)
    add(g, 'body', 'al_clear', t + fe + box(-9.6, -8.6, -32.5, 32.5, 1.5, 9.2) + box(-9, 51.5, 1.5, 2.5, 1.5, 9.2), why='keeps the spares of one actuator together'); fz = fl + .8
    felt = [rect(-50.6, -9.8, -31.6, 31.6, 5.6), rect(-8.4, 50.6, 2.7, 31.6, 4.), rect(-8.4, 50.6, -31.6, 1.3, 4.)]; add(g, 'felt', 'foam', join([ext(c.offset(-.3), fl, fz, .1) for c in [f ^ o.offset(-tw - .2, Rd, 2., 48) for f in felt]]), why='nothing rolls, nothing gets scratched')
    s3, s5 = shoulder_screw(4., 7.9, 3., 2.9, 3.5, 3., 2.), shoulder_screw(*L.OUT_BOLTS['shoulder'], 5., L.OUT_BOLTS['thread_len'], 4.5, 3.1, 4., .7, (.8, .16))
    add(g, 'spare M3 shoulder screws', 'steel_black', s3, [seat(s3, x, y, fz, ry=90 - 11, rz=w) for x, y, w in ((5, 26.3, 12), (3, 15.2, 75), (20, 23, -40), (22, 10, 160), (31, 20, 100))], 'five of the 14 kind'); add(g, 'spare M5 shoulder screws', 'steel_black', s5, [seat(s5, x, y, fz, ry=90 - 8.2, rz=w) for x, y, w in ((8, -7, -10), (10, -22, 200), (21, -5, 170), (31, -24, 185))], 'four of the 10 kind')
    w3, w5 = ring(2.06, 3.95, 0, .5, .06, 48), ring(3.06, 4.95, 0, .5, .06, 56); add(g, 'spare M3 washers', 'stainless', w3, [at(40, 26, fz), at(42.5, 17, fz), at(40, 8, fz), at(40.5, 26.8, fz + .5)]); add(g, 'spare M5 washers', 'stainless', w5, [at(43.4, -10, fz), at(44.6, -11.2, fz + .5), at(42.9, -9.1, fz + 1.)])
    add(g, 'spare planet', 'steel_ground', pl, [at(-31, 17, fz, rz=9)], 'stage 2 planet, 25 teeth'); nd = cad_bodies('stage2.needles.0'); n0 = min(nd, key=lambda m: m.volume()); q = n0.bounding_box(); rn, ln = min(q[3] - q[0], q[4] - q[1])/2, q[5] - q[2]; nl = turn([(0, 0), (rn - .15, 0), (rn, .15), (rn, ln - .15), (rn - .15, ln), (0, ln)], 24)
    NP = [(-46 + 2.3*i*rn + float(RNG.uniform(0, .3)), -7 + float(RNG.uniform(-1.2, 1.2)), 90 + float(RNG.uniform(-3, 3))) for i in range(7)] + [(-27, -19, 25), (-24, -9, 62), (-37, -24, -12), (-19, -26, 100)]
    add(g, 'spare needles', 'bearing_steel', nl, [at(x, y, fz + rn, rz=w)@at(ry=90)@at(z=-ln/2) for x, y, w in NP], f'needle rollers of the planets'); rl = cyl(1.9, -1.9, 1.9, .2, n=40); add(g, 'spare crossed rollers', 'bearing_steel', rl, [at(-16, -8, fz + 1.9), at(-15.5, -1, fz + 1.9, rx=90, rz=33), at(-14, 6, fz + 1.9, rx=90, rz=100)], 'rollers 3.8 x 3.8 of the output bearing')
    # ---- grease syringe
    g = 'syringe'; sx = at(0, 0, 8.55, ry=90)
    add(g, 'barrel', 'glass', turn([(1., -8), (2., -8), (2.4, 0), (7.2, 0), (8, .9), (8, 70), (13, 70), (13, 72), (7, 72), (7, 1.6), (6.4, 1.), (1., 1.)], 80) ^ (box(-8.5, 8.5, -20, 20, 60, 80) + cyl(9, -9, 70.01)), [sx], 'clear barrel, 10 ml')
    add(g, 'grease', 'grease', cyl(6.98, 1.7, 43, n=64) + cyl(.98, -7.9, 1.8, n=20), [sx], 'NLGI 1, 8 g go into one actuator'); add(g, 'piston', 'rubber', turn([(0, 43), (5.5, 43.4), (6.99, 44.6), (6.99, 45.6), (6.4, 46), (6.4, 48.4), (6.99, 48.8), (6.99, 50), (0, 50)], 64), [sx])
    add(g, 'plunger', 'plastic_white', box(-5.6, 5.6, -.8, .8, 50, 98) + box(-.8, .8, -5.6, 5.6, 50, 98) + cyl(6.4, 50, 51.5, n=48) + cyl(6.4, 70, 71.2, n=48) + (cyl(8.5, 98, 100, .4, n=56) - join([torus(r, .25, 100, 6) for r in (3, 5, 7)])), [sx]); add(g, 'needle hub', 'wire_blue', turn([(2.02, -7.8), (3.4, -7.8), (3.4, -9), (2.9, -10), (2.3, -17), (1.3, -19), (.78, -19), (.78, -8.4), (1.9, -8.4)], 32) , [sx]); add(g, 'needle', 'stainless', ring(.5, .775, -42, -8.5, .02, 20), [sx], 'blunt, puts the grease into the tooth roots')
    add(g, 'grease thread', 'grease', sweep(np.array([(0, 0, -41), (0, 0, -42.4), (.7, 0, -43.6), (2.4, .1, -44.4), (4.6, .3, -44.8), (6.9, .6, -45.2), (8.0, 1.0, -46.)]), [.45, .5, .56, .6, .66, .8, .5], 10), [sx], 'left from the last tooth')
    gr = join([sector(8.0, 8.05, 180 - (26 if i % 5 == 0 else 16), 180, 8 + 5.4*i, 8.25 + 5.4*i) for i in range(11)]); add(g, 'graduation', ink, gr, [sx]); add(g, 'label', 'label', sector(8.0, 8.07, 190, 290, 14, 58), [sx]); add(g, 'label print', ink, wrap(text('GREASE NLGI 1', 3.6, .06).translate((0, 0, 0)).rotate((0, 0, 90)), 8.06).translate((0, 0, 36)).rotate((0, 0, 232)) + wrap(text('KNEE 04  8 g', 2.6, .06).rotate((0, 0, 90)), 8.06).translate((0, 0, 36)).rotate((0, 0, 262)), [sx])
    # ---- steel rule
    g = 'rule'; r = ext(rect(-6, 164, 0, 18, .8), .02, .72, .06) - cyl(1.8, -1, 2, x=160, y=9, n=32); add(g, 'blade', 'stainless', r, why='150 mm')
    add(g, 'lines', ink, marks([(i, 17.8 - (6 if i % 10 == 0 else 4.6 if i % 5 == 0 else 3.2), 17.8, .15) for i in range(151)] + [(i*.5, .2, .2 + (5 if i % 20 == 0 else 3.8 if i % 10 == 0 else 2.8 if i % 2 == 0 else 1.8), .11) for i in range(301)]).translate((0, 0, .715))); add(g, 'numbers', ink, join([text(str(i*10), 2.3, .03).translate((i*10 + 2.8, 10.1, .715)) for i in range(16)]) + text('mm', 2, .03).translate((-3.2, 9.5, .715)))
    # ---- shop cloth: one sheet folded in four layers, creased, with a stitched hem and two woven stripes
    g = 'cloth'; W, t, pz = 58., .8, 1.02; CL = []
    for i in range(4):
        zc = .5 + i*pz; d = 1 if i % 2 == 0 else -1; e0, e1 = (W - .9*i + (3 if i == 0 else 0)), (W - .9*i - (2.2 if i == 3 else 0)); CL += [(x, zc) for x in np.linspace(-d*e0, d*e1, 40)]
        if i < 3: CL += [(d*(e1 - .0) + d*pz/2*sin(a)*2.0, zc + pz/2 - pz/2*cos(a)) for a in (30, 60, 90, 120, 150)]
    CL = np.array(CL); N_ = np.gradient(CL, axis=0); N_ /= np.linalg.norm(N_, axis=1)[:, None]; N_ = np.c_[-N_[:, 1], N_[:, 0]]; prof = poly(np.vstack([CL + N_*t/2, (CL - N_*t/2)[::-1]])); prof = prof.offset(.0)
    ph = RNG.uniform(0, 6.3, 12); f_ = lambda x, y: (np.sin(x/17 + y/31 + ph[0]) + .8*np.sin(y/13 - x/39 + ph[1]) + .5*np.sin(x/7.5 + y/9 + ph[2]) + .35*np.sin(y/5.2 + x/14 + ph[3]))
    def warp(v):
        v = np.asarray(v); x, y, z = v.T; D = .32*np.clip(f_(x, y) + 1.1, 0, None)**1.35 + .9*np.exp(-((x*.8 + y*.6 - 14)/5.)**2)*(1 + .4*np.sin(y/11)) + .55*np.exp(-((x*.35 - y*.94 + 9)/4.)**2)
        return np.c_[x + 1.1*np.sin(y/19 + ph[4]) + .5*np.sin(y/6 + ph[5]) + .25*z*np.sin(y/23), y + 1.2*np.sin(x/23 + ph[6]) + .35*z*np.sin(x/15 + ph[7]), z*(1 + D)]
    sheet = prof.extrude(92, 46).rotate((90, 0, 0)).translate((0, 46, 0)); cl = sheet.refine_to_length(2.9).warp_batch(warp); add(g, 'sheet', 'lace', cl, why='wipes the grease off the fingers')
    top = .5 + 3*pz + t/2; st = lambda x0, x1: box(x0, x1, -45.9, 45.9, top - .12, top + .06).refine_to_length(2.).warp_batch(warp) - cl; add(g, 'woven stripe', 'wire_red', st(-40, -37.6) + st(-35.6, -34.6))
    add(g, 'hem stitches', 'wire_white', join([box(x, x + 1.7, y - .16, y + .16, top - .12, top + .16) for y in (-42.6, 42.6) for x in np.arange(-51, 50, 2.7)]).refine_to_length(1.2).warp_batch(warp), why='keeps the edge from fraying')
    # ---- V-block pair on a ground bar: carries a second actuator on its side (pose SIDE)
    g = 'vblock'; v = 15.; tb = 1/math.tan(math.radians(60))
    o = rect(-33, 33, 0, 32, 1.) - rect(-8.02, 8.02, -1, 8.02) - rect(-1.6, 1.6, v - 3.5, 40) - poly([(0, v), (40, v + 40*tb), (40, 60), (-40, 60), (-40, v + 40*tb)]) - rect(-8.6, -7.4, 7.4, 8.6) - rect(7.4, 8.6, 7.4, 8.6) - rect(-40, -27, 9, 15, 1.) - rect(27, 40, 9, 15, 1.)
    vb = ext(o, -9, 9, .3)
    for i, sg in ((1, 1), (2, -1)):
        q = vb.rotate((90, 0, 90)); q = q - text(str(i), 6, 5).rotate((90, 0, 90)).translate((8.85, 21, 24.)) - text('120', 3, 5).rotate((90, 0, 90)).translate((8.85, -22, 24.)); add(g, f'block {i} number', ink, text(str(i), 6, .1).rotate((90, 0, 90)).translate((8.87, 21, 24.)) + text('120', 3, .1).rotate((90, 0, 90)).translate((8.87, -22, 24.)), [at(-19.2*sg)]); add(g, f'block {i}', 'steel_ground', q, [at(-19.2*sg)], 'ground as a pair, same height to a hundredth')
    add(g, 'ground bar', 'steel_ground', box(-52, 60, -8, 8, 0, 8, 0, .25) - text('16 x 8', 3.2, 5).translate((49, 0, 7.88)), why='keeps both blocks in line and stops them turning')
    S.save()
if __name__ == '__main__':
    for n in (sys.argv[1:] or ['fixture', 'stand', 'props']): globals()[n]()
