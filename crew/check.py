"""Fit check:  python crew/check.py <name> [--with a,b] [--all]     overlaps of <name> with itself and with every saved neighbour, and its parts that touch nothing.
One placement in every repeated pattern is tested against all it can reach.  A press fit or a thread in its hole shows as a small number; act on anything over 1 mm3, or tell the neighbour."""
import sys, os, json, time, math; os.environ.setdefault('OMP_NUM_THREADS', '1'); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import numpy as np, manifold3d as mf, layout as L
from look import load, frame, subs, LEG
def pieces(n):
    meta, z = load(n); F = frame(n); o = []
    for i, q in enumerate(meta):
        V, MM = z[f'{i}|V'], z[f'{i}|M'].astype('f8'); a, b = V.min(0), V.max(0); C = np.array([(x, y, w) for x in (a[0], b[0]) for y in (a[1], b[1]) for w in (a[2], b[2])], float); box = []; m = lambda V=V, i=i, z=z, box=box: box[0] if box else (box.append(mf.Manifold(mf.Mesh(V, z[f'{i}|T'].astype('u4')))), box[0])[1]
        for k, M in enumerate(MM): R = F@M; W = (C if len(V) > 400 and len(MM) > 3 else V.astype('f8'))@R[:3, :3].T + R[:3, 3]; o.append((n, q['name'], k, m, R, W.min(0), W.max(0), q['mat'], len(MM)))
    return o
def main():
    import slot; slot.hold('look'); a = sys.argv[1:]; me = a[0]; budget = float(os.environ.get('BUDGET', 300)); t0 = time.time(); others = a[a.index('--with') + 1].split(',') if '--with' in a else [n for n in list(L.SUBS) + ['leads_leg', 'leads_bench', 'fixture', 'stand'] if n != me and n not in ('bench',)]
    if me in ('fixture', 'stand', 'leads_bench'): others = [n for n in others if n not in LEG or n in ('fixture', 'stand', 'leads_bench')]
    else: others = [n for n in others if n not in ('fixture', 'stand', 'leads_bench')]
    A = pieces(me); B = A + [p for n in others if os.path.exists(f'{H}/out/{n}.npz') for p in pieces(n)]; lo, hi = np.array([p[5] for p in B]), np.array([p[6] for p in B]); cache = {}; W = lambda i: cache[i] if i in cache else cache.setdefault(i, B[i][3]().transform(B[i][4][:3, :4])); hits, loose, tested, skipped = {}, [], 0, 0; print(f'loaded in {time.time() - t0:.0f} s', flush=True); t0 = time.time()
    sel = []; seen = {}
    for i, p in enumerate(A):
        k = (p[1],); c = seen.get(k, 0); seen[k] = c + 1
        if c == 0 or c == p[8]//2 or (p[8] <= 4): sel.append(i)
    for i in sel:
        if time.time() - t0 > budget: skipped += 1; continue
        J = [j for j in np.where((lo < B[i][6] + .1).all(1) & (hi > B[i][5] - .1).all(1))[0] if j != i]; touch = False
        for j in J:
            deep = min((np.minimum(B[i][6], hi[j]) - np.maximum(B[i][5], lo[j])).min(), 9)
            if deep > .02:
                v = (W(i) ^ W(j)).volume(); tested += 1
                if v > .15:
                    k = tuple(sorted([(B[i][0], B[i][1]), (B[j][0], B[j][1])])); hits[k] = max(hits.get(k, 0), v)
                if v > 1e-6: touch = True
        if not touch:
            for j in J:
                if W(i).min_gap(W(j), .12) < .11: touch = True; break
        if not touch: loose.append(f'{B[i][1]} #{B[i][2]}')
    print(f"{me}: {len(A)} pieces; {len(sel)} tested against {len(B) - len(A)} pieces of {len({p[0] for p in B}) - 1} neighbours, {tested} pairs, {time.time() - t0:.0f} s" + (f', {skipped} NOT tested (time)' if skipped else '') + ('   THIS IS NOT A PASS' if skipped or not tested else ''))
    for k, v in sorted(hits.items(), key=lambda q: -q[1])[:25]: print(f'  overlap {v:9.2f} mm3   {k[0][0]}: {k[0][1]}   x   {k[1][0]}: {k[1][1]}')
    print('  touch nothing (0.1 mm):', ', '.join(loose[:30]) or 'none')
if __name__ == '__main__': main()
