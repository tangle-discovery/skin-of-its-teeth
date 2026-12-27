"""Puts the whole machine together: counts it, saws the cutaway, writes crew/out/cut/<name>.npz (same format + '<i>|C' = 1 on sawn faces) and crew/COUNT.json.   python crew/assemble.py [names]"""
import sys, os, json, time, math; os.environ.setdefault('OMP_NUM_THREADS', '1'); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import numpy as np, manifold3d as mf, layout as L
from look import load, LEG
from kit import sector
names = sys.argv[1:] or [n for n in list(L.SUBS) + ['leads_leg', 'leads_bench', 'fixture', 'stand', 'props'] if n != 'bench']; os.makedirs(H + '/out/cut', exist_ok=True)
wedge = mf.Manifold.extrude(mf.CrossSection([np.array([(0., 0.)] + [(L.CUT['r']*math.cos(math.radians(a)), L.CUT['r']*math.sin(math.radians(a))) for a in np.linspace(L.CUT['a0'], L.CUT['a1'], 40)])]), 80.).translate((0, 0, -12)).as_original(); wid = wedge.original_id(); d0, d1 = (np.array([-math.sin(math.radians(L.CUT['a0'])), math.cos(math.radians(L.CUT['a0']))]), np.array([math.sin(math.radians(L.CUT['a1'])), -math.cos(math.radians(L.CUT['a1']))]))
J = json.load(open(H + '/COUNT.json')) if os.path.exists(H + '/COUNT.json') else {}
for n in names:
    f, g = f'{H}/out/{n}.npz', f'{H}/out/cut/{n}.npz'
    if not os.path.exists(f): continue
    meta, z = load(n); J[n] = dict(pieces=sum(q['n'] for q in meta), kinds=len(meta), triangles=int(sum(len(z[f'{i}|T']) for i in range(len(meta)))))
    if os.path.exists(f'{H}/out/{n}_cut.npz'): f = f'{H}/out/{n}_cut.npz'; meta, z = load(n + '_cut')      # a version turned for the saw (stator: 3 degrees, so that both planes pass through a tooth and show round wire ends); a view, not the assembled angle
    if n in LEG or (os.path.exists(g) and os.path.getmtime(g) > os.path.getmtime(f)): continue
    o, me, k, t0 = {}, [], 0, time.time()
    def put(q, V, T, M, C): 
        global k; o.update({f'{k}|V': V.astype('f4'), f'{k}|T': T.astype('i4'), f'{k}|M': np.asarray(M, 'f4'), f'{k}|C': C.astype('u1')}); me.append({**q, 'n': len(M)}); k += 1
    for i, q in enumerate(meta):
        V, T, M = z[f'{i}|V'], z[f'{i}|T'], z[f'{i}|M'].astype('f8'); keep = []; m = None
        for R in M:
            if not q['saw']: keep.append(R); continue
            W = V.astype('f8')@R[:3, :3].T + R[:3, 3]; r = np.hypot(W[:, 0], W[:, 1]).min(); outside = (W[:, :2]@d0 < 0).all() or (W[:, :2]@d1 < 0).all()
            if outside: keep.append(R); continue
            m = m or mf.Manifold(mf.Mesh(V, T.astype('u4'))); c = m.transform(R[:3, :4]) - wedge
            if c.is_empty() or c.volume() < 1e-7: continue
            w = c.to_mesh(); idx = np.repeat(np.asarray(w.run_original_id), np.diff(np.asarray(w.run_index)//3)); put({**q, 'sawn': True}, np.asarray(w.vert_properties)[:, :3], np.asarray(w.tri_verts), [np.eye(4)], idx == wid)
        if keep: put(q, V, T, keep, np.zeros(len(T)))
    o['meta'] = np.array(json.dumps(me)); np.savez(g + '.tmp.npz', **o); os.replace(g + '.tmp.npz', g); print(f'{n}: sawn, {len(me)} solids, {sum(int(o[f"{i}|C"].sum()) for i in range(k))} cut triangles, {time.time() - t0:.1f} s')
J['TOTAL'] = dict(pieces=sum(v['pieces'] for n, v in J.items() if n not in ('TOTAL', 'leads_bench', 'fixture', 'stand', 'props')), kinds=sum(v['kinds'] for n, v in J.items() if n not in ('TOTAL', 'leads_bench', 'fixture', 'stand', 'props')), actuator=sum(v['pieces'] for n, v in J.items() if n not in LEG + ['TOTAL'])); json.dump(J, open(H + '/COUNT.json', 'w'), indent=1); print(json.dumps(J['TOTAL']))
