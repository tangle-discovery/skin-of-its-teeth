"""Shrink fit of the stator in the aluminium housing: finite elements with contact.   -> stator_fit_fe.json
A  axisymmetric: housing shell with rear end, bulkhead and front shell against the stator yoke. Contact opens where it would pull; sliding is free.
B  plane, 60 degrees of the ring with real teeth. dog: notch for one tooth of the front stop, as built, but over the whole length (the real one is 1.2 mm long, so its effect is scaled by
   length, not solved in 3D). channel: two low ribs outside for the gauge wires, as built. key and groove: a long pin on the joint line and a wire groove inside the housing, both REJECTED,
   because the ring bends at them and the tooth ends move out of round.
Teeth, coils and potting add no hoop stiffness in A. Linear elastic. Quadratic triangles, own small solver.
python analysis/structure/stator_fit_fe.py [mesh factor]"""
import os, sys, json, math, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path.insert(0, R0 + '/cad'); from actuator import Layout
import gmsh
D = json.load(open(os.environ.get('KNEE_DESIGN') or R0 + '/design.json')); L = Layout(D); DU = json.load(open(os.environ.get('KNEE_DUTY') or R0 + '/analysis/thermal/duty.json')); PI = math.pi; MF = float((sys.argv + ['1'])[1])
AL, CF = (71.7e3, .33, 23.4e-6), (200e3, .30, 9.7e-6)      # MPa, -, 1/K.  7075: handbook values from memory. 49 % CoFe strip: VACUUMSCHMELZE table seen as a search excerpt (200 GPa, 9.7e-6)
FIT = tuple(1e3*q for q in L.fit); MU = .12                                # um on diameter at 20 C, loosest and tightest;  friction assumed, not used to hold torque
Rs, Ry, Rh, z0, z1 = L.Rso, L.ry, L.Rh, *L.mz; dia = 2*Rs
G3 = [(1/6, 1/6), (2/3, 1/6), (1/6, 2/3)]
def shape(a, b):
    c = 1 - a - b; N = np.array([c*(2*c-1), a*(2*a-1), b*(2*b-1), 4*a*c, 4*a*b, 4*b*c]); da = np.array([1-4*c, 4*a-1, 0, 4*(c-a), 4*b, -4*b]); db = np.array([1-4*c, 0, 4*b-1, -4*a, 4*a, 4*(c-b)]); return N, da, db
def stiff(X, T, mat, axi):
    """x = radius, y = axis when axi; else plane stress, unit thickness."""
    I, J, V, B_ = [], [], [], []
    for t in range(len(T)):
        e = T[t]; E, nu = mat[t][:2]; xe = X[e]; ke = np.zeros((12, 12))
        if axi: C = E/(1+nu)/(1-2*nu)*np.array([[1-nu, nu, nu, 0], [nu, 1-nu, nu, 0], [nu, nu, 1-nu, 0], [0, 0, 0, (1-2*nu)/2]])
        else: C = E/(1-nu*nu)*np.array([[1, nu, 0, 0], [nu, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, (1-nu)/2]])
        for a, b in G3:
            N, da, db = shape(a, b); Jm = np.array([da@xe, db@xe]); dJ = abs(np.linalg.det(Jm)); g = np.linalg.solve(Jm, np.array([da, db])); r = N@xe[:, 0]; B = np.zeros((4, 12)); B[0, ::2] = g[0]; B[1, 1::2] = g[1]; B[3, ::2] = g[1]; B[3, 1::2] = g[0]
            if axi: B[2, ::2] = N/r
            ke += B.T@C@B*dJ/6*(2*PI*r if axi else 1); B_.append((t, C@B))
        d = np.empty(12, int); d[::2] = 2*e; d[1::2] = 2*e + 1; I += list(np.repeat(d, 12)); J += list(np.tile(d, 12)); V += list(ke.ravel())
    return sp.csr_matrix((V, (I, J)), shape=(2*len(X),)*2), B_
def solve(K, fixed, pairs, gap):
    """pairs: (dofs and coefficients) rows g(u) = u_outer - u_inner >= gap, force only pushes."""
    n = K.shape[0]; act = np.ones(len(pairs), bool); free = np.setdiff1d(np.arange(n), fixed)
    for it in range(60):
        a = np.where(act)[0]; C = sp.lil_matrix((len(a), n))
        for i, k in enumerate(a):
            for q, c in pairs[k]: C[i, q] = c
        C = C.tocsr()[:, free]; A = sp.bmat([[K[free][:, free], C.T], [C, None]]).tocsc(); s = sl.spsolve(A, np.r_[np.zeros(len(free)), np.full(len(a), gap)]); u = np.zeros(n); u[free] = s[:len(free)]; lam = np.zeros(len(pairs)); lam[a] = s[len(free):]    # lam < 0 pushes the outer part out
        g = np.array([sum(c*u[q] for q, c in p) for p in pairs]) - gap; new = act.copy(); new[act & (lam > 1e-9)] = False; new[~act & (g < -1e-9)] = True
        if (new == act).all(): break
        act = new
    return u, -lam, act
def mesh(polys, h, name):
    """polys: [(tag, [(x, y, size)], arcs)] -> X, T, tag of each triangle. No shared nodes between polys."""
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.add(name); g = gmsh.model.geo
    for tag, P, arcs, divs in polys:
        p = [g.addPoint(x, y, 0, s*MF) for x, y, s in P]; ls = []; c0 = g.addPoint(0, 0, 0)
        for i in range(len(P)):
            j = (i + 1) % len(P); l = g.addCircleArc(p[i], (c0 if arcs[i] == 'O' else g.addPoint(*arcs[i], 0)), p[j]) if arcs.get(i) else g.addLine(p[i], p[j]); ls.append(l)
            if i in divs: g.mesh.setTransfiniteCurve(l, max(2, int(divs[i]/MF)) + 1)
        g.addPlaneSurface([g.addCurveLoop(ls)], tag); g.addPhysicalGroup(2, [tag], tag)
    g.synchronize(); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(2); ids, x, _ = gmsh.model.mesh.getNodes(); x = x.reshape(-1, 3)[:, :2]; m = {}; X = []; T, M = [], []
    pos = dict(zip(ids, x))
    for tag, *_ in polys:
        _, _, en = gmsh.model.mesh.getElements(2, tag); en = en[0].reshape(-1, 6)
        for e in en:
            for q in e:
                if q not in m: m[q] = len(X); X.append(pos[q])
            T.append([m[q] for q in e]); M.append(tag)
    gmsh.finalize(); return np.array(X), np.array(T), np.array(M)
def interface(X, T, M, on, t1, t2):
    a = [q for q in np.unique(T[M == t1]) if on(X[q])]; b = [q for q in np.unique(T[M == t2]) if on(X[q])]; o = []
    for q in a:
        d = np.hypot(*(X[b] - X[q]).T); k = int(np.argmin(d))
        if d[k] < 2e-3: o.append((q, b[k]))
    return o
def stress(X, T, mat, B_, u, w=None):
    """Gauss-point stress: returns element-averaged-to-node stress."""
    S = np.zeros((len(X), 4)); n = np.zeros(len(X))
    for t, CB in B_: e = T[t]; d = np.empty(12); d[::2] = u[2*e]; d[1::2] = u[2*e+1]; s = CB@d; S[e] += s; n[e] += 1
    return S/n[:, None]
vm = lambda s: np.sqrt(.5*((s[:, 0]-s[:, 1])**2 + (s[:, 1]-s[:, 2])**2 + (s[:, 2]-s[:, 0])**2) + 3*s[:, 3]**2)
# ---------- A
def axial():
    bk = L.bk; xr = L.xr; s = .45; f = .3; Ho = [(Rs, z0, f), (Rs, z1, f), (L.stop['ri'], z1, f), (L.stop['ri'], z1 + L.stop['ring'], f), (Rs, z1 + L.stop['ring'], f), (Rs, bk[0], s), (L.mid_b.ro, bk[0], 1.), (L.mid_b.ro, bk[1], 1.), (L.Rr2, bk[1], s), (L.Rr2, xr.z0, s), (xr.ro, xr.z0, s), (xr.ro, xr.z1, s), (L.Rlock, xr.z1, s), (L.Rlock, L.len, s), (L.OD, L.len, s), (L.OD, xr.z0 - 1, s), (L.Rh2, xr.z0 - 3.5, s), (L.Rh2, L.f2[1] + .8, s), (Rh, L.f2[1] - .6, s), (Rh, 0, s), (L.Rcov, 0, s), (L.Rcov, L.cover_t, s), (Rs, L.cover_t, s)]
    N = 46; St = [(Ry, z0, f), (Rs, z0, f), (Rs, z1, f), (Ry, z1, f)]; X, T, M = mesh([(1, Ho, {}, {0: N}), (2, St, {}, {1: N})], s, 'axi'); mat = [AL if q == 1 else CF for q in M]; K, B_ = stiff(X, T, mat, True)
    P = interface(X, T, M, lambda x: abs(x[0] - Rs) < 1e-6 and z0 - 1e-6 <= x[1] <= z1 + 1e-6, 1, 2); P.sort(key=lambda p: X[p[0]][1]); pairs = [[(2*a, 1.), (2*b, -1.)] for a, b in P]
    k = int(np.argmin(np.hypot(X[:, 0] - L.mid_b.ro, X[:, 1] - bk[0]))); ks = P[len(P)//2][1]; fixed = np.array([2*k + 1, 2*ks + 1]); u1, lam, act = solve(K, fixed, pairs, .5e-3*100)              # 100 um on diameter
    S = stress(X, T, mat, B_, u1); al = np.unique(T[M == 1]); st = np.unique(T[M == 2]); mid = lambda r, z: int(np.argmin(np.hypot(X[:, 0] - r, X[:, 1] - z))); F = lam.sum(); at = lambda r, z: 2e3*u1[2*mid(r, z)]
    return dict(nodes=len(X), per_100um=dict(mean_pressure_MPa=F/(2*PI*Rs*L.L), contact_share=float(act.mean()), housing_hoop_mid_MPa=float(S[mid((Rs+Rh)/2, (z0+z1)/2), 2]), housing_vm_max_MPa=float(vm(S)[al].max()), vm_max_at=[round(float(v), 2) for v in X[al[np.argmax(vm(S)[al])]]], yoke_hoop_mid_MPa=float(S[mid((Rs+Ry)/2, (z0+z1)/2), 2]), stator_bore_shrinks_um=-at(Ry, (z0+z1)/2), bore_taper_um=float(np.ptp([at(Ry, z) for z in np.linspace(z0, z1, 15)]))),
        diameter_change_um_per_100um=dict(outside_over_stator=at(Rh, (z0+z1)/2), cover_seat=at(L.Rcov, 0), carrier_bearing_seat=at(L.mid_b.ro, (bk[0]+bk[1])/2), ring2_pilot_zone=at(L.Rf, bk[1]), thigh_rim_outside=at(Rh, sum(bk)/2), output_bearing_seat=at(xr.ro, (xr.z0+xr.z1)/2)))
# ---------- B
DOG = dict(w=L.stop['w'], deep=L.stop['deep'], long=L.stop['long'])                                  # three teeth on the front stop, in notches of the first six sheets only
KEY = dict(d=1.5, inset=.35, rib=39.9, rib_half_deg=5.5)            # pin diameter; its centre sits this far inside the joint line; outside radius of the local rib
def ring(kind):
    """Angles from the key (or groove) centre line; tooth centres at 0, 10, ... 60 deg."""
    rp = KEY['d']/2; rc = Rs - KEY['inset']; V = lambda r, a: (r*math.cos(a), r*math.sin(a)); ca = (rc*rc + Rs*Rs - rp*rp)/(2*rc*Rs); aj = math.acos(ca); end = PI/3; Rib = KEY['rib']; ah = math.radians(KEY['rib_half_deg']); fn, fi, co = .07, .3, .45; Hb = [0, .02]
    if kind in ('plain', 'dog', 'channel'): inner = [(Rs, 0., fi)]; arcs_h = {}; a1 = 0. if kind != 'dog' else math.asin(DOG['w']/2/Rs)
    elif kind == 'key': inner = [(rc + rp, 0., fn), (*V(Rs, aj), fn)]; arcs_h = {0: (rc, 0.)}; a1 = aj
    else:                                                                      # wire groove, 2.0 wide x 0.65 deep, 0.3 corner radius, housing only
        w, dp, rf = 1.0, .65, .3; a1 = math.asin(w/Rs); inner = [(Rs + dp, 0., fn), (Rs + dp, w - rf, fn), (Rs + dp - rf, w, fn), (*V(Rs, a1), fn)]; arcs_h = {1: (Rs + dp - rf, w - rf)}
    n = len(inner); NI = 150; out = [(*V(Rs, end), fi), (*V(Rh, end), co), (*V(Rh, ah + .015), fi), (*V(Rib, ah), fi), (Rib, 0., .15)]; Ho = inner + out
    if kind in ('plain', 'dog'): Ho = inner + out[:2] + [(Rh, 0., co)]; arcs_h = {0: 'O', 2: 'O'}
    elif kind == 'channel': c1, c2 = math.radians(2.2), math.radians(3.7); Ho = inner + out[:2] + [(*V(Rh, c2 + .008), fi), (*V(Rib, c2), fi), (*V(Rib, c1), fi), (*V(Rh, c1), .1), (Rh, 0., .15)]; arcs_h = {0: 'O', 2: 'O', 4: 'O', 6: 'O'}
    else: arcs_h.update({n - 1: 'O', n + 1: 'O', n + 3: 'O'})
    st = [(rc - rp, 0., fn), (*V(Rs, aj), fn)] if kind == 'key' else [(Rs, 0., fn), (*V(Rs, a1), fn)]; arcs_s = {0: (rc, 0.) if kind == 'key' else 'O', 1: 'O'}; st += [(*V(Rs, end), fi)]; i = 3
    if kind in ('plain', 'channel'): st = [(Rs, 0., fi), (*V(Rs, end), fi)]; arcs_s = {0: 'O'}
    if kind == 'dog': hw, dd, rf = DOG['w']/2, DOG['deep'], .3; st = [(Rs - dd, 0., fn), (Rs - dd, hw - rf, fn), (Rs - dd + rf, hw, fn), (*V(Rs, a1), fn), (*V(Rs, end), fi)]; arcs_s = {1: (Rs - dd + rf, hw - rf), 3: 'O'}
    ks = max(q for q, v in arcs_s.items() if v == 'O'); rt = L.rt; hb = L.bt/2; tc = lambda r: math.asin(hb/r)
    st += [(*V(rt, end), co)]
    for k in range(6, 0, -1):                                          # down the teeth, outer to inner angle
        c = math.radians(10*k); p = math.radians(10*(k - 1)); st += [(*V(rt, c - tc(rt)), co), (*V(Ry, c - tc(Ry)), .25), (*V(Ry, p + tc(Ry)), .25), (*V(rt, p + tc(rt)), co)]; arcs_s[len(st) - 3] = 'O'
    st += [(rt, 0., co)]
    X, T, M = mesh([(1, Ho, arcs_h, {n - 1: NI}), (2, st, arcs_s, {ks: NI})], co, kind); mat = [AL if q == 1 else CF for q in M]; K, B_ = stiff(X, T, mat, False)
    P = interface(X, T, M, lambda x: abs(math.hypot(*x) - Rs) < 1e-4 and math.atan2(x[1], x[0]) > a1 - 1e-6, 1, 2); pairs = []; x = X
    for a, b in P: t = math.atan2(X[a][1], X[a][0]); pairs.append([(2*a, math.cos(t)), (2*a + 1, math.sin(t)), (2*b, -math.cos(t)), (2*b + 1, -math.sin(t))])
    on0 = np.where(abs(X[:, 1]) < 1e-7)[0]; e = np.array([math.sin(end), -math.cos(end)]); on6 = np.where((abs(X@e) < 1e-5) & (X[:, 1] > 1))[0]        # symmetry: no motion across either line; the second by a stiff spring
    kk = 1e9; K = K + sp.csr_matrix((np.r_[[kk*e[0]*e[0]]*len(on6), [kk*e[1]*e[1]]*len(on6), [kk*e[0]*e[1]]*len(on6), [kk*e[0]*e[1]]*len(on6)], (np.r_[2*on6, 2*on6+1, 2*on6, 2*on6+1], np.r_[2*on6, 2*on6+1, 2*on6+1, 2*on6])), shape=K.shape)
    u, lam, act = solve(K, 2*on0 + 1, pairs, .5e-3*100); S = stress(X, T, mat, B_, u); v = vm(S); al, cf = np.unique(T[M == 1]), np.unique(T[M == 2]); far = lambda r: int(np.argmin(np.hypot(*(X - np.array(V(r, math.radians(35)))).T)))
    tips = [2e3*(u[2*q]*math.cos(t) + u[2*q+1]*math.sin(t)) for t in np.radians(np.arange(0, 61, 10)) for q in [int(np.argmin(np.hypot(*(X - np.array(V(L.rt, t))).T)))]]      # diameter change at the seven tooth ends
    return dict(nodes=len(X), tooth_end_diameter_change_um_per_100um=[round(float(q), 2) for q in tips], per_100um=dict(housing_vm_far_MPa=float(v[far((Rs+Rh)/2)]), housing_vm_at_notch_MPa=float(v[al].max()), at=[round(float(q), 2) for q in X[al[np.argmax(v[al])]]], stator_vm_at_notch_MPa=float(v[[q for q in cf if X[q][1] < 1.2 and X[q][0] > Ry]].max()), yoke_vm_far_MPa=float(v[far((Rs+Ry)/2)]), yoke_vm_max_MPa=float(v[cf].max()), contact_share=float(act.mean())))
if len(sys.argv) > 2:
    for k in sys.argv[2:]: q = ring(k); print(k, q['nodes'], q['tooth_end_diameter_change_um_per_100um'], {a: (round(b, 1) if isinstance(b, float) else b) for a, b in q['per_100um'].items()}, flush=True)
    sys.exit()
A = axial(); pv = lambda q: float(np.ptp(q['tooth_end_diameter_change_um_per_100um']))/2; F0 = MF; MC = {}          # the ring models bend a 1.2 mm yoke: they need half the element size, and one mesh between to show that they have settled
MF = .7*F0; MC['0.7'] = {k: pv(ring(k)) for k in ('dog', 'channel')}; MF = .5*F0; B, C_, K1, K2 = ring('dog'), ring('channel'), ring('key'), ring('groove'); MF = F0; MC['0.5'] = dict(dog=pv(B), channel=pv(C_)); a, b, g = A['per_100um'], B['per_100um'], C_['per_100um']
loss = lambda Th, Ts: 1e3*dia*(AL[2]*(Th - 20) - CF[2]*(Ts - 20)); c = DU['cases']; lim = c['squat30']['steady_C']; f = (155 - 25)/(lim['winding'] - 25)
TC = {'cold, -20 C': (-20, -20), 'at rest, 20 C': (20, 20), **{f'{k}, steady': (c[k]['steady_C']['housing'], c[k]['steady_C']['stator']) for k in ('walk', 'squat', 'run')}, 'winding held at 155 C': (25 + f*(lim['housing'] - 25), 25 + f*(lim['stator'] - 25)), 'potting cure at 100 C': (100, 100), 'potting cure at 150 C': (150, 150)}
tab = {}
for n, (Th, Ts) in TC.items():
    r = dict(housing_C=round(Th, 1), stator_C=round(Ts, 1), lost_um=round(loss(Th, Ts), 1))
    for w, x in zip(('loosest', 'tightest'), FIT): d = x - loss(Th, Ts); q = max(d, 0)/100; r[w] = dict(left_um=round(d, 1), pressure_MPa=round(float(q*a['mean_pressure_MPa']), 2), wall_hoop_MPa=round(q*a['housing_hoop_mid_MPa'], 1), wall_peak_at_notch_MPa=round(q*max(b['housing_vm_at_notch_MPa'], g['housing_vm_at_notch_MPa']), 1), yoke_hoop_MPa=round(q*a['yoke_hoop_mid_MPa'], 1), friction_torque_Nm=round(float(MU*q*a['mean_pressure_MPa']*2*PI*Rs**2*L.L/1e3), 1), centre_can_shift_um=round(max(-d, 0)/2, 1))
    tab[n] = r
key = dict(L.stop, force_each_N=L.stop['torque_Nm']*1e3/(Rs - L.stop['deep']/2)/3, if_one_carries_all_bearing_MPa=3*L.stop['bearing_MPa']); mid = sum(FIT)/200
bore = dict(shrinks_on_diameter_um=[a['stator_bore_shrinks_um']*q/100 for q in FIT], taper_on_radius_um=a['bore_taper_um']/2*mid, out_of_round_on_radius_um=dict(channel=pv(C_)*mid, stop_teeth_scaled_by_length=pv(B)*mid*DOG['long']/L.L, rejected_long_pins=pv(K1)*mid, rejected_inside_groove=pv(K2)*mid), note='out of round: highest minus lowest radius; taper: highest minus lowest radius along the length; both at the middle of the fit band')
sep = lambda x, dT=0: 20 + x/(1e3*dia*(AL[2] - CF[2])); seats = {n: round(1e3*q*(AL[2] - 11.5e-6)*(89.3 - 20), 0) for n, q in (('output bearing outer ring, 76 mm', 76), ('carrier bearing outer ring, 27 mm', 27), ('ring 2 pilot', 2*L.Rf))}
o = dict(design=D['version'], mesh_factor=MF, fit_um_on_diameter=FIT, diameter_mm=dia, lost_um_per_100K=1e5*dia*(AL[2] - CF[2]), A=A, B_stop_teeth=B, B_wire_channel=C_, B_rejected_long_pin=K1, B_rejected_inside_groove=K2, bore=bore, out_of_round_per_100um_by_mesh_factor=MC, cases=tab, stop=key, part='stator', E_GPa=200, contact_lost_above_C_uniform=dict(loosest=sep(FIT[0]), tightest=sep(FIT[1])), drop_in=dict(housing_C_for_100um_clearance_at_tightest=20 + (FIT[1] + 100)/(1e3*dia*AL[2])), steel_in_aluminium_seats_open_by_um_at_89C=seats, src='computed, finite elements; material data from memory or search excerpts, friction assumed')
chk = 50e-3/(Rs**2*(1/(CF[0]*(Rs-Ry)) + 1/(AL[0]*(Rh-Rs)))); o['hand_thin_ring_per_100um'] = dict(pressure_MPa=chk, wall_hoop_MPa=chk*Rs/(Rh-Rs))
if MF == 1: json.dump(o, open((os.environ.get('KNEE_OUT') or H) + '/stator_fit_fe.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in o.items() if k != 'cases'}, indent=1)); [print(k, v) for k, v in tab.items()]
