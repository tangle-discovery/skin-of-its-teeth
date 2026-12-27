"""Any two-stage row of pareto.csv, or a design file, in full: geometry -> winner.json.   python winner.py --ratio 27 [--dir DIR]; then winner_check.py with the same arguments.  Geometry: involute, alpha 20 deg, rack hfP 1.25, haP 1.0; tips shortened by k = sum(x) - (a - a0)/m on the external pair."""
import argparse, csv, json, math, os, sys
import numpy as np
from gears import *
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../thermal")
TP = (2.0, TP2)                                  # carrier plates, mm
TILT = (3.8, 9.3)                                # um, how far the planet pins lean over the face at peak torque, stage 1 and 2.  Stage 2: 8.4 on the CAD's own solid in titanium (carrier_solid.csv; 10.8 in 7075) + 0.9 bearing rocking
class ROW: row = {}; opt = dict(torque=145.0, od=80.0, shock=2.0); dir = os.environ.get("KNEE_OUT") or HERE
def use(r, opt, z=None, n=None, m=None, b=None, rim=(None, None)):
    """make STAGES from a pareto.csv row"""
    global STAGES, T_PEAK, OUT
    ROW.row, ROW.opt = r, opt; T_PEAK = float(opt["torque"]); sp = lambda k: [float(v) for v in str(r[k]).split("/")]
    z = z or [tuple(int(t[1:]) for t in p.split()) for p in r["teeth"].split(" / ")]; m = m or sp("module_mm"); b = b or sp("face_mm"); n = n or sp("planets")
    # an 8 mm pin takes the catalogue cage K 8x11x10 with 1.5 mm rollers, as the CAD draws it; the search had assumed 2 mm
    STAGES = [dict(name=f"stage{k + 1}", m=m[k], z=z[k], n=int(n[k]), a=sp("centre_mm")[k], x1=sp("x_sun")[k], b=b[k], pin=sp("pin_mm")[k], Dw=1.5 if sp("pin_mm")[k] == 8 else sp("needle_mm")[k], tp=TP[k], tilt=TILT[k], taper=TAPER[k], rock=ROCK[k], rim=float(rim[k] or max(1.6, RIM*m[k]))) for k in (0, 1)]
    os.makedirs(ROW.dir, exist_ok=True); OUT = ROW.dir + "/winner.json"; return STAGES
def from_design(p):
    """design.json: gear.stages (zs zp zr n m_mm b_mm, optional rim_mm = steel outside the tooth roots) + gear.pareto_row; peak torque in spec.torque_Nm"""
    d = json.load(open(p)); g = d["gear"]; t = g["stages"]; sp_ = d.get("spec", {})
    r = dict(g["pareto_row"])
    if all("xs" in q for q in t): r["x_sun"] = "/".join(str(q["xs"]) for q in t)                  # the stage list wins over the old row
    return use(r, dict(torque=sp_.get("torque_Nm", 145.0), shock=2.0, duty_scale=sp_.get("duty_scale", 1.0)), [(q["zs"], q["zp"], q["zr"]) for q in t], [q["n"] for q in t], [q["m_mm"] for q in t], [q["b_mm"] for q in t], [q.get("rim_mm") for q in t])
def load(argv=None):
    """pick a gear: a row of DIR/pareto.csv, or the design file in --design or $KNEE_DESIGN.  Results go to DIR or $KNEE_OUT"""
    A = argparse.ArgumentParser(description=__doc__); A.add_argument("--dir", default=HERE, help="folder with pareto.csv and req.json; results go there too")
    A.add_argument("--ratio", type=float, help="take the lightest two-stage row within 1.5 %% of this ratio"); A.add_argument("--teeth", help='exact teeth string, e.g. "s22 p24 r71 / s22 p25 r73"'); A.add_argument("--nest", type=float, help="largest nest radius allowed, mm")
    A.add_argument("--row", type=int, help="line number in pareto.csv, header = 1"); A.add_argument("--design", default=os.environ.get("KNEE_DESIGN"), help="design.json to build instead of a row")
    a = A.parse_args(argv); d = os.path.abspath(a.dir); ROW.dir = os.path.abspath(os.environ.get("KNEE_OUT") or d)
    if a.design: return from_design(a.design)
    q = [dict(r, line=n + 2) for n, r in enumerate(csv.DictReader(open(d + "/pareto.csv")))]
    if a.row: r = q[a.row - 2]
    else:
        q = [r for r in q if r["architecture"].startswith("two-stage") and (not a.nest or float(r["nest_radius_mm"]) <= a.nest) and (not a.teeth or r["teeth"] == a.teeth) and (not a.ratio or abs(float(r["ratio"])/a.ratio - 1) < .015)]
        assert q, "no such row"; r = min(q, key=lambda r: float(r["mass_g"]))
    assert r["architecture"].startswith("two-stage"), "full detail exists only for two-stage rows"
    return use(r, json.load(open(d + "/req.json")) if os.path.exists(d + "/req.json") else ROW.opt)
STAGES, T_PEAK, STRIDES, OUT = [], 145.0, 1e7, None
ES = dict(sun=(-0.012, -0.024), planet=(-0.012, -0.024), ring=(-0.015, -0.032))   # tooth thickness allowance on the pitch-circle chord, mm (upper, lower)
A_TOL = 0.008                                                                       # pin-circle radius tolerance, +/- mm
R = lambda v, k=4: [R(q, k) for q in v] if isinstance(v, (list, tuple)) else round(float(v), k)

ROCK = (0.0, 2.6)                                # um over the face, on top of TILT whatever the load: play that opens in the output bearing when the housing is at 91 C (15 um of play: rocks 3.7 um, of which 0.9-1.05 is in TILT)
TAPER = (0.0, 8.0)                               # um, planet teeth ground thicker per flank at the rear end, against the lean of the pins
def geometry(s):
    m, (zs, zp, zr), a, b, n = s["m"], s["z"], s["a"], s["b"], s["n"]; e = ext_mesh(zs, zp, a/m, s["x1"]); g = int_mesh(zp, zr, a/m, e[1], e[3])
    assert e[0] and g[0], f"{s['name']}: these teeth do not mesh or cannot be cut (undercut, thin tip, root fillets that do not fit): size the set again with gears.py"
    assert (zs + zr) % n == 0, "planets cannot be spaced evenly"
    x = (s["x1"], e[1], g[1]); f = lambda z, xx, sg: m*(math.pi/2 + sg*2*xx*TA)
    pd, pq = pillar(a, n, m*e[2], m*e[3], m*g[2]); s.update(e=e, g=g, i=1 + zr/zs)
    d = dict(module_mm=m, pressure_angle_deg=20, helix_deg=0, planets=n, planet_angles_deg=[360/n*k for k in range(n)], centre_distance_mm=a, centre_distance_tol_mm=A_TOL, ratio=R(1 + zr/zs, 5),
        working_pressure_angle_deg=dict(sun_planet=R(math.degrees(math.acos((zs + zp)*CA/2/(a/m)))), planet_ring=R(math.degrees(math.acos((zr - zp)*CA/2/(a/m))))),
        contact_ratio=dict(sun_planet=R(e[4], 3), planet_ring=R(g[3], 3)))
    rp = s["pin"] + 2*s["Dw"]
    d["sun"] = dict(teeth=zs, x=R(x[0]), d=R(m*zs), d_tip=R(2*m*e[2]), d_root=R(m*(zs - 2*HFP + 2*x[0])), d_base=R(m*zs*CA), face_mm=b + 0.5, tooth_thickness_at_d=R(f(zs, x[0], 1)), thickness_allowance_mm=ES["sun"])
    d["planet"] = dict(teeth=zp, x=R(x[1]), d=R(m*zp), d_tip=R(2*m*e[3]), d_root=R(m*(zp - 2*HFP + 2*x[1])), d_base=R(m*zp*CA), face_mm=b, bore_mm=rp, tooth_thickness_at_d=R(f(zp, x[1], 1)), thickness_allowance_mm=ES["planet"])
    d["ring"] = dict(teeth=zr, x=R(x[2]), d=R(m*zr), d_tip=R(2*m*g[2]), d_root=R(m*(zr + 2*HFP + 2*x[2])), d_base=R(m*zr*CA), face_mm=b, d_outer=R(2*(m*(zr/2 + HFP + x[2]) + s["rim"])), tooth_thickness_at_d=R(f(zr, x[2], -1)), thickness_allowance_mm=ES["ring"])
    d["root_fillet"] = dict(external="trochoid from rack tip radius %.3f mm" % (RFP*m), internal_radius_mm=R(0.25*m))
    d["pin"] = dict(d_mm=s["pin"], bore_mm=R(PIN_ID*s["pin"], 2), length_mm=b + 1 + 2*s["tp"], fit="pressed 4-12 um into steel carrier 1" if s["name"].endswith("1") else "pressed 8-16 um into the Ti-6Al-4V carrier, pins sorted in two size groups, plus Loctite 648; pins cooled, never pressed in dry", material="100Cr6 60 HRC (or 18CrNiMo7-6 case hardened), OD superfinished Ra 0.1")
    d["needles"] = dict(d_mm=s["Dw"], length_mm=R(b - 2.3, 2), count_per_planet=int(math.floor(math.pi*(s["pin"] + s["Dw"])/s["Dw"]*0.55)), cage="PEEK or steel K-type cage", planet_bore_fit="G6")
    two = s["name"].endswith("2"); d["carrier"] = dict(plate_thickness_mm=3.0 if two else s["tp"], plate_thickness_in_mass_sum_mm=s["tp"], plate_gap_mm=b + 1.0, pillar_used_d_mm=R(min(pd, 3*s["tp"] + 1.5), 2), plate_OD_mm=R(2*(a + s["pin"]/2 + 2), 2), pillars=n, pillar_max_round_d_mm=R(pd, 2), pillar_pitch_radius_mm=R(pq, 2), side_clearance_planet_mm=0.5, material="Ti-6Al-4V, annealed" if two else "18CrNiMo7-6, one piece with sun 2", pin_lean_um_over_face=s["tilt"])
    return d

def main():
    st = [dict(s) for s in STAGES]; m2 = {0.4: '0.08-0.12', 0.5: '0.10-0.15', 0.6: '0.12-0.18', 0.8: '0.15-0.20', 1.0: '0.18-0.25'}; G = [geometry(s) for s in st]; i1, i2 = st[0]["i"], st[1]["i"]
    ste = "18CrNiMo7-6 (or AISI 9310), case carburised and tempered, 60 +/- 2 HRC surface, core >= 30 HRC"
    out = dict(note="mm unless stated. Computed by winner.py. Tooth tolerance ISO 1328 grade 6 (external), 7 (internal).", ratio_total=i1*i2, ratio_exact="(%d+%d)(%d+%d)/(%d*%d)" % (*st[0]["z"][::2], *st[1]["z"][::2], st[0]["z"][0], st[1]["z"][0]), requirement=ROW.opt, pareto_row=ROW.row,
        stage1=G[0], stage2=G[1],
        materials=dict(sun_planet=ste, case_depth_mm={s["name"]: m2.get(s["m"], "about 0.2 m") + " (Eht550, our figure)" for s in st}, external_flank_finish="ground after hardening, Ra 0.4 um, then the grinding fuzz lightly removed; no mirror finish on both faces of a mesh; tip relief 5-8 um, 5 um crown on the planets only, suns straight; stage-2 planet teeth also 8 um thicker per flank at the rear end, rear end marked",
            ring="31CrMoV9, quenched and tempered, gas nitrided 700+ HV, case 0.10-0.15 mm (ring 1), 0.15-0.20 mm (ring 2); teeth run as nitrided, seat and face finished afterwards true to the teeth", internal_flank_finish="power skived before nitriding, Ra 0.8 um",
            allowables_MPa=dict(carburised="sigma_Hlim 1500, sigma_Flim 500 (ISO 6336-5 MQ)", nitrided="sigma_Hlim 1250, sigma_Flim 420 (ISO 6336-5 MQ, from memory)")),
        assembly=dict(stage1_carrier="front plate is one piece with the stage-2 sun; it floats radially, centred by both planet sets", stage1_sun="on the rotor shaft", stage2_carrier="front plate OD ground g5 to seat the output bearing (80 mm version: IKO CRBS608, 60x76x8); rear plate carried only by the pillars; its flex is in carrier_fe.py",
            planet_index="planets equally spaced, no timing marks needed", axial_stage1_mm=st[0]["b"] + 1 + 2*st[0]["tp"], axial_stage2_to_front_of_output_bearing_mm=st[1]["b"] + 1 + st[1]["tp"] + 9.0))
    out = dict(design=json.load(open(sys.argv[sys.argv.index("--design") + 1]))["version"] if "--design" in sys.argv else None, **out); json.dump(out, open(OUT, "w"), indent=1); return st, out
if __name__ == "__main__":
    load(); st, out = main(); print(json.dumps(out, indent=1))
