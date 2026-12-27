#!/usr/bin/env python
"""The magnet ring of the rotor, pulled oval: a millimetre of steel with 68 magnets glued on, held at one end by a thin web.  In the rotor's own frame the two-lobed pull passes 36 times a turn.
python rotor_ring.py -> rotor_ring.json.   Load: rotor_force.json.  Damping (1 and 3 % of critical) and the stiffness of the glued magnets around the ring are assumed.  Linear: the pull does not grow as the gap closes, except through a constant negative spring."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); PI = math.pi
import shell as S
Rm = S.Ri - .353; Rmb = Rm - 2.358; Rrb = Rmb - 1.026; z0, z1 = S.zs0, S.zs1; HZ = 36*22.6705/2/PI
RF = json.load(open(H + '/rotor_force.json'))['cases']
def load(case, l=2): w = [w for w in RF[case][-1]['waves'] if w['lobes'] == l and w['per_electrical_turn'] == -l][0]; return w['radial_Pa'], w['tangential_Pa']
def ring(h, n, Et, G=1000., iron=0., sleeve=(1.3, 10.2), kb=4e4, web=1.1, hoop=None):
    """iron: back iron thicker inward, mm; sleeve: aluminium under the ring, thickness and how far forward it reaches (as drawn: 1.3 to z = 10.2)"""
    Mg = S.iso(150000., .28, 7.6e-9); Mg = Mg if Et >= 150000 else dict(Mg, Et=Et, nrt=.005, ntz=.002, Grt=G, Gtz=G); ri = Rrb - iron; t, ze = sleeve; w = web; q = [(3., 5., 2.8, 28.4, S.ST), (5., 5.7, 10.3, 22.4, S.ST), (3., 9.5, 6.1, 7.7, S.ST), (9.5, 12., 6.1, 6.1 + w, S.AL), (12., ri, 5.3, 5.3 + w, S.AL), (ri - 1.3, ri, 5.3, 10.2, S.AL), (ri, Rmb, z0 - .1, z1 + .1, S.ST), (Rmb, Rm, z0, z1, Mg), (10.2, 17., 3.7, 5.3, S.iso(5000., .3, 4.6e-9))]
    if ze > 10.2: q.append((ri - t, ri, 10.2, ze, S.AL))
    if hoop: q.append((ri - hoop[0], ri, z1 + .1 - hoop[1], z1 + .1, S.ST))
    B = S.Body(q, h, n)
    for r_, a, b in ((5., 2.8, 5.8), (5., 24.6, 28.4)): B.spring(B.at(lambda r, z: (abs(r - r_) < 1e-3) & (z > a - .01) & (z < b + .01)), None, (kb, kb, kb*.1))
    B.spring(B.at(lambda r, z: (abs(r - Rm) < 1e-3) & (z > z0 - .01) & (z < z1 + .01)), None, (-444., -444., 0) if n == 1 else (-888., 0, 0)); return B          # the side pull 444 N/mm of tolerances/result.json is half of what an evenly closing gap gives all round
SP = (('walking, fastest', 7.13, 'no current'), ('running, fastest', 9.5, 'no current'), ('leg in the air, flat out', 13.7, 'no current'))
RO1 = .5*(85/2 + 1.25 + .6967) + 2.0         # outside of ring gear 1, which stands inside the rotor
def one(lab, h=.8, Et=245., G=100., g=0., **kw):
    B = ring(h, 2, Et, G, **kw); f = B.modes(2, sigma=-1e6)[0]; q = B.at(lambda r, z: (abs(r - Rm) < 1e-3) & (z > z0 - .01) & (z < z1 + .01)); row = dict(what=lab, grams=round(g, 1), mesh_mm=h, nodes=int(B.nn), magnets_hoop_MPa=Et, Hz=round(float(f[0])), met_at_knee_rad_s=round(float(f[0]/HZ), 2), gap_closes_um={})
    for nm, w, c in SP + (('standing in the note', f[0]/HZ, 'no current'),):
        R, T = load(c); F = (B.line(Rm, z0, z1, 0)*R - B.line(Rm, z0, z1, 1)*T)*1e-6
        row['gap_closes_um'][nm] = [round(float(abs(B.give(F + 0j, 2*PI*HZ*w, e)[3*q]).max()*1e3)) for e in (.02, .06)]
    out['rows'].append(row); print(json.dumps(row), flush=True); json.dump(out, open(OUT, 'w'), indent=1)
def stride(f0, z, um_slow):
    """one mass on a spring at f0, pushed 36 times a rotor turn through the 2.25 m/s run: largest motion / standing motion, and in um"""
    sys.path.insert(0, H + '/../thermal'); import gait
    g = gait.walk(n=4000, gait='run'); dt = 1/(f0*40); n = int(2*g['T']/dt); t = (np.arange(n)*dt) % g['T']; F = np.cos(np.interp(t, np.r_[g['t'], g['T']], np.r_[g['ang'], g['ang'][0]])*22.6705*36); w = 2*PI*f0; s = np.exp((-z*w + 1j*w)*dt); x = 0j; A = np.empty(n)
    for i in range(n): x = x*s + F[i]*dt; A[i] = abs(x)
    A = A[n//2:]*w; return dict(Hz=f0, damping=z, met_at_knee_rad_s=round(f0/HZ, 2), share_of_standing_motion=round(float(A.max()*2*z), 2), um=round(float(A.max()*um_slow)), ms_above_half=round(float((A > .5*A.max()).sum()*dt*1e3)))
if __name__ == '__main__':
    part = (sys.argv + ['all'])[1]; OUT = H + '/rotor_ring.json' if part == 'all' else H + '/../../scratch/vib/rring_%s.json' % part
    out = dict(src='computed; damping and glue assumed', gap_mm=.353, Hz_per_knee_rad_s=round(HZ, 1), room_to_ring_gear_1_mm=round(Rrb - RO1, 2), columns='gap_closes_um: 1 % damping, 3 % damping (loss factor .02, .06)', glue='hoop modulus of the magnet layer from magnet_bond.py; shear modulus by hand from the same layers', rows=[])
    if part in ('all', 'glue'):
        one('as drawn, slits between magnets empty, soft glue'); one('as drawn, slits empty, soft glue', h=.4); one('as drawn, slits empty, stiff glue', Et=660., G=260.)
        one('slits filled, glue hot and soft (100 MPa), +0.1 g', Et=11000., G=2200., g=.1); one('slits filled with soft glue, +0.1 g', Et=54300., G=12500., g=.1); one('slits filled with stiff glue, +0.1 g', Et=104500., G=29000., g=.1)
        B = ring(.8, 4, 245., 100.); f = B.modes(2, sigma=-1e6)[0]; out['four_lobes_Hz'] = [round(float(x)) for x in f]; out['four_lobes_met_at_rad_s'] = round(float(f[0]/HZ/2), 1); print(out['four_lobes_Hz']); json.dump(out, open(OUT, 'w'), indent=1)
    if part in ('all', 'metal'):
        al = lambda t: 2*PI*(Rrb - t/2)*t*(z1 - 10.2)*2.81e-3; fe = lambda t: 2*PI*(Rrb - t/2)*t*14*7.87e-3
        for t in (.6, 1.0): one('empty slits, aluminium sleeve %.1f mm under the ring to its front end, +%.1f g' % (t, al(t)), sleeve=(t, z1), g=al(t))
        one('empty slits, steel hoop 1 x 2 mm inside the front end, +%.1f g' % (2*PI*(Rrb - .5)*2*7.85e-3), hoop=(1., 2.), g=2*PI*(Rrb - .5)*2*7.85e-3)
        for dt in (.2, .4): one('empty slits, back iron %.1f mm thicker, +%.1f g' % (dt, fe(dt)), iron=dt, g=fe(dt))
        gw = PI*(Rrb**2 - 9.5**2)*1.1*2.81e-3; one('empty slits, web twice as thick, +%.1f g' % gw, web=2.2, g=gw)
    if part in ('all', 'both'):
        one('slits filled, glue hot and soft, and steel hoop 1 x 2 mm at the front end, +2.6 g', Et=11000., G=2200., hoop=(1., 2.), g=2.6); one('slits filled, glue hot and soft, and aluminium sleeve 1.0 mm, +4.8 g', Et=11000., G=2200., sleeve=(1., z1), g=4.8)
        one('slits filled with soft glue, and steel hoop 1 x 2 mm at the front end, +2.6 g', Et=54300., G=12500., hoop=(1., 2.), g=2.6)
    if part in ('all', 'stride'):
        out['one_running_stride'] = dict(what='slits empty; linear; um beyond the 353 um gap means it touches', slow_push_um=31, knee_peak_rad_s=9.49, rows=[stride(f, z, 31.) for f in (1120., 1172., 1213., 1250., 1330.) for z in (.01, .03, .05)]); print(json.dumps(out['one_running_stride']))
        json.dump(out, open(OUT, 'w'), indent=1)
