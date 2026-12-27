"""Hand calculation of the load path: output bearing, screw joints, neck, planet pins, guide mandrel.  -> load_path.json
python analysis/structure/load_path.py     Inputs: cad/out/masses.json (geometry actually built), design.json, tolerances/result.json."""
import os, json, math; H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'; C = os.environ.get('KNEE_CAD_OUT') or R + '/cad/out'; m = json.load(open(C + '/masses.json')); d = json.load(open(os.environ.get('KNEE_DESIGN') or R + '/design.json')); PI = math.pi
f, b, s = m['fe'], m['output_bearing'], m['screws']; F, M, Ts = b['radial_N'], b['tilt_Nm']*1e3, s['shock_Nm']*1e3; dm = 2*f['rm']; a = (f['z0'] + f['z1'])/2 - sum(f['pad'])/2; C0 = b['s0']*b['P0_N']
SC = {2.5: 2600, 3.: 3900, 4.: 6800, 5.: 11100, 6.: 15700}; mu = .15; j = lambda q, r, T: dict(screws=f'{q[1]} x M{q[0]:g} 12.9', circle_mm=2*r, holds_Nm=mu*q[1]*SC[q[0]]*r/1e3, over_shock=mu*q[1]*SC[q[0]]*r/T)
g = d['gear']['stages'][1]
T2 = Ts*g['zr']/(g['zr'] + g['zs']); JO = m['joints']                       # ring 2 takes this share of the output torque; joints without friction: joints.py, copied from masses.json
o = dict(design=d['version'], src='computed by hand formulas in load_path.py', path=['shank', 'output flange and carrier 2', f"output bearing {b['part']}", 'housing front bore', 'housing shell', 'thigh screws at the bulkhead'],
 torque_path=['planets push on ring 2 and on carrier 2', 'ring 2 flange', 'bulkhead', 'thigh screws; the front shell carries none of it'],
 ring2_carries='torque only. Side load and tilt go through the output bearing; the tilt of the bearing and housing still reaches the teeth as misalignment (housing part: housing_fe.json; bearing part not published by the maker, not known)',
 output_bearing=dict(P0_N=F + 2*M/dm, C0_N=C0, s0=b['s0'], s0_with_3x_side_load=C0/(3*F + 2*M/dm), s0_if_tilt_doubles=C0/(F + 4*M/dm), note='P0 = Fr + 2M/dm. C0 from a distributor listing seen as a search excerpt.'),
 housing=dict(arm_mm=a, moment_at_thigh_screws_Nm=(F*a + M)/1e3, bending_MPa=(F*a + M)/(PI*f['Rsh']**2*f['tsh']), shear_MPa=F/(PI*f['Rsh']*f['tsh'])),
 joints=dict(ring2=j(s['ring2'], f['rs2'], T2), thigh=j(s['thigh'], f['OD'], Ts), shank=j(s['shank'], f['rbo'], Ts), friction=mu, note='Friction only at the shock torque, for comparison.', without_friction=dict(torque_Nm=JO['loads']['torque_Nm'], side_N=JO['loads']['side_N'], safety={q['name']: q['lowest'] for q in JO['joints']}, note='Shoulder screws, dowels and countersunk screws in shear, friction not counted: analysis/structure/joints.py. Allowables assumed.')),
 neck=dict(shear_MPa_peak=T2/2/(2*PI*f['Rn']**2*f['tn']), shear_MPa_shock=T2/(2*PI*f['Rn']**2*f['tn']), principal_microstrain_peak=T2/2/(2*PI*f['Rn']**2*f['tn'])/80000/2*1e6),
 planet_pins='analysis/structure/pins.py')
t = json.load(open(R + '/tolerances/result.json')); r = m['selected']['sun_bore_r'] - .01; Lm = m['length_mm'] - 5; I = PI*r**4/4; q = t['side_pull_N']['rotor_touching']; e = q*Lm**3/(48*205e3*I)
o['guide_mandrel'] = dict(d_mm=2*r, span_mm=Lm, side_pull_N=q, pull_from_design=t['design'], sag_mm=e, air_gap_mm=d['motor']['g']['g']*1e3, note='worst case: pull of a rotor already touching the bore, all of it at mid span')
json.dump(o, open((os.environ.get('KNEE_OUT') or H) + '/load_path.json', 'w'), indent=1); print(json.dumps(o, indent=1))
