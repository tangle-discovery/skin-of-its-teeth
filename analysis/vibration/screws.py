#!/usr/bin/env python
"""Does the rear cover still stiffen the housing if only its six radial M2 screws hold it?   python screws.py -> screws.json
Ring model of shell.py, but the cover is cut free all round and hung on springs worth six screws.  Six screws round the rim can follow an oval (two lobes) without help, so spreading them out is fair there.
Stiffness of one screw, assumed: 50 kN/mm in each direction (about E x thickness of the 1.2 mm wall it bears on), and a tenth of that for a loose one.  The spigot, which also pushes back when the wall comes inward, is left out: the true cover holds better than this."""
import os, sys, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import numpy as np, shell as S
def body(n, h, k, held, cover=True):
    q = S.machine(5000., cover=cover); gap = .05
    if cover and k: q = [(a, b - gap, c, d, m) if (a == .5 and d == 1.2) else (a, b, c, d, m) for a, b, c, d, m in q]
    b = S.Body(q, h, n)
    if held: S.pads(b)
    if cover and k:
        A = b.at(lambda r, z: (abs(r - S.Ro + gap) < 1e-4) & (z < 1.2 + 1e-4)); B = b.at(lambda r, z: (abs(r - S.Ro) < 1e-4) & (z < 1.2 + 1e-4)); A = A[np.argsort(b.z[A])]; B = B[np.argsort(b.z[B])]; assert len(A) == len(B) and abs(b.z[A] - b.z[B]).max() < 1e-6; b.spring(A, B, (6*k,)*3)
    return b
def drum(h, k, eta, P=996.):
    """sound of the cover at its own note, squeezed as at 40 % of peak current (cover.json)"""
    import whine as W; b = body(0, h, k, True); f = b.modes(1)[0][0]; u = b.give(b.line(S.Ri, S.zs0, S.zs1, 0)*P*1e-6 + 0j, 2*np.pi*f, eta); p = W.radiate(b, u, f, 0)[0]; return dict(loss_factor=eta, Hz=round(float(f)), cover_um=round(float(np.abs(u).max()*1e3), 2), dBA_1m_if_held_there=round(W.dB(p) + W.AW(f), 1))
def notes(n, h, k, held, cover=True):
    b = body(n, h, k, held, cover); f, U = b.modes(4); w = b.at(lambda r, z: (r > S.Ro + 1.19) & (z < 25)); F = b.line(S.Ri, S.zs0, S.zs1, 0)*1e-6 - (b.line(S.Ri, S.zs0, S.zs1, 1)*1e-6 if n else 0)
    u = b.give(F*1e5 + 0j, 2*np.pi*1165., .03); return dict(Hz=[round(float(x)) for x in f[:3]], wall_um_at_1165_Hz_per_100kPa=round(float(abs(u[3*w]).max()*1e3), 2))
if __name__ == '__main__' and sys.argv[1:] == ['drum']:
    out = json.load(open(H + '/screws.json')); out['cover_hum_at_40_percent_of_peak_current'] = []
    for h, k in ((1.2, 5e4), (.8, 5e4), (1.2, 5e3)):
        for e in (.01, .03, .10): r = dict(screw_N_mm=k, mesh_mm=h, **drum(h, k, e)); out['cover_hum_at_40_percent_of_peak_current'].append(r); print(r, flush=True); json.dump(out, open(H + '/screws.json', 'w'), indent=1)
elif __name__ == '__main__':
    out = dict(src='computed; screw stiffness assumed; potting 5 GPa', rows=[])
    for held in (False, True):
        for lab, cover, k in (('cover joined all round', True, 0), ('six screws, 50 kN/mm each', True, 5e4), ('six screws, 5 kN/mm each', True, 5e3), ('no cover', False, 0)):
            for h in ((1.2, .8) if 'screws, 50' in lab else (1.2,)):
                r = dict(housing='on the thigh' if held else 'nothing bolted on', cover=lab, lobes=2, mesh_mm=h, **notes(2, h, k, held, cover)); out['rows'].append(r); print(r, flush=True); json.dump(out, open(H + '/screws.json', 'w'), indent=1)
    for lab, k in (('cover joined all round', 0), ('six screws, 50 kN/mm each', 5e4), ('six screws, 5 kN/mm each', 5e3)): r = dict(housing='on the thigh', cover=lab, lobes=0, mesh_mm=1.2, **notes(0, 1.2, k, True)); out['rows'].append(r); print(r, flush=True); json.dump(out, open(H + '/screws.json', 'w'), indent=1)
