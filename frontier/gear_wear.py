"""How long would our smallest teeth last if they wore like the Space Shuttle's?   python frontier/gear_wear.py -> frontier/gear_wear.json
NASA/TM-2017-219405 ch. 4: hardened 9310 spur gears, 28 teeth, 3.175 mm module, space grease, rocking +-28 deg at 4 Hz in air, 1.1 GPa at the pitch line: 1.2 nm of depth at the worst place per rock (= two passes).
Archard: depth = k x pressure x sliding distance.  Take k from that test, move it to our sun gears with our own gait, and see what is left of the case.
Sliding distance of one point per pass = footprint width x |slip| / rolling speed, at the end of the active flank where it is worst (load there halved: two pairs share).  Load factor on the face = 1.4 (rim.py, "honest").
Film: Dowson-Higginson line contact at the pitch point, oil of the chosen grease 0.12 Pa.s and 1.5e-8 1/Pa (both assumed from its grade)."""
import json, math, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../analysis/thermal"); import gait
G = json.load(open(H + "/../design.json"))["gear"]["stages"]; pi = math.pi; Es = 206e3/(2*(1 - .09)); al = math.radians(20)
def flank(z1, z2, m, a, x1, x2):
    """slip = |v1 - v2| / v of gear 1's surface, and radius of relative curvature, at the root end and tip end of gear 1's active flank, and at the pitch point"""
    rb1, rb2 = m*z1*math.cos(al)/2, m*z2*math.cos(al)/2; aw = math.acos((rb1 + rb2)/a); N = a*math.sin(aw); k = 1.0; dy = x1 + x2 - (a - m*(z1 + z2)/2)/m
    ra1, ra2 = m*(z1/2 + x1 + k - dy), m*(z2/2 + x2 + k - dy); hi = math.sqrt(ra1**2 - rb1**2); lo = N - math.sqrt(ra2**2 - rb2**2); r1 = a*z1/(z1 + z2)*math.sin(aw)
    f = lambda c: dict(c=c, slip=abs(c - (N - c)*z1/z2)/c, R=c*(N - c)/N)
    return f(lo), f(hi), f(r1), rb1, aw
def press(w, R): b = math.sqrt(4*w*R/(pi*Es)); return 2*w/(pi*b), 2*b
def PS(w, pt): p, tb = press(w, pt["R"]); return p*pi/4*tb*pt["slip"]              # N/mm2 x mm per pass
# NASA rig: standard 28/28 gears
lo, hi, pp, rb, aw = flank(28, 28, 3.175, 88.9, 0, 0); w = 1100**2*pi*pp["R"]/Es; unit = max(PS(w/2, lo), PS(w/2, hi)); k = 1.2e-6/2/unit
vN = 2*pi*4*math.radians(28)*44.45e-3*math.sin(aw)
def film(U, R, w, eta=.12, alf=1.5e-8):                                            # U mean rolling speed m/s; R mm; w N/mm -> um
    E = 2*Es*1e6; return 2.65*(eta*U/(E*R*1e-3))**.7*(alf*E)**.54*(w*1e3/(E*R*1e-3))**-.13*R*1e3
g = gait.walk(); th, tq = g["ang"], np.maximum(np.abs(g["tq"]), 1.); dth = np.abs(np.diff(np.r_[th, th[0]])); i2 = 1 + G[1]["zr"]/G[1]["zs"]; out = dict(k_mm2_per_N=k, nasa=dict(peak_rolling_speed_m_s=round(vN, 2), load_N_per_mm=round(w), slip_at_worst=round(max(lo["slip"], hi["slip"]), 2)))
for n, s, f, sp, sh in (("sun 1", G[0], i2, i2*G[0]["zr"]/G[0]["zs"], 1.10), ("sun 2", G[1], 1., G[1]["zr"]/G[1]["zs"], 1.35)):
    lo, hi, pp, rb, aw = flank(s["zs"], s["zp"], s["m_mm"], s["a_mm"], s["xs"], s["xp"]); T1 = tq*1e3/(f*(1 + s["zr"]/s["zs"]))/.98; Fn = sh*T1/s["n"]/rb/s["b_mm"]*1.4
    dep = sum(k*max(PS(q/2, lo), PS(q/2, hi))*d/(2*pi)*sp*s["n"] for q, d in zip(Fn, dth)); npass = dth.sum()/(2*pi)*sp*s["n"]; case = .125 if s["m_mm"] == .5 else .2
    v = np.abs(g["w"])*sp*pp["c"]*1e-3; vm = float(np.average(v, weights=dth)); qm = float(np.average(Fn, weights=dth)); need = case/3/(dep*1e7)
    out[n] = dict(passes_per_stride=round(npass, 1), mean_pressure_MPa=round(press(qm, pp["R"])[0]), mean_rolling_speed_m_s=round(vm, 2), film_um=round(film(vm, pp["R"], qm), 3), wear_nm_per_stride_at_shuttle_rate=round(dep*1e6, 1), strides_until_case_gone=round(case/dep), hours_walking=round(case/dep*g["T"]/3600), wear_must_be_slower_by=round(1/need), depth_um_after_1e7_strides_at_1_600th=round(dep*1e10/600, 1), case_mm=case)
out["note"] = "1/600 is NASA's own ratio between this grease test and the same gears in fast oil. 'must be slower' = to lose no more than a third of the case in 1e7 strides. Case depth 0.125 mm: gear notes; 0.2 mm for stage 2 assumed."
json.dump(out, open(H + "/gear_wear.json", "w"), indent=1); print(json.dumps(out, indent=1))
