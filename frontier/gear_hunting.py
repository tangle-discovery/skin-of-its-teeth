"""Millwright against clockmaker: must every tooth meet every tooth, or keep the same few partners?   python frontier/gear_hunting.py -> frontier/gear_hunting.json
Two gears run in, by calculation.  Every tooth starts with its own pitch error (um, normal, sd S).  Two or so teeth share the load, so a tooth standing proud carries more:
  extra load of pair (i,j) = c * (a_i + b_j - mean of its neighbours), c = 15 N/mm/um (ISO spring rate, from memory), never less than zero.
Wear per pass on each flank = k * load.  k cancels: time is given as MEAN WEAR DEPTH, so the answer does not depend on the wear rate, which nobody can give us.
Three questions: how smooth does the pair become; what does one bad tooth do; do hard teeth in our knee ever wear enough for it to matter."""
import json, math, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); rng = np.random.default_rng(7)
def run(za, zb, w=60., S=2., c=15., depth=(0, 1, 2, 5, 10, 20), bad=0., reps=16, bad_hard=1.):
    """returns, at each mean wear depth (um, both flanks of the softer-turning gear b): rms composite pitch step, and wear of the gear-b teeth when tooth 0 of a is proud and does not wear"""
    g = math.gcd(za, zb); L = za*zb//g; out = []
    for _ in range(reps):
        a = rng.normal(0, S, za); b = rng.normal(0, S, zb); a -= a.mean(); b -= b.mean(); b0 = b.copy(); hard = np.ones(za)
        if bad: a[0] = bad; hard[0] = 1 - bad_hard
        i, j = np.arange(L) % za, np.arange(L) % zb; res = []; W = 0.; tgt = list(depth); it = 0
        while tgt:
            e = a[i] + b[j]; rel = e - .5*(np.roll(e, 1) + np.roll(e, -1)); q = np.maximum(w + c*rel/2, 0)/w
            if W >= tgt[0] - 1e-9:
                r = b0 - b; res.append((float(np.sqrt(np.mean(np.diff(np.r_[e, e[0]])**2))), float(r.max()), float(np.sort(r)[:-1].mean()))); tgt.pop(0); continue
            dq = min(.02, tgt[0] - W)                                     # um mean wear on gear b per sweep
            na = np.bincount(i, q, za)/(L/za); nb = np.bincount(j, q, zb)/(L/zb); a -= dq*(zb/za)*na*hard; b -= dq*nb; W += dq
        out.append(res)
    return np.mean(np.array(out), 0)
D = (0, 1, 2, 5, 10); R = {}
for nm, za, zb in (("ours, sun 1 on planet 1, 20 and 32: a sun tooth knows 8 partners", 20, 32), ("one tooth more, 20 and 33: it knows all 33", 20, 33), ("clockmaker, 20 and 40: it knows 2", 20, 40), ("millwright, 20 and 41: it knows all 41", 20, 41), ("ours, sun 2 on planet 2, 22 and 25", 22, 25)):
    r = run(za, zb, depth=D); q = run(za, zb, depth=D, bad=8.); R[nm] = dict(partners=zb//math.gcd(za, zb), mean_wear_um=D, step_between_teeth_um=[round(float(v), 2) for v in r[:, 0]], bad_tooth=dict(note="one sun tooth 8 um proud and too hard to wear", worst_planet_tooth_wear_um=[round(float(v), 1) for v in q[:, 1]], step_um=[round(float(v), 2) for v in q[:, 0]]))
    print(nm, R[nm])
json.dump(R, open(H + "/gear_hunting.json", "w"), indent=1)
