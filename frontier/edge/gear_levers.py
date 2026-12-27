"""Size the two-stage gear sets again with tooth steel that carries x times the stress: fatigue, peak and shock, root and flank. usage: gear_levers.py X -> gear_X/pareto.csv
First version only divided the fatigue and peak safety targets and changed no mass at all: the one-off shock sets the face widths, and it has its own strengths. Kept as a warning."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); X=float(sys.argv[1]); G=os.path.abspath(H+'/../../analysis/gear'); W=f'{H}/gear_{X:g}'; os.makedirs(W,exist_ok=True)
s=open(G+'/gears.py').read(); i=s.index('def b_mesh('); j=s.index('FCX =',i); b=s[i:j]
for a,n in(('(1500., 1000., 1.6, 2.5)',f'({1500*X}, {1000*X}, 1.6, 2.5)'),('(1250., 840., 1.3, 1.6)',f'({1250*X}, {840*X}, 1.3, 1.6)'),('p1 = 1500*',f'p1 = {1500*X}*'),('min(1500*1.6',f'min({1500*X}*1.6'),('q1 = 1000*',f'q1 = {1000*X}*'),('(2500*ym1)',f'({2500*X}*ym1)'),('(1531*',f'({1531*X}*')):
    assert a in b,a; b=b.replace(a,n)
s=(s[:i]+b+s[j:]).replace('os.path.dirname(os.path.abspath(__file__))',repr(G)); T=W+'/tmp_gears'; os.makedirs(T,exist_ok=True); open(T+'/gears.py','w').write(s); sys.path.insert(0,T)
import gears; assert gears.__file__.startswith(T)
sys.argv=['run_pareto.py','two','--out',W]; exec(compile(open(G+'/run_pareto.py').read().replace('os.path.abspath(__file__)',repr(G+'/run_pareto.py')).replace('from gears import *','import sys; sys.path.insert(0,%r); from gears import *'%T),'run_pareto.py','exec'),dict(__name__='__main__'))
