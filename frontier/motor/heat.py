"""Small what-ifs for three rows: fewer wires in the slot, air instead of glue round the stator, and iron that loses twice what the catalogue says. Heat network of analysis/thermal. -> heat.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/em',R0+'/analysis/thermal']
from motor import *; from network import Net
D=json.load(open(os.environ.get('KNEE_DESIGN') or R0+'/design.json')); du=json.load(open((os.environ.get('KNEE_OUT') or R0+'/analysis/thermal')+'/duty.json')); m=D['motor']; g=m['g']; L=m['L']; i=D['gear']['ratio']; eff=float(D['gear']['pareto_row']['eff_fwd']); KD=du['knockdown']
NI145=float(np.interp(145/i/eff/KD,[0]+du['Tm_curve']['T'],[0]+du['Tm_curve']['NI'])); warm=np.array(list(du['cases']['walk']['steady_C'].values()))
def net(fill=None,bond_k=.8,bond=.05e-3,liner_air=0.):
    d=json.loads(json.dumps(D)); d['motor']['fill']=fill or m['fill']; p=dict(k_bond=bond_k,t_bond=bond); 
    if liner_air: p.update(t_liner=.15e-3+liner_air*.40/.027)          # air film turned into the liner thickness that resists as much
    n=Net(d,p=p); n.C=np.array(n.C,float); n.C[2]=du['C'][2]; return n   # housing as drawn
def hold(N):
    x=warm.copy(); t=0
    while x[0]<155 and t<300: x=x+.02*(N.G@x+np.array([N.Rk*NI145**2*(1+ACU*(x[0]-20)),0,N.p['Tamb']/N.R['ha'],0,0]))/N.C; t+=.02
    return round(t,1)
def steady(N,k,fe=1.):
    c=du['cases'][k]['loss_W']; return float(N.steady(dict(cu20=c['cu20']*N.Rk/base.Rk,fe=c['fe']*fe,mag=c['mag'],gear=c['gear']))[0])
base=net(); row=lambda N,fe=1.:dict(seconds_at_145=hold(N),copper_W_at_100C=round(N.Rk*NI145**2*(1+ACU*80)),**{k+'_C':round(steady(N,k,fe),1) for k in ('walk','squat','run')})
o=dict(design=D['version'],base=row(base)); f=m['fill']
o['wires in hand: 4 instead of 5']=dict(fill=f*4/5,**row(net(f*4/5))); o['one flat wire per turn, fill 0.60 (assumed)']=dict(fill=.6,**row(net(.6)))
A=2*math.pi*g['Rso']*L; o['stator joint, K/W']={nm:round(t/k/A,3) for nm,t,k in (('0.05 mm glue',.05e-3,.8),('0.05 mm still air',.05e-3,.027),('1 mm still air',1e-3,.027))}
o['0.05 mm of air instead of glue between stator and housing']=row(net(bond_k=.027)); o['0.05 mm air film along the slot liner']=row(net(liner_air=.05e-3))
o['iron loses twice our figure']=row(base,2.); o['iron as the catalogue says (our build factor of 1.6 taken out)']=row(base,1/1.6)
json.dump(o,open((os.environ.get('KNEE_OUT') or H)+'/heat.json','w'),indent=1); print(json.dumps(o,indent=0))
