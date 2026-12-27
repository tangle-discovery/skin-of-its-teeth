"""Slim crossed-roller output bearing under a real knee load: every roller solved.   python bearing.py [--bore 60 --od 76 --radial 2000 --tilt 60 --axial 0 --C0 11700] [--out DIR] -> bearing.csv
Rigid rings, line contacts at +/-45 deg alternating, Palmgren contact deflection 3.84e-5 Q^0.9 / L^0.8 mm (inner + outer lumped).
Roller size is not in the listings we could open: Dw = 2.5 x 1.9 mm effective is ASSUMED, chosen so ISO 76 returns the listed C0 (the script prints how closely)."""
import argparse, csv, math, os
import numpy as np
def solve(dp, Fr, M, Fa=0., Dw=2.5, L=1.9, gap=0.0, full=True):
    """returns max roller load N, max line stress MPa, rock angle rad.   gap: radial play (+) or preload (-), mm"""
    Z = int(math.pi*dp/(Dw*(1.02 if full else 1.75))); Z -= Z % 2; p = 2*math.pi*np.arange(Z)/Z; s = np.where(np.arange(Z) % 2, 1., -1.); c = math.sqrt(.5); R = dp/2
    k = (L**.8/3.84e-5)**(1/.9)
    J = np.stack([c*np.cos(p), c*s, c*s*R*np.cos(p)/R], 1)            # radial x, axial z, rock about y (scaled by R)
    want = np.array([Fr, Fa, M*1000/R]); q = want/np.array([1e6, 1e6, 1e6])
    def f(q):
        d = J@q - gap*c; return np.where(d > 0, k*np.maximum(d, 1e-12)**(1/.9), 0), d
    for _ in range(400):
        Q, d = f(q); r = want - J.T@Q; K = J.T@((np.where(d > 0, Q/np.maximum(d, 1e-9)/.9, 0))[:, None]*J) + np.eye(3)*50
        dq = np.linalg.solve(K, r); h = 1.0
        while h > 1e-3 and np.linalg.norm(want - J.T@f(q + h*dq)[0]) > np.linalg.norm(r): h *= .5
        q = q + h*dq
        if np.linalg.norm(r) < 1e-3: break
    Q = f(q)[0]; err = np.linalg.norm(want - J.T@Q)
    assert err < 1, f"not converged {err}"
    g = Dw/dp*c; rho = 2/Dw*(1/(1 - g)); Qm = float(Q.max())
    return dict(Z=Z, Qmax_N=Qm, hertz_MPa=190*math.sqrt(Qm/L*rho), rock_rad=float(abs(q[2])/R), C0_iso76=44*(1 - g)*Z*L*Dw*c, loaded=int((Q > 0).sum()))
if __name__ == "__main__":
    A = argparse.ArgumentParser(); [A.add_argument("--" + k, type=float, default=v) for k, v in dict(bore=60, od=76, radial=2000, tilt=60, axial=0, C0=11700, C=7600).items()]; A.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__))); a = A.parse_args(); dp = (a.bore + a.od)/2; rows = []
    for nm, Fr, M, g in (("rated peak", a.radial, a.tilt, 0), ("rated peak, 5 um play", a.radial, a.tilt, .005), ("rated peak, 3 um preload", a.radial, a.tilt, -.003), ("tilt only", 0, a.tilt, 0), ("shock x2", 2*a.radial, 2*a.tilt, 0)):
        r = solve(dp, Fr, M, a.axial, gap=g); P0 = Fr + 2*M*1000/dp + .44*a.axial
        rows.append(dict(case=nm, radial_N=Fr, tilt_Nm=M, max_roller_N=round(r["Qmax_N"]), hertz_MPa=round(r["hertz_MPa"]), limit_MPa=4000, s0_solved=round((4000/r["hertz_MPa"])**2, 2), P0_formula_N=round(P0), s0_formula=round(a.C0/P0, 2), rock_arcmin=round(r["rock_rad"]*3437.75, 2), rock_um_over_9mm=round(r["rock_rad"]*9000, 2), L10_Mrev_if_constant=round((a.C/P0)**(10/3), 2)))
        print(rows[-1])
    print("ISO 76 C0 with the assumed rollers %.0f N, listed %.0f N; rollers %d" % (r["C0_iso76"], a.C0, r["Z"]))
    os.makedirs(a.out, exist_ok=True)
    with open(a.out + "/bearing.csv", "w", newline="") as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
