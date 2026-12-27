"""Ring root fatigue with thin-rim bending: the swing comes from the CalculiX ring model (validation/gear/ccx_teeth.py), the duty from gait.py.
python rim.py [--design F]  -> rim.csv, one line per ccx_ring<stage>_wall<mm>[_own].csv found
A root fillet swings between hi and lo as each planet passes.  Haigh correction to a 0-to-max stress: s_eq = 2 (sa + M sm)/(1 + M), M = 0.3 (assumed, FKM-type value for steel of about 1100 MPa).
Allowable for nitrided 31CrMoV9: 840 MPa 0-to-max (2 x sigma_Flim, from memory), same S-N curve as winner_check.py.
Three load factors, all on the whole swing: "bound" = K_Hbeta as in the sizing (no crown, full tooth stiffness), "honest" = load spread over a crowned, misaligned face (k_face below), 4.7 um lead error plus carrier tilt, "none" = 1.
The rim bends as a whole, so even "honest" is on the safe side: it puts the face peak on the rim-bending part too.

For other machines, without FE:   from rim import rim_check, rim_min
  rim_min(stage, others) and rim_check(...) use thin-ring theory with two factors fitted to the FE points in ccx_ring*.csv."""
import csv, glob, json, math, os, re
import numpy as np
import winner as W, winner_check as C
from winner_check import *
M = 0.3; HERE_ = os.path.dirname(os.path.abspath(__file__))
def seq(hi, lo): return 2*((hi - lo)/2 + M*(hi + lo)/2)/(1 + M)
TILT = dict(enumerate(W.TILT))                             # um at peak torque, our machine; None -> F_TILT
CROWN = 5.0                                                # um, crown in the ring mesh = crown of the planets (v3.1: 5 um on planets, suns straight; v3 was sized with 3)
def k_face(w, b, F, C_=CROWN, c=15.0):
    """peak / mean load along the face.  w N/mm mean load, F um misalignment across b, C_ um crown drop at the ends.
    Independent springs, constant c N/mm/um.  (An earlier version softened the whole face in proportion to load below 100 N/mm; that keeps the squash
    constant and so predicts full contact at any torque, which is wrong.  A Hertz-like spring, load ~ squash^1.11, gives the same safeties within 3 %.)"""
    x = np.linspace(-.5, .5, 401); g_ = -F*x - C_*(2*x)**2; lo, hi = -60., 2000.
    for _ in range(60):                                    # approach d so that the mean of c*(d + g)+ equals w
        d = (lo + hi)/2; q = c*np.maximum(d + g_, 0)
        if q.mean() < w: lo = d
        else: hi = d
    return float(q.max()/w)
def loads(s): f = C.factors(s, s["ts"]); return f["F_per_Nm"]/s["b"]                      # tangential N/mm per N.m of output
def honest(s, T, tilt=None, **kw): return k_face(loads(s)*T, s["b"], F_LEAD + s.get("rock", 0.) + abs((F_TILT if tilt is None else tilt)*T/W.T_PEAK - s.get("taper", 0.)), **kw)
def fatigue(s, stage2, st, s1, parts, mode, tilt=None):
    """s1: equivalent stress at peak torque with load factor 1.   mode bound | honest | none"""
    T, rev = C.duty(parts) if parts else (gait_duty()[0]*C.SC(), gait_duty()[1]); A = np.maximum(np.abs(T), .5); f = C.factors(s, s["ts"])
    if mode == "bound": K = C.Kb(A, f)*(1 + f["k1"])
    elif mode == "honest": gr = np.geomspace(A.min(), max(A.max(), A.min()*1.01), 40); K = np.interp(A, gr, [honest(s, t, tilt) for t in gr])
    else: K = 1.
    N = rev*(1 if stage2 else st[1]["i"])*s["n"]*(max(1., 1/(s["n"]*.28)) if stage2 else 1); sig = s1*A/W.T_PEAK*K
    return float(C.safety(lambda S: float(np.sum(N/C.sn_bend(sig*S, 840, 1.6)))))

# ---- thin-ring theory: n equal planet forces, torque out as even shear on the outside, rim otherwise free
def ring_theory(s, wall):
    """nominal rim bending stress at 1 N/mm tangential load over one planet pitch, MPa"""
    m, zr, n, g = s["m"], s["z"][2], s["n"], s["g"]; r0 = m*(zr/2 + HFP + g[1]); t_ = wall + B_*m; Rn = r0 + wall - t_/2; rb = zr*CA/2; eps = min(g[3], 2.0); re = math.sqrt((math.sqrt(g[2]**2 - rb**2) + math.pi*CA*(eps - 1))**2 + rb**2); ae = math.acos(rb/re); psi = (math.pi/2 - 2*g[1]*TA)/zr + inv(ae) - INV; an = ae + psi
    Pr, Pt = math.sin(an)/CA, math.cos(an)/CA; cpl = Pt*(Rn - m*re); ph = np.linspace(-math.pi/n, math.pi/n, 721); M_ = 0*ph
    for k in range(n, zr//2, n):
        p_, q_, u_ = (2*v/(2*math.pi*Rn/n) for v in (Pr, Pt, -cpl)); ik = 1j*k; Vk = -Rn*(ik*p_ + q_)/(1 - k*k); M_ = M_ + (Rn*(Vk - u_)/ik*np.exp(1j*k*ph)).real
    return M_*6/t_**2
A_, C_T, B_ = 3.25, 0.68, 0.3                                # fitted to six FE points of our 80 mm machine (rings 1 and 2, walls 1.6-3.2 mm): within 10 % on both ends of the swing
COVER = dict(planets=(3, 5), module_mm=(0.5, 0.8), wall_over_module=(3.2, 5.0), root_circle_over_wall=(17, 29))
def theory(s, wall):
    """(hi, lo) root stress in the worst fillet at 1 N/mm tangential load, MPa"""
    sb = ring_theory(s, wall); return -A_*sb.min(), -A_*sb.max() - C_T/s["m"]
def rim_check(st, k, wall, swing=None, tilt=None, parts=None):
    """st: both stage dicts of winner.py after geometry() and s["ts"]; k = 0 or 1.  swing: (hi, lo, w) from FE, else ring theory.
    returns fatigue safety for the three load factors (limit 1.4 on "honest"), static safety at the shock torque, equivalent stress, and what lies outside the fitted range"""
    s = st[k]; w1 = loads(s)*W.T_PEAK; hi, lo = [v/swing[2] for v in swing[:2]] if swing else theory(s, wall); e = seq(hi, lo)*w1; tilt = TILT[k] if tilt is None else tilt; Ts = W.T_PEAK*float(W.ROW.opt.get("shock", 2.))
    r = dict(ring=k + 1, wall_mm=round(wall, 2), source="FE" if swing else "ring theory", equivalent_MPa_K1=round(e), K_honest_at_peak=round(honest(s, W.T_PEAK, tilt), 2), K_bound_at_peak=round(float(C.static(s, W.T_PEAK)["K_Hbeta"]), 2))
    for md in ("honest", "bound", "none"): r["SF_" + md] = round(fatigue(s, k, st, e, parts, md, tilt), 2); r["SF_run_" + md] = round(fatigue(s, k, st, e, C.RUN(), md, tilt), 2)
    q = honest(s, Ts, tilt); r["SF_shock_static_honest"] = round(1344/(hi*loads(s)*Ts*q), 2); r["SF_shock_static_bound"] = round(1344/(hi*loads(s)*Ts*float(C.static(s, Ts)["K_Hbeta"])), 2)
    d0 = 2*s["m"]*(s["z"][2]/2 + HFP + s["g"][1]); v = dict(planets=s["n"], module_mm=s["m"], wall_over_module=wall/s["m"], root_circle_over_wall=d0/wall); r["outside_fit"] = [n for n, x in v.items() if not COVER[n][0]*.99 <= x <= COVER[n][1]*1.01]; return r
def rim_min(st, k, limit=1.4, margin=1.1, step=0.1, tilt=None):
    """smallest wall (mm, steel outside the tooth roots) whose ring-theory safety reaches limit*margin on the gait duty and 1.0*margin at the shock; the margin covers the 10 % misfit"""
    wall = max(1.6, round(2.5*st[k]["m"], 1))
    while wall < 12*st[k]["m"]:
        r = rim_check(st, k, wall, tilt=tilt)
        if r["SF_honest"] >= limit*margin and r["SF_shock_static_honest"] >= margin: return round(wall, 2)
        wall += step
    return None
def stages(argv=None):
    W.load(argv); st = [dict(s) for s in W.STAGES]; [geometry(s) for s in st]
    for k, s in enumerate(st): s["ts"] = 1.0 if k else 1/st[1]["i"]/C.ETA2
    return st
if __name__ == "__main__":
    st = stages(); rows = []; H_ = HERE_ + "/../../validation/gear/"
    for p in sorted(glob.glob(H_ + "ccx_ring*_wall*.csv")):
        q = {r[0].split(": ")[1]: r for r in csv.reader(open(p)) if ": " in r[0]}; c = json.loads(q["case"][1]); k = int(re.search(r"ring(\d)", p).group(1)) - 1; s = st[k]
        if list(s["z"]) != c["z"] or s["n"] != c["planets"]: continue
        v = lambda n: float(q[n][5] or q[n][4]); r = rim_check(st, k, c["wall_mm"], (v("worst fillet, highest value"), v("worst fillet, lowest value"), c["w_tangential_N_mm"])); r["meshes"] = 2 if q["worst fillet, highest value"][5] else 1
        d0 = s["m"]*(s["z"][2]/2 + HFP + s["g"][1]); r["grams_vs_3.2_module"] = round(RHO*math.pi*((d0 + c["wall_mm"])**2 - (d0 + max(1.6, 3.2*s["m"]))**2)*s["b"], 1); rows.append(r)
    for k in (0, 1): rows.append(rim_check(st, k, st[k]["rim"])); print("rule of thumb: rim_min ring", k + 1, rim_min(st, k), "mm")
    for r in rows: print(r)
    with open(W.ROW.dir + "/rim.csv", "w", newline="") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
