"""Independent second-code check of em2d.py: FEniCSx, quadratic elements, full 360 degree gmsh model, no symmetry.
Run:  python check_fenics.py cases            (all test cases -> check_fenics.json)
      ... check_fenics.py one '{"Q":24,...}' --NI 300 --pos 0 --kf .95 --Br 1.4 --mur 1.05     (one JSON geometry)
SI units, per metre of stack, one turn per coil, all coils of a phase in series.
Conventions (own derivation, not em2d's): B=curl(A z), so radial flux through a tooth = A(higher angle)-A(lower angle);
pole 0 is magnetised outward and centred on the rotor angle theta. Current for maximum torque per amp follows
T = sum i dlambda/dtheta. Torque on the rotor is positive in the +theta direction."""
import os, sys, json, math, argparse, subprocess, tempfile, time
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
MU0 = 4e-7*np.pi
HERE = os.path.dirname(os.path.abspath(__file__))
AIR, STAT, ROT, MAG0, CU0 = 1, 2, 3, 100, 1000    # MAG0+4*pole+{0 main,1 low side,2 high side}; CU0+2*tooth+{0 low,1 high}

def bh_table(name='NO20', kf=.95):
    """H(B) of materials.py. That module needs scipy, which the FEniCS environment lacks, so ask another Python that has it (CAD_PYTHON) once."""
    fn = os.path.join(tempfile.gettempdir(), f'bh_{name}_{kf}_{os.getuid()}.npy')
    if not os.path.exists(fn):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
        py = os.environ.get('CAD_PYTHON', 'python3')
        subprocess.run([py, '-c', f'import sys;sys.path.insert(0,{HERE!r});import numpy as np;from materials import nu_table;'
                        f'np.save({fn!r},np.array(nu_table({name!r},{kf})[:2]))'], check=True, env=env)
    return np.load(fn)

def winding(Q, p):
    """Star of slots. returns phase, sign per tooth; electrical axis angle of phase a; winding factor."""
    e = (np.arange(Q)+.5)*2*np.pi/Q*p
    z = np.exp(1j*(e-e[0]))
    k = np.floor(np.round((np.angle(z) % (2*np.pi))/(np.pi/3), 9)).astype(int) % 6
    ph = np.array([0, 2, 1, 0, 2, 1])[k]; sg = np.array([1, -1, 1, -1, 1, -1])[k]
    v = np.array([(sg*np.exp(1j*e))[ph == f].sum() for f in range(3)])
    assert np.ptp(abs(v)) < 1e-9*Q and np.allclose(np.angle(v[1:]/v[0]), [2*np.pi/3, -2*np.pi/3]), 'unbalanced winding'
    return ph, sg, np.angle(v), abs(v[0])/(Q/3)*abs(math.sin(p*np.pi/Q))

def build(g, theta, h=1.0):
    """Conforming mesh by explicit lines and arcs, rotor at mechanical angle theta."""
    import gmsh
    from mpi4py import MPI
    from dolfinx.io import gmsh as gio
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.add('m'); G = gmsh.model.geo
    Q, p = g['Q'], g['p']; d = -1 if g['outrunner'] else 1
    Rs = g['Rsi']; Rm = Rs-d*g['g']; Rmb = Rm-d*g['hm']; Rrb = Rmb-d*g['hry']
    r1 = Rs+d*g['ht']; r2 = r1+d*g['ht2']; ry = g['Rso']-d*g['hsy']; Rso = g['Rso']
    O = G.addPoint(0, 0, 0); tags = {}
    P = lambda r, a, s: G.addPoint(r*math.cos(a), r*math.sin(a), 0, s*h)
    arc = lambda a, b: G.addCircleArc(a, O, b)
    loop = lambda c: G.addCurveLoop(c, reorient=True)
    def surf(loops, tag): s = G.addPlaneSurface(loops); tags.setdefault(tag, []).append(s)
    def ring(r, s, n=None):
        q = [P(r, k*np.pi/3, s) for k in range(6)]; c = [arc(q[k], q[(k+1) % 6]) for k in range(6)]
        if n:
            for x in c: G.mesh.setTransfiniteCurve(x, max(4, int(round(n/6/h)))+1)
        return loop(c)
    # stator, slot by slot; slot k lies between teeth k and k+1
    tp = 2*np.pi/Q; fl = lambda r: tp/2-math.asin(g['bt']/2/r); op = lambda r: math.asin(g['bo']/2/r)
    sg = .16e-3; st = .35e-3; sy = .8e-3
    N = []
    for k in range(Q):
        c = (k+1)*tp
        N.append(dict(aL=P(Rs, c-op(Rs), sg), aR=P(Rs, c+op(Rs), sg), bL=P(r1, c-op(r1), st), bR=P(r1, c+op(r1), st),
                 cL=P(r2, c-fl(r2), st), cR=P(r2, c+fl(r2), st), m=P(r2, c, sy), dL=P(ry, c-fl(ry), sy), dR=P(ry, c+fl(ry), sy), e=P(ry, c, sy)))
    bore = []; zig = []
    for k, n in enumerate(N):
        l = G.addLine
        op_ = arc(n['aL'], n['aR']); s1 = l(n['aL'], n['bL']); s2 = l(n['bL'], n['cL']); s3 = l(n['aR'], n['bR']); s4 = l(n['bR'], n['cR'])
        m1 = arc(n['cL'], n['m']); m2 = arc(n['m'], n['cR']); f1 = l(n['cL'], n['dL']); f2 = l(n['cR'], n['dR'])
        b1 = arc(n['dL'], n['e']); b2 = arc(n['e'], n['dR']); mid = l(n['m'], n['e'])
        tooth = arc(n['aR'], N[(k+1) % Q]['aL'])
        surf([loop([op_, s3, s4, m2, m1, s2, s1])], AIR)
        surf([loop([m1, mid, b1, f1])], CU0+2*k+1)                 # low-angle half of slot k = high side of tooth k
        surf([loop([m2, f2, b2, mid])], CU0+2*((k+1) % Q))
        bore += [op_, tooth]; zig += [s1, s2, f1, b1, b2, f2, s4, s3, tooth]
    Lbore = loop(bore); Lso = ring(Rso, 1.2e-3); surf([loop(zig), Lso] if d < 0 else [Lso, loop(zig)], STAT)
    # rotor
    pp = np.pi/p; e = (1-g['alpha'])*pp/2; F = []; K = []
    for k in range(2*p):
        for a in (k*pp-pp/2, k*pp-pp/2+e, k*pp+pp/2-e): F.append(P(Rm, a+theta, .3e-3)); K.append(P(Rmb, a+theta, .6e-3))
    n = 6*p; cf = [arc(F[i], F[(i+1) % n]) for i in range(n)]; cb = [arc(K[i], K[(i+1) % n]) for i in range(n)]
    ra = [G.addLine(F[i], K[i]) for i in range(n)]
    for i in range(n):
        j = i % 3; t = MAG0+4*(i//3)+{0: 1, 1: 0, 2: 2}[j]
        surf([loop([cf[i], ra[(i+1) % n], cb[i], ra[i]])], t if (j == 1 or g['mag'] == 'halbach') else AIR)
    Lrb = ring(Rrb, 1e-3); surf([Lrb, loop(cb)] if d < 0 else [loop(cb), Lrb], ROT)
    # air gap: three layers, middle one is the stress annulus
    ng = 2*np.pi*Rs/.15e-3; rA = Rm+d*g['g']/3; rB = Rm+2*d*g['g']/3
    LA = ring(rA, sg, ng); LB = ring(rB, sg, ng); GAP = 5
    for (x, y), t in zip(((loop(cf), LA), (LA, LB), (LB, Lbore)), (AIR, GAP, AIR)): surf([y, x] if d > 0 else [x, y], t)
    # outside air and the hole inside
    Ri, Ro = (Rrb, Rso) if d > 0 else (Rso, Rrb)
    q = ring(Ro+15e-3, 4e-3); surf([q, Lso if d > 0 else Lrb], AIR); surf([Lrb if d > 0 else Lso], AIR)
    G.synchronize()
    for t, s in tags.items(): gmsh.model.addPhysicalGroup(2, s, t)
    gmsh.option.setNumber('Mesh.Algorithm', 6); gmsh.model.mesh.generate(2)
    data = gio.model_to_mesh(gmsh.model, MPI.COMM_SELF, 0, gdim=2); gmsh.finalize()
    return data.mesh, data.cell_tags, dict(rA=min(rA, rB), rB=max(rA, rB), d=d, GAP=GAP)

class Solver:
    def __init__(s, g, theta=0., Br=1.40, mur=1.05, kf=.95, stat='NO20', rot='NO20', h=1.0, order=2, kfr=None, tol=1e-8, Bknee=None):
        import ufl, basix.ufl
        from dolfinx import fem, mesh as dm
        s.g, s.theta, s.Br, s.mur = g, theta, Br, mur; s.fem, s.ufl = fem, ufl
        s.ph, s.sg, s.ax, s.kw = winding(g['Q'], g['p'])
        s.msh, s.ct, s.inf = build(g, theta, h); m = s.msh
        s.V = fem.functionspace(m, ('Lagrange', order)); s.A = fem.Function(s.V)
        m.topology.create_connectivity(1, 2); R = max(np.hypot(*m.geometry.x[:, :2].T))
        bd = dm.locate_entities_boundary(m, 1, lambda x: np.hypot(x[0], x[1]) > R*.98)
        s.bc = fem.dirichletbc(0., fem.locate_dofs_topological(s.V, 1, bd), s.V)
        s.deg = 2*order; md = {'quadrature_degree': s.deg, 'quadrature_scheme': 'default'}
        s.dx = ufl.Measure('dx', m, metadata=md); s.dxt = ufl.Measure('dx', m, subdomain_data=s.ct, metadata=md)
        W = fem.functionspace(m, basix.ufl.quadrature_element(m.basix_cell(), degree=s.deg)); s.nu = fem.Function(W); s.dnu = fem.Function(W)
        s.nq = W.element.interpolation_points.shape[0]
        D0 = fem.functionspace(m, ('DG', 0)); s.J = fem.Function(D0); s.Mx = fem.Function(D0); s.My = fem.Function(D0)
        s.pcf = [fem.Function(D0) for _ in range(3)]
        tag = np.zeros(m.topology.index_map(2).size_local, int); tag[s.ct.indices] = s.ct.values; assert tag.min() > 0; s.tag = tag
        s.area = fem.assemble_vector(fem.form(ufl.TestFunction(D0)*s.dx)).array.copy()
        pp = np.pi/g['p']
        for t in np.unique(tag):
            c = tag == t
            if t >= CU0:
                k, hi = divmod(t-CU0, 2); s.pcf[s.ph[k]].x.array[c] = s.sg[k]*(1 if hi else -1)/s.area[c].sum()
            elif t >= MAG0:
                k, j = divmod(t-MAG0, 4); pol = 1-2*(k % 2)
                if j == 0: dr = pol*np.array([math.cos(k*pp+theta), math.sin(k*pp+theta)])
                else:   # side block: uniform, tangential at the pole boundary, feeding the pole that faces the gap
                    a = k*pp+theta+(pp/2 if j == 2 else -pp/2); toward = -1 if j == 2 else 1  # toward this pole's centre
                    dr = pol*toward*s.inf['d']*np.array([-math.sin(a), math.cos(a)])
                s.Mx.x.array[c], s.My.x.array[c] = dr
        s.ism = tag >= MAG0; s.ism &= tag < CU0
        s.tb = {STAT: bh_table(stat, kf), ROT: bh_table(rot, kfr or kf)}; s.tol, s.Bknee = tol, Bknee
        s.nu.x.array[:] = 1/MU0; s.nu.x.array[np.repeat(s.ism, s.nq)] = 1/(MU0*mur)
        ga = ufl.grad(s.A); v = ufl.TestFunction(s.V); u = ufl.TrialFunction(s.V)
        s.B = ufl.as_vector((ga[1], -ga[0])); cv = ufl.as_vector((v.dx(1), -v.dx(0))); cu = ufl.as_vector((u.dx(1), -u.dx(0)))
        s.M = ufl.as_vector((s.Mx, s.My))
        s.F = fem.form((s.nu*ufl.dot(s.B, cv)-Br/(MU0*mur)*ufl.dot(s.M, cv)-s.J*v)*s.dx)
        s.K = fem.form((s.nu*ufl.dot(cu, cv)+2*s.dnu*ufl.dot(s.B, cu)*ufl.dot(s.B, cv))*s.dx)
        s.Bq = fem.Expression(s.B, W.element.interpolation_points)
        s.cells = np.arange(len(tag), dtype=np.int32)
        x = ufl.SpatialCoordinate(m); r = ufl.sqrt(x[0]**2+x[1]**2); br = (s.B[0]*x[0]+s.B[1]*x[1])/r; bt = (s.B[1]*x[0]-s.B[0]*x[1])/r
        s.fT = fem.form(r*br*bt/MU0/(s.inf['rB']-s.inf['rA'])*s.inf['d']*s.dxt(s.inf['GAP']))
        s.fl = [fem.form(f*s.A*s.dx) for f in s.pcf]
    def update(s):
        B = s.Bq.eval(s.msh, s.cells).reshape(len(s.cells), s.nq, 2); b2 = (B**2).sum(2); nu = s.nu.x.array.reshape(-1, s.nq); dn = s.dnu.x.array.reshape(-1, s.nq)
        for t, (x, y) in s.tb.items():
            c = s.tag == t; q = b2[c]; i = np.minimum((q/x[1]).astype(int), len(x)-2); sl = (y[i+1]-y[i])/x[1]
            nu[c] = np.minimum(y[i]+sl*(q-x[i]), 1/MU0); dn[c] = np.maximum(sl, 0)*(q < x[-1])
        s.Bv = B; return B
    def solve(s, I, tol=None, maxit=60):
        """Newton with step halving on the residual. I: ampere-turns per coil of each phase."""
        from petsc4py import PETSc
        tol = tol or s.tol
        import dolfinx.fem.petsc as fp
        s.J.x.array[:] = sum(i*f.x.array for i, f in zip(I, s.pcf))
        fixed = s.bc.dof_indices()[0]
        def res():
            s.update(); b = s.fem.assemble_vector(s.F).array.copy(); b[fixed] = 0; return b
        if not hasattr(s, 'ref'):
            A0 = s.A.x.array.copy(); s.A.x.array[:] = 0; s.ref = np.linalg.norm(res()); s.A.x.array[:] = A0
        b = res(); n = np.linalg.norm(b); it = 0
        while n > tol*s.ref and it < maxit:
            K = fp.assemble_matrix(s.K, bcs=[s.bc]); K.assemble()
            ks = PETSc.KSP().create(K.comm); ks.setOperators(K); ks.setType('preonly'); ks.getPC().setType('lu'); ks.getPC().setFactorSolverType('mumps')
            rh = K.createVecRight(); rh.array[:] = -b; dx = rh.duplicate(); ks.solve(rh, dx); dA = dx.array.copy(); ks.destroy(); K.destroy()
            A0 = s.A.x.array.copy(); w = 1.
            while True:
                s.A.x.array[:] = A0+w*dA; b1 = res(); n1 = np.linalg.norm(b1)
                if n1 < n*(1-.1*w) or w < .02: break
                w *= .5
            b, n = b1, n1; it += 1
        s.it, s.conv = it, n/s.ref
        if s.conv > 1e-5: print('NOT CONVERGED', s.conv, flush=True)
        lam = np.array([s.fem.assemble_scalar(f) for f in s.fl]); I = np.asarray(I, float)
        c = np.where(s.ism)[0]; al = s.Bv[c, :, 0]*s.Mx.x.array[c, None]+s.Bv[c, :, 1]*s.My.x.array[c, None]
        am = al.mean(1); o = np.argsort(am); w = np.cumsum(s.area[c][o])/s.area[c].sum()
        main = (s.tag[c]-MAG0) % 4 == 0
        a1 = al.ravel(); o1 = np.argsort(a1); w1 = np.cumsum(np.repeat(s.area[c]/al.shape[1], al.shape[1])[o1]); ex = {'Bmag_p01_points': a1[o1][np.searchsorted(w1, .01*w1[-1])]}   # percentile over points, not element means
        if s.Bknee is not None:     # area share of main and side blocks driven below the knee
            for nm, q in (('main', main), ('side', ~main)): ex['below_knee_'+nm] = float((s.area[c][q]*(al[q] < s.Bknee).mean(1)).sum()/s.area[c][q].sum())
        return dict(**ex, T=s.fem.assemble_scalar(s.fT), lam=lam, Bmag_min=al.min(), Bmag_min_main=al[main].min(), Bmag_p01=am[o][np.searchsorted(w, .01)],
                    Bmag_mean=(am*s.area[c]).sum()/s.area[c].sum(), it=it, conv=s.conv, ndof=len(b))
    def coenergy(s, I):
        """int (int_0^H B dH) at the solved state = int J A - stored energy."""
        b2 = (s.Bv**2).sum(2); w = np.zeros_like(b2); air = (s.tag == AIR) | (s.tag == s.inf['GAP']) | (s.tag >= CU0); w[air] = b2[air]/2/MU0
        for t, (x, y) in s.tb.items():
            c = s.tag == t; E = np.concatenate([[0], np.cumsum((y[1:]+y[:-1])/2*x[1])])/2; q = b2[c]
            i = np.minimum((q/x[1]).astype(int), len(x)-2); f = q-x[i]; w[c] = E[i]+(y[i]*f+(y[i+1]-y[i])/x[1]*f*f/2)/2
        c = s.ism; dx = s.Bv[c, :, 0]-s.Br*s.Mx.x.array[c, None]; dy = s.Bv[c, :, 1]-s.Br*s.My.x.array[c, None]; w[c] = (dx**2+dy**2)/2/MU0/s.mur
        W = s.fem.Function(s.nu.function_space); W.x.array[:] = w.ravel()
        return s.fem.assemble_scalar(s.fem.form((s.J*s.A-W)*s.dx))
    def iq(s, NI, gamma=0.):
        """Peak ampere-turns NI on the q axis at this rotor position (phase axis minus electrical rotor angle)."""
        return NI*np.sin(s.ax-s.g['p']*s.theta+gamma)

def dq(lam, ax, pth):
    """d and q flux linkage in the frame of the rotor."""
    a = ax-pth; return 2/3*(lam*np.cos(a)).sum(), 2/3*(lam*np.sin(a)).sum()

def short_circuit(g, th, n0=400., **kw):
    """Steady three-phase short, resistance neglected: current on -d that brings the d flux linkage to zero (secant search)."""
    S = Solver(g, th, **kw); u = np.cos(S.ax-g['p']*th); out = {}
    def f(n): r = S.solve(-n*u); out.clear(); out.update(r); return dq(r['lam'], S.ax, g['p']*th)[0]
    a, b = 0., n0; fa = f(a); l0 = fa; fb = f(b)
    for _ in range(12):
        if abs(fb) < 1e-3*l0: break
        a, b, fa = b, b-fb*(b-a)/(fb-fa), fb; fb = f(b)
    return dict(NI_short_peak=b, lam_d_residual=fb, lam_d_open=l0, **{k: (float(v) if np.isscalar(v) else [float(x) for x in v]) for k, v in out.items() if k != 'lam'})

def study(g, NIs=(0, 300, 1500), npos=4, vw=True, **kw):
    """npos positions over 60 electrical degrees; returns a dict per current."""
    p = g['p']; out = {}; ths = np.arange(npos)*np.pi/3/p/npos+.1*np.pi/3/p/npos; acc = {n: [] for n in NIs}; de = np.radians(.5)/p; t0 = time.time()
    for k, th in enumerate(ths):
        S = Solver(g, th, **kw)
        for n in NIs:
            I = S.iq(n); r = S.solve(I); ld, lq = dq(r['lam'], S.ax, p*th); r.update(ld=ld, lq=lq, Tli=1.5*p*ld*n, I=I); acc[n].append(r)
    if vw:     # virtual work at the first position: constant current, rotor moved +-0.5 electrical degree
        W = {n: [] for n in NIs}
        for s_ in (-1, 1):
            S = Solver(g, ths[0]+s_*de, **kw)
            for n in NIs: I = acc[n][0]['I']; S.solve(I); W[n].append(S.coenergy(I))
    for n in NIs:
        a = acc[n]; f = lambda k: [x[k] for x in a]
        o = dict(T_maxwell=np.mean(f('T')), T_maxwell_samples=f('T'), T_lambda_i=np.mean(f('Tli')), lam_d=np.mean(f('ld')), lam_q=np.mean(f('lq')),
                 lam_abc_pos0=list(a[0]['lam']), i_abc_pos0=list(a[0]['I']), Bmag_min=min(f('Bmag_min')), Bmag_min_main=min(f('Bmag_min_main')), Bmag_p01=min(f('Bmag_p01')), Bmag_mean=np.mean(f('Bmag_mean')),
                 newton_its=f('it'), worst_residual=max(f('conv')), ndof=a[0]['ndof'])
        for k in a[0]:
            if k.startswith('below'): o[k] = max(f(k))
            if k == 'Bmag_p01_points': o[k] = min(f(k))
        if vw: o.update(T_virtual_work_pos0=(W[n][1]-W[n][0])/(2*de), T_maxwell_pos0=a[0]['T'])
        out[str(n)] = {k: (float(v) if np.isscalar(v) and not isinstance(v, int) else [float(q) for q in v] if isinstance(v, (list, tuple)) else v) for k, v in o.items()}
    out['kw'] = float(winding(g['Q'], p)[3]); out['seconds'] = time.time()-t0; return out

G0 = dict(Q=24, p=11, outrunner=0, Rso=38e-3, Rsi=26e-3, g=.4e-3, hm=2.5e-3, hry=2.2e-3, hsy=2.2e-3, bt=3.6e-3, bo=1.5e-3, ht=.6e-3, ht2=.6e-3, alpha=.86, mag='parallel')
OUT = dict(outrunner=1, Rso=22e-3, Rsi=33e-3)
CASES = {'in_parallel': G0, 'in_halbach': dict(G0, mag='halbach'), 'out_parallel': dict(G0, **OUT), 'out_halbach': dict(G0, mag='halbach', **OUT)}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('what', choices=['cases', 'one', 'design']); ap.add_argument('geo', nargs='?'); ap.add_argument('--NI', type=float, nargs='+', default=[300.])
    ap.add_argument('--pos', type=float, help='rotor angle, mechanical degrees; omit for the 4-position mean'); ap.add_argument('--h', type=float, default=1.); ap.add_argument('--out')
    for k, v in (('Br', 1.4), ('mur', 1.05), ('kf', .95)): ap.add_argument('--'+k, type=float, default=v)
    a = ap.parse_args(); kw = dict(Br=a.Br, mur=a.mur, kf=a.kf, h=a.h)
    if a.what == 'design':     # the frozen machine in design.json: search temperature (80 C) and demagnetisation temperature (100 C)
        D = json.load(open(os.path.join(HERE, '..', '..', 'design.json'))); m = D['motor']; g = m['g']; d = -1 if g['outrunner'] else 1
        rt = g['Rsi']+d*(g['ht']+g['ht2']); ry = g['Rso']-d*g['hsy']; Acs = (np.pi*abs(ry**2-rt**2)/g['Q']-abs(ry-rt)*g['bt'])/2
        NIp = 60e6*math.sqrt(2)*Acs*m['fill']; Br20 = {'N48SH': 1.40, 'N52SH': 1.44, 'N45UH': 1.35, 'N48UH': 1.39}[m['mg']]; Hcj = 1592e3 if m['mg'][-2:] == 'SH' else 1990e3
        fn = a.out or os.path.join(HERE, 'check_design.json'); R = dict(version=D['version'], geometry=g, coil_side_area_m2=Acs, magnet=m['mg'], fill=m['fill'], NI_peak=NIp, L=m['L'], runs={})
        for T in ([int(a.geo)] if a.geo else [80, 100]):
            Br = Br20*(1-.0011*(T-20)); knee = Br-a.mur*MU0*Hcj*(1-.0055*(T-20)); k2 = dict(kw, Br=Br, kfr=1., stat=m['stat'], rot=m['rot'], tol=1e-6, Bknee=knee)
            R['runs'][str(T)] = r = dict(inputs=k2, **study(g, (0, 300, NIp) if T == 80 else (NIp,), npos=4 if T == 80 else 2, vw=False, **k2)); print(T, json.dumps(r), flush=True); json.dump(R, open(fn, 'w'), indent=1)
            if T == 100: r['steady_short'] = short_circuit(g, 0., NIp, **k2); print(r['steady_short'], flush=True); json.dump(R, open(fn, 'w'), indent=1)
    elif a.what == 'cases':
        names = a.geo.split(',') if a.geo else list(CASES); fn = a.out or os.path.join(HERE, 'check_fenics.json')
        R = json.load(open(fn)) if os.path.exists(fn) else {}
        for n in names:
            R[n+('' if a.h == 1 else f'_h{a.h:g}')] = r = dict(geometry=CASES[n], inputs=kw, **study(CASES[n], **kw))
            print(n, {k: (round(v['lam_d'], 5), round(v['T_maxwell'], 2), round(v['T_lambda_i'], 2), 'pos0 vw/mx', round(v['T_virtual_work_pos0'], 2), round(v['T_maxwell_pos0'], 2), 'Bmin', round(v['Bmag_min'], 3), round(v['Bmag_p01'], 3), v['newton_its']) for k, v in r.items() if k.isdigit()}, round(r['seconds']), 's', flush=True)
            json.dump(R, open(fn, 'w'), indent=1)
    else:
        g = json.load(open(a.geo)) if os.path.exists(a.geo) else json.loads(a.geo)
        if a.pos is None: print(json.dumps(study(g, tuple(a.NI), **kw), indent=1))
        else:
            S = Solver(g, math.radians(a.pos), **kw)
            for n in a.NI: r = S.solve(S.iq(n)); print(json.dumps({k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in r.items()}))
