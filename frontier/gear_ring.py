"""The ring that bends: what it gives (planets share the load) and what it takes (stress swings below zero).   python frontier/gear_ring.py -> frontier/gear_ring.json
Sharing: N planets, sun free to float, each pin out of place by its own error; every planet is a spring; the ring is a thin hoop, free on the outside, no stretch (energy method, waves 2..40).
Assumed: position error 3 um (1 sd) along the push, spring of one planet with both meshes, needles and pin 45 N/um (two meshes of 15 N/mm/um on 9.5 mm in series, less bearing and pin).
Swing: highest and lowest fillet stress from NASA TP-2698 table III (Black Hawk, measured) and from validation/gear/ccx_ring2_wall2.80_own.csv (ours, computed)."""
import csv, json, math, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(H + "/../design.json")); s = d["gear"]["stages"][1]; pi = math.pi
def share(n, T, wall, sd=3., k=45., N=4000, free=True, sun=True, b=s["b_mm"], a=s["a_mm"], m=s["m_mm"], z=s["zr"]):
    rng = np.random.default_rng(3); t = wall + .3*m; R = m*(z/2 + 1.25 + s["xr"]) + wall - t/2; I = b*t**3/12; ph = 2*pi*np.arange(n)/n; al = math.radians(20); F = T*1e3/(2*n*a)/math.cos(al)     # normal force on each of the two meshes
    C = np.zeros((n, n)); P, Q = math.sin(al), math.cos(al)
    if free:
        for h in range(2, 41):
            A = P*np.cos(h*ph) - Q*np.sin(h*ph)/h; B = P*np.sin(h*ph) + Q*np.cos(h*ph)/h; C += R**3/(206e3*I*pi*(1 - h*h)**2)*(np.outer(A, A) + np.outer(B, B))*1e3       # um/N
    # unknowns: n forces, wind-up, two of sun float.   f/k + C f - wind - float.dir = -e ;  sum f = nF ;  sum f dir = 0
    D = np.stack([np.cos(ph), np.sin(ph)], 1) if sun else np.zeros((n, 2)); M = np.zeros((n + 3, n + 3)); M[:n, :n] = np.eye(n)/k + C; M[:n, n] = -1; M[n, :n] = 1; M[:n, n+1:] = -D; M[n+1:, :n] = D.T
    if not sun: M[n+1:, n+1:] = np.eye(2)
    e = rng.normal(0, sd, (N, n)); rhs = np.zeros((N, n + 3)); rhs[:, :n] = -e; rhs[:, n] = n*F; f = np.linalg.solve(M, rhs.T).T[:, :n]; top = f.max(1)/F      # backlash side not modelled: a planet that would pull is reported by min < 0
    return dict(planets=n, wall_mm=wall, ring="bends" if free else "rigid", torque_Nm=T, worst_planet_median=round(float(np.median(top)), 2), worst_planet_1_in_20=round(float(np.quantile(top, .95)), 2), idle_planets_pct=round(float((f.min(1) < 0).mean()*100), 1))
rows = [share(n, T, w, free=fr) for T in (145, 45) for n, w, fr in ((3, 2.8, False), (3, 2.8, True), (5, 2.8, False), (5, 2.8, True), (5, 6., True))]
q = {r[0].split(": ")[1]: r for r in csv.reader(open(H + "/../validation/gear/ccx_ring2_wall2.80_own.csv")) if ": " in r[0]}; hi, lo = float(q["worst fillet, highest value"][5]), float(q["worst fillet, lowest value"][5]); iso = float(q["tension at the loaded tooth"][3])
sw = [dict(ring="Black Hawk main gearbox, fillet gages (NASA TP-2698)", planets=5, high=60 + 340, low=60 - 340, handbook=330), dict(ring="Black Hawk, root gages", planets=5, high=-80 + 400, low=-80 - 400, handbook=330), dict(ring="our ring 2, 2.8 mm wall, 145 N.m", planets=5, high=round(hi), low=round(lo), handbook=round(iso))]
for r in sw: r["swing_over_handbook"] = round((r["high"] - r["low"])/r["handbook"], 2)
json.dump(dict(sharing=rows, swing_MPa=sw), open(H + "/gear_ring.json", "w"), indent=1); print(*rows, *sw, sep="\n")
