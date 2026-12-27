"""ROTOR: iron ring, 68 magnet blocks bonded with visible glue lines, glass bands, closed web with blind pockets and ribs, code ring, rear bearing, balance work.
Actuator frame.  Envelope r 5..29.21, z 2.8..21.1.  Facts kept from the CAD: magnet angles and radii, iron, web face z 5.3, hub bore 9.49, dowels, bearing W 61700, code ring faces."""
from kit import *; import layout as L
S = Sub('rotor'); R = np.random.default_rng(404)
NP = 34; PP = 360/NP                                              # 34 poles: one every 10.588 deg
Z0, Z1 = 6.885, 20.985; RI, RM, RO = 25.821, 26.847, 29.205; N = 204  # magnets' ends; iron bore, iron outside, magnet face; facets of every big ring (6 per pole)
# ---------------------------------------------------------------- a prism with true sloped chamfers (kit.ext makes little stairs)
def inset(P, c):
    P = np.asarray(P, float); a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P; n = lambda t: np.c_[-t[:, 1], t[:, 0]]/np.linalg.norm(t, axis=1)[:, None]; u, v = n(a), n(b)
    return P + c*(u + v)/np.maximum(1 + (u*v).sum(1), .3)[:, None]
def prism(cs, z0, z1, c0=.2, c1=None):
    """c > 0 breaks the edge, c < 0 flares it (for cutting tools)"""
    c1 = c0 if c1 is None else c1; cs = cs if isinstance(cs, CrossSection) else poly(cs); C = [np.asarray(p, float) for p in cs.simplify(.004).to_polygons()]; lv = [(z0, c0)] + ([(z0 + abs(c0), 0)] if c0 else []) + ([(z1 - abs(c1), 0)] if c1 else []) + [(z1, c1)]
    V, T, o, caps = [], [], 0, ([], [])
    for P in C:
        n = len(P); Ls = [inset(P, c) if c else P for _, c in lv]
        for (z, _), Q in zip(lv, Ls): V.append(np.c_[Q, np.full(n, z)])
        for k in range(len(lv) - 1):
            for i in range(n): j = (i + 1) % n; a, b, c, d = o + k*n + i, o + k*n + j, o + k*n + n + j, o + k*n + n + i; T += [(a, b, c), (a, c, d)]
        caps[0].append((Ls[0], o)); caps[1].append((Ls[-1], o + (len(lv) - 1)*n)); o += n*len(lv)
    for s, cap in enumerate(caps):
        idx = np.concatenate([np.arange(len(q)) + f for q, f in cap]); t = idx[np.asarray(mf.triangulate([q for q, _ in cap]))]; T += [tuple(x) for x in (t if s else t[:, ::-1])]
    m = mesh(np.vstack(V), T); return m if m.status() == mf.Error.NoError and m.volume() > 0 else ext(cs, z0, z1)
def arc(r, a0, a1, k): return [(r*cos(a), r*sin(a)) for a in np.linspace(a0, a1, k)]
def fillet(r0, r1, a0, a1, rc, k=6): """sector outline with rounded corners"""; q = CrossSection([np.array(arc(r1, a0, a1, 14) + arc(r0, a1, a0, 14))]); return q.offset(-rc, mf.JoinType.Miter, 2.).offset(rc, mf.JoinType.Round, 2., 24)
# ---------------------------------------------------------------- magnets
GL = .10; BD, BW = .14, 1.95                                                   # glass band: lies in a ground step this deep and wide at both ends, so the air gap keeps its size
def block(half, g=.045, c=.2):
    a = half - math.degrees(g/28); b = lambda r: math.degrees(c/r); P = arc(RO, -a + b(RO), a - b(RO), 7) + arc(RO - c, a, a, 1) + arc(RM + GL + c, a, a, 1) + arc(RM + GL, a - b(RM), -a + b(RM), 7) + arc(RM + GL + c, -a, -a, 1) + arc(RO - c, -a, -a, 1)
    return prism(P, Z0, Z1, .2) - ring(RO - BD, RO + 1, Z0 - 1, Z0 + BW, n=N) - ring(RO - BD, RO + 1, Z1 - BW, Z1 + 1, n=N)
MAIN, SIDE = block(3.497), block(1.716)
jit = lambda a: at(rz=a + R.normal(0, .012))@at(x=-abs(R.normal(0, .008)), z=-min(.05, abs(R.normal(0, .014))))
pn, ps, px = [jit((k + .5)*PP) for k in range(0, NP, 2)], [jit((k + .5)*PP) for k in range(1, NP, 2)], [jit(k*PP) for k in range(NP)]
SK = lambda m, c: m ^ (ring(RO - .03, RO + 1, Z0 + BW + .07, Z1 - BW - .07, n=N) ^ ext([(0, 0), (40*cos(c), -40*sin(c)), (40*cos(c), 40*sin(c))], 0, 30))
def chips(m, half, q):                                               # nickel and corners knocked off while handling: conchoidal little bites
    for u, z, r in q: m -= Manifold.sphere(1, 9).scale((r*.7, r, r*1.5)).rotate((13*u, 21, 40*u)).translate((RO*cos(half*u) + .06, RO*sin(half*u), z))
    return m
mface, sface = SK(MAIN, 3.497 - .5), SK(SIDE, 1.716 - .5); MC, SC = MAIN - mface, SIDE - sface
MV = [MC, chips(MC, 3.4, [(1, 11.3, .3), (.96, 12.1, .17), (-1, 17.2, .2)]), chips(MC, 3.4, [(-1, 9.4, .34), (1, 15.8, .16)])]; SV = [SC, chips(SC, 1.62, [(1, 14.6, .24), (-1, 10.1, .15)])]
for nm, T, why in (('north', pn, 'one pole; pushes flux across the gap'), ('south', ps, 'the other pole')):
    pick = [0]*12 + [1]*2 + [2]*3; pick = R.permutation(pick)
    for v in range(3): S.add(f'magnet, main, {nm} outward' + ('', ', chipped edge', ', chipped corner')[v], 'magnet', MV[v].translate((0, 0, 0)), [t for t, q in zip(T, pick) if q == v], why=why)
pick = R.permutation([0]*28 + [1]*6)
for v in range(2): S.add('magnet, side (Halbach)' + ('', ', chipped edge')[v], 'magnet', SV[v], [t for t, q in zip(px, pick) if q == v], why='turns the flux of its neighbours toward the gap')
S.add('ground face of the main magnets', 'steel_plain', mface, pn + ps, why='ground round on the rotor after bonding: the nickel is gone here, sealed with epoxy'); S.add('ground face of the side magnets', 'steel_plain', sface, px)
# glue: everything between iron and magnets that is not magnet, a little below the face, with pin holes
allm = join([moved(MAIN, t) for t in pn + ps] + [moved(SIDE, t) for t in px])
g = ring(RM, RO - .07, Z0, Z1 - .075, n=N) - ring(RO - BD - .01, RO + 1, Z0 - 1, Z0 + BW, n=N) - ring(RO - BD - .01, RO + 1, Z1 - BW, Z1 + 1, n=N) - allm
seam = [k*PP + s*1.735 for k in range(NP) for s in (-1, 1)]          # the 68 joints
pits = join([Manifold.sphere(R.uniform(.05, .11), 8).translate((RO - .06, 0, R.uniform(Z0 + 2.5, Z1 - 2.5))).rotate((0, 0, a)) for a in R.choice(seam, 40, replace=False)]); g = g - pits
g = max(g.decompose(), key=lambda m: m.volume()); S.add('epoxy between and under the magnets', 'epoxy', g, why='two-part epoxy, about 0.1 thick, glass beads keep the blocks off the iron')
half = ring(20, 30, Z1 - .001, 21.098, n=60)
for i in range(4):                                                   # squeezed out at the front ends, four shapes of drop
    w, l, h = R.uniform(.16, .3), R.uniform(.55, 1.), R.uniform(.08, .16); r = R.uniform(27.6, 28.2)
    d = (Manifold.sphere(1, 24).scale((l, w, h)).translate((r, 0, Z1)) + Manifold.sphere(1, 12).scale((.35, w*1.25, h*.8)).translate((r - l*.9, .03, Z1)) + Manifold.sphere(1, 12).scale((.4, w*.8, h*.7)).translate((r + l*.7, -.03, Z1))) ^ half
    S.add(f'squeezed-out epoxy, drop {i + 1}', 'epoxy', d, [at(rz=a + R.normal(0, .1)) for a in seam[i::4]], why='glue pushed out while clamping')
b = sweep(np.array([[(RM + .07)*cos(a), (RM + .07)*sin(a), Z1] for a in np.linspace(0, 360, 272, endpoint=False)]), .1 + .05*np.abs(np.convolve(R.normal(0, 1, 272 + 6), np.ones(7)/2.6, 'valid')), 8, closed=True) ^ ring(RM, 28, Z1 - .001, 21.09, n=N); S.add('epoxy fillet, magnets to iron, front', 'epoxy', b)
def smear(w, h, sd, th=.03):                                         # a thumb wiped glue here: ragged thin film
    q = np.random.default_rng(sd); t = np.linspace(0, 2*PI, 40, endpoint=False); k = 1 + sum(q.normal(0, .16/j**.5)*np.cos(j*t + q.uniform(0, 6)) for j in range(2, 9)); return prism(np.c_[w*k*np.cos(t), h*k*np.sin(t)], 0, th, 0, .012)
S.add('epoxy smears inside the iron', 'epoxy', join([wrap(smear(w, h, sd).translate((0, z, 0)), RI - .028).rotate((0, 0, a)) for a, z, w, h, sd in ((52., 14.2, 2.1, .7, 1), (168., 13.1, 1.2, 1.1, 2), (283., 13.6, 2.7, .5, 3), (336., 17.3, .9, .8, 4))]), why='left by the thumb that wiped the bore')
S.add('index line at pole 1', 'paint_mark', prism([(26.98, -.16), (28.0, -.2), (29.0, -.13), (29.02, .12), (28.1, .15), (27.0, .19)], Z1 - .001, Z1 + .02, 0, .008), [at(rz=PP*.5 + 2.45)], why='pole 1 and the notch in the iron belong together')
for (nm, z0), a0 in zip((('rear', Z0), ('front', Z1 - BW)), (64., 211.)):       # glass band: rovings side by side, last layer ends in a slanted tail
    k = 9; zz = np.linspace(z0 + .03, z0 + BW - .03, 2*k + 1); ro = RO - .004; full = turn([(RO - BD, zz[0]), (RO - BD + .05, zz[0] - .02)] + [(ro - (.028 if i % 2 == 0 else 0), z) for i, z in enumerate(zz)] + [(RO - BD + .05, zz[-1] + .02), (RO - BD, zz[-1])], N)
    cutl = ring(ro - .055, 31, z0 - 1, z0 + BW + 1, n=N) ^ ext([(0, 0)] + arc(45, a0, a0 + 26, 8), z0 - 1, z0 + BW + 1); tail = poly([(0, 0)] + arc(45, a0 - 6, a0 + 1, 4)); full = full - cutl
    S.add(f'glass-fibre band, {nm}', 'fr4', full, why='holds the block ends if a bond lets go'); q = wrap(prism([(-3.4, .3), (2.2, .35), (3.6, 1.55), (-3.2, 1.6)], .001, .045, 0, .02), ro - .055); S.add(f'tail of the band, {nm}', 'kapton', q.translate((0, 0, z0)).rotate((0, 0, a0 + 9)), why='tape that held the end while it cured')
# polarity marks on the front ends: marker dots by hand
dab = lambda r, k: prism(poly([(r*(1 + .13*math.sin(3*t + k) + .07*math.sin(5*t))*math.cos(t), r*1.15*(1 + .1*math.sin(2*t + 2*k))*math.sin(t)) for t in np.linspace(0, 2*PI, 18, endpoint=False)]), 0, .022, 0, .012)
mk = lambda T: [t@at(x=28.05 + R.normal(0, .14), y=R.normal(0, .16), z=Z1 - .001, rz=R.uniform(0, 360)) for t in T]
S.add('polarity dot, north', 'wire_red', dab(.42, .4), mk(pn), why='the hand that placed them could see the pole'); S.add('polarity dot, south', 'threadlock', dab(.38, 1.9), mk(ps))
S.add('direction tick on side magnets', 'silk', prism([(-.45, -.09), (.12, -.1), (.1, -.26), (.55, .02), (.12, .28), (.11, .08), (-.43, .1)], 0, .02, 0, .01), [t@at(x=28.1 + R.normal(0, .1), z=Z1 - .001, rz=-90 if i % 2 else 90) for i, t in enumerate(px)], why='which way the flux runs: from the south block to the north block')
# ---------------------------------------------------------------- iron ring
SCR = [18 + 36*i for i in range(10)]; ZS = 8.55
iron = turn([(RI + .25, 6.785), (RM - .15, 6.785), (RM, 6.935), (RM, 21.085 - .15), (RM - .15, 21.085), (RI + .3, 21.085), (RI, 20.785), (RI, 19.6), (RI + .12, 19.5), (RI + .12, 19.1), (RI, 19.0), (RI, 11.6), (RI + .1, 11.5), (RI + .1, 11.1), (RI, 11.0), (RI, 7.035)], N)
iron -= join([radial(cyl(.52, 0, 2, n=16), a, 25.5, ZS) for a in SCR]) + join([radial(cyl(.6, -1, .28, n=16) + turn([(0, .27), (.6, .27), (0, .52)], 16), a, RI, z) for a, z in ((301., 17.6), (307.5, 17.5), (304.4, 15.9), (131., 17.7))]) + join([box(RI - 1, RM + .01, -.4, .4, 20.45, 22).rotate((0, 0, a)) for a in (PP*0, 180.)])
num = join([wrap(text(q, 1.5, .5).translate((0, z, -.25)), RI).scale((1, -1, 1)).rotate((0, 0, a)) for q, z, a in (('K04-202', 15.2, 98.), ('1', 19.9 - 1.9, PP*.5), ('11', 18., PP*10.5), ('21', 18., PP*20.5), ('31', 18., PP*30.5))]) ^ ring(20, RI + .06, 0, 30, n=N); iron -= num
S.add('rotor iron ring', 'steel_plain', iron, why='carries flux from magnet to magnet; four drilled balance spots inside, two index notches')
S.add('pole numbers and part number, lasered', 'steel_black', num ^ ring(RI + .015, RI + .06, 0, 30, n=N), why='first pole of every ten, for the jig')
S.add('temperature dot', 'silk', wrap(prism(circle(1.25, n=36), 0, .04, 0, .02), 25.0).translate((RI - .04 - 25.0, 0, 15.4)).rotate((0, 0, 76.)), why='turns black at 120 C: tells whether the magnets were cooked')
# ---------------------------------------------------------------- web, hub, rim
RIBS = [36*i for i in range(10)]; HB = 9.492; f = [(24.51 - .9 + .9*sin(t), 7.3 - .9*cos(t)) for t in np.linspace(0, 90, 7)]
prof = [(HB, 7.55), (HB, 6.25), (HB + .15, 6.1), (11.09, 6.1), (11.7, 5.75), (12.29, 5.3), (25.3, 5.3), (25.561, 5.3), (25.811, 5.55), (25.811, 9.95), (25.561, 10.2), (24.71, 10.2), (24.51, 10.0)] + f[::-1] + [(13.2, 6.4), (12.85, 6.5), (12.45, 6.85), (12.2, 7.2), (11.9, 7.52), (11.6, 7.7), (HB + .15, 7.7)]
web = turn(prof, N)
rib = moved(prism([(11.4, 6.3), (24.7, 6.3), (24.7, 9.5), (24.3, 9.3), (23.6, 8.1), (22.4, 7.55), (20.6, 7.35), (12.3, 7.35)], -.5, .5, .15), at(rx=90)) + prism(rect(12.3, 24.6, -.95, .95), 6.35, 6.75, 0, .38)
web = join([web] + [rib.rotate((0, 0, a)) for a in RIBS]); PK = [a for a in SCR if a not in (90, 270)]
pk = prism(fillet(17.95, 23.95, -14.6, 14.6, 1.), 5.25, 5.92, -.2, .15); web -= join([pk.rotate((0, 0, a)) for a in PK])
web -= join([cyl(1.0, 5, 8, x=HB*cos(a), y=HB*sin(a), n=32) for a in (0, 120, 240)])
csk = lambda e=0.: turn([(0, -4), (.6, -4), (.6, -.64), (1.14, -.07), (1.14, .6), (0, .6)], 32)
web -= join([moved(csk(), at(rz=a)@at(x=24.54, z=ZS, ry=-90)) for a in SCR])
web -= ring(25.45, 27, 5.42, 5.86, n=N)                                         # groove of the snap ring
JK = (60, 180, 300); web -= join([cyl(.68, 5, 8, x=10.62*cos(a), y=10.62*sin(a), n=24) + turn([(0, 7.55), (.68, 7.55), (.83, 7.71), (0, 7.71)], 24).translate((10.62*cos(a), 10.62*sin(a), 0)) for a in JK])
def mark(s, size, r, a, deep=.05, z=5.3):                                       # letters read from behind (mirrored for a view along +z)
    t = text(s, size, deep).scale((-1, 1, 1)); return t.rotate((0, 0, 90)).translate((r, 0, z)).rotate((0, 0, a))
mk1 = [mark('K04-R', 1.9, 21.9, 90), mark('0007', 1.9, 19.4, 90), mark('K04-201', 1.5, 21.6, 270), mark('34 P', 1.5, 19.4, 270)]; rq = np.random.default_rng(7); mod = .19; dm = join([box(i*mod - .004, (i + 1)*mod + .004, j*mod - .004, (j + 1)*mod + .004, 0, .05) for i in range(12) for j in range(12) if (i == 0 or j == 0 or (i == 11 and j % 2 == 0) or (j == 11 and i % 2 == 0) or (0 < i < 11 and 0 < j < 11 and rq.random() < .48))]).translate((-6*mod, -6*mod, 5.3)); mk1.append(dm.translate((20.9, 0, 0)).rotate((0, 0, 74.)))
arw = prism(CrossSection([np.array(arc(20.3, 279, 291.5, 14) + arc(19.95, 291.5, 279, 14))]) + poly([(q*cos(a), q*sin(a)) for q, a in ((19.45, 291.3), (20.8, 291.3), (20.12, 294.6))]), 5.3, 5.35, 0); mk1.append(arw)
M1 = join(mk1); web -= M1
S.add('rotor web with hub, ribs and rim', 'al_machined', web, why='ties the iron ring to the sun shaft; closed, so stage 1 keeps its grease'); S.add('laser marking on the web', 'al_grey', M1 ^ box(-30, 30, -30, 30, 5.312, 6), why='part and serial number')
S.add('screw M1.2, web rim to iron', 'stainless', screw(1.2, 2.2, 'csk'), [at(rz=a)@at(x=24.53, z=ZS, ry=-90)@at(rz=R.uniform(0, 60)) for a in SCR], why='holds the rim while the glue cures, then backs it up')
for i in range(3):                                                   # blue film squeezed out round the heads, never twice the same
    a0 = R.uniform(0, 360); q = poly([((1.16 + .11*math.sin(2.3*t + i))*math.cos(t), (1.16 + .13*math.sin(1.7*t + 2*i))*math.sin(t)) for t in np.linspace(0, 2*PI, 40, endpoint=False)]) - circle(1.07, n=30) - (poly([(0, 0), (3, .4 + i*.6), (3, 3), (-1.5*i, 3)]))
    S.add(f'thread lock at the screws, {i + 1}', 'threadlock', ext(q, -.06, .035), [at(rz=a)@at(x=24.53, z=ZS, ry=-90)@at(rz=R.uniform(0, 360)) for a in SCR[i::3]], why='keeps them in')
S.add('jacking screw M1.4, hub', 'steel_black', (thread(1.4, 6.2, 7.6) + cyl(.52, 6.2, 7.6, n=20)) - cyl(.4, 6.95, 8, n=6), [at(10.62*cos(a), 10.62*sin(a), rz=17*i) for i, a in enumerate(JK)], why='turned in, they push the web off the shaft; parked flush')
S.add('joint-line dowel 2 x 1.6', 'bearing_steel', cyl(.995, 6.1, 7.7, .16, n=32), [at(HB*cos(a), HB*sin(a)) for a in (0, 120, 240)], why='half in the shaft, half in the hub: carries the motor torque')
corner = turn([(13.3, 6.4), (24.51 - .9, 6.4)] + f[1:] + [(24.51, 9.9), (13.3, 9.9)], N); inside = join([rib.rotate((0, 0, a)) for a in RIBS]) + join([moved(cyl(1.25, -3, 2, n=20), at(rz=a)@at(x=24.53, z=ZS, ry=-90)) for a in SCR])
def lump(a, dz, w, h, sd):                                            # balance putty pressed in the corner under a thumb: a bun with dents
    q = Manifold.sphere(1, 40).scale((h, w, h)); r_ = np.random.default_rng(sd); ph = r_.uniform(0, 6, 4)
    def fn(v): v = np.asarray(v); k = 1 + .10*np.sin(2.1*v[:, 1] + ph[0]) + .07*np.sin(4.3*v[:, 1] + 3*v[:, 2] + ph[1]) + .05*np.sin(6*v[:, 0] + ph[2]); return v*k[:, None]
    return (q.warp_batch(fn).translate((24.05, 0, 6.95 + dz)).rotate((0, 0, a)) ^ corner) - inside
S.add('balance putty, large', 'thermal_pad', lump(9.5, 0, 2.3, 1.25, 1) + lump(25.5, .05, 2.6, 1.1, 2), why='corrects the last tenths of a gram millimetre'); S.add('balance putty, small', 'thermal_pad', lump(207., 0, 1.5, .95, 5))
t = np.linspace(0, 360, 720, endpoint=False); wv = lambda sd, lo, k: (lambda r_: sum(r_.normal(0, 1)*np.cos(np.radians(j*t) + r_.uniform(0, 6))/j**.35 for j in range(lo, k)))(np.random.default_rng(sd))
zt = 6.4 + np.clip(1.0 + .13*wv(3, 2, 30), .25, 1.75); rf = 24.51 - np.clip(1.25 + .17*wv(8, 3, 44) + .10*wv(9, 20, 110), .6, 2.9)    # how far it climbs the rim and how far its tongue reaches along the web
def loft(rows): n, m = rows.shape[:2]; V = rows.reshape(-1, 3); T = [t_ for i in range(n) for j in range(m) for a, b, c, d in [(i*m + j, i*m + (j + 1) % m, ((i + 1) % n)*m + (j + 1) % m, ((i + 1) % n)*m + j)] for t_ in ((a, b, c), (a, c, d))]; o = mesh(V, T); return o if o.volume() > 0 else mesh(V, np.array(T)[:, ::-1])
u_ = np.linspace(0, 1, 8); prf = lambda i: [(24.7, 6.2), (24.7, zt[i])] + [((1 - u)**2*24.51 + 2*u*(1 - u)*(24.51 - .30*(24.51 - rf[i]) - .1) + u*u*rf[i], (1 - u)**2*zt[i] + 2*u*(1 - u)*(6.4 + .30*(zt[i] - 6.4) + .1) + u*u*6.42) for u in u_] + [(rf[i] - .1, 6.2)]
ridge = loft(np.array([[(r*cos(a), r*sin(a), z) for r, z in prf(i)] for i, a in enumerate(t)]))
drops = join([Manifold.sphere(1, 12).scale((R.uniform(.12, .75), q := R.uniform(.07, .22), q*.45)).translate((R.uniform(14.5, 23.2), 0, 6.4)).rotate((0, 0, a)) for a in R.uniform(0, 360, 60)])
gr = ((ridge + drops) ^ corner) - inside - lump(9.5, 0, 2.3, 1.25, 1) - lump(25.5, .05, 2.6, 1.1, 2) - lump(207., 0, 1.5, .95, 5); S.add('grease thrown into the corner of the web', 'grease', gr, why='flung off stage 1, stopped by the closed web')
b = sweep([[(25.68)*cos(a), 25.68*sin(a), 10.2] for a in np.linspace(0, 360, 180, endpoint=False)], .2 + .07*np.abs(np.convolve(R.normal(0, 1, 188), np.ones(9)/3, 'valid')), 10, closed=True) ^ ring(25, RI, 10.199, 10.58, n=N); S.add('epoxy bead, web rim to iron', 'epoxy', b, why='squeezed out of the bonded joint')
# ---------------------------------------------------------------- rear: end ring, snap ring, shim, balance slugs
HL = [360/34*(i + .5) for i in range(34)]; er = prism(circle(28.95, n=N) - circle(25.813, n=N) - sum((circle(.55, 27.55*cos(a), 27.55*sin(a), 16) for a in HL), CrossSection()), 5.86, 6.785, .15)
hn = join([mark(str(i + 1), 1.25, 27.5, 360/34*i, .05, 5.86) for i in range(0, 34, 3)]); er -= hn; S.add('hole numbers, lasered', 'steel_black', hn ^ ring(25, 29, 5.872, 6, n=60), why='the balancing machine names the hole')
S.add('end ring with 34 balance holes', 'al_clear', er, why='backs the rear ends of the magnets, takes the balance slugs'); FILL = [2, 3, 4, 6, 21, 22]
S.add('balance slug, tungsten 1.1 x 0.8', 'steel_plain', cyl(.56, 5.92, 6.785, .1, n=20), [at(27.55*cos(HL[i]), 27.55*sin(HL[i])) for i in FILL], why='added on the balancing machine'); S.add('shim 0.1, magnets to end ring', 'stainless', ring(26.95, 28.9, 6.785, 6.885, n=N), why='fills the 0.1 the magnets stand back')
gap = poly([(0, 0)] + arc(60, 151, 158, 3)); q = circle(26.35, n=N) - circle(25.47, n=N) - gap; q = q - sum((circle(.28, 25.95*cos(a), 25.95*sin(a), 14) for a in (149.6, 159.4)), CrossSection()); S.add('snap ring in the rim', 'spring_steel', prism(q, 5.44, 5.86, .05), why='holds the end ring against the iron')
b = sweep([[28.93*cos(a), 28.93*sin(a), 6.84] for a in np.linspace(0, 360, 360, endpoint=False)], .07 + .055*np.abs(np.convolve(R.normal(0, 1, 380), np.ones(21)/4.6, 'valid')), 8, closed=True) ^ (ring(28.95, 29.2, 6.6, Z0, n=N) + ring(28.9, 28.96, 6.785, Z0, n=N)); S.add('epoxy bead, end ring to magnets', 'epoxy', b, why='closes the seam against dust')
# ---------------------------------------------------------------- code ring
cr = turn([(10.35, 4.6), (16.85, 4.6), (17., 4.6), (17., 5.15), (16.85, 5.3), (12.28, 5.3), (10.35, 5.3), (10.2, 5.15), (10.2, 4.6)], N); S.add('code ring, steel back', 'steel_plain', cr, why='closes the field behind the tracks')
fe = turn([(10.2, 4.6), (10.2, 3.8), (10.3, 3.7), (13.4, 3.7), (13.45, 3.78), (13.65, 3.78), (13.7, 3.7), (16.9, 3.7), (17., 3.8), (17., 4.6)], N); S.add('code ring, bonded ferrite tracks', 'plastic_black', fe, why='34 pole pairs outside, 32 inside: together they give the angle without homing')
S.add('pole lines, outer track, 68', 'al_grey', box(13.95, 16.75, -.045, .045, 3.685, 3.72), polar(68)); S.add('pole lines, inner track, 64', 'al_grey', box(10.5, 13.2, -.045, .045, 3.685, 3.72), polar(64)); S.add('zero mark of the code ring', 'silk', prism([(16.15, -.3), (16.8, 0), (16.15, .3)], 3.683, 3.71, 0), [at(rz=360/68/2)])
b = sweep([[17.02*cos(a), 17.02*sin(a), 5.3] for a in np.linspace(0, 360, 150, endpoint=False)], .16 + .05*np.abs(np.convolve(R.normal(0, 1, 156), np.ones(7)/2.6, 'valid')), 8, closed=True) ^ ring(17., 18., 5.0, 5.3, n=N); S.add('epoxy bead round the code ring', 'epoxy', b)
S.add('epoxy wedge, code ring to hub', 'epoxy', turn([(10.6, 5.3), (12.26, 5.3), (11.7, 5.72), (11.35, 5.62)], N))
# ---------------------------------------------------------------- rear bearing W 61700, open type; the shield rides on the shaft shoulder
B = bearing(10, 15, 3, 13, 1.5)
B['inner'] = ('bearing_steel', ring(5, 5.71, 0, 3, .15, 120) - torus(6.25, .78, 1.5, 24), *B['inner'][2:]); B['outer'] = ('bearing_steel', ring(6.79, 7.5, 0, 3, .15, 120) - torus(6.25, .78, 1.5, 24), *B['outer'][2:]); B['balls'] = ('bearing_steel', Manifold.sphere(.75, 40), *B['balls'][2:]); B = {k: ('stainless' if 'cage' in k else m, *r) for k, (m, *r) in B.items()}
S.bearing('rear bearing W 61700,', B, at(z=2.8)); S.add('bearing shield on the shaft shoulder', 'stainless', turn([(6.0, 5.86), (6.55, 5.86), (6.7, 5.92), (8.7, 5.92), (8.75, 5.95), (8.7, 5.98), (6.6, 5.98), (6.45, 6.06), (6.0, 6.06)], 96), why='keeps dust of the motor out of the bearing')
bc = B; solid = join([bc['inner'][1], bc['outer'][1], bc['cage_a'][1], bc['cage_b'][1]] + [moved(bc['balls'][1].scale((1, 1, 1)), t) for t in bc['balls'][2]] + [moved(bc['rivets'][1], t) for t in bc['rivets'][2]])
gb = ring(5.6, 6.9, .52, 2.48, n=96) ^ join([sweep([[6.25*cos(a), 6.25*sin(a), 1.5 + s_*R.uniform(.45, .6)] for a in np.linspace(a0, a0 + R.uniform(14, 40), 9)], [.12, .3, .42, .36, .44, .33, .4, .26, .1], 8) for a0 in np.arange(0, 360, 45) + R.uniform(-9, 9, 8) for s_ in (-1, 1)]); gb = join([m for m in (gb - solid).decompose() if m.volume() > .004])
S.add('grease in the rear bearing', 'grease', gb, [at(z=2.8)], why='carried round by the balls, pushed up beside the cage')
i_ = [q for q, x in enumerate(S.P) if x[0].endswith('W 61700, outer')][0]; x = S.P[i_]; et = join([text(c, .56, .03).scale((-1, 1, 1)).rotate((0, 0, 180)).translate((0, 7.12, 0)).rotate((0, 0, (k - 3)*3.9)) for k, c in enumerate('W 61700') if c != ' ']); S.P[i_] = (x[0], x[1], x[2] - et, *x[3:])
S.add('retaining compound at the hub joint', 'varnish', sweep([[HB*cos(a), HB*sin(a), 7.7] for a in np.linspace(0, 360, 240, endpoint=False)], .08 + .05*np.abs(np.convolve(R.normal(0, 1, 254), np.ones(15)/3.9, 'valid')), 8, closed=True) ^ (cyl(12, 7.7, 7.82) - join([cyl(1.0, 7, 8, x=HB*cos(a), y=HB*sin(a), n=24) for a in (0, 120, 240)]) - ext([(0, 0)] + arc(20, 70, 96, 4), 7, 8) - ext([(0, 0)] + arc(20, 193, 229, 4), 7, 8) - ext([(0, 0)] + arc(20, 301, 312, 4), 7, 8)), why='wiped ring of adhesive left where web and sun shaft meet')
sm = lambda k: prism([( -.7, -.09), (-.09, -.1), (-.1, -.62), (.1, -.6), (.09, -.11), (.66, -.06), (.68, .1), (.1, .09), (.08, .7), (-.12, .66), (-.1, .1), (-.72, .08)], 0, .02, 0)
S.add('hand mark: weight added here', 'paint_mark', sm(0), [at(x=24.62*cos(a), y=24.62*sin(a), z=5.281, rz=r) for a, r in ((37., 12.), (233., 38.))], why='marker pen of the balancing hand')
S.add('output-angle magnet', 'magnet', cyl(1.48, 3.8, 5.8, .12, n=32) - box(-.04, .04, -2, 2, 3.7, 3.84), saw=False, why='turns with the output tube over the sensor'); S.add('pole dot on the angle magnet', 'wire_red', dab(.32, 1.).translate((.75, 0, 3.785)), saw=False)
S.add('witness mark, web to end ring', 'paint_mark', prism([(26.45, -.32), (28.8, -.4), (28.75, .22), (27.4, .34), (26.5, .27)], 5.838, 5.861, 0), [at(rz=360/34*2)], why='shows if the ring creeps'); S.add('witness mark, hub to shaft', 'paint_mark', prism([(8.75, -.35), (10.2, -.42), (11.4, -.3), (11.45, .24), (9.9, .33), (8.8, .28)], 7.699, 7.722, 0), [at(rz=42)])
WHY = {'ground face of the side magnets': 'ground in the same pass as the main ones', 'epoxy fillet, magnets to iron, front': 'seals the glue line at its open end', 'polarity dot, south': 'the hand that placed them could see the pole', 'balance putty, small': 'second plane of the same correction', 'pole lines, outer track, 68': 'where the poles of the 34 pairs change', 'pole lines, inner track, 64': 'where the poles of the 32 pairs change', 'zero mark of the code ring': 'lined up with pole 1 when it is bonded', 'epoxy bead round the code ring': 'holds the ring to the web', 'epoxy wedge, code ring to hub': 'fills the undercut behind the ring',
 'rear bearing W 61700, inner': 'pressed on the sun shaft', 'rear bearing W 61700, outer': 'sits in the fingers of the rear cover', 'rear bearing W 61700, balls': '13 of 1.5 mm, carry the side pull of the magnets', 'rear bearing W 61700, cage_a': 'keeps the balls apart', 'rear bearing W 61700, cage_b': 'keeps the balls apart', 'rear bearing W 61700, rivets': 'join the cage halves', 'pole dot on the angle magnet': 'which side is north', 'witness mark, hub to shaft': 'shows if the shrink fit slips'}
S.P = [(*x[:5], x[5] or WHY[x[0]]) for x in S.P]
S.save()
