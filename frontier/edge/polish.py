"""Size the gear sets with X times the RUNNING strength of the tooth flank only (superfinished teeth), dents and roots untouched. usage: polish.py X SHOCK -> polish_X_SHOCK/pareto.csv"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); X=float(sys.argv[1]); SH=sys.argv[2]; G=os.path.abspath(H+'/../../analysis/gear'); W=f'{H}/polish_{X:g}_{SH}'; os.makedirs(W,exist_ok=True)
s=open(G+'/gears.py').read(); i=s.index('def b_mesh('); j=s.index('FCX =',i); b=s[i:j]
for a,n in(('p1 = 1500*',f'p1 = {1500*X}*'),('p2 = sh2*',f'p2 = {X}*sh2*'),('(1531*',f'({1531*X}*')):
    assert b.count(a)==1,a; b=b.replace(a,n)
s=(s[:i]+b+s[j:]).replace('os.path.dirname(os.path.abspath(__file__))',repr(G)); T=W+'/tmp_gears'; os.makedirs(T,exist_ok=True); open(T+'/gears.py','w').write(s); sys.path.insert(0,T)
import gears; assert gears.__file__.startswith(T)
sys.argv=['run_pareto.py','two','--shock',SH,'--out',W]; exec(compile(open(G+'/run_pareto.py').read().replace('os.path.abspath(__file__)',repr(G+'/run_pareto.py')).replace('from gears import *','import sys; sys.path.insert(0,%r); from gears import *'%T),'run_pareto.py','exec'),dict(__name__='__main__'))
