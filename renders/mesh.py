"""Fine meshes of every solid for the render.   python renders/mesh.py        -> scratch/render/closed.npz, open.npz   (mm, z = 0 rear face, output at +z)
Same solids as the STEP files (cad/actuator.py, design.json), only finer.  open: the rear cover, the sensor board and the rotor's web are lifted off, and a wedge is sawn out of the fixed parts, the motor and the outer bearing ring.
Gears, carriers, pins, rollers and balls stay whole, as in a museum's cutaway.  Triangles that lie on the saw cut carry flag 1."""
import json, math, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); sys.path[:0] = [R + '/cad', R + '/analysis/em']; O = R + '/scratch/render'; os.makedirs(O, exist_ok=True)
import numpy as np, actuator as A
from build123d import Solid, Wire, Vector, Face
from OCP.BRepMesh import BRepMesh_IncrementalMesh; from OCP.BRep import BRep_Tool; from OCP.TopLoc import TopLoc_Location; from OCP.TopAbs import TopAbs_REVERSED; from OCP.BRepTools import BRepTools
MID, HALF = math.radians(108), math.radians(52)                                                       # middle and half width of the wedge
LIFT = ('cover', 'encoder', 'screw.cover', 'screw.pcb', 'shaft', 'ring.rotor', 'dowel.web', 'rbrg.', 'tube', 'wave')                                 # lifted off the open one
SAW = ('housing', 'plate', 'stator', 'coil', 'rotor', 'mag', 'stage1.ring', 'stage2.ring', 'cbrg.out', 'obrg.out', 'lock', 'screw.ring', 'dowel.ring2', 'gauge')
P1, P2 = [np.array([-math.sin(a), math.cos(a), 0]) for a in (MID - HALF, MID + HALF)]                 # normals of the two saw planes
def mesh(s, tol=.02, ang=.16):
    BRepTools.Clean_s(s.wrapped); BRepMesh_IncrementalMesh(s.wrapped, tol, False, ang, False); X, N, T, C = [], [], [], []; k = 0
    for f in s.faces():
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None: continue
        tr = loc.Transformation(); G = np.array([[tr.Value(i, j) for j in (1, 2, 3, 4)] for i in (1, 2, 3)]); x = np.array([(p.X(), p.Y(), p.Z()) for p in map(t.Node, range(1, t.NbNodes() + 1))])@G[:, :3].T + G[:, 3]; q = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        if f.wrapped.Orientation() == TopAbs_REVERSED: q = q[:, ::-1]
        fn = np.cross(x[q[:, 1]] - x[q[:, 0]], x[q[:, 2]] - x[q[:, 0]]); n = np.zeros_like(x)
        for c in range(3): np.add.at(n, q[:, c], fn)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-30; X.append(x); N.append(n); T.append(q + k); C.append(np.full(len(q), any(np.abs(x@p).max() < 2e-3 for p in (P1, P2)), 'u1')); k += len(x)
    return np.vstack(X), np.vstack(N), np.vstack(T), np.concatenate(C)
def inside(x):
    a = (np.arctan2(x[:, 1], x[:, 0]) - MID + math.pi) % (2*math.pi) - math.pi; return np.abs(a) < HALF
def save(name, D): np.savez(f'{O}/{name}.npz', **{f'{i}|{k}': v for i, d in D.items() for k, v in zip('VNTC', d)}); print(name, len(D), 'parts', sum(len(d[2]) for d in D.values()), 'triangles', flush=True)
def many(f, L, n=7):
    """f on every item of L in n forked processes, biggest first; the solids live in the parent's memory"""
    from multiprocessing import get_context
    global F_; F_ = (f, L)
    with get_context('fork').Pool(n, maxtasksperchild=8) as p: r = dict(p.imap_unordered(call, range(len(L)), chunksize=1))
    return [r[i] for i in range(len(L))]
def call(i): return i, F_[0](F_[1][i])
def join(L):
    k = 0; o = []
    for x, n, t, c in L: o.append((x, n, t + k, c)); k += len(x)
    return tuple(np.concatenate([q[i] for q in o]) for i in range(4)) if o else None
if __name__ == '__main__':
    t0 = time.time(); tick = lambda s: print(f'{time.time() - t0:6.1f} s  {s}', flush=True); d = json.load(open(R + '/design.json')); L = A.Layout(d); P = A.build(L); tick(f'{len(P)} parts, length {L.len}')
    J = [(p.id, s) for p in P for s in p.S]; Q = many(lambda j: mesh(j[1]), J); full = {p.id: [m for (i, _), m in zip(J, Q) if i == p.id] for p in P}; save('closed', {i: join(m) for i, m in full.items()}); tick('closed')
    r = 90; w = Solid.extrude(Face(Wire.make_polygon([Vector(0, 0, -5)] + [Vector(r*math.cos(MID + f*HALF), r*math.sin(MID + f*HALF), -5) for f in (-1, -.5, 0, .5, 1)], close=True)), Vector(0, 0, 80)); D = {}; todo = []
    for p in P:
        if p.id.startswith(LIFT) and not p.id.startswith('rbrg2'): continue
        D[p.id] = []
        for s, m in zip(p.S, full[p.id]):
            i = inside(m[0])
            if not p.id.startswith(SAW) or not i.any(): D[p.id].append(m)
            elif i.all() or p.id.startswith(('screw', 'dowel')): pass                                  # a screw or dowel that touches the wedge is taken out whole
            else: todo.append((p.id, s))
    tick(f'{len(todo)} solids to saw')
    def saw(j):
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut; from build123d import Compound                       # the plain constructor uses no threads: threads do not survive a fork
        try: return [mesh(q) for q in Compound(BRepAlgoAPI_Cut(j[1].wrapped, w.wrapped).Shape()).solids()]
        except Exception as e: print('not cut:', j[0], e, flush=True); return [mesh(j[1])]
    for (i, _), ms in zip(todo, many(saw, todo)): D[i] += ms; print('sawn', i, len(ms), flush=True)
    save('open', {i: join(m) for i, m in D.items() if m}); json.dump(dict(length_mm=L.len, ids=sorted(full)), open(O + '/ids.json', 'w')); tick('done')
