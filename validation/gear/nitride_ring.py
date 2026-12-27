"""What the nitriding furnace does to a thin ring gear.  CalculiX, 3-D, half a tooth pitch of the real ring with its neck and flange (screw holes left out), free of any fixture.
The case is given the strain it would like to grow by, eps0 = S(1 - nu)/E at the surface, falling off with depth so that it is half at the case depth; S is the compression a thick part would show under its skin.
S = 800 MPa: Oettel, quoted in Forschung im Ingenieurwesen 2026, doi 10.1007/s10010-026-00945-z (opened).   Everything scales with S.
Not in it: creep and stress relief in the furnace, so no ovality; every tooth moves alike.
python nitride_ring.py [--design F] [--ring 1] [--case .15] [--mask none|seat|bore] [--h .3] -> one line in nitride_ring.csv"""
import argparse, csv, math, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); tempfile.tempdir = os.environ.get("TMPDIR") or H + "/../../scratch/tmp"
sys.path[:0] = [H + "/../../analysis/gear", H + "/../../analysis/em", H + "/../../cad", H]
import json, numpy as np, gmsh
AP = argparse.ArgumentParser(description=__doc__); AP.add_argument("--design", default=H + "/../../design.json"); AP.add_argument("--ring", type=int, default=1); AP.add_argument("--case", type=float, default=.15); AP.add_argument("--S", type=float, default=800.)
AP.add_argument("--mask", default="seat", help="none: nitrided all over;  seat: only the toothed length (bore, free end, outside), the rest masked;  bore: only the toothed bore"); AP.add_argument("--h", type=float, default=.3); AP.add_argument("--tooth", type=float, default=.28, help="element size at the teeth, modules"); AP.add_argument("--wall", type=float); AP.add_argument("--out", default=H + "/nitride_ring.csv"); a = AP.parse_args()
import winner as W, actuator as CAD
from gears import *
src = open(H + "/fe_tooth.py").read(); exec(src[src.index("def ext_profile"):src.index("def solve(")])
d = json.load(open(a.design)); k = a.ring - 1
if a.wall: d["gear"]["stages"][k]["rim_mm"] = a.wall
W.ROW.dir = tempfile.mkdtemp(); fn = W.ROW.dir + "/d.json"; json.dump(d, open(fn, "w")); W.load(["--design", fn]); s = dict(W.STAGES[k]); W.geometry(s); L = CAD.Layout(d)
m, zr, g = s["m"], s["z"][2], s["g"]; ph = math.pi/zr; rf = m*(zr/2 + HFP + g[1]); ra = m*g[2]; rp = m*zr/2; Ro = rf + s["rim"]; z0, z1 = (L.g1 if k == 0 else L.g2)
prof = [(m*x, m*y) for x, y in int_profile(zr, g[1], g[2], n=16)]                            # half tooth, from the middle of the tooth to the middle of the space
keep = [prof[0]]
for q in prof[1:]:
    if math.dist(q, keep[-1]) > .03*m: keep.append(q)
if keep[-1] != prof[-1]: keep[-1] = prof[-1]
t_ = [math.atan2(x, y) for x, y in keep]; lo, hi = min(t_[0], t_[-1]), max(t_[0], t_[-1])
if t_[0] > t_[-1]: keep = keep[::-1]
if k == 0: rz = [(rf + .15, z1 - .2), (Ro, z1 - .2), (Ro, L.bk[0] - 1.8), (L.rs1 + 2.4, L.bk[0] - 1.8), (L.rs1 + 2.4, L.bk[0]), (Ro, L.bk[0]), (Ro, L.bk[0] + .8), (rf + .15, L.bk[0] + .8)]
else: F0, F1 = L.f2; rn0 = L.rn[0]; rz = [(L.r2s - 3, F0), (L.Rf, F0), (L.Rf, z0 + .2), (rn0, z0 + .2), (rn0, F1 + .6), (rn0 - .6, F1), (L.r2s - 3, F1)]
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); O = gmsh.model.occ; rot = lambda r, t: (r*math.sin(t), r*math.cos(t))
def wire(P): p = [O.addPoint(*q) for q in P]; return [O.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
mid = (lo + hi)/2; Rc = Ro/math.cos((hi - lo)/2)                                                 # outside drawn flat over half a pitch
P2 = [(x, y, z0) for x, y in keep] + [(*rot(Rc, hi), z0), (*rot(Rc, lo), z0)]
b1 = [v for v in O.extrude([(2, O.addPlaneSurface([O.addCurveLoop(wire(P2))]))], 0, 0, z1 - z0) if v[0] == 3]
cs = O.addPlaneSurface([O.addCurveLoop(wire([(*rot(r, lo), z) for r, z in rz]))]); b2 = [v for v in O.revolve([(2, cs)], 0, 0, 0, 0, 0, 1, -(hi - lo)) if v[0] == 3]
O.fuse(b1, b2); O.synchronize(); assert len(gmsh.model.getEntities(3)) == 1, "the ring fell apart"
F = gmsh.model.mesh.field; ht = min(a.h, m*a.tooth); f1 = F.add("MathEval"); F.setString(f1, "F", f"Min({a.h}, {ht:.4f} + 0.35*Max(0, Abs(Sqrt(x*x + y*y) - {(ra + rf)/2:.5f}) - {(rf - ra)/2 + .1:.5f}))"); F.setAsBackgroundMesh(f1)
for o in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"): gmsh.option.setNumber("Mesh." + o, 0)
gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
t, c, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(t.max()) + 1, 3)); X[t.astype(int)] = c.reshape(-1, 3); _, _, en = gmsh.model.mesh.getElements(3); E = np.array(en[0], int).reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; gmsh.finalize()
N = np.unique(E); r = np.hypot(X[:, 0], X[:, 1]); th = np.arctan2(X[:, 0], X[:, 1]); RZ = np.stack([r, X[:, 2]], 1); Q = np.array(keep); D = np.full(len(X), 9.)
def poly(V, p):                                                                               # distance of points from an open polyline
    V = np.array(V, float); o = np.full(len(p), 99.)
    for q0, q1 in zip(V[:-1], V[1:]): v = q1 - q0; u = np.clip(((p - q0)@v)/(v@v), 0, 1); o = np.minimum(o, np.hypot(*(q0 + u[:, None]*v - p).T))
    return o
D[N] = np.hypot(poly(Q, X[N, :2]), np.maximum(np.maximum(z0 - X[N, 2], X[N, 2] - z1), 0))     # toothed bore, always nitrided
end, join = (z0, z1) if k == 0 else (z1, z0)                                                  # free end face; end that carries the neck
if a.mask != "bore": D[N] = np.minimum(D[N], poly([(ra, end), (Ro, end), (Ro, join)], RZ[N]))
if a.mask == "none": D[N] = np.minimum(D[N], poly([(Ro, z1)] + rz[2:] + [(rf + .15, z1)] if k == 0 else [(Ro, z0), (L.Rf, z0), (L.Rf, F0), (L.r2s - 3, F0), (L.r2s - 3, F1)] + rz[5:3:-1] + [(rn0, z0), (rf, z0)], RZ[N]))
nu, EE = .3, 206e3; e0 = a.S*(1 - nu)/EE; T = e0/(1 + (np.minimum(D, 5)/a.case)**4)
CUT = N[np.minimum(np.abs(th[N] - lo), np.abs(th[N] - hi))*r[N] < 2e-4]; zf = X[N, 2].max() if k == 0 else X[N, 2].min(); pin = N[np.lexsort((r[N], np.abs(X[N, 2] - zf)))[0]]
dd = tempfile.mkdtemp(); o = ["*NODE, NSET=ALL"] + [f"{n},{X[n, 0]:.8f},{X[n, 1]:.8f},{X[n, 2]:.8f}" for n in N] + ["*ELEMENT, TYPE=C3D10, ELSET=B"] + [f"{i + 1}," + ",".join(map(str, e)) for i, e in enumerate(E)]
o += ["*NSET, NSET=CUT"] + [f"{n}," for n in CUT] + ["*TRANSFORM, NSET=CUT, TYPE=C", "0,0,0,0,0,1", "*MATERIAL, NAME=ST", "*ELASTIC", f"{EE},{nu}", "*EXPANSION, ZERO=0", "1.", "*SOLID SECTION, ELSET=B, MATERIAL=ST", "*INITIAL CONDITIONS, TYPE=TEMPERATURE", "ALL,0.", "*BOUNDARY", "CUT,2,2", f"{pin},3,3", "*STEP", "*STATIC", "*TEMPERATURE"] + [f"{n},{T[n]:.6g}" for n in N] + ["*NODE FILE, GLOBAL=YES", "U", "*EL FILE", "S", "*END STEP"]
open(dd + "/r.inp", "w").write("\n".join(o) + "\n"); print("nodes", len(N), "cut", len(CUT), dd, flush=True); q = subprocess.run(["ccx", "r"], cwd=dd, capture_output=True, text=True); assert os.path.exists(dd + "/r.frd") and "*ERROR" not in q.stdout, q.stdout[-1500:]
def frd(key):
    R, on = {}, False
    for l in open(dd + "/r.frd"):
        if l.startswith(" -4"): on = l.split()[1] == key
        elif on and l.startswith(" -1"): R[int(l[3:13])] = [float(l[13 + 12*j:25 + 12*j]) for j in range((len(l.rstrip()) - 13)//12)]
        elif l.startswith(" -3"): on = False
    return R
U, S_ = frd("DISP"), frd("STRESS"); u = np.zeros_like(X)
for n, v in U.items(): u[n] = v[:3]
ur = (u[:, 0]*X[:, 0] + u[:, 1]*X[:, 1])/np.maximum(r, 1e-9)*1e3; uz = u[:, 2]*1e3
# flank at the pitch circle: movement along the flank normal, out of the steel counted positive
i0 = int(np.argmin(np.abs(np.hypot(*Q.T) - rp))); tq = Q[i0 + 1] - Q[i0 - 1]; tq = tq/np.hypot(*tq); nn = np.array([tq[1], -tq[0]]); nn = -nn if nn[1] > 0 else nn     # an internal flank looks towards the axis
band = N[(X[N, 2] > z0 - 1e-6) & (X[N, 2] < z1 + 1e-6) & (np.abs(r[N] - rp) < .3*m)]; band = band[poly(Q, X[band, :2]) < 2e-3]; un = (u[band, :2]@nn)*1e3; zb = (X[band, 2] - z0)/(z1 - z0)
grid = np.linspace(.05, .95, 10); line = lambda v: [float(np.mean(v[np.abs(zb - q) < .06])) for q in grid]; ub, nb = line(ur[band]), line(un); cf = np.polyfit(grid, nb, 1); cr = np.array(nb) - np.polyval(cf, grid)
def at(rr, zz, v): return float(v[N[np.argmin((r[N] - rr)**2 + (X[N, 2] - zz)**2)]])
keepmid = CUT[np.argmin(r[CUT])]                                                          # the node nearest the axis lies in the middle of the tooth
rs = N[(D[N] < 1e-3) & (np.abs(X[N, 2] - (z0 + z1)/2) < .2*(z1 - z0)) & (np.abs(r[N] - rf) < .05*m)]; sv = np.array([[S_[n][0] + S_[n][1] + S_[n][2] - S_[n][2], S_[n][2]] for n in rs])
row = dict(ring=a.ring, wall_mm=round(s["rim"], 2), nitrided=dict(none="all over", seat="toothed length", bore="toothed bore")[a.mask], case_mm=a.case, S_MPa=a.S, h_mm=a.h, h_tooth_mm=round(m*a.tooth, 3), nodes=len(N), pitch_dia_growth_um=round(2*float(np.mean(ub)), 1), pitch_dia_growth_along_face_um=" ".join(f"{2*v:.1f}" for v in ub[::3]), cone_on_diameter_um=round(2*(max(ub) - min(ub)), 1), lead_slope_um=round(float(cf[0]), 2), lead_total_um=round(float(max(nb) - min(nb)), 2), lead_curvature_um=round(float(np.ptp(cr)), 2),
    seat_dia_um=round(2*(at(Ro, L.bk[0] + .4, ur) if k == 0 else at(L.Rf, L.f2[0] + 1, ur)), 1), face_dish_um=round(abs(at(L.rs1 + 2.4, L.bk[0], uz) - at(Ro, L.bk[0], uz)) if k == 0 else abs(at(L.Rf, L.f2[0], uz) - at(L.r2s - 3, L.f2[0], uz)), 1), tension_mid_tooth_MPa=" ".join(f"{max(v):.0f}" for v in ([max(S_[n][0:3]) for n in N if .3 < (X[n, 2] - z0)/(z1 - z0) < .7 and abs(r[n] - q_) < .06*m and r[n]*min(abs(th[n] - th[keepmid]), 9) < .06*m] or [0] for q_ in (ra + .3*m, rp))), root_skin_hoop_axial_MPa=" ".join(f"{v:.0f}" for v in (sv.mean(0) if len(sv) else (0, 0))))
print(json.dumps(row)); new = not os.path.exists(a.out)
with open(a.out, "a", newline="") as fo:
    w = csv.DictWriter(fo, row.keys())
    if new: w.writeheader()
    w.writerow(row)
