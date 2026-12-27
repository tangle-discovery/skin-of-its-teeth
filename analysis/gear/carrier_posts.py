"""What would wider posts do for the lean of the planet pins of carrier 2?  A clean copy of the drawn carrier (3 mm front disc, rear ring from 12.9 mm, five wedge posts) with its outer radius between the plates as the parameter.
python carrier_posts.py DESIGN.json -> carrier_posts.csv.   Compare its 26.44 row with carrier_solid.csv, the CAD's own solid, before believing the other rows."""
import csv, math, os, sys
from netgen.occ import *
from ngsolve import *
import winner as W
from winner import *
H_ = os.path.dirname(os.path.abspath(__file__)); W.ROW.dir = "/tmp"; W.load(["--design", sys.argv[1]]); st = [dict(q) for q in W.STAGES]; [geometry(q) for q in st]; S = st[1]; a, d, n, b = S["a"], S["pin"], S["n"], S["b"]; T = W.T_PEAK*1e3; rap = S["m"]*S["e"][3]
rows = []; half = math.pi/n - rap/a*.985; z1 = 3.0 + b + 1; cy = lambda r, z0, t, X=0, Y=0: Cylinder(Pnt(X, Y, z0), Z, r, t); xy = lambda r, q: (r*math.cos(q), r*math.sin(q))
for ro in (26.44, 28.5):
    body = cy(ro, 0, 3) - cy(12.9, -1, 5) + cy(30, z1, 3) - cy(4, z1 - 1, 5); pins = []
    for k in range(n):
        c = 2*math.pi*(k + .5)/n; w = WorkPlane(Axes(Pnt(0, 0, 1.5), Z, X)); p = [xy(r, c + t) for r, t in ((20.4, -half), (ro - .05, -half), (ro - .05, half), (20.4, half))]; w.MoveTo(*p[0]); [w.LineTo(*q) for q in p[1:] + p[:1]]; body += w.Face().Extrude(z1)
        body += cy(3, z1 + 1, 8.2, *xy(18.8, c)) + cy(3.6, z1 + 1, 8.2, *xy(25, c)) + cy(d/2 + 1.8, z1 + 1, 2.5, *xy(a, c + math.pi/n))
        px, py = xy(a, c + math.pi/n); body -= cy(d/2, .5, z1 + 4, px, py) + cy(.35*d, -1, 3, px, py); pins.append(cy(d/2, .5, z1 + 3, px, py) - cy(.35*d, -1, z1 + 6, px, py))
    body.mat("car"); [q.mat("pin") for q in pins]; g = Glue([body] + pins)
    for f in g.faces: p_, q_ = f.bounding_box; f.name = "out" if q_.z - p_.z < 1e-3 and abs(q_.z - z1 - 9.2) < 1e-3 else "free"
    m = Mesh(OCCGeometry(g).GenerateMesh(maxh=2.8, grading=.4)); m.Curve(2)
    for hold in ("face", "seat"):
        V = VectorH1(m, order=2, dirichlet="out" if hold == "face" else ""); u, v = V.TnT(); E = m.MaterialCF({"car": 72e3, "pin": 206e3}); nu = .3; mu = E/2/(1 + nu); la = E*nu/(1 + nu)/(1 - 2*nu); e = lambda w: .5*(Grad(w) + Grad(w).trans); s = lambda w: la*Trace(e(w))*Id(3) + 2*mu*e(w)
        zone = IfPos(z - 3.5, 1, 0)*IfPos(3.5 + b - z, 1, 0); vp = Integrate(zone*CF(1), m, definedon=m.Materials("pin"))/n; rr = sqrt(x*x + y*y); t = CF((-y/rr, x/rr, 0)); A = BilinearForm(V, symmetric=True); A += InnerProduct(s(u), e(v))*dx
        if hold == "seat": A += 1e6*IfPos(rr - 29.8, 1, 0)*InnerProduct(u.Trace(), v.Trace())*ds
        pre = Preconditioner(A, "local"); A.Assemble(); f = LinearForm(V); f += KGAM[n]*T/(n*a)/vp*zone*InnerProduct(t, v)*dx("pin", bonus_intorder=4); f.Assemble(); U = GridFunction(V); U.vec.data = solvers.CG(A.mat, f.vec, pre.mat, maxsteps=6000, tol=1e-8, printrates=False); c, q = 1., 0.
        ang = 2*math.pi/n; ut = lambda zz: (lambda w: -w[0]*math.sin(ang) + w[1]*math.cos(ang))(U(m((a - .43*d)*math.cos(ang), (a - .43*d)*math.sin(ang), zz)))
        rows.append(dict(outer_radius_mm=ro, held=hold, ndof=V.ndof, post_mm2=round(half*(ro**2 - 20.4**2), 1), carrier_g=round(body.mass*2.81e-3, 1), pin_tilt_um_over_face=round(1e3*(ut(3.51) - ut(3.49 + b)), 2))); print(rows[-1], flush=True)
        with open((os.environ.get("KNEE_OUT") or H_) + "/carrier_posts.csv", "w", newline="") as fo: w_ = csv.DictWriter(fo, rows[0].keys()); w_.writeheader(); w_.writerows(rows)
