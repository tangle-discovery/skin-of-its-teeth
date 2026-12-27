"""Stage-2 carrier stiffness, 3-D FE (NGSolve, p=2): two plates, one pillar and one hollow pin per planet bonded in the plates; pin force F at the needle track, output face held.
python carrier_fe.py [design.json] [stage] -> carrier_fe<stage>.csv (stage 1: front plate held at its rim, though it really floats with sun 2)    Asks: how far does a pin tilt over the face width (compare with F_TILT in gears.py), and how stressed is the carrier?"""
import csv, math, os, sys
from netgen.occ import *
from ngsolve import *
import winner as W
from winner import *
W.ROW.dir = "/tmp"; HERE_ = os.path.dirname(os.path.abspath(__file__)); W.load(["--design", sys.argv[1] if len(sys.argv) > 1 else HERE_ + "/../../design.json"]); _st = [dict(q) for q in W.STAGES]; [geometry(q) for q in _st]; NS = int(sys.argv[2]) if len(sys.argv) > 2 else 2; S = _st[NS - 1]; T = W.T_PEAK*1000/(1 if NS == 2 else _st[1]["i"]*.98)
PD, PQ = pillar(S["a"], S["n"], S["m"]*S["e"][2], S["m"]*S["e"][3], S["m"]*S["g"][2])
def run(tp, E, b=None, window=False, pil=None, h=2.5, rear=None, hold="rim"):
    b = b or S["b"]; pil = pil or min(PD, 3*tp + 1.5); a, d, n = S["a"], S["pin"], S["n"]; rear = rear or tp; gap = b + 1; L = rear + gap + tp; ro = max(a + d/2 + 2, PQ + pil/2 + .5); ri = S["m"]*S["e"][2] + .7
    pl = lambda z, t: Cylinder(Pnt(0, 0, z), Z, ro, t) - Cylinder(Pnt(0, 0, z - 1), Z, ri, t + 2)
    body = pl(0, rear) + pl(rear + gap, tp)
    for k in range(n):
        p, q = 2*math.pi*k/n, 2*math.pi*(k + .5)/n; qr = PQ
        body += Cylinder(Pnt(qr*math.cos(q), qr*math.sin(q), 0), Z, pil/2, L)
        body -= Cylinder(Pnt(a*math.cos(p), a*math.sin(p), -1), Z, d/2, L + 2)
        if window:                                          # two lightening holes per bay, rear and front plate
            for dq in (-.36, .36): body -= Cylinder(Pnt(19*math.cos(q + dq), 19*math.sin(q + dq), -1), Z, 2.6, L + 2)
    pins = [Cylinder(Pnt(a*math.cos(2*math.pi*k/n), a*math.sin(2*math.pi*k/n), 0), Z, d/2, L) - Cylinder(Pnt(a*math.cos(2*math.pi*k/n), a*math.sin(2*math.pi*k/n), -1), Z, .35*d, L + 2) for k in range(n)]
    body.mat("car"); [p.mat("pin") for p in pins]
    g = Glue([body] + pins); vol = body.mass
    for f in g.faces:
        c = f.center
        if hold == "face" and abs(c.z - L) < 1e-3: f.name = "out"
        # hold = "rim": only the cylindrical seat in the output bearing is held, the plate is free to dish
        if hold == "rim" and abs(c.z - (L - tp/2)) < 1e-2 and f.bounding_box[1].x - f.bounding_box[0].x > 1.9*ro and f.bounding_box[1].z - f.bounding_box[0].z > .5*tp: f.name = "out"
    mesh = Mesh(OCCGeometry(g).GenerateMesh(maxh=h, grading=.4)); mesh.Curve(2)
    V = VectorH1(mesh, order=2, dirichlet="out"); u, v = V.TnT(); Em = mesh.MaterialCF({"car": E, "pin": 206e3}); nu = .3; mu = Em/2/(1 + nu); lam = Em*nu/(1 + nu)/(1 - 2*nu)
    e = lambda w: .5*(Grad(w) + Grad(w).trans); s = lambda w: lam*Trace(e(w))*Id(3) + 2*mu*e(w)
    A = BilinearForm(V, symmetric=True); A += InnerProduct(s(u), e(v))*dx; A.Assemble()
    F = KGAM[n]*T/(n*a); zone = IfPos(z - rear - .5, 1, 0)*IfPos(rear + .5 + b - z, 1, 0); vp = Integrate(zone*CoefficientFunction(1), mesh.Materials("pin") and mesh, definedon=mesh.Materials("pin"))
    rr = sqrt(x*x + y*y); t = CoefficientFunction((-y/rr, x/rr, 0)); f = LinearForm(V); f += 3*F/vp*zone*InnerProduct(t, v)*dx(definedon=mesh.Materials("pin"), bonus_intorder=4); f.Assemble()
    U = GridFunction(V); pre = Preconditioner(A, "local"); A.Assemble(); U.vec.data = solvers.CG(A.mat, f.vec, pre.mat, maxsteps=4000, tol=1e-9, printrates=False)
    ut = lambda zz: U(mesh(a - .43*d, 0.0, zz))[1]   # tangential displacement of pin 0 at its wall
    tilt = (ut(rear + .5) - ut(rear + .5 + b))*1000; dev = s(U) - Trace(s(U))/3*Id(3); vm = sqrt(1.5*InnerProduct(dev, dev))
    pts = [vm(mesh(ip[0], ip[1], ip[2])) for ip in [(qr2*math.cos(math.pi/n), qr2*math.sin(math.pi/n), zz) for qr2 in (PQ - .45*pil, PQ, PQ + .45*pil) for zz in (rear + .3, L/2, rear + gap - .3)]]
    wind = 3437.75e-3*ut(rear + .5 + b/2)/a*1000
    return dict(design=W.ROW.row["teeth"], held=hold, plate_mm=tp, rear_mm=rear, E_GPa=E/1e3, pillar_mm=round(pil, 2), h=h, ndof=V.ndof, carrier_cm3=round(vol/1e3, 3), pin_tilt_um_over_face=round(tilt, 2), windup_arcmin=round(wind, 3), stiffness_Nm_per_rad=round(T/1e3/(wind/3437.75)), pillar_vM_MPa=round(max(pts), 0))
def modulus(part):
    """E in MPa of the grade parts.csv gives this part, so that the carrier is never again checked in a metal it is not made of"""
    q = next(r for r in csv.DictReader(open(HERE_ + "/../../parts.csv")) if r["id"] == part); t = " ".join(str(v) for v in q.values())
    return next(e for w, e in (("7075", 72e3), ("6061", 69e3), ("Ti-6Al", 114e3), ("CrNiMo", 206e3), ("steel", 206e3)) if w in t)
if __name__ == "__main__":
    E = modulus(f"stage{NS}.carrier"); tp = 3.0 if NS == 2 else 2.0; out = []             # plates as drawn in cad/actuator.py (tp1, tp2)
    for kw in ([dict(h=2.5), dict(h=1.8), dict(h=2.5, b=9.5), dict(h=2.5, b=11.0)] if NS == 2 else [dict(h=1.8), dict(h=1.3)]):
        out.append(dict(run(tp=tp, E=E, **kw), face_mm=kw.get("b", S["b"]))); print(out[-1], flush=True)
        with open((os.environ.get("KNEE_OUT") or HERE_) + f"/carrier_fe{NS}.csv", "w", newline="") as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
