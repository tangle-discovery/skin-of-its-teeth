"""Calculations behind frontier/legs.jsonl. usage: legs_calc.py  -> legs_calc.json  (about a minute, one core)
PREDICTION, written before the first run: (1) ratio: adding reflected inertia moves the best ratio down by less than 3, best stays between 20 and 30, because in walking the
rotor's torque is small beside the load; ratio 10 or less will not reach 145 N·m in 80 x 70 mm at all. (2) shock: a rotor stopped from running speed through the gear gives about 200-250 N·m, so 290 holds
for a tripped leg but not for a hard landing on a nearly straight knee. (3) a brake held open by 5-10 W pays only if the robot stands bent more than a third of the time.
(4) energy put into the spinning rotor in walking: under 10% of what the knee draws, against 22% in the 1981 hexapod.
Assumed, and marked in the output: gear and leg stiffness, sole stiffness, brake power, leg lengths .42 + .42 m, robot 60 kg."""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../analysis/search',H+'/../analysis/thermal',H+'/../analysis/em']
import gait
D=json.load(open(H+'/../analysis/thermal/duty.json')); G=json.load(open(H+'/../design.json'))
J=D['J_reflected']; N=G['gear']['ratio']; EFF=float(G['gear']['pareto_row']['eff_fwd']); KD=D['knockdown']; O=json.load(open(H+'/legs_calc.json')) if os.path.exists(H+'/legs_calc.json') else {}; O.update(design=G['version'],J_reflected=J,gear_ratio=N)
rms=lambda x: float(np.sqrt(np.mean(np.square(x))))
walk,run=gait.walk(),gait.walk(gait='run'); K=[1.5e4,2.5e4,5e4]   # N·m/rad gear + carrier + shank in series; the aluminium output carrier alone is about 35 000 (carrier_fe1.csv scaled 0.36 for aluminium). Assumed.

def stopped():
    """output stopped dead, rotor still turning: 1/2 J w^2 goes into winding up the gear. T = w sqrt(k J)"""
    W=dict(walk_fastest_swing=float(abs(walk['w']).max()),run_fastest_swing=float(abs(run['w']).max()),motor_no_load=D['noload_knee_rad_s'])
    o=dict(speeds_rad_s=W,stiffness_assumed=K,gear_Nm={n:[round(w*math.sqrt(k*J)) for k in K] for n,w in W.items()},Nm_per_rad_s=[round(math.sqrt(k*J),1) for k in K],ms_to_peak=[round(1e3*math.pi/2*math.sqrt(J/k),2) for k in K])
    o['speed_that_makes_290']=[round(290/math.sqrt(k*J),1) for k in K]; o['same_while_motor_pushes_145']=[round(145/math.sqrt(k*J),1) for k in K]; return o

def land(h,q0,k=2.5e4,M=52.,mf=2.,ks=2e5,Tmax=0.,Lk=.42,zeta=.05,j=None,te=.08,dt=4e-6):
    """drop h metres on one leg, knee flexed q0 deg. Body mass on two massless links, foot mass on a rubber sole, gear spring to the rotor.
    Tmax=0: motor limp. Tmax>0: motor holds the starting angle (800 N·m/rad, 20 N·m·s/rad, reads its own rotor) and gives at most Tmax. Peak gear torque, N·m, and when."""
    j=j or J; q0=math.radians(q0); zf=0.; z=2*Lk*math.cos(q0/2); v=vf=-math.sqrt(2*9.81*h); th=q0; w=0.; c=2*zeta*math.sqrt(k*j); cs=2*.15*math.sqrt(ks*mf); pk=0.; tp=0.; Tm=0.; Fm=0.
    for n in range(int(te/dt)):
        x=min(max((z-zf)/(2*Lk),-1.),.99999); q=2*math.acos(x); lev=Lk*math.sin(q/2); qd=-(v-vf)/lev; T=k*(q-th)+c*(qd-w); F=T/lev
        Tm=min(max(800*(th-q0)+20*w,-Tmax),Tmax); Nc=max(0.,-ks*zf-cs*vf) if zf<0 else 0.
        v+=dt*(F/M-9.81); vf+=dt*((Nc-F)/mf-9.81); w+=dt*(T-Tm)/j; z+=dt*v; zf+=dt*vf; th+=dt*w; Fm=max(Fm,Nc)
        if T>pk: pk=T; tp=n*dt
        if q>2.2: break
    return pk,tp*1e3,Fm
def landing():
    hs=[.02,.05,.1,.2]; qs=[10,20,30,45,60]; o=dict(drop_m=hs,knee_deg=qs,assumed='52 kg on one leg, sole 200 kN/m, foot 2 kg, gear+leg 25 kNm/rad')
    o['motor_limp_gear_Nm']=[[round(land(h,q)[0]) for q in qs] for h in hs]; o['motor_holding_gear_Nm']=[[round(land(h,q,Tmax=145.)[0]) for q in qs] for h in hs]
    o['by_hand_v_sqrt_ksole_J']=[round(math.sqrt(2*9.81*h)*math.sqrt(2e5*J)) for h in hs]
    o['limp_10cm_30deg']={f'k={k:.0f},sole={s:.0f}':round(land(.1,30,k=k,ks=s)[0]) for k in K for s in (5e4,2e5,8e5,2e6)}
    o['holding_10cm_30deg']={f'k={k:.0f},sole={s:.0f}':round(land(.1,30,k=k,ks=s,Tmax=145.)[0]) for k in K for s in (5e4,2e5,8e5,2e6)}
    f=lambda ks:next((round(h*100) for h in np.arange(.02,.62,.04) if land(h,30,ks=ks,Tmax=145.)[0]>290),'over 60')
    o['drop_cm_that_reaches_290_holding_30deg']={f'sole={s:.0f}':f(s) for s in (2e5,8e5,2e6)}; return o

def hold():
    """motor heat while standing still with a bent knee; brake and self-locking worm against it"""
    NI=np.append(0,D['Tm_curve']['NI']); Tt=np.append(0,D['Tm_curve']['T'])*KD; tq=lambda q:.5*.88*60*9.81*.42*math.sin(.6*math.radians(q))*.55
    P=lambda T: 1.5*(np.interp(T/(N*EFF),Tt,NI)/D['turns_per_coil'])**2*D['R_phase_20C']*(1+.00393*(80-20)); o=dict(stand={q:dict(knee_Nm=round(tq(q),1),winding_W=round(float(P(tq(q))),1)) for q in (10,20,30,45,60,90)},one_leg_30deg=dict(knee_Nm=round(2*tq(30),1),winding_W=round(float(P(2*tq(30))),1)))
    o['two_legs_145_Nm_W']=round(float(P(145.))); o['walk_total_loss_W']=round(D['cases']['walk']['loss_W']['total'],1)
    o['brake_breakeven_standing_share']={f'{pb} W brake, knee {q} deg':round(pb/(pb+float(P(tq(q)))),2) for pb in (3,8) for q in (20,30,60)}
    pw=walk['tq']*walk['w']*-1  # flexion speed positive in data, extension torque positive
    Wp,Wn=float(np.clip(pw,0,None).mean()),float(np.clip(-pw,0,None).mean()); o['walk_mean_W']=dict(motoring=round(Wp,1),braking=round(Wn,1))
    worm=Wp+Wn; own=D['cases']['walk']['loss_W']['total']; o['worm_heat_walking_W']=round(worm,1); o['worm_note']='just self-locking: 50% at best driving, absorbs everything braking; motor and seal loss left out'
    o['worm_wins_when_standing_share_exceeds']={q:round((worm-own)/((worm-own)+float(P(tq(q)))),2) for q in (30,60)} if worm>own else 'always'
    o['our_free_knee_Nm']=dict(drag=round(.012*N,2),rotor_peak=round(float(abs(J*walk['acc']).max()),1),load_rms=round(rms(walk['tq']),1)); return o

def rotor():
    o={}
    for n,c in (('walk',walk),('run',run)):
        E=.5*J*c['w']**2; up=float(np.clip(np.diff(np.append(E,E[0])),0,None).sum()); pw=-c['tq']*c['w']; net=float(pw.mean())*c['T']; loss=D['cases'][n]['loss_W']['total']*c['T']; pos=float(np.clip(pw,0,None).mean())*c['T']
        o[n]=dict(peak_rotor_J=round(float(E.max()),2),pumped_in_per_stride_J=round(up,2),knee_losses_J=round(loss,1),knee_motoring_work_J=round(pos,1),share_if_thrown_away=round(up/(up+loss+pos),3),torque_rms_load=round(rms(c['tq']),1),torque_rms_with_rotor=round(rms(-c['tq']+J*c['acc']),1),copper_change=round((rms(-c['tq']+J*c['acc'])/rms(c['tq']))**2-1,3))
    return o

def ratio():
    import system as S; Ds=S.load(); X,R=S.combine(Ds,Jpk=(60.,)); q=S.chosen_family(Ds,X,R); mk=np.array([('r' in d) and S.makeable(d['g']) for d in Ds])[X[:,0].astype(int)]
    g=np.array([[float(r['ratio']),float(r['eff_fwd'])] for r in R]); o=dict(motors=len(Ds),solved=sum('r' in d for d in Ds),actuators_in_envelope=len(X),chosen_family=int(q.sum()),stiffness_assumed=2.5e4,note='J_refl from the search leaves out the 10% hub allowance of duty.py')
    qp=np.array([Ds[int(n)]['g']['p'] for n in X[:,0]]); pfe=np.array([Ds[int(n)]['r']['pfe'] for n in X[:,0]]); n=abs(g[X[:,1].astype(int),0]); L=X[:,3]; Jr=X[:,9]
    fe=S.C['wrms']*n*qp/(2*np.pi); pf=pfe*L*1e-3*(fe/1000)**1.5; pc=X[:,6]-pf            # split the search's heat into copper and iron
    def heat(c,inert):
        t,a=-c['tq'],c['acc']; A,B,Cc=np.mean(t*t),np.mean(t*a),np.mean(a*a); j=Jr if inert else 0.; return pc*(A+2*j*B+j*j*Cc)/S.C['Trms']**2+pf*(rms(c['w'])/S.C['wrms'])**1.5
    hw0,hw1,hr0,hr1=heat(walk,0),heat(walk,1),heat(run,0),heat(run,1); shock=float(abs(run['w']).max())*np.sqrt(2.5e4*Jr)
    for tag,m in (('chosen_family',q),('all_makeable',mk&(n>0))):
        T=[]
        for lo in range(4,38,3):
            b=np.where(m&(n>=lo)&(n<lo+3))[0]
            if not len(b): T.append(dict(ratio=f'{lo}-{lo+3}',designs=0)); continue
            i=b[np.argmin(X[b,4]+6*hr1[b])]; l=b[np.argmin(X[b,4])]
            T.append(dict(ratio=f'{lo}-{lo+3}',designs=len(b),lightest_g=round(float(X[l,4])),best=dict(ratio=round(float(n[i]),1),mass_g=round(float(X[i,4])),J=round(float(Jr[i]),4),run_W_no_inertia=round(float(hr0[i]),1),run_W=round(float(hr1[i]),1),walk_W_no_inertia=round(float(hw0[i]),1),walk_W=round(float(hw1[i]),1),tripped_gear_Nm=round(float(shock[i])))))
        w={}
        for a in (0.,6.,15.):
            for nm,h in (('running_without_inertia',hr0),('running_with_inertia',hr1),('walking_with_inertia',hw1)):
                b=np.where(m)[0]; i=b[np.argmin(X[b,4]+a*h[b])]; w[f'{a:.0f} g per W, {nm}']=dict(ratio=round(float(n[i]),1),mass_g=round(float(X[i,4])),heat_W=round(float(h[i]),1),J=round(float(Jr[i]),4))
        # and if every N·m of tripped-leg torque above 145 had to be paid for in gear mass (gear mass about proportional to torque)
            gm=np.array([float(r['mass_g']) for r in R])[X[:,1].astype(int)]*1.137; ms=X[:,4]+gm*np.maximum(shock/290-1,0); b=np.where(m)[0]; i=b[np.argmin(ms[b]+a*hr1[b])]; w[f'{a:.0f} g per W, running, gear grown when trip passes 290']=dict(ratio=round(float(n[i]),1),mass_g=round(float(ms[i])),heat_W=round(float(hr1[i]),1),J=round(float(Jr[i]),4))
        o[tag]=dict(by_ratio=T,best=w)
    return o
if __name__=='__main__':
    for f in [globals()[x] for x in (sys.argv[1:] or ('stopped','landing','hold','rotor','ratio'))]: O[f.__name__]=f(); json.dump(O,open(H+'/legs_calc.json','w'),indent=1)
