"""Third code on the governing teeth of the frozen design: CalculiX (plane strain, 6-node triangles, two mesh sizes) against the ISO code and a hand formula.
 A. ring root: the whole ring, all planets loading it at the outer point of single tooth contact, torque taken out as shear on the rim, rim otherwise free.
 B. sun flank: sun and planet tooth in frictionless contact at the inner point of single contact.
python ccx_teeth.py [--design F] [--part ring|flank] [--stage 2] [--wall 0] [--one-mesh] -> ccx_<part><stage>_wall<mm>.csv      needs gmsh and ccx"""
import csv, json, math, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); tempfile.tempdir = os.environ.get('TMPDIR') or H + '/../../scratch/tmp'; os.makedirs(tempfile.tempdir, exist_ok=True)      # results reach 200 MB a run: keep them off a small /tmp
sys.path[:0] = [H + "/../../analysis/gear", H]
import numpy as np, gmsh
import winner as W, winner_check as C
from gears import *
src = open(H + "/fe_tooth.py").read(); i, j = src.index("def ext_profile"), src.index("def solve("); exec(src[i:j])       # tooth outlines, same as fe_tooth.py
import argparse; AP = argparse.ArgumentParser(); AP.add_argument("--design", default=H + "/../../design.json"); AP.add_argument("--part", default="both", choices=("ring", "flank", "both")); AP.add_argument("--stage", type=int, default=2); AP.add_argument("--wall", type=float, default=None, help="ring steel outside the tooth roots, mm (default: the design)"); AP.add_argument("--tag", default="", help="prefix for the csv name, for other machines"); AP.add_argument("--one-mesh", action="store_true"); AP.add_argument("--solver", default="ccx", choices=("ccx", "own"), help="own: the same mesh and 6-node elements solved here with scipy, one factorisation for all planet positions"); AR = AP.parse_args()
W.ROW.dir = tempfile.mkdtemp(); W.load(["--design", AR.design]); st = [dict(s) for s in W.STAGES]; [W.geometry(s) for s in st]
for k, s in enumerate(st): s["ts"] = 1.0 if k else 1/st[1]["i"]/C.ETA2
s = st[AR.stage - 1]; WALL = AR.wall or s["rim"]; m, (zs, zp, zr), n, a, b, e, g = s["m"], s["z"], s["n"], s["a"], s["b"], s["e"], s["g"]; T = W.T_PEAK
f = C.factors(s, s["ts"]); K = C.static(s, T)["K_Hbeta"]; Ft = f["F_per_Nm"]*T; w = Ft*K/b; wn = w/CA; code = C.static(s, T); pb = math.pi*m*CA       # line loads N/mm: tangential at the reference circle, normal
def polar(x, y, t): return x*math.cos(t) - y*math.sin(t), x*math.sin(t) + y*math.cos(t)
def surf(outlines, size):
    """outlines: list of (closed point list, holes, size function per point) -> mesh, list of node dicts"""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add("m"); G = gmsh.model.geo; tags = []
    for pts, holes, hs in outlines:
        loops = []
        for P, hh in zip([pts] + holes, hs):
            p = [G.addPoint(x, y, 0, h_) for (x, y), h_ in zip(P, hh)]; loops.append(G.addCurveLoop([G.addLine(p[q], p[(q + 1) % len(p)]) for q in range(len(p))]))
        tags.append(G.addPlaneSurface(loops))
    G.synchronize(); gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1); gmsh.option.setNumber("Mesh.Algorithm", 6); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2)
    t, c, _ = gmsh.model.mesh.getNodes(); X = {int(q): (c[3*k], c[3*k + 1]) for k, q in enumerate(t)}; E = []
    for q in tags:
        _, _, en = gmsh.model.mesh.getElements(2, q); Q = np.array(en[0], int).reshape(-1, 6); p = np.array([X[int(v)] for v in Q[:, :3].ravel()]).reshape(-1, 3, 2); u, v = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        E.append(np.where((u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0] < 0)[:, None], Q[:, [0, 2, 1, 5, 4, 3]], Q))        # CalculiX wants counter-clockwise
    gmsh.finalize(); used = set(np.concatenate([x.ravel() for x in E]).tolist()); return {k: v for k, v in X.items() if k in used}, E
def ccx(name, X, E, body):
    d = tempfile.mkdtemp(); L = ["*NODE, NSET=ALL"] + [f"{k},{v[0]:.9g},{v[1]:.9g},0" for k, v in X.items()]; q = 0; first = []
    for k, el in enumerate(E):
        first.append(q + 1); L.append(f"*ELEMENT, TYPE=CPE6, ELSET=B{k}")
        for r in el: q += 1; L.append(f"{q}," + ",".join(map(str, r)))
    L += ["*MATERIAL, NAME=ST", "*ELASTIC", "206000,0.3"] + [f"*SOLID SECTION, ELSET=B{k}, MATERIAL=ST\n1." for k in range(len(E))] + body(first)
    open(f"{d}/{name}.inp", "w").write("\n".join(L) + "\n"); o = subprocess.run(["ccx", name], cwd=d, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "2"))); assert os.path.exists(f"{d}/{name}.frd") and "*ERROR" not in o.stdout, o.stdout[-1500:]
    return f"{d}/{name}"
def frd(p, key, every=False):
    """last block of nodal results: node -> list (every: one dict per step)"""
    R = {}; on = False; blocks = []
    for l in open(p + ".frd"):
        if l.startswith(" -4"): on = l.split()[1] == key; R = {} if on else R; blocks += [R] if on else []
        elif on and l.startswith(" -1"): R[int(l[3:13])] = [float(l[13 + 12*k:25 + 12*k]) for k in range((len(l.rstrip()) - 13)//12)]
        elif l.startswith(" -3"): on = False
    return blocks if every else R
def own(X, E, fix, LC):
    """plane strain, 6-node triangles, 3-point quadrature; nodal stresses averaged.  Returns one dict per load case, as frd() does"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    ids = np.array(sorted(X)); ix = {int(k): q for q, k in enumerate(ids)}; P_ = np.array([X[k] for k in ids]); el = np.vectorize(ix.get)(np.concatenate(E)); nu = .3; D = 206e3/(1 + nu)/(1 - 2*nu)*np.array([[1 - nu, nu, 0], [nu, 1 - nu, 0], [0, 0, .5 - nu]])
    def Bm(a_, b_):
        c_ = 1 - a_ - b_; d = np.array([[-(4*c_ - 1), 4*a_ - 1, 0, 4*(c_ - a_), 4*b_, -4*b_], [-(4*c_ - 1), 0, 4*b_ - 1, -4*a_, 4*a_, 4*(c_ - b_)]]); J_ = np.einsum("ij,ejk->eik", d, P_[el]); g_ = np.linalg.solve(J_, np.broadcast_to(d, (len(el), 2, 6))); B = np.zeros((len(el), 3, 12))
        B[:, 0, ::2] = g_[:, 0]; B[:, 1, 1::2] = g_[:, 1]; B[:, 2, ::2] = g_[:, 1]; B[:, 2, 1::2] = g_[:, 0]; return B, np.linalg.det(J_)
    Ke = 0
    for a_, b_ in ((1/6, 1/6), (2/3, 1/6), (1/6, 2/3)): B, dj = Bm(a_, b_); Ke = Ke + np.einsum("eji,jk,ekl,e->eil", B, D, B, dj/6)
    dof = np.stack([2*el, 2*el + 1], 2).reshape(len(el), 12); nd = 2*len(ids); KK = sp.csc_matrix((Ke.ravel(), (np.repeat(dof, 12, 1).ravel(), np.tile(dof, 12).ravel())), shape=(nd, nd)); free = np.setdiff1d(np.arange(nd), [2*ix[k] + c_ for k, c_ in fix]); lu = sl.splu(KK[free][:, free]); cnt = np.bincount(el.ravel(), minlength=len(ids)); out = []
    BN = [Bm(*q)[0] for q in ((0, 0), (1, 0), (0, 1), (.5, 0), (.5, .5), (0, .5))]
    for F, _ in LC:
        f_ = np.zeros(nd)
        for k, v in F.items(): f_[2*ix[k]] += v[0]; f_[2*ix[k] + 1] += v[1]
        u = np.zeros(nd); u[free] = lu.solve(f_[free]); S_ = np.zeros((len(ids), 3))
        for q in range(6): np.add.at(S_, el[:, q], np.einsum("ij,ejk,ek->ei", D, BN[q], u[dof]))
        S_ /= cnt[:, None]; out.append({int(k): (a_, b_, nu*(a_ + b_), c_) for k, (a_, b_, c_) in zip(ids, S_)})
    return out
near = lambda x, y, p, r: math.hypot(x - p[0], y - p[1]) < r
def on(p, C_):
    """distance from point p to a polyline"""
    d = C_[1:] - C_[:-1]; d2 = np.maximum((d**2).sum(1), 1e-12); u = np.clip(((p - C_[:-1])*d).sum(1)/d2, 0, 1); return np.hypot(*(C_[:-1] + u[:, None]*d - p).T).min()
rows = []
# ---------------------------------------------------------------- A. ring root
half = [(m*x, m*y) for x, y in int_profile(zr, g[1], g[2], n=40)]; Ro = m*(zr/2 + HFP + g[1]) + WALL; rb = zr*CA/2; eps = min(g[3], 2.0)
re = math.sqrt((math.sqrt(g[2]**2 - rb**2) + math.pi*CA*(eps - 1))**2 + rb**2); ae = math.acos(rb/re); psi = (math.pi/2 - 2*g[1]*TA)/zr + inv(ae) - INV; P = (m*re*math.sin(psi), m*re*math.cos(psi)); an = ae + psi; dn = (-math.cos(an), math.sin(an))
def ring(h, offs):
    """fine mesh at tooth 0 only; the planets stand `off` teeth further round, so tooth 0 is looked at through a whole pass.  returns {off: (max, min principal stress in its two fillets)}"""
    pts, hh = [], []
    for k in range(zr):
        t = -2*math.pi*k/zr; hf = half if k == 0 else half[:-1:4] + half[-1:]
        for x, y in [(-x, y) for x, y in hf[::-1]] + hf: pts.append(polar(x, y, t)); hh.append(h if k == 0 and y > m*(zr/2 - .2) else .12 if k == 0 else .2 if k in (1, zr - 1) else .7)
    keep = [k for k in range(len(pts)) if math.dist(pts[k], pts[k - 1]) > 1e-6]; pts, hh = [pts[k] for k in keep], [hh[k] for k in keep]; no = 120
    outer = [(Ro*math.sin(2*math.pi*k/no), Ro*math.cos(2*math.pi*k/no)) for k in range(no)]
    X, E = surf([(outer, [pts], [[1.2 if 6 < k < no - 6 else .5 for k in range(no)], hh])], h)
    def loads(off):
        F = {}
        M0 = m*(P[0]/m*wn*dn[1] - P[1]/m*wn*dn[0])
        for q in range(n):
            t = -2*math.pi*(round(q*zr/n) + off)/zr; t0 = -2*math.pi*(q/n + off/zr); p = polar(*P, t); f0 = polar(wn*dn[0], wn*dn[1], t0)
            if q == 0 and off == 0:                                                    # the tooth we look at: load on its flank, 0.24 mm wide
                c = [k for k, v in X.items() if near(*v, p, .15*m) and on(np.array(v), np.array(half)) < 2e-3]
                for k in c: F[k] = [f0[0]/len(c), f0[1]/len(c)]
                continue
            # the other planets push along their own line of action, exactly 360/n apart, though no tooth sits exactly there: same force and moment spread over the nearest tooth.
            # (rounding the loads to tooth positions would squeeze the thin ring oval, which real planets do not do)
            c = [k for k, v in X.items() if near(*v, p, m)]; Y = np.array([X[k] for k in c]); A_ = np.zeros((3, 3))
            B_ = np.stack([np.stack([np.ones(len(c)), 0*Y[:, 0], p[1] - Y[:, 1]]), np.stack([0*Y[:, 0], np.ones(len(c)), Y[:, 0] - p[0]])])
            A_ = np.stack([B_[0], B_[1], (Y[:, 0] - p[0])*B_[1] - (Y[:, 1] - p[1])*B_[0]]).sum(2); co = np.linalg.solve(A_, [f0[0], f0[1], M0 - (p[0]*f0[1] - p[1]*f0[0])])
            for k, vx, vy in zip(c, co@B_[0], co@B_[1]): F[k] = [vx, vy]
        O = sorted((k for k, v in X.items() if math.hypot(*v) > Ro*math.cos(math.pi/no) - .01), key=lambda k: math.atan2(X[k][1], X[k][0])); Y = np.array([X[k] for k in O]); L_ = np.hypot(*(np.roll(Y, -1, 0) - Y).T); L_ = (L_ + np.roll(L_, 1))/2
        # rim reaction: shear and direct traction A + B x r per length, solved so that force and moment balance exactly
        al = np.array([[v[0], v[1], X[k][0]*v[1] - X[k][1]*v[0]] for k, v in F.items()]).sum(0); B_ = np.stack([np.stack([np.ones(len(O)), 0*Y[:, 0], -Y[:, 1]]), np.stack([0*Y[:, 0], np.ones(len(O)), Y[:, 0]])])
        Q_ = np.stack([L_*B_[0], L_*B_[1], L_*(Y[:, 0]*B_[1] - Y[:, 1]*B_[0])]).sum(2); co = np.linalg.solve(Q_, -al); rim = [(L_*(co@B_[c])) for c in (0, 1)]
        for q, k in enumerate(O): v = F.setdefault(k, [0, 0]); v[0] += rim[0][q]; v[1] += rim[1][q]
        return F, O
    LC = [loads(o) for o in offs]; O = LC[0][1]
    o1 = max(O, key=lambda k: X[k][0]); o2 = min(O, key=lambda k: X[k][0])
    p = AR.solver == "ccx" and ccx("ring", X, E, lambda _: ["*BOUNDARY", f"{o1},1,2", f"{o2},2,2"] + [l for F, _o in LC for l in ["*STEP", "*STATIC", "*CLOAD, OP=NEW"] + [f"{k},{q + 1},{v[q]:.8g}" for k, v in F.items() for q in (0, 1)] + ["*NODE FILE, OUTPUT=2D", "U", "*EL FILE, OUTPUT=2D", "S", "*END STEP"]])
    zone = [k for k, v in X.items() if v[1] > 0 and m*.25 < abs(v[0]) < m*math.pi/2 and m*re + .375*m < math.hypot(*v) < m*(zr/2 + HFP + g[1]) + .02]
    def signed(v): c_, r_ = (v[0] + v[1])/2, math.hypot((v[0] - v[1])/2, v[3]); return c_ + r_ if c_ > 0 else c_ - r_
    A = np.array([[signed(R[k]) for k in zone] for R in (frd(p, "STRESS", True) if p else own(X, E, [(o1, 0), (o1, 1), (o2, 1)], LC))]); q = int(np.argmax((A.max(0) - A.min(0))/2 + .3*(A.max(0) + A.min(0))/2))       # widest swing after mean-stress correction, M = 0.3
    z0 = offs.index(0); lf = [i_ for i_, k in enumerate(zone) if X[k][0] > 0]
    out = dict(loaded=A[z0][lf].max(), hi=A.max(), hi_at=offs[int(A.max(1).argmax())], range_hi=A[:, q].max(), range_lo=A[:, q].min(), lo_at=offs[int(A[:, q].argmin())])
    print(AR.solver, "ring stage %d wall %.2f h %.3f nodes %d" % (AR.stage, Ro - m*(zr/2 + HFP + g[1]), h, len(X)), {k: round(float(v)) for k, v in out.items()}, flush=True); return out, len(X)
# hand: Lewis beam at the 60 deg tangent, stress concentration 1 + 0.2 s/rho-type estimate left out: classic Dolan-Broghamer (20 deg): Kf = 0.18 + (s/r)^0.15 (s/h)^0.45
def hand_root():
    zz, x = zr, g[1]; rho = .25; rf = zz/2 + HFP + x; half1 = int_profile(zr, x, g[2], n=200); q = max(half1, key=lambda p: 0)
    A = np.array(half1); d = np.gradient(A, axis=0); ang = np.degrees(np.arctan2(np.abs(d[:, 0]), np.abs(d[:, 1]))); k = next(k for k in range(200, len(A)) if ang[k] >= 60) if ang[200:].max() > 60 else len(A) - 7
    sx, yx = 2*A[k][0], A[k][1]; h = yx - rb/math.cos(an); return w/m*6*h*math.cos(an)/(sx*sx*CA)*(.18 + (sx/rho)**.15*(sx/h)**.45), h, sx
part = AR.part; hr = hand_root()[0]
if part != "flank":
    q = int(round(zr/n/2)); offs = sorted({0, *range(-q, q + 1, max(1, round(2*q/14)))}); A1, n1 = ring(.05*m, offs); B1, n2 = (A1, 0) if AR.one_mesh else ring(.025*m, sorted({0, A1["hi_at"], A1["lo_at"]})); tag = f"ring {AR.stage}, wall {Ro - m*(zr/2 + HFP + g[1]):.2f} mm: "
    for nm, c, note in (("tension at the loaded tooth", "loaded", "hand: Lewis with Dolan-Broghamer, no rim factor; code: ISO YF*YS*YB"), ("highest tension while a planet passes", "hi", f"{A1['hi_at']} teeth from the load; thin rim bending, outer rim free (worst case), full K_Hbeta on everything"), ("worst fillet, highest value", "range_hi", "fillet with the widest swing"), ("worst fillet, lowest value", "range_lo", f"{A1['lo_at']} teeth from the load")):
        rows.append([tag + nm, "MPa", round(hr) if c == "loaded" else "", round(code["root_MPa"]["ring"]) if c in ("loaded", "hi") else "", round(A1[c]), "" if AR.one_mesh else round(B1[c]), n1, n2 or "", note]); print(rows[-1], flush=True)
# ---------------------------------------------------------------- B. sun flank
aw = a/m; rb1, rb2 = zs*CA/2, zp*CA/2; wa = math.acos((zs + zp)*CA/2/aw); t1, t2, TT = math.sqrt(e[2]**2 - rb1**2), math.sqrt(e[3]**2 - rb2**2), aw*math.sin(wa)
r1 = t1 - (e[4] - 1)*math.pi*CA; r2 = TT - r1; pH = math.sqrt(wn*206e3/(2*(1 - .09))/(math.pi)*(1/r1 + 1/r2)/m); bh = 2*wn/math.pi/pH
ap0 = [.010]
def flank(h):
    """sun centre (0,0), planet centre (0,a); contact normal at working angle; each gear is one tooth on a block"""
    R1 = math.hypot(r1, rb1); R2 = math.hypot(r2, rb2); pc = None; out = []
    for z, x, ra, R, ext in ((zs, W.STAGES[1]["x1"], e[2], R1, 1), (zp, e[1], e[3], R2, 2)):
        pr = ext_profile(z, x, ra, n=50); rbz = z*CA/2; aR = math.acos(rbz/R); th = (math.pi/2 + 2*x*TA)/z + INV - inv(aR)     # contact point is at angle th right of the tooth axis
        # densify the involute near the contact point
        ps = [math.hypot(*p) for p in pr]; fine = np.arange(R - 4*bh/m/max(math.sin(aR), .15), R + 4*bh/m/max(math.sin(aR), .15), h/m)
        fine = fine[(fine > rbz*1.0003) & (fine < ra)]; cut = [p for p in pr if not fine[0] - 1e-3 < math.hypot(*p) < fine[-1] + 1e-3 or math.hypot(*p) < fine[0]]
        inv_ = [(q*math.sin(t), q*math.cos(t)) for q in fine[::-1] for t in [(math.pi/2 + 2*x*TA)/z + INV - inv(math.acos(rbz/q))]]
        k0 = next(k for k, p in enumerate(cut) if math.hypot(*p) < fine[0]); prof = cut[:k0] + inv_ + cut[k0:]; szs = [.12]*k0 + [h/m]*len(inv_) + [.12]*(len(cut) - k0)
        e0 = math.pi/z; Ri = R - 4.2; full = [(-px, py) for px, py in pr[::-1]] + prof; szf = [.25]*len(pr) + szs; full += [(Ri*math.sin(e0*.9), Ri*math.cos(e0*.9)), (-Ri*math.sin(e0*.9), Ri*math.cos(e0*.9))]; szf += [.6, .6]
        ks = [k for k in range(1, len(full)) if math.dist(full[k], full[k - 1]) > 1e-6 or k == 0]; ks = [0] + ks
        full, szf = [full[k] for k in ks], [szf[k] for k in ks]
        # contact point on the line of centres frame: angle of the point from the centre line
        be = aR - wa                                                                        # polar angle of contact point from the centre line, sun side
        if ext == 1: rot = th + (wa - aR); T_ = lambda p, rot=rot: polar(p[0], p[1], rot)
        else: rot = math.pi + th + (wa - aR); T_ = lambda p, rot=rot: (lambda q: (q[0], q[1] + aw))(polar(p[0], p[1], rot))
        out.append(([tuple(m*c for c in T_(p)) for p in full], [], [[m*v for v in szf]])); Q = T_((R*math.sin(th), R*math.cos(th))); out[-1] += ((m*Q[0], m*Q[1]), m*Ri)
    assert math.dist(out[0][3], out[1][3]) < 1e-3, (out[0][3], out[1][3])
    X, E = surf([o[:3] for o in out], h); c = np.array(out[0][3]); u = np.array([math.cos(wa), math.sin(wa)])
    if (np.array(X[int(E[1][0][0])]) - c)@u < 0: u = np.array([-math.cos(wa), math.sin(wa)])
    N = [sorted(set(x.ravel().tolist())) for x in E]; cen = (0, m*aw)
    fixd = [[k for k in N[q] if math.hypot(X[k][0], X[k][1] - cen[q]) < m*(z_/2 - HFP + x_ - 1.0)] for q, z_, x_ in ((0, zs, s["x1"]), (1, zp, e[1]))]      # everything deeper than one module under the root is held
    def faces(q, first):
        o = []
        cnt = {}
        for i_, r in enumerate(E[q]):
            for j_, (p1, p2) in enumerate(((0, 1), (1, 2), (2, 0))): cnt.setdefault(tuple(sorted((r[p1], r[p2]))), []).append((first[q] + i_, j_ + 1))
        for (p1, p2), v in cnt.items():
            mid = (np.array(X[int(p1)]) + np.array(X[int(p2)]))/2
            if len(v) == 1 and np.hypot(*(mid - c)) < 4*bh: o.append(f"{v[0][0]},S{v[0][1]}")
        return o
    # approach is found from the wanted line load, secant; the last 3 % by Hertz scaling
    def pk(R):
        # contact pressure along the flank: peak, and print where it sits and how wide it is
        q = sorted(((np.array(X[k]) - c)@np.array([-u[1], u[0]]), v[3]) for k, v in R.items() if k in X and v[3] > 0)
        if q: a_ = np.array(q); print("   contact from %.3f to %.3f mm, peak at %.3f, %d nodes; expected half width %.3f" % (a_[0, 0], a_[-1, 0], a_[a_[:, 1].argmax(), 0], len(q), bh), flush=True)
        return max(v[3] for v in R.values())
    def run(app):
        def body(first):
            L = ["*SURFACE, NAME=SM, TYPE=ELEMENT"] + faces(0, first) + ["*SURFACE, NAME=SP, TYPE=ELEMENT"] + faces(1, first) + ["*SURFACE INTERACTION, NAME=I", "*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR", "2.E8,1.,0.0001", "*CONTACT PAIR, INTERACTION=I, TYPE=SURFACE TO SURFACE", "SP,SM", "*NSET, NSET=FS"] + [f"{k}," for k in fixd[0]] + ["*NSET, NSET=FP"] + [f"{k}," for k in fixd[1]]
            return L + ["*BOUNDARY", "FS,1,2", "*STEP, NLGEOM=NO, INC=200", "*STATIC", "1.,1.,1e-4,1.", "*BOUNDARY", f"FP,1,1,{-app*u[0]:.9g}", f"FP,2,2,{-app*u[1]:.9g}", "*NODE PRINT, NSET=FS, TOTALS=ONLY", "RF", "*NODE FILE", "U", "*EL FILE", "S", "*CONTACT FILE", "CSTR", "*END STEP"]
        p = ccx("flank", X, E, body); l = [q for q in open(p + ".dat") if len(q.split()) >= 3 and q.split()[0][0] in "-0123456789"][-1].split(); F = math.hypot(float(l[0]), float(l[1])); R = frd(p, "CONTACT"); return F, pk(R)
    ap = ap0[0]; F, q = run(ap); print("flank h %.4f nodes %d approach %.5f mm force %.1f N/mm" % (h, len(X), ap, F), flush=True)
    for _ in range(5):
        if abs(F/wn - 1) < .03: break
        ap *= wn/F if F > 1 else 2; F, q = run(ap); print("   approach %.5f mm force %.1f N/mm peak %.0f MPa" % (ap, F, q), flush=True)
        ap0[0] = ap
        if abs(F/wn - 1) < .03: break
    return q*math.sqrt(wn/F), len(X)
if part != "ring":
    r = [flank(h) for h in (bh/5, bh/10)]
    rows.append([f"sun {AR.stage} flank", "MPa contact pressure", round(pH), round(code["sun_flank_MPa"]), round(r[0][0]), round(r[1][0]), r[0][1], r[1][1], "hand is Hertz at the inner single-contact point; code multiplies by Zeps = %.3f" % math.sqrt((4 - e[4])/3)]); print(rows[-1])
print("line load tangential %.1f N/mm, normal %.1f, K_Hbeta %.3f, contact half width %.3f mm" % (w, wn, K, bh))
with open(H + f"/{AR.tag}ccx_{part}{AR.stage}_wall{WALL:.2f}{"" if AR.solver == "ccx" else "_own"}.csv", "w", newline="") as fo:
    q = csv.writer(fo); q.writerow(["tooth", "quantity at %g N.m" % T, "hand", "ISO code (gears.py)", "CalculiX coarse", "CalculiX fine", "nodes coarse", "nodes fine", "note"]); q.writerows(rows)
    q.writerow([f"ring {AR.stage}, case: case", json.dumps(dict(w_tangential_N_mm=round(w, 3), wall_mm=round(WALL, 3), module=m, z=[zs, zp, zr], planets=n, x_ring=round(float(g[1]), 4), face_mm=b, ring_root_d_mm=round(2*m*(zr/2 + HFP + g[1]), 3)))])
