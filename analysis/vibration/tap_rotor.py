#!/usr/bin/env python
"""Hang the finished rotor on a string and tap the magnet ring: what does a telephone hear?   Shaft, sun, web, encoder ring and magnets on; no bearings, no stator, so no magnetic pull.
python tap_rotor.py -> tap_rotor.json.   Notes by number of lobes round the ring: 2 is the one that matters; the others are there so that nobody takes them for it."""
import os, sys, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import numpy as np, rotor_ring as R
from rotor_ring import S
CASES = (('slits empty, soft glue', 245., 100.), ('slits empty, stiff glue', 660., 260.), ('slits filled, soft glue', 54300., 12500.), ('slits filled, stiff glue', 104500., 29000.))
if __name__ == '__main__':
    out = dict(src='computed; glue assumed; nothing tapped yet', rows=[]); sp = S.Body.spring; S.Body.spring = lambda *a, **k: None      # free: no bearings, no stator
    jobs = [(c, n, .8) for n in (2, 3, 1, 0) for c in CASES] + [(CASES[0], 2, .4), (CASES[2], 2, .4)]
    for (lab, Et, G), n, h in jobs:
        f = R.ring(h, n, Et, G).modes(5, sigma=-1e6)[0]; f = [round(float(x)) for x in f if x > 60][:3]; out['rows'].append(dict(case=lab, lobes=n, mesh_mm=h, Hz=f)); print(out['rows'][-1], flush=True); json.dump(out, open(H + '/tap_rotor.json', 'w'), indent=1)
