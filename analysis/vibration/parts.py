#!/usr/bin/env python
"""Other parts that could ring: the two thin ring gears, the rotor on its bearings (with the magnets pulling it off centre), the housing as mounted.   python parts.py -> parts.json
Bodies of revolution (shell.py), two meshes each, and a hand formula beside each."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path.insert(0, H); PI = math.pi
import shell as S; from teeth import ST, CA
TJ = json.load(open(H + '/teeth.json')); MS = S.MS; out = dict(src='computed; bearing preload assumed')
def show(k, v): out[k] = v; print(k, json.dumps(v), flush=True)
def teeth_mat(f=.5): return dict(S.iso(208000., .3, 7.85e-9*f), Et=2000., nrt=.3, ntz=.003, Grt=3000., Gtz=3000.)      # ring teeth: mass and radial stiffness, almost no hoop stiffness
for i in (0, 1):
    s = ST[i]; m = s['m']; r0 = m*(s['z'][2]/2 + 1.25 + s['g'][1]); ra = m*s['g'][2]; Ro = r0 + s['rim']; b = s['b']; k = TJ['stages'][i]['pr']['k_mean']*1e3*b; a2 = math.acos((m*s['z'][2]*CA/2 - m*s['z'][1]*CA/2)/s['a']); kr, kt = s['n']*k*math.sin(a2)**2, s['n']*k*math.cos(a2)**2
    if i == 0: z0, z1 = 10.6, 22.1; rec = [(ra, r0, z0, z1, teeth_mat()), (r0, Ro, z0, z1, S.ST), (r0 + .15, Ro, z1, 25., S.ST), (Ro, 28.9, 23.2, 25., S.ST)]; hold = lambda r, z: (z > 24.99) & (r > 22.3)
    else: z0, z1 = 34., 43.5; Rn = S.fe['Rf']; rec = [(ra, r0, z0, z1, teeth_mat()), (r0, Ro, z0, z1, S.ST), (Rn - .8, Rn, 30., z0, S.ST), (22.96, Rn, 28., 30., S.ST)]; hold = lambda r, z: z < 28.01
    t = s['rim'] + .15*m; R = Ro - t/2; mu = 7.85e-9*(PI*(Ro**2 - r0**2) + .5*PI*(r0**2 - ra**2))/(2*PI*R)
    for n in (1, 2, 3, 4):
        row = dict(hand_free_ring_Hz=round(S.ring_hand(n, R, 208000*t**3/12, mu)) if n > 1 else None)
        for h in (.8, .4):
            B = S.Body(rec, h, n); B.hold(B.at(hold)); row[f'held_flange_mesh_{h}'] = [round(float(x)) for x in B.modes(2)[0]]
        low = (lambda r, z: hold(r, z) & (r > 26.)) if i == 0 else (lambda r, z: hold(r, z) & (r < 27.5)); B = S.Body(rec, .8, n); B.hold(B.at(low)); row['held_at_the_screws_only'] = [round(float(x)) for x in B.modes(2)[0]]
        B = S.Body(rec, .8, n); B.hold(B.at(hold)); q = B.at(lambda r, z: abs(r - r0) < 1e-3); B.spring(q, None, (kr*2 if n else kr, kt*2 if n else kt, 0)); row['planets_in_mesh_as_springs'] = [round(float(x)) for x in B.modes(2)[0]]; show(f'ring{i + 1}_{n}_lobes', row)
# ---- rotor: steel shaft with sun 1, 1.1 mm aluminium web, magnet ring
Rm, Rmb, Rrb = S.Ri - .353, S.Ri - .353 - 2.358, S.Ri - .353 - 2.358 - 1.026; MG = S.iso(150000., .28, 7.6e-9); z0, z1 = S.zs0, S.zs1
MGs = dict(MG, Et=3000., nrt=.02, ntz=.005, Grt=1000., Gtz=1000.)          # 68 separate blocks on a glue line: no hoop stiffness of their own
def rotor(h, n, kb, kneg=True, web=1.1):
    B = S.Body([(3., 5., 2.8, 28.4, S.ST), (5., 5.7, 10.3, 22.4, S.ST), (3., 9.5, 6.1, 7.7, S.ST), (9.5, 12., 6.1, 6.1 + web, S.AL), (12., Rrb, 5.3, 5.3 + web, S.AL), (Rrb - 1.3, Rrb, 5.3, 10.2, S.AL), (Rrb, Rmb, z0 - .1, z1 + .1, S.ST), (Rmb, Rm, z0, z1, MGs), (10.2, 17., 3.7, 5.3, S.iso(5000., .3, 4.6e-9))], h, n)
    for r_, a, b in ((5., 2.8, 5.8), (5., 24.6, 28.4)): q = B.at(lambda r, z: (abs(r - r_) < 1e-3) & (z > a - .01) & (z < b + .01)); B.spring(q, None, (kb, kb, kb*.1))
    if kneg: q = B.at(lambda r, z: (abs(r - Rm) < 1e-3) & (z > z0 - .01) & (z < z1 + .01)); B.spring(q, None, (-444., 0, 0) if n == 0 else (-444., -444., 0))
    return B
mr = MS['rotor']['mass_g']*1e-6
for lab, kb in (('soft bearings, 5 N/um', 5e3), ('light spring preload, 40 N/um', 4e4)):
    for n in (0, 1):          # the oval of the ring (2 lobes) needs the glue between the magnets: rotor_ring.py
        row = {}
        for h in (.8, .4): B = rotor(h, n, kb); row[f'mesh_{h}'] = [round(float(x)) for x in B.modes(3 if n else 2, sigma=-1e6)[0]]
        row['without_magnet_pull'] = [round(float(x)) for x in rotor(.8, n, kb, False).modes(3 if n else 2, sigma=-1e6)[0]]
        if n == 1: row['hand_rigid_rotor_on_two_springs_Hz'] = round(math.sqrt((2*kb - 444.)/mr)/2/PI)
        show(f'rotor_{n}_lobes, {lab}', row)
# ---- housing as mounted: shell on the thigh pads, front ring carries what turns
IN = S.iso(208000., .3, 1.); inner = sum(p['mass_g'] for p in MS['parts'] if p['mass_g'] and p['body'] in ('output', 'cage'))*1e-6
for extra, lab in ((0., 'as is'), (.37e-3, 'with 370 g of shank bracket on the output')):
    for n in (0, 1, 2, 3):
        row = {}
        for h in (1.2, .8):
            rho = (inner + extra)/(PI*(34.4**2 - 28.**2)*8.); B = S.Body(S.machine(5000., cover=True) + [(28., 34.4, S.fe['z0'], S.fe['z1'], S.iso(208000., .3, rho))], h, n); S.pads(B); row[f'mesh_{h}'] = [round(float(x)) for x in B.modes(3)[0]]
        show(f'housing_{n}_lobes, {lab}', row)
json.dump(out, open(H + '/parts.json', 'w'), indent=1)
