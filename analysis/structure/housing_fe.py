#!/usr/bin/env python
"""Housing under knee loads: gmsh mesh + CalculiX, second-order tetrahedra, linear elastic.
  python analysis/structure/housing_fe.py mesh 2.6     (writes the mesh)
  python analysis/structure/housing_fe.py ccx 2.6                        (solves; adds a row to housing_fe.json)
  python analysis/structure/housing_fe.py fenics 3.0   (second code, its own mesh and its own load integration)
Body: cad/out/parts/housing.step + plate.step (one 7075 part) + the output bearing's outer ring, bonded in its seat (steel, plain section).
Loads: radial F on the loaded half of the raceway, p ~ cos; tilt M as axial traction ~ cos(theta) on the raceway;
shock torque T as tangential traction on the bulkhead face under ring 2's flange.  Held: outer faces of the thigh-screw pads, all directions."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, '../..'); sys.path[:0] = [ROOT + '/cad', ROOT + '/analysis/em']
OUT = os.environ.get('KNEE_CAD_OUT') or os.environ.get('KNEE_OUT') or ROOT + '/cad/out'; WK = os.environ.get('KNEE_WORK') or ROOT + '/scratch/fe'; os.makedirs(WK, exist_ok=True); PI = math.pi
MAT = dict(al=(71700., .33), steel=(208000., .30)); SY = 386.             # 7075-T7351 yield, minimum (supplier table seen as a search excerpt)
def dims():
    m = json.load(open(OUT + '/masses.json')); f = m['fe']; b = m['output_bearing']; return dict(f, F=b['radial_N'], M=b['tilt_Nm']*1e3, T=m['screws']['shock_Nm']*1e3)
def mesh(h, tag):
    import gmsh; d = dims(); gmsh.initialize(); gmsh.option.setNumber('General.Verbosity', 2); gmsh.option.setNumber('General.NumThreads', 1); o = gmsh.model.occ
    a = o.importShapes(OUT + '/parts/housing.step') + o.importShapes(OUT + '/parts/plate.step'); al, _ = o.fuse(a[:1], a[1:]); rm, w = d['rm'] + 1.2, d['z1'] - d['z0']
    r1 = o.addCylinder(0, 0, d['z0'], 0, 0, w, d['ro']); r2 = o.addCylinder(0, 0, d['z0'], 0, 0, w, rm); ring, _ = o.cut([(3, r1)], [(3, r2)]); al = [q for q in al if q[0] == 3]; al, _ = o.cut(al, ring, removeTool=False); o.fragment(al, ring); o.synchronize()
    st = [v for _, v in gmsh.model.getEntities(3) if abs(gmsh.model.occ.getMass(3, v) - PI*(d['ro']**2 - rm**2)*w) < 5]; av = [v for _, v in gmsh.model.getEntities(3) if v not in st]; assert len(st) == 1 and len(av) == 1, (st, av)
    gmsh.model.addPhysicalGroup(3, av, 1); gmsh.model.addPhysicalGroup(3, st, 2); S = {11: [], 12: [], 13: []}
    for _, f in gmsh.model.getEntities(2):
        x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(2, f); c = gmsh.model.occ.getCenterOfMass(2, f); t = gmsh.model.getType(2, f)
        up, _ = gmsh.model.getAdjacencies(2, f); u, v = gmsh.model.getParametrizationBounds(2, f); p = np.array(gmsh.model.getValue(2, f, [(u[0] + v[0])/2, (u[1] + v[1])/2])); r = math.hypot(p[0], p[1])
        if t == 'Cylinder' and list(up) == st and abs(r - rm) < .01: S[11].append(f)
        if t == 'Cylinder' and abs(r - d['OD']) < .01 and d['pad'][0] - .2 < p[2] < d['pad'][1] + .2: S[12].append(f)
        if t == 'Plane' and abs(z0 - d['zb']) < .01 and abs(z1 - d['zb']) < .01 and x1 > d['rs2'] and x0 < -d['rs2'] and x1 < d['Rf'] + 2: S[13].append(f)
    print({k: len(v) for k, v in S.items()}); assert all(S.values())
    for k, v in S.items(): gmsh.model.addPhysicalGroup(2, v, k)
    q = gmsh.option.setNumber; q('Mesh.MeshSizeMax', h); q('Mesh.MeshSizeMin', h/4); q('Mesh.MeshSizeFromCurvature', 10); q('Mesh.MeshSizeExtendFromBoundary', 1); q('Mesh.Algorithm3D', 10); q('Mesh.ElementOrder', 2 if tag == 'ccx' else 1); q('Mesh.SecondOrderLinear', 1); q('Mesh.MshFileVersion', 4.1 if tag != 'ccx' else 4.1)
    gmsh.model.mesh.generate(3); gmsh.write(f'{WK}/{tag}_{h}.msh'); print('nodes', len(gmsh.model.mesh.getNodes()[0]))
    if tag == 'ccx':
        t, x, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(t.max()) + 1, 3)); X[t.astype(int)] = x.reshape(-1, 3); E, F = {}, {}
        for g in (1, 2): E[g] = np.vstack([gmsh.model.mesh.getElements(3, v)[2][0].reshape(-1, 10) for v in gmsh.model.getEntitiesForPhysicalGroup(3, g)]).astype(int)
        for g in S: F[g] = np.vstack([gmsh.model.mesh.getElements(2, v)[2][0].reshape(-1, 6) for v in S[g]]).astype(int)
        np.savez(f'{WK}/ccx_{h}.npz', X=X, E1=E[1], E2=E[2], F11=F[11], F12=F[12], F13=F[13])
    gmsh.finalize()
Gp = np.array([[2/3, 1/6], [1/6, 1/6], [1/6, 2/3]])
def shape6(a, b): c = 1 - a - b; return np.array([c*(2*c-1), a*(2*a-1), b*(2*b-1), 4*c*a, 4*a*b, 4*b*c])
def nodal(X, F, trac):
    """Consistent nodal forces of a traction field on 6-node triangles."""
    f = np.zeros_like(X); A = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]); A = np.linalg.norm(A, axis=1)/2
    for a, b in Gp:
        N = shape6(a, b); x = np.einsum('k,ekj->ej', N, X[F]); t = trac(x)*A[:, None]/3
        for k in range(6): np.add.at(f, F[:, k], N[k]*t)
    return f
def loads(X, F11, F13, d, k=(1, 1, 1)):
    cs = lambda x: x[:, 0]/np.hypot(x[:, 0], x[:, 1]); er = lambda x: np.c_[x[:, :2]/np.hypot(x[:, 0], x[:, 1])[:, None], 0*x[:, 0]]
    fr = nodal(X, F11, lambda x: np.maximum(cs(x), 0)[:, None]*er(x)); fr *= d['F']/fr[:, 0].sum()
    fm = nodal(X, F11, lambda x: cs(x)[:, None]*np.array([0, 0, 1.])); fm *= d['M']/(fm[:, 2]*X[:, 0]).sum()
    et = lambda x: np.c_[-x[:, 1], x[:, 0], 0*x[:, 0]]/np.hypot(x[:, 0], x[:, 1])[:, None]
    ft = nodal(X, F13, et); ft *= d['T']/(X[:, 0]*ft[:, 1] - X[:, 1]*ft[:, 0]).sum(); return k[0]*fr + k[1]*fm*-1 + k[2]*ft          # tilt signed so that it adds to the radial load's own moment
def fitplane(X, U, F11):
    """Rigid motion of the raceway: sideways shift and tilt about y, least squares."""
    n = np.unique(F11); x, u = X[n], U[n]; zc = (x[:, 2].max() + x[:, 2].min())/2; A = np.r_[np.c_[np.ones(len(n)), x[:, 2] - zc, 0*n], np.c_[0*n, -x[:, 0], np.ones(len(n))]]; s = np.linalg.lstsq(A, np.r_[u[:, 0], u[:, 2]], rcond=None)[0]; return s[0]*1e3, abs(s[1])*1e3
def summary(X, U, vm, el, d, F11, F12):
    sh, ti = fitplane(X, U, F11); held = np.unique(F12); hz = X[held]; q = np.unique(el); import scipy.spatial as sp; far = q[sp.cKDTree(hz).query(X[q])[0] > 2.0]
    s = np.sort(vm[far]); i = far[np.argmax(vm[far])]; return dict(raceway_shift_um=sh, raceway_tilt_mrad=ti, vm_max_MPa=float(s[-1]), vm_999_MPa=float(s[int(.999*len(s))]), at=[round(float(v), 1) for v in X[i]], vm_incl_held_edge_MPa=float(vm[q].max()))
def ccx(h):
    d = dims(); D = np.load(f'{WK}/ccx_{h}.npz'); X = D['X']; el = {'AL': D['E1'], 'ST': D['E2']}; o = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]; res = {}
    used = np.unique(np.r_[D['E1'].ravel(), D['E2'].ravel()]); L = ['*NODE,NSET=NALL'] + ['%d,%.6f,%.6f,%.6f' % (i, *X[i]) for i in used]; n = 0
    for k, E in el.items():
        L.append(f'*ELEMENT,TYPE=C3D10,ELSET={k}')
        for e in E: n += 1; L.append(str(n) + ',' + ','.join(map(str, e[o])))
    for k, m in (('AL', 'al'), ('ST', 'steel')): L += [f'*MATERIAL,NAME=M{k}', '*ELASTIC', '%g,%g' % MAT[m], f'*SOLID SECTION,ELSET={k},MATERIAL=M{k}', '']
    L += ['*NSET,NSET=FIX'] + [f'{i},' for i in np.unique(D['F12'])] + ['*BOUNDARY', 'FIX,1,3']; cases = dict(knee_2000N_60Nm=(1, 1, 0), shock_torque=(0, 0, 1), all_together=(1, 1, 1))
    for c, k in cases.items():
        f = loads(X, D['F11'], D['F13'], d, k); L += ['*STEP', '*STATIC,SOLVER=ITERATIVE CHOLESKY' if os.environ.get('ITER') else '*STATIC', '*CLOAD,OP=NEW'] + [f'{i},{j+1},{f[i, j]:.6e}' for i in used for j in range(3) if abs(f[i, j]) > 1e-9] + ['*NODE FILE,OUTPUT=3D', 'U', '*EL FILE', 'S', '*END STEP']
    b = f'{WK}/h_{h}'; open(b + '.inp', 'w').write('\n'.join([l for l in L if l]) + '\n'); import subprocess, time; t = time.time(); r = subprocess.run(['ccx', b], capture_output=True, text=True); print(r.stdout[-300:], time.time() - t, 's')
    U, S = [], []; cur = None
    for l in open(b + '.frd'):
        if l.startswith(' -4'): cur = l.split()[1]; A = np.zeros((len(X), 6)); (U if cur == 'DISP' else S if cur == 'STRESS' else []).append(A)
        elif l.startswith(' -1') and cur: i = int(l[3:13]); v = [float(l[13 + 12*j:25 + 12*j]) for j in range((len(l.rstrip()) - 13)//12)]; A[i, :len(v)] = v
        elif l.startswith(' -3'): cur = None
    for c, u, s in zip(cases, U, S): vm = np.sqrt(.5*((s[:, 0]-s[:, 1])**2 + (s[:, 1]-s[:, 2])**2 + (s[:, 2]-s[:, 0])**2) + 3*(s[:, 3:]**2).sum(1)); res[c] = summary(X, u[:, :3], vm, D['E1'], d, D['F11'], D['F12'])
    save('ccx', h, len(used), res)
def save(code, h, n, res):
    p = H + '/housing_fe.json'; J = json.load(open(p)) if os.path.exists(p) else dict(rows=[]); d = dims(); ds = json.load(open(OUT + '/masses.json'))['design']; J['rows'] = [r for r in J['rows'] if not (r['code'] == code and r['h_mm'] == h and r['design'] == ds)] + [dict(code=code, design=ds, part='housing', E_GPa=MAT['al'][0]/1e3, h_mm=h, nodes=int(n), cases=res)]
    J['hand'] = hand(d); J['note'] = 'Linear, bonded bearing ring, rigid thigh. vm_max leaves out nodes within 2 mm of the held pads. The lasting stress from the stator shrink and the bearing press is not in it. Yield of 7075-T7351 at least 386 MPa (supplier table, search excerpt); v3 and older were drawn in T6, typically 503.'; json.dump(J, open(p, 'w'), indent=1); print(json.dumps(res, indent=1))
def hand(d):
    """Thin round shell from the thigh pads to the bearing: bending + transverse shear, torsion of the neck."""
    R, t = d['Rsh'], d['tsh']; a = (d['z0'] + d['z1'])/2 - sum(d['pad'])/2; M = d['F']*a + d['M']; I = PI*R**3*t
    return dict(arm_mm=a, moment_Nm=M/1e3, bending_MPa=M*R/I, shear_MPa=d['F']/(PI*R*t), bending_tilt_mrad=(d['M']*a + d['F']*a*a/2)/(MAT['al'][0]*I)*1e3, neck_shear_at_shock_MPa=d['T']/(2*PI*d['Rn']**2*d['tn']), neck_gauge_microstrain_at_peak=d['T']/2/(2*PI*d['Rn']**2*d['tn'])/80000*1e6/2)
def fenics(h):
    from mpi4py import MPI; import ufl, dolfinx, dolfinx.fem.petsc as fp; from dolfinx import fem; from dolfinx.io import gmsh as gio; from petsc4py import PETSc
    d = dims(); r = gio.read_from_msh(f'{WK}/fen_{h}.msh', MPI.COMM_WORLD, 0, gdim=3); m, ct, ft = (r.mesh, r.cell_tags, r.facet_tags) if hasattr(r, 'mesh') else r[:3]
    V = fem.functionspace(m, ('Lagrange', 2, (3,))); Q = fem.functionspace(m, ('DG', 0)); E, nu = fem.Function(Q), fem.Function(Q)
    for g, k in ((1, 'al'), (2, 'steel')): E.x.array[ct.find(g)], nu.x.array[ct.find(g)] = MAT[k]
    u, v = ufl.TrialFunction(V), ufl.TestFunction(V); eps = lambda w: ufl.sym(ufl.grad(w)); lm, mu = E*nu/(1+nu)/(1-2*nu), E/2/(1+nu); sg = lambda w: 2*mu*eps(w) + lm*ufl.tr(eps(w))*ufl.Identity(3)
    ds = ufl.Measure('ds', m, subdomain_data=ft); x = ufl.SpatialCoordinate(m); rr = ufl.sqrt(x[0]**2 + x[1]**2); c = x[0]/rr; I = lambda f, k: fem.assemble_scalar(fem.form(f*ds(k))); pos = ufl.max_value(c, 0)
    tr = pos*ufl.as_vector((x[0]/rr, x[1]/rr, 0)); tm = ufl.as_vector((0, 0, -c)); tt = ufl.as_vector((-x[1]/rr, x[0]/rr, 0)); a_ = d['F']/I(tr[0], 11); b_ = d['M']/I(c*x[0], 11); c_ = d['T']/I(rr, 13)
    bc = fem.dirichletbc(np.zeros(3), fem.locate_dofs_topological(V, 2, ft.find(12)), V); A = fp.assemble_matrix(fem.form(ufl.inner(sg(u), eps(v))*ufl.dx), bcs=[bc]); A.assemble()
    ns = fp.create_vector(V) if False else None; ks = PETSc.KSP().create(m.comm); ks.setOperators(A); ks.setType('cg'); A.setBlockSize(3)
    X = V.tabulate_dof_coordinates()[:, :3]; B = []; 
    for q in range(6):
        w = np.zeros_like(X)
        if q < 3: w[:, q] = 1
        else: i, j = ((0, 1), (1, 2), (2, 0))[q-3]; w[:, :] = 0; w[:, i] = -X[:, j]; w[:, j] = X[:, i]
        B.append(w.ravel())
    B = np.linalg.qr(np.array(B).T)[0].T; A.setNearNullSpace(PETSc.NullSpace().create(vectors=[PETSc.Vec().createWithArray(b.copy()) for b in B])); ks.getPC().setType('gamg'); ks.setTolerances(rtol=1e-8); res = {}
    fd = np.unique(ft.find(11)); nd = fem.locate_dofs_topological(V, 2, ft.find(11)); W = fem.functionspace(m, ('DG', 1)); al = ct.find(1); hx = X[fem.locate_dofs_topological(V, 2, ft.find(12))]
    for k, t in (('knee_2000N_60Nm', a_*tr + b_*tm), ('shock_torque', None), ('all_together', a_*tr + b_*tm)):
        L = (ufl.inner(t, v)*ds(11) if t is not None else 0) + (c_*ufl.inner(tt, v)*ds(13) if k != 'knee_2000N_60Nm' else 0); b = fp.assemble_vector(fem.form(L)); fem.petsc.set_bc(b, [bc]); s = fem.Function(V); y = A.createVecRight(); ks.solve(b, y); s.x.array[:] = y.array; print(k, 'iterations', ks.getIterationNumber(), 'reason', ks.getConvergedReason(), flush=True)
        S = sg(s); dv = S - ufl.tr(S)/3*ufl.Identity(3); e = fem.Function(W); ip = W.element.interpolation_points; e.interpolate(fem.Expression(ufl.sqrt(1.5*ufl.inner(dv, dv)), ip() if callable(ip) else ip)); vm = e.x.array; cx = W.tabulate_dof_coordinates()[:, :3]; dd = np.unique(np.concatenate([W.dofmap.cell_dofs(q) for q in al])); far = dd[np.concatenate([np.sqrt(((c_[:, None] - hx[None])**2).sum(2)).min(1) for c_ in np.array_split(cx[dd], len(dd)//2000 + 1)]) > 2.0]; o = np.sort(vm[far]); U = s.x.array.reshape(-1, 3); sh, ti = fitplane(X, U, nd); res[k] = dict(raceway_shift_um=sh, raceway_tilt_mrad=ti, vm_max_MPa=float(o[-1]), vm_999_MPa=float(o[int(.999*len(o))]), at=[round(float(z), 1) for z in cx[far[np.argmax(vm[far])]]])
    save('fenics', h, len(X), res)
if __name__ == '__main__':
    w, h = sys.argv[1], float((sys.argv + ['3'])[2]); {'mesh': lambda: mesh(h, 'ccx'), 'meshf': lambda: mesh(h, 'fen'), 'ccx': lambda: ccx(h), 'fenics': lambda: fenics(h), 'hand': lambda: print(json.dumps(hand(dims()), indent=1))}[w]()
