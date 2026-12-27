"""The pin holes of carrier 2 against two old test programmes in which metal rubbed on this very titanium, instead of against a bar cut by a rule of thumb.
python pin_rub.py run <ti|al> <mesh_mm>   solves pin_hole.py's model once (104 N·m, 16 um press; ti at 90 C, al at 20 C) and keeps the worst point by two measures -> pin_rub_<metal>_<mesh>.json
python pin_rub.py                          compares them with the tests -> pin_rub.json
Tests, read on the page images:  LOCKHEED LR 25317 (1972, AD0743515), tables II and III: polished sheet, pads of the same metal pressed on, load from 0.1 to 1 of the maximum.
    Ti-6Al-4V mill-annealed: 35 ksi ran 4 and 5 million cycles without failing (pads at 3 and 6 ksi); 50 ksi failed at 0.53 and 0.62 million; without pads 115 ksi did not fail (figure 6).   7075-T6: 15 ksi ran 2.4 million; 20 ksi failed at 0.61 million.
  KAMAN R-850, USAAVLABS TR 70-49A (1970, AD0880289), table V: annealed Ti-6Al-4V lugs, steel liners pressed in at 0.001 of the diameter (ours: 0.0008 to 0.0016), 10 million cycles, holes shot-peened (ours are not).
    alternating tangential stress at the hole that half / one in ten / one in a thousand would not survive (the last two at 90 % confidence): 25.1 / 16.6 / 10.0 ksi, said to hold whatever the steady stress up to 85 ksi."""
import json, math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); K = 6.895
def run(metal, hf):
    sys.argv = ["pin_hole.py", H + "/../../design.json", "()"] + (["ti"] if metal == "ti" else []); import pin_hole as P
    t = 90 if metal == "ti" else 20; p = 16 - P.DA_*1e-6*(t - 20)*P.d*1e3; M = P.model(3.5, 3.0, hf=hf, skin=3.0); r0, _, _, on = P.solve(M, 0, p); r, it, nd, _ = P.solve(M, 104, p, on); o = dict(metal=metal, mesh_mm=hf, ndof=nd, press_left_um=round(p, 1), torque_Nm=104)
    s = max(P.swing(r0[k], r[k]) + (k,) for k in r); w = (0,); a = (0,)
    for k in r:
        for (ph, zz, g), (_, _, q) in zip(r[k], r0[k]):
            for th in range(0, 180, 10):
                c, z = math.cos(math.radians(th)), math.sin(math.radians(th)); n = lambda G: G[0]*c*c + G[4]*z*z + 2*G[1]*c*z; hi, am = max(n(g), n(q)), abs(n(g) - n(q))/2
                w = max(w, ((hi - max(min(n(g), n(q)), 0))/2 if hi > 0 else 0, hi, ph, zz, th, k)); a = max(a, (am, hi))      # w: only the pulling part of the swing, squeezing cannot open a crack
    o.update(swt_MPa=round(s[0], 1), at_half_swing_MPa=round(s[1], 1), at_highest_MPa=round(s[2], 1), pulling_half_swing_MPa=round(w[0], 1), there_highest_MPa=round(w[1], 1), any_half_swing_MPa=round(a[0], 1), its_highest_MPa=round(a[1], 1), where=f"{w[5]} {w[2]} deg {w[3]} mm")
    json.dump(o, open(f"{H}/pin_rub_{metal}_{hf}.json", "w"), indent=1); print(o)
if __name__ == "__main__":
    if len(sys.argv) > 3: run(sys.argv[2], float(sys.argv[3])); sys.exit()
    R = [json.load(open(H + "/" + f)) for f in sorted(os.listdir(H)) if f.startswith("pin_rub_")]; ran = dict(ti=35, al=15); q = lambda S: S*K*math.sqrt(.45)                                  # highest x sqrt(half swing / highest), load ratio 0.1
    for o in R:
        o["rubbed_and_survived_swt_MPa"] = round(q(ran[o["metal"]]), 1); o["factor_rubbed_unpeened"] = round(q(ran[o["metal"]])/o["swt_MPa"], 2)
        o.setdefault("pulling_half_swing_MPa", round(o["swt_MPa"]/math.sqrt(2), 1))            # not printed by the first run: the pulling part t of a swing has t <= highest/2 and t <= half swing, so t*t <= swt*swt/2
        if o["metal"] == "ti": o["factor_lugs"] = {n: round(v*K/o["pulling_half_swing_MPa"], 2) for n, v in (("half fail", 25.1), ("one in ten", 16.6), ("one in a thousand", 10.0))}
    json.dump(dict(what=__doc__, cases=R), open(H + "/pin_rub.json", "w"), indent=1); [print({k: v for k, v in o.items()}) for o in R]
