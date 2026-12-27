"""3D open-circuit end effect: tooth flux per metre of a short stack divided by the 2D value.
Run: python end_effect.py design   (design.json, real iron -> end_effect.json)
     python end_effect.py          (length and overhang trend on two test machines, linear iron)
Total magnetic scalar potential H=-grad(phi), P2 tetrahedra. Iron: B-H curve by Newton (design) or linear mu_r 2000 (trend).
Model: one tooth facing one pole, tooth pitch taken equal to the pole pitch (true ratio 22/24), so planes of symmetry leave half a
pole, half a tooth and half the stack. phi=0 on the plane between poles (field crosses it), natural condition on the pole centre plane
and at mid stack; box ends 15 mm beyond the iron axially and radially. The 2D reference is the same section, same formulation."""
import os; os.environ.setdefault('OMP_NUM_THREADS', '1')
import sys, json, math, time, numpy as np, gmsh, ufl
from mpi4py import MPI
from petsc4py import PETSc
from dolfinx import fem, mesh as dm
from dolfinx.io import gmsh as gio
import dolfinx.fem.petsc as fp
from check_fenics import CASES, MU0, HERE, bh_table
AIR, STAT, TOOTH, ROT, MAIN, SIDE = 1, 2, 3, 4, 5, 6
def spaced(a, b, n, q):  # n steps from a to b, sizes growing by q
    s = np.cumsum(q**np.arange(n)); return list(a+(b-a)*s/s[-1])
def model(g, Ls=None, over=0., h=1.):
    d = -1 if g['outrunner'] else 1; be = np.pi/2/g['p']; Rs = g['Rsi']; Rm = Rs-d*g['g']; Rmb = Rm-d*g['hm']; Rrb = Rmb-d*g['hry']
    r1 = Rs+d*g['ht']; r2 = r1+d*g['ht2']; ry = g['Rso']-d*g['hsy']; Rso = g['Rso']; am = g['alpha']*be
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); G = gmsh.model.geo; O = G.addPoint(0, 0, 0)
    P = lambda r, a, s: G.addPoint(r*math.cos(a), r*math.sin(a), 0, s*h); L = G.addLine; A = lambda a, b: G.addCircleArc(a, O, b)
    fl = lambda r: math.asin(g['bt']/2/r); op = lambda r: be-math.asin(g['bo']/2/r)
    s0, s1 = .22e-3, .7e-3; Rf = max(Rrb-d*15e-3, 3e-3); Re = max(Rso+d*15e-3, 3e-3)
    lv = [(Rf, None, 3e-3), (Rrb, None, s1), (Rmb, am, .5e-3), (Rm, am, s0), (Rs, op(Rs), s0), (r1, op(r1), .35e-3), (r2, fl(r2), .4e-3), (ry, fl(ry), s1), (Rso, None, s1), (Re, None, 3e-3)]
    p = [(P(r, 0, s), P(r, a, s) if a else None, P(r, be, s)) for r, a, s in lv]
    ar = [[A(q[0], q[1]), A(q[1], q[2])] if q[1] else [A(q[0], q[2])] for q in p]
    c0 = [L(p[i][0], p[i+1][0]) for i in range(9)]; c1 = [L(p[i][2], p[i+1][2]) for i in range(9)]; S = {}
    def surf(c, t): S[G.addPlaneSurface([G.addCurveLoop(c, reorient=True)])] = t
    def full(i, t): surf([c0[i], *ar[i+1], c1[i], *ar[i]], t)
    full(0, AIR); full(1, ROT); full(3, AIR); full(8, AIR); full(7, STAT)
    m = L(p[2][1], p[3][1]); surf([c0[2], ar[3][0], m, ar[2][0]], MAIN); surf([m, ar[3][1], c1[2], ar[2][1]], SIDE)
    for i, t in ((4, STAT), (5, STAT), (6, TOOTH)):
        m = L(p[i][1], p[i+1][1]); surf([c0[i], ar[i+1][0], m, ar[i][0]], t); surf([m, ar[i+1][1], c1[i], ar[i][1]], AIR)
    dim = 2
    if Ls:
        dim = 3; H = Ls/2; n = max(4, int(round(H/.9e-3/h))); q = [H-z for z in spaced(0, H, n, 1.35 if n < 8 else 1.2)][::-1][1:]+[H]; q = [z for z in q if z > 1e-9]
        if over: q += list(H+over*np.arange(1, 1+int(round(3/h)))/int(round(3/h)))
        q += spaced(q[-1], H+15e-3, int(round(10/h)), 1.45); Z = H+15e-3; vol = {}
        for s, t in S.items(): vol[[x[1] for x in G.extrude([(2, s)], 0, 0, Z, numElements=[1]*len(q), heights=[z/Z for z in q]) if x[0] == 3][0]] = t
        S = vol
    G.synchronize()
    for t in set(S.values()): gmsh.model.addPhysicalGroup(dim, [k for k, v in S.items() if v == t], t)
    gmsh.model.mesh.generate(dim); D = gio.model_to_mesh(gmsh.model, MPI.COMM_SELF, 0, gdim=dim); gmsh.finalize(); return D.mesh, D.cell_tags, be, abs(ry-r2)
def tooth_flux(g, Ls=None, over=0., ring_over=True, h=1., mufe=2000., Br=1.4, mur=1.05, sat=False, kf=.95, mat='NO20'):
    """Flux through half a tooth, averaged along the coil height [Wb/m], per metre of stack.
    sat=True: B-H curve `mat` solved by Newton to a relative residual of 1e-7. Laminated stator: the curve acts in the plane of the sheets,
    and axial permeability is 1/(1-kf) = 20, set by the insulation. The rotor ring is solid (isotropic, full stacking)."""
    m, ct, be, hc = model(g, Ls, over, h); dim = m.geometry.dim; V = fem.functionspace(m, ('Lagrange', 2)); D0 = fem.functionspace(m, ('DG', 0))
    mu = fem.Function(D0); w = fem.Function(D0); Mv = [fem.Function(D0) for _ in range(2)]; tag = np.zeros(m.topology.index_map(dim).size_local, int); tag[ct.indices] = ct.values
    z = D0.tabulate_dof_coordinates()[:, 2] if dim == 3 else np.zeros(len(tag)); H = Ls/2 if Ls else 1.; isH = g['mag'] == 'halbach'
    st = z < H; mg = z < H+over; mu.x.array[:] = 1.
    mu.x.array[((tag == STAT) | (tag == TOOTH)) & st] = mufe; mu.x.array[(tag == ROT) & (mg if ring_over else st)] = mufe
    M = (tag == MAIN) & mg; Sd = (tag == SIDE) & mg & isH; mu.x.array[M | Sd] = mur; Mv[0].x.array[M] = 1.
    s = 1 if g['outrunner'] else -1; Mv[0].x.array[Sd] = -s*math.sin(be); Mv[1].x.array[Sd] = s*math.cos(be)
    w.x.array[(tag == TOOTH) & st] = 1.
    u, v = ufl.TrialFunction(V), ufl.TestFunction(V); Mu = ufl.as_vector((Mv[0], Mv[1]) + ((0.,) if dim == 3 else ())); dx = ufl.Measure('dx', m, metadata={'quadrature_degree': 2})
    m.topology.create_connectivity(dim-1, dim); f = dm.locate_entities_boundary(m, dim-1, lambda x: abs(x[1]*math.cos(be)-x[0]*math.sin(be)) < 1e-8)
    bc = fem.dirichletbc(0., fem.locate_dofs_topological(V, dim-1, f), V)
    fe = ((tag == STAT) | (tag == TOOTH)) & st; ro = (tag == ROT) & (mg if ring_over else st)
    import basix.ufl
    dg = 2; W = fem.functionspace(m, basix.ufl.quadrature_element(m.basix_cell(), degree=dg)); pts = W.element.interpolation_points; nq = len(pts); rp = lambda a: np.repeat(a, nq)
    gr = ufl.grad; ph = fem.Function(V); g_ = gr(ph); mp, mz, tp, tz, cx = [fem.Function(W) for _ in range(5)]   # secant in plane / axial, tangent excess, coupling flag
    mp.x.array[:] = rp(mu.x.array); mz.x.array[:] = rp(mu.x.array); iso = rp(ro); lam = rp(fe)
    pl = lambda a, b: a[0]*b[0]+a[1]*b[1]; zz = lambda a, b: a[2]*b[2] if dim == 3 else 0*a[0]
    src = fem.form(Br/MU0*ufl.dot(Mu, gr(v))*dx); fR = fem.form((mp*pl(g_, gr(v))+mz*zz(g_, gr(v)))*dx)
    e = lambda f: pl(g_, gr(f))+cx*zz(g_, gr(f)); fJ = fem.form((mp*pl(gr(u), gr(v))+mz*zz(gr(u), gr(v))+tp*e(u)*e(v))*dx)
    fix = bc.dof_indices()[0]; b = fem.assemble_vector(src).array.copy(); b[fix] = 0; gq = fem.Expression(g_, pts); cells = np.arange(len(tag), dtype=np.int32); cx.x.array[iso] = 1.
    if sat:
        mz.x.array[lam] = 1/(1-kf); C = {}
        for k_, sel in (('lam', lam), ('iso', iso)): t2, tn = bh_table(mat, kf if k_ == 'lam' else 1.); C[k_] = (sel, np.sqrt(t2), tn*np.sqrt(t2))
    def res():
        if sat:
            G = gq.eval(m, cells).reshape(-1, dim)
            for k_, (sel, tb, th) in C.items():
                H_ = np.sqrt((G[sel][:, :(3 if k_ == 'iso' else 2)]**2).sum(1)); H_ = np.maximum(H_, 1e-3); i_ = np.clip(np.searchsorted(th, H_)-1, 0, len(th)-2)
                sl = (tb[i_+1]-tb[i_])/(th[i_+1]-th[i_]); B_ = tb[i_]+sl*(H_-th[i_]); hi = H_ > th[-1]; sl[hi] = MU0; B_[hi] = tb[-1]+MU0*(H_[hi]-th[-1])
                ms = B_/H_/MU0; mp.x.array[sel] = ms; tp.x.array[sel] = (sl/MU0-ms)/H_**2
                if k_ == 'iso': mz.x.array[sel] = ms
        r_ = fem.assemble_vector(fR).array-b; r_[fix] = 0; return r_
    def step(r_):
        K = fp.assemble_matrix(fJ, bcs=[bc]); K.assemble(); rh = K.createVecRight(); rh.array[:] = -r_; x = rh.duplicate(); k = PETSc.KSP().create(MPI.COMM_SELF); k.setOperators(K)
        if dim == 2: k.setType('preonly'); k.getPC().setType('lu')
        else: k.setType('cg'); k.getPC().setType('hypre'); k.setTolerances(rtol=1e-3 if sat else 1e-9, max_it=3000)
        k.solve(rh, x); assert k.getConvergedReason() > 0, k.getConvergedReason(); d_ = x.array.copy(); k.destroy(); K.destroy(); return d_
    nb = np.linalg.norm(b); ph.x.array[:] = step(-b); it = 0
    if sat:     # first step above used linear iron; now Newton with step halving
        r_ = res(); n_ = np.linalg.norm(r_)
        while n_ > 1e-7*nb and it < 80:
            d_ = step(r_); p0 = ph.x.array.copy(); w_ = 1.
            while True:
                ph.x.array[:] = p0+w_*d_; r1_ = res(); n1 = np.linalg.norm(r1_)
                if n1 < n_*(1-.1*w_) or w_ < .01: break
                w_ *= .5
            r_, n_ = r1_, n1; it += 1
    tooth_flux.its = it; tooth_flux.conv = n_/nb if sat else 0.
    X = ufl.SpatialCoordinate(m); r = ufl.sqrt(X[0]**2+X[1]**2); er = ufl.as_vector((X[0]/r, X[1]/r)+((0.,) if dim == 3 else ()))
    F = fem.assemble_scalar(fem.form(w*MU0*mp*ufl.dot(-ufl.grad(ph), er)*dx))/hc
    return F/(Ls/2 if Ls else 1.), len(b)
def design():
    """Open-circuit end factor of the machine in design.json with real iron -> end_effect.json."""
    D = json.load(open(os.path.join(HERE, '..', '..', 'design.json'))); m = D['motor']; g = m['g']; L0 = round(m['L']*1e3, 3)
    Br = {'N48SH': 1.40, 'N52SH': 1.44, 'N45UH': 1.35, 'N48UH': 1.39}[m['mg']]*(1-.0011*60); q = dict(mat=m['stat']); assert m['stat'] == m['rot']
    R = dict(kind='computed', source='end_effect.py design: FEniCSx 3D scalar potential, no current, Newton, relative residual below 1e-7', design_version=D['version'], Br_80C=Br,
             note='flux per metre of stack over 2D flux per metre; magnets and rotor ring equal to the stack; one tooth facing one pole, tooth pitch set equal to pole pitch', points=[])
    def run(kind, h, Ls, sat=True, k=1.):
        f2, _ = tooth_flux(g, h=h, sat=sat, Br=Br*k, **q); c = tooth_flux.conv
        for L in Ls:
            v, n = tooth_flux(g, L*1e-3, 0., h=h, sat=sat, Br=Br*k, **q); R['points'].append(dict(kind=kind, L_mm=L, h=h, ratio=float(v/f2), ndof=n, residual=float(max(c, tooth_flux.conv)) if sat else None, flux2D=float(f2))); print(R['points'][-1], flush=True)
    run('solved', 1.4, sorted({8., 12., L0, 16.})); run('solved', 1., [L0]); run('linear iron', 1., [L0], sat=False); run('proxy: magnets 1.3 times stronger', 1.4, [L0], k=1.3)
    return finish(R, L0)
def finish(R, L0):
    best = {}
    for p in sorted(R['points'], key=lambda p: -p['h']):
        if p['kind'] == 'solved': best[p['L_mm']] = p['ratio']    # finest mesh wins
    two = [p['ratio'] for p in R['points'] if p['kind'] == 'solved' and p['L_mm'] == L0]; R['mesh_difference_at_design_length'] = abs(two[0]-two[-1])
    R['equal_length'] = dict(L_mm=sorted(best), ratio=[best[L] for L in sorted(best)], note='every entry is a 3D solution without current')
    R['judgement_under_load'] = dict(range=[.98, .99], kind='assumed', why='no loaded 3D solve was run')
    json.dump(R, open(os.path.join(HERE, 'end_effect.json'), 'w'), indent=1); return R
if __name__ == '__main__' and sys.argv[1:] == ['design']: design()
elif __name__ == '__main__':
    R = dict(note=__doc__, inputs=dict(Br=1.4, mur=1.05, mu_iron=2000), ratio={}); t0 = time.time()
    for n in ('in_parallel', 'in_halbach'):
        g = CASES[n]; f2, _ = tooth_flux(g); q = R['ratio'][n] = dict(flux2D_half_tooth_Wb_per_m=f2, flush={}, overhang_1mm={})
        for L in (8, 12, 16, 24):
            for k, o in (('flush', 0.), ('overhang_1mm', 1e-3)): v, nd = tooth_flux(g, L*1e-3, o); q[k][str(L)] = v/f2
            print(n, L, q['flush'][str(L)], q['overhang_1mm'][str(L)], nd, round(time.time()-t0), 's', flush=True)
            json.dump(R, open(os.path.join(HERE, 'end_effect_linear.json'), 'w'), indent=1)
    c = R['mesh_check_in_parallel_8mm_flush'] = {}
    for h in (1.4, 1., .7): f2, _ = tooth_flux(CASES['in_parallel'], h=h); v, nd = tooth_flux(CASES['in_parallel'], 8e-3, h=h); c[str(h)] = dict(ratio=v/f2, ndof=nd); print(h, c[str(h)], flush=True)
    json.dump(R, open(os.path.join(HERE, 'end_effect_linear.json'), 'w'), indent=1)
