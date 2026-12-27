"""Does the CAD kernel accept the files we publish?  Reads every STEP back in, as another program would, and runs its own validity test.   -> validity.json     python cad/validity.py [files...]
Every part file and the whole assembly.  A solid that fails can still mesh and weigh correctly, but another CAD or CAM program may refuse or repair it."""
import sys, os, json, glob; H = os.path.dirname(os.path.abspath(__file__)); O = os.environ.get('KNEE_CAD_OUT') or H + '/out'
from build123d import import_step
from OCP.BRepCheck import BRepCheck_Analyzer
def test(f):
    r = []
    for s in import_step(f).solids():
        A = BRepCheck_Analyzer(s.wrapped); ok = A.IsValid(); r.append(dict(valid=ok, volume_mm3=round(s.volume, 3)))
        if not ok: r[-1]['bad_faces_at'] = [[round(v, 2) for v in (c.X, c.Y, c.Z)] for q in s.faces() if not A.IsValid(q.wrapped) for c in (q.center(),)]
    return dict(solids=len(r), valid=bool(r) and all(q['valid'] for q in r), failing=[q for q in r if not q['valid']], volume_mm3=round(sum(q['volume_mm3'] for q in r), 2))
if __name__ == '__main__':
    F = sys.argv[1:] or sorted(glob.glob(O + '/parts/*.step')) + [O + '/actuator.step']; p = (H if O == H + '/out' else O) + '/validity.json'; J = json.load(open(p)) if sys.argv[1:] and os.path.exists(p) else dict(files={})
    J['design'] = json.load(open(O + '/masses.json'))['design']; J['test'] = 'OpenCASCADE BRepCheck on each STEP file after reading it back in'
    for f in F:
        n = os.path.relpath(f, O); J['files'][n] = q = test(f); print(n, 'ok' if q['valid'] else 'FAILS', q['solids'], q['failing'] or '', flush=True)
        J['all_valid'] = all(v['valid'] for v in J['files'].values()); json.dump(J, open(p, 'w'), indent=1)
    sys.exit(not J['all_valid'])
