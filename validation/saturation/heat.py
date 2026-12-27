"""Why is our continuous torque too high on the four maxon motors, and what does it mean for our own temperatures?
Working point as maxon states it: continuous torque with heat sink (sine drive), catalogue nominal speed, winding 155 C, air 25 C, its own two thermal resistances.
We put each motor through the method of analysis/thermal/duty.py (field solve, iron and magnet loss, heat network) and switch one thing at a time.
Error in torque: the torque at which our winding reaches 155 C, over the published one. Error in rise: the winding's rise we get at the published torque, against the published 130 K."""
import os,sys,json,math; import numpy as np; from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/..',H+'/../../analysis/em',H+'/../../analysis/thermal',H+'/../../analysis/search']
import swarm,duty; from network import R_ws,R_sh,P; from predict import D,geo; from motor import *
swarm.BR20['bought']=1.35; duty.BR20['bought']=1.35; N_NOM={'EC frameless DT 85 M':2760,'EC frameless DT 85 L':1560,'EC frameless DT 65 S':3590,'EC frameless DT 50 M':3490}   # catalogue line 4
AK=ACU; br=lambda T: 1-.0011*(T-20)
def prep(d):
    g,L=geo(d); mm=duty.motor_model(dict(motor=dict(g=g,L=L,fill=.45,stat='M270',rot='1018',mg='bought'),version='bought'),TM=80.); c=coil(g,L); Rk=g['Q']/2*c['lturn']/(c['As']*.45)*RHO_CU20; th=d['thermal']; e=d['electrical_foc']; cat=d['electrical_catalogue']
    return dict(id=d['id'],g=g,L=L,mm={k:v for k,v in mm.items() if k!='cog'},Rk=Rk,ws=R_ws(g,L,.45),sh=R_sh(g,L),rs=1/(P['h_gap']*2*np.pi*g['Rsi']*L),Rwh=th['Rth_winding_housing_K_per_W'],Rha=th['Rth_housing_ambient_K_per_W'],Km=e['motor_constant_Nm_per_sqrtW'],T=d['torque']['continuous_FOC_with_heat_sink_Nm'],n=N_NOM[d['id']],n0=cat['no_load_speed_rpm'],P0=cat['no_load_input_W'])
def losses(q,T,n,Tw,Tm,copper,iron,hot,kd):
    mm=q['mm']; f=n/60*q['g']['p']; m=br(Tm)/br(80.) if hot else br(20.)/br(80.)
    NI=float(np.interp(T/m/kd,np.append(0,mm['T']),np.append(0,mm['NI'])))
    cu=q['Rk']*NI**2 if copper=='ours' else (T/(q['Km']*(br(Tm)/br(20.) if hot else 1.))/kd)**2
    x=min(1.,NI/mm['NI'][3]); fe=(mm['pfe0']+(mm['pfe1']-mm['pfe0'])*x)*(f/1000)**1.6; pm=(mm['pm0']+(mm['pm1']-mm['pm0'])*x)*(f/1000)**2
    if iron=='theirs': fe,pm=q['P0']*(n/q['n0'])**1.5,0.          # catalogue no-load input, all of it counted as iron loss
    if iron=='none': fe=pm=0.
    return cu*(1+AK*(Tw-20)),fe,pm
def steady(q,T,copper='ours',iron='ours',hot=True,Rth='theirs',kd=1.,rr=1.):
    """winding, stator, housing, magnet temperature"""
    k=q['Rwh']/(q['ws']+q['sh']) if Rth=='theirs' else 1.; ws,sh=q['ws']*k,q['sh']*k; x=np.full(4,60.)
    G=np.zeros((4,4))
    for i,j,R in((0,1,ws),(1,2,sh),(1,3,q['rs'])): G[i,i]+=1/R;G[j,j]+=1/R;G[i,j]-=1/R;G[j,i]-=1/R
    G[2,2]+=1/q['Rha']
    for _ in range(200):
        c,fe,pm=losses(q,T,q['n'],x[0],x[3],copper,iron,hot,kd); y=np.linalg.solve(G,np.array([c,fe,25/q['Rha'],pm])); 
        if y[0]>2000: return y,(c,fe,pm)
        if abs(y-x).max()<1e-6: break
        x=.5*x+.5*y
    return x,(c,fe,pm)
def tmax(q,**k): return brentq(lambda T: min(steady(q,T,**k)[0][0],900)-155,.2*q['T'],3*q['T'],xtol=1e-4)
if __name__=='__main__':
    c=H+'/../../scratch/tmp/heat_prep.json'
    if os.path.exists(c): Q=json.load(open(c)); [q['mm'].update({k:np.array(q['mm'][k]) for k in('NI','T','J')}) for q in Q]
    else:
        Q=[prep(d) for d in D if d['id'] in N_NOM]; json.dump(Q,open(c,'w'),default=lambda x: x.tolist() if hasattr(x,'tolist') else float(x))
    base=dict(iron='none',hot=False)
    C=[('0','start, as predict.py: our copper loss, their heat resistances, no loss at speed, cold magnets',base),
       ('a','their copper loss instead of ours',dict(base,copper='theirs')),
       ('b','our heat resistance winding to housing instead of theirs',dict(base,Rth='ours')),
       ('c','loss at speed added, their no-load input',dict(base,iron='theirs')),
       ('c2','loss at speed added, our own calculation',dict(base,iron='ours')),
       ('d','magnets at their running temperature',dict(iron='none')),
       ('c+d','loss at speed (theirs) and warm magnets, our copper loss, their resistances',dict(iron='theirs')),
       ('all theirs','as c+d with their copper loss: what is left is not ours',dict(copper='theirs',iron='theirs')),
       ('ours, slow','our method for a slow joint: our copper loss and resistance, warm magnets, their loss at speed',dict(iron='theirs',Rth='ours')),
       ('ours, slow, 0.87','the same with the 13% we take off the torque',dict(iron='theirs',Rth='ours',kd=.87)),
       ('ours, full','our method with our own loss at speed',dict(Rth='ours'))]
    O=dict(motors=[],rows=[])
    for q in Q:
        c_,f0,p0=losses(q,0.,q['n0'],25.,25.,'ours','ours',False,1.); O['motors'].append(dict(id=q['id'],torque=q['T'],rpm=q['n'],no_load_W_published=q['P0'],no_load_iron_W_ours=round(f0,1),no_load_magnet_W_ours=round(p0,1),Rwh_published=q['Rwh'],Rwh_ours=round(q['ws']+q['sh'],3),Rha_published=q['Rha'])); print(O['motors'][-1])
    for a,n,k in C:
        t=[100*(tmax(q,**k)/q['T']-1) for q in Q]; S=[steady(q,q['T'],**k) for q in Q]; r=[(s_[0][0]-25)/130 for s_ in S]; O['rows'].append(dict(key=a,name=n,torque_error_pct=np.round(t,1).tolist(),torque_median=round(float(np.median(t)),1),rise_over_published=np.round(r,3).tolist(),true_rise_over_ours=np.round(1/np.array(r),3).tolist(),rise_median=round(float(np.median(r)),3),magnet_C=[round(s_[0][3]) for s_ in S],losses_W_copper_iron_magnet=[np.round(s_[1],1).tolist() for s_ in S]))
        print(a.ljust(17),'torque',np.round(t,1),'med %.1f'%np.median(t),'| rise/published',np.round(r,2),'| true/ours',np.round(1/np.array(r),2),'med %.2f'%np.median(1/np.array(r)),'mag',[round(s_[0][3]) for s_ in S],'W',np.round(S[0][1],1),flush=True)
    json.dump(O,open(H+'/heat.json','w'),indent=1)
