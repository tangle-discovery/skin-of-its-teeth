#!/usr/bin/env python
"""Magnetic pull on the magnet ring of the rotor.  The stator feels the pull tooth by tooth (forces.py folds it onto the 36 teeth); the magnet ring is smooth, so here the stress in the
gap is split straight into lobes, without folding.  A pattern of l lobes that turns at a times per electrical turn on the stator is seen by the rotor (17 a - l) times per rotor turn.
python rotor_force.py -> rotor_force.json   (computed, magnets at 80 C, two meshes)"""
import os, sys, json; os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np, forces as Fo
from forces import *
def waves(NI, h, ha, n=24):
    M = Machine(g, h=h, ha=ha, nlay=1, stat=m['stat'], rot=m['rot'], Br=Temp.Br(BR20[m['mg']], 80.), P=None) if False else Machine(g, h=h, ha=ha, nlay=1, stat=m['stat'], rot=m['rot'], Br=Temp.Br(BR20[m['mg']], 80.)); M.find_d()
    q = slice(M.nband0, None); th = np.arctan2(M.cy[q], M.cx[q]); r = np.hypot(M.cx[q], M.cy[q]); cr, sr = M.cx[q]/r, M.cy[q]/r; w = M.D[q]/(r*abs(M.rB - M.rA)); per = 2*M.Nb/M.npo; C = {l: np.zeros((n, 2), complex) for l in (0, 2, 4)}; nrep = 2*np.pi/M.span
    for j in range(n):
        sh = int(round(j*per/n)); s = M.solve(sh, M.currents(sh, NI)); Br = s['Bx'][q]*cr + s['By'][q]*sr; Bt = -s['Bx'][q]*sr + s['By'][q]*cr; a, b = (Br**2 - Bt**2)/2/MU0, Br*Bt/MU0      # on the rotor: outward, and +theta
        for l in C: C[l][j] = [np.sum(x*w*np.exp(-1j*l*th))*nrep/2/np.pi for x in (a, b)]
    out = []
    for l in C:
        X = np.fft.ifft(C[l], axis=0)          # kernel exp(+i a w t): value exp(i(l th - a w t))
        for a in range(-8, 9):
            v = X[a % n]*(1 if l == 0 and a == 0 else 2)
            if l == 0 and a < 0: continue
            if abs(v).max() > 300: out.append(dict(lobes=l, per_electrical_turn=a, per_rotor_turn_seen_by_rotor=17*a - l, radial_Pa=round(abs(v[0])), tangential_Pa=round(abs(v[1])), phase_t_minus_r_deg=round(float(np.degrees(np.angle(v[1]/v[0]))), 1)))
    return dict(mesh_h=h, nodes=int(M.nn), span_deg=round(float(np.degrees(M.span)), 1), waves=sorted(out, key=lambda o: -o['radial_Pa']))
if __name__ == '__main__':
    NIpk = DUTY['I_peak_A_at_60']*DUTY['turns_per_coil']; res = dict(src=__doc__.split('\n')[0], cases={})
    for nm, x in (('no current', 0.), ('walking, 40 % of peak current', .4), ('peak current', 1.)):
        res['cases'][nm] = [];
        for h, ha in ((1.2, .6), (.8, .4)): o = waves(NIpk*x, h, ha); res['cases'][nm].append(o); print(nm, h, json.dumps(o), flush=True); json.dump(res, open(H + '/rotor_force.json', 'w'), indent=1)
