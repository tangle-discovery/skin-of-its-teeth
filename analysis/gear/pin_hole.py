"""Stress at the edge of the pin holes in carrier 2: pressed steel pins in 7075, frictionless one-sided contact (a pin can push the plate, never pull it), press fit, load and heat together.  NGSolve, p = 2.
python pin_hole.py [design.json] [cases] [ti] -> pin_hole.csv (pin_hole_ti.csv: carrier in annealed Ti-6Al-4V)      model of carrier_fe.py (round pillars, plate held at the seat of the output bearing), mesh fine round one pin
Fatigue figure: on every plane across the plate at every point, stress swings between press alone and press plus load; Smith-Watson-Topper amplitude sqrt(highest x half swing), worst of all.  Compare with a fully reversed strength.
Press = diametral interference at 20 C; at temperature t it falls by (23.4 - 11.5)e-6 (t - 20) 10 mm (handbook expansion values, from memory)."""
import csv, math, os, sys
from netgen.occ import *
from ngsolve import *
import winner as W
from winner import *
W.ROW.dir = "/tmp"; H = os.path.dirname(os.path.abspath(__file__)); W.load(["--design", sys.argv[1] if len(sys.argv) > 1 else H + "/../../design.json"]); S = [dict(q) for q in W.STAGES][1]; geometry(S)
PD, PQ = pillar(S["a"], S["n"], S["m"]*S["e"][2], S["m"]*S["e"][3], S["m"]*S["g"][2]); a, d, n, b = S["a"], S["pin"], S["n"], S["b"]
TI = len(sys.argv) > 3 and sys.argv[3] == "ti"; EC, NUC, DA_ = (114e3, .34, 8.6 - 11.5) if TI else (72e3, .3, 11.9)          # MPa, -, 1e-6 per K more than the steel pin (handbook values, from memory)
def model(front=3.5, rear=3.0, hf=.8, h=3.0, ri=12.9, skin=1.3, ro=26.44, step=.5, wall=1.8):
    """rear plate from ri, blind step of 0.5 mm behind each pin; front plate a skin (3.0 mm as built, dict(skin=3.0); 1.3 mm in an earlier drawing) with 12 ribs, a 3 mm outer band and a boss of 6.8 mm radius round each pin, `front` high; posts to the output flange, held at their ends"""
    gap = b + 1; z1 = rear + gap; L = z1 + 9.2; pil = min(PD, 10.5); cy = lambda r, z, t, X=0, Y=0: Cylinder(Pnt(X, Y, z), Z, r, t); xy = lambda r, q: (r*math.cos(q), r*math.sin(q)); pins = []
    body = cy(ro, 0, rear) - cy(ri, -1, rear + 2) + cy(30, z1, skin) + (cy(30, z1, 3) - cy(28.3, z1 - 1, 5)) - cy(4, z1 - 1, 9)
    for k in range(12): body += Box(Pnt(5, -.6, z1), Pnt(29, .6, z1 + 3)).Rotate(Axis(Pnt(0, 0, 0), Z), 30*k + 6)
    for k in range(n):
        p, q = 2*math.pi*k/n, 2*math.pi*(k + .5)/n; X, Y = xy(a, p); body += cy(d/2 + wall, z1, front, X, Y) + cy(pil/2, 0, z1 + skin, *xy(PQ, q)) + cy(3, z1, 9.2, *xy(18.8, q)) + cy(3.6, z1, 9.2, *xy(25, q))
        body -= cy(d/2, step, L, X, Y) + cy(.35*d, -1, 3, X, Y); pins.append(cy(d/2, step, z1 + front - step, X, Y) - cy(.35*d, -1, L + 2, X, Y))
    body.mat("car"); [p.mat("pin") for p in pins]; g = Glue([body] + pins)
    for f in g.faces:
        c, bb = f.center, f.bounding_box; f.name = "free"; dz = bb[1].z - bb[0].z
        if dz < 1e-3 and abs(c.z - L) < 1e-3: f.name = "out"
        for k in range(n):
            X, Y = xy(a, 2*math.pi*k/n)
            if dz > 1 and abs(bb[1].x - bb[0].x - d) < .3 and abs(bb[1].y - bb[0].y - d) < .3 and math.hypot((bb[0].x + bb[1].x)/2 - X, (bb[0].y + bb[1].y)/2 - Y) < .2 and (bb[1].z < rear + .01 or bb[0].z > z1 - .01): f.name = "hole"; f.maxh = hf if k == 0 else 2.5
    m = Mesh(OCCGeometry(g).GenerateMesh(maxh=h, grading=.35)); m.Curve(2); return m, rear, gap, z1 + front, body.mass, step
def solve(M, T, press, on=None):
    m, rear, gap, L, _, step = M; Va, Vb = VectorH1(m, order=2, definedon="car", dirichlet="out"), VectorH1(m, order=2, definedon="pin"); V = Compress(Va)*Compress(Vb); (u, w), (v, q) = V.TnT()
    e = lambda f: .5*(Grad(f) + Grad(f).trans); lm = lambda E: (lambda nu: (E*nu/(1 + nu)/(1 - 2*nu), E/2/(1 + nu)))(NUC if E == EC else .3); s = lambda f, E: lm(E)[0]*Trace(e(f))*Id(3) + 2*lm(E)[1]*e(f)
    cx = sum(IfPos(d*d*.36 - (x - a*math.cos(2*math.pi*k/n))**2 - (y - a*math.sin(2*math.pi*k/n))**2, a*math.cos(2*math.pi*k/n), 0) for k in range(n)); cy = sum(IfPos(d*d*.36 - (x - a*math.cos(2*math.pi*k/n))**2 - (y - a*math.sin(2*math.pi*k/n))**2, a*math.sin(2*math.pi*k/n), 0) for k in range(n))
    nr = CF((x - cx, y - cy, 0))/sqrt((x - cx)**2 + (y - cy)**2); k_ = 2e6; U = GridFunction(V); rr = sqrt(x*x + y*y); t = CF((-y/rr, x/rr, 0)); zone = IfPos(z - rear - .5, 1, 0)*IfPos(rear + .5 + b - z, 1, 0); P = KGAM[n]*T*1000/(n*a)
    vp = Integrate(zone*CF(1), m, definedon=m.Materials("pin"))/n; op = lambda A, B: (B - A)*nr + press*.5e-3; on = on or CF(1); last = None
    for it in range(14):
        A = BilinearForm(V, symmetric=True); A += InnerProduct(s(u, EC), e(v))*dx("car") + InnerProduct(s(w, 206e3), e(q))*dx("pin")
        A += k_*on*((w.Trace() - u.Trace())*nr)*((q.Trace() - v.Trace())*nr)*ds("hole", bonus_intorder=2) + 30.*InnerProduct(w.Trace() - u.Trace(), q.Trace() - v.Trace())*ds("hole")       # the weak second spring only stops the pins turning
        f = LinearForm(V); f += P/vp*zone*InnerProduct(t, q)*dx("pin", bonus_intorder=4) - k_*on*press*.5e-3*((q.Trace() - v.Trace())*nr)*ds("hole", bonus_intorder=2); A.Assemble(); f.Assemble()
        U.vec.data = A.mat.Inverse(V.FreeDofs(), "sparsecholesky")*f.vec; ua, ub = U.components; g0 = GridFunction(V); g0.vec.data = U.vec; on = IfPos(op(g0.components[0], g0.components[1]), 1, 0)
        F = Integrate(k_*on*op(g0.components[0], g0.components[1])*ds("hole"), m)
        if last and abs(F/last - 1) < 2e-3: break
        last = F
    sg = s(ua, EC); o = {}
    for nm, z0, z1 in (("rear", step, rear), ("front", rear + gap, L)):
        o[nm] = [(ph, round(zz - z0, 2), sg(m(a + (d/2 + .08)*math.cos(math.radians(ph)), (d/2 + .08)*math.sin(math.radians(ph)), zz))) for ph in range(0, 360, 8) for zz in (z0 + .08, z0 + .25*(z1 - z0), (z0 + z1)/2, z1 - .25*(z1 - z0), z1 - .08)]
    return o, it + 1, V.ndof, on
def vm(g): return math.sqrt(.5*((g[0] - g[4])**2 + (g[4] - g[8])**2 + (g[8] - g[0])**2) + 3*(g[1]**2 + g[2]**2 + g[5]**2))
def swing(P0, P1):
    b = (0,)
    for (ph, zz, g), (_, _, q) in zip(P1, P0):
        for th in range(0, 180, 10):
            c, s_ = math.cos(math.radians(th)), math.sin(math.radians(th)); n_ = lambda G: G[0]*c*c + G[4]*s_*s_ + 2*G[1]*c*s_; hi, am = max(n_(g), n_(q)), abs(n_(g) - n_(q))/2
            b = max(b, (math.sqrt(max(hi, 0)*am), am, hi, ph, zz, th))
    return b
if __name__ == "__main__":
    rows = []; out = (os.environ.get("KNEE_OUT") or H) + ("/pin_hole_ti.csv" if TI else "/pin_hole.csv"); hot = lambda p, t: p - DA_*1e-6*(t - 20)*d*1e3
    CASES = ((3.5, 3.0, .8, 16, 20, (104, 145, 333)), (3.5, 3.0, .8, 8, 90, (104, 145, 333)), (3.5, 3.5, .8, 16, 20, (104, 333)), (3.5, 3.5, .8, 8, 90, (104, 333)), (3.5, 3.0, .5, 16, 20, (104,)))      # front boss, rear plate, mesh at the hole, press at 20 C, temperature, torques
    if len(sys.argv) > 2: CASES = eval(sys.argv[2])                                                       # e.g. '[(3.5, 3.0, .8, 16, 20, (104,), dict(skin=2.0))]'
    for front, rear, hf, p20, t, TT, *more in CASES:
        M = model(front, rear, hf=hf, **(more[0] if more else {})); p = max(hot(p20, t), .01); on = None; r0 = solve(M, 0, p)[0]
        for T in TT:
            r, it, nd, on = solve(M, T, p, on); f = {k: swing(r0[k], r[k]) for k in r}; k = max(f, key=lambda q: f[q][0]); top = max((vm(g), q, ph, zz) for q in r for ph, zz, g in r[q])
            rows.append(dict(front_mm=front, change=str(more[0]) if more else "as drawn", rear_mm=rear, mesh_mm=hf, press_20C_um=p20, temp_C=t, press_left_um=round(p, 1), torque_Nm=T, vM_max_MPa=round(top[0]), vM_at=f"{top[1]} {top[2]} deg {top[3]} mm", vM_press_only_MPa=round(max(vm(g) for q in r0 for _, _, g in r0[q])), swt_amplitude_MPa=round(f[k][0], 1), half_swing_MPa=round(f[k][1], 1), highest_MPa=round(f[k][2], 1), swt_at=f"{k} {f[k][3]} deg {f[k][4]} mm", swt_front_MPa=round(f["front"][0], 1), swt_rear_MPa=round(f["rear"][0], 1), iterations=it, ndof=nd, carrier_cm3=round(M[4]/1e3, 2))); print(rows[-1], flush=True)
            with open(out, "w", newline="") as fo: w = csv.DictWriter(fo, rows[0].keys()); w.writeheader(); w.writerows(rows)
