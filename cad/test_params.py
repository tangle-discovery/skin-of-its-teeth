"""Does the CAD rebuild when the main dimensions move?   python cad/test_params.py [first last]
Moves one dimension at a time by +-10 % from design.json, builds every solid, and requires: no exception, every solid valid with positive volume.
A design that no longer fits its envelope is allowed, but it must say so in Layout.problems().  Results: cad/test_params.json"""
import sys, os, json, copy, time
from actuator import *
D0 = json.load(open(os.environ.get('KNEE_DESIGN') or os.path.join(ROOT, 'design.json')))
def motor_radii(d, k):
    for q in ('Rsi', 'Rso', 'g', 'hm', 'hry', 'bt', 'hsy', 'bo', 'ht', 'ht2'): d['motor']['g'][q] *= k
def stage(i, key, k):
    def f(d):
        t = d['gear']['stages'][i]; t[key] *= k
        if key == 'm_mm' and t.get('a_mm'): t['a_mm'] *= k
        d['gear'].pop('pareto_row', None)
    return f
def g(key, k): return lambda d: d['motor']['g'].__setitem__(key, d['motor']['g'][key]*k)
CASES = [('as designed', lambda d: None)] + [(f'{n} x{k}', f(k)) for k in (.9, 1.1) for n, f in (
    ('stack length', lambda k: lambda d: d['motor'].__setitem__('L', d['motor']['L']*k)), ('all motor radial dimensions', lambda k: lambda d: motor_radii(d, k)), ('magnet thickness', lambda k: g('hm', k)), ('tooth width', lambda k: g('bt', k)),
    ('stage 1 module', lambda k: stage(0, 'm_mm', k)), ('stage 2 module', lambda k: stage(1, 'm_mm', k)), ('stage 1 face', lambda k: stage(0, 'b_mm', k)), ('stage 2 face', lambda k: stage(1, 'b_mm', k)))]
if __name__ == '__main__':
    a, b = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(CASES)); f = os.path.join(HERE, 'test_params.json'); bad = 0
    for i in range(a, min(b, len(CASES))):
        n, fn = CASES[i]; d = copy.deepcopy(D0); fn(d); t = time.time()
        try:
            L = Layout(d); P = build(L); m = masses(L, P); inv = [p.id for p in P for s in p.S if not s.is_valid or s.volume <= 0]; r = dict(ok=not inv, invalid=sorted(set(inv)), mass_g=round(m['total_g'], 1), length_mm=round(L.len, 2), diameter_mm=round(2*L.OD, 2), problems=L.problems())
        except (Exception, SystemExit) as e: import traceback; r = dict(ok=False, error=repr(e), where=traceback.format_exc().splitlines()[-3].strip()[:160])
        J = json.load(open(f)) if os.path.exists(f) else {}; J = J if J.get('design') == D0.get('version') else dict(design=D0.get('version'), cases={}); J['cases'][n] = r; json.dump(J, open(f, 'w'), indent=1); bad += not r['ok']; print(f'{time.time() - t:5.0f} s', n, r, flush=True)
    sys.exit(bad)
