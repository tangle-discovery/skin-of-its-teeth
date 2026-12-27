"""Sudden three-phase short at 100 C on the machine in design.json, 2D FEniCSx (uses check_fenics.py). Writes check_design_short.json.
Run: python check_short.py
Steady short current = d flux / inductance. The 2D value (508 A-t, check_design.json) has no end turns, so it is divided by the ratio of true
to 2D inductance seen on 21 bought motors (validation/errors.json, LK): 1.26 smallest, 1.85 median. First swing = twice the steady current on -d
(assumed: upper limit without damping, not a transient solve)."""
from check_fenics import *
D = json.load(open(os.path.join(HERE, '..', '..', 'design.json'))); m = D['motor']; g = m['g']; CD = json.load(open(os.path.join(HERE, 'check_design.json'))); C = CD['runs']['100']
assert m['mg'] == 'N48UH' and g == CD['geometry'], 'design.json has moved on: rerun check_fenics.py design first'
Br = 1.39*(1-.0011*80); knee = Br-1.05*MU0*.95*1990e3*(1-.0055*80); n0 = C['steady_short']['NI_short_peak']; NIp = CD['NI_peak']
o = dict(kind='computed', version=D['version'], Br_100C=Br, knee_T=knee, NI_steady_short_2D=n0, NI_peak=NIp, note=__doc__, cases={}); fn = os.path.join(HERE, 'check_design_short.json'); K = {}
def along(S): return S.Bv[:, :, 0]*S.Mx.x.array[:, None]+S.Bv[:, :, 1]*S.My.x.array[:, None]
def frame(S):   # element centres in the rotor frame
    x = S.msh.geometry.x[S.msh.geometry.dofmaps[0]].mean(1); c, s = math.cos(S.theta), math.sin(S.theta); return np.stack([c*x[:, 0]+s*x[:, 1], -s*x[:, 0]+c*x[:, 1]], 1)
SS = [Solver(g, th/g['p'], Br=Br, kfr=1., stat=m['stat'], rot=m['rot'], h=1.15, tol=1e-6, Bknee=knee) for th in (0., np.pi/6)]
for f in (1.26, 1.85):
    for mult, nm in ((1, 'steady'), (2, 'first_swing')):
        R = []
        for i, S in enumerate(SS):
            r = S.solve(-mult*n0/f*np.cos(S.ax-g['p']*S.theta)); R.append(r)
            if mult == 2: a = along(S); K[f, i] = S.ism & (a.min(1) < knee)
        q = o['cases'][f'factor_{f}_{nm}'] = dict(NI_d=-mult*n0/f, p01_T=min(float(r['Bmag_p01_points']) for r in R), side_share_below_knee=max(r['below_knee_side'] for r in R), main_share_below_knee=max(r['below_knee_main'] for r in R), worst_residual=max(float(r['conv']) for r in R))
        print(f, nm, q, flush=True); json.dump(o, open(fn, 'w'), indent=1)
before = []; keep = [(S.Mx.x.array.copy(), S.My.x.array.copy(), frame(S)) for S in SS]
for S in SS: r = S.solve(S.iq(NIp)); before.append((r['T'], 1.5*g['p']*NIp*dq(r['lam'], S.ax, g['p']*S.theta)[0]))
for f in (1.26, 1.85):
    after = []; sh = []
    for i, S in enumerate(SS):    # elements hit at either rotor position, zero magnetisation: harsher than a real partial loss
        j = 1-i; hit = K[f, i].copy(); mi = np.where(S.ism)[0]; mj = np.where(SS[j].ism)[0]; X = keep[j][2][mj]
        for a in np.array_split(mi, 40): hit[a] |= K[f, j][mj[((keep[i][2][a][:, None]-X[None])**2).sum(2).argmin(1)]]
        S.Mx.x.array[:] = np.where(hit, 0, keep[i][0]); S.My.x.array[:] = np.where(hit, 0, keep[i][1]); sh.append(S.area[hit].sum()/S.area[S.ism].sum())
        r = S.solve(S.iq(NIp)); after.append((r['T'], 1.5*g['p']*NIp*dq(r['lam'], S.ax, g['p']*S.theta)[0]))
    b, a = np.mean(before, 0), np.mean(after, 0); o['cases'][f'factor_{f}_first_swing']['torque_loss_at_peak'] = q = dict(magnet_share_zeroed=float(np.mean(sh)), loss_percent_stress=float(100*(1-a[0]/b[0])), loss_percent_lambda_i=float(100*(1-a[1]/b[1])), before=np.array(before).tolist(), after=np.array(after).tolist())
    print(f, q, flush=True); json.dump(o, open(fn, 'w'), indent=1)
