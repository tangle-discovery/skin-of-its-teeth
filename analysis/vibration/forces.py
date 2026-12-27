#!/usr/bin/env python
"""Magnetic pull on the stator teeth of the 36-slot, 34-pole motor, from our own field solver (analysis/em/em2d.py).
Stress in the air gap (Maxwell) is added up over each tooth pitch, so a wave finer than the teeth is folded onto the
tooth count as it is in the metal.  Then a double Fourier split: how many lobes around, how many times per electrical turn.
  python forces.py            -> forces.json      (positive time order = the pattern turns the same way as the rotor field)"""
import os, sys, json, math; os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [R0 + '/analysis/em', R0 + '/analysis/search']
from motor import *; from swarm import BR20
D = json.load(open(R0 + '/design.json')); m = D['motor']; g = m['g']; L = m['L']; Q, p = g['Q'], g['p']
DUTY = json.load(open(R0 + '/analysis/thermal/duty.json'))
def tooth_forces(NI, n=24, h=1.0, ha=.4, nlay=1, T=80., gg=None, mag=None):
    """F[k_time, tooth, (radial outward, tangential)] in N per metre of stack, over one electrical period"""
    gg = gg or g; M = Machine(gg, h=h, ha=ha, nlay=nlay, stat=m['stat'], rot=m['rot'], Br=Temp.Br(BR20[m['mg']], T)); M.find_d()
    q = slice(M.nband0, None); th = np.mod(np.arctan2(M.cy[q], M.cx[q]), 2*np.pi); r = np.hypot(M.cx[q], M.cy[q]); cr, sr = M.cx[q]/r, M.cy[q]/r
    per = 2*M.Nb/M.npo; nq = M.nq; tp = 2*np.pi/gg['Q']; k = np.minimum((np.mod(th, M.span)/tp).astype(int), nq - 1); w = M.D[q]/(r*abs(M.rB - M.rA))     # dtheta share of each band triangle
    F = np.zeros((n, nq, 2)); TQ = []
    for j in range(n):
        sh = int(round(j*per/n)); s = M.solve(sh, M.currents(sh, NI)); TQ.append(s['T']*L); Br = s['Bx'][q]*cr + s['By'][q]*sr; Bt = -s['Bx'][q]*sr + s['By'][q]*cr
        # pull ON THE STATOR: radial inward = -(Br^2-Bt^2)/2mu0; tangential = -Br Bt/mu0 (sign convention: +theta)
        F[j, :, 0] = np.bincount(k, -(Br**2 - Bt**2)/(2*MU0)*w*gg['Rsi'], nq); F[j, :, 1] = np.bincount(k, -Br*Bt/MU0*w*gg['Rsi'], nq)
    # the rest of the machine: force is quadratic in B, so an antiperiodic sector repeats exactly
    return np.tile(F, (1, M.t, 1)), np.array(TQ), M
def split(F, gg=None):
    """complex amplitudes c[lobes][time order]: force per tooth ~ Re sum c exp(i(lobes*theta_tooth - order*w_e*t))"""
    n, Qn, _ = F.shape; th = (np.arange(Qn) + .5)*2*np.pi/Qn; t = 2*np.pi*np.arange(n)/n; o = {}
    X = np.fft.fft(np.fft.ifft(F, axis=0), axis=1)/Qn          # time: +i w t kernel ; space: exp(-i l k)
    for l in range(-Qn//2 + 1, Qn//2 + 1):
        for a in range(-n//2 + 1, n//2):
            c = X[a % n, l % Qn]*np.exp(-1j*l*math.pi/Qn); o[(l, a)] = c
    return o
def table(F, rmin=.02):
    """real waves: lobes >= 0; sign of the order says which way it turns"""
    c = split(F); out = []
    for (l, a), v in c.items():
        if l < 0 or (l == 0 and a < 0): continue
        s = 1. if (l == 0 and a == 0) or (l == Q//2 and False) else 2.
        out.append((l, a, s*v))
    ref = max(abs(v[0]) for l, a, v in out if a != 0); return [x for x in out if max(abs(x[2])) > rmin*ref], ref
def pres(v): return float(abs(v)*Q/(2*np.pi*g['Rsi']))           # N/m per tooth -> Pa on the bore
if __name__ == '__main__':
    A = coil(g, 1)['As']; NIpk = DUTY['I_peak_A_at_60']*DUTY['turns_per_coil']; res = dict(design=D['version'], turns=DUTY['turns_per_coil'], src='computed, analysis/em/em2d.py, magnets at 80 C', cases={})
    fine = '--fine' in sys.argv
    for nm, x in (('no current', 0.), ('walking, 40 % of peak current', .4), ('peak current', 1.)):
        rows = []
        for h, ha in ((1.2, .6), (.8, .4)) if not fine else ((.6, .3),):
            F, TQ, M = tooth_forces(NIpk*x, h=h, ha=ha); T, ref = table(F)
            sh = (F[:, :, 0].sum(1).std())
            rows.append(dict(mesh_h=h, gap_step_deg=ha*.4, nodes=int(M.nn), torque_mean_Nm=float(TQ.mean()), torque_ripple_pp_Nm=float(np.ptp(TQ)), torque_orders_mNm={str(k): float(2*abs(np.fft.fft(TQ)[k])/len(TQ)*1e3) for k in range(1, 12)},
                 waves=[dict(lobes=int(l), per_electrical_turn=int(a), radial_Pa=round(pres(v[0])), tangential_Pa=round(pres(v[1])), phase_t_minus_r_deg=round(float(np.degrees(np.angle(v[1]/v[0])) if abs(v[0]) > 0 else 0), 1)) for l, a, v in sorted(T, key=lambda z: -abs(z[2][0]))][:16]))
            print(nm, h, json.dumps(rows[-1]), flush=True)
        res['cases'][nm] = dict(NI_peak=NIpk*x, meshes=rows)
    json.dump(res, open(H + ('/forces.json' if not fine else '/forces_fine.json'), 'w'), indent=1)
