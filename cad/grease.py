"""How much grease: free space round gears and bearings, from the solids, times a fill.   python cad/grease.py  (reads the last build's meshes, scratch/cad_mesh.pkl)
Free space = a turned region minus every part in it. Three kinds of space:
  gears     the tooth zone of each stage, root of the sun to root of the ring, over the face plus the thrust washers
  bearings  between the rings of the three ball bearings (free share of the ring gap assumed) and in the needle cages
  rest      the rest of each gear chamber: carrier windows, ends. No grease is put there; it is the room the grease escapes to
FILL is a choice, not a measurement. Bearings about a third: the usual makers' advice. Gears: see SRC."""
import os, sys, json, math, pickle, numpy as np
import manifold3d as mf
from actuator import Layout, ROOT, HERE
RHO_G = .98e-3                                                                     # g/mm3, Kluebersynth PEG 46-121 (search excerpt)
FILL = dict(gears=(.20, .30, .50), bearings=(.25, .33, .50))                       # low, used, high
SRC = 'free space computed from the solids; fill assumed: bearings about a third of free space (usual makers\u2019 advice), gear tooth zone 30 % (range 20 to 50 %)'
def man(m):
    x, _, t = m
    for w in (5, 4, 3):
        u, i = np.unique(np.round(x, w), axis=0, return_inverse=True); q = i.ravel()[t]; q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]
        try: r = mf.Manifold(mf.Mesh(u.astype('f4'), q.astype('u4')))
        except Exception: continue
        if not r.is_empty(): return r
    return None
def tube(r0, r1, z0, z1): c = mf.Manifold.cylinder(z1 - z0, r1, r1, 256).translate([0, 0, z0]); return c - mf.Manifold.cylinder(z1 - z0 + 2, r0, r0, 256).translate([0, 0, z0 - 1])
def grease(L, M):
    A, C = L.G; P = {k: man(v) for k, v in M.items() if not k.startswith(('coil', 'mag', 'screw', 'stator', 'dowel'))}; lost = [k for k, v in P.items() if v is None]; P = [v for v in P.values() if v is not None]; S = mf.Manifold.batch_boolean(P, mf.OpType.Add); o = {}
    free = lambda reg: (reg - S).volume()
    for i, (q, z0, z1, zz0, zz1, ro, rb) in enumerate(((A, L.g1[0] - L.ax, L.g1[1] + L.ax, L.hub[1], L.bk[0], L.Ro1, L.sbore), (C, L.g2[0] - L.ax, L.g2[1] + L.ax, L.bk[1], L.c2f[0], L.Ro2, L.tube_ro + .01)), 1):
        g = free(tube(q['rfs'], q['rfr'], z0, z1)); o[f'gears{i}'] = g; o[f'rest{i}'] = free(tube(rb, ro, zz0, zz1)) - g
    k = lambda b: .30*math.pi*(b.ro**2 - b.ri**2)*b.w                                # 30 % of the ring volume is free in a thin ball bearing (assumed)
    nd = 0
    for (d, D, w), n in zip(L.K, L.n): nd += n*.45*math.pi/4*(D*D - d*d)*w                # needles fill about 55 % of the cage space (assumed)
    o['bearings'] = k(L.rear) + k(L.front) + k(L.mid_b) + nd; need = lambda i: RHO_G*(FILL['gears'][i]*(o['gears1'] + o['gears2']) + FILL['bearings'][i]*o['bearings']); tot = sum(o.values())
    return dict(free_mm3={k_: round(v, 0) for k_, v in o.items()}, fill_low_used_high=FILL, density_g_cm3=RHO_G*1e3, grams=dict(low=need(0), used=need(1), high=need(2)), stage1_g=RHO_G*FILL['gears'][1]*o['gears1'], stage2_g=RHO_G*FILL['gears'][1]*o['gears2'], bearings_g=RHO_G*FILL['bearings'][1]*o['bearings'], share_of_whole_chamber=need(1)/RHO_G/tot, parts_without_closed_mesh=lost, src=SRC)
if __name__ == '__main__':
    d, ids, M, mj = pickle.load(open(os.environ.get('KNEE_CACHE') or ROOT + '/scratch/cad_mesh.pkl', 'rb')); r = grease(Layout(d), M); r['design'] = d['version']; json.dump(r, open((os.environ.get('KNEE_CAD_OUT') or HERE + '/out') + '/grease.json', 'w'), indent=1); print(json.dumps(r, indent=1, ensure_ascii=False))
