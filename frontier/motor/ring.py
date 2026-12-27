"""Does the stator ring bend and ring when the poles nearly equal the slots?
Force: em2d field in the gap at full current, turned into radial pressure, split into waves around the bore (lobes) and in time.
Ring: thin-ring formulas for the stator back iron with the 1.2 mm aluminium housing bonded round it; teeth, copper and potting add mass, no stiffness.
usage: python frontier/motor/ring.py -> ring.json. One thread, about a minute."""
import os,sys,json,math
os.environ['OMP_NUM_THREADS']='1'; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/em',R0+'/analysis/search']
from motor import *; from swarm import BR20
D=json.load(open(R0+'/design.json')); m=D['motor']; g0=m['g']; i=D['gear']['ratio']; L=m['L']
def pressure(g,NI,n=12,h=1.2):
    """radial pressure on the bore: returns {(lobes, time order in units of electrical frequency): Pa}"""
    M=Machine(g,h=h,ha=.6,nlay=1,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80)); M.find_d(); TQ=[]
    per=2*M.Nb//M.npo                                                  # band steps in one electrical period
    q=slice(M.nband0,None); th=np.arctan2(M.cy[q],M.cx[q]); r=np.hypot(M.cx[q],M.cy[q])
    t=M.t; orders=np.arange(0,5)*t; P=np.zeros((n,len(orders)),complex)
    for k in range(n):                                                 # half a period is enough: pressure repeats when B changes sign
        sh=int(round(k*per/2/n)); s=M.solve(sh,M.currents(sh,NI)); TQ.append(s['T'])
        cr,sr=M.cx[q]/r,M.cy[q]/r; Br=s['Bx'][q]*cr+s['By'][q]*sr; Bt=-s['Bx'][q]*sr+s['By'][q]*cr
        p=(Br**2-Bt**2)/(2*MU0); w=M.D[q]; P[k]=[(p*w*np.exp(-1j*o*th)).sum()/w.sum()*(1 if o==0 else 2) for o in orders]
    F=np.fft.fft(P,axis=0)/n; return {int(o):{2*int(round(f)):abs(F[j,a]) for j,f in enumerate(np.fft.fftfreq(n,1/n)) if abs(f)<=2} for a,o in enumerate(orders)},float(np.mean(TQ)),t
def ring(g,wall=1.2e-3,n=2):
    """equivalent bending stiffness (per metre) and mass of back iron + housing; returns static give per Pa on the bore and natural frequency"""
    Es,Ea=230e9,71.7e9; hs,ha=g['hsy'],wall; ys,ya=hs/2,hs+ha/2; EA=Es*hs+Ea*ha; y0=(Es*hs*ys+Ea*ha*ya)/EA
    EI=Es*(hs**3/12+hs*(ys-y0)**2)+Ea*(ha**3/12+ha*(ya-y0)**2); R=g['Rso']-g['hsy']+y0; ma=masses(g,1.,m['fill'],m['stat'],m['rot'])
    As=coil(g,1)['As']*2*g['Q']; mu=(ma['fe']+As*m['fill']*D_CU+As*(1-m['fill'])*1600+2700*2*math.pi*(g['Rso']+wall/2)*wall)/(2*math.pi*R)
    k=EI*(n*n-1)**2/R**4*R/g['Rsi']; return 1/k,1/(2*math.pi)*n*(n*n-1)/math.sqrt(n*n+1)*math.sqrt(EI/(mu*R**4))
if __name__=='__main__':
    A=coil(g0,1)['As']; NI=60e6*A*m['fill']*math.sqrt(2); out={}
    for Q,p in ((36,17),(36,16),(36,15)):
        g=dict(g0,p=p,Q=Q,hry=g0['hry']*17/p); rec={}
        for nm,I in (('no current',0.),('full current',NI)):
            P,T,t=pressure(g,I); w=P[t]; give,f=ring(g,n=t); give0,f0=ring(g,0.,n=t); mg=max(w.get(2,0),w.get(-2,0))
            rec[nm]=dict(lobes=t,torque_Nm_per_m=T,pressure_Pa_by_time_order={str(k):round(float(v),1) for k,v in w.items()},static_bend_um_with_housing=mg*give*1e6,static_bend_um_bare_ring=mg*give0*1e6)
        fr=lambda f:f/2/p*2*math.pi/i
        rec['ring_note_Hz']=dict(with_housing=f,bare=f0); rec['knee_speed_rad_s_when_twice_electrical_hits_it']=dict(with_housing=fr(f),bare=fr(f0)); out[f'{Q} slots {2*p} poles']=rec
    print(json.dumps(out,indent=1)); json.dump(out,open(H+'/ring.json','w'),indent=1)
