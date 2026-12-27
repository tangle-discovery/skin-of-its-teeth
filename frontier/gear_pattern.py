"""What blue paste should show on our teeth.   python frontier/gear_pattern.py -> frontier/gear_pattern.json
Springs along the face, 15 N/mm/um, 5 um lengthwise crown on the planets, tilt growing with torque, and the 8 um lead taper of the second planets (v3.1): right way round, left out, and put in backwards.
x runs from the front end (output side, -50 %) to the rear end (motor side, +50 %).  analysis/gear/rim.py softens the spring at light load (an ISO rule for load factors); that rule keeps every tooth in full contact at any load, so blue paste would prove it wrong: not used here (stiff=True).
Printed: share of the face that touches, share with a gap under 2 um (a thin smear of paste marks that too), the middle of the mark, and the load at the ends."""
import json, math, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(os.environ.get("KNEE_DESIGN") or H + "/../design.json"))["gear"]["stages"]
def face(w, tilt, crown=3., paste=2., c0=15., stiff=True):
    c = c0 if stiff else c0*min(1., max(w, 1.)/100); x = np.linspace(-.5, .5, 2001); g = -tilt*x - crown*(2*x)**2; lo, hi = -60., 400.
    for _ in range(70):
        d = (lo + hi)/2; q = c*np.maximum(d + g, 0)
        if q.mean() < w: lo = d
        else: hi = d
    on = q > 0; near = d + g > -paste; return dict(touching_pct=round(100*on.mean()), paste_pct=round(100*near.mean()), centre_pct_from_middle=round(100*float(x[on].mean())), peak_over_mean=round(float(q.max()/w), 2), end_load_over_mean=round(float(max(q[0], q[-1])/w), 2))
R = []
for k, (s, f, Kg, tp, tapers) in enumerate(((G[0], (1 + G[1]["zr"]/G[1]["zs"])*.985, 1.10, 3.7, (0.,)), (G[1], 1., 1.35, 9.3, (8., 0., -8.)))):      # tp: how far the pins lean over the face at 145 N·m, um (carrier FE); 9.3 with the bearing's rock
    for taper in tapers:
        for T in (1, 5, 20, 45, 145):
            w = Kg*T*1e3/f/(1 + s["zr"]/s["zs"])/s["n"]/(s["a_mm"]*s["zs"]/(s["zs"] + s["zp"]))/s["b_mm"]
            for err in (-2., 2.): R.append(dict(mesh=f"sun {k+1}", taper_um=taper, made_in_error_um=err, knee_Nm=T, N_per_mm=round(w, 1), **face(w, err + tp*T/145 - taper, 5.)))      # 2 um either way: made-in lead error, assumed
json.dump(R, open((os.environ.get("KNEE_OUT") or H) + "/gear_pattern.json", "w"), indent=1)
for r in R: print(*r.values())
