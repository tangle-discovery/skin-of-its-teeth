#!/usr/bin/env python
"""The rear cover as a drum: 1.2 mm of aluminium that moves in and out when the whole ring of teeth is squeezed at once, six times per electrical turn.
python cover.py -> cover.json.   Squeeze: rotor_force.json (no lobes, order 6).  Sound in free air at 1 m.  Loss factor assumed, .01 to .10.  Also: how much of the note builds up when the knee only sweeps through it in a stride."""
import os, sys, json, math; H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [H, R0 + '/analysis/thermal']; PI = math.pi
import numpy as np, gait, whine as W; S = W.S; HZ = 102*22.6705/2/PI
def squeeze(case): w = [w for w in json.load(open(H + '/rotor_force.json'))['cases'][case][-1]['waves'] if w['lobes'] == 0 and w['per_electrical_turn'] == 6]; return w[0]['radial_Pa'] if w else 300.       # below 300 Pa it is not listed: 300 is then an upper bound
def swept(g, f0, eta):
    """one spring and mass at f0, pushed with steady size while the knee moves as in the gait: largest motion / motion if the knee stayed at the note"""
    dt = 1/(f0*40); n = int(g['T']/dt); t = np.arange(n)*dt; ph = np.interp(t, np.r_[g['t'], g['T']], np.unwrap(np.r_[g['ang'], g['ang'][0]]))*22.6705*102; w = 2*PI*f0; a = 0j; m = 0.; s = np.exp((-eta*w/2 + 1j*w)*dt); F = np.cos(ph)
    for x in F: a = a*s + x*dt; m = max(m, abs(a))
    return m*eta*w      # steady amplitude of a is F/(eta w)
if __name__ == '__main__':
    out = dict(src='computed; loss factor assumed', Hz_per_knee_rad_s=round(HZ, 1), rows=[], sweep=[])
    for h in (1.2, .8):
        b = W.body(5000., True, h=h, n=0); f = b.modes(3)[0]
        for c in ('no current', 'walking, 40 % of peak current', 'peak current'):
            P = squeeze(c); F = b.line(S.Ri, S.zs0, S.zs1, 0)*P*1e-6
            for eta in (.01, .03, .10):
                U = b.give(F + 0j, 2*PI*f[0], eta); p = W.radiate(b, U, f[0], 0)[0]; out['rows'].append(dict(mesh_mm=h, Hz=round(float(f[0])), knee_rad_s=round(float(f[0]/HZ), 2), load=c, squeeze_Pa=P, loss_factor=eta, cover_um=round(float(np.abs(U).max()*1e3), 2), dBA_1m_if_held_there=round(W.dB(p) + W.AW(f[0]), 1))); print(out['rows'][-1], flush=True)
    for nm, g in (('walk', gait.walk(n=2000)), ('run', gait.walk(n=2000, gait='run'))):
        for eta in (.01, .03, .10): r = swept(g, float(f[0]), eta); out['sweep'].append(dict(gait=nm, loss_factor=eta, share_of_full_note=round(r, 2), dB=round(20*math.log10(r), 1))); print(out['sweep'][-1], flush=True)
    json.dump(out, open(H + '/cover.json', 'w'), indent=1)
