#!/usr/bin/env python
"""Leg in the plane of the knee: shank and thigh as beams, hip mass, foot in the air or on a rubber sole; the rotor hangs on the gear at the knee.
frame(flexion, foot) -> matrices without the gear spring;  modes(K_gear) -> natural frequencies.      python leg.py -> leg.json
All leg numbers are ASSUMED (we did not design a leg): 60 kg robot, 0.42 m links, aluminium tubes."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, scipy.linalg as la
H = os.path.dirname(os.path.abspath(__file__)); PI = math.pi; MS = json.load(open(H + '/../../cad/out/masses.json')); I = 22.6705; JM = MS['rotor']['Jz_kg_m2']
LEG = dict(L=.42, shank=dict(D=.040, t=.002, m=2.5), thigh=dict(D=.050, t=.0025, m=4.0), foot_kg=1.5, hip_kg=1.5, body_kg=20., knee_fixed_kg=.55, knee_out_kg=.37, sole_N_m=(1.5e5, 3e5), stiffer=1., note='assumed; stiffer: factor on the bending stiffness of the bare tubes, same mass')
def beam(E, A, Iz, m, L, c, s):
    k = np.zeros((6, 6)); a, b = E*A/L, E*Iz/L**3; k[np.ix_([0, 3], [0, 3])] = [[a, -a], [-a, a]]; kb = b*np.array([[12, 6*L, -12, 6*L], [6*L, 4*L*L, -6*L, 2*L*L], [-12, -6*L, 12, -6*L], [6*L, 2*L*L, -6*L, 4*L*L]]); k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = kb
    M = np.zeros((6, 6)); q = m*L/420; M[np.ix_([0, 3], [0, 3])] = m*L/6*np.array([[2, 1], [1, 2]]); M[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] = q*np.array([[156, 22*L, 54, -13*L], [22*L, 4*L*L, 13*L, -3*L*L], [54, 13*L, 156, -22*L], [-13*L, -3*L*L, -22*L, 4*L*L]])
    T = np.zeros((6, 6)); T[:3, :3] = T[3:, 3:] = [[c, s, 0], [-s, c, 0], [0, 0, 1]]; return T.T@k@T, T.T@M@T
def frame(flex_deg, ground=True, body=True, n=8, P=LEG):
    """nodes: ankle .. knee (shank side) | knee (thigh side) .. hip.  knee sides share x, y.  last unknown: rotor turn relative to the thigh, seen at the knee"""
    a = math.radians(flex_deg); sh, th = .4*a, .6*a; L = P['L']; E = 71.7e9*P.get('stiffer', 1.); nd = 2*(n + 1); K = np.zeros((3*nd, 3*nd)); M = np.zeros((3*nd, 3*nd)); ds = (math.sin(sh), math.cos(sh)); dt = (-math.sin(th), math.cos(th)); xy = [(0., 0.)]
    for (q, d, off) in ((P['shank'], ds, 0), (P['thigh'], dt, n + 1)):
        D, t = q['D'], q['t']; A = PI*(D - t)*t; Iz = PI*(D - t)**3*t/8
        for e in range(n): k, m = beam(E, A, Iz, q['m']/L, L/n, d[0], d[1]); i = 3*(off + e); K[i:i + 6, i:i + 6] += k; M[i:i + 6, i:i + 6] += m
    def lump(i, m, J=0): M[3*i, 3*i] += m; M[3*i + 1, 3*i + 1] += m; M[3*i + 2, 3*i + 2] += J
    lump(0, P['foot_kg'], .004); lump(n, P['knee_out_kg'], 2e-4); lump(n + 1, P['knee_fixed_kg'], 5e-4); lump(2*n + 1, P['hip_kg'] + (P['body_kg'] if body else 0), .02 + (.6 if body else 0))
    if ground: K[0, 0] += P['sole_N_m'][0]; K[1, 1] += P['sole_N_m'][1]
    N = 3*nd; T = np.zeros((N + 1, N - 1)); j = 0; ix = {}
    for i in range(N):
        if i in (3*(n + 1), 3*(n + 1) + 1): T[i, ix[i - 3]] = 1; continue
        T[i, j] = 1; ix[i] = j; j += 1
    T[N, j] = 1; ix['q'] = j; K2 = np.zeros((N + 1, N + 1)); K2[:N, :N] = K; M2 = np.zeros((N + 1, N + 1)); M2[:N, :N] = M; tq = 3*(n + 1) + 2; M2[tq, tq] += JM; M2[tq, N] += JM*I; M2[N, tq] += JM*I; M2[N, N] += JM*I*I + (JKN - JM*I*I)
    K3, M3 = T.T@K2@T, T.T@M2@T; ks, kt = ix[3*n + 2], ix[tq]; b = np.zeros(j + 1); b[j] = 1; b[ks] += 1; b[kt] -= 1          # twist of the gear = rotor (at the knee) - (shank - thigh); positive knee torque straightens: sign only
    b = np.zeros(j + 1); b[j] = 1; b[ks] = -1; b[kt] = 1; e = lambda i, d: np.array([d[0] if k == ix.get(3*i, -1) else d[1] if k == ix.get(3*i + 1, -1) else 0 for k in range(j + 1)])
    return dict(K=K3, M=M3, b=b, q=j, hip=(e(2*n + 1, (1, 0)), e(2*n + 1, (0, 1))), shank=e(n//2, (ds[1], -ds[0])), thigh=e(n + 1 + n//2, (dt[1], -dt[0])), knee=(e(n, (1, 0)), e(n, (0, 1))), ankle=(e(0, (1, 0)), e(0, (0, 1))), th_s=ks, th_t=kt)
JKN = json.load(open(H + '/driveline.json'))['J_knee_kg_m2']
def modes(F, Kg): w, V = la.eigh(F['K'] + Kg*np.outer(F['b'], F['b']), F['M']); return np.sqrt(np.maximum(w, 0))/2/PI, V
if __name__ == '__main__':
    out = []
    for st in (1., 8., 200.):
      for nm, fl, g in (('swing, foot in the air', 60, False), ('squat, foot on the ground', 54, True), ('standing', 8, True)):
        for Kg in (1.5e4, 4e4, 1.2e5):
            F = frame(fl, g, True, P=dict(LEG, stiffer=st)); f, V = modes(F, Kg); tw = np.array([(Kg*(F['b']@V[:, k])**2)/max((2*PI*f[k])**2, 1.) for k in range(len(f))]); k = np.argsort(-tw)[:3]; rigid = math.sqrt(Kg/JKN)/2/PI
            out.append(dict(case=nm, tube_stiffer=st, gear_stiffness=Kg, Hz_two_inertias=round(rigid, 1), Hz=[round(float(f[i]), 1) for i in k], share_of_strain_in_gear=[round(float(tw[i]), 2) for i in k], all_Hz=[round(float(x), 1) for x in f if 1 < x < 900])); print(out[-1])
    json.dump(dict(leg=LEG, rows=out), open(H + '/leg.json', 'w'), indent=1)
