"""How small a wobble leaves every roller rocking inside its own footprint?   python frontier/gear_dither.py -> frontier/gear_dither.json
For each rolling contact in the knee: the footprint width 2b (Hertz), how far the contact point walks per degree of knee, and so
  own  = knee swing (total, not +/-) that walks the contact by exactly one footprint: below it the middle of the footprint is never uncovered
  next = knee swing that walks each roller to its neighbour's place: above it every bit of track is swept by a roller that has been somewhere else
Then the same sum on Almen's 1937 test machine, whose travel, load and pressure are printed.
Crossed rollers: 84 in the ring, but every second one faces the other way, so a track has 42.
Assumed (no data sheet opened): roller counts, rotor-ball sizes, rotor-bearing load 25 N, 5/Z rule for the most loaded roller, steel on steel, dry Hertz contact."""
import json, math, os
from scipy.special import ellipk, ellipe
from scipy.optimize import brentq
H = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(H + "/../design.json"))["gear"]["stages"]; pi = math.pi
Ep = 206e3/(1 - .3**2)                                           # N/mm2; 1/E* = 2(1-v2)/E
def line(w, r1, r2):                                             # w N/mm, radii mm (r2 < 0: hollow) -> half width, peak pressure
    R = 1/(1/r1 + 1/r2); b = math.sqrt(8*w*R/(pi*Ep)); return b, 2*w/(pi*b)
def ball(P, D, dm, f, inner=True):                               # half width along the rolling direction, across it, peak pressure
    g = D/dm; rx = 1/(2/D + (2/D)*g/(1 - g) if inner else 2/D - (2/D)*g/(1 + g)); ry = 1/(2/D - 1/(f*D)); R = 1/(1/rx + 1/ry)
    def q(k): m = 1 - 1/k**2; K, E = ellipk(m), ellipe(m); return (k**2*E - K)/(K - E) - ry/rx
    k = brentq(q, 1.0001, 90); E = ellipe(1 - 1/k**2); a = (6*k*k*E*P*R/(pi*Ep))**(1/3); return a/k, a, 1.5*P/(pi*a*a/k)
s1, s2 = G; i2 = 1 + s2["z" + "r"]/s2["zs"]; i1 = 1 + s1["zr"]/s1["zs"]; Kg = {3: 1.10, 5: 1.35}
rows = []
def add(name, turn, Ri, Dw, Z, b, p, load):                      # turn: rotation of one race against the other per unit of knee rotation; Ri: inner track radius at the contact
    g = Dw/(2*Ri + Dw); walk = Ri*turn*(1 + g)/2                 # mm of track per radian of knee, inner race (roller-set moves (1+g)/2 of the turn past it)
    rows.append(dict(contact=name, turns_per_knee_turn=round(turn, 2), load=load, footprint_mm=round(float(2*b), 4), pressure_MPa=round(p), walk_mm_per_deg=round(walk*pi/180, 4), own_deg=round(float(math.degrees(2*b/walk)), 3), next_deg=round(math.degrees(2*pi/Z*Ri/walk), 1)))
for T in (5, 20, 45):
    for k, (s, bore, L, Z, turn, Tc) in enumerate(((s1, 8, 9.0, 11, i2*s1["zr"]/s1["zp"], T/i2/.985), (s2, 10, 7.0, 14, s2["zr"]/s2["zp"], T))):
        F = Kg[s["n"]]*Tc*1e3/(s["n"]*s["a_mm"]); w = 5*F/Z/L; b, p = line(w, 1.0, bore/2)
        add(f"stage {k+1} planet needles", turn, bore/2, 2.0, Z, b, p, f"{T} N.m at the knee, {5*F/Z:.0f} N on the worst needle")
    Q = {5: 60, 20: 85, 45: 120}[T]                              # crossed roller: standing side load 300 N plus tilt, scaled from bearing.csv (2000 N + 60 N.m -> 288 N; 60 N.m alone -> 124 N)
    Ri = 34 - 1.25*math.sqrt(.5); b, p = line(Q/1.9, 1.25, Ri/math.sqrt(.5)); add("output crossed rollers", 1., Ri, 2.5*math.sqrt(.5), 42, b, p, f"{Q} N on the worst roller, assumed for {T} N.m")
for nm, dm, D, Z in (("rotor ball bearing, 10 mm bore", 12.5, 1.588, 11), ("rotor ball bearing, 20 mm bore", 23.5, 2.381, 13)):
    b, a, p = ball(5*25/Z, D, dm, .53); add(nm, i1*i2, dm/2 - D/2, D, Z, b, p, "25 N (assumed)")
# ---- tooth flank, stage-2 sun, standing: rolling of the contact line against its width, and sliding one module above the pitch point
s = s2; T = 20; ms = s["m_mm"]; al = math.radians(20); aw = s["a_mm"]; a0 = ms*(s["zs"] + s["zp"])/2; alw = math.acos(a0*math.cos(al)/aw); rs, rp = aw*s["zs"]/(s["zs"] + s["zp"]), aw*s["zp"]/(s["zs"] + s["zp"])
Fn = 1.35*T*1e3/i2/s["n"]/(rs*math.cos(alw)); bt, pt = line(Fn/s["b_mm"], rs*math.sin(alw), rp*math.sin(alw)); ws = i2 - 1; walk = rs*math.sin(alw)*ws
tooth = dict(contact="stage 2 sun flank at the pitch point", load="20 N.m at the knee", footprint_mm=round(2*bt, 4), pressure_MPa=round(pt), walk_mm_per_deg=round(walk*pi/180, 4), own_deg=round(math.degrees(2*bt/walk), 3))
# ---- Almen 1937: 200 lb a ball gives 265 000 psi (his figure). Ball size not printed: try every likely ball, let the pressure fix the groove
lb, psi, inch = 4.448, 6.895e-3, 25.4; alm = []
for n in (9, 10, 11, 12, 13, 14, 16):
    D = n/32*inch; pr = lambda f: ball(200*lb, D, 1e6, f)[2] - 265e3*psi         # flat-track thrust race: no curvature along the track
    try: f = brentq(pr, .502, 1)
    except ValueError: continue
    b, a, p = ball(200*lb, D, 1e6, f); alm.append(dict(ball_in=n/32, groove_over_ball=round(f, 3), footprint_along_track_in=round(float(2*b/inch), 4)))
# ---- NASA 1988 gimbal bearing that lived through 16 million rocks of 0.6 deg: 48 balls of 3.18 mm, 65.9 mm pitch circle, 18 N preload at about 21 deg
b, a, p = ball(18/48/math.sin(math.radians(21)), 3.18, 65.9, .524); trav = (65.9 - 3.18)/2*math.radians(.6)*(1 + 3.18/65.9)/2
gim = dict(footprint_mm=round(float(2*b), 4), travel_mm=round(trav, 3), travel_over_footprint=round(float(trav/2/b), 1))
out = dict(rows=rows, gimbal_1988=gim, tooth=tooth, almen=dict(travel_in=[0, .004, .008, .012], worst="0.004 and 0.008 in", footprints=alm))
json.dump(out, open(H + "/gear_dither.json", "w"), indent=1); print(*rows, tooth, gim, *alm, sep="\n")
