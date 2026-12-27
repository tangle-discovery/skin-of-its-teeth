"""Quick look, no Blender:  python crew/look.py <name> [name ...] [--az 30] [--el 25] [--zoom 1] [--at x,y,z] [--cut] [--size 1000] [--hide word,word] [--only word,word] [--up z|y] [--out file]
Flat light, true occlusion, thin outlines.  --cut opens the saw sector of the layout (sawn insides show pale red).  --explode moves every subsystem by its off.  Names may be 'actuator' (all inside the housing), 'leg', 'all'."""
import sys, os, json, math, time, argparse, numpy as np; os.environ.setdefault('NUMBA_NUM_THREADS', '1'); os.nice(max(0, 8 - os.nice(0))); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import layout as L
from numba import njit
COL = dict(al_black=(.20, .21, .23), al_machined=(.80, .81, .83), al_clear=(.72, .74, .77), al_cast=(.58, .59, .60), al_grey=(.40, .42, .45), ti=(.62, .58, .53), steel_ground=(.70, .72, .75), steel_plain=(.62, .64, .67), steel_black=(.13, .13, .14), stainless=(.75, .76, .78), bearing_steel=(.82, .84, .87), spring_steel=(.40, .45, .52), brass=(.80, .66, .32), bronze=(.66, .46, .26), copper_enamel=(.62, .24, .10), copper_bare=(.85, .50, .32), tinned=(.78, .79, .80), gold=(.90, .72, .25), solder=(.66, .68, .70), magnet=(.70, .70, .72), epoxy=(.45, .42, .35), varnish=(.70, .42, .12), lamination=(.50, .51, .54), nomex=(.88, .82, .66), fr4=(.75, .72, .45), pcb=(.05, .32, .16), pcb_black=(.08, .09, .10), chip=(.10, .10, .11), ceramic=(.76, .62, .46), silk=(.95, .95, .95), led=(.9, .3, .2), plastic_black=(.12, .12, .13), plastic_white=(.92, .91, .87), peek=(.70, .60, .44), ptfe=(.96, .96, .97), rubber=(.09, .09, .09), fkm=(.33, .20, .13), grease=(.85, .62, .15), carbon=(.14, .15, .17), carbon_edge=(.2, .2, .22), braid=(.16, .16, .18), wire_red=(.80, .08, .06), wire_black=(.10, .10, .11), wire_blue=(.08, .22, .70), wire_yellow=(.95, .78, .10), wire_white=(.93, .93, .92), wire_orange=(.95, .45, .08), heatshrink=(.08, .08, .09), lace=(.90, .85, .68), tie=(.10, .10, .11), label=(.88, .88, .86), paint_mark=(.98, .85, .10), threadlock=(.10, .25, .75), kapton=(.80, .48, .10), thermal_pad=(.72, .60, .62), glass=(.75, .85, .88), sole=(.16, .15, .15), foam=(.35, .36, .38))
@njit(cache=True, fastmath=True)
def draw(P, W, T, k, saw, c0, c1, half, Z, I, N, S):
    h, w = Z.shape
    for q in range(len(T)):
        a, b, c = T[q]; x0, y0, z0 = P[a]; x1, y1, z1 = P[b]; x2, y2, z2 = P[c]; d = (x1 - x0)*(y2 - y0) - (x2 - x0)*(y1 - y0)
        if d == 0: continue
        if d > 0 and not saw: continue                                                    # image y points down: d < 0 is a front face
        xa = max(int(math.ceil(min(x0, x1, x2) - .5)), 0); xb = min(int(max(x0, x1, x2) - .5) + 1, w); ya = max(int(math.ceil(min(y0, y1, y2) - .5)), 0); yb = min(int(max(y0, y1, y2) - .5) + 1, h)
        if xa >= xb or ya >= yb: continue
        e1 = W[b] - W[a]; e2 = W[c] - W[a]; nx = e1[1]*e2[2] - e1[2]*e2[1]; ny = e1[2]*e2[0] - e1[0]*e2[2]; nz = e1[0]*e2[1] - e1[1]*e2[0]; l = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-20
        for j in range(ya, yb):
            for i in range(xa, xb):
                px, py = i + .5, j + .5; u = ((px - x0)*(y2 - y0) - (x2 - x0)*(py - y0))/d; v = ((x1 - x0)*(py - y0) - (px - x0)*(y1 - y0))/d
                if u < 0 or v < 0 or u + v > 1: continue
                z = z0 + u*(z1 - z0) + v*(z2 - z0)
                if z <= Z[j, i]: continue
                if saw:
                    wx = W[a, 0] + u*e1[0] + v*e2[0]; wy = W[a, 1] + u*e1[1] + v*e2[1]
                    if wx*c0[0] + wy*c0[1] > 0 and wx*c1[0] + wy*c1[1] > 0 and wx*wx + wy*wy < 3600.: continue
                Z[j, i] = z; I[j, i] = k; S[j, i] = d > 0; N[j, i, 0] = nx/l; N[j, i, 1] = ny/l; N[j, i, 2] = nz/l
LEG = [n for n, s in L.SUBS.items() if s['frame'] != 'actuator'] + ['harness', 'leads_leg', 'leads_bench', 'fixture', 'stand', 'props']
def subs(names):
    A = [n for n, s in L.SUBS.items() if s['frame'] == 'actuator' and n not in ('harness', 'bench')]; G = dict(actuator=A, leg=[n for n in L.SUBS if n not in ('bench',)] + ['leads_leg'], all=[n for n in L.SUBS if n != 'bench'] + ['leads_leg'], bench=['fixture', 'stand', 'leads_bench']); return [m for n in names for m in G.get(n, [n])]
def load(n): z = np.load(f'{H}/out/{n}.npz'); return json.loads(str(z['meta'])), z
def frame(n): return L.FRAME[L.SUBS[n]['frame']] if n in L.SUBS else np.eye(4)
def main():
    p = argparse.ArgumentParser(); p.add_argument('names', nargs='+'); p.add_argument('--az', type=float, default=-60.); p.add_argument('--el', type=float, default=25.); p.add_argument('--zoom', type=float, default=1.); p.add_argument('--at'); p.add_argument('--cut', action='store_true'); p.add_argument('--explode', action='store_true'); p.add_argument('--size', type=int, default=1000); p.add_argument('--hide', default=''); p.add_argument('--only', default=''); p.add_argument('--up', default='z'); p.add_argument('--out'); a = p.parse_args(); t0 = time.time()
    import slot; slot.hold('look'); t0 = time.time()
    P, info = [], []; hide, only = [q for q in a.hide.split(',') if q], [q for q in a.only.split(',') if q]
    for n in subs(a.names):
        if not os.path.exists(f'{H}/out/{n}.npz'): print('not saved yet:', n); continue
        meta, z = load(n); F = frame(n).copy(); s = L.SUBS.get(n)
        if a.explode and s: F[:3, 3] += s['off']
        for i, q in enumerate(meta):
            if any(h in q['name'] for h in hide) or (only and not any(h in q['name'] for h in only)): continue
            V, T = z[f'{i}|V'].astype('f8'), z[f'{i}|T'].astype('i8')
            for M in z[f'{i}|M']: R = F@M; P.append((V@R[:3, :3].T + R[:3, 3], T, len(info), a.cut and q['saw'] and n not in LEG))
            info.append((n, q['name'], q['mat'], q['n']))
    if not P: raise SystemExit('nothing to show')
    az, el = math.radians(a.az), math.radians(a.el); up = np.array([0, 0, 1.] if a.up == 'z' else [0, 1., 0]); e1, e2 = (np.array([1., 0, 0]), np.array([0, 1., 0])) if a.up == 'z' else (np.array([0, 0, 1.]), np.array([1., 0, 0])); f = math.cos(el)*(math.cos(az)*e1 + math.sin(az)*e2) + math.sin(el)*up; r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r); B = np.array([r, -u, f])
    lo = np.min([(q[0]@B.T).min(0) for q in P], 0); hi = np.max([(q[0]@B.T).max(0) for q in P], 0); mid = (lo + hi)/2 if not a.at else B@np.array([float(x) for x in a.at.split(',')]); S = 2*a.size; w, h = S, int(S*.75); k = min(w/(hi[0] - lo[0]), h/(hi[1] - lo[1]))*.94*a.zoom
    Z = np.full((h, w), -1e30); I = np.full((h, w), -1, 'i4'); N = np.zeros((h, w, 3)); C = np.zeros((h, w), 'u1'); c0 = np.array([-math.sin(math.radians(L.CUT['a0'])), math.cos(math.radians(L.CUT['a0']))]); c1 = np.array([math.sin(math.radians(L.CUT['a1'])), -math.cos(math.radians(L.CUT['a1']))])
    for W, T, i, saw in P: X = W@B.T; X[:, :2] = (X[:, :2] - mid[:2])*k + (w/2, h/2); draw(X, W, T, i, saw, c0, c1, True, Z, I, N, C)
    col = np.array([COL.get(q[2], (1, 0, 1)) for q in info] + [(1, 1, 1)]); base = col[I]; l1 = f*.5 + u*.7 - r*.5; l1 /= np.linalg.norm(l1); l2 = f*.4 + r*.9 + u*.1; l2 /= np.linalg.norm(l2); n1, n2 = N@l1, N@l2; hv = l1 + f; hv /= np.linalg.norm(hv); sp = np.clip(N@hv, 0, 1)**40
    im = base*(.30 + .72*np.clip(n1, 0, 1) + .25*np.clip(n2, 0, 1))[..., None] + .22*sp[..., None]; im[C > 0] = (.90, .52, .47); im[I < 0] = (.93, .94, .95)
    zz = np.where(I < 0, -1e4, Z); ed = np.zeros((h, w)); g = 5./k + .12
    for s in ((0, 1), (1, 0)): d = np.abs(zz - np.roll(zz, s, (0, 1))) > g; ed += d
    im[(ed > 0) & (I >= 0)] *= .45; im = np.clip(im, 0, 1)**(1/1.25); im = im.reshape(h//2, 2, w//2, 2, 3).mean((1, 3)); from PIL import Image; o = a.out or f"{H}/view/{a.names[0]}.png"; Image.fromarray((im*255).astype('u1')).save(o)
    print(f"{o}  {sum(q[3] for q in info)} pieces, {len(info)} kinds, {sum(len(q[1]) for q in P)} triangles drawn, {k/2:.1f} px/mm, box {np.round(np.min([q[0].min(0) for q in P], 0), 2)} .. {np.round(np.max([q[0].max(0) for q in P], 0), 2)}, {time.time() - t0:.1f} s")
if __name__ == '__main__': main()
