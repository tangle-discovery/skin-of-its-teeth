"""Turn the search winner into the machine we build: choose the magnet grade that survives a phase short at 100 C, use the winding that really fits,
and set the stack so that even the worst blind torque error leaves 140 N·m. usage: finalize.py  (edits ../../design.json in place)"""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../em',H+'/../thermal']
from motor import *; from swarm import BR20; from system import knee; from duty import endf
F=H+'/../../design.json'; D=json.load(open(F)); m=D['motor']; g=m['g']; need=float(sys.argv[1]) if len(sys.argv)>1 else 140.5
m['fill']=.485; As=coil(g,.01)['As']; NI=60e6*As*m['fill']*math.sqrt(2); pick=None
for mg in (m['mg'],'N48UH'):
    a=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[mg],100.),kfr=1.,tol=1e-4); a.find_d(); s0=a.solve(0,(0,0,0)); I=a.currents(0,50.); L1=float((a.solve(0,I)['lam']-s0['lam'])@I/(I@I)); sc=a.lam0/L1
    b=demag_field(a,sc,gamma=math.pi/2); p=demag_field(a,NI); k=float(knee(mg,100.)); print(mg,'knee %.3f, at peak %.3f, shorted %.3f'%(k,p,b)); pick=mg
    if min(b,p)>k+.03: break
if pick!=m['mg']: m['mg_search']=m['mg']; m['mg']=pick
a=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[pick],80.),kfr=1.,h=.7,tol=1e-4); T=a.torque(NI,npos=4)[0]; k=D['gear']['ratio']*float(D['gear']['pareto_row']['eff_fwd'])*.83; L=need/(T*k)
for _ in range(6): L=need/(T*k*endf(L))
m['L']=math.ceil(L*1e4)/1e4; print('torque per metre %.1f, stack %.1f mm, end factor %.3f'%(T,m['L']*1e3,endf(L)))
json.dump(D,open(F,'w'),indent=1,ensure_ascii=False)
