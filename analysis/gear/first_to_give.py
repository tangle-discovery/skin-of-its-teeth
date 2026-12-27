"""One sudden load, turned up until something gives: the knee torque at which each part reaches its static limit (safety 1.0), honest and pessimistic load factor.
python first_to_give.py --design F -> first_to_give.json.   Limits: ISO 6336 static values from memory (tooth), bearing makers' C0 (needles, search excerpts), whole-ring FE (rim.csv swing)."""
import csv, json, math, os, re, glob, sys
import rim, winner as W, winner_check as C
from gears import *
def torque(f):
    lo, hi = 20., 5000.
    for _ in range(50):
        q = (lo + hi)/2
        if f(q) > 1: lo = q
        else: hi = q
    return round(lo)
if __name__ == "__main__":
    st = rim.stages(); H = os.path.dirname(os.path.abspath(__file__)); o = []; res = json.load(open(W.ROW.dir + "/winner_check.json"))
    for k, s in enumerate(st):
        K = lambda T, md: rim.honest(s, T, W.TILT[k]) if md == "honest" else float(C.static(s, T)["K_Hbeta"])
        def sf(q, md): return lambda T: (lambda x, r: x[q]*(r**.5 if q.endswith("SH") else r))(C.static(s, T), float(C.static(s, T)["K_Hbeta"])/K(T, md))
        for q, nm in (("sun_SH", f"sun {k + 1}, tooth flank dents"), ("ring_SH", f"ring {k + 1}, tooth flank dents"), ("sun_SF", f"sun {k + 1}, tooth root"), ("planet_SF", f"planet {k + 1}, tooth root"), ("ring_SF", f"ring {k + 1}, tooth root, ISO formula")): o.append(dict(part=nm, honest_Nm=torque(sf(q, "honest")), pessimistic_Nm=torque(sf(q, "pess"))))
        for p in glob.glob(H + f"/../../validation/gear/ccx_ring{k + 1}_wall{s['rim']:.2f}*.csv"):
            q = {r[0].split(": ")[1]: r for r in csv.reader(open(p)) if ": " in r[0]}; hi = float(q["worst fillet, highest value"][5] or q["worst fillet, highest value"][4])/json.loads(q["case"][1])["w_tangential_N_mm"]
            o.append(dict(part=f"ring {k + 1}, tooth root, whole-ring FE", **{md + "_Nm": torque(lambda T: 1344/(hi*rim.loads(s)*T*K(T, m_))) for md, m_ in (("honest", "honest"), ("pessimistic", "pess"))}))
        t = round(res["walk_squat"][s["name"]]["needle_s0_peak"]*W.T_PEAK); o.append(dict(part=f"needles, stage {k + 1}, static rating", honest_Nm=t, pessimistic_Nm=t))
    o.sort(key=lambda r: r["honest_Nm"]); say = {"sun 2, tooth flank dents": ("stage2.sun", "teeth dent", "The skin of the second sun gear dents under its planets. It will run on, and you will hear it."), "needles, stage 2, static rating": ("stage2.needles", "rollers dent their track", "The rollers inside the second planets press dents into their pins. Nothing breaks. It grows rough."),
        "planet 2, tooth root": ("stage2.planet", "a tooth breaks", "A planet tooth cracks at its foot. This is the first thing that truly breaks."), "sun 1, tooth flank dents": ("stage1.sun", "teeth dent", "Now the first sun gear dents too.")}          # what the page draws; the rest goes under "others"
    page = [dict(part_id=say[r["part"]][0], what=say[r["part"]][1], sentence=say[r["part"]][2], honest_Nm=r["honest_Nm"], pessimistic_Nm=r["pessimistic_Nm"], src="analysis/gear/first_to_give.py" + (", needle rating from a catalogue excerpt" if "needles" in r["part"] else "")) for r in o if r["part"] in say]
    assert [q["part_id"] for q in page].index("stage2.planet") > 0 and not any("root" in r["part"] and "ISO" not in r["part"] and r["honest_Nm"] < next(q["honest_Nm"] for q in page if q["part_id"] == "stage2.planet") for r in o), "planet 2 is no longer the first tooth to break: change the sentences"
    json.dump(dict(design=json.load(open(sys.argv[sys.argv.index("--design") + 1]))["version"], limits=page, others=[r for r in o if r["part"] not in say]), open(W.ROW.dir + "/first_to_give.json", "w"), indent=1, ensure_ascii=False); [print(r) for r in o]
