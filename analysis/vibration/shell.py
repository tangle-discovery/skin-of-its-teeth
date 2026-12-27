#!/usr/bin/env python
"""Bodies of revolution that bend with n lobes.  Displacement = (u cos n0, v sin n0, w cos n0), u v w unknown in the r-z half plane, 9-node elements.
Materials may differ along r, 0 and z (stacked sheet, teeth with coils between them).  A small 2D problem per n instead of a large 3D one.
  python shell.py check      thin ring and tube against the textbook formulas
  python shell.py cases      stator, housing, bulkhead, cover: natural frequencies and give under the magnets' pull  -> stator_housing.json
Units: mm, N, tonne, s, MPa."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [R0 + '/analysis/em']; PI = math.pi
def iso(E, nu, rho): G = E/2/(1 + nu); return dict(Er=E, Et=E, Ez=E, nrt=nu, nrz=nu, ntz=nu, Grz=G, Grt=G, Gtz=G, rho=rho)
AL = iso(71700., .33, 2.81e-9); ST = iso(208000., .30, 7.85e-9)
def Cmat(m):
    """6x6 stiffness, order rr tt zz rz rt tz"""
    S = np.zeros((6, 6)); S[0, 0], S[1, 1], S[2, 2] = 1/m['Er'], 1/m['Et'], 1/m['Ez']
    S[0, 1] = S[1, 0] = -m['nrt']/m['Er']; S[0, 2] = S[2, 0] = -m['nrz']/m['Er']; S[1, 2] = S[2, 1] = -m['ntz']/m['Et']
    S[3, 3], S[4, 4], S[5, 5] = 1/m['Grz'], 1/m['Grt'], 1/m['Gtz']; C = np.linalg.inv(S); assert np.linalg.eigvalsh(C).min() > 0, m; return C
class Body:
    """rects: list of (r0, r1, z0, z1, material); later ones overwrite earlier ones; None = hole"""
    def __init__(s, rects, h, n):
        br = sorted({round(x, 5) for q in rects for x in q[:2]}); bz = sorted({round(x, 5) for q in rects for x in q[2:4]})
        def grid(b): return np.unique(np.round(np.concatenate([np.linspace(a, c, max(1, math.ceil((c - a)/h - 1e-9)) + 1) for a, c in zip(b[:-1], b[1:])]), 6))
        R, Z = grid(br), grid(bz); s.n = n; nr, nz = len(R) - 1, len(Z) - 1; rc, zc = (R[1:] + R[:-1])/2, (Z[1:] + Z[:-1])/2; mats = []; mid = -np.ones((nr, nz), int)
        for r0, r1, z0, z1, m in rects:
            k = -1 if m is None else next((i for i, q in enumerate(mats) if q is m), None)
            if k is None: mats.append(m); k = len(mats) - 1
            mid[np.ix_((rc > r0) & (rc < r1), (zc > z0) & (zc < z1))] = k
        R2 = np.sort(np.r_[R, rc]); Z2 = np.sort(np.r_[Z, zc]); N2 = len(Z2); i, j = np.nonzero(mid >= 0); el = np.stack([(2*i + a)*N2 + 2*j + b for a in range(3) for b in range(3)], 1)
        used, inv = np.unique(el, return_inverse=True); s.el = inv.reshape(el.shape); s.r, s.z = R2[used//N2], Z2[used % N2]; s.m = mid[i, j]; s.mats = mats; s.nn = len(used); s._build()
    def _build(s):
        n = s.n; q = np.array([-math.sqrt(.6), 0, math.sqrt(.6)]); wq = np.array([5, 8, 5])/9; L = lambda x: np.array([x*(x - 1)/2, 1 - x*x, x*(x + 1)/2]); dL = lambda x: np.array([x - .5, -2*x, x + .5])
        ne = len(s.el); X, Y = s.r[s.el], s.z[s.el]; hr, hz = (X[:, 6] - X[:, 0])/2, (Y[:, 2] - Y[:, 0])/2; Cs = np.array([Cmat(m) for m in s.mats])[s.m]; rho = np.array([m['rho'] for m in s.mats])[s.m]; K = np.zeros((ne, 27, 27)); M = np.zeros((ne, 27, 27)); fac = 2*PI if n == 0 else PI
        for a, wa in zip(q, wq):
            for b, wb in zip(q, wq):
                N = np.outer(L(a), L(b)).ravel(); Nr = np.outer(dL(a), L(b)).ravel()[None]/hr[:, None]; Nz = np.outer(L(a), dL(b)).ravel()[None]/hz[:, None]; r = X@N; B = np.zeros((ne, 6, 27)); Nn = N[None]/r[:, None]
                B[:, 0, 0::3] = Nr; B[:, 1, 0::3] = Nn; B[:, 1, 1::3] = n*Nn; B[:, 2, 2::3] = Nz; B[:, 3, 0::3] = Nz; B[:, 3, 2::3] = Nr; B[:, 4, 0::3] = -n*Nn; B[:, 4, 1::3] = Nr - Nn; B[:, 5, 1::3] = Nz; B[:, 5, 2::3] = -n*Nn
                w = wa*wb*hr*hz*r*fac; K += np.einsum('eji,ejk,ekl,e->eil', B, Cs, B, w, optimize=True); NN = np.outer(N, N)
                for c in range(3): M[:, c::3, c::3] += NN[None]*(w*rho)[:, None, None]
        d = np.stack([3*s.el + c for c in range(3)], 2).reshape(ne, 27); I, J = np.repeat(d, 27, 1).ravel(), np.tile(d, 27).ravel(); f = lambda A: sp.csc_matrix((A.ravel(), (I, J)), shape=(3*s.nn,)*2); s.K, s.M = f(K), f(M); s.fix = np.zeros(3*s.nn, bool)
        if n == 0: s.fix[1::3] = True
    def at(s, f): return np.nonzero(f(s.r, s.z))[0]
    def hold(s, nodes, c=(0, 1, 2)):
        for k in c: s.fix[3*nodes + k] = True
    def spring(s, na, nb, k):
        """springs per node pair (na -> nb, or to ground if nb is None): k = (radial, tangential, axial) total around, N/mm"""
        fac = 2*PI if s.n == 0 else PI
        for c in range(3):
            if not k[c]: continue
            v = np.full(len(na), k[c]/len(na)*fac/(2*PI)); a = 3*na + c
            if nb is None: s.K = s.K + sp.csc_matrix((v, (a, a)), shape=s.K.shape)
            else: b = 3*nb + c; s.K = s.K + sp.csc_matrix((np.r_[v, v, -v, -v], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=s.K.shape)
    def line(s, nodes_r, z0, z1, comp):
        """consistent nodal load for unit traction (cos or sin n0) on the cylinder r = nodes_r, z0..z1"""
        f = np.zeros(3*s.nn); k = s.at(lambda r, z: (abs(r - nodes_r) < 1e-4) & (z > z0 - 1e-4) & (z < z1 + 1e-4)); k = k[np.argsort(s.z[k])]; fac = 2*PI if s.n == 0 else PI
        for a in range(0, len(k) - 2, 2): h = s.z[k[a + 2]] - s.z[k[a]]; f[3*k[a:a + 3] + comp] += np.array([1, 4, 1])/6*h*nodes_r*fac
        return f
    def modes(s, k=8, sigma=-1e5):
        q = np.nonzero(~s.fix)[0]; K, M = s.K[q][:, q], s.M[q][:, q]; w, V = sl.eigsh(K, k=k, M=M, sigma=sigma, which='LM'); o = np.argsort(w); U = np.zeros((3*s.nn, k)); U[q] = V[:, o]; return np.sqrt(np.maximum(w[o], 0))/2/PI, U
    def give(s, f, om=0., eta=0.):
        q = np.nonzero(~s.fix)[0]; K, M = s.K[q][:, q], s.M[q][:, q]; U = np.zeros(3*s.nn, complex if eta else float); import pypardiso; A = K - om**2*M; n = len(q)
        if not eta: U[q] = pypardiso.spsolve(sp.csr_matrix(A), f[q].real.copy()); return U          # with damping: a real system of twice the size (SuperLU is very slow on complex numbers here)
        B = sp.csr_matrix(sp.bmat([[A, -eta*K], [eta*K, A]])); x = pypardiso.spsolve(B, np.r_[f[q].real, f[q].imag]); U[q] = x[:n] + 1j*x[n:]; return U
def ring_hand(n, R, EI, mu): return n*(n*n - 1)/math.sqrt(n*n + 1)*math.sqrt(EI/(mu*R**4))/2/PI
# ------------------------------------------------------------------ our machine
D = json.load(open(R0 + '/design.json')); mo = D['motor']; g = mo['g']; MS = json.load(open(R0 + '/cad/out/masses.json')); fe = MS['fe']
from motor import coil, masses, D_CU
Ri, Ro = g['Rsi']*1e3, g['Rso']*1e3; Ry = Ro - g['hsy']*1e3; Ls = mo['L']*1e3; zc = [p for p in MS['parts'] if p['id'] == 'stator'][0]['centroid_mm'][2]; zs0, zs1 = zc - Ls/2, zc + Ls/2
Qs = g['Q']; bt = g['bt']*1e3; vf = Qs*bt/(PI*(Ri + Ry)); endax = coil(g, mo['L'])['axial_end']*1e3
def series(a, b, f): return 1/(f/a + (1 - f)/b)
def tooth(Es, nus=.3, EF=200000.):
    """teeth (share vf of the circle) with coils of modulus Es between them; mass from the field model's copper and iron + epoxy"""
    G, Gs = 77000., Es/2/(1 + nus); w = masses(g, 1., mo['fill'], mo['stat'], mo['rot']); A = PI*(Ry**2 - Ri**2)*1e-6; As = coil(g, 1)['As']*2*Qs; yk = PI*(Ro**2 - Ry**2)*1e-6*.95*8120; rho = (w['fe'] - yk + As*mo['fill']*D_CU + As*(1 - mo['fill'])*1600)/A
    return dict(Er=vf*EF + (1 - vf)*Es, Et=series(EF, Es, vf), Ez=.5*vf*EF + (1 - vf)*max(Es, 1.), nrt=.3, nrz=.1, ntz=.02 if Es < 2000 else .1, Grt=series(G, Gs, vf), Grz=max(vf*10000., Gs), Gtz=series(10000., Gs, vf), rho=rho*1e-12)
def yoke(Ez=100000., Gz=20000.): return dict(Er=.95*210000., Et=.95*210000., Ez=Ez, nrt=.3, nrz=.3*.95*210000/210000, ntz=.3, Grt=.95*80000., Grz=Gz, Gtz=Gz, rho=.95*8.12e-9)
def endturn(Es):
    A = PI*(Ry**2 - Ri**2)*endax*2; m = sum(p['mass_g'] for p in MS['parts'] if p['id'].startswith('coil')); w = masses(g, mo['L'], mo['fill'], mo['stat'], mo['rot']); As = coil(g, 1)['As']*2*Qs
    slot = As*mo['fill']*D_CU*mo['L']*1e3; rho = max(m - slot, 1.)*1e-6/A + .0*A; return dict(iso(max(Es, .5)*.6, .3, rho + .9e-9*(Es > 500)))
def machine(Es, wall=1.2, housing=True, cover=False, stator=True, front=True, bulk=3.0, joint=None, wall_z=None, extra=None):
    q = []; Rh = Ro + wall; zb0, zb1 = fe['pad'][0], fe['zb']; pilot = .02
    if housing:
        q += [(Ro, Rh, .0, 29.4, AL), (13.5, Rh, zb0, zb0 + bulk, AL), (fe['Rf'], fe['Rf'] + 1.6, zb1, 30., AL)]
        if front: q += [(36.3, 37.5, zb1, 45.2, AL), (37.5, Rh, 29.4, 30.1, AL), (37.5, 40., 43.0, 53.2, AL), (38., 40., 45.2, 55.2, AL), (34.4, 38., fe['z0'], fe['z1'], ST), (36.3, 38., 44.2, 45.2, AL)]
    if cover: q += [(.5, Ro, 0., 1.2, AL), (6.5, 9., 1.2, 5.8, AL)]
    if stator:
        T, E = tooth(Es), endturn(Es); q += [(Ry, Ro, zs0, zs1, yoke()), (Ri, Ry, zs0, zs1, T), (Ri + 1.2, Ry, zs0 - endax + .15, zs0, E), (Ri + 1.2, Ry, zs1, zs1 + endax - .15, E)]
    return q + (extra or [])
def pads(b, wall=1.2):
    """thigh screws: the housing's outside held in all directions over the pad length"""
    b.hold(b.at(lambda r, z: (r > Ro + wall - .01) & (z > fe['pad'][0] - .01) & (z < fe['pad'][1] + .01)))
def study(Es, n=2, h=1., held=True, k=10, PR=1., PT=0., **kw):
    b = Body(machine(Es, **kw), h, n)
    if held and kw.get('housing', True): pads(b, kw.get('wall', 1.2))
    f, U = b.modes(k); F = b.line(Ri, zs0, zs1, 0) if kw.get('stator', True) else None; o = dict(nodes=b.nn, Hz=[round(float(x), 1) for x in f])
    if F is not None:
        Ft = b.line(Ri, zs0, zs1, 1); s = b.give((PR*F + PT*Ft)*1e-6) if held or n not in (0, 1) and False else None; q = (U*F[:, None]).sum(0); wm = (2*PI*np.maximum(f, 1e-3))**2; yo = b.at(lambda r, z: (abs(r - Ro) < 1e-4) & (z > zs0 - .01) & (z < zs1 + .01))
        om = b.at(lambda r, z: (r > Ro + kw.get('wall', 1.2) - .01) & (z < 25)) if kw.get('housing', True) else yo
        # modal force per Pa of n-lobed pull -> motion of the outer wall, per mode: static give of that mode alone
        o['mode_static_um_per_100kPa'] = [round(float(abs(q[i])*.1/wm[i]*np.abs(U[3*om, i]).max()*1e3), 3) for i in range(len(f)) if f[i] > 5]
        if s is not None: o['static_um_per_100kPa'] = dict(wall_max=round(float(np.abs(s[3*om]).max()*1e5*1e3), 3), bore_mean=round(float((s*F).sum()/(F.sum() or 1)*1e5*1e3), 3))
    return o, b, f, U
if __name__ == '__main__':
    c = (sys.argv + ['cases'])[1]
    if c == 'check':
        for n in (2, 3):
            for t, L in ((1.2, 14.), (3., 14.)):
                for h in (1.2, .6): b = Body([(38 - t/2, 38 + t/2, 0, L, ST)], h, n); print(n, t, h, b.nn, 'FE', b.modes(6, sigma=-1e4)[0].round(1), 'hand', round(ring_hand(n, 38, 208000*t**3/12, 7.85e-9*t), 1))
    else:
        rows = []; EMPTY, FULL = 100., 5000.        # MPa: loose dry copper; copper in a slot filled with resin (both assumed ends of a range)
        KW = {'stator alone, loose ring': dict(housing=False, held=False), 'stator in a bare tube, no bulkhead, no cover': dict(held=False, front=False, extra=[(0.1, Ro + 1.3, 24.9, 60, None)]), 'in housing on the thigh, no cover': {}, 'in housing on the thigh, with cover': dict(cover=True), 'in housing, nothing bolted on, no cover': dict(held=False), 'in housing, nothing bolted on, with cover': dict(held=False, cover=True)}
        for lab, kw in KW.items():
            for n, h, Es in [(2, 1., E) for E in (100., 1000., 5000., 12000.)] + [(2, .7, 1000.), (4, 1., EMPTY), (4, 1., FULL), (3, 1., EMPTY), (3, 1., FULL)]:
                o = study(Es, n, h, **kw)[0]; rows.append(dict(case=lab, coil_modulus_MPa=Es, lobes=n, mesh_mm=h, nodes=o['nodes'], Hz=[x for x in o['Hz'][:5]], um_per_100kPa_each_mode=o.get('mode_static_um_per_100kPa', [])[:4])); print(rows[-1], flush=True)
                json.dump(dict(src='computed (shell.py); copper modulus and end supports assumed', rows=rows), open(os.path.dirname(os.path.abspath(__file__)) + '/stator_housing.json', 'w'), indent=1)
