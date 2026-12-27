#!/usr/bin/env python
"""Knee actuator, parametric CAD.   python cad/actuator.py [--quick]
Reads ../design.json (or $KNEE_DESIGN), writes cad/out/ (or $KNEE_OUT): STEP, page.glb, masses.json, section.png.
Layout(design).problems() lists what does not fit, without building a solid.  mm, g.  z = 0 rear face, output at +z.
Everything is derived in Layout; build(L) makes the solids; nothing else holds a dimension of the main chain."""
import os; os.environ.setdefault('OMP_NUM_THREADS', '1')
import sys, json, math, time, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'analysis', 'em')]
import numpy as np
from build123d import (Vector, Wire, Edge, Face, Solid, Compound, Location, Axis, Plane, GeomType, export_step)
import involute as iv
PI, TAU = math.pi, 2*math.pi
RHO = dict(al=2.81, steel=7.85, ti=4.43, cofe=8.12, lowc=7.87, mag=7.60, fr4=1.9, brg=7.81, bronze=8.8, ptfe=2.15, cu=8.96, ferrite=3.7)  # g/cm3

# ---------------------------------------------------------------- bearing tables: bore, OD, width, mass g, C kN, C0 kN
# source: see parts.csv.  Masses marked * are computed from ring + ball volume, not catalogue.
# last column: P = published by the maker (SKF page opened); L = distributor listing seen as a search excerpt, page not opened; A = assumed: size is a standard series, mass from drawn volume, ratings scaled from a listed neighbour
DG = [('618/5', 5, 11, 3, 1.2, 'A'), ('618/6', 6, 13, 3.5, 2.0, 'A'), ('618/7', 7, 14, 3.5, 2.2, 'A'), ('618/8', 8, 16, 4, 3.3, 'P'), ('618/9', 9, 17, 4, 3.4, 'A'), ('W 61700', 10, 15, 3, 1.3, 'P'), ('61701', 12, 18, 4, 2.6, 'A'), ('61702', 15, 21, 4, 3.6, 'A'), ('61703', 17, 23, 4, 4.0, 'A'),
      ('61704', 20, 27, 4, 6.3, 'P'), ('61705', 25, 32, 4, 7.1, 'A'), ('61706', 30, 37, 4, 8.4, 'A'), ('61707', 35, 44, 5, 14.5, 'A'), ('61708', 40, 50, 6, 23., 'A')]
XR = [('CRBT 305 A', 30, 41, 5, 21, 1.6, 2.0, 'A'), ('CRBT 405 A', 40, 51, 5, 27, 1.9, 2.6, 'A'), ('CRBT 505 A', 50, 61, 5, 32.3, 2.28, 3.20, 'L'), ('CRBS 508 V UU', 50, 66, 8, 84, 6.93, 9.80, 'L'), ('CRBS 608 V UU', 60, 76, 8, 94, 7.60, 11.70, 'L'), ('CRBS 708 V UU', 70, 86, 8, 108, 8.3, 13.4, 'A'), ('CRBS 808 V UU', 80, 96, 8, 122, 9.0, 15.1, 'A')]
NK = [(4, 7, 10), (5, 8, 10), (6, 9, 10), (7, 10, 10), (8, 11, 10), (8, 12, 10), (10, 14, 8), (10, 14, 10), (12, 16, 8), (12, 16, 10), (13, 17, 10), (14, 18, 10), (15, 19, 10), (16, 20, 10), (17, 21, 10), (18, 22, 10)]   # K d x D x B cages, sizes to be confirmed
SCREW = {2.: 1.6e3, 2.5: 2.6e3, 3.: 3.9e3, 4.: 6.8e3, 5.: 11.1e3, 6.: 15.7e3}  # preload N, class 12.9, 0.9 Rp0.2 combined, thread friction 0.12 (computed)
MU = .15                                                                 # dry, degreased steel on aluminium (assumed)
def dg(bore):  return min((b for b in DG if b[1] >= bore), key=lambda b: b[1])
def nk(Dmax, b):
    q = [k for k in NK if k[1] <= Dmax + 1e-6 and k[2] <= b - .4]
    return max(q, key=lambda k: (k[0], k[2])) if q else (max(3, math.floor(Dmax - 3)), math.floor(Dmax), math.floor(b - 1))
class B:                                                                 # one placed deep-groove or crossed-roller bearing
    def __init__(s, row, z): s.name, s.d, s.D, s.w, s.m = row[:5]; s.ri, s.ro, s.z0, s.z1 = s.d/2, s.D/2, z, z + s.w

class Layout:
    """All positions, from design.json.  Fixed choices (wall thicknesses, gaps, screw sizes) are the class attributes."""
    cover_t = 1.2; ax = .5; gap = .4; web_t = 1.1; hub_t = 1.6; tp1 = 2.0; tp1f = 2.0; tp2 = 3.0; boss2 = .5; bulk = 3.0; fl2 = 2.0; neck_t = .8
    wall = 1.2; backlash = .042; lip = 1.2; out_t = 2.0; tube_ro = 2.0; tube_ri = 1.5
    def __init__(s, d):
        from motor import coil
        s.d = d; s.warn = []; ld = d.get('loads', {}); s.T = ld.get('peak_Nm', 145.); s.Tshock = ld.get('shock_Nm', 2*s.T); s.Fr = ld.get('radial_N', 2000.); s.Mt = ld.get('tilt_Nm', 60.)
        m = d['motor']; g = s.g = m['g']; k = 1e3; s.L = m['L']*k; s.ff = m.get('fill', .5)
        if g['outrunner']: raise SystemExit('this CAD is for the inner-rotor layout')
        s.Rs, s.Rso = g['Rsi']*k, g['Rso']*k; s.Rm = s.Rs - g['g']*k; s.Rmb = s.Rm - g['hm']*k; s.Rrb = s.Rmb - g['hry']*k
        s.ry = s.Rso - g['hsy']*k; s.rt = s.Rs + (g['ht'] + g['ht2'])*k; s.Q, s.p, s.bt, s.bo = g['Q'], g['p'], g['bt']*k, g['bo']*k
        c = coil(g, m['L']); s.end = c['axial_end']*k
        # gears
        pr = d['gear'].get('pareto_row', {}); same = pr.get('teeth') == ' / '.join('s{zs} p{zp} r{zr}'.format(**t) for t in d['gear']['stages']) and pr.get('module_mm') == '/'.join('%g' % t['m_mm'] for t in d['gear']['stages'])
        s.G = []; s.b = []; s.n = []
        for i, t in enumerate(d['gear']['stages']):
            pick = lambda key, col: t.get(key) or (float(pr[col].split('/')[i]) if same and pr.get(col) else None)
            s.G.append(iv.stage_geometry(t['m_mm'], t['zs'], t['zp'], t['zr'], pick('a_mm', 'centre_mm'), pick('xs', 'x_sun') or .5)); s.b.append(t['b_mm']); s.n.append(t['n'])
        A, C = s.G; s.K = [nk(2*(q['rfp'] - 1.2*2.25*q['m']) + .35, b) for q, b in zip(s.G, s.b)]
        s.Ro1, s.Ro2 = (q['rfr'] + float(g_.get('rim_mm') or max(1.6, 3.2*q['m'])) for q, g_ in zip(s.G, d['gear']['stages']))    # design.json gear.stages[i].rim_mm = steel outside the tooth roots;                    # ring wall rule of analysis/gear
        s.Rc = [min(q['a'] + K[0]/2 + 2.0, q['rar'] - .4) for q, K in zip(s.G, s.K)]
        P0 = lambda r: s.Fr + 2e3*s.Mt/((r[1] + r[2])/2); fit = [r for r in XR if r[1]/2 >= s.Rc[1] + .1 and r[2]/2 >= s.Ro2 + .2 + 1.2]
        if not fit: s.warn.append(f'no crossed-roller bearing in the table for ring 2 radius {s.Ro2:.1f} mm'); fit = XR[-1:]
        Dmax = d.get('envelope_mm', {}).get('d', 1e9); fit = [r for r in fit if r[2] + 4 <= Dmax + 1e-6] or fit                # 1 mm thread + 1 mm wall outside the bearing
        ok = [r for r in fit if r[6]*1e3/P0(r) >= 1.5]; q = min(ok, key=lambda r: r[4]) if ok else max(fit, key=lambda r: r[6]/P0(r)); s.xr = B(q, 0); s.xr_s0 = q[6]*1e3/P0(q); s.P0 = P0(q)
        if s.xr_s0 < 1.5: s.warn.append(f'output bearing static safety {s.xr_s0:.2f} < 1.5')
        s.sbore = max(2.6, min(3.0, A['rfs'] - 1.4) if A['rfs'] < 6 else A['rfs'] - max(1.6, 2.7*A['m']))   # hollow sun 1
        small = lambda t: [b for b in DG if b[1]/2 >= s.sbore + t]
        rb_ = min(small(1.6), key=lambda b: b[2]); fq = [b for b in small(.8) if b[1]/2 <= A['rfs'] - .05]
        if not fq: s.warn.append('sun 1 too small for a front bearing seat'); fq = small(.8)[:1]
        fb_ = min(fq, key=lambda b: b[2]); s.rear = B(rb_, 0); s.front = B(fb_, 0); s.jr = s.front.ri
        s.mid_b = B(dg(max(2*C['ras'] + .02, s.front.D + 3.2)), 0)
        s.s2bore = max(s.tube_ro + .8, C['rfs'] - 1.2*2.25*C['m'])
        # ---- axial chain, rear to front
        s.pcb = (s.cover_t + .4, s.cover_t + 1.2)
        s.rear = B(rb_, s.pcb[1] + .4); z = s.rear.z1 + .3; s.hub = (z, z + s.hub_t); s.web = (z - .8, z - .8 + s.web_t)
        s.c1r = (s.hub[1] + s.gap, s.hub[1] + s.gap + s.tp1); s.g1 = (s.c1r[1] + s.ax, s.c1r[1] + s.ax + s.b[0]); s.c1f = (s.g1[1] + s.ax, s.g1[1] + s.ax + s.tp1f)
        coil0 = 3.3; s.mz = [coil0 + s.end, coil0 + s.end + s.L]
        s.rs1 = min(s.Ro1 + 2.3, max(s.Rs - .15 - 2.4, s.Ro1 + 1.0))                        # ring 1 goes in through the stator bore: its screw flange must pass, its screw heads must clear its own body
        if s.rs1 < s.Ro1 + 2.3 - 1e-6: s.warn.append(f'ring 1 screw heads do not clear its body: gear.stages[0].rim_mm at most {s.Rs - 2.55 - 2.3 - A["rfr"]:.2f}')
        s.bk = [max(s.c1f[1] + s.gap, s.mz[1] + s.end + .5, s.mz[1] + 2.4 if s.rs1 + 2.4 > s.Rrb - .5 else 0)]
        if s.rs1 + 2.4 > s.rt - .3: s.warn.append('ring 1 screw flange runs under the end windings')
        if s.Rrb - s.Ro1 < .4: s.warn.append(f'ring 1 to rotor radial clearance {s.Rrb - s.Ro1:.2f} mm < 0.4')
        s.bk.append(s.bk[0] + s.bulk)
        slack = s.bk[0] - .5 - s.end - s.mz[1]
        if slack > 0: s.mz = [q + min(slack, .8) for q in s.mz]                             # room for the star point and lead-outs behind the coils
        s.mid_b = B(dg(max(2*C['ras'] + .02, s.front.D + 3.2)), s.bk[0] + .1); s.front = B(fb_, s.bk[0] - .4)
        s.f2 = (s.bk[1], s.bk[1] + s.fl2); s.c2r = (max(s.f2[1], s.mid_b.z1 + .9) + s.ax, 0); s.c2r = (s.c2r[0], s.c2r[0] + s.tp2)
        s.g2 = (s.c2r[1] + s.ax, s.c2r[1] + s.ax + s.b[1]); s.c2f = (s.g2[1] + s.ax, s.g2[1] + s.ax + s.tp2)
        s.xr = B((s.xr.name, s.xr.d, s.xr.D, s.xr.w, s.xr.m), s.c2f[0] + s.lip); s.out = (s.xr.z1 + .02, s.xr.z1 + .02 + s.out_t); s.len = s.out[1]
        # ---- radial
        s.Rh = max(s.Rso + s.wall, s.Ro2 + .25 + s.wall); s.Rr2 = max(s.Ro2 + .25, s.xr.ro - 1.7); s.Rh2 = s.Rr2 + s.wall; s.Rf = s.Ro2 - .7; s.Rlock = s.xr.ro + 1.0; s.OD = max(s.Rh, s.Rlock + 1.0); env = d.get('envelope_mm', {})
        if 2*s.OD > env.get('d', 1e9) + 1e-6: s.warn.append(f'diameter {2*s.OD:.1f} mm exceeds the {env["d"]} mm envelope')
        if s.len > max(env.get('l', 0), env.get('l_max', 70)) + 1e-6: s.warn.append(f'length {s.len:.1f} mm exceeds the envelope')
        s.rh = s.rear.ro + 2.0; s.er = (s.rh + .7, min(s.rh + 7.5, s.Rrb - 1.8)); s.pr = min(28.2, s.rt - .6); s.pscr = s.pr - 3.7
        if s.er[1] - s.er[0] < 2.5: s.warn.append('no room for the rotor encoder ring')
        s.rn = (s.Rf - s.neck_t, s.Rf)
        def bolts(r, sizes, nmax, step, what):                              # smallest screw that holds the shock torque by friction alone
            for q in sizes:
                n = math.ceil(s.Tshock*1e3/(MU*SCREW[q]*r)/step)*step
                if n <= nmax(q): return q, max(n, step*2 if step < 4 else step)
            s.warn.append(f'{what} screws at radius {r:.1f} mm slip below the {s.Tshock:.0f} N·m shock torque'); return q, nmax(q)//step*step
        s.c2mat = d['gear'].get('carrier2', '7075-T7351'); s.c2k = 'ti' if 'Ti' in s.c2mat else 'al'          # material of carrier 2
        s.r2s = min(s.rn[0] - 4.6, C['rar'] - 3.0); s.S2 = bolts(s.r2s, (3.,), lambda q: int(TAU*s.r2s/8.0), 2, 'ring 2'); s.ST = bolts(s.OD, (3.,), lambda q: 16, 2, 'thigh'); s.rbo = s.xr.ri - 5.0
        s.SO = bolts(s.rbo, (3., 4., 5., 6.), lambda q: 2*s.n[1], 2*s.n[1], 'shank'); s.n1s = s.S2[1]//2 if abs(s.rs1 - s.r2s) < 3.6 else 8; s.Rcov = s.Rso + .4; s.Rpad = min(s.Rcov + 2.6, s.OD); s.shear(ld)
        s.phi = [kin(q, n)[0] for q, n in zip(s.G, s.n)]

    def shear(s, ld):
        """Positive shear path at every torque joint, sized in analysis/structure/joints.py at 1.207 x shock torque and 1.5 x bearing loads, friction not counted. Goal 1.3."""
        sys.path.insert(0, ROOT + '/analysis/structure'); import joints as J
        s.Tj, s.Fj, s.Mj = ld.get('joint_Nm', round(1.207*s.Tshock)), ld.get('joint_radial_N', 1.5*s.Fr), ld.get('joint_tilt_Nm', 1.5*s.Mt); A, C = s.G
        # ring 2 dowels: in the free gaps between its screws, pressed into the flange from its rear, reamed together with the bulkhead
        q_ = s.S2[1]; odd = [i*TAU/q_ for i in range(1, q_, 2)]; rm = s.rn[0] - .6; s.DW = dict(d=3., r=s.r2s + 3.3, ang=[]); base = lambda: dict(ratio1=(A['zs'], A['zr']), ratio2=(C['zs'], C['zr']), OD=s.OD, rO=s.rbo, arm=(s.xr.z0 + s.xr.z1)/2 - s.zth, out=s.out_t, link=5., shank=5., ns1=s.n1s, rs1=s.rs1, ds1=2.5, ns2=q_, rs2=s.r2s, ds2=s.S2[0], e2=s.bulk - .2, f2=s.fl2, f1=1.8, rw=s.Rf, tw=s.bulk, n2=len(s.DW['ang']), r2=s.DW['r'], d2=s.DW['d'])
        s.zth = s.bk[0] + 2.9; run = lambda **k: J.run({**base(), **k}, s.Tj, s.Fj, s.Mj); of = lambda r, n: next(j['lowest'] for j in r['joints'] if j['name'] == n)
        for d_ in (3., 4., 5.):
            r_ = min(rm - d_/2, s.r2s + 5.); wall_ = math.dist(xy(s.r2s, PI/q_), xy(r_, 0)) - 2.85 - d_/2
            if wall_ < .7: continue
            for nd in sorted({len(odd)//2 if len(odd) % 2 == 0 else len(odd), len(odd)}):
                s.DW = dict(d=d_, r=r_, ang=[odd[int(i*len(odd)/nd)] for i in range(nd)])
                if of(run(), 'ring 2') >= 1.3: break
            else: continue
            break
        # thigh and shank: shoulder screws (4/M3, 5/M4, 6/M5, 8/M6); more of them first, then bigger
        def pick(what, m0, n0, ns, key):
            q = None
            for m in [k for k in J.SHOULDER if k >= m0]:
                for n in [n for n in ns if m > m0 or n >= n0]:
                    q = (m, n, *J.SHOULDER[m])
                    if of(run(**{'m' + key: m, 'n' + key: n, 'd' + key: q[2], 'e' + key: q[3]}), what) >= 1.3: return q
            return q
        m, n, d_, e_ = pick('thigh', s.ST[0], s.ST[1], range(6, 17, 2), 'T'); s.ST = (m, n); s.TS = dict(d=d_, e=e_); s.zth = s.bk[0] + .9 + d_/2; s.zpad = max(s.zth + d_/2 + 1.4, s.f2[1] + .3)
        m, n, d_, e_ = pick('shank', s.SO[0], s.SO[1], [2*s.n[1]], 'O'); s.SO = (m, n); s.OS = dict(d=d_, e=e_)
        s.J = run(cm=s.c2k, mT=s.ST[0], nT=s.ST[1], dT=s.TS['d'], eT=s.TS['e'], mO=s.SO[0], nO=s.SO[1], dO=s.OS['d'], eO=s.OS['e'])
        if not s.DW['ang']: s.warn.append('no room for the ring 2 shear dowels: the torque rests on its screws alone')
        for j in s.J['joints']:
            if j['lowest'] < 1.3: s.warn.append(f"{j['name']} joint: safety {j['lowest']:.2f} < 1.3 at {s.Tj:.0f} N·m and {s.Fj:.0f} N without friction")
        # stator: shrink fit, three teeth on a front stop ring, cover tabs behind it. Fit on diameter scales with the diameter (same temperature at which it lets go)
        s.fit = tuple(s.d['motor'].get('fit_mm') or [round(q*2*s.Rso, 3) for q in (1.6354e-3, 1.8970e-3)]); s.stop = dict(n=3, w=3.0, deep=round(.565*(s.Rso - s.ry), 2), long=1.2, ring=1.2, ri=s.Rso - 1.0, ang=[(round(i*s.Q/3) + .5)*TAU/s.Q for i in range(3)])
        ratio = (1 + A['zr']/A['zs'])*(1 + C['zr']/C['zs']); s.stop['torque_Nm'] = 1.56*s.T/ratio; s.stop['bearing_MPa'] = s.stop['torque_Nm']*1e3/(s.Rso - s.stop['deep']/2)/3/(s.stop['deep']*s.stop['long'])
        if s.stop['bearing_MPa'] > 250: s.warn.append(f"stator stop teeth: bearing {s.stop['bearing_MPa']:.0f} MPa > 250 with three sharing")
        s.aw = TAU/s.ST[1]*max(1, round(math.radians(30)*s.ST[1]/TAU))                                                                 # gauge wires leave between two thigh pads and run outside the housing
    def problems(s): return list(s.warn)

def kin(q, n, sun=0.):
    """Planet positions and the angle of every gear at sun angle `sun` (rad). Same convention as page/src/machine.js."""
    N = q['zs'] + q['zr']; car = sun*q['zs']/N; phi = [round(j*N/n)*TAU/N for j in range(n)]
    pl = lambda th, f: f + PI - (PI - q['zs']*(f - th))/q['zp']
    ring = phi[0] - (q['zp']*(phi[0] - pl(0, phi[0])) + PI)/q['zr']
    return phi, [(f + car, pl(sun, f + car)) for f in phi], ring, car

# ---------------------------------------------------------------- solids
V = lambda r, a, z=0: Vector(r*math.cos(a), r*math.sin(a), z)
xy = lambda r, a: (r*math.cos(a), r*math.sin(a))
up = lambda h: Vector(0, 0, h)
def circ(r, x=0, y=0, z=0): return Wire([Edge.make_circle(r, Plane((x, y, z)))])
def poly(P, z=0): return Wire.make_polygon([Vector(*p, z) for p in P], close=True)
def ex(outer, holes, z0, z1):
    f = Face(outer, holes or []); return Solid.extrude(f, up(z1 - z0)).moved(Location((0, 0, z0)))
def tube(r0, r1, z0, z1, x=0, y=0): return ex(circ(r1, x, y), [circ(r0, x, y)] if r0 > 0 else [], z0, z1)
def cyl(r, z0, z1, x=0, y=0): return ex(circ(r, x, y), [], z0, z1)
def rev(P):
    Q = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i-1]) > 1e-6]
    return Solid.revolve(Face(Wire.make_polygon([Vector(r, 0, z) for r, z in Q], close=True)), 360, Axis.Z)
def sector(r0, r1, a0, a1):
    e = [Edge.make_line(V(r0, a0), V(r1, a0)), Edge.make_three_point_arc(V(r1, a0), V(r1, (a0+a1)/2), V(r1, a1)), Edge.make_line(V(r1, a1), V(r0, a1)), Edge.make_three_point_arc(V(r0, a1), V(r0, (a0+a1)/2), V(r0, a0))]
    return Wire(e)
def one(x):
    s = x.solids() if hasattr(x, 'solids') else x; return s[0] if len(s) == 1 else Compound(list(s))
def sane(f, a, b, lo, hi, what):
    """Booleans can silently lose a body. Check the volume against its bounds; if it is off, go one tool at a time; if it still is, stop."""
    r = one(f(a, b)); ok = lambda x, l, h: l - 2e-3*abs(h) <= x.volume <= h*1.002 + 1e-6
    if ok(r, lo(a, b), hi(a, b)): return r
    r = a
    for t in b:
        q = one(f(r, [t]))
        if not ok(q, lo(r, [t]), hi(r, [t])): raise RuntimeError(f'{what} lost material: {r.volume:.1f} mm3 became {q.volume:.1f}')
        r = q
    return r
vol = lambda b: sum(q.volume for q in b)
def cut(a, *b): b = [q for q in b if q]; return sane(lambda x, t: x.cut(*t), a, b, lambda x, t: max(0, x.volume - vol(t)), lambda x, t: x.volume, 'cut') if b else a
def fuse(a, *b): return sane(lambda x, t: x.fuse(*t), a, list(b), lambda x, t: max(x.volume, *(q.volume for q in t)), lambda x, t: x.volume + vol(t), 'fuse')
def polar(n, a0=0): return [a0 + i*TAU/n for i in range(n)]
def gear_wire(z, m, x, ra, inner=False, thin=0., rot=0.):
    A, F, g = (iv.internal if inner else iv.external)(z, m, x, ra, thin, 7); E = []; sg = 1 if inner else -1
    for k in range(z):
        c = 2*g*(k + (.5 if inner else 0)) + rot; P = lambda L, s: [V(q, c + s*h) for q, h in L]
        nxt = c + 2*g; a, f = P(A, -1), P(F, -1); a2, f2 = P(A, 1), P(F, 1)
        if not inner:      # root fillet .. flank .. tip .. flank .. root fillet .. root land
            E += [Edge.make_spline(a), Edge.make_spline(f), Edge.make_three_point_arc(f[-1], V(F[-1][0], c), f2[-1]), Edge.make_spline(f2[::-1]), Edge.make_spline(a2[::-1]), Edge.make_three_point_arc(a2[0], V(A[0][0], c + g), V(A[0][0], nxt - A[0][1]))]
        else:              # tip land .. flank .. fillet .. root .. fillet .. flank, land to the next space
            E += [Edge.make_spline(f[::-1]), Edge.make_spline(a[::-1]), Edge.make_three_point_arc(a[0], V(A[0][0], c), a2[0]), Edge.make_spline(a2), Edge.make_spline(f2), Edge.make_three_point_arc(f2[-1], V(F[-1][0], c + g), V(F[-1][0], nxt - F[-1][1]))]
    return Wire(E)
def screw(d, l, head, x=0, y=0, z=0, down=True, csk=False, r=None):
    """Plain-shank screw: head top at z, shank along -z (down) or +z."""
    hd, hk = head; s = -1 if down else 1; P = [(0, 0), (hd/2, 0), (d/2, s*hk), (d/2, s*l), (0, s*l)] if csk else [(0, 0), (hd/2, 0), (hd/2, s*hk), (d/2, s*hk), (d/2, s*(hk+l)), (0, s*(hk+l))]
    return rev(P).moved(Location((x, y, z)))
def radial(shape, ang, z): return shape.moved(Location((0, 0, z), (0, 90, 0))).rotate(Axis.Z, math.degrees(ang))   # local +z -> outward
def balls(b, n, f=.30):
    r = (b.ri + b.ro)/2; q = min((b.ro - b.ri)*f, b.w*.38); zc = (b.z0 + b.z1)/2; s = Solid.make_sphere(q); return [s.moved(Location(V(r, a, zc))) for a in polar(n)], q
def bearing(b, n=11):
    r = (b.ri + b.ro)/2; S, q = balls(b, n); t = (b.ro - b.ri - 1.35*q)/2; g = q*.32
    zc = (b.z0 + b.z1)/2; h = math.sqrt(q*q - (r - b.ri - t)**2) if q > r - b.ri - t else .1; e = b.ri + t; o = b.ro - t
    dd = min(h, b.w/2 - .25); deep = r - q - .01; do = r + q + .01
    return rev([(b.ri, b.z0), (e, b.z0), (e, zc - dd), (deep, zc - dd*.25), (deep, zc + dd*.25), (e, zc + dd), (e, b.z1), (b.ri, b.z1)]), \
           rev([(b.ro, b.z0), (b.ro, b.z1), (o, b.z1), (o, zc + dd), (do, zc + dd*.25), (do, zc - dd*.25), (o, zc - dd), (o, b.z0)]), S
def phases(Q, p): return [[0, 2, 1, 0, 2, 1][int((((k*p*TAU/Q) % TAU) + 1e-9)//(PI/3)) % 6] for k in range(Q)]

class Part:
    """node = page part it belongs to; m = catalogue mass per piece when bought; n = pieces inside `solids`."""
    def __init__(s, id, name, node, solids, rho, body='fixed', mass=None, n=1, src='CAD volume x density', tol=.08, ang=.45, group='structure'):
        s.id, s.name, s.node, s.S, s.rho, s.body, s.mass, s.n, s.src, s.tol, s.ang, s.group = id, name, node, solids if isinstance(solids, list) else [solids], rho, body, mass, n, src, tol, ang, group

M25 = (2.5, (4.5, 1.4)); HEAD = {2: (3.8, 1.2), 2.5: (4.7, 1.4), 3: (5.6, 1.7), 4: (7.0, 4.0)}
def build(L, detail=True):
    P = []; add = lambda *a, **k: P.append(Part(*a, **k)); A, C = L.G; th = L.backlash/2; n1, n2 = L.n; ph1, pl1, rg1, _ = kin(A, n1); ph2, pl2, rg2, _ = kin(C, n2)
    # ===== housing (one 7075 piece with the bulkhead; the page shows the bulkhead as "plate")
    R, Rh, mb, xr = L.OD, L.Rh, L.mid_b, L.xr; zf = L.bk[1]; zt = L.out[1]
    H = rev([(L.Rcov, 0), (Rh, 0), (Rh, L.f2[1] - .6), (L.Rh2, L.f2[1] + .8), (L.Rh2, xr.z0 - 3.5), (R, xr.z0 - 1), (R, zt), (L.Rlock, zt), (L.Rlock, xr.z1), (xr.ro, xr.z1), (xr.ro, xr.z0), (L.Rr2, xr.z0), (L.Rr2, L.bk[1]), (min(L.Rf + 1.6, L.Rr2), L.bk[1]), (min(L.Rf + 1.6, L.Rr2), L.f2[1]), (L.Rf + .01, L.f2[1]), (L.Rf + .01, L.bk[0]), (L.Rso, L.bk[0]), (L.Rso, L.cover_t), (L.Rcov, L.cover_t)])
    nT, nC = L.ST[1], 6; TS = L.TS; zth = L.zth; hp_ = max(.115, (TS['d']/2 + 1.8)/R); rp2 = max(L.Rf + 1.6, L.Ro2 + .3); pads = [ex(sector(L.Rf + .5, R, a - hp_, a + hp_), [], L.bk[0], L.f2[1] + .3) for a in polar(nT, PI/nT)] + [ex(sector(rp2, R, a - hp_, a + hp_), [], L.f2[1] + .2, L.zpad) for a in polar(nT, PI/nT) if L.zpad > L.f2[1] + .35] + ([ex(sector(L.Rcov + .3, L.Rpad, a - .09, a + .09), [], 0, 4.3) for a in polar(nC)] if L.Rpad > Rh + .02 else [])          # a wall already out to the pad radius needs no pads
    so = L.stop; zs = L.mz[1]; stop = [tube(so['ri'], L.Rso + .02, zs, zs + so['ring'])] + [Solid.make_box(so['deep'] + .02, so['w'], so['long'] + .02, Plane((L.Rso - so['deep'], -so['w']/2, zs - so['long']))).rotate(Axis.Z, math.degrees(a)) for a in so['ang']]
    ribs = [ex(sector(Rh - .05, min(Rh + .45, R - .1), L.aw + q*2.0/Rh - .4/Rh, L.aw + q*2.0/Rh + .4/Rh), [], 6.0, L.bk[0]) for q in (-1, 1)] if R - Rh > .3 else []          # gauge-wire channel
    H = fuse(H, *pads, *stop, *ribs); ch = rev([(0, R - TS['e']), (TS['d']/2, R - TS['e']), (TS['d']/2, R + 1), (0, R + 1)])
    drill = [radial(cyl(L.ST[0]/2, L.Rf + 1.0, R + 1), a, zth) for a in polar(nT, PI/nT)] + [radial(ch, a, zth) for a in polar(nT, PI/nT)] + [radial(rev([(0, L.Rcov - .5), (1.0, L.Rcov - .5), (1.0, L.Rpad - 1.15), (1.93, L.Rpad), (1.93, R + 3), (0, R + 3)]), a, 1.95) for a in polar(nC)]          # 1.93, not 1.95: a countersink that just touches the rear face makes a solid the CAD kernel calls invalid
    exit_ = Solid.make_box(8, 9, 2.6, Plane((L.Rso - 2, -4.5, L.cover_t + .5))).rotate(Axis.Z, math.degrees(L.aw)); wire = radial(cyl(1.1, L.Rr2 - 1, R + 1), L.aw, max(L.f2[1], L.zpad - 1) + 1.9)
    H = cut(H, *drill, exit_, wire); add('housing', 'Housing, one piece with the bulkhead', 'housing', H, RHO['al'], group='structure', tol=.08)
    # bulkhead disc
    rb = mb.ro; bz = max(L.bk[1], mb.z1 + .8); nk1 = L.n1s; k8 = polar(nk1, PI/nk1 if nk1 == 8 else 0); mid8 = polar(nk1, 0 if nk1 == 8 else PI/nk1); rs1 = L.rs1
    D = rev([(rb, L.bk[0]), (L.Rf + .01, L.bk[0]), (L.Rf + .01, L.bk[1]), (rb + 1.4, L.bk[1]), (rb + 1.4, bz), (rb - 1.0, bz), (rb - 1.0, mb.z1), (rb, mb.z1)])
    r0, r1 = rb + 2.2, L.r2s - 2.8 if L.r2s - rs1 > 5 else min(L.r2s, rs1) - 2.6; a_ = PI/nk1 - 1.6*(2 if r1 > rs1 else 1)/((r0 + r1)/2)
    nS = L.S2[1]; f16 = polar(nS, PI/nS); rs2 = L.r2s; low = min(L.Ro1 - 1.3, A['rfr'] + .13)
    D = cut(D, *[cyl(1.25, L.bk[0] - 1, L.bk[1] + 1, *xy(rs1, a)) for a in k8], *[cyl(1.5, L.bk[0] - 1, L.bk[1] + 1, *xy(rs2, a)) for a in f16], *[cyl(L.DW['d']/2 + .004, L.bk[0] - 1, L.bk[1] + 1, *xy(L.DW['r'], a)) for a in L.DW['ang']],
            *([ex(sector(r0, r1, a - a_, a + a_), [], L.bk[1] - 1.7, L.bk[1] + 1) for a in mid8] if r1 - r0 > 2 else []), tube(low, L.Ro1 + .01, L.bk[0] - 1, L.bk[0] + .81))
    add('plate', 'Bulkhead (machined in one with the housing)', 'plate', D, RHO['al'], group='structure', tol=.08)
    # ===== rear cover with castellated bearing boss
    rr = L.rear; bo = rr.ro + 1.5; Cv = rev([(0, 0), (L.Rcov - .02, 0), (L.Rcov - .02, L.cover_t), (0, L.cover_t)]); fing = polar(3, PI/3)
    tabs = [ex(sector(L.Rso - 3.2, L.Rso - .02, a - .10, a + .10), [], L.cover_t - .1, 3.15) for a in polar(nC)]; tabs += [ex(sector(L.stop['ri'], L.Rso - .02, a - .10, a + .10), [], L.cover_t - .1, L.mz[0] - .1) for a in polar(nC)]; ledge = [ex(sector(rr.ro - 1.0, bo, a - .80, a + .80), [], L.cover_t - .1, rr.z0) for a in fing]; seat = [ex(sector(rr.ro + .005, bo, a - .80, a + .80), [], rr.z0 - .01, rr.z1) for a in fing]
    k4 = polar(4, PI/4); post = [cyl(1.6, L.cover_t - .1, L.pcb[0], *xy(L.pscr, a)) for a in k4]
    Cv = fuse(Cv, *tabs, *ledge, *seat, *post); Cv = cut(Cv, *[radial(cyl(1.0, L.Rso - 4, L.Rcov + 1), a, 1.95) for a in polar(nC)], *[ex(sector(L.pr - 1.2, L.Rso - 3.9, a + .13, a + TAU/nC - .13), [], .9, L.cover_t + .01) for a in polar(nC)], *[cyl(.8, .4, 3, *xy(L.pscr, a)) for a in k4])
    add('cover', 'Rear cover', 'cover', Cv, RHO['al'], group='structure', tol=.08)
    # ===== encoder board: one disc, bridges pass between the bearing fingers
    pr = L.pr; em = sum(L.er)/2; hole = [sector(rr.ro - 1.25, bo + .25, a - .86, a + .86) for a in fing]
    B0 = ex(circ(pr), hole + [circ(.85, *xy(L.pscr, a)) for a in k4], *L.pcb)
    zi = L.pcb[1]; ics = [Solid.make_box(3, 3, .9, Plane((-1.5, -1.5, zi))), Solid.make_box(5, 5, .9, Plane((em - 2.5, -2.5, zi))), Solid.make_box(4, 4, .9, Plane((-em - 5, 6, zi))), Solid.make_box(3, 3, .9, Plane((-em - 3, -9, zi))), Solid.make_box(6, 3, 1.0, Plane((em - 3, 9.0, zi)))]
    add('encoder', 'Sensor board', 'encoder', [B0] + ics, 2.05, group='electronics', src='CAD volume x 2.05 g/cm3 (FR4 + parts, assumed)')
    er = L.er; add('ring.rotor', 'Rotor encoder magnet ring', 'shaft', tube(*er, L.web[0] - 1.6, L.web[0]), 4.6, 'rotor', group='electronics', src='CAD volume x 4.6 g/cm3 (bonded ferrite on steel, assumed)')
    # ===== stator
    Q, tp = L.Q, TAU/L.Q; half = lambda r: math.asin(min(.98, L.bt/2/r)); op = lambda r: PI/Q - math.asin(min(.95, L.bo/2/r)); rt1 = L.Rs + L.g['ht']*1e3; E = []
    for k in range(Q):
        c = (k + .5)*tp; q = lambda r, a: V(r, c + a); pt = [q(L.ry, -tp/2), q(L.ry, -half(L.ry)), q(L.rt, -half(L.rt)), q(rt1, -op(rt1)), q(L.Rs, -op(L.Rs))]; ar = lambda r, a, b: Edge.make_three_point_arc(q(r, a), q(r, (a+b)/2), q(r, b))
        E += [ar(L.ry, -tp/2, -half(L.ry))] + [Edge.make_line(pt[i], pt[i+1]) for i in (1, 2, 3)] + [ar(L.Rs, -op(L.Rs), op(L.Rs)), Edge.make_line(q(L.Rs, op(L.Rs)), q(rt1, op(rt1))), Edge.make_line(q(rt1, op(rt1)), q(L.rt, half(L.rt))), Edge.make_line(q(L.rt, half(L.rt)), q(L.ry, half(L.ry))), ar(L.ry, half(L.ry), tp/2)]
    st = L.d['motor']['stat']; nt = [Solid.make_box(so['deep'] + 1.05, so['w'] + .06, so['long'] + 1.05, Plane((L.Rso - so['deep'] - .05, -so['w']/2 - .03, L.mz[1] - so['long'] - .05))).rotate(Axis.Z, math.degrees(a)) for a in so['ang']]      # notches in the first sheets for the stop teeth
    add('stator', 'Stator core', 'stator', cut(ex(circ(L.Rso), [Wire(E)], *L.mz), *nt), .95*(8.12 if st == 'CoFe' else 7.65), group='motor', src='CAD volume x density x 0.95 stacking', tol=.03)
    # coils: envelope solids; copper mass from the same slot model as the field solver
    from motor import masses
    mm = masses(L.g, L.L/1e3, L.ff, st if st in ('CoFe', 'NO20', 'M270') else 'NO20', L.d['motor']['rot']); cu_g = mm['cu']*1e3
    zc = sum(L.mz)/2; r0, r1 = L.rt + .15, min(L.ry - .15, (L.ry - .1)*math.cos(PI/Q));                  # the block is flat, the yoke round: keep its outer corners 0.1 mm off the yoke
    hw = lambda r: r*math.tan(PI/Q) - .1; hi = L.bt/2 + .12; hz = L.L/2 + L.end - .15; hz0 = L.L/2 + .3
    def rr_(r, w, h):
        c = min(w, 1.6)*.55; X = [(w-c, -h), (w, -h+c), (w, h-c), (w-c, h), (-w+c, h), (-w, h-c), (-w, -h+c), (-w+c, -h)]; return Wire.make_polygon([Vector(r, t, zc + z) for t, z in X], close=True)
    coil = cut(Solid.make_loft([rr_(r0, hw(r0), hz), rr_(r1, hw(r1), hz)], True), Solid.make_box(r1 - r0 + 2, 2*hi, 2*hz0, Plane((r0 - 1, -hi, zc - hz0)))); pq = phases(Q, L.p)
    for f in range(3):
        S = [coil.rotate(Axis.Z, math.degrees((k + .5)*tp)) for k in range(Q) if pq[k] == f]
        add('coil' + 'ABC'[f], 'Winding, phase ' + 'ABC'[f], 'coil' + 'ABC'[f], S, None, mass=cu_g/Q, n=len(S), src=f'copper: analysis/em/motor.py masses(), fill {L.ff}', group='motor', tol=.1)
    # ===== rotor
    pp = PI/L.p; e = (1 - L.g['alpha'])*pp/2; gp = .02/L.Rmb; mag = lambda a, b: ex(sector(L.Rmb, L.Rm, a, b), [], *L.mz); hal = L.g['mag'] == 'halbach'
    m0, m1 = mag(e + gp, pp - e - gp), mag(-e + gp, e - gp) if hal else None; turn = lambda s, k: s.rotate(Axis.Z, math.degrees(k*pp))
    for id, nm, S in (('magN', 'Magnets, north facing the gap', [turn(m0, k) for k in range(0, 2*L.p, 2)]), ('magS', 'Magnets, south facing the gap', [turn(m0, k) for k in range(1, 2*L.p, 2)]), ('magX', 'Side magnets', [turn(m1, k) for k in range(2*L.p)] if hal else [])):
        if S: add(id, nm, id, S, RHO['mag'], 'rotor', n=len(S), group='motor', tol=.1)
    add('rotor', 'Rotor back iron', 'rotor', tube(L.Rrb, L.Rmb, L.mz[0] - .1, L.mz[1] + .1), 8.12 if L.d['motor'].get('rot') == 'CoFe' else RHO['lowc'], 'rotor', group='motor')
    h0, h1 = L.hub; w0, w1 = L.web; rh = L.rh; rim0 = L.Rrb - 1.3; rz = max(w0 + 4.5, L.mz[0] + 3.5); rz = rz if rim0 > L.Ro1 + .4 else min(rz, L.g1[0] - .4)
    W = rev([(rh, h0), (rh + 1.6, h0), (rh + 2.8, w0), (er[1] + .3, w0), (rim0, w0), (L.Rrb - .01, w0), (L.Rrb - .01, rz), (rim0, rz), (rim0, w1), (rh + 3.4, w1), (rh + 2.2, h1), (rh, h1)])
    dw = polar(3); W = cut(W, *[cyl(1.0, h0 - 1, h1 + 1, *xy(rh, a)) for a in dw]); add('shaft', 'Rotor web', 'shaft', W, RHO['al'], 'rotor', group='motor')
    # sun 1 shaft
    fb = L.front; zs0, zs1 = L.g1[0] - .3, L.g1[1] + .3; rj = L.rear.ri; sb = L.sbore; rn = A['rfs'] - .05
    S1 = ex(gear_wire(A['zs'], A['m'], A['xs'], A['ras'], thin=th), [circ(sb)], zs0, zs1)
    shaft = rev([(sb, rr.z0), (rj, rr.z0), (rj, rr.z1), (rj + 1.0, rr.z1), (rj + 1.0, h0), (rh - .005, h0), (rh - .005, h1), (rn + 1.0, h1), (rn, h1 + .8), (rn, zs0), (sb, zs0)]); jo = rev([(sb, zs1), (rn, zs1), (rn, fb.z0), (L.jr, fb.z0), (L.jr, fb.z1 - .2), (sb, fb.z1 - .2)])
    S1 = fuse(S1, shaft, jo); S1 = cut(S1, *[cyl(1.0, h0 - 1, h1 + 1, *xy(rh, a)) for a in dw]); add('stage1.sun', 'Sun gear 1 and rotor shaft', 'stage1.sun', S1, RHO['steel'], 'rotor', group='gears', tol=.06, ang=.9)
    add('dowel.web', 'Joint-line dowels, sun shaft to web', 'shaft', [cyl(1.0, h0, h1, *xy(rh, a)) for a in dw], RHO['steel'], 'rotor', n=3, group='fasteners')
    i, o, b = bearing(rr, 13); add('rbrg.in', 'Rotor bearing, rear, inner ring', 'rbrg.in', i, RHO['brg'], 'rotor', group='bearings'); add('rbrg.out', 'Rotor bearing, rear, outer ring', 'rbrg.out', o, RHO['brg'], group='bearings'); add('rbrg.balls', 'Rotor bearing, rear, balls', 'rbrg.balls', b, RHO['brg'], 'cage', group='bearings', tol=.2, ang=1.1)
    i, o, b = bearing(fb, 9); add('rbrg2.in', 'Rotor bearing, front, inner ring and balls', 'stage1.sun', [i] + b, RHO['brg'], 'rotor', group='bearings', tol=.2, ang=1.1); add('rbrg2.out', 'Rotor bearing, front, outer ring', 'stage1.carrier', o, RHO['brg'], 'carrier1', group='bearings')
    # ===== stage 1
    for j in range(n1):
        f, a = pl1[j]; x, y = A['a']*math.cos(f), A['a']*math.sin(f); g = ex(gear_wire(A['zp'], A['m'], A['xp'], A['rap'], thin=th), [circ(L.K[0][1]/2)], *L.g1)
        add(f'stage1.planet.{j}', 'Planet gear 1', f'stage1.planet.{j}', g.rotate(Axis.Z, math.degrees(a)).moved(Location((x, y, 0))), RHO['steel'], f'planet1.{j}', group='gears', tol=.06, ang=.9)
    Rg = L.Ro1; bz0 = L.bk[0]; g = ex(circ(Rg), [gear_wire(A['zr'], A['m'], A['xr'], A['rar'], True, th, rg1)], *L.g1); ri = A['rfr'] + .15
    g = fuse(g, rev([(ri, L.g1[1]), (Rg, L.g1[1]), (Rg, bz0 - 1.8), (rs1 + 2.4, bz0 - 1.8), (rs1 + 2.4, bz0), (Rg, bz0), (Rg, bz0 + .8), (max(low + .02, ri), bz0 + .8), (ri, bz0)]))
    g = cut(g, *[rev([(0, bz0 - 3), (2.4, bz0 - 3), (2.4, bz0 - 1.7), (1.3, bz0 - .55), (1.3, bz0 + .1), (0, bz0 + .1)]).moved(Location(V(rs1, a))) for a in k8], *[cyl(rs1*math.sin(PI/nk1) - 3.4, bz0 - 1.81, bz0 + .01, *xy(rs1 + 2.6, a)) for a in mid8]); add('stage1.ring', 'Ring gear 1', 'stage1.ring', g, RHO['steel'], group='gears', tol=.06, ang=.9)
    add('screw.ring1', 'M2.5x4 countersunk screws, ring 1', 'stage1.ring', [screw(2.5, 4.2, (4.5, 1.05), *xy(rs1, a), bz0 - 1.75, down=False, csk=True) for a in k8], RHO['steel'], n=nk1, group='fasteners', tol=.2, ang=1.1)
    def rcore(q, n):                                                                # inner radius of the posts: where two planet pockets leave at least 1.5 mm between them
        r0 = q['a']*(.93 if q is A else .84); return next((x for x in np.arange(r0, q['a']*1.3, .05) if math.dist(xy(q['a'], 0), xy(x, PI/n)) - q['rap'] - .55 >= .75), r0)
    def frame(q, K, n, zr, zf, rin, Rout, blind):                                  # one-piece carrier: two plates + posts, planets enter radially
        mids = [f + PI/n for f in kin(q, n)[0]]; w = [ex(circ(Rout), [circ(rin)], zr[0], zf[1])]; pk = [cyl(q['rap'] + .55, zr[1], zf[0], *xy(q['a'], f)) for f in kin(q, n)[0]]
        out = [ex(sector(q['a'], Rout + 3, f - .02, f + .02), [], zr[1], zf[0]) for f in kin(q, n)[0]]
        core = cyl(rcore(q, n), zr[1], zf[0])                             # posts only need the outer part of the gap
        pin = [cyl(K[0]/2 + .004, zr[0] + (.5 if blind == 'rear' else -1), zf[1] + (1 if blind == 'rear' else -.5), *xy(q['a'], f)) for f in kin(q, n)[0]]
        win = [ex(sector(q['a'], Rout + 3, f - q['rap']/q['a']*.985, f + q['rap']/q['a']*.985), [], zr[1], zf[0]) for f in kin(q, n)[0]]
        return w[0], pk + win + [core] + pin
    zr, zf_ = L.c1r, L.c1f; b0, ct = frame(A, L.K[0], n1, zr, zf_, fb.ro + .1, L.Rc[0], 'front'); sh = L.s2bore; rk = min(C['rfs'] - .15, mb.ri - .6); z2 = L.g2
    rp_ = (rcore(A, n1) + L.Rc[0])/2; hp = min(L.Rc[0] - rp_ - 1.2, math.dist(xy(A['a'], 0), xy(rp_, PI/n1)) - A['rap'] - .55 - 2.0)      # drill the posts hollow
    c1 = cut(b0, *ct, *([cyl(hp, zr[0] - 1, zf_[1] + 1, *xy(rp_, f + PI/n1)) for f in ph1] if hp > .8 else [])); hz1 = max(mb.z1 + .3, fb.z1 + 1.9)
    hubp = rev([(fb.ro, zf_[0]), (mb.ri + 1.4, zf_[0]), (mb.ri + 1.4, mb.z0), (mb.ri, mb.z0), (mb.ri, hz1), (rk, hz1 + 1.2), (rk, z2[0] - .3), (sh, z2[0] - .3), (sh, fb.z1 + 3.0), (fb.ro - 1.6, fb.z1 + 1.6), (fb.ro, fb.z1 + 1.6)])
    s2 = ex(gear_wire(C['zs'], C['m'], C['xs'], C['ras'], thin=th), [circ(sh)], z2[0] - .3, z2[1] + .1)
    c1 = cut(c1, cyl(fb.ro + .001, zf_[0] - .01, zf_[1] + .01)); c1 = fuse(c1, hubp)
    add('stage1.carrier', 'Carrier 1', 'stage1.carrier', c1, RHO['steel'], 'carrier1', group='gears'); add('stage2.sun', 'Sun gear 2 (one piece with carrier 1)', 'stage2.sun', s2, RHO['steel'], 'carrier1', group='gears', tol=.06, ang=.9)
    def pins(st, q, K, n, z0, z1, body):
        r = K[0]/2; add(f'{st}.pin', f'Planet pins {st[-1]}', f'{st}.carrier', [rev([(.7*r, z0 + .2), (.7*r + .2, z0), (r - .3, z0), (r, z0 + .3), (r, z1 - .3), (r - .3, z1), (.7*r + .2, z1), (.7*r, z1 - .2)]).moved(Location(V(q['a'], f))) for f in kin(q, n)[0]], RHO['steel'], body, n=n, group='gears', tol=.04, ang=.35)
        g_ = L.g1 if st == 'stage1' else L.g2; m_ = (g_[0] + g_[1])/2; dw_ = (K[1] - K[0])/2; Z = int(PI*(K[0] + dw_)/dw_*.55); rm = r + dw_/2
        for j, f in enumerate(kin(q, n)[0]):
            c = V(q['a'], f); S = [cyl(dw_/2 - .003, m_ - K[2]/2 + .8, m_ + K[2]/2 - .8, c.X + rm*math.cos(t), c.Y + rm*math.sin(t)) for t in polar(Z)] + [tube(r + .12*dw_, r + .88*dw_, m_ + s*(K[2]/2 - .4) - .35, m_ + s*(K[2]/2 - .4) + .35, c.X, c.Y) for s in (-1, 1)]
            add(f'{st}.needles.{j}', f'Needle cage K {K[0]}x{K[1]}x{K[2]}', f'{st}.planet.{j}', S, RHO['brg'], f'planet{st[-1]}.{j}', group='bearings', tol=.25, ang=1.2)
            W = [tube(r + .02, min(q['rfp'] - .3, K[1]/2 + 1.6), z - .15, z + .15, c.X, c.Y) for z in (g_[0] - .25, g_[1] + .25)]; add(f'{st}.washer.{j}', f'Thrust washers {st[-1]}', f'{st}.carrier', W, RHO['bronze'], body, n=2, group='gears', tol=.15, ang=.6)
    pins('stage1', A, L.K[0], n1, zr[0] + .1, zf_[1] - .5, 'carrier1')
    i, o, b = bearing(mb, 17); add('cbrg.in', 'Carrier 1 bearing, inner ring and balls', 'stage1.carrier', [i] + b, RHO['brg'], 'carrier1', group='bearings', tol=.2, ang=1.1); add('cbrg.out', 'Carrier 1 bearing, outer ring', 'plate', o, RHO['brg'], group='bearings')
    # ===== stage 2
    for j in range(n2):
        f, a = pl2[j]; x, y = C['a']*math.cos(f), C['a']*math.sin(f); g = ex(gear_wire(C['zp'], C['m'], C['xp'], C['rap'], thin=th), [circ(L.K[1][1]/2)], *L.g2)
        add(f'stage2.planet.{j}', 'Planet gear 2', f'stage2.planet.{j}', g.rotate(Axis.Z, math.degrees(a)).moved(Location((x, y, 0))), RHO['steel'], f'planet2.{j}', group='gears', tol=.06, ang=.9)
    rn0, rn1 = L.rn; F0, F1 = L.f2; g = ex(circ(L.Ro2), [gear_wire(C['zr'], C['m'], C['xr'], C['rar'], True, th, rg2)], *L.g2)
    nk_ = rev([(rs2 - 3.0, F0), (L.Rf, F0), (L.Rf, L.g2[0]), (rn0, L.g2[0]), (rn0, F1 + .6), (rn0 - .6, F1), (rs2 - 3.0, F1)])
    nk_ = cut(nk_, *[rev([(0, F0 - 1), (1.55, F0 - 1), (1.55, F1 - 1.4), (2.85, F1 - .1), (2.85, F1 + 1), (0, F1 + 1)]).moved(Location(V(rs2, a))) for a in f16], *[cyl(max(.8, PI*rs2/nS - 3.9), F0 - 1, F1 + 1, *xy(rs2 + .4, a)) for a in polar(nS) if all(abs((a - b + PI) % TAU - PI) > .02 for b in L.DW['ang'])], *[cyl(L.DW['d']/2, F0 - 1, F1 + .01, *xy(L.DW['r'], a)) for a in L.DW['ang']])
    if L.DW['ang']: add('dowel.ring2', 'Shear dowels, ring 2', 'stage2.ring', [cyl(L.DW['d']/2, L.bk[0] + .2, F1 - .05, *xy(L.DW['r'], a)) for a in L.DW['ang']], RHO['steel'], n=len(L.DW['ang']), group='fasteners', tol=.1, ang=.9)
    add('stage2.ring', 'Ring gear 2 with torque-sensing neck', 'stage2.ring', fuse(g, nk_), RHO['steel'], group='gears', tol=.06, ang=.9)
    add('screw.ring2', 'M3x5 countersunk screws, ring 2', 'stage2.ring', [screw(3, 4.8, (5.5, 1.35), *xy(rs2, a), F1 - .05, csk=True) for a in f16], RHO['steel'], n=nS, group='fasteners', tol=.2, ang=1.1)
    zg = (F1 + L.g2[0])/2; add('gauge', 'Strain gauges on the neck', 'stage2.ring', [ex(sector(L.Rf + .01, L.Rf + .09, a - .05, a + .05), [], zg - 1.4, zg + 1.4) for a in polar(4, PI/16)], 1.4, n=4, group='electronics')
    # carrier 2 = output carrier
    zr, zf2 = L.c2r, L.c2f; mids = [f + PI/n2 for f in ph2]; b0, ct = frame(C, L.K[1], n2, zr, zf2, max(C['ras'] + .9, min(mb.ro + 1.8, C['a'] - L.K[1][0]/2 - 1.54)), L.Rc[1], 'rear'); rs_ = xr.ri; oz = xr.z1 - .03; skin = L.tp2               # full thickness: 1.3 mm pockets here let the planet pins lean 11.6 um over the face (gear engineer, FE of this solid)
    b0 = fuse(b0, cyl(rs_ - 1.0, zf2[0], zf2[1]))
    rim = rev([(rs_ - 1.6, zf2[0]), (rs_ + 1.6, zf2[0]), (rs_ + 1.6, xr.z0), (rs_ - .005, xr.z0), (rs_ - .005, oz), (rs_ - 1.6, oz)]); rb_ = L.rbo; dM = L.SO[0]; dO, eO = L.OS['d'], L.OS['e']; dA = (dO/2 + 2.2)/rb_; ri_ = rb_ - 6.2
    boss = [cyl(dO/2 + 1.7, zf2[0], oz, *xy(rb_, m_ + s*dA)) for m_ in mids for s in (-1, 1)] + [cyl(3.0, zf2[0], oz, *xy(ri_, m_)) for m_ in mids]
    keep = [cyl(L.K[1][0]/2 + 1.8, zf2[0], zf2[1] + .1, *xy(C['a'], f)) for f in ph2]; pboss = [cyl(L.K[1][0]/2 + 1.8, zf2[0] + 1, min(zf2[1] + L.boss2, oz - .3), *xy(C['a'], f)) for f in ph2]          # thicker round the pins, forward into free space
    pocket = skin < L.tp2 - .05 and cut(ex(circ(rs_ - 1.7), [circ(4.0)], zf2[0] + skin, zf2[1] + .01), *keep, *[ex(sector(3, rs_, a - .035, a + .035), [], zf2[0], zf2[1] + 1) for a in polar(12, PI/12)])
    c2 = cut(b0, *ct, *([pocket] if pocket else [])); c2 = fuse(c2, rim, *boss, *pboss)
    c2 = cut(c2, *[cyl(dO/2, oz - eO, oz + 1, *xy(rb_, m_ + s*dA)) for m_ in mids for s in (-1, 1)], *[cyl(dM/2, zf2[0] + 1.2, oz + 1, *xy(rb_, m_ + s*dA)) for m_ in mids for s in (-1, 1)], *[cyl(1.5, zf2[0] + 1.2, oz + 1, *xy(ri_, m_)) for m_ in mids], *[cyl(L.K[1][0]/2 + .004, zr[0] + .5, oz + 1, *xy(C['a'], f)) for f in ph2], *[cyl(L.K[1][0]/2*.7, zr[0] - 1, zr[1], *xy(C['a'], f)) for f in ph2], cyl(L.tube_ro + .004, zf2[0] - 1, zf2[1] - 1))
    add('stage2.carrier', 'Carrier 2, output carrier', 'stage2.carrier', c2, RHO[L.c2k], 'output', group='structure', tol=.08)
    pins('stage2', C, L.K[1], n2, zr[0] + .5, min(zf2[1] + L.boss2, L.out[0] - .3), 'output')
    add('tube', 'Output-angle tube', 'stage2.carrier', tube(L.tube_ri, L.tube_ro, L.pcb[1] + 1.4, zf2[1] - 1), RHO['al'], 'output', group='electronics'); add('tube.magnet', 'Output-angle magnet', 'stage2.carrier', cyl(L.tube_ri - .02, L.pcb[1] + 1.4, L.pcb[1] + 3.4), RHO['mag'], 'output', group='electronics')
    add('tube.bush', 'PTFE steady ring, bonded to the tube, runs in the hollow sun', 'stage2.carrier', tube(L.tube_ro, sb - .03, rr.z0 + 1.0, rr.z0 + 3.0), RHO['ptfe'], 'output', group='electronics')
    # ===== output bearing: rollers crossed at 45 deg
    rm, zc = (xr.ri + xr.ro)/2, (xr.z0 + xr.z1)/2; q = 1.95; e = 2.8
    add('obrg.in', 'Output bearing, inner ring', 'obrg.in', rev([(xr.ri, xr.z0), (rm - .5, xr.z0), (rm - .5, zc - e + .6), (rm - e, zc), (rm - .5, zc + e - .6), (rm - .5, xr.z1), (xr.ri, xr.z1)]), RHO['brg'], 'output', group='bearings')
    add('obrg.out', 'Output bearing, outer ring', 'obrg.out', rev([(xr.ro, xr.z0), (xr.ro, xr.z1), (rm + .5, xr.z1), (rm + .5, zc + e - .6), (rm + e, zc), (rm + .5, zc - e + .6), (rm + .5, xr.z0)]), RHO['brg'], group='bearings')
    nR = int(TAU*rm/(2*q + .55)); r_ = Solid.make_cylinder(q, 2*q*.95, Plane((0, 0, -q*.95))); add('obrg.balls', 'Output bearing, crossed rollers', 'obrg.balls', [r_.rotate(Axis.Y, 45 if k % 2 else -45).moved(Location((rm, 0, zc))).rotate(Axis.Z, 360*k/nR) for k in range(nR)], RHO['brg'], 'cage', group='bearings', tol=.2, ang=1.1)
    # ===== front: output flange and lock ring
    wo = PI/n2 - max(dA + (dO/2 + 2.4)/rb_, 3.8/ri_)
    hs = [(rb_, m_ + s*dA, dO/2 + .1) for m_ in mids for s in (-1, 1)]
    O = rev([(ri_ - 3.8, L.out[0]), (rs_ + 1.9, L.out[0]), (rs_ + 1.9, L.out[1]), (ri_ - 3.8, L.out[1])]); O = cut(O, *[cyl(r, oz - 1, L.out[1] + 1, *xy(q_, a)) for q_, a, r in hs], *[rev([(0, oz - 1), (1.55, oz - 1), (1.55, L.out[1] - 1.45), (2.95, L.out[1] - .05), (2.95, L.out[1] + 1), (0, L.out[1] + 1)]).moved(Location(V(ri_, m_))) for m_ in mids], *[ex(sector(ri_ - 5, rs_ - 1.9, f - wo, f + wo), [], oz - 1, L.out[1] + 1) for f in ph2])
    add('output', 'Output flange, clamps the inner ring', 'output', O, RHO['al'], 'output', group='structure', tol=.08)
    add('screw.output', 'M3x8 countersunk screws, output flange', 'output', [screw(3, 8, (5.6, 1.5), *xy(ri_, m_), L.out[1] - .05, csk=True) for m_ in mids], RHO['steel'], 'output', n=n2, group='fasteners', tol=.2, ang=1.1)
    N = rev([(rm + 1.2, L.out[0]), (L.Rlock - .02, L.out[0]), (L.Rlock - .02, L.out[1]), (rm + 1.2, L.out[1])]); N = cut(N, *[cyl(.9, oz + .5, oz + 5, *xy(L.Rlock - 2.2, a)) for a in polar(6)])
    add('lock', 'Front lock ring, M%gx0.75' % (2*L.Rlock), 'housing', N, RHO['al'], group='structure', tol=.08)
    add('screw.cover', 'M2x3 countersunk screws, rear cover', 'cover', [radial(screw(2, min(4.0, L.Rpad - L.Rso + 2.6), (3.8, 1.15), 0, 0, L.Rpad - .03, csk=True), a, 1.95) for a in polar(nC)], RHO['steel'], n=nC, group='fasteners', tol=.2, ang=1.1)
    add('screw.pcb', 'M1.6x2 screws, sensor board', 'encoder', [screw(1.6, 1.8, (3.0, .6), *xy(L.pscr, a), L.pcb[1] + .6) for a in k4], RHO['steel'], n=4, group='fasteners', tol=.2, ang=1.1)
    return P

# mass that has no solid, g (assumed unless noted)
EXTRA = [('wire.phase', 'Phase leads, 3 x 150 mm, 1.5 mm2 silicone', 9.0, 'electronics'), ('wire.signal', 'Signal cable 150 mm and connector', 4.0, 'electronics'), ('grease', 'Gear and bearing grease', 7.5, 'other'), ('insul', 'Slot liners, varnish, lead sleeves', 5.0, 'motor'), ('glue', 'Magnet adhesive, retaining compound', 2.0, 'other')]
def potting(L, P):
    """Filled epoxy, 1.6 g/cm3, in the coil envelope that is not copper (copper fill from design.json, default 0.50)."""
    v = sum(q.volume for p in P if p.id.startswith('coil') for q in p.S); cu = sum(p.mass*p.n for p in P if p.id.startswith('coil'))/8.96*1e3
    return ('potting', 'Thermally conductive epoxy in the slots and end turns', max(0, v - cu)*1.6e-3, 'motor')
def spring(L): return ('wave', 'Wave spring, front rotor bearing', .4, 'bearings')

def masses(L, P):
    xm = {}; tot = {'rbrg': (L.rear.name, L.rear.m, ('rbrg.in', 'rbrg.out', 'rbrg.balls')), 'rbrg2': (L.front.name, L.front.m, ('rbrg2.in', 'rbrg2.out')), 'cbrg': (L.mid_b.name, L.mid_b.m, ('cbrg.in', 'cbrg.out')), 'obrg': (L.xr.name, L.xr.m, ('obrg.in', 'obrg.out', 'obrg.balls'))}
    out = []
    for p in P:
        v = c = J = 0.
        c = np.zeros(3)
        for s in p.S:
            q = s.volume; m_ = np.array(tuple(s.center())); I = s.matrix_of_inertia; J += I[2][2] + q*(m_[0]**2 + m_[1]**2); v += q; c += q*m_
        rho = p.rho if p.rho else p.mass*p.n/v*1e3; out.append(dict(id=p.id, name=p.name, node=p.node, body=p.body, group=p.group, count=p.n, volume_mm3=v, density_g_cm3=rho, mass_g=v*rho/1e3, centroid_mm=list(c/v), Jz_g_mm2=J*rho/1e3, src=p.src))
    by = {o['id']: o for o in out}
    for k, (nm, m_, ids) in tot.items():                                         # bought bearings: scale the drawn rings to the catalogue mass
        f = m_/sum(by[i]['mass_g'] for i in ids)
        for i in ids: by[i]['mass_g'] *= f; by[i]['Jz_g_mm2'] *= f; by[i]['density_g_cm3'] *= f; by[i]['src'] = f'{nm}: {m_} g total, shared by drawn volume'
    for id, nm, m_, g in EXTRA + [spring(L), potting(L, P)]: out.append(dict(id=id, name=nm, node=None, body='rotor' if 0 else 'fixed', group=g, count=1, volume_mm3=None, density_g_cm3=None, mass_g=m_, centroid_mm=None, Jz_g_mm2=None, src='assumed, not drawn'))
    G = {}
    for o in out: G[o['group']] = G.get(o['group'], 0) + o['mass_g']
    rot = [o for o in out if o['body'] == 'rotor']; tm = sum(o['mass_g'] for o in out)
    return dict(design=L.d.get('version'), warnings=L.warn, output_bearing=dict(part=L.xr.name, radial_N=L.Fr, tilt_Nm=L.Mt, P0_N=L.P0, s0=L.xr_s0), selected=dict(rear=L.rear.name, front=L.front.name, mid=L.mid_b.name, output=L.xr.name, needles=['%gx%gx%g' % k for k in L.K], sun_bore_r=L.sbore), screws=dict(ring2=L.S2, thigh=L.ST, shank=L.SO, dowel2=[L.DW['d'], len(L.DW['ang']), L.DW['r'], L.bulk - .2], shock_Nm=L.Tshock, thigh_shoulder=L.TS, shank_shoulder=L.OS), joints=L.J, stator_fit=dict(interference_mm=L.fit, diameter_mm=2*L.Rso, stop=L.stop), fe=dict(rm=(L.xr.ri + L.xr.ro)/2, ro=L.xr.ro, z0=L.xr.z0, z1=L.xr.z1, OD=L.OD, pad=[L.bk[0], L.zpad], zb=L.bk[1], rs2=L.r2s, rbo=L.rbo, Rf=L.Rf, Rsh=L.Rr2 + L.wall/2, tsh=L.wall, Rn=sum(L.rn)/2, tn=L.neck_t), total_g=tm, length_mm=L.len, diameter_mm=2*L.OD, groups_g=G, rotor=dict(mass_g=sum(o['mass_g'] for o in rot), Jz_kg_m2=sum(o['Jz_g_mm2'] for o in rot)*1e-9), units='mm, g; centroid from the rear face; Jz about the machine axis', parts=out)

def greased(L, M, mj, out):
    """Grease from the free space in the built solids (cad/grease.py), put into the mass table."""
    import grease; g = grease.grease(L, M); g['design'] = L.d.get('version'); json.dump(g, open(out + '/grease.json', 'w'), indent=1); u = g['grams']; e = next(p for p in mj['parts'] if p['id'] == 'grease'); d = u['used'] - e['mass_g']
    e.update(mass_g=u['used'], band_g=[u['low'], u['high']], src=f"computed: free space in the solids x stated fill x density, band {u['low']:.1f} to {u['high']:.1f} g (cad/grease.py)"); mj['total_g'] += d; mj['groups_g'][e['group']] += d
# ---------------------------------------------------------------- meshes
def mesh(shape, tol, ang):
    """Vertices, per-face smooth normals, triangles."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh; from OCP.BRep import BRep_Tool; from OCP.TopLoc import TopLoc_Location; from OCP.TopAbs import TopAbs_REVERSED
    from OCP.BRepTools import BRepTools
    BRepTools.Clean_s(shape.wrapped); BRepMesh_IncrementalMesh(shape.wrapped, tol, False, ang, False); X, N, T = [], [], []; k = 0
    for f in shape.faces():
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None: continue
        tr = loc.Transformation(); G = np.array([[tr.Value(i, j) for j in (1, 2, 3, 4)] for i in (1, 2, 3)]); x = np.array([(p.X(), p.Y(), p.Z()) for p in map(t.Node, range(1, t.NbNodes() + 1))])@G[:, :3].T + G[:, 3]; q = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        if f.wrapped.Orientation() == TopAbs_REVERSED: q = q[:, ::-1]
        fn = np.cross(x[q[:, 1]] - x[q[:, 0]], x[q[:, 2]] - x[q[:, 0]]); n = np.zeros_like(x)
        for c in range(3): np.add.at(n, q[:, c], fn)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30; X.append(x); N.append(n); T.append(q + k); k += len(x)
    return np.vstack(X), np.vstack(N), np.vstack(T)
def part_mesh(p, tol=None, ang=None):
    X, N, T = [], [], []; k = 0
    for s in p.S: x, n, t = mesh(s, tol or p.tol, ang or p.ang); X.append(x); N.append(n); T.append(t + k); k += len(x)
    return np.vstack(X), np.vstack(N), np.vstack(T)
def lighter(x, n, t, tol=.02, name=''):
    """Page mesh: drop triangles that move the surface by less than tol, then re-shade with a 35 degree crease."""
    if len(x) < 1200: return x, n, t
    import manifold3d as mf, trimesh
    u, i = np.unique(np.round(x, 4), axis=0, return_inverse=True); q = i.ravel()[t]; q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]; m = None
    try: m = mf.Manifold(mf.Mesh(u.astype('f4'), q.astype('u4')))
    except Exception: pass
    if m is None or m.is_empty(): print('page mesh of', name, 'is not watertight: kept at full size'); return x, n, t
    m = m.simplify(tol).to_mesh(); s = trimesh.graph.smooth_shade(trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False), angle=.6)
    return (np.array(s.vertices), np.array(s.vertex_normals), np.array(s.faces)) if len(s.vertices) < len(x) else (x, n, t)
def glb(P, M, path):
    """One node per page part id (named exactly so); parts the page has no id for hang under the node they travel with."""
    import pygltflib as gl; blob = bytearray(); bv, ac, ms, nd = [], [], [], []; kids = {}
    def put(a, tgt, typ, ct, mm=False):
        while len(blob) % 4: blob.append(0)
        nb = ct == 5120; bv.append(gl.BufferView(byteStride=4 if nb else None, buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=tgt)); blob.extend(a.tobytes())
        ac.append(gl.Accessor(bufferView=len(bv) - 1, componentType=ct, count=a.size if typ == 'SCALAR' else len(a), type=typ, normalized=nb, max=a.max(0).tolist() if mm else None, min=a.min(0).tolist() if mm else None)); return len(ac) - 1
    for p in sorted(P, key=lambda p: p.id != p.node):
        x, n, t = lighter(*M[p.id], .1 if p.id.endswith('.pin') else .05 if p.group == 'gears' else .12, p.id); big = len(x) > 65535
        pr = gl.Primitive(attributes=gl.Attributes(POSITION=put(x.astype('<f4'), 34962, 'VEC3', 5126, True), NORMAL=put(np.c_[np.round(n*127), 0*n[:, 0]].astype('i1'), 34962, 'VEC3', 5120)), material=0 if p.id.endswith('.pin') else None, indices=put(t.ravel().astype('<u4' if big else '<u2'), 34963, 'SCALAR', 5125 if big else 5123))
        ms.append(gl.Mesh(primitives=[pr], name=p.id)); nd.append(gl.Node(mesh=len(ms) - 1, name=p.id, extras=dict(name=p.id)))
        if p.id != p.node: kids.setdefault(p.node, []).append(len(nd) - 1)
    ix = {n.name: i for i, n in enumerate(nd)}
    for k, c in kids.items(): nd[ix[k]].children = c
    ch = {c for q in kids.values() for c in q}; g = gl.GLTF2(extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], asset=gl.Asset(version='2.0', generator='cad/actuator.py'), scene=0, scenes=[gl.Scene(nodes=[i for i in range(len(nd)) if i not in ch])], nodes=nd, meshes=ms, materials=[gl.Material(name='planet_pin_ground_steel', pbrMetallicRoughness=gl.PbrMetallicRoughness(baseColorFactor=[.93, .94, .96, 1.], metallicFactor=1., roughnessFactor=.18))], accessors=ac, bufferViews=bv, buffers=[gl.Buffer(byteLength=len(blob))]); g.set_binary_blob(bytes(blob)); g.save_binary(path); return os.path.getsize(path)
COL = dict(structure='#c9d2d6', gears='#7d98b3', bearings='#e0b050', motor='#b4685a', electronics='#4f8f5f', fasteners='#333333')
def turned(L, p, m):
    """Cut views only: stator and coils turned by 0.28 of a slot so the section runs through a coil, not between two."""
    if p.id != 'stator' and not p.id.startswith('coil'): return m
    a = .28*TAU/L.Q; c, s = math.cos(a), math.sin(a); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); return m[0]@R, m[1]@R, m[2]
def section(L, P, M, path, ang=0.):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, trimesh; from matplotlib.path import Path; from matplotlib.patches import PathPatch
    fig, ax = plt.subplots(figsize=(15, 18)); pal = dict(coilA='#c27a45', coilB='#ae6335', coilC='#d39259', stator='#93a1a8', plate='#b2bdc4', rotor='#777c80')
    for p in P:
        x, n, t = turned(L, p, M[p.id]); m = trimesh.Trimesh(x, t, process=True, merge_norm=True, merge_tex=True)
        s = m.section(plane_origin=(0, 0, 0), plane_normal=(-math.sin(ang), math.cos(ang), 1e-5))
        if s is None: continue
        c, a_ = math.cos(ang), math.sin(ang); vs, cs = [], []
        for e in s.discrete:
            q = np.c_[e[:, 2], e[:, 0]*c + e[:, 1]*a_]; vs += list(q); cs += [Path.MOVETO] + [Path.LINETO]*(len(q) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(vs, cs), fc=pal.get(p.id, COL[p.group]), ec='k', lw=.5))
    ax.set_xlim(-2, L.len + 2); ax.set_ylim(-L.OD - 1, L.OD + 1); ax.set_aspect('equal'); ax.set_xticks(range(0, int(L.len) + 2, 2)); ax.set_yticks(range(-int(L.OD//5)*5, int(L.OD) + 1, 5)); ax.grid(alpha=.25); ax.set_title(f'Axial section through planet 0 (top) and a carrier post (bottom).  {2*L.OD:.0f} x {L.len:.1f} mm'); plt.tight_layout(); plt.savefig(path, dpi=100); plt.close()

def step(P, L, out):
    kids = []
    for p in P:
        c = Compound(p.S, label=p.id) if len(p.S) > 1 else p.S[0]; c.label = p.id; kids.append(c)
        if not p.id.startswith(('coilB', 'coilC', 'screw', 'dowel', 'gauge')) and not (p.id[-2:] in ('.1', '.2', '.3', '.4', '.5')): export_step(c, os.path.join(out, 'parts', p.id + '.step'))
    export_step(Compound(children=kids, label='knee_actuator'), os.path.join(out, 'actuator.step'))

if __name__ == '__main__':
    t0 = time.time(); out = os.environ.get('KNEE_CAD_OUT') or os.environ.get('KNEE_OUT') or os.path.join(HERE, 'out'); os.makedirs(out + '/parts', exist_ok=True); tick = lambda s: print(f'{time.time() - t0:6.1f} s  {s}', flush=True)
    L = Layout(json.load(open(os.environ.get('KNEE_DESIGN') or os.path.join(ROOT, 'design.json')))); P = build(L); tick(f'{len(P)} parts built'); mj = masses(L, P)
    print({k: round(v, 1) for k, v in mj['groups_g'].items()}, 'total', round(mj['total_g'], 1), 'length', round(L.len, 2)); M = {p.id: part_mesh(p) for p in P}; greased(L, M, mj, out); json.dump(mj, open(out + '/masses.json', 'w'), indent=1); print('WARN', L.warn) if L.warn else None; tick('meshed'); import pickle; os.makedirs(ROOT + '/scratch', exist_ok=True); pickle.dump((L.d, [(p.id, p.group) for p in P], M, mj), open(os.environ.get('KNEE_CACHE') or ROOT + '/scratch/cad_mesh.pkl', 'wb')); tick('page.glb %.2f MB' % (glb(P, M, out + '/page.glb')/1e6)); section(L, P, M, out + '/section.png'); tick('section')
    if '--quick' not in sys.argv: step(P, L, out); tick('STEP')
    if '--quick' not in sys.argv: import drawings; drawings.sheets(L, P, M, mj, out); tick('drawings')
