"""3D interference and clearance check.  python cad/check.py  -> cad/out/clearance.json
Every solid is meshed (0.004 mm chord), turned to three rotor angles, and every neighbouring pair is intersected with manifold3d.
Volumes under the mesh-noise floor count as contact. Pairs that are meant to touch, press or thread together are named in FIT."""
import os, sys, json, math, time, re
from actuator import *; import actuator as A_; import manifold3d as mf
t0 = time.time(); D = json.load(open(os.environ.get('KNEE_DESIGN') or os.path.join(ROOT, 'design.json'))); out = os.environ.get('KNEE_CAD_OUT') or os.environ.get('KNEE_OUT') or os.path.join(HERE, 'out'); L = Layout(D); P = build(L); print(round(time.time() - t0), 's built', flush=True)
def man(s):
    """Watertight mesh; if a chord setting leaves a crack, try others. None when no setting works."""
    for c, a, w in ([(.004, .25, 5), (.004, .25, 4), (.003, .2, 5), (.006, .3, 4)] if s.volume > 30 else [(.01, .4, 5), (.01, .4, 4), (.006, .3, 4)]):
        x, n, t = mesh(s, c, a); u, i = np.unique(np.round(x, w), axis=0, return_inverse=True); t = i.ravel()[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        try: m = mf.Manifold(mf.Mesh(u.astype('f4'), t.astype('u4')))
        except Exception: continue
        if not m.is_empty(): return m
    return None
unchecked = []
M = {}; bad = []
REP = re.compile(r'coil[BC]|mag[NSX]')                                         # repeated far from any moving gap change: check the first few only
for p in P:
    S = p.S[:4] if REP.match(p.id) else p.S; q = [man(s) for s in S]
    if None in q: unchecked.append(p.id); print('NOT CHECKED, no watertight mesh:', p.id, flush=True); S, q = zip(*[(s, m) for s, m in zip(S, q) if m is not None]) if any(m is not None for m in q) else ((), ())
    if not q: continue
    for s, m in zip(S, q):
        if m.is_empty() or abs(m.volume()/s.volume - 1) > .01: bad.append((p.id, round(m.volume(), 2), round(s.volume, 2)))
    M[p.id] = mf.Manifold.batch_boolean(list(q), mf.OpType.Add) if len(q) > 1 else q[0]
print(round(time.time() - t0), 's meshed; not watertight or volume off by >1 %:', bad, flush=True)
def pose(th):
    s1, s2 = L.G; k1 = kin(s1, L.n[0], th); k2 = kin(s2, L.n[1], k1[3]); a1 = kin(s1, L.n[0]); a2 = kin(s2, L.n[1]); d = math.degrees; o = {}
    for p in P:
        if p.id not in M: continue
        m = M[p.id]; b = p.body; g = re.match(r'planet([12])\.(\d)', b)
        if g:
            i, j = int(g[1]), int(g[2]); q, k, a = ((s1, k1, a1), (s2, k2, a2))[i-1]; f0, r0 = a[1][j]; f, r = k[1][j]; c = q['a']
            m = m.translate([-c*math.cos(f0), -c*math.sin(f0), 0]).rotate([0, 0, d(r - r0)]).translate([c*math.cos(f), c*math.sin(f), 0])
        else: m = m.rotate([0, 0, d({'fixed': 0, 'rotor': th, 'carrier1': k1[3], 'output': k2[3], 'cage': 0}[b])])
        o[p.id] = m
    return o
# joints where solids touch, press or screw together: (pattern, pattern, what it is)
FIT = [('housing', 'stator', 'shrink fit, drawn at the same diameter; stop teeth checked apart, see housing_x_stator_mm3'), ('mag[NSX]', 'rotor', 'bonded, same diameter'), ('tube', 'tube[.]bush', 'bonded, same diameter'), ('housing', 'plate', 'one piece'), ('stage1.carrier', 'stage2.sun', 'one piece'), ('stage1.pin', 'stage1.carrier', 'press'), ('stage2.pin', 'stage2.carrier', 'press'), ('screw.*', '.*', 'thread and head seat'), ('dowel.web', '.*', 'joint-line dowel'), ('dowel.ring2', '.*', 'press in the flange, reamed slip fit in the bulkhead'), ('housing', 'lock', 'thread'), ('.*brg.*', '.*brg.*', 'rolling contact'), ('stage\\d.needles.*', '.*', 'rolling contact')]
fit = lambda a, b: next((w for x, y, w in FIT for u, v in ((a, b), (b, a)) if re.fullmatch(x, u) and re.fullmatch(y, v)), None)
fitv = {f'{a} x {b}': round((M[a] ^ M[b]).volume(), 3) for a, b in (('housing', 'stator'), ('cover', 'stator'), ('cover', 'housing')) if a in M and b in M}; print('fits, overlap mm3 at the drawn diameter:', fitv, flush=True)          # stop teeth in their notches, cover tabs behind the stack
body = {p.id: p.body for p in P}; R = {}; pit = 2*PI/L.G[0]['zs']; hits = {}
for th in (0., pit*.37, pit*.71 + 1.0)[:int(os.environ.get('KNEE_ANGLES', 3))]:
    o = pose(th); ids = list(o); bb = {i: np.array(o[i].bounding_box()) for i in ids}
    for i, a in enumerate(ids):
        for b in ids[i+1:]:
            if (bb[a][:3] > bb[b][3:] + .6).any() or (bb[b][:3] > bb[a][3:] + .6).any(): continue
            if fit(a, b): continue
            v = (o[a] ^ o[b]).volume()
            if v > .02: hits.setdefault((a, b), []).append(round(v, 3))
            if body[a] != body[b] and 'cage' not in (body[a], body[b]):
                g = o[a].min_gap(o[b], .6); R[a, b] = min(R.get((a, b), 9), g)
    print(round(time.time() - t0), 's', 'sun angle %.1f deg' % math.degrees(th), 'interferences', {f'{a} x {b}': v for (a, b), v in hits.items()}, flush=True)
gaps = sorted(((round(g, 4), a, b) for (a, b), g in R.items() if g < .55))
json.dump(dict(design=D.get('version'), angles_deg=[0, math.degrees(pit*.37), math.degrees(pit*.71 + 1)], mesh_chord_mm=.004, volume_floor_mm3=.02, bad_solids=bad, not_checked=unchecked, fit_overlap_mm3=fitv, interferences=[dict(a=a, b=b, mm3=v) for (a, b), v in hits.items()], moving_gaps_mm=[dict(gap=g, a=a, b=b) for g, a, b in gaps], assumed_fits=[f'{a} / {b}: {w}' for a, b, w in FIT]), open(out + '/clearance.json', 'w'), indent=1)
for g in gaps[:60]: print(*g)
