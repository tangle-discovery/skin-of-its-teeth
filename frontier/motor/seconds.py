"""One motor, one start temperature, one limit: how much torque it is "rated" at depends only on how many seconds you ask for.
Uses the same heat network, loss and torque curve as analysis/thermal/duty.py (curve read from duty.json, extended by one solve above 70 A/mm2). -> seconds.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/em',R0+'/analysis/search',R0+'/analysis/thermal']
from motor import *; from swarm import BR20; from network import Net
D=json.load(open(os.environ.get('KNEE_DESIGN') or R0+'/design.json')); du=json.load(open((os.environ.get('KNEE_OUT') or R0+'/analysis/thermal')+'/duty.json')); assert du['design']==D['version']
m=D['motor']; g=m['g']; L=m['L']; i=D['gear']['ratio']; eff=float(D['gear']['pareto_row']['eff_fwd']); KD=du['knockdown']; N=Net(D); N.C=np.array(N.C,float); N.C[2]=du['C'][2]   # housing as drawn
M=Machine(g,h=1.2,ha=.5,nlay=1,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80)); NI=list(du['Tm_curve']['NI']); T=list(du['Tm_curve']['T'])
s=T[-1]/(M.torque(NI[-1],npos=3)[0]*L); dem=[]
for k in (1.5,2.2,3.2,4.5): NI.append(du['Tm_curve']['NI'][-1]*k); T.append(M.torque(NI[-1],npos=3)[0]*L*s)
for ni in NI: dem.append((ni,demag_field(M,ni)))
NI=np.array([0]+NI); T=np.array([0]+T); out_T=lambda ni: float(np.interp(ni,NI,T))*i*eff*KD
from numba import njit
@njit
def _run(A,b0,q,al,x0,dt,cap):
    x=x0.copy(); y=x0.copy(); t=0.
    while x[0]<155 and t<cap:
        for r in range(5):
            y[r]=0.
            for c in range(5): y[r]+=A[r,c]*(x[c]+b0[c]+(q*(1+al*(x[0]-20)) if c==0 else 0.))
        x[:]=y; t+=dt
    return t
def secs(ni,x0,cap=7200):
    dt=.005 if ni>400 else .05; A=np.linalg.inv(np.eye(5)-dt*N.G/N.C[:,None]); return _run(A,dt*np.array([0,0,N.p['Tamb']/N.R['ha'],0,0])/N.C,dt*N.Rk*ni**2/N.C[0],ACU,x0,dt,float(cap))
res={}
for nm,x0 in (('cold, 25 C',np.full(5,25.)),('warm from walking',np.array(list(du['cases']['walk']['steady_C'].values())))):
    r=[]
    for want in (1,3,10,60,3600):
        lo,hi=5.,NI[-1]
        for _ in range(26):
            c=(lo+hi)/2; lo,hi=(c,hi) if secs(c,x0,want+1)>want else (lo,c)
        J=lo/math.sqrt(2)/(coil(g,L)['As']*N.ff)/1e6; r.append(dict(seconds=want,torque_Nm=round(out_T(lo),1),J_A_mm2=round(J,1),copper_W_at_100C=round(N.Rk*lo**2*(1+ACU*80)),lowest_field_in_magnet_T_at_80C=round(float(np.interp(lo,*zip(*dem))),3)))
    res[nm]=r
json.dump(dict(design=D['version'],limit_C=155,rows=res,curve=dict(NI=NI.tolist(),Tm=T.tolist()),note='torque knocked down 13% like the headline; speed zero, no iron loss; stator heat 445 J/K in the network ignores copper-insulation gradients, so the 1 s figure is an upper bound; gear strength and drive not checked'),open((os.environ.get('KNEE_OUT') or H)+'/seconds.json','w'),indent=1); print(json.dumps(res,indent=0))
