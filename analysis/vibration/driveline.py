#!/usr/bin/env python
"""Twist of the drive line at the knee: how stiff, part by part and at each torque, and at what rate the rotor swings against the leg.
python driveline.py  -> driveline.json      needs teeth.json (tooth stiffness by finite elements)
All stiffness is seen at the knee, N·m/rad.  Teeth: springs across the face, with crown, lead error, carrier tilt and planet position errors, so that the drive line is soft at low torque."""
import os, sys, json, math, tempfile; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, scipy.linalg as la
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [H, R0 + '/analysis/gear']; PI = math.pi
from teeth import ST, CA
import shell as S
D = json.load(open(R0 + '/design.json')); MS = json.load(open(R0 + '/cad/out/masses.json')); TJ = json.load(open(H + '/teeth.json')); I2 = ST[1]['i']; I1 = ST[0]['i']; IT = I1*I2
part = {p['id']: p for p in MS['parts']}
CROWN, LEAD, TILT = 3.0, 4.7, (3.8, 3.3)      # um: as in analysis/gear/rim.py (crown of the pair, lead error assumed, carrier tilt at peak torque computed)
POS = 0.008/3*2                                # mm, one sigma of a planet's tangential position error seen along the line of action: A_TOL/3 on the pin circle, twice for two meshes (assumed)
X = np.linspace(-.5, .5, 41)
def geo(i):
    s = ST[i]; m, z, a = s['m'], s['z'], s['a']; rs, rp, rr = (m*q*CA/2 for q in z); a1, a2 = math.acos((rs + rp)/a), math.acos((rr - rp)/a); return s, rs, rp, rr, a1, a2
def needle(i, F):
    """radial give of one needle cage, mm, Palmgren line contact, no clearance: d = 3.84e-5 Q^0.9 / l^0.8, Q = 4.08 F/Z"""
    s = ST[i]; l = {0: 8.4, 1: 6.4}[i]; Z = int(PI*(s['pin'] + s['Dw'])/s['Dw']*.55); return 3.84e-5*(4.08*max(F, 1e-3)/Z)**.9/l**.8
def rim_bend(i):
    """extra give along the line of action from the thin ring bending between planets, mm per N (thin ring, harmonics n, 2n, 3n)"""
    s, rs, rp, rr, a1, a2 = geo(i); m = s['m']; r0 = m*(s['z'][2]/2 + 1.25 + s['g'][1]); t = s['rim'] + .3*m; R = r0 + s['rim'] - t/2; EI = 206e3*s['b']*t**3/12; n = s['n']; c = 0
    for k in (n, 2*n, 3*n): c += 2/(2*PI*R/n)*R**4/(EI*(k*k - 1)**2)
    return c*math.sin(a2)**2
def planet_curve(i, T, kf=1.):
    """force of one planet against its give along the line of action, mm: teeth (sun side + ring side) in slices, needle, ring rim.  T sets carrier tilt."""
    s, rs, rp, rr, a1, a2 = geo(i); rec = TJ['stages'][i]; g = (CROWN*(2*X)**2 + (LEAD + TILT[i]*abs(T)/145.)*(X + .5))*1e-3; F = np.r_[0, np.geomspace(1., 4000., 60)]; tot = np.zeros(len(F))
    for key in ('sp', 'pr'):
        k = rec[key]['k_mean']*1e3*s['b']*kf; d = np.r_[0, np.geomspace(1e-5, .2, 400)]; f = np.array([k*np.maximum(q - (g - g.min()), 0).mean() for q in d]); tot += np.interp(F, f, d)
    u = math.cos(a1) + math.cos(a2); tot += np.array([needle(i, f*u)*u for f in F]) + F*rim_bend(i); tot[0] = 0; return F, tot
def stage(i, Tc, rng=None, sig=POS, kf=1.):
    """carrier angle (rad) at carrier torque Tc N·m; sun floats so that its side force is zero; planet position errors from rng"""
    s, rs, rp, rr, a1, a2 = geo(i); n = s['n']; F_, d_ = planet_curve(i, Tc*(1 if i else I2), kf); e = rng.normal(0, sig, n) if rng is not None else np.zeros(n); ph = 2*PI*np.arange(n)/n; q = np.zeros(3); W = Tc*1e3/(rs + rr)
    f = lambda d: np.interp(d, d_, F_)*(d > 0); df = lambda d: (f(d + 1e-6) - f(d))/1e-6
    q[0] = np.interp(W/n, F_, d_) + e.max()*0; A = np.c_[np.ones(n), np.cos(ph), np.sin(ph)]
    for it in range(200):
        d = A@q - e; r = A.T@f(d) - np.array([W, 0, 0]); K = A.T@(df(d)[:, None]*A) + 1e-3*np.eye(3)*W; st = np.linalg.solve(K, r); st *= min(1, .003/max(abs(st).max(), 1e-12)); q -= st
        if abs(st).max() < 1e-9: break
    return q[0]/(rs + rr), f(A@q - e)
def torsion_fixed():
    """housing side: ring 2 on its neck, flange, bulkhead, to the thigh pads; pure twist by finite elements (N·m/rad), two meshes"""
    fe = MS['fe']; o = []
    s = ST[1]; r0 = s['m']*(s['z'][2]/2 + 1.25 + s['g'][1]); Ro2 = r0 + s['rim']; st = S.ST; al = S.AL; Rn1 = fe['Rf']; zb = fe['zb']
    for h in (.8, .4):
        b = S.Body([(13.5, 39.417, 25., 28., al), (38.217, 39.417, 24., 30.3, al), (Rn1, 39.417, 28., 30., al), (22.96, Rn1, 28., 30., st), (Rn1 - .8, Rn1, 30., 34., st), (r0, Ro2, 34., 43.5, st)], h, 0); b.fix[:] = True; b.fix[1::3] = False; S.pads(b); F = b.line(r0, 34., 43.5, 1); u = b.give(F); T = F[1::3]@b.r; tw = (u@F)/T; k = b.at(lambda r, z: (abs(r - Rn1 + .4) < .3) & (abs(z - 34.) < 1e-3)); o.append(dict(h_mm=h, nodes=b.nn, K_Nm_per_rad=round(float(T/tw/1e3))))
    return o
def shafts():
    J = PI/2*(4.6**4 - 3.0**4); ks = 80e3*J/9.*1e-3; web = 4*PI*27000*1.1/(1/9.5**2 - 1/24.5**2)*1e-3; J2 = PI/2*(8.**4 - 6.05**4); k2 = 80e3*J2/8*1e-3
    return dict(rotor_shaft=ks*IT**2, rotor_web=web*IT**2, carrier1_to_sun2=k2*I2**2)
CARR = dict(carrier2=8.9e5, carrier1=6.0e5*I2**2)     # carrier FE (analysis/gear/carrier_fe.py run on 7075 with 3 mm plates: 0.89e6; carrier 1 replaced below)
def twist(T, rng=None, kf=1., KF=None):
    KF = KF or FIX; t2, f2 = stage(1, T, rng, kf=kf); t1, f1 = stage(0, T/I2/.98, None if rng is None else rng, kf=kf); return t2 + t1/I2 + T/KF + sum(T/k for k in SH.values()) + sum(T/k for k in CARR.values()), f2
SH = shafts(); FXL = torsion_fixed(); FIX = FXL[-1]['K_Nm_per_rad']
def Kcurve(Ts, n=24, kf=1.):
    out = []
    for T in Ts:
        k = []
        for j in range(n):
            a = twist(T*1.02, np.random.default_rng(j), kf)[0]; b = twist(T*.98, np.random.default_rng(j), kf)[0]; k.append(.04*T/(a - b))
        k = np.array(k); out.append((T, float(np.median(k)), float(np.quantile(k, .1)), float(np.quantile(k, .9))))
    return out
Jm = dict(rotor=MS['rotor']['Jz_kg_m2'], carrier1=sum(part[k]['Jz_g_mm2'] for k in ('stage1.carrier', 'stage2.sun', 'stage1.pin', 'cbrg.in', 'rbrg2.out'))*1e-9, planet1=(part['stage1.planet.0']['Jz_g_mm2'] - part['stage1.planet.0']['mass_g']*13.4**2)*1e-9, mp1=(part['stage1.planet.0']['mass_g'] + part['stage1.needles.0']['mass_g'])*1e-3,
          planet2=(part['stage2.planet.0']['Jz_g_mm2'] - part['stage2.planet.0']['mass_g']*19.44**2)*1e-9, mp2=(part['stage2.planet.0']['mass_g'] + part['stage2.needles.0']['mass_g'])*1e-3, ring2=part['stage2.ring']['Jz_g_mm2']*1e-9*.8, carrier2=sum(part[k]['Jz_g_mm2'] for k in ('stage2.carrier', 'stage2.pin', 'obrg.in', 'output', 'screw.output'))*1e-9)
JKNEE = Jm['rotor']*IT**2 + 3*Jm['planet1']*((ST[0]['z'][2]/ST[0]['z'][1] - 1)*I2)**2 + (Jm['carrier1'] + 3*Jm['mp1']*.0134**2)*I2**2 + 5*Jm['planet2']*(ST[1]['z'][2]/ST[1]['z'][1] - 1)**2
if __name__ == '__main__':
    print('fixed side', FXL, 'shafts', {k: round(v) for k, v in SH.items()}, 'J at knee', JKNEE, Jm['rotor']*IT**2)
    Ts = [1., 2., 5., 10., 20., 40., 80., 145.]; C = Kcurve(Ts)
    for c in C: print('T %.0f  K median %.0f  (10-90%%: %.0f-%.0f) N·m/rad   f against a fixed leg %.0f Hz (%.0f-%.0f)' % (*c, *(math.sqrt(k/JKNEE)/2/PI for k in c[1:])), flush=True)
    parts = lambda T: {'stage 2 teeth, needles, rim': T/stage(1, T)[0], 'stage 1 teeth, needles, rim': T/(stage(0, T/I2/.98)[0]/I2), 'housing side': FIX, **SH, **CARR}
    json.dump(dict(src='computed; crown, lead and position errors assumed', J_knee_kg_m2=JKNEE, J_rotor_only=Jm['rotor']*IT**2, inertias=Jm, fixed_side=FXL, parts_secant_Nm_per_rad={str(T): {k: round(v) for k, v in parts(T).items()} for T in (5., 40., 145.)}, curve=[dict(T_Nm=c[0], K_median=round(c[1]), K_p10=round(c[2]), K_p90=round(c[3]), Hz_leg_fixed=round(math.sqrt(c[1]/JKNEE)/2/PI, 1), Hz_p10=round(math.sqrt(c[2]/JKNEE)/2/PI, 1), Hz_p90=round(math.sqrt(c[3]/JKNEE)/2/PI, 1)) for c in C]), open(H + '/driveline.json', 'w'), indent=1)
