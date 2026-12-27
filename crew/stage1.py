"""First planetary stage: sun 1 with its shaft, three planets on needles, one-piece carrier, ring gear 1, front rotor bearing, and the grease they run in.
Tooth outlines are the real involutes of cad/involute.py (same shifts, same backlash, same phases as the engineering CAD); ends and tips are broken here."""
from kit import *; import layout as L
sys.path.insert(0, os.path.dirname(H) + '/cad'); import involute as iv
S = Sub('stage1'); R = np.random.default_rng(1904); U = R.uniform
G = L.GEAR1; M, A = G['m'], G['a']; Z0, Z1 = G['z']; Q = iv.stage_geometry(M, G['zs'], G['zp'], G['zr'], a=A, xs=.5); TH = .026
PH = [5.625, 9.375, 1.875]; F3 = G['planets_deg']; POST = [60., 180., 300.]; C0, C1 = G['carrier_rear']; D0, D1 = G['carrier_front']; RC = 19.4; RP = 15.93
# ---------------------------------------------------------------- tools of this file
def outline(z, x, ra, inner=False, n=7, tip=.15, rot=0.):
    """closed polar outline of a whole gear with its tip corners broken by `tip`; inner: the bore of a ring gear"""
    f, g, h = (iv.internal if inner else iv.external)(z, M, x, ra, TH, n); g = g if inner else sorted(g); q, a = g[-1]; e = 1 if inner else -1
    ti = lambda r: float(np.interp(r, [p[0] for p in sorted(g)], [p[1] for p in sorted(g)])); w = min(tip*.8, .30*(ti(ra)*ra if not inner else (PI/z - ti(ra))*ra))
    g = g[:-1] + [(ra + e*tip, ti(ra + e*tip)), (ra, ti(ra) + (w/ra if inner else -w/ra))] if not inner else [p for p in g[:-1] if p[0] > ra + tip*1.3] + [(ra + tip, ti(ra + tip)), (ra, ti(ra) + w/ra)]
    B = f + g[1:]; P = []
    for k in range(z):
        c = 2*h*(k + .5*inner) + math.radians(rot); one = [(r, -t) for r, t in B] + [(r, t) for r, t in B[::-1]] if not inner else [(r, -t) for r, t in B[::-1]] + [(r, t) for r, t in B]
        P += [(r*math.cos(c + t), r*math.sin(c + t)) for r, t in one]
    P = np.array(P); P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-4]; return P
def loft(P, levels):
    """walls through the same outline at several heights, each drawn in by its inset: true sloped chamfers"""
    P = np.asarray(P, float); a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P; nn = lambda v: np.c_[v[:, 1], -v[:, 0]]/np.linalg.norm(v, axis=1)[:, None]; m = nn(a) + nn(b); m /= np.maximum(np.sum(m*nn(a), 1), .45)[:, None]
    n = len(P); V = np.vstack([np.c_[P - m*i, np.full(n, z)] for z, i in levels]); i = np.arange(n); j = (i + 1) % n; T = []
    for k in range(len(levels) - 1): u, v = k*n, (k + 1)*n; T += [np.c_[u + i, u + j, v + j], np.c_[u + i, v + j, v + i]]
    cap = lambda k: np.asarray(mf.triangulate([V[k*n:(k + 1)*n, :2]])); T += [cap(0)[:, ::-1], cap(len(levels) - 1) + (len(levels) - 1)*n]; o = mesh(V, np.vstack(T)); assert o.status() == mf.Error.NoError and o.volume() > 0, 'loft'; return o
def noise(n, amp=1., k=3):
    """smooth random curve round a closed loop of n points, about -1..1"""
    t = np.linspace(0, 2*PI, n, endpoint=False); return amp*sum(U(.4, 1)/math.sqrt(i)*np.sin(i*t + U(0, 7)) for i in range(1, k + 1))/1.6
def grease_roots(H_, inner, z0, z1, spaces, depth, over=.15, nz=7):
    """one wedge of grease per tooth space: hugs the real root, hollow free face, deeper towards both ends of the tooth.  H_ = half outline (radius, angle from the middle of the SPACE); depth(k) -> (left, right, fades)"""
    q = np.array([p[0] for p in H_]); t = np.array([p[1] for p in H_]); rf = q[0]; s = -1 if inner else 1; y = np.maximum.accumulate(s*(q - rf)); y = y + np.arange(len(y))*1e-6; Vs, Ts, nv = [], [], 0; M_, K_ = 5, 3
    for k, c in spaces:
        dl, dr = depth(k); a, b, p1, p2 = U(.75, 1.25), U(.75, 1.25), U(0, 6), U(0, 6); zz = np.r_[z0 - over*U(.3, 1), z0 + .15, z0 + .9, np.linspace(z0 + 3.4, z1 - 3.4, nz - 6 + 1)[:nz - 6 + 1], z1 - .9, z1 - .15, z1 + over*U(.3, 1)]; ring_ = []
        for i, z in enumerate(zz):
            e = [.35, 1.35, 1.2][min(i, len(zz) - 1 - i)] if min(i, len(zz) - 1 - i) < 3 else .8 + .25*math.sin(1.1*z*a + p1); hl = max(.03, dl*e); hr = max(.03, dr*e*(1 + .2*math.sin(.9*z*b + p2))); row = []
            for sd, h in ((-1, hl), (1, hr)):
                hh = np.linspace(0, 1, M_)**1.4*h; tt = np.interp(hh, y, t); tt[0] = 0; pts = [(rf + s*v, sd*w) for v, w in zip(hh, tt)]; row.append(pts)
            L_, R_ = row; rl, tl = L_[-1]; rr, tr = R_[-1]; sag = .42*min(hl, hr); fr = [((1 - u)*rl + u*rr - s*sag*4*u*(1 - u)*.8, (1 - u)*tl + u*tr) for u in np.linspace(0, 1, K_ + 2)[1:-1]]
            pl = L_[::-1] + R_[1:] + fr[::-1]; ring_.append([(r*math.cos(c + w), r*math.sin(c + w), z) for r, w in pl])
        n = len(ring_[0]); i = np.arange(n); j = (i + 1) % n; T = [np.vstack([np.c_[u*n + i, u*n + j, u*n + n + j], np.c_[u*n + i, u*n + n + j, u*n + n + i]]) for u in range(len(zz) - 1)]; f = np.c_[np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)]; T += [f[:, ::-1], f + (len(zz) - 1)*n]
        Vs.append(np.array(ring_).reshape(-1, 3)); Ts.append(np.vstack(T) + nv); nv += len(zz)*n
    V, T = np.vstack(Vs), np.vstack(Ts); o = mesh(V, T); return o if o.volume() > 0 else mesh(V, T[:, ::-1])
def half_space(z, x, ra, inner=False):
    f, g, h = (iv.internal if inner else iv.external)(z, M, x, ra, TH, 7); return f + sorted(g, reverse=inner)[1:] if inner else [(q, h - t) for q, t in f + g[1:]]
def bead(R0, z, r, a0=0, a1=360, amp=.5, n=6):
    """uneven string of grease round the axis; ends run out"""
    k = max(6, int(abs(a1 - a0)*R0/57.3/.75)); full = abs(a1 - a0) >= 360; a = np.radians(np.linspace(a0, a1, k, endpoint=not full)); w = r*np.clip(1 + noise(k, amp, 7), .3, 1.8); w = w if full else w*np.sqrt(np.clip(np.sin(np.linspace(.06, PI - .06, k)), 0, 1)); q = R0 + noise(k, .06, 4) if full else R0
    return sweep(np.c_[q*np.cos(a), q*np.sin(a), np.full(k, z)], w, n, closed=full)
def blob(r, flat=.55, long=1.): return (Manifold.sphere(r, 10).scale((long, 1, flat)) ^ box(-9, 9, -9, 9, -.04, 9))
def film(f, lu, lv, h, n=18, jag=.24):
    """a smear with an uneven outline and a lumpy domed top; f(u, v, height) puts it on its surface"""
    t = np.linspace(0, 2*PI, n, endpoint=False); q = np.clip(1 + noise(n, jag, 4), .45, 1.5); c, s = np.cos(t)*q, np.sin(t)*q; V = []
    for k, z in ((1., -.03), (.98, .35*h), (.84, .78*h), (.45, h)): w = z*np.ones(n) if z <= 0 or k == .97 else z*(1 + noise(n, .14, 2)); V += [f(k*lu*c[i], k*lv*s[i], w[i]) for i in range(n)]
    V += [f(0, 0, -.03), f(0, 0, h*U(1., 1.08))]; i = np.arange(n); j = (i + 1) % n; T = [np.vstack([np.c_[a*n + i, a*n + j, a*n + n + j], np.c_[a*n + i, a*n + n + j, a*n + n + i]]) for a in range(3)] + [np.c_[j, i, np.full(n, 4*n)], np.c_[3*n + i, 3*n + j, np.full(n, 4*n + 1)]]
    T = np.vstack(T); o = mesh(V, T); return o if o.volume() > 0 else mesh(V, T[:, ::-1])
def on_cyl(r, a, z, s=1): return lambda u, v, h: ((r + s*h)*math.cos(math.radians(a) + u/r), (r + s*h)*math.sin(math.radians(a) + u/r), z + v)
def on_face(r, a, z, s=1, cx=0, cy=0): return lambda u, v, h: (cx + (r + v)*math.cos(math.radians(a) + u/r), cy + (r + v)*math.sin(math.radians(a) + u/r), z + s*h)
# ---------------------------------------------------------------- sun 1 and the rotor shaft
E_ = .14; P = outline(20, Q['xs'], Q['ras']); g = loft(P, [(10.3, E_), (10.3 + E_, 0), (22.4 - E_, 0), (22.4, E_)]) ^ turn([(0, 10), (5.42, 10), (5.42, 10.3), (5.75, 10.63), (5.75, 22.07), (5.42, 22.4), (5.42, 23), (0, 23)], 96)
sh = turn([(0, 2.8), (4.75, 2.8), (4.985, 3.05), (4.985, 5.5), (4.88, 5.6), (4.88, 5.8), (5.9, 5.8), (6, 5.9), (6, 6.1), (9.3, 6.1), (9.495, 6.3), (9.495, 7.5), (9.3, 7.7), (8.9, 7.7), (8.75, 7.55), (6.3, 7.55), (6.0, 7.7), (5.5, 7.72), (5.0, 8.0), (4.575, 8.5), (4.575, 9.6), (4.35, 9.75), (4.35, 10.1), (4.575, 10.3), (4.575, 24.35), (4.4, 24.6), (3.9, 24.6), (3.9, 24.8), (3.985, 24.9), (3.985, 28.58), (3.68, 28.6), (3.68, 29.24), (3.9, 29.24), (3.9, 29.55), (3.7, 29.75), (0, 29.75)], 96)
t = join([text(c, 1.15, .3).rotate((0, 0, -90)).translate((7.55, 0, 7.45)).rotate((0, 0, 24 - i*7.2)) for i, c in enumerate('K04-101')])
sun = (g + sh) - turn([(0, 2), (3.35, 2), (3.35, 2.8), (3, 3.15), (3, 29.45), (3.3, 29.75), (3.3, 31), (0, 31)], 64) - join([box(-6, 6, -.6, .6, 2, 3.35)]) - join([cyl(1.0, 5, 9, x=9.5*cos(a), y=9.5*sin(a), n=32) for a in (0, 120, 240)]) - t
S.add('sun gear 1 and rotor shaft', 'steel_ground', sun, saw=False, why='takes the motor torque into the first stage; its shoulders carry both rotor bearings')
S.add('laser mark of the sun shaft', 'steel_black', t ^ cyl(9, 7.46, 7.535), saw=False, why='part number')
S.add('retaining ring 8 mm on the shaft end', 'spring_steel', circlip(8, .6), [at(z=28.62, rz=73)], saw=False, why='holds the front bearing on the rotor shaft')
# ---------------------------------------------------------------- planets
P = outline(32, Q['xp'], Q['rap']); r5 = Q['rap']
pl = loft(P, [(Z0, E_), (Z0 + E_, 0), (Z1 - E_, 0), (Z1, E_)]) ^ turn([(0, Z0), (r5 - .24, Z0), (r5 + .03, Z0 + .27), (r5 + .03, Z1 - .27), (r5 - .24, Z1), (0, Z1)], 128)
pl = pl - turn([(0, Z0 - 1), (5.8, Z0 - 1), (5.8, Z0), (5.5, Z0 + .3), (5.5, Z1 - .3), (5.8, Z1), (5.8, Z1 + 1), (0, Z1 + 1)], 96) - join([turn([(6.15, z - s), (6.95, z - s), (6.95, z + .3*s), (6.75, z + .45*s), (6.35, z + .45*s), (6.15, z + .3*s)][::s], 72) for z, s in ((Z0, 1), (Z1, -1))])
S.add('planet gear 1', 'steel_ground', pl, [at(rz=f)@at(x=A)@at(rz=p - f) for f, p in zip(F3, PH)], saw=False, why='three share the load between sun and ring')
def tooth_near(j, a): p = 11.25; return PH[j] + round((a - PH[j])/p)*p                                    # middle of the tooth nearest to direction a
dots = [at(A*cos(f), A*sin(f), 0)@at(rz=tooth_near(j, f) + i*11.25)@at(x=8.02, z=z) for j, f in enumerate(F3) for i in range(j + 1) for z in (Z1 - .05, Z0 - .02)]
S.add('timing dot on a planet tooth', 'silk', cyl(.24, 0, .07, n=14), dots, saw=False, why='one, two, three dots: which planet, and how it stood when it was measured')
# ---------------------------------------------------------------- pins, needles, cages, washers
pin = turn([(3.0, 8.2), (3.7, 8.2), (4.0, 8.5), (4.0, 23.8), (3.7, 24.1), (3.0, 24.1), (2.8, 23.9), (2.8, 8.4)], 80) - join([cyl(.55, 0, 9, n=16).rotate((0, 90, a)).translate((0, 0, z)) for a, z in ((0, 16.35), (180, 16.35))]) - join([turn([(3.94, z - .22), (4.2, z - .3), (4.2, z + .3), (3.94, z + .22)], 80) for z in (13.2, 19.5)])
AP = [at(rz=f)@at(x=A) for f in F3]
S.add('planet pin, hollow', 'steel_ground', pin, AP, saw=False, why='carries a planet; hollow, grease reaches the needles through its two cross holes')
rm, dn = 4.75, 1.494; s0, s1 = 12.15, 20.55
S.add('needle roller 1.5 x 8.4', 'bearing_steel', turn([(0, s0), (dn/2 - .16, s0), (dn/2 - .04, s0 + .06), (dn/2, s0 + .2), (dn/2, s1 - .2), (dn/2 - .04, s1 - .06), (dn/2 - .16, s1), (0, s1)], 20), [T@at(rz=30*k)@at(x=rm) for T in AP for k in range(12)], saw=False, why='planet turns on these')
cage = ring(4.2, 5.33, 11.4, 21.3, .06, 72) - join([box(3.5, 6, -dn/2 - .03, dn/2 + .03, s0 - .06, s1 + .06).rotate((0, 0, 30*k)) for k in range(12)]) - join([turn([(5.12, 13.6), (5.4, 13.6), (5.4, 19.1), (5.12, 19.1)], 72)])
S.add('needle cage K 8x11x10', 'steel_plain', cage, AP, saw=False, why='keeps twelve needles apart and parallel')
w = ring(4.03, 7.1, 0, .3, .04, 72) - join([box(6.0, 8, -.35, .35, -1, 1).rotate((0, 0, 60*k + 15)) + box(3, 6.2, -.22, .22, .2, 1).rotate((0, 0, 60*k + 15)) for k in range(6)])
S.add('thrust washer with oil slots', 'bronze', w, [T@at(z=C1, rz=U(0, 60)) for T in AP] + [T@at(z=D0, rx=180, rz=U(0, 60)) for T in AP], saw=False, why='keeps the planet faces off the carrier; slots carry grease')
S.add('grease cup in the pin', 'brass', turn([(0, 9.6), (2.55, 9.6), (2.8, 9.8), (2.8, 11.2), (2.6, 11.2), (2.6, 10.0), (0, 10.0)], 40) - cyl(.5, 9, 11, n=16), AP, saw=False, why='closes the hollow pin and keeps its grease reserve in; the small hole takes the puller')
S.add('retaining compound round the pin', 'threadlock', ring(3.98, 4.16, 8.06, 8.12, 0, 48), AP, saw=False, why='pressed and glued: the fillet that shows')
# ---------------------------------------------------------------- carrier 1
car = cad('stage1.carrier') - join([cyl(4.0, C0 - 1, 24.1, n=80, x=A*cos(f), y=A*sin(f)) for f in F3])            # the CAD's hub ring closes a third of each front pin hole: opened again
def off_posts(r0, r1, z0, z1): return join([sector(r0, r1, a - 27, a + 27, z0, z1) for a in POST])
V = lambda z, s: turn([(RC - .22, z), (RC + .3, z), (RC + .3, z - s*.52)], 160)
blank = turn([(0, C0), (RC - .3, C0), (RC, C0 + .3), (RC, D1 - .3), (RC - .3, D1), (0, D1)], 160) + cyl(12, D1 - .1, 34, n=96); car = car ^ blank
inner = V(C1, 1) + V(D0, -1); pcut = join([sector(17, 21, f - 36.3, f + 36.3, C1 - .6, D0 + .6) for f in F3]); car = car - (inner ^ pcut)
car = car - join([turn([(0, C0 - 1), (2.6, C0 - 1), (2.6, C0), (2.268, C0 + .33), (0, C0 + .33)], 48).translate((RP*cos(a), RP*sin(a), 0)) + turn([(0, D1 + 1), (2.6, D1 + 1), (2.6, D1), (2.268, D1 - .33), (0, D1 - .33)][::-1], 48).translate((RP*cos(a), RP*sin(a), 0)) for a in POST])
car = car - join([turn([(0, C0 - 1), (4.25, C0 - 1), (4.25, C0), (4.0, C0 + .25), (0, C0 + .25)], 72).translate((A*cos(f), A*sin(f), 0)) + cyl(1.0, D1 - 1, D1 + 1, n=24, x=A*cos(f), y=A*sin(f)) for f in F3])
car = car - turn([(9.6, C0 - 1), (12.0, C0 - 1), (12.0, C0), (11.85, C0 + .12), (9.75, C0 + .12), (9.6, C0)], 120) - turn([(8.0, C0 - 1), (8.5, C0 - 1), (8.09, C0 + .3), (8.0, C0 + .3)], 96)                    # lead-in and a turned datum groove
fil = turn([(9.35, -.02)] + [(9.2 - .55 + .55*sin(a), .55 - .55*cos(a)) for a in np.linspace(0, 90, 6)] + [(9.35, .55)], 96) + Manifold()
fil = join([(fil.translate((0, 0, C1)) + fil.rotate((180, 0, 0)).translate((0, 0, D0))).translate((A*cos(f), A*sin(f), 0)) for f in F3]) ^ join([sector(12.6, RC - .02, a - 23.5, a + 23.5, C1 - .1, D0 + .1) for a in POST]); car = car + fil              # milling radius where a post meets its plate
car = car - join([box(-.17, .17, -.17, .17, C1, D0).rotate((0, 0, 45 + a + e)).translate((RC*cos(a + e), RC*sin(a + e), 0)) for a in POST for e in (-23.55, 23.55)])                 # broken edges of the posts
car = car - (join([ext(rect(-4.3, 4.3, -6.2, 6.2, 1.3), 17, 21).rotate((0, 90, 0)).translate((0, 0, 16.35)).rotate((0, 0, a)) for a in POST]) - cyl(RC - .35, 5, 28, n=160))                                               # shallow milled panel in every post
def matrix(c, n=12):
    B = R.random((n, n)) < .5; B[:, 0] = True; B[0, :] = True; B[-1, :] = np.arange(n) % 2 == 0; B[:, -1] = np.arange(n) % 2 == 0
    return CrossSection.batch_boolean([rect(i*c - .01, (i + 1)*c + .01, j*c - .01, (j + 1)*c + .01) for j in range(n) for i in range(n) if B[j, i]], mf.OpType.Add).translate((-n*c/2, -n*c/2))
PF = RC - .35; pm = [wrap(text('K04-110', 1.9, .4).translate((-1.3, 18.6, -.07)), PF).rotate((0, 0, 300)), wrap(text('PLANET CARRIER 1', .82, .4).translate((-1.3, 16.75, -.07)), PF).rotate((0, 0, 300)), wrap(text('SN 0007', 1.25, .4).translate((-2.6, 14.6, -.07)), PF).rotate((0, 0, 300)), wrap(matrix(.23).extrude(.4).translate((4.2, 14.4, -.07)), PF).rotate((0, 0, 300))]
pm += [wrap(text(c, 3.4, .4).translate((0, 16.35, -.07)), PF).rotate((0, 0, a)) for c, a in (('1', 60), ('2', 180))]; pm = join(pm); car = car - pm
S.add('laser marks in the carrier panels', 'steel_black', pm ^ (cyl(PF - .02, 8, 25, n=160) - cyl(PF - .15, 7, 26, n=160)), saw=False, why='part number, serial number and matrix code for the build record')
stake = [(f, a) for f in F3 for a in (30, 150, 270)]; car = car - join([turn([(0, C0 - .5), (.42, C0 - .5), (.3, C0), (0, C0 + .3)], 10).translate((A*cos(f) + 4.62*cos(a), A*sin(f) + 4.62*sin(a), 0)) for f, a in stake])
bal = [(118 - 60 + 24, C0, 1), (82 + 9.5, C0, 1), (207, C0, 1)]; car = car - join([turn([(0, z - 1), (.9, z - 1), (.9, z + .8), (0, z + 1.25)], 24).translate((17.9*cos(a), 17.9*sin(a), 0)) for a, z, s in bal])
def rim_text(s, size, a, z, r, d=.1): return wrap(text(s, size, .4).translate((0, z, -d)), r).rotate((0, 0, a))
num = join([text(str(j + 1), 1.7, .4).rotate((0, 0, -90)).translate((17.6, 0, D1 - .07)).rotate((0, 0, f + 12)) for j, f in enumerate(F3)] + [text(str(j + 1), 1.7, .4).rotate((180, 0, 0)).rotate((0, 0, 90)).translate((17.9, 0, C0 + .07)).rotate((0, 0, f)) for j, f in enumerate(F3)]); car = car - num
S.add('pin position numbers', 'steel_black', num ^ box(-20, 20, -20, 20, C0 + .02, D1 - .02), saw=False, why='each planet and pin goes back to its own place')
rt = rim_text('z 20 / 32 / 85    m 0.5', 1.1, 300, (D0 + D1)/2, RC) + rim_text('K04-110  SN 0007', 1.15, 120, (D0 + D1)/2, RC) + rim_text('A', 1.2, 300 - 41, (C0 + C1)/2, RC); car = car - rt
car = car - turn([(9.8, 25.1), (10.6, 25.1), (10.6, 29.25), (9.985, 29.25), (9.985, 25.4), (9.8, 25.3)], 160)                                    # grinding relief at the bearing shoulder
S.add('planet carrier 1 with the neck of sun 2', 'steel_plain', car, saw=False, why='turns with the planets and drives the second stage; one piece, no joint')
S.add('laser marks on the carrier rim', 'steel_black', rt ^ (cyl(RC - .03, 8, 25, n=160) - cyl(RC - .2, 7, 26, n=160)), saw=False, why='part number, teeth, module')
S.add('post plug', 'al_clear', turn([(0, .25), (1.2, .25), (1.35, .05), (2.05, .05), (2.268, .25), (2.268, 1.3), (0, 1.3)], 40), [at(RP*cos(a), RP*sin(a), C0 + .3) for a in POST] + [at(RP*cos(a), RP*sin(a), D1 - .3, rx=180) for a in POST], saw=False, why='closes the drilled posts so they do not fill with grease and unbalance the carrier')
# ---------------------------------------------------------------- front bearing 618/8, wave spring, shims
b = bearing(8, 16, 4, 9, shield=True); S.bearing('front bearing 618/8', {k: (m, s, T, False) for k, (m, s, T, _) in b.items()}, at(z=24.6))
q = np.linspace(0, 360, 72, endpoint=False); zs = 29.3; S.add('wave spring', 'spring_steel', sweep(np.array([(7.42*cos(a), 7.42*sin(a), zs + .575*cos(3*a)) for a in q]), 1, flat=(.9, .24), closed=True), saw=False, why='pushes the front bearing back: takes the play out of both rotor bearings')
S.add('shim 0.1', 'stainless', ring(6.9, 7.95, 29.995, 30.095, 0, 80), saw=False, why='sets the spring load'); S.add('shim 0.1, second', 'brass', ring(6.9, 7.95, 30.095, 30.2, 0, 80), saw=False, why='sets the spring load')
# ---------------------------------------------------------------- ring gear 1 with its screw flange
RO, R1, SA = 24.623, 26.923, [36.*k for k in range(10)]; B0, B1 = 23.2, 25.0
fl = circle(29.323, n=160) - CrossSection.batch_boolean([circle(4.92, 29.523*cos(a + 18), 29.523*sin(a + 18), 64) for a in SA], mf.OpType.Add); fl = fl.offset(-.5, mf.JoinType.Round, 2., 24).offset(.5, mf.JoinType.Round, 2., 24)
body = turn([(20, Z0), (RO - .3, Z0), (RO, Z0 + .3), (RO, 12.2), (RO - .25, 12.35), (RO - .25, 13.0), (RO, 13.15), (RO, 25.6), (RO - .2, 25.8), (20, 25.8)], 160) + loft(max(fl.to_polygons(), key=len), [(B0, .2), (B0 + .2, 0), (B1 - .2, 0), (B1, .2)])
rg = body - loft(outline(85, Q['xr'], Q['rar'], True, n=5), [(Z0 - .3, -.45), (Z0 + .15, 0), (Z1 - .15, 0), (Z1 + .3, -.45)]) - turn([(0, Z0 - 1), (21.42, Z0 - 1), (21.42, Z0), (21.05, Z0 + .37), (0, Z0 + .37)], 128) - turn([(0, Z1), (22.364, Z1), (22.364, 25.55), (22.6, 25.8), (22.6, 27), (0, 27)], 160)
ZT = 23.25; rg = rg - join([turn([(0, 22), (2.42, 22), (2.42, ZT - .05), (2.345, ZT + .16), (1.32, ZT + 1.3), (1.32, 26), (0, 26)], 40).translate((R1*cos(a), R1*sin(a), 0)) for a in SA])
rt = rim_text('K04-120   Z 85   m 0.5', 1.5, 270 - 63, 17.6, RO) + rim_text('SN 0007', 1.5, 0, 17.6, RO); rg = rg - rt
S.add('ring gear 1 with screw flange', 'steel_plain', rg, saw=True, why='stands still inside the rotor; held at its front end by the bulkhead')
S.add('laser marks on ring gear 1', 'steel_black', rt ^ (cyl(RO - .03, 10, 25, n=160) - cyl(RO - .2, 9, 26, n=160)), saw=True, why='part number, teeth, module')
S.add('ring screw M2.5 x 4 countersunk', 'steel_black', screw(2.5, 4.2, 'csk'), [at(rz=a)@at(x=R1, z=ZT, ry=180, rz=0)@at(rz=U(0, 60)) for a in SA], saw=True, why='ten clamp the ring to the bulkhead and carry its torque')
S.add('thread-lock squeezed out at a screw', 'threadlock', bead(1.3, B1 - .1, .1, 20, 300, .3, 6) + bead(2.36, ZT - .02, .07, 150, 260, .3, 6), [at(rz=a)@at(x=R1)@at(rz=U(0, 360)) for a in SA], saw=True, why='medium thread-lock, wet when the screw went in')
pmk = ext([(1.15, -.42), (1.9, -.5), (2.7, -.46), (3.25, -.33), (3.3, .2), (2.9, .47), (2.2, .43), (1.5, .52), (1.2, .3)], -.09, .02)
S.add('witness mark across a ring screw', 'paint_mark', pmk, [at(rz=a)@at(x=R1, z=ZT - .03)@at(rz=U(68, 112) + 180*(U() < .4)) for a in SA], saw=True, why='shows at a glance if a torque-carrying screw has turned')
# ---------------------------------------------------------------- grease
hs, hp, hr = half_space(20, Q['xs'], Q['ras']), half_space(32, Q['xp'], Q['rap']), half_space(85, Q['xr'], Q['rar'], True); rad = math.radians; near = lambda a, b: abs((a - b + 180) % 360 - 180)
def dep(ang, mates, lim, lo=.07, hi=.17):
    def f(k): m = min([near(ang(k), x) for x in mates] + [180]); d = (U(lo, hi), U(lo, hi)) if U() < .72 else (U(.03, .07), U(.03, .07)); return (min(d[0], .06), min(d[1], .06)) if m < lim else d
    return f
S.add('grease in the roots of the sun', 'grease', grease_roots(hs, False, 10.5, 22.2, [(k, rad(18*k + 9)) for k in range(20) if k % 7 not in (2, 5)], dep(lambda k: 18*k + 9, F3, 24)), saw=False, why='wedge left by the meshing teeth')
gp = []
for j, f in enumerate(F3): gp.append(grease_roots(hp, False, Z0 + .15, Z1 - .15, [(k, rad(PH[j] + 11.25*(k + .5))) for k in sorted(R.choice(32, 21, replace=False))], dep(lambda k: PH[j] + 11.25*(k + .5), [f, f + 180], 24)).translate((A*cos(f), A*sin(f), 0)))
for j in range(3): S.add(f'grease in the roots of planet {j + 1}', 'grease', gp[j], saw=False, why='wedge left by the meshing teeth')
S.add('grease in the roots of the ring', 'grease', grease_roots(hr, True, Z0 + .15, Z1 - .1, [(k, rad(360/85*(k + .5))) for k in sorted(R.choice(85, 56, replace=False))], dep(lambda k: 360/85*(k + .5), F3, 11, .07, .18)), saw=True, why='wedge left by the meshing teeth')
S.add('grease ridge at the front of the ring', 'grease', join([bead(22.36, Z1 + .16, U(.1, .16), a, a + w, .5) for a, w in ((8, 62), (84, 48), (139, 71), (222, 40), (270, 66))]) - rg, saw=True, why='pushed out of the mesh to the tooth ends')
S.add('grease ridge at the rear of the ring', 'grease', join([bead(22.55, Z0 - .02, U(.08, .13), a, a + U(18, 44), .45) for a in (4, 118, 246, 305)]) - rg, saw=True, why='pushed out of the mesh to the tooth ends')
for j, f in enumerate(F3):                                                                                           # rolls pushed off the tooth ends: long and short, broken where the washer or the ring wiped them
    T_ = at(A*cos(f), A*sin(f), 0); own = moved(pl, at(rz=f)@at(x=A)@at(rz=PH[j] - f)); rd = []
    for z, s_ in ((Z0, -1), (Z1, 1)):
        a = U(0, 60); e = a + 330
        while a < e: w = U(18, 74); rd.append(bead(U(7.72, 8.0), z + s_*U(0, .03), U(.07, .14), a, min(a + w, e), .45)); a += w + U(12, 60)
    S.add(f'grease ridge on the faces of planet {j + 1}', 'grease', moved(join(rd), T_) - own - car - sun - rg, saw=False, why='pushed out of the mesh to the tooth ends')
sm = []                                                                                                              # on the carrier: smears drawn out by the turning, thicker towards the rim; none on the marks
rim = lambda n, z, k: [film(on_cyl(RC, a, z + U(-.5, .5)*(1 - k)), k*U(1.2, 3.4), k*U(.25, .5), U(.04, .09)) for a in U(0, 360, n) if near(a, 300) > 19 and near(a, 120) > 14 and near(a, 259) > 5]
sm += rim(11, (C0 + C1)/2, 1.) + rim(11, (D0 + D1)/2, 1.)
for f in F3:                                                                                                         # crescents that creep out round the pins, and streaks on the plate edges in the windows
    x, y = A*cos(f), A*sin(f); sm += [film(on_face(5.1 + U(0, .5), f + U(-50, 50), C0, -1, x, y), U(1., 2.4), U(.3, .6), U(.03, .07), jag=.32) for _ in range(2)] + [film(on_face(18.3 + U(-.2, .3), f + a, C1, 1), U(1, 2.2), U(.3, .55), U(.04, .08), jag=.32) for a in (-19, 14)]
sm += [film(on_face(U(12.6, 18.3), a, D1, 1), U(.7, 2.6), U(.2, .55), U(.03, .07), jag=.32) for a in U(0, 360, 9) if min(near(a, q) for q in POST) > 14 and min(near(a, q + 12) for q in F3) > 9] + [film(on_face(11.75, a, D1, 1), U(1.5, 3.4), U(.25, .4), U(.05, .09), jag=.32) for a in (25, 171, 262)]
S.add('grease smeared on the carrier', 'grease', join(sm) - car - cyl(1.0, D1 - 1, D1 + 1, x=0, y=0), saw=False, why='creeps out of the pins and is thrown outward by the turning carrier')
S.add('grease line thrown on the ring bore', 'grease', join([bead(22.375, z + U(-.1, .1), U(.06, .1), a, a + U(20, 60), .45) for a, z in ((3, 23.5), (58, 23.7), (128, 23.4), (214, 23.5), (322, 23.4))]) - rg, saw=True, why='what the carrier edge throws off')
S.save()
for q in sorted(S.P, key=lambda p: -p[2].num_tri())[:12]: print(f'   {q[2].num_tri():7d} {q[0]}')
