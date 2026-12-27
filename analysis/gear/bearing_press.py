"""What pressing the output bearing into the thin aluminium housing does to its rollers: play or preload, roller load, drag, from -20 to 90 C.
python bearing_press.py -> bearing_press.json      python bearing_press.py --ti -> bearing_fits_ti.json (carrier 2 in titanium, v3.2)
Axisymmetric FE (NGSolve, p = 3) gives how far each ring, the housing wall and the carrier rim move under even pressure; those are joined as springs with 84 rollers at 45 degrees (stiffness of bearing.py).
Assumed: ring sections as drawn in the CAD (makers do not publish them), roller 2.5 x 1.9 mm effective, all parts equally warm, friction 0.003 to 0.01, a full round housing without pads or holes, rim of carrier 2 without its ribs."""
import json, math, os, sys
import bearing
from netgen.geom2d import SplineGeometry
from ngsolve import *
DA = 23.4 - 11.5; EA, ES = 72e3, 208e3; NR = 84; RP = 34.0; C45 = math.sqrt(.5); KR = (1.9**.8/3.84e-5)**(1/.9); W = 8.0; HERE = os.path.dirname(os.path.abspath(__file__))
R, RH2, RR2, RO, RI, RL = 40.0, 37.5, 36.3, 38.0, 30.0, 39.0        # housing outside, wall behind it outside and inside, bearing seats, lock-ring thread
def body(pts, names, E, fit, race=None, hold=None, h=.3):
    """polygon in (r, z), counter-clockwise; unit pressure on `fit` (and on `race`, same total radial force): mean radial moves"""
    g = SplineGeometry(); p = [g.AppendPoint(*q) for q in pts]; [g.Append(["line", p[i], p[(i + 1) % len(p)]], bc=names.get(i, "free")) for i in range(len(p))]
    m = Mesh(g.GenerateMesh(maxh=h)); V = VectorH1(m, order=3, dirichlety=hold or ""); u, v = V.TnT(); nu = .3; la, mu = E*nu/(1 + nu)/(1 - 2*nu), E/2/(1 + nu); r = x
    e = lambda w: (grad(w)[0, 0], w[0]/r, grad(w)[1, 1], (grad(w)[0, 1] + grad(w)[1, 0])/2); a, b = e(u), e(v)
    A = BilinearForm(V, symmetric=True); A += (la*(a[0] + a[1] + a[2])*(b[0] + b[1] + b[2]) + 2*mu*(a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + 2*a[3]*b[3]))*r*dx + (0 if hold else 1e-3)*u[1]*v[1]*r*dx; A.Assemble(); inv = A.mat.Inverse(V.FreeDofs(), "sparsecholesky"); o = {}
    area = lambda n: Integrate(r*ds(n), m); mean = lambda U, n: Integrate(U[0]*r*ds(n), m)/area(n)
    for n in [fit] + ([race] if race else []):
        f = LinearForm(V); f += area(fit)/area(n)*v[0]*r*ds(n); f.Assemble(); U = GridFunction(V); U.vec.data = inv*f.vec; o[n] = [mean(U, k) for k in [fit] + ([race] if race else [])]
    return o
def model(lock, disc):
    s = {0: "x"}; ro = body([(RO, 0), (RO, 8), (RP + .5, 8), (RP + .5, 6.2), (RP + 2.8, 4), (RP + .5, 1.8), (RP + .5, 0)], {0: "fit", 3: "race", 4: "race"}, ES, "fit", "race"); ri = body([(RI, 0), (RP - .5, 0), (RP - .5, 1.8), (RP - 2.8, 4), (RP - .5, 6.2), (RP - .5, 8), (RI, 8)], {6: "fit", 2: "race", 3: "race"}, ES, "fit", "race")
    t = RL - 2 if lock else RL; ho = body([(RR2, -12), (RH2, -12), (RH2, -3.5), (R, -1), (R, 10.5), (t, 10.5), (t, 8), (RO, 8), (RO, 0), (RR2, 0)], {0: "back", 7: "fit"}, EA, "fit", hold="back")
    ca = body([(4, -1.2), (31.6, -1.2), (31.6, 0), (30, 0), (30, 8), (28.4, 8), (28.4, disc - 1.2), (4, disc - 1.2)], {3: "fit"}, EA, "fit"); return ro, ri, ho["fit"][0], -ca["fit"][0]*-1
def state(M, do, di, play):
    """do, di press on diameter, um; play: free radial play on diameter, um.  Returns approach left as play (+) / squeeze (-) on diameter, load per roller, both fit pressures"""
    ro, ri, B, S = M; do, di = max(do, 0)/2e3, max(di, 0)/2e3; ar = 2*math.pi*RO*W; ai = 2*math.pi*RI*W; lo, hi = 0., 3000.
    def close(Q):
        N = NR*Q*C45; qo, qi = N/ar, N/ai                         # outward on the outer raceway, inward on the inner
        A1, A2, A3 = ro["fit"][0], ro["fit"][1], ro["race"][1]; p = (do + A2*qo)/(A1 + B); w = A2*p - A3*qo
        a1, a2, a3 = ri["fit"][0], ri["fit"][1], ri["race"][1]; pi_ = (di + a2*qi)/(a1 + S); v = a2*pi_ - a3*qi
        return w + v - play/2e3, p, pi_
    g = close(0)[0]
    if g <= 0: return dict(play_left_um=round(-2e3*g, 1), roller_N=0, **{k: round(z, 2) for k, z in zip(("housing_MPa", "carrier_MPa"), close(0)[1:])})
    for _ in range(60):
        Q = (lo + hi)/2; lo, hi = (Q, hi) if KR*max(C45*close(Q)[0], 0)**(1/.9) > Q else (lo, Q)
    return dict(play_left_um=round(-2e3*g, 1), roller_N=round(Q), **{k: round(z, 2) for k, z in zip(("housing_MPa", "carrier_MPa"), close(Q)[1:])}, drag_Nm=[round(mu*NR*Q*RP/1e3, 1) for mu in (.003, .01)])
def titanium():
    """drag at the tightest end at -20 and 20 C, play and rock at the loosest end at 91 C, outer seat 55-65 um; titanium grows 2.9e-6 per K less than the ring"""
    ro, ri, B, S = model(True, 3.0); M = (ro, ri, B, S*EA/114e3); si = ri["fit"][1]/(ri["fit"][0] + M[3]); so = ro["fit"][1]/(ro["fit"][0] + B); rows = []
    for ib, pb in (((5, 12), (10, 15)), ((12, 20), (10, 15)), ((12, 20), (15, 20)), ((0, 8), (10, 15)), ((-8, 0), (10, 15))):
        c = state(M, 65 + 76*DA*.04, ib[1] + 60*.0029*40, pb[0]); r = state(M, 65, ib[1], pb[0]); hot = [q - 60*.0029*71 for q in ib]; left = pb[1] - si*max(hot[0], 0) - so*max(55 - 76*DA*.071, 0)
        rows.append(dict(inner_press_um=ib, arrival_play_um=pb, squeeze_at_minus20C_um=-c["play_left_um"], drag_at_minus20C_Nm=c["drag_Nm"], drag_at_20C_Nm=r["drag_Nm"], play_at_91C_um=round(left, 1), rock_at_91C_um_over_10p5_mm=round(bearing.solve(68., 2000., 60., gap=max(left, 0)/2e3)["rock_rad"]*10500, 2), inner_press_at_91C_um=[round(h, 1) for h in hot])); print(rows[-1], flush=True)
    json.dump(dict(chosen=rows[0], cases=rows, note="friction 0.003 to 0.01 assumed; nothing measured. The CAD engineer's formula with rigid rollers and stiffer seats gives 4.9 N.m at -20 C for the chosen fit (analysis/structure/hot_fits.py)"), open((os.environ.get("KNEE_OUT") or HERE) + "/bearing_fits_ti.json", "w"), indent=1)
if __name__ == "__main__":
    if "--ti" in sys.argv: titanium(); sys.exit()
    out = dict(assumed="see docstring", roller_N_at_peak_load=288, cases=[])
    for lock, disc in ((True, 3.0), (False, 1.3)):
        M = model(lock, disc); ro, ri, B, S = M; sh = [ro["fit"][1]/(ro["fit"][0] + B), ri["fit"][1]/(ri["fit"][0] + S)]; print(f"lock ring counted {lock}, carrier plate {disc}: um per MPa: ring {1e3*ro['fit'][0]:.2f}, housing {1e3*B:.2f}, inner ring {1e3*ri['fit'][0]:.2f}, carrier {1e3*S:.2f}; share of the press that reaches the raceway: outer {sh[0]:.2f}, inner {sh[1]:.2f}")
        for nm, do, di in (("decided: outer 40, inner 12 loose", 40, -12), ("decided: outer 65, inner 0", 65, 0), ("decided: outer 65, inner 12 loose", 65, -12), ("before: outer 65, inner 2", 65, 2), ("before: outer 90, inner 25", 90, 25)):
            for T in (-20, 20, 70, 90):
                for play in (10, 15, 20) if "dec" in nm else (5, 20):
                    o_, i_ = do - 76*DA*1e-3*(T - 20), di + 60*DA*1e-3*(T - 20); q = state(M, o_, i_, play); k = bearing.solve(68., 2000., 60., gap=max(q["play_left_um"], 0)/2e3)
                    out["cases"].append(dict(lock_ring=lock, plate_mm=disc, fit=nm, temp_C=T, free_play_um=play, outer_press_um=round(o_, 1), inner_press_um=round(i_, 1), share_outer=round(sh[0], 2), share_inner=round(sh[1], 2), **q, rock_um_over_10p5_mm_at_peak=round(k["rock_rad"]*10500, 2), worst_roller_at_peak_N=round(k["Qmax_N"]) if q["play_left_um"] >= 0 else None)); print({a: b for a, b in out["cases"][-1].items() if a not in ("share_outer", "share_inner", "plate_mm")})
    pre = lambda Q: -(Q/KR)**.9/C45           # squeeze on radius that gives Q on every roller
    out["with_peak_load"] = [dict(preload_N_per_roller=Q, worst_roller_N=round((q := bearing.solve(68., 2000., 60., gap=pre(Q) if Q else 0.))["Qmax_N"]), hertz_MPa=round(q["hertz_MPa"])) for Q in (0, 60, 100, 140)]; print(out["with_peak_load"])
    json.dump(out, open((os.environ.get("KNEE_OUT") or HERE) + "/bearing_press.json", "w"), indent=1)
