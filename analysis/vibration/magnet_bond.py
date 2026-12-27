#!/usr/bin/env python
"""How stiff is a millimetre of steel with a row of small magnets glued on?  One magnet and half a gap either side, plane strain, bent like a piece of the ring.
python magnet_bond.py -> magnet_bond.json: the hoop modulus a smooth layer of magnet would need to bend the same.   Glue 0.05 mm under the magnets (drawing); glue modulus and what fills the slit between magnets are assumed."""
import os, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
H = os.path.dirname(os.path.abspath(__file__)); PI = math.pi
TS, HM, TG = 1.026, 2.358, .05; PITCH = 2*PI*28.03/68; GAP = PITCH*(1 - .984)
def cmat(E, nu): c = E/(1 + nu)/(1 - 2*nu); return c*np.array([[1 - nu, nu, 0], [nu, 1 - nu, 0], [0, 0, (1 - 2*nu)/2]])
def graded(a, b, h0, h1, both=False):
    n = max(2, int(round((b - a)/((h0 + h1)/2)))); s = np.linspace(0, 1, n + 1); return a + (b - a)*s
def bend(Eg, slit, m=1):
    """returns A, B, D of the strip per mm of depth, about the middle of the steel"""
    L = PITCH/2; g = GAP/2; hx = .05/m; X = np.unique(np.r_[np.linspace(0, L - g, int(round((L - g)/hx)) + 1), np.linspace(L - g, L, 2*m + 1)]); Y = np.unique(np.r_[np.linspace(-TS/2, TS/2, int(20*m) + 1), np.linspace(TS/2, TS/2 + TG, 3*m + 1), np.linspace(TS/2 + TG, TS/2 + HM, int(40*m) + 1)])
    nx, ny = len(X), len(Y); idx = np.arange(nx*ny).reshape(ny, nx); I, J, V = [], [], []; gp = 1/math.sqrt(3); mats = dict(s=cmat(208000., .3), g=cmat(Eg, .38), m=cmat(150000., .28), a=None)
    for j in range(ny - 1):
        for i in range(nx - 1):
            xc, yc = (X[i] + X[i + 1])/2, (Y[j] + Y[j + 1])/2; k = 's' if yc < TS/2 else ('g' if yc < TS/2 + TG and xc < L - g else ('m' if xc < L - g else ('g' if slit else 'a')))
            if k == 'a': continue
            a, b = X[i + 1] - X[i], Y[j + 1] - Y[j]; C = mats[k]; Ke = np.zeros((8, 8))
            # incompatible modes (Wilson-Taylor) so that thin cells bend rightly
            Kau = np.zeros((4, 8)); Kaa = np.zeros((4, 4))
            for xi in (-gp, gp):
                for et in (-gp, gp):
                    dx = np.array([-(1 - et), 1 - et, 1 + et, -(1 + et)])/4*2/a; dy = np.array([-(1 - xi), -(1 + xi), 1 + xi, 1 - xi])/4*2/b; B = np.zeros((3, 8)); B[0, ::2] = dx; B[1, 1::2] = dy; B[2, ::2] = dy; B[2, 1::2] = dx
                    G = np.array([[-2*xi*2/a, 0, 0, 0], [0, 0, 0, -2*et*2/b], [0, -2*et*2/b, -2*xi*2/a, 0]]); G = G[:, [0, 1, 2, 3]]; w = a*b/4; Ke += w*B.T@C@B; Kau += w*G.T@C@B; Kaa += w*G.T@C@G
            Ke -= Kau.T@np.linalg.solve(Kaa, Kau); n = [idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]]; d = np.array([[2*q, 2*q + 1] for q in n]).ravel(); I += list(np.repeat(d, 8)); J += list(np.tile(d, 8)); V += list(Ke.ravel())
    N = 2*nx*ny; K = sp.csr_matrix((V, (I, J)), shape=(N, N)); used = np.asarray(abs(K).sum(1)).ravel() > 0; left = 2*idx[:, 0]; right = 2*idx[:, -1]; right = right[(used[right])]; yr = Y[(right//2)//nx]
    if not slit: k = yr <= TS/2 + 1e-9; right, yr = right[k], yr[k]
    pin = 2*idx[0, 0] + 1; fixed = np.r_[left, right, pin]; free = np.setdiff1d(np.nonzero(used)[0], fixed); lu = sl.splu(K[free][:, free].tocsc()); R = np.zeros((2, 2))
    for c, val in enumerate((np.full(len(yr), L), yr*L)):
        u = np.zeros(N); u[right] = val; u[free] = lu.solve(-(K[free]@u)); f = K@u; R[0, c] = f[right].sum(); R[1, c] = (f[right]*yr).sum()
    return R
if __name__ == '__main__':
    out = dict(src='computed; glue modulus and slit filling assumed', pitch_mm=round(PITCH, 3), slit_mm=round(GAP, 3), rows=[]); Ds = 208000/(1 - .09)*TS**3/12
    from scipy.optimize import brentq
    for lab, Eg, slit in (('slits empty, soft glue', 700., False), ('slits empty, stiff glue', 2500., False), ('slits full, glue hot and soft', 100., True), ('slits full of soft glue', 700., True), ('slits full of stiff glue', 2500., True)):
        for m in (1, 2):
            R = bend(Eg, slit, m); D = R[1, 1] - R[0, 1]**2/R[0, 0]
            def lam(Et): As, Am = 208000/.91*TS, Et*HM; ym = (TS + HM)/2; return Ds + Et*HM**3/12 + As*Am/(As + Am)*ym**2 - D
            Et = brentq(lam, 0., 3e5) if lam(0) < 0 else 0.; out['rows'].append(dict(case=lab, glue_MPa=Eg, mesh=m, bending_stiffness_vs_steel_alone=round(float(D/Ds), 2), smooth_layer_hoop_MPa=round(Et))); print(out['rows'][-1], flush=True)
    json.dump(out, open(H + '/magnet_bond.json', 'w'), indent=1)
