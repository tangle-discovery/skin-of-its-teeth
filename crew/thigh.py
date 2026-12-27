"""Thigh: one milled part (collar round the knee actuator, waisted neck, I-section, hip fork) with its 14 shoulder screws, hip bearings, carbon shell, knee cap and small hardware."""
from kit import *
import layout as L
S = Sub('thigh'); rng = np.random.default_rng(204); JT = mf.JoinType
B = L.THIGH_BOLTS; M = 28.; T = L.THIGH
def xext(cs, x0, x1, c=0.):                                                           # profile given in (y, z), extruded along x
    return ext(cs, x0, x1, c).transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
def px(x, y, z, s=1, spin=0.): return at(x, y, z, ry=90*s)@at(rz=spin)                # screw with its head towards +x (s=1) or -x (s=-1)
def soft(c, r): return c.offset(-r, JT.Round, 2., 24).offset(r, JT.Round, 2., 24)     # round the outside corners
def fill(c, r): return c.offset(r, JT.Round, 2., 24).offset(-r, JT.Round, 2., 24)     # round the inside corners
def pocket(c, floor, face, ch=.35):                                                   # end-milled pocket: floor, wall, broken edge at the open face
    s = 1 if face > floor else -1; a, b = sorted((floor, face)); m = c.extrude(b - a + .02).translate((0, 0, a - .01*(s < 0)))
    for j in range(3): h = ch*(1 - j/3); m += c.offset(ch*(j + 1)/3, JT.Round, 2., 24).extrude(h + 1).translate((0, 0, face - h if s > 0 else face - 1))
    return m
turnscrew = lambda: float(rng.uniform(0, 60))
# ---------------------------------------------------------------- outline in the xy plane
RN = 147.; CX, CY = 26 + RN, math.sqrt((45.02 + RN)**2 - (26 + RN)**2)                # neck: one arc of 147 mm, tangent to the flange and to the collar between two screws
def wid(y):                                                                           # half width of the frame over the height
    if y < CY: return CX - math.sqrt(RN**2 - (y - CY)**2)
    if y < 296: return 26.
    t = min(1, (y - 296)/60); return 26 - 8.6*t*t*(3 - 2*t)
ya = CY*45.02/(45.02 + RN)
Y = np.concatenate([np.linspace(ya, 92, 30), [140, 200, 260], np.linspace(296, 356, 22), [372]])
body = poly([(wid(y), y) for y in Y] + [(-wid(y), y) for y in Y[::-1]])
eye = circle(22, 0, 380, 96)
O = fill(body + eye, 10) + circle(44, 0, 0, 160) - circle(30, 0, 0, 120)
half = lambda y0, y1: rect(-80, 80, y0, y1)
inner = soft(O.offset(-4., JT.Round, 2., 24) - circle(46.6, 0, 0, 160) - circle(22, 0, 380, 96), 2.5) ^ half(20, 372)
# ---------------------------------------------------------------- the rim (flanges): full depth 48 at the bays, 13 at the collar
def depth(y):                                                                         # half depth in z
    y = np.asarray(y, float); s = lambda t: np.clip(t, 0, 1)**2*(3 - 2*np.clip(t, 0, 1)); return 6.6 + 8.6*s((y - 26)/50) + 8.8*s((y - 72)/26) - 1.7*np.where((y > 98) & (y < 290), np.sin(PI*(y - 98)/64)**2, 0)       # lower between the bay screws, where the flange carries nothing
rim = ext((O - inner - circle(44.5, 0, 0, 160)) ^ half(16, 420), 4, 52, .5).refine_to_length(2.6)
def wz(v):
    v = np.array(v); q = v[:, 2] - M; a = np.abs(q); h = depth(v[:, 1]); a = np.where(a > 5, 5 + (a - 5)*(h - 5)/19., a); v[:, 2] = M + np.sign(q)*a; return v
rim = rim.warp_batch(wz)
# ---------------------------------------------------------------- collar: bosses under the screws, thinner between them; stronger where the neck brings the load in
land = CrossSection.hull(rect(41, 45.02, -4.3, 4.3) + rect(41, 43.3, -5.9, 5.9))        # flat milled land under every screw head, plain ring between
collar2 = circle(43.3, 0, 0, 240) + sum((land.rotate(a) for a in B['angles']), CrossSection()) + (poly([(0, 0)] + [(46.6*cos(a), 46.6*sin(a)) for a in np.arange(20, 160.5, 1.)]) ^ O) - circle(40.02, 0, 0, 240)
zc = T['collar_z']; frame = ext(collar2, zc[0], zc[1], .3) + rim
# ---------------------------------------------------------------- web with its pockets
web2 = (O ^ half(30, 344)) - circle(43.5, 0, 0, 160); web = ext(web2, 24, 32)
rib = lambda p, q, w: CrossSection.hull(circle(w/2, *p, 12) + circle(w/2, *q, 12))
# neck: windows straight above the hidden collar screws (the key goes through them), radial ribs between
neck = soft(inner.offset(-.6) ^ half(20, 77), .5) - circle(47.6, 0, 0, 160)
win = soft(neck - rib((44*cos(77.1), 44*sin(77.1)), (9.5, 82), 3.4) - rib((44*cos(102.9), 44*sin(102.9)), (-9.5, 82), 3.4), 2.2)
web -= join([pocket(w, 23, 32, .5) + pocket(w, 33, 24, .5) for w in win.decompose() if w.area() > 12])
nodes = [98, 162, 226, 290]; bosses = CrossSection()
for y in nodes:
    for x in (-18., 18.): bosses += circle(4.1, x, y, 32)
cr = CrossSection()
for a, b in zip(nodes, nodes[1:]): cr += rib((-18, a), (18, b), 2.4) + rib((18, a), (-18, b), 2.4) + rib((-18, b), (18, b), 1.8)
SLOT = rect(-8, 8, 251.5, 260.5, 4.4)                                                  # agreed with `power`: jumpers and flat cable between the bays
cr += rib((-18, 98), (18, 98), 2.4) + circle(5.2, 0, 130, 32) + circle(5.2, 0, 194, 32) + SLOT.offset(2.4, JT.Round, 2., 24)
cr += rib((-18, 290), (0, 326), 2.4) + rib((18, 290), (0, 326), 2.4) + rib((-9.5, 82), (-18, 98), 2.4) + rib((9.5, 82), (18, 98), 2.4)
pk = soft((inner.offset(-.9) ^ half(80, 329)) - bosses - cr, 2.); pk = [p for p in pk.decompose() if p.area() > 14]
web -= join([pocket(p, 27, 24) + pocket(p, 29, 32) for p in pk])
web -= join([(cyl(3.2, 20, 36, n=32) + turn([(0, 23.5), (3.9, 23.5), (3.2, 24.4), (3.2, 31.6), (3.9, 32.5), (0, 32.5)], 32)).translate((0, y, 0)) for y in (130, 194)])
web -= pocket(SLOT, 23, 32, .3) + pocket(SLOT, 33, 24, .3); frame += web
# ---------------------------------------------------------------- hip fork
armw = soft(poly([(-13.5, 304), (13.5, 304), (8.6, 350), (6, 354), (-6, 354), (-8.6, 350)]), 3)
arm2 = (O ^ half(326, 420)) - armw
frame += ext(arm2, 4, 15, .5) + ext(arm2, 41, 52, .5) + ext(O ^ half(329, 346), 16.6, 39.4)
frame -= xext(rect(338, 440, 15, 41, 9.), -40, 40)
for s in (1, -1):
    bore = turn([(0, 3), (16.4, 3), (16.4, 4), (16, 4.4), (16, 14), (14.2, 14), (14.2, 14.7), (14.6, 15.1), (0, 15.1)], 120); bore = bore if s > 0 else bore.mirror((0, 0, 1)).translate((0, 0, 56)); frame -= bore.translate((0, 380, 0))
# ---------------------------------------------------------------- flange slots, one between every two bay screws
for y, l in ((133, 38), (194, 46), (258, 46)):
    for z in (13.5, 42.5):
        c = rect(y - l/2, y + l/2, z - 5, z + 5, 4.); k = join([xext(c, 20, 28), xext(c.offset(.5, JT.Round, 2., 24), 25.75, 28), xext(c.offset(.25, JT.Round, 2., 24), 25.5, 28)]); frame -= k + k.mirror((1, 0, 0))
# ---------------------------------------------------------------- back flange: tapped points agreed with `harness`; landing pads agreed with `shin`
HP = [(-26., y, 24.) for y in (130, 185, 240, 295)] + [(-26., 98., 28.)]; HB = [(-26., 309., 14.), (-26., 309., 42.)]
frame += join([moved(cyl(4.6, -6.5, 0, .25, n=36), px(x, y, z, -1)) for x, y, z in HB])
frame -= join([moved(cyl(1.52, -7 if y > 300 else -4.4, 1, n=24) + turn([(0, .01), (1.85, .01), (1.5, -.35), (0, -.35)], 24).trim_by_plane((0, 0, 1), -5) if y > 0 else None, px(x, y, z, -1)) for x, y, z in HP + HB])
frame -= join([moved(ring(4.5, 4.8, -.12, 1), px(x, y, z, -1)) for x, y, z in HP])       # edge of the spot face
LP = [px(-26., 80., z, -1) for z in (15., 41.)]; frame -= join([moved(cyl(5.2, -1.2, 1, n=40), t) for t in LP])
# ---------------------------------------------------------------- milled seat and two tapped bosses for the cable clamp of `leads` on the rear edge of the front flange
frame += join([cyl(3.3, 11, 24.5, x=24., y=y, n=36) for y in (58., 78.)])
frame -= (Manifold.cube((14, 25.8, 6)).translate((-7, -12.9, -6)).rotate((-11.8, 0, 0)).translate((24., 68., 13.5))) + join([cyl(1.52, 8, 21.2, x=24., y=y, n=24) for y in (58., 78.)])
# ---------------------------------------------------------------- split clamp ear at 155 deg, grown out of the end of the neck
AE = 155.2; ear = ext(soft(rect(41.5, 55, -7, 7), 2.), zc[0], zc[1], .4).rotate((0, 0, AE)); frame += ear - cyl(40.02, 0, 60, n=160)
frame -= box(38, 60, -.5, .5, 0, 56).rotate((0, 0, AE))
PS = [at(rz=AE)@at(x=51.0, z=z)@at(rx=-90) for z in (24.7, 31.1)]                      # pinch screw axis = +y of the ear frame
for t in PS: frame -= moved(cyl(1.7, 0, 20, n=24) + cyl(1.52, -20, .1, n=24) + cyl(2.9, 5.5, 20, n=32), t)
# ---------------------------------------------------------------- 14 screws: hole 4.02, counterbore to a spot face
hole = cyl(2.01, 38, 50, n=32) + cyl(3.35, 44.72, 62, n=36) + turn([(0, 44.8), (2.3, 44.8), (2.01, 44.4), (0, 44.4)], 32)
frame -= join([moved(hole, at(rz=a)@at(z=B['z'], ry=90)) for a in B['angles']])
for x in (-18., 18.):
    for y in nodes: frame -= cyl(2.4, 20, 36, x=x, y=y, n=32)
# ---------------------------------------------------------------- carbon shell on the front flange: narrow at the knee, full over the drives, a raised spine down the middle
sm = lambda t: min(1, max(0, t))**2*(3 - 2*min(1, max(0, t)))
def fd(y): t = min(1, max(0, (y - 90)/240)); return 3.4 + 6.4*max(0, math.sin(PI*t**.8))**1.15
def fw(y): return 17.5 + 4.9*sm((y - 98)/62) - 3.9*sm((y - 268)/56)
def fsec(y, v):                                                                       # v 0..1 across; (stand-off, z)
    f = PI*v; c = math.cos(f); z = -fw(y)*math.copysign(abs(c)**.86, c); t = abs(z)/fw(y); sp = 3.2 + 4.0*sm((y - 105)/90) - 1.6*sm((y - 270)/50)
    return 1.0 + fd(y)*(1 - t**3.4)**.62*(1 - .10*t) + 1.0*(1 - sm((abs(z) - sp)/1.5))*sm((y - 102)/14)*sm((322 - y)/14), M + z
def between(P, Q):                                                                    # closed solid between two grids of points
    ny, nv = P.shape[:2]; V = np.vstack([P.reshape(-1, 3), Q.reshape(-1, 3)]); N = ny*nv; I = np.arange(N).reshape(ny, nv); F = []
    q4 = lambda a, b, c, d: F.extend(np.c_[np.r_[a, a], np.r_[b, c], np.r_[c, d]].tolist())
    a, b, c, d = (q.ravel() for q in (I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:])); q4(a, b, c, d); q4(a + N, d + N, c + N, b + N)
    loop = np.r_[I[:, 0], I[-1, 1:], I[::-1, -1][1:], I[0, ::-1][1:-1]]; nx = np.roll(loop, -1); q4(nx, loop, loop + N, nx + N)
    m = mesh(V, F); m = m if m.volume() > 0 else mesh(V, [f[::-1] for f in F]); return m, (V[loop] + V[loop + N])/2
def shell(sec, y0, y1, t=1.2, ny=116, nv=74):
    ys = np.linspace(y0, y1, ny); vs = np.linspace(0, 1, nv); P = np.array([[(wid(y) + sec(y, v)[0], y, sec(y, v)[1]) for v in vs] for y in ys])
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=2)[..., None]; n *= np.sign(n[ny//2, nv//2, 0])
    Q = P - n*t; Q[:, :, 0] = np.maximum(Q[:, :, 0], np.array([wid(y) + .02 for y in ys])[:, None]); return between(P, Q)
def surf(sec, y, z): q = np.array([sec(y, v) for v in np.linspace(0, 1, 400)]); return wid(y) + float(np.interp(z, q[:, 1], q[:, 0]))
FY = [(111, 18.3), (111, 37.7), (212, 12.8), (212, 43.2), (310, 17), (310, 39)]
sh, edge = shell(fsec, 101, 322); xs = [surf(fsec, y, z) for y, z in FY]; Q_ = [px(x, y, z) for x, (y, z) in zip(xs, FY)]
sh -= join([moved(cyl(3.4, -9, 9, n=32), t) for t in Q_])
VENT = [(y, z) for y in np.arange(236, 282, 7.) for z in (13., 43.)]                    # in front of the upper flange slots: the drives breathe here
def vent(y, z, g=0.): c = CrossSection.hull(circle(1.5 + g, 0, -3.4, 16) + circle(1.5 + g, 0, 3.4, 16)).rotate(24 if z < M else -24); return xext(c.translate((y, z)), 24, 50)
closed = sh; sh -= join([vent(y, z) for y, z in VENT]); S.add('front shell, carbon', 'carbon', sh, why='guards the drives and gives the thigh its shape')
for k, z0 in ((0, 7.4), (1, 37.4)):
    f = box(26., 44, 231.5, 282.5, z0, z0 + 11.2, 2.) - closed; S.add('dust filter, ' + ('rear' if k == 0 else 'front'), 'foam', min(f.decompose(), key=lambda q: q.bounding_box()[0]), why='open foam behind the vents')
tr = sweep(edge[::2], .85, 8, closed=True) - sh; S.add('front shell edge trim', 'rubber', max(tr.decompose(), key=lambda q: q.volume()), why='keeps the cut carbon edge off the frame')
S.add('shell grommet cup', 'stainless', ring(2.02, 4.6, -.35, .35, .15) + ring(2.02, 3.38, -1.9, -.3), Q_, why='takes the stud load off the laminate')
S.add('quarter-turn stud', 'steel_black', turn([(0, 1.25), (3.1, 1.25), (3.5, .85), (3.5, .35), (2.0, .35), (2.0, -2.4), (0, -2.4)], 32) - box(-4, 4, -.55, .55, .6, 2), [t@at(rz=float(rng.normal(45, 5))) for t in Q_], saw=False, why='shell comes off by a quarter turn')
for j in (0, 2, 4):
    y = FY[j][0]; h = xs[j] - wid(y) - 1.9; S.add(f'shell receptacle, {h:.1f} high', 'al_grey', ring(1.6, 3.6, -.25*(j == 4), h, .2) + ring(3.0, 5.2, -.25*(j == 4), .8, .1), [px(wid(y), y, z) for z in (FY[j][1], FY[j+1][1])], why='receptacle of the quarter-turn stud, bonded to the flange')
skin = shell(lambda y, v: (fsec(y, v)[0] + .05, fsec(y, v)[1]), 101, 322, t=.6)[0] - sh
def onshell(txt, size, y, z=M): return text(txt, size, 60).rotate((0, 0, 90)).transform(np.array([[0, 0, 1, 0], [0, 1, 0, y], [-1, 0, 0, z]], float)) ^ skin
S.add('shell print', 'silk', onshell('KNEE 04', 9, 180) + onshell('K04-210', 3.2, 134) + onshell('RIGHT TO TURN 90\u00b0', 1.5, 302, 28), why='name, part number, how to open it')
# ---------------------------------------------------------------- knee cap: rubber on a carrier plate, one post on the collar and two on the neck
KC = spline([(30.2, 95), (32.6, 86), (38.8, 73), (46.2, 58), (51.6, 42), (53.6, 26), (52.4, 12)], 9)
nk = np.gradient(KC, axis=0); nk = np.c_[nk[:, 1], -nk[:, 0]]; nk /= np.linalg.norm(nk, axis=1)[:, None]; nk *= -1 if nk[len(nk)//2, 0] < 0 else 1
band = lambda a, b: poly(np.vstack([KC + nk*a, (KC + nk*b)[::-1]]))
kw = lambda y: float(np.interp(y, [12, 12.6, 14, 17, 22, 30, 45, 70, 97], [4.5, 6.2, 8.4, 10.6, 12.2, 13.2, 14.2, 15.2, 16.6]))      # half width: a spindle, as wide as the shell where they meet
yk = np.r_[np.linspace(11.9, 22, 14), np.linspace(24, 98, 24)]; carr = ext(band(0, 1.6), 5, 51) ^ xext(poly([(y, M - kw(y)) for y in yk] + [(y, M + kw(y)) for y in yk[::-1]]), 20, 70)
def kp(y): i = int(np.argmin(np.abs(KC[:, 1] - y))); return KC[i], math.degrees(math.atan2(nk[i][1], nk[i][0]))
kv = -np.cos(np.linspace(0, PI, 27)); ci = [k for k in range(len(KC))][:-1]
crown = lambda y, v: 1.62 + 3.7*(1 - abs(v)**3.2)**.5*min(1, .45 + (y - 12)/16)*min(1, .55 + (96 - y)/14)
pad = between(np.array([[(*(KC[k] + nk[k]*crown(KC[k, 1], v)), M + (kw(KC[k, 1]) - .9)*v) for v in kv] for k in ci]), np.array([[(*(KC[k] + nk[k]*1.6), M + (kw(KC[k, 1]) - .9)*v) for v in kv] for k in ci]))[0]
for y in np.linspace(22, 88, 12):                                                       # moulded chevrons, a smooth keel between
    q, a = kp(y); pad -= join([(ext([(-.55, 0), (.55, 0), (1.1, 3), (-1.1, 3)], 0, 14).translate((0, 0, 3.2)).rotate((0, 0, -90)).translate((4.0, 0, 0)).rotate((s_*16, 0, 0))).translate((0, 0, 0)) if s_ > 0 else ext([(-.55, 0), (.55, 0), (1.1, 3), (-1.1, 3)], 0, 14).translate((0, 0, -17.2)).rotate((0, 0, -90)).translate((4.0, 0, 0)).rotate((s_*16, 0, 0)) for s_ in (1, -1)]).rotate((0, 0, a)).translate((q[0], q[1], M))
pl, al = kp(20.5); T1 = at(pl[0], pl[1], 27.9)@at(rz=al)@at(ry=90); h1 = float(pl[0]) - 42.1
frame += moved(cyl(3.7, -h1 - 8, -h1, .3, n=40), T1) - cyl(41.5, 0, 60, n=160); frame -= moved(hole, at(rz=B['angles'][1])@at(z=B['z'], ry=90))
S.add('knee cap post, lower', 'al_grey', moved(ring(1.55, 3.3, -h1, .05), T1) - carr, why='carries the knee cap on the collar')
pu, au = kp(80); Pu = [at(pu[0], pu[1], z)@at(rz=au)@at(ry=90) for z in (22.9, 33.1)]; flank = ext(O + circle(3.3, 24, 78, 36), 0, 60)          # clear of the clamp screw of `leads`, which ends at z 20.4
S.add('knee cap post, upper', 'al_grey', max((moved(ring(1.55, 3.1, -16, .02), Pu[0]) - flank).decompose(), key=lambda q: q.volume()), [EYE, at(z=10.2)], why='carries the knee cap on the neck')
Tk = [t@at(z=1.6) for t in [T1] + Pu]; pad = max(pad.decompose(), key=lambda q: q.volume()) + join([moved(cyl(5.1, .03, 4.0, .6, n=48), t) for t in Tk])        # smooth boss round every screw
pad -= join([moved(cyl(3.0, -3, 9, n=36), t) for t in Tk]); carr -= join([moved(cyl(1.6, -6, 9, n=24), t) for t in Tk])
S.add('knee cap carrier plate', 'al_black', carr, why='takes the blow of a fall past the actuator'); S.add('knee cap pad', 'rubber', max(pad.decompose(), key=lambda q: q.volume()), why='the robot kneels on it')
S.add('knee cap screw cup', 'stainless', ring(1.6, 2.95, 0, 2.2, .15), Tk, why='steel seat; brings the head up level with the rubber')
S.add('knee cap screw', 'stainless', screw(3, 16, 'button'), [t@at(z=2.2)@at(rz=turnscrew()) for t in Tk[1:]], saw=False); S.add('knee cap screw, long', 'stainless', screw(3, 20, 'button'), [Tk[0]@at(z=2.2)@at(rz=turnscrew())], saw=False)
frame -= join([moved(cyl(1.55, -d, 0, n=20), t) for t, d in zip(Tk, (18.2, 14.1, 14.1))])
def mark(txt, size, x, y, rz, face): m = text(txt, size, .4).rotate((0, 0, rz)); m = m.translate((x, y, face - .12)) if face > M else m.rotate((0, 180, 0)).translate((x, y, face + .12)); return m
frame -= mark('K04-203', 2.9, 12.6, 338, 96, 52) + mark('7075-T6', 2.9, -12.6, 338, 84, 52) + mark('K04-203', 2.9, -12.6, 338, -84, 4) + mark('L=380', 2.9, 12.6, 338, -96, 4)
tick = [box(42.0 if a % 30 else 40.9, 43.0, -.09, .09, zc[1] - .12, 40).rotate((0, 0, a)) for a in range(190, 351, 5)]
frame -= join(tick) + join([moved(text(str(abs(270 - a)), 1.5, .4, -.12), at(41.9*cos(a + 2.1), 41.9*sin(a + 2.1), zc[1], rz=a + 90)) for a in (210, 240, 270, 300, 330)])
PL = [px(wid(330) + .0, 330, z)@at(rx=0) for z in (10.5, 45.5)]; frame -= join([moved(cyl(2.02, -4.6, 1, n=28) + turn([(0, 0), (2.5, 0), (2.0, -.5), (0, -.5)], 28), t) for t in PL])
S.add('blanking screw M4', 'stainless', (thread(4., -4.4, -.2) - cyl(1.15, -2.2, 0, n=6)), [t@at(rz=turnscrew()) for t in PL], saw=False, why='closes the holes of the lifting eye')
def guard(ys, sg, fr): q = np.array([(sg*(wid(y) - 2.), y, M + fr*(float(depth(y)) - .9)) for y in ys]); return q
for nm, sg, fr, y1 in (('front flange', 1, -1, 54.6), ('back flange', -1, 1, 68)):
    g = sweep(guard(np.linspace(37, y1, 22), sg, fr), 2.75, 14) - frame; S.add(f'edge guard, {nm}', 'rubber', max(g.decompose(), key=lambda q: q.volume()), why='cables cross the edge of the frame here')
lab = ext(O.offset(.09, JT.Round, 2., 24) - O, 16.5, 39.5) ^ box(5, 40, 325.6, 336.6, 0, 56); lab = max(lab.decompose(), key=lambda q: q.volume()); S.add('serial label', 'label', lab, why='part and serial number')
ink = ext(O.offset(.12, JT.Round, 2., 24) - O.offset(.09, JT.Round, 2., 24), 16.5, 39.5); proj = lambda c, y: c.rotate((0, 90, 0)).rotate((0, 0, 0)).translate((0, y, M))
flat = lambda t: t.rotate((0, 0, 0)).transform(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, M]], float))       # text runs along -z, reads from +x
S.add('serial label print', 'plastic_black', (flat(text('LEG K04-200  SN 004', 1.7, 40).translate((0, 333.6, 0))) + flat(text('hip to knee 380 mm', 1.2, 40).translate((0, 330.9, 0))) + flat(join([box(x, x + w, 326.8, 329.2, 0, 40) for x, w in zip(np.arange(-9, 9, .75), rng.choice([.2, .35, .5], 24))]))) ^ ink)
S.add('pinch screw paint mark', 'paint_mark', box(-.6, .5, 1.45, 2.2, 3.0, 3.07), [t@at(z=5.5)@at(rz=q) for t, q in zip(PS, (35, 160))])
S.add('hip sleeve', 'al_grey', turn([(10, 14), (13, 14), (13, 17), (12, 18.5), (12, 37.5), (13, 39), (13, 42), (10, 42)], 80).translate((0, 380, 0)), why='keeps the two inner rings apart')
S.add('axle dust plug', 'plastic_black', turn([(0, 1.1), (7.4, 1.1), (7.6, 1.3), (7.6, 1.4), (6.0, 1.4), (5.9, 5), (5.2, 5.5), (0, 5.5)], 48) - text('04', 4, .5, .9).mirror((1, 0, 0)), F0 := [at(0, 380, 0), at(0, 380, 56, rx=180)], why='closes the hollow axle')
S.add('frame', 'al_clear', frame.simplify(.003) if hasattr(frame, 'simplify') else frame, why='carries hip to knee; one part, milled from 7075 plate')
# ---------------------------------------------------------------- collar screws
S.add('shoulder screw M3, shoulder 4 x 8', 'steel_black', screw(3, 3.5, 'low', (4, 8)), [at(rz=a)@at(x=45.02, z=B['z'], ry=90)@at(rz=turnscrew()) for a in B['angles']], saw=False, why='shoulder carries the shear, thread only clamps')
S.add('collar screw washer', 'stainless', ring(2.05, 3.2, 0, .3, .06), outward(14, 44.72, B['z'], angles=B['angles']), why='spreads the head on the soft collar')
S.add('collar screw paint mark', 'paint_mark', box(-.55, .5, 1.35, 2.5, 1.2, 1.27, .2), [at(rz=a)@at(x=45.02, z=B['z'], ry=90)@at(rz=float(rng.uniform(0, 360))) for a in B['angles']], why='shows a screw that has turned')
S.add('pinch screw', 'steel_black', screw(3, 11.5, 'socket'), [t@at(z=5.5)@at(rz=turnscrew()) for t in PS], saw=False, why='closes the split collar on the 14 ears')
S.add('strike pad', 'stainless', cyl(5.2, -1.2, 0, .25, n=40), LP, why='the shin buffers land here at full flexion')
# ---------------------------------------------------------------- bays: threaded inserts
ins = ring(1.52, 2.4, 0, 3.9, .15, 32) - box(-.3, .3, -3, -2.05, 2.9, 5) - box(-.3, .3, 2.05, 3, 2.9, 5)
S.add('thread insert M3, bay side', 'steel_plain', ins, [at(x, y, z0, rx=r) for x in (-18., 18.) for y in nodes for z0, r in ((27.9, 180), (28.1, 0))], why='steel thread for the module screws')
# ---------------------------------------------------------------- hip: two 20 x 32 x 7 bearings, spacers, seals, cover rings, hollow axle
F = [at(0, 380, 0), at(0, 380, 56, rx=180)]
for k, (mat, m, Tb, sw) in bearing(20, 32, 7, 13).items(): S.add(f'hip bearing 61804 {k}', mat, m, [f@at(z=7)@t for f in F for t in Tb], sw)
S.add('hip axle, hollow', 'ti', turn([(6.5, 1.4), (9.6, 1.4), (10, 1.8), (10, 2.2), (9.5, 2.2), (9.5, 3.28), (10, 3.28), (10, 52.72), (9.5, 52.72), (9.5, 53.8), (10, 53.8), (10, 54.2), (9.6, 54.6), (6.5, 54.6), (6, 54.1), (6, 1.9)], 96).translate((0, 380, 0)), saw=False, why='hip axis; hollow for weight')
S.add('axle circlip', 'spring_steel', circlip(20, 1.05).translate((0, 0, 2.22)), [F[0]@at(rz=70), F[1]@at(rz=-55)], saw=False, why='holds the axle')
S.add('axle spacer', 'steel_ground', ring(10, 12, 3.28, 7, .2), F, why='from the circlip to the inner ring; the seal runs on it')
S.add('axle seal', 'rubber', turn([(12.0, 4.6), (12.5, 4.5), (13.2, 5.2), (14.6, 5.2), (14.6, 4.2), (15.95, 4.2), (15.95, 6.9), (14.6, 6.9), (14.6, 6.2), (13., 6.2), (12.3, 5.4)], 96), F, why='keeps dust out of the hip bearing')
cov = ext(circle(20.6, n=96) - circle(12.5, n=80), 3.0, 4.0, .2); cov -= join([(cyl(1.1, 0, 9, n=20) + turn([(0, 2.9), (2.0, 2.9), (1.0, 3.9), (0, 3.9)], 24)).translate((18.6*cos(a), 18.6*sin(a), 0)) for a in range(30, 390, 60)])
S.add('hip bearing cover ring', 'al_black', cov, F, why='clamps the outer ring of the bearing')
S.add('cover ring screw M2', 'steel_black', screw(2, 6, 'csk'), [f@at(18.6*cos(a), 18.6*sin(a), 3.0, rx=180)@at(rz=turnscrew()) for f in F for a in range(30, 390, 60)], saw=False)
S.save()
if os.environ.get('TRI'): print(sorted([(len(q[2].to_mesh().tri_verts), q[0]) for q in S.P])[-10:])
