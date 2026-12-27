"""Checks the reducer of winner.py on the gait duty, gives stress factors, backlash and mass.  python winner_check.py -> winner_check.json
Duty: 1e7 cycles, half level-walk strides and half squats (gait.py); severe case: all running.  Every sample is weighted by output travel |w| dt.
Contact is counted per flank (torque sign), bending uses |T|.  Miner sum on the ISO S-N curves; safety = factor on STRESS that brings the sum to 1."""
import json, math, os, sys
import numpy as np
import winner as W
from winner import *
import gait
CAGE_C0 = {(10, 8): 3950, (10, 10): 5450, (8, 10): 4100}        # N, NTN K10x14x8 and K10x14x10, INA K8x11x10, search excerpts, pages not opened; other sizes by formula
def duty(parts):
    """parts: [(gait dict, cycles)] -> torque, output revolutions"""
    T, rev = [], []
    for g, n in parts:
        dt = g["T"]/len(g["t"]); T.append(g["tq"]); rev.append(abs(g["w"])*dt/2/math.pi*n)
    return np.concatenate(T), np.concatenate(rev)
def sn_contact(sig, lim, st):          # allowed cycles
    lo = lim*0.85; k1 = math.log(5e7/1e5)/math.log(st); k2 = math.log(1e10/5e7)/math.log(1/.85); s = np.maximum(sig, 1e-9)
    return np.where(s >= lim, 5e7*(lim/s)**k1, np.where(s >= lo, 5e7*(lim/s)**k2, np.inf))
def sn_bend(sig, lim, st):
    lo = lim*0.85; k1 = math.log(3e6/1e3)/math.log(st); k2 = math.log(1e10/3e6)/math.log(1/.85); s = np.maximum(sig, 1e-9)
    return np.where(s >= lim, 3e6*(lim/s)**k1, np.where(s >= lo, 3e6*(lim/s)**k2, np.inf))
def safety(damage):
    lo, hi = .2, 20.
    for _ in range(50):
        mid = math.sqrt(lo*hi)
        if damage(mid) > 1: hi = mid
        else: lo = mid
    return lo
def factors(s, Tscale, lead=None, tilt=None):
    """stress per output torque.  mesh force F = c*T;  K = 1 + x, x = k1 + T00/T from tilt (scales with load) and lead error (does not); sqrt(4x) above x = 1.
    Folded into root = kF(|T| + T0), kF including (1 + k1)."""
    lead = F_LEAD + s.get("rock", 0.) if lead is None else lead; m, (zs, zp, zr), b, n, e, g = s["m"], s["z"], s["b"], s["n"], s["e"], s["g"]; c = KGAM[n]*1000*Tscale/s["i"]/(n*m*zs/2); k = 1 + KC*(s.get("tilt", F_TILT) if tilt is None else tilt)*b/c/W.T_PEAK; w = k/(b*m)
    return dict(taper=(s.get("taper", 0.), lead, s.get("tilt", F_TILT) if tilt is None else tilt), F_per_Nm=c, T0_Nm=KC*lead*b/c/k, k1=k - 1, sun_root=c*w*e[6], planet_root=c*w*max(e[7], g[5]), ring_root=c*w*g[6], sun_flank=math.sqrt(e[5]*c*w), ring_flank=math.sqrt(g[4]*c*w), pin_N=KGAM[n]*1000*Tscale/(n*s["a"]))
def Kb(T, f):
    """load factor relative to (1 + k1).  A taper ground on the planet teeth takes off part of the lean: misalignment = lead + |lean - taper|"""
    T = np.maximum(np.abs(T), 1e-6); tp, ld, tl = f["taper"]; u = tl*T/W.T_PEAK; x = f["k1"] + f["T0_Nm"]*(1 + f["k1"])/T*(1 + (np.abs(u - tp) - u)/ld if tp else 1.); return np.where(x <= 1, 1 + x, np.sqrt(4*x))/(1 + f["k1"])
def static(s, T, **kw):
    """safeties on ISO static allowables at output torque T (not scaled by the required safety)"""
    f = factors(s, s["ts"], **kw); K = float(Kb(T, f)); r = {q: f[q + "_root"]*T*K for q in ("sun", "planet", "ring")}
    return dict(sun_SH=1500*1.6/(f["sun_flank"]*math.sqrt(T*K)), ring_SH=1250*1.3/(f["ring_flank"]*math.sqrt(T*K)), sun_SF=2500/r["sun"], planet_SF=1750/r["planet"], ring_SF=1344/r["ring"], K_Hbeta=K*(1 + f["k1"]), root_MPa=r, sun_flank_MPa=f["sun_flank"]*math.sqrt(T*K))
def line(s):
    """kF and T0 for the page.  Without taper the rule is a straight line; with one, the line through the true load factor at 1 and 0.7 times the peak"""
    f = factors(s, s["ts"])
    if not s.get("taper"): return f
    q = [t*W.T_PEAK for t in (1., .7)]; y = [t*static(s, t)["K_Hbeta"] for t in q]; al = (y[0] - y[1])/(q[0] - q[1]); r = al/(1 + f["k1"])
    return dict(f, T0_Nm=y[0]/al - q[0], k1=al - 1, **{k: f[k]*(r if k.endswith("root") else math.sqrt(r)) for k in ("sun_root", "planet_root", "ring_root", "sun_flank", "ring_flank")})
def torque_at_one(s, key="ring_SF", **kw):
    lo, hi = 1., 5000.
    for _ in range(60):
        q = (lo + hi)/2
        if static(s, q, **kw)[key] > 1: lo = q
        else: hi = q
    return lo
def check(st, parts, SHlab="", ZL=0.92):
    T, rev = duty(parts) if parts else (gait_duty()[0]*SC(), gait_duty()[1]); A = np.abs(T); res = {}
    for k, s in enumerate(st):
        ts = s["ts"]; sp = 1.0 if k else st[1]["i"]; f = factors(s, ts); i, n, (zs, zp, zr) = s["i"], s["n"], s["z"]; K = Kb(A, f)
        Ns, Np, Nr = rev*sp*(i - 1)*n, rev*sp*(i - 1)*zs/zp, rev*sp*n
        if k: Nr = Nr*max(1.0, 1/ (n*0.28))                                                      # ring 2 always meets the same teeth: a 100 deg swing passes 0.28*n planets, so load is concentrated
        r = {}
        for nm, fl, N, lim, stt in (("sun", f["sun_flank"], Ns, 1500, 1.6), ("planet", f["sun_flank"], Np, 1500, 1.6), ("ring", f["ring_flank"], Nr, 1250, 1.3)):
            sig = fl*np.sqrt(A*K); r[nm + "_SH"] = min(safety(lambda S: float(np.sum(np.where(T*sg > 0, N, 0)/sn_contact(sig*S, lim*ZL, stt/ZL)))) for sg in (1, -1))
        sg_ = 1; sH = f["sun_flank"]*math.sqrt(float((4 - s["e"][4])/3))**-1*np.sqrt(A*K)        # physical pitch-point type stress: take out ISO Zeps
        r["sun_L10_cycles_NASA9310_line"] = float(1/np.sum(np.where(T > 0, Ns, 0)/(23.6e6*(1531/np.maximum(sH, 1))**8.4))*W.STRIDES)
        for nm, fb, N, lim, stt, ym in (("sun", f["sun_root"], Ns, 1000, 2.5, 1), ("planet", f["planet_root"], Np, 1000, 2.5, .7), ("ring", f["ring_root"], Nr, 840, 1.6, 1)):
            sig = fb*A*K; r[nm + "_SF"] = safety(lambda S: float(np.sum(N/sn_bend(sig*S, lim*ym, stt))))
        r["peak145"] = static(s, W.T_PEAK); Tp = W.T_PEAK          # name kept for the page; it is the peak torque of this design
        P = f["pin_N"]; C, C0 = needle(s["pin"], s["Dw"], s["b"] - 2.3, .55); C0 = CAGE_C0.get((s["pin"], 10 if s["b"] >= 10.4 else 8), C0); Peq = float((np.sum(rev*(A*P)**(10/3))/rev.sum())**.3)
        r["needle_L10_over_need"] = (C/Peq)**(10/3)*1e6/float(Np.sum()); r["needle_s0_peak"] = C0/(P*Tp); r["needle_C_N"] = float(C); r["needle_Peq_N"] = Peq
        res[s["name"]] = r
    res["cube_mean_travel_Nm"] = float((np.sum(rev*A**3)/rev.sum())**(1/3)); res["output_rev"] = float(rev.sum()); return res
def mass(st):
    """part by part, same formulas as _stage in gears.py, so the total must equal pareto.csv"""
    o = {}
    for s in st:
        m, (zs, zp, zr), a, b, n, e, g, d, Dw, tp = s["m"], s["z"], s["a"], s["b"], s["n"], s["e"], s["g"], s["pin"], s["Dw"], s["tp"]
        rs = m*zs/2; bore = max(0., 2*(m*(zs/2 - HFP + s["x1"]) - 2.7*m)); rp = m*(zp/2 + (e[3] - zp/2 - 1)/2); D = d + 2*Dw; rfr = m*(zr/2 + HFP + g[1]); Ro = rfr + s["rim"]
        q = dict(sun=RHO*math.pi*(rs**2 - bore**2/4)*(b + .5), planets=n*RHO*math.pi*(rp**2 - D*D/4)*b, needles_cages=n*RHO*math.pi*(D*D - d*d)/4*b*.5, pins=n*RHO*math.pi*d*d/4*(b + 1 + 2*tp)*(1 - PIN_ID**2), ring=RHO*math.pi*(Ro**2 - (.5*(m*g[2] + rfr))**2)*b,
                 carrier_plates_and_pillars=float(carrier_mass(a, d, n, m*e[2], m*e[3], m*g[2], b, tp)))
        q["total"] = sum(q.values()); o[s["name"]] = q
    o["total"] = sum(o[s["name"]]["total"] for s in st); return o
def backlash(st, N=200000, seed=1):
    """output lost motion [arcmin]: each mesh play j gives j/(2a), needle play c gives c/a, stage 1 divided by i2"""
    rng = np.random.default_rng(seed); wc = np.zeros(2); mc = np.zeros(N); parts = {}
    for k, s in enumerate(st):
        g = 1 if k else 1/st[1]["i"]; a = s["a"]; t1 = math.tan(math.acos((s["z"][0] + s["z"][1])*CA/2/(a/s["m"]))); t2 = math.tan(math.acos((s["z"][2] - s["z"][1])*CA/2/(a/s["m"])))
        def term(name, lo, hi, gain):          # value range in mm -> arcmin
            v = [3437.75*g*gain*lo, 3437.75*g*gain*hi]; parts[s["name"] + " " + name] = R(v, 2); wc[0] += v[0]; wc[1] += v[1]; mc[:] += np.clip(rng.normal((v[0] + v[1])/2, (v[1] - v[0])/6, N), min(v), max(v))
        for w in ("sun", "planet"): term(f"{w} tooth thickness (sun mesh)", -ES[w][0], -ES[w][1], .5/a)
        for w in ("planet", "ring"): term(f"{w} tooth thickness (ring mesh)", -ES[w][0], -ES[w][1], .5/a)
        term("centre distance", -A_TOL, A_TOL, abs(2*t1 - 2*t2)*.5/a)      # +da opens the sun mesh, closes the ring mesh
        c = (.006, .025) if k else (.005, .019)                            # diametral needle play: pin h5 in G6 bore
        term("needle radial play", *c, 1/a)
    q = np.percentile(mc, [.135, 50, 99.865]); f = 0.42*1000/3437.75
    return dict(contributions_arcmin=parts, worst_case_arcmin=R(list(wc), 1), statistical_3sigma_arcmin=R([q[0], q[2]], 1), median_arcmin=R(q[1], 1), foot_mm_at_420mm=dict(worst=R(list(wc*f), 2), statistical=R([q[0]*f, q[2]*f], 2), median=R(q[1]*f, 2)),
        output_bearing="radial play moves the carrier sideways, not in rotation: no first-order term. As rocking: play/0.068 m, assumed 0-5 um (C1 preload class) = 0-0.25 arcmin of side tilt")
ETA2 = 0.98
SC = lambda: W.ROW.opt.get("duty_scale") or W.T_PEAK/145
def G_(k): g = dict(gait.walk() if k == "w" else gait.squat() if k == "s" else gait.walk(gait="run")); g["tq"] = g["tq"]*SC(); return g
W1 = lambda: [(G_("w"), W.STRIDES/2), (G_("s"), W.STRIDES/2)]
RUN = lambda: [(G_("r"), W.STRIDES)]
if __name__ == "__main__":
    W.load(); st, o_ = W.main()
    for k, s in enumerate(st): s["ts"] = 1.0 if k else 1/st[1]["i"]/ETA2
    r = dict(design=o_["design"], teeth=W.ROW.row.get("teeth"), T_peak=W.T_PEAK, walk_squat=check(st, W1()), duty_with_1pct_running=check(st, None), run=check(st, RUN()), mass_g=mass(st), backlash=backlash(st)); Ts = W.T_PEAK*float(W.ROW.opt["shock"])
    r["mass_g"]["pareto_csv_g"] = float(W.ROW.row["mass_g"])
    r["shock"] = dict(torque_Nm=Ts, note="static root and flank safety on ISO 6336 allowables, misalignment scaled to the shock load", **{s["name"]: static(s, Ts) for s in st},
        output_torque_where_safety_is_1={s["name"]: {k: torque_at_one(s, k) for k in ("sun_SF", "planet_SF", "ring_SF", "sun_SH", "ring_SH")} for s in st})
    r["misalignment"] = dict(assumed_um_at_peak=[F_LEAD + v for v in W.TILT], lead_um=F_LEAD, tilt_um=list(W.TILT), planet_taper_um=list(W.TAPER), hot_bearing_rock_um=list(W.ROCK), stage2_at_peak={f"{q:g}_um_total": {k: v for k, v in static(st[1], W.T_PEAK, lead=q - W.TILT[1]).items() if k in ("K_Hbeta", "ring_SF", "sun_SH")} for q in (F_LEAD + W.TILT[1], 2*F_LEAD + W.TILT[1], 17, 25)},
        total_um_where_ring2_root_safety_is_1_at_peak=next((q for q in range(5, 400) if static(st[1], W.T_PEAK, lead=q - W.TILT[1])["ring_SF"] < 1), None))
    r["stress_factors"] = dict(formula="root = kF*(|T|+T0) MPa; flank = kH*sqrt(|T|+T0) MPa, T in N.m at the output, valid for |T| >= T0 (T0 is the face-load-factor offset, k1 the tilt part already inside kF; at small |T| the true factor is lower)",
        note_taper="stage 2: its planets carry a taper, so the line is fitted to be exact at the peak torque and at 0.7 of it; at half the peak it reads about 15 % low",
        **{s["name"]: {k: R(v, 4) for k, v in line(s).items() if k != "taper"} for n, s in enumerate(st)})
    json.dump(r, open(W.ROW.dir + "/winner_check.json", "w"), indent=1, default=float)
    print(json.dumps(r, indent=1, default=lambda v: float(v)))
