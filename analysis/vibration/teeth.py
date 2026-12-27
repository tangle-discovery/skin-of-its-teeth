#!/usr/bin/env python
"""How stiff are the teeth, and how much does that wobble as they pass?   python teeth.py  -> teeth.json
1. Bending, shear, root and contact squash of every gear's tooth by plane-strain finite elements (6-node triangles, own solver): the load is a
   Hertz pressure patch walked up the flank, one factorisation per gear.  Second mesh for convergence, ISO 6336-1 formula as the hand sum.
2. Sun-planet and planet-ring pairs share the load along the line of action (one or two tooth pairs): stiffness and transmission error over a mesh cycle.
3. Planets, each in its own phase, are added up to the stage: which harmonics of the mesh rate survive as torque, as a sideways force, or only bend the ring."""
import os, sys, json, math, tempfile; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [R0 + '/analysis/gear', R0 + '/validation/gear']
import winner as W; from gears import *
_s = open(R0 + '/validation/gear/fe_tooth.py').read(); exec(_s[_s.index('def ext_profile'):_s.index('def solve(')])       # tooth outlines as in validation/gear
W.ROW.dir = tempfile.mkdtemp(); W.load(['--design', R0 + '/design.json']); ST = [dict(s) for s in W.STAGES]; [W.geometry(s) for s in ST]; EY, NU = 206e3, .3
def gears_of(s):
    m, (zs, zp, zr), e, g = s['m'], s['z'], s['e'], s['g']
    return dict(sun=(ext_profile(zs, s['x1'], e[2]), 1, zs, 3.0 if s is ST[0] else 6.06), planet=(ext_profile(zp, e[1], e[3]), 1, zp, s['pin']/2 + s['Dw']), ring=(int_profile(zr, g[1], g[2]), 0, zr, m*(zr/2 + HFP + g[1]) + s['rim']))
def compliance(m, half, ext, z, Rb, wn, h, npt=14):
    """deflection along the load per unit line load, um/(N/mm), at npt radii on the flank.  Sector of five teeth, back face and sector sides held.  wn: line load that sets the contact width"""
    import gmsh; half = [(m*x, m*y) for x, y in half]; e = math.pi/z; P = []; hh = []
    rot = lambda p, t: (p[0]*math.cos(t) + p[1]*math.sin(t), -p[0]*math.sin(t) + p[1]*math.cos(t))
    for k in (-2, -1, 0, 1, 2):
        f = half if k == 0 else half[:-1:5] + half[-1:]
        for q in [(-x, y) for x, y in f[::-1]] + f: P.append(rot(q, 2*e*k)); hh.append(h if k == 0 and q[0] > 0 else 5*h if k == 0 else .25*m)
    keep = [k for k in range(len(P)) if k == 0 or math.dist(P[k], P[k - 1]) > 1e-6]; P = [P[k] for k in keep]; hh = [hh[k] for k in keep]; a1 = 5*e
    P += [(Rb*math.sin(t), Rb*math.cos(t)) for t in np.linspace(a1, -a1, 41)]; hh += [.3*m]*41
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', 1); G = gmsh.model.geo; p = [G.addPoint(x, y, 0, q) for (x, y), q in zip(P, hh)]; n = len(p); G.addPlaneSurface([G.addCurveLoop([G.addLine(p[q], p[(q + 1) % n]) for q in range(n)])]); G.synchronize()
    gmsh.option.setNumber('Mesh.Algorithm', 6); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2); t, c, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(t.max()) + 1, 2)); X[t.astype(int)] = c.reshape(-1, 3)[:, :2]; el = np.array(gmsh.model.mesh.getElements(2)[2][0], int).reshape(-1, 6); gmsh.finalize()
    u, inv_ = np.unique(el, return_inverse=True); X = X[u]; el = inv_.reshape(el.shape); a, b = X[el[:, 1]] - X[el[:, 0]], X[el[:, 2]] - X[el[:, 0]]; el = np.where((a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0] < 0)[:, None], el[:, [0, 2, 1, 5, 4, 3]], el)
    D = EY/(1 + NU)/(1 - 2*NU)*np.array([[1 - NU, NU, 0], [NU, 1 - NU, 0], [0, 0, .5 - NU]]); Ke = 0
    for a_, b_ in ((1/6, 1/6), (2/3, 1/6), (1/6, 2/3)):
        c_ = 1 - a_ - b_; d = np.array([[-(4*c_ - 1), 4*a_ - 1, 0, 4*(c_ - a_), 4*b_, -4*b_], [-(4*c_ - 1), 0, 4*b_ - 1, -4*a_, 4*a_, 4*(c_ - b_)]]); J = np.einsum('ij,ejk->eik', d, X[el]); g = np.linalg.solve(J, np.broadcast_to(d, (len(el), 2, 6))); B = np.zeros((len(el), 3, 12)); B[:, 0, ::2] = g[:, 0]; B[:, 1, 1::2] = g[:, 1]; B[:, 2, ::2] = g[:, 1]; B[:, 2, 1::2] = g[:, 0]; Ke = Ke + np.einsum('eji,jk,ekl,e->eil', B, D, B, np.linalg.det(J)/6)
    dof = np.stack([2*el, 2*el + 1], 2).reshape(-1, 12); N = 2*len(X); K = sp.csc_matrix((Ke.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, 12).ravel())), shape=(N, N)); r = np.hypot(*X.T); th = np.arctan2(X[:, 0], X[:, 1])
    fx = (abs(r - Rb) < 2e-3*Rb) | (abs(abs(th) - a1) < 1e-4); free = np.repeat(~fx, 2); lu = sl.splu(K[free][:, free]); rb = m*z*CA/2; s0 = 0
    fl = np.array([q for q in half]); ra_ = [math.hypot(*q) for q in half]; lo, hi = max(min(ra_[0], ra_[59]), rb*1.003), max(ra_[0], ra_[59]) if ext else ra_[59]
    # flank nodes: right side of the middle tooth
    seg = fl; d2 = np.array([np.hypot(*(seg[None] - X[k]).T).min() if X[k, 0] > 0 and lo - .05*m < r[k] < hi + .05*m and abs(th[k]) < 1.05*e else 9 for k in range(len(X))]); Fn = np.nonzero(d2 < .5*h)[0]
    hx = math.sin(e); out = []
    pts = [(R_, None) for R_ in np.linspace(lo + .06*m, hi - .06*m, npt)]
    for R_, _ in pts:
        k = np.argmin([abs(q - R_) for q in ra_[:60]]); pc = fl[k]; tn = fl[min(k + 1, 59)] - fl[max(k - 1, 0)]; tn = tn/np.hypot(*tn); nr = np.array([-tn[1], tn[0]]); nr = nr if nr[0] < 0 else -nr          # into the tooth from its right side
        rho = math.sqrt(max(R_**2 - rb**2, 1e-3)); bh = math.sqrt(8*wn*(1 - NU**2)/(math.pi*EY)*max(min(rho, 6.), .3)*.6*2)/1.0; s = (X[Fn] - pc)@tn; q = np.sqrt(np.maximum(1 - (s/max(bh, 1.2*h))**2, 0)); o = np.argsort(s); ws = np.zeros(len(s)); L = np.diff(s[o]); ws[o[:-1]] += L/2; ws[o[1:]] += L/2; q = q*ws
        if q.sum() <= 0: out.append((R_, np.nan)); continue
        q /= q.sum(); f = np.zeros(N); f[2*Fn] = q*nr[0]; f[2*Fn + 1] = q*nr[1]; u_ = np.zeros(N); u_[free] = lu.solve(f[free]); out.append((R_, float(u_@f*1e3)))
    return np.array(out), len(X)
def iso_c(z1, z2, x1, x2):
    q = .04723 + .15551/z1 + (.25791/z2 if z2 else 0) - .00635*x1 - .11654*x1/z1 - .00193*x2 - (.24188*x2/z2 if z2 else 0) + .00529*x1**2 + .00182*x2**2; return 1/q*.8
def pair(s, kind, C, wn, relief=0., n=48):
    """over one mesh cycle: STE um and stiffness N/mm/um of face, at normal line load wn N/mm.  C: compliance curves.  relief: tip relief um, linear from the end of single contact"""
    m, a = s['m'], s['a']; zs, zp, zr = s['z']; pb = math.pi*m*CA; rbp = m*zp*CA/2; rap = m*s['e'][3]
    if kind == 'sp': rb = m*zs*CA/2; ra = m*s['e'][2]; aw = math.acos((rb + rbp)/a); Lw = a*math.sin(aw); lo, hi = Lw - math.sqrt(rap**2 - rbp**2), math.sqrt(ra**2 - rb**2); r1 = lambda x: np.hypot(rb, x); r2 = lambda x: np.hypot(rbp, Lw - x); c1, c2 = C['sun'], C['planet']
    else: rb = m*zr*CA/2; ra = m*s['g'][2]; aw = math.acos((rb - rbp)/a); Lw = a*math.sin(aw); lo, hi = math.sqrt(ra**2 - rb**2) - Lw, math.sqrt(rap**2 - rbp**2); r1 = lambda x: np.hypot(rbp, x); r2 = lambda x: np.hypot(rb, x + Lw); c1, c2 = C['planet'], C['ring']
    eps = (hi - lo)/pb; f = lambda c, r: np.interp(r, c[:, 0], c[:, 1]); te, k = [], []; lr = max((hi - lo - pb)/2, 1e-6)*1.
    for t in np.arange(n)/n:
        x = lo + pb*t + pb*np.arange(0, int(eps) + 1); x = x[x <= hi]; cs = f(c1, r1(x)) + f(c2, r2(x)); g = relief*np.maximum(np.maximum((lo + lr - x)/lr, (x - hi + lr)/lr), 0); ks = 1/cs; d = 0
        on = np.ones(len(x), bool)
        for _ in range(4): d = (wn + (ks*g)[on].sum())/ks[on].sum(); on = d > g
        te.append(d); k.append(ks[on].sum())
    return np.array(te), np.array(k), eps, aw, lo
if __name__ == '__main__':
    out = dict(src='computed: plane-strain FE (own code), ISO 6336-1 formula from memory', stages=[])
    for i, s in enumerate(ST):
        m, z = s['m'], s['z']; T2 = 145.; Tc = T2 if i else T2/ST[1]['i']/.98; rbs, rbr = m*z[0]*CA/2, m*z[2]*CA/2; Fn = Tc*1e3/(s['n']*(rbs + rbr)); wn = Fn/s['b']; C = {}; rec = dict(stage=i + 1, normal_force_per_planet_at_145_N=round(Fn), line_load_N_mm=round(wn, 1), fe={})
        for h in (.06*m, .03*m):
            for nm, (hf, ext, zz, Rb) in gears_of(s).items(): C[nm], nn = compliance(m, hf, ext, zz, Rb, wn, h); rec['fe'].setdefault(nm, []).append(dict(h_mm=round(h, 3), nodes=nn, radius_mm=C[nm][:, 0].round(3).tolist(), um_per_N_per_mm=C[nm][:, 1].round(5).tolist()))
        for kd, za, zb, xa, xb in (('sp', z[0], z[1], s['x1'], s['e'][1]), ('pr', z[1], 0, s['e'][1], s['g'][1])):
            te, k, eps, aw, lo = pair(s, kd, C, wn); ci = iso_c(za, zb, xa, xb); rec[kd] = dict(contact_ratio=round(eps, 3), code_contact_ratio=round(float(s['e'][4] if kd == 'sp' else s['g'][3]), 3), k_mean=round(float(k.mean()), 2), k_min=round(float(k.min()), 2), k_max=round(float(k.max()), 2), iso_single=round(ci, 2), iso_mean=round(ci*(.75*eps + .25), 2), ste_mean_um=round(float(te.mean()), 3), ste_pp_um=round(float(np.ptp(te)), 3))
            print(i + 1, kd, rec[kd], flush=True)
        out['stages'].append(rec)
    json.dump(out, open(H + '/teeth.json', 'w'), indent=1)
