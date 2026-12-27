"""Full detail of the recommended nested two-stage reducers. python detail.py [nest_radius] -> detail.json and a printed sheet.
The 'hand' block is written from scratch with textbook formulas and does not call the stress code in gears.py."""
import json, sys, math
from gears import *
from run_pareto import rq, W
R = float(sys.argv[1]) if len(sys.argv) > 1 else 24
D = two_stage(rq, (14, 31), wax=W, nests=(R,)); out = []
for want in (15, 20, 25, 30):
    r = min(D, key=lambda q: abs(q["ratio"] - want)); d = dict(target=want, ratio=r["ratio"], gear_mass_g=r["mass"], eff_fwd=r["eff_f"], eff_back=r["eff_b"], inertia_gmm2=r["J"], stages=[])
    for nm, s, Tout, tp in (("stage1", r["s1"], rq.T_peak/r["s2"]["ratio"]/r["s2"]["eff_f"], 2.0), ("stage2", r["s2"], rq.T_peak, TP2)):
        m, zs, zp, zr, a, b, n = (s[k] for k in ("m", "zs", "zp", "zr", "a", "b", "n")); aw = a/m
        e = ext_mesh(zs, zp, aw, s["xs"]); g = int_mesh(zp, zr, aw, e[1], e[3]); kg = KGAM[int(n)]; i = s["ratio"]
        geo = dict(module=m, planets=int(n), z=[int(zs), int(zp), int(zr)], x=[s["xs"], e[1], g[1]], centre=a, face=b,
            sun=dict(d=m*zs, da=2*m*e[2], df=m*(zs - 2*HFP + 2*s["xs"])), planet=dict(d=m*zp, da=2*m*e[3], df=m*(zp - 2*HFP + 2*e[1]), bore=s["pin_d"] + 2*s["Dw"]),
            ring=dict(d=m*zr, da=2*m*g[2], df=m*(zr + 2*HFP + 2*g[1]), OD=s["OD"]), pin=dict(d=s["pin_d"], bore=0.7*s["pin_d"], length=b + 1 + 2*tp),
            needles=dict(d=s["Dw"], length=b - 2.3, count=math.floor(math.pi*(s["pin_d"] + s["Dw"])/s["Dw"]*(.96 if s["full"] else .55)), full_complement=bool(s["full"])),
            plates=dict(thickness=tp, OD=2*(a + s["pin_d"]/2 + 2), gap=b + 1), axial=b + 1 + 2*tp, eps=[e[4], g[3]], gap_between_planets=2*a*math.sin(math.pi/n) - 2*m*e[3])
        # ---- hand: load, Hertz at the pitch point, Lewis-type root stress with an FE-checked factor 2.75 (validation/gear/fe_tooth.csv)
        F = kg*Tout*1000/i/(n*m*zs/2); w = math.acos((zs + zp)*CA/2/aw); r1, r2 = m*zs/2*CA/math.cos(w), m*zp/2*CA/math.cos(w)
        rho = r1*r2/(r1 + r2)*math.sin(w); Fn = F/CA; kh = lambda x: 1 + x if x < 1 else 2*math.sqrt(x); KH = kh((KB0 + KC*F_TILT)*b/F)       # second branch: only part of the face carries (ISO 6336-1)
        sH = 0.418*math.sqrt(Fn*KH/b*206e3/rho); sF = 2.75*F*KH/(b*m); Pb = kg*Tout*1000/(n*a)
        N1 = rq.N_out*rq.rev_per_cycle*(i - 1)*n*(r["s2"]["ratio"] if nm == "stage1" else 1)
        sHe = 0.418*math.sqrt(Fn*rq.eq(rq.p_nasa)/rq.T_peak*kh(KC*F_TILT*b/F + KB0*b/(F*rq.eq(rq.p_nasa)/rq.T_peak))/b*206e3/rho)
        Ln = 23.6e6*(1531/sHe)**8.4                       # NASA VAR 9310 L10 line, ln(23.6/4.3)/ln(1875/1531) = 8.4
        geo["hand"] = dict(T_out=Tout, F_mesh=F, KHbeta=KH, hertz_peak=sH, root_peak=sF, pin_load=Pb, needle_pressure_s0=s["s0"], hertz_eq=sHe, sun_cycles=N1, nasa_L10_cycles=Ln, nasa_L10_over_need=Ln/N1)
        geo["code"] = {k: s[k] for k in ("SHf", "SFf", "SHs", "SFs", "s0", "life", "pin_MPa")}
        geo["code"]["hertz_peak_ISO"] = math.sqrt(e[5]*F*KH/(m*b)); geo["code"]["root_peak_ISO"] = [F*KH/(b*m)*e[6], F*KH/(b*m)*e[7], F*KH/(b*m)*g[5], F*KH/(b*m)*g[6]]
        geo["mass"] = {k: s[k] for k in ("m_sun", "m_planets", "m_ring", "m_carrier", "mass")}
        d["stages"].append(geo)
    a1, a2, i2 = r["s1"]["a"], r["s2"]["a"], r["s2"]["ratio"]
    d["backlash_arcmin"] = {k: 3437.75*(j/a2 + j/a1/i2) for k, j in zip(("min", "mean", "max"), JMESH)}
    d["backlash_arcmin"]["rss_band"] = 3437.75*0.018*math.hypot(1/a2/math.sqrt(2), 1/a1/i2/math.sqrt(2))
    out.append(d)
json.dump(out, open("detail.json", "w"), indent=1)
f = lambda v: "/".join(f(x) for x in v) if isinstance(v, (list, tuple)) else (f"{v:.4g}" if isinstance(v, float) else str(v))
for d in out:
    print("\n##", {k: round(v, 3) if isinstance(v, float) else v for k, v in d.items() if k not in ("stages",)})
    for s in d["stages"]:
        for k, v in s.items(): print("  ", k, {a: f(b) for a, b in v.items()} if isinstance(v, dict) else f(v))
