"""How far do the planet pins of carrier 2 lean, on the solid the CAD really draws (pockets, bosses, windows), instead of the plain plates of carrier_fe.py?
python carrier_solid.py DESIGN.json stage2.carrier.step [--h 3 2.2] [--stage 1] [--z rear0,rear1,front0,front1] [--E 114 for titanium, GPa] [--tag text] -> carrier_solid<tag>.csv     Pins bonded in 7075, pin force at the needle track, held at the seat of the output bearing, at the flange face, or both (face fixed, seat kept round).  NGSolve, p = 2."""
import csv, math, os, sys
from netgen.occ import *
from ngsolve import *
import winner as W
from winner import *
opt = lambda k, v: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else v; NS = int(opt("--stage", 2)); HS = [float(q) for q in opt("--h", "3.0,2.2").split(",")]; HOLD = opt("--hold", "face,seat" if NS == 2 else "hub,rim").split(","); H_ = os.path.dirname(os.path.abspath(__file__)); W.ROW.dir = "/tmp"; W.load(["--design", sys.argv[1]]); st = [dict(q) for q in W.STAGES]; [geometry(q) for q in st]; S = st[NS - 1]; a, d, n, b = S["a"], S["pin"], S["n"], S["b"]; T = W.T_PEAK*1e3/(1 if NS == 2 else st[1]['i']*.98); EC = 1e3*float(opt("--E", 72 if NS == 2 else 206))
body = OCCGeometry(sys.argv[2]).shape; holes = []
for f in body.faces:
    p, q = f.bounding_box; dx_, dy_ = q.x - p.x, q.y - p.y; X, Y = (p.x + q.x)/2, (p.y + q.y)/2
    if abs(dx_ - d) < .1 and abs(dy_ - d) < .1 and q.z - p.z > 1 and abs(math.hypot(X, Y) - a) < .1: holes.append((math.atan2(Y, X), p.z, q.z))
ang = []; [ang.append(t) for t, _, _ in holes if not any(abs(math.remainder(t - r, 2*math.pi)) < .01 for r in ang)]; z0 = min(h[1] for h in holes); r1 = min(h[2] for h in holes); f0 = max(h[1] for h in holes); z1 = max(h[2] for h in holes); 
if "--z" in sys.argv: z0, r1, f0, z1 = [float(q) for q in opt("--z", "").split(",")]          # pin seats given by hand where the holes are not whole cylinders
zb = (r1 + f0 - b)/2; zmax = body.bounding_box[1].z
print("holes", len(holes), "pins", len(ang), "rear hole", round(z0, 2), round(r1, 2), "front hole", round(f0, 2), round(z1, 2), "top", round(zmax, 2), "cm3", round(body.mass/1e3, 2), flush=True); assert len(ang) == n
xy = lambda t: (a*math.cos(t), a*math.sin(t)); R_ = d/2 + .004; pins = [Cylinder(Pnt(*xy(t), z0), Z, R_, z1 - z0) - Cylinder(Pnt(*xy(t), z0 - 1), Z, .35*d, z1 - z0 + 2) for t in ang]
body.mat("car"); [p.mat("pin") for p in pins]; g = Glue([body] + pins)
for f in g.faces:
    p, q = f.bounding_box; f.name = "free"
    if abs(q.x - p.x - 60) < .1 and abs(q.y - p.y - 60) < .1 and q.z - p.z > 4: f.name = "seat"
    if q.z - p.z < 1e-3 and abs(q.z - zmax) < .02: f.name = "face" if NS == 2 else "hub"            # hub: where sun 2 grows out of carrier 1
    if NS == 1 and abs(q.x - p.x - 38.8) < .2 and p.z > 15 and q.z - p.z < 3: f.name = "rim"
rows = []
for h in HS:
    m = Mesh(OCCGeometry(g).GenerateMesh(maxh=h, grading=.4)); m.Curve(2)
    for hold in HOLD:
        V = VectorH1(m, order=2, dirichlet="face" if hold == "both" else hold); u, v = V.TnT(); E = m.MaterialCF({"car": EC, "pin": 206e3}); nu = .3; mu = E/2/(1 + nu); la = E*nu/(1 + nu)/(1 - 2*nu); e = lambda w: .5*(Grad(w) + Grad(w).trans); s = lambda w: la*Trace(e(w))*Id(3) + 2*mu*e(w)
        zone = IfPos(z - zb, 1, 0)*IfPos(zb + b - z, 1, 0); vp = Integrate(zone*CF(1), m, definedon=m.Materials("pin"))/n; rr = sqrt(x*x + y*y); t = CF((-y/rr, x/rr, 0)); A = BilinearForm(V, symmetric=True); A += InnerProduct(s(u), e(v))*dx
        if hold == "both": nr = CF((x, y, 0))/sqrt(x*x + y*y); A += 1e6*(u.Trace()*nr)*(v.Trace()*nr)*ds("seat")          # flange carries the torque, the bearing only keeps the seat round
        pre = Preconditioner(A, "local"); A.Assemble()
        f = LinearForm(V); f += KGAM[n]*T/(n*a)/vp*zone*InnerProduct(t, v)*dx("pin", bonus_intorder=4); f.Assemble(); U = GridFunction(V); U.vec.data = solvers.CG(A.mat, f.vec, pre.mat, maxsteps=5000, tol=1e-8, printrates=False)
        def ut(k, zz): c, q = math.cos(ang[k]), math.sin(ang[k]); w = U(m((a - .43*d)*c, (a - .43*d)*q, zz)); return -w[0]*q + w[1]*c
        tl = [1e3*(ut(k, zb + .01) - ut(k, zb + b - .01)) for k in range(n)]; rows.append(dict(design=W.ROW.row["teeth"], held=hold, h=h, ndof=V.ndof, carrier_cm3=round(body.mass/1e3, 2), face_mm=b, pin_tilt_um_over_face=round(sum(tl)/n, 2), tilt_largest=round(max(tl), 2), tilt_smallest=round(min(tl), 2), windup_arcmin=round(3437.75*sum(ut(k, zb + b/2) for k in range(n))/n/a, 3), E_GPa=EC/1e3)); print(rows[-1], flush=True)
        with open((os.environ.get("KNEE_OUT") or H_) + "/carrier_solid" + opt("--tag", "") + ".csv", "w", newline="") as fo: w_ = csv.DictWriter(fo, rows[0].keys()); w_.writeheader(); w_.writerows(rows)
