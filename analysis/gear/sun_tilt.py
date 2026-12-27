"""Hot housing, loose output bearing: carrier 2 shifts sideways, sun 2 follows and tilts.  How far under load, and what that does to the torque at which sun 2 dents.
python sun_tilt.py --design DESIGN.json -> sun_tilt.json     Shifts at 91 C under 2 kN come from the CAD engineer (hand formula): 5 um with the outer seat pressed 55 um at least (v3.2), 11.7 with 40 (v3.1).
Model: carrier 1 is a stiff rod.  Its rear end sits in the stage-1 planets on a side spring KR (mesh 260 N/um if sun 1 were held; assumed 50 to 260), sun 2 sits in five planets, each a row of springs 15 N/mm/um along the face with crown, taper and lean."""
import json, math, os, sys
import numpy as np
import winner as W, winner_check as C, rim
W.load(sys.argv[1:]); [W.geometry(s) for s in W.STAGES]; s1, s2 = W.STAGES; KS = 15.; b, n = s2["b"], s2["n"]; z = np.linspace(-.5, .5, 401); dz = b*(z[1] - z[0])
s2 = dict(s2, ts=1.0); LEAN, TAPER, ROCK_ = s2["tilt"], s2["taper"], s2["rock"]; s2["taper"] = 0.; cw = lambda zz: math.acos(s2["m"]*zz/2*math.cos(math.radians(20))/s2["a"])
FOLLOW = 2*math.cos((cw(s2["z"][0] + s2["z"][1]) + cw(s2["z"][2] - s2["z"][1]))/2)          # the sun moves so that all planets stay equally loaded: twice the cosine of the mean working pressure angle
SHIFTS, L1, L2 = (5., 11.7), 22.9, 11.9                                  # um; mm from the middle of sun 2 to the middle of the stage-1 planets, and to carrier 1's own bearing
def row(w, lean, cr):
    """spring forces along one mesh, N/mm, that add up to w N/mm on average"""
    g = lean*(z + .5) + cr*(2*z)**2; lo, hi = -80., 400.
    for _ in range(60): d = (lo + hi)/2; lo, hi = (d, hi) if np.mean(KS*np.maximum(d - g, 0)) < w else (lo, d)
    return KS*np.maximum(d - g, 0)
def moment(T, x, cr=5., lead=0.):
    """N.mm that pushes a sun tilted by x um over the face straight again; planets at even angles, mesh loads kept equal by the floating sun"""
    w = rim.loads(s2)*T/W.KGAM[n]; base = LEAN*T/145 - TAPER + lead; M = 0.
    for k in range(n): c = math.cos(2*math.pi*k/n + .3); q = row(w, base + x*c, cr); M += -np.sum(q*z*b)*dz*c
    return M
def loaded(T, L, kr, SHIFT):
    """tilt over the face, um, once the teeth push back"""
    e = FOLLOW*SHIFT; lo, hi = 0., e/L*b
    k2 = n/2*KS*b; kth1 = 1.5*KS*1e3*s1["b"]**3/12               # N/um; N.mm/rad
    for _ in range(40):
        x = (lo + hi)/2; M = moment(T, x) + kth1*x/b*1e-3; y = e - M/L/k2 - M/L/kr; lo, hi = (x, hi) if y/L*b > x else (lo, x)
    return x, e/L*b
def dent(x, cr=5., pess=False):
    """knee torque at which sun 2 reaches its static flank limit with x um of extra lean on the worst planet"""
    lo, hi = 50., 900.
    for _ in range(40):
        T = (lo + hi)/2; q = C.static(s2, T); t = LEAN*T/145; L = C.F_LEAD + ROCK_ + x + abs(t - TAPER); K = float(C.static(s2, T, lead=L - t)["K_Hbeta"]) if pess else rim.k_face(rim.loads(s2)*T, b, L, cr)
        lo, hi = (T, hi) if q["sun_SH"]*(q["K_Hbeta"]/K)**.5 > 1 else (lo, T)
    return round(lo)
if __name__ == "__main__":
    o = dict(design=json.load(open(sys.argv[sys.argv.index("--design") + 1]))["version"], sun_moves_per_um_of_shift=round(FOLLOW, 3), tilt=[], dents=[])
    for SHIFT in SHIFTS:
      for nm, L in (("carrier 1 turns in the stage-1 planets", L1), ("carrier 1 turns in its own bearing", L2)):
        for T in (290,):
            for kr in (50., 130., 260.): x, f = loaded(T, L, kr, SHIFT); o["tilt"].append(dict(shift_um=SHIFT, pivot=nm, torque_Nm=T, side_spring_assumed_N_per_um=kr, free_um=round(f, 1), loaded_um=round(x, 1))); print(o["tilt"][-1], flush=True)
    for x in (0, 2.5, 4, 5, 6.5, 8, 9, 10, 19): o["dents"].append(dict(extra_lean_um=x, honest_Nm=dent(x), pessimistic_Nm=dent(x, pess=True), honest_with_8um_crown_Nm=dent(x, 8.))); print(o["dents"][-1], flush=True)
    json.dump(o, open((os.environ.get("KNEE_OUT") or os.path.dirname(os.path.abspath(__file__))) + "/sun_tilt.json", "w"), indent=1)
