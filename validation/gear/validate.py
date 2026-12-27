"""Outside checks of analysis/gear/gears.py.  Run: python validate.py   -> writes errors.csv
Each case runs in its own process because the pressure angle is a module constant."""
import os, sys, csv, math, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../analysis/gear")
if len(sys.argv) < 2:
    rows = []
    for c, a in (("shigley", 20), ("nasa28", 20), ("oh58sp", 24.6), ("oh58pr", 20.19), ("hcr", 20), ("needle", 20), ("eff", 20)):
        o = subprocess.run([sys.executable, __file__, c], env=dict(os.environ, GEAR_ALPHA=str(a), NUMBA_DISABLE_JIT="1"), capture_output=True, text=True)
        if o.returncode: print(o.stderr); sys.exit(1)
        rows += json.loads(o.stdout)
    with open(HERE + "/errors.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "quantity", "unit", "reference", "kind", "ours", "error_pct", "note"])
        for r in rows:
            e = 100*(r[5]/r[3] - 1); w.writerow(r[:5] + [round(r[5], 3), round(e, 1), r[6]])
            print(f"{r[0]:26s} {r[1]:42s} ref {r[3]:>9} {r[4]:9s} ours {r[5]:9.2f}  {e:+6.1f}%  {r[6]}")
    sys.exit()
from gears import *
case = sys.argv[1]; R = []
def add(c, q, u, ref, kind, ours, note=""): R.append([c, q, u, ref, kind, float(ours), note])

if case == "shigley":            # Budynas & Nisbett, Example 14-4: 17/52, P=10, F=1.5 in, 4 hp, 1800 rpm
    m, b, F = 2.54, 38.1, 164.8*4.448
    e = ext_mesh(17, 52, 34.5, 0.04); assert e[0]        # x = 0.04: smallest shift our undercut test accepts at z = 17
    psi = 145.04; K = 1.377*1.22
    add("Shigley ex. 14-4", "pinion bending, Kv Km Ks incl.", "psi", 6417, "textbook", F/(b*m)*e[6]*K*1.043*psi, "AGMA J vs ISO YF*YS; reference seen only in a garbled scan excerpt")
    add("Shigley ex. 14-4", "gear bending", "psi", 4854, "textbook", F/(b*m)*e[7]*K*1.052*psi, "reference recalled from the textbook, page not opened; Ks 1.052")
    add("Shigley ex. 14-4", "contact", "psi", 70360, "textbook", math.sqrt(e[5]*F/(m*b)*K*1.043)*psi, "same source caveat; ISO has Zeps and ZB, AGMA spur has mN = 1")
if case == "nasa28":             # Townsend, Coy, Zaretsky 1977, NTRS 19770025559: 28/28, P=8, contact width 2.8 mm
    m = 3.175; e = ext_mesh(28, 28, 28.0, 0.0)
    for w, sH, L in ((463e3, 1531, 23.6e6), (578e3, 1710, 11.4e6), (694e3, 1875, 4.3e6)):
        w_ = w/1000
        zb = 1.0
        pitch = math.sqrt(2*math.cos(AL)/(CA*CA*SA)*ZE*ZE*2/28*w_/m)      # Hertz at the pitch point, one pair
        add("NASA 28T fatigue rig", f"Hertz stress at pitch point, {w/1e3:.0f} N/mm", "MPa", sH, "published", pitch)
        # life predicted by the ISO S-N line we design with (MQ: 1500 MPa at 5e7, slope 13.2 below), ZLVR = 1
        sI = math.sqrt(e[5]*w_/m)                                          # same load, ISO stress (Zeps, ZB)
        N = 5e7*(1500/sI)**(math.log(5e7/1e5)/math.log(1.6))
        add("NASA 28T fatigue rig", f"pitting life, L10 test vs ISO MQ line, {w/1e3:.0f} N/mm", "Mcycles", L/1e6, "measured", N/1e6, "positive = ISO line OPTIMISTIC; reason for SH = 1.1")
    f = ext_mesh(28, 28, 28.0, 0.0)
    add("NASA 28T fatigue rig", "tooth bending at 578 N/mm", "MPa", 248, "published", 578/m*f[6], "NASA value is plain bending without stress concentration")
    yf, ys = yf_ext(28., 0., 15., f[4]); add("NASA 28T fatigue rig", "same, YF only (no concentration)", "MPa", 248, "published", 578/m*yf)
if case == "oh58sp":             # Braddock & Battles, NTRS 19830011854, tables 2-4; Krantz, NTRS 19920017312
    m = 77.429/27; e = ext_mesh(27, 35, 31.0, 0.0); assert e[0]
    for F, s, p, h, t in ((8989, 201, 230, 1131, "317 hp"), (14176, 316, 363, 1420, "500 hp")):
        b = 31.78
        add("OH-58C planetary "+t, "sun bending (all K = 1)", "MPa", s, "published", F/(b*m)*e[6], "Bell AGMA calc., tooth thickness unpublished, x = 0 used")
        add("OH-58C planetary "+t, "planet bending, sun side", "MPa", p, "published", F/(b*m)*e[7])
        add("OH-58C planetary "+t, "sun-planet Hertz", "MPa", h, "published", math.sqrt(e[5]*F/(m*b)))
    F = 1846e3/4/38.71
    add("OH-58 strain gauges", "sun fillet stress range, 4 planets, 1846 N.m", "MPa", 380, "measured", F/(31.78*m)*e[6], "gauge range includes compression; ours is the tensile peak, so should be lower")
if case == "oh58pr":
    m = 97.234/35; e = int_mesh(35, 99, 32.0, 0.0, 35/2 + 1.0); assert e[0]
    for F, p, r, h, t in ((9274, 214, 285, 698, "317 hp"), (14629, 336, 449, 878, "500 hp")):
        b = 25.4
        add("OH-58C planetary "+t, "planet bending, ring side", "MPa", p, "published", F/(b*m)*e[5])
        add("OH-58C planetary "+t, "ring bending", "MPa", r, "published", F/(b*m)*e[6]/YBR, "solid rim (YB = 1)")
        add("OH-58C planetary "+t, "planet-ring Hertz", "MPa", h, "published", math.sqrt(e[4]*F/(m*b)))
if case == "needle":             # catalogue values of the K8x11x10 cage assembly
    c, c0 = needle(8.0, 1.5, 10 - 2.3, 0.55)
    add("needle cage K8x11x10", "C dynamic", "N", 3800, "published", c, "SKF; INA lists 3950; roller fill and length were CALIBRATED on this row, not independent")
    add("needle cage K8x11x10", "C0 static", "N", 4250, "published", c0, "SKF; INA lists 4100")
if case == "eff":                # RAIPAL 3K 22:1 (teeth unpublished): compare with our own 22:1 designs
    zs, zp, z3, zr1, z4 = 20, 25, 18, 70, 63
    A = ext_mesh(zs, zp, 22.5, 0.15); B = int_mesh(zp, zr1, 22.5, A[1], A[3]); C = int_mesh(z3, z4, 22.5, 0.0, z3/2 + 1.0); assert A[0] and B[0] and C[0]
    lA, lB, lC = MU_MESH*A[8], MU_MESH*B[7], MU_MESH*C[7]
    i = (1 + zr1/zs)/(1 - zr1*z3/(zp*z4)); k = zr1*z3/(zp*z4); ea = 1 - lA - lB; eb = 1 - lB - lC
    add("RAIPAL 3K actuator 22:1", "forward efficiency", "-", 0.90, "measured", (1 + zr1/zs*ea)/(1 - k*eb)/i, "CALIBRATED: mesh friction 0.10 was chosen on this row; different teeth, same type, ratio 22.5")
    add("RAIPAL 3K actuator 22:1", "backward efficiency", "-", 0.84, "measured", (1 - k/eb)/(1 + zr1/zs/ea)*i)
if case == "eff":
    r = cycloid(dataclasses.replace(Req(), T_peak=120.0), 10)
    add("C-QDD cycloid 10:1", "output backlash", "arcmin", 7.0, "measured", r["backlash"], "arXiv 2410.16591, +/-1.3; ours rests on an assumed 0.02 mm clearance")
print(json.dumps(R))
