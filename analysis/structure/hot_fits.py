"""Steel seated in aluminium, from -20 to 90 C: how much press is left?   -> hot_fits.json     python analysis/structure/hot_fits.py
Aluminium grows 11.9 millionths per kelvin more than steel, so a fit that is right on the bench opens (steel inside aluminium) or tightens (aluminium inside steel) when the machine is warm.
Press at 20 C is the drawing value; the change is d x (23.4 - 11.5)e-6 x (T - 20). Both parts are taken as equally warm. 90 C is the housing while running for hours (analysis/thermal/duty.json)."""
import os, sys, json, math; H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'
DA = 23.4 - 11.5                                                                    # 1e-6 per K, 7075 minus bearing steel, handbook values from memory
PRESS = lambda L: tuple(L.d.get('fits', {}).get('output_bearing_um', (40, 65)))          # press of the output bearing in the housing at 20 C, um on diameter
PRESS_IN = lambda L: tuple(L.d.get('fits', {}).get('output_bearing_inner_um', (-12, 0)))          # the same on carrier 2, minus is play
def play(L, F):
    """How far the output bearing's raceways close on each other (um on diameter) from its two seats.  Thick-ring formulas; ring wall = drawn section area / width.  Low: only the metal over the bearing resists; high: neighbouring wall and bosses help (assumed)."""
    Es, Ea, ns, na = 207e3, 71e3, .30, .33; Eh, nh = (113.8e3, .34) if L.c2k == 'ti' else (Ea, na); b, d = L.xr.ro, L.xr.ri; t = 22.9/8*(b - d)/8; R = L.xr
    def out(c): a = b - t; ur, uh = b/Es*((b*b + a*a)/(b*b - a*a) - ns), b/Ea*((c*c + b*b)/(c*c - b*b) + na); return 2*b*b*a/(b*b - a*a)/Es/(ur + uh)
    def inn(a): c = d + t; ur, uh = d/Es*((c*c + d*d)/(c*c - d*d) + ns), d/Eh*((d*d + a*a)/(d*d - a*a) - nh); return 2*d*d*c/(c*c - d*d)/Es/(ur + uh)
    so, si = (out(L.OD), out(b + (L.OD - b)*1.7)), (inn(d - 1.6), inn(d - 6)); q = {x['id']: x for x in F}; T = {}
    for k in ('press_um_20C', 'press_um_cold', 'press_um_hot'): po, pi = q['obrg.out'][k], q['obrg.in'][k]; T[k.replace('press', 'closes')] = [round(max(po[j], 0)*so[j] + max(pi[j], 0)*si[j]) for j in (0, 1)]
    hi = max(v[1] for v in T.values()); ho = q['obrg.out']['press_um_hot']; PLAY = tuple(L.d.get('fits', {}).get('output_bearing_play_um', (10, 15))); left = {k.replace('closes', 'left'): [PLAY[0] - v[1], PLAY[1] - v[0]] for k, v in T.items()}; rm = (b + d)/2; n = int(2*math.pi*rm/4.45); A = 22.9*(b - d)/8
    line = lambda c, x: c/2e3/(1/(Es*A/(rm + 2)**2 + Ea*x*(L.OD - b)*8/(b + 1)**2) + 1/(Es*A/(rm - 2)**2 + Eh*(1.6 if x == 1 else 6)*8/(d - 1)**2)); drag = lambda c, x: .01*line(c, x)*2*math.pi*rm/math.cos(math.pi/4)*rm/1e3
    return dict(share_of_outer_press=[round(v, 2) for v in so], share_of_inner_press=[round(v, 2) for v in si], **T, play_on_arrival_um=PLAY, **left, drag_Nm_at_tightest=round(drag(max(0, hi - PLAY[0]), 1.7), 1), drag_Nm_at_tightest_20C=round(drag(max(0, T['closes_um_20C'][1] - PLAY[0]), 1.7), 1), drag_Nm_if_bearing_starts_with_zero_play=[round(drag(T['closes_um_20C'][0], 1), 1), round(drag(hi, 1.7), 1)], outer_ring_loose_above_C=round(20 + q['obrg.out']['press_um_20C'][0]/(DA*L.xr.D*1e-3)), outer_ring_can_shift_um_on_radius_hot=round(max(0, -ho[0]/2), 1), inner_ring_can_sit_off_centre_um_on_radius_20C=round(max(0, -q['obrg.in']['press_um_20C'][0]/2), 1), rollers_in_drawing=n,
        note='Hand formula, nothing measured. Drag assumes rolling friction 0.01 and rigid rollers. The maker\u2019s play table for this bearing could not be opened; C1 is one of its play classes (search excerpt); 10 to 15 um is what we accept on arrival, not a maker\u2019s figure; a bearing with up to 20 needs the outer seat at its tight end. Left: minus means the rollers are squeezed.')
def clamp(L, T=60., mu=.15, hot=91., side=2000.):
    """What the front lock ring still clamps on the output bearing when the housing is hot, N.  T: spanner torque, N m (assumed; about what a two-pin spanner stands in 1.8 mm holes).
    The housing grows more than the bearing ring over the ring's width and takes clamp away.  How much depends on the spring rate, and the two bounds are far apart:
    soft: the lock ring twists freely, pushed at the bearing's outer corner; stiff: the thread keeps it from twisting, only housing wall, bearing ring and ring shear give."""
    E, Es, G = 71.7e3, 207e3, 27e3; ro, w, R, h = L.xr.ro, L.xr.w, L.Rlock, L.out_t; pitch = .75; rt = R - .325*pitch; rf = ro - .3; ri = (L.xr.ri + ro)/2 + 1.2
    F = T*1e3/(pitch/2/math.pi + mu*rt/math.cos(math.pi/6) + mu*(ro + ri)/2); e = rt - rf; I = (R - ri)*h**3/12; rc = (R + ri)/2
    ks = 2*math.pi*rf*E*I/(rc*e)**2; kh = 1/(w/(E*math.pi*(L.OD**2 - ro**2)) + w/(Es*2*math.pi*(ro - 1.4)*2.86) + e/(G*2*math.pi*rf*h)); g = DA*1e-6*w*(hot - 20)
    left = [max(0., F - k*g) for k in (kh, ks)]
    return dict(spanner_Nm=T, clamp_cold_N=round(F, -1), housing_C=hot, width_growth_um=round(g*1e3, 1), clamp_hot_N=[round(v, -1) for v in left], side_load_held_by_friction_hot_N=[round(2*mu*v, -1) for v in left], peak_side_load_N=side, holds_centre_at_peak_side_load=2*mu*left[0] >= side, best_case_holds=2*mu*left[1] >= side,
        note='Hand formula. Friction 0.15 and the spanner torque are assumed. Low figure: the lock ring cannot twist; high: it twists freely. The truth lies between; not solved.')
def fits(L, cold=-20., hot=90.):
    """(id, seat, diameter, +1 steel inside aluminium / -1 aluminium inside steel, press at 20 C in um lowest and highest, how it is held when the press is gone)"""
    xr, mb, rr = L.xr, L.mid_b, L.rear; k2 = L.K[1][0]; oa, ob = PRESS(L); ti = L.c2k == 'ti'; dc = (8.6 if ti else 23.4) - 11.5          # carrier 2 minus steel
    T = [('obrg.out', 'output bearing in housing', xr.D, 1, oa, ob, f'loose above about {20 + oa/(DA*xr.D*1e-3):.0f} C; still clamped along the axis between the housing shoulder and the lock ring'),
         ('obrg.in', 'output bearing on carrier 2', xr.d, -1, *PRESS_IN(L), 'light press to centre it; hot, the output flange holds it, if the carrier face lies below the ring (sheet 4)' if PRESS_IN(L)[0] > 0 else 'slide fit, clamped along the axis by the output flange'),
         ('cbrg.out', 'carrier 1 bearing in bulkhead', mb.D, 1, 2, 10, 'C3 play; Loctite 641 against creep; a full press would lock the bearing'),
         ('rbrg.out', 'rear rotor bearing in cover', rr.D, 1, 0, 8, 'Loctite 641; the wave spring takes the play'),
         ('stage2.pin', 'planet pins in carrier 2', k2, 1, 8, 16, 'retaining compound, rear shoulder; pins sorted in two size groups' if ti else 'Loctite 648, rear shoulder; pins sorted in two size groups'),
         ('dowel.ring2', 'ring 2 dowels in bulkhead', L.DW['d'], 1, 0, 6, f"{len(L.DW['ang'])} dowels round the ring keep it central"),
         ('stage2.ring', 'ring 2 pilot in bulkhead', 2*L.Rf, 1, -49, 0, 'dowels and clamped face hold the centre, not the pilot'),
         ('stage1.ring', 'ring 1 seat in bulkhead', 2*L.Ro1, 1, -41, 0, 'clamped face and countersinks hold the centre; a press would bend the teeth'),
         ('shaft', 'rotor web on sun shaft', 2*L.rh, 1, 22, 34, 'shrunk on, web at 130 C; three dowels carry the torque in any case')]
    o = []
    for id, what, d, s, lo, hi, how in T: da = dc if id in ('obrg.in', 'stage2.pin') else DA; f = lambda t: [round(q - s*da*d*(t - 20)*1e-3, 1) for q in (lo, hi)]; c, h = f(cold), f(hot); o.append(dict(id=id, seat=what, d_mm=round(d, 2), press_um_20C=[lo, hi], press_um_cold=c, press_um_hot=h, stays_pressed=min(c + h) >= 0, else_held_by=how))
    return dict(design=L.d.get('version'), cold_C=cold, hot_C=hot, fits=o, output_bearing_play=play(L, o), output_bearing_clamp=clamp(L), src='computed by hand formula; fit bands are the designer\u2019s choice; minus means play. Steel in steel seats and the stator (stator_fit_fe.json) are not listed' + ('. Carrier 2 is Ti-6Al-4V, 8.6 millionths per kelvin (from memory); the inner ring is pressed on because titanium grows less than steel' if ti else ''))
if __name__ == '__main__':
    sys.path.insert(0, R + '/cad'); from actuator import Layout; o = fits(Layout(json.load(open(os.environ.get('KNEE_DESIGN') or R + '/design.json')))); json.dump(o, open((os.environ.get('KNEE_OUT') or H) + '/hot_fits.json', 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(o['output_bearing_play'], indent=1, ensure_ascii=False))
    for q in o['fits']: print(f"{q['seat']:32s} {q['d_mm']:6.2f}  20 C {q['press_um_20C']}  {o['cold_C']:.0f} C {q['press_um_cold']}  {o['hot_C']:.0f} C {q['press_um_hot']}  {'tight' if q['stays_pressed'] else 'LETS GO: ' + q['else_held_by']}")
