"""Build pareto.csv.  python run_pareto.py [two single stepped wolfrom cycloid] [--torque 60 --od 60 --out DIR ...]   (default: all, 145 N.m in 80 mm; see -h)
Each architecture writes parts/<name>.csv as it finishes; pareto.csv is the concatenation."""
import csv, glob, os, sys, time
from gears import *
import argparse, json
HERE = os.path.dirname(os.path.abspath(__file__))
A = argparse.ArgumentParser(description="Lightest reducers for a given torque and envelope -> OUT/pareto.csv, OUT/req.json")
A.add_argument("arch", nargs="*", help="two single stepped wolfrom cycloid (default all)")
A.add_argument("--torque", type=float, default=145, help="peak output torque, N.m"); A.add_argument("--od", type=float, default=80, help="housing outside diameter, mm (rings get od/2 - 1)")
A.add_argument("--nest", type=float, nargs="+", default=None, help="stage-1 ring outer radii allowed, mm (default 18..24 at 80 mm, scaled with od)")
A.add_argument("--ratio", type=float, nargs=2, default=(10, 37)); A.add_argument("--shock", type=float, default=2.0, help="one-off overload, multiple of peak"); A.add_argument("--bore", type=float, default=None, help="output bearing bore, mm (default od - 20)")
A.add_argument("--duty-scale", type=float, default=None, help="multiplies the gait torques (default torque/145)"); A.add_argument("--out", default=HERE)
OPT = A.parse_args(sys.argv[1:] if __name__ == "__main__" else [])
OUT = os.path.abspath(OPT.out); os.makedirs(OUT + "/parts", exist_ok=True); os.chdir(OUT)
rq = make_req(OPT.torque, OPT.od, OPT.shock, OPT.bore, OPT.duty_scale); W = 4.0*OPT.od/80       # g per mm of length: tube, 2 mm Al wall, plus stiffening (assumed)
NEST = OPT.nest or [round(x*OPT.od/80*2)/2 for x in (18, 20, 21, 22.5, 24)]
M2, M1 = ((0.5, 0.6, 0.8), (0.4, 0.5)) if OPT.od < 70 else ((0.6, 0.8), (0.5, 0.6)) if OPT.od < 90 else ((0.8, 1.0), (0.5, 0.6, 0.8))
if __name__ == "__main__": json.dump({k: v for k, v in vars(OPT).items() if k not in ("arch", "out")} | dict(nest=NEST), open("req.json", "w"), indent=1)
BB = rq.b_brg + 1.0; t0 = time.time()
log = lambda s: print(f"[{time.time()-t0:5.0f} s] {s}", flush=True)
COL = ("architecture ratio teeth module_mm face_mm planets mass_g axial_mm axial_beside_motor_mm ring_OD_mm stage1_OD_mm nest_radius_mm eff_fwd eff_back "
       "backlash_mean_arcmin backlash_max_arcmin SH_fatigue SF_fatigue SH_peak SF_peak bearing_s0 inertia_input_gmm2 centre_mm x_sun x_planet x_ring pin_mm needle_mm note").split()
def row(**k):
    k["backlash_max_arcmin"] = k["backlash_mean_arcmin"]*JMESH[2]/JMESH[1]
    return {c: (round(v, 3) if isinstance(v := k.get(c, ""), float) else v) for c in COL}
def write(name, rows):
    with open(f"parts/{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COL); w.writeheader(); w.writerows(rows)
    allr = [r for p in sorted(glob.glob("parts/*.csv")) for r in csv.DictReader(open(p))]
    with open("pareto.csv.tmp", "w", newline="") as f:
        w = csv.DictWriter(f, COL); w.writeheader(); w.writerows(allr)
    os.replace("pareto.csv.tmp", "pareto.csv")            # atomic: the motor search re-reads this file
    log(f"{name}: {len(rows)} rows, pareto.csv now {len(allr)}")
SF = ("SHf", "SFf", "SHs", "SFs", "s0"); SN = ("SH_fatigue", "SF_fatigue", "SH_peak", "SF_peak", "bearing_s0")

def two(nests=NEST):
    o = []
    for r in two_stage(rq, tuple(OPT.ratio), wax=W, nests=nests, mods=M2, mods1=M1, log=log):
        a, b = r["s1"], r["s2"]; j = lambda k, f="{:g}": f.format(a[k]) + "/" + f.format(b[k]); g = "{:.4f}"
        o.append(row(architecture="two-stage planetary, stage 1 nested", ratio=r["ratio"], teeth="s%d p%d r%d / s%d p%d r%d" % (a["zs"], a["zp"], a["zr"], b["zs"], b["zp"], b["zr"]),
            module_mm=j("m"), face_mm=j("b"), planets=j("n"), mass_g=r["mass"], axial_mm=r["axial_serial"] - TP2 + BB, axial_beside_motor_mm=r["axial_outside"] - TP2 + BB,
            ring_OD_mm=b["OD"], stage1_OD_mm=a["OD"], nest_radius_mm=r["nest"], eff_fwd=r["eff_f"], eff_back=r["eff_b"], backlash_mean_arcmin=r["backlash"], inertia_input_gmm2=r["J"],
            centre_mm=j("a", g), x_sun=j("xs", g), x_planet=j("xp", g), x_ring=j("xr", g), pin_mm=j("pin_d"), needle_mm=j("Dw"), **{n: min(a[k], b[k]) for n, k in zip(SN, SF)}))
    write("two_stage", o)

def single():
    o = []; M = simple_stage(rq, 1, (5, 11), rq.R_env, rq.N_out*rq.rev_per_cycle, rq.n_in, 3.0, (0.6, 0.8), wax=W, Rcmax=rq.R_carrier)
    for v in np.unique(np.floor(M[:, 0])):
        k = M[np.floor(M[:, 0]) == v]; r = dict(zip(CN, map(float, k[np.argmin(k[:, 1] + W*k[:, 2])]))); ax = r["axial"] - 3 + BB
        o.append(row(architecture="single planetary", ratio=r["ratio"], teeth="s%d p%d r%d" % (r["zs"], r["zp"], r["zr"]), module_mm=r["m"], face_mm=r["b"], planets=int(r["n"]), mass_g=r["mass"],
            axial_mm=ax, axial_beside_motor_mm=ax, ring_OD_mm=r["OD"], eff_fwd=r["eff_f"], eff_back=r["eff_b"], backlash_mean_arcmin=3437.75*JMESH[1]/r["a"], inertia_input_gmm2=r["J"],
            centre_mm=r["a"], x_sun=r["xs"], x_planet=r["xp"], x_ring=r["xr"], pin_mm=r["pin_d"], needle_mm=r["Dw"], **{n: r[k] for n, k in zip(SN, SF)}))
    write("single", o)

def comp(kind):
    name = ("stepped-planet planetary", "Wolfrom 3K")[kind]; o = []
    for r in compound(rq, kind, (8, 37), 1.0, W, (0.6, 0.8), (0.8, 1.0), R2max=rq.R_carrier):
        jn = bool(r["journal"]); ax = r["axial"] + (0 if kind else (2 if jn else BB - 3)); wide = r["a"] + r["pin_d"]/2 + (4 if jn else 2) > rq.R_carrier
        o.append(row(architecture=name, ratio=r["ratio"], teeth=f"s{r['zs']:.0f} p{r['zp1']:.0f}/{r['zp2']:.0f} " + (f"r{r['zr1']:.0f}/{r['zr2']:.0f}" if kind else f"r{r['zr2']:.0f}"),
            module_mm=f"{r['m1']}/{r['m2']}", face_mm=f"{r['b1']}/{r['b2']}", planets=int(r["n"]), mass_g=r["mass"], axial_mm=ax, axial_beside_motor_mm=ax, ring_OD_mm=r["OD"],
            eff_fwd=r["eff_f"], eff_back=r["eff_b"], backlash_mean_arcmin=r["backlash"], inertia_input_gmm2=r["J"], centre_mm=r["a"], x_sun=r["xs"], x_planet=f"{r['xp1']:.2f}/{r['xp2']:.2f}",
            pin_mm=r["pin_d"], needle_mm=r["Dw"], note=("planets on end journals. " if jn else "") + ("carrier too wide for a 60 mm bearing bore" if wide and not kind else ""), **{n: r[k] for n, k in zip(SN, SF)}))
    write(("stepped", "wolfrom")[kind], o)

def cyc():
    o = []
    for i in range(10, 37, 2):
        r = cycloid(rq, i)
        if r: o.append(row(architecture="cycloidal, 2 discs", ratio=float(i), teeth=f"{i} lobes / {i+1} pins, e={r['e']:.2f}", face_mm=r["b"], planets=2, mass_g=r["mass"], axial_mm=r["axial"] - 3 + BB,
            axial_beside_motor_mm=r["axial"] - 3 + BB, ring_OD_mm=r["OD"], eff_fwd=0.85, eff_back=0.80, backlash_mean_arcmin=r["backlash"], SH_fatigue=r["SHf"], SH_peak=r["SHs"], bearing_s0=r["s0"],
            inertia_input_gmm2=r["J"], note="efficiency assumed, not computed"))
    write("cycloid", o)

J = dict(two=two, single=single, stepped=lambda: comp(0), wolfrom=lambda: comp(1), cycloid=cyc)
if __name__ == "__main__":
    for k in OPT.arch or J: J[k]()
