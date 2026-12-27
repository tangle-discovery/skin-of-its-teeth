"""Would a drive that pulls its punch (pull.py) take fright at an ordinary step? And does it help in a landing? Same leg as ../legs_calc.py land(). python heel.py -> heel.json
Surprise = 40 N·m of change within 0.2 ms. Answer after 0.1 ms: the motor's torque swings towards 145 N·m WITH the foot, 630 N·m per ms (0.23 ms from nothing to full, from pull.json); 3 ms later it holds again."""
import json,math,os; import numpy as np; from numba import njit
H=os.path.dirname(os.path.abspath(__file__)); J=json.load(open((os.environ.get('KNEE_OUT') or H+'/../../analysis/thermal')+'/duty.json'))['J_reflected']
@njit
def land(h,q0,k,ks,react,J,Tmax=145.,M=52.,mf=2.,Lk=.42,zeta=.05,te=.08,dt=4e-6):
    q0=math.radians(q0); zf=0.; z=2*Lk*math.cos(q0/2); v=vf=-math.sqrt(2*9.81*h); th=q0; w=0.; c=2*zeta*math.sqrt(k*J); cs=2*.15*math.sqrt(ks*mf); pk=0.; Tm=0.; n2=50; old=np.zeros(n2); rate=0.; t0=-1.; nseen=0; later=0.
    for n in range(int(te/dt)):
        t=n*dt; x=min(max((z-zf)/(2*Lk),-1.),.99999); q=2*math.acos(x); lev=Lk*math.sin(q/2); qd=-(v-vf)/lev; T=k*(q-th)+c*(qd-w); F=T/lev
        rate=max(rate,T-old[n%n2]); surprise=T-old[n%n2]>40.; old[n%n2]=T
        if surprise and t0<0: t0=t; nseen+=1
        want=min(max(800*(th-q0)+20*w,-Tmax),Tmax)
        if react and t0>=0 and t0+1e-4<t<t0+3e-3: want=-Tmax
        Tm+=min(max(want-Tm,-6.3e5*dt),6.3e5*dt) if react and t0>=0 and t<t0+4e-3 else want-Tm
        Nc=max(0.,-ks*zf-cs*vf) if zf<0 else 0.
        v+=dt*(F/M-9.81); vf+=dt*((Nc-F)/mf-9.81); w+=dt*(T-Tm)/J; z+=dt*v; zf+=dt*vf; th+=dt*w
        if T>pk: pk=T
        if q>2.2: break
    return pk,rate,t0*1e3,q*57.3
O=[]
for name,h,ks in(('brisk step, rubber sole',.01,2e5),('hard step, rubber sole',.02,2e5),('hard step, thin sole',.02,8e5),('10 cm drop, rubber sole',.1,2e5),('10 cm drop, thin sole',.1,8e5),('10 cm drop, bare metal',.1,2e6),('20 cm drop, rubber sole',.2,2e5)):
    for k in(2.5e4,5e4):
        w=[(land(h,q,k,ks,False,J),land(h,q,k,ks,True,J)) for q in(10.,20.,30.,45.)]; O.append(dict(case=name,k=k,change_in_0p2ms=[round(a[1]) for a,b in w],peak=[round(a[0]) for a,b in w],peak_if_it_reacts=[round(b[0]) for a,b in w])); print(O[-1])
json.dump(dict(knee_deg=[10,20,30,45],rows=O),open((os.environ.get('KNEE_OUT') or H)+'/heel.json','w'),indent=1)
