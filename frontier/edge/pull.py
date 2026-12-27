"""Can the motor pull its own punch? One rotor, one spring, the leg stopped dead at t = 0. python pull.py -> pull.json   (prediction: PREDICTION-4.md)
The drive notices when the spring torque has run `surprise` N·m away from what it was, waits `delay`, then asks for full current against the rotor. The current follows the winding's own equations in the
rotor's frame (d, q) with the voltage a 48 V bus can give. Torque from the saturated curve, times the knock-down. No gear loss, no damping: both would lower the peak."""
import json,math,os; import numpy as np; from numba import njit
H=os.path.dirname(os.path.abspath(__file__)); U=json.load(open((os.environ.get('KNEE_OUT') or H+'/../../analysis/thermal')+'/duty.json')); D=json.load(open(os.environ.get('KNEE_DESIGN') or H+'/../../design.json'))
i=D['gear']['ratio']; p=D['motor']['g']['p']; J=U['J_reflected']; R=U['R_phase_20C']*1.236; L=U['L_phase_H']; psi=U['Kt_peak']/1.5/p; Im=U['I_peak_A_at_60']; N=U['turns_per_coil']; C=U['Tm_curve']
IQ=np.array([0]+C['NI'])/N; TQ=np.array([0]+C['T'])
@njit
def run(k,w0,push,surprise,delay,knock,V,on,IQ,TQ,i,p,J,R,L,psi,Im):
    Vm=V/3**.5*.95; dt=2e-7; w=w0; T=push; q=np.interp(push/i/knock,TQ,IQ); d=0.; seen=-1.; top=T; tt=0.; full=-1.; t=0.
    while w>0 and t<.02:
        tm=np.sign(q)*np.interp(abs(q),IQ,TQ)*knock*i
        w+=(tm-T)/J*dt; T+=k*w*dt; t+=dt
        if T>top: top=T; tt=t
        if seen<0 and T-push>surprise: seen=t
        we=w*i*p; qw=-Im if on and seen>=0 and t>seen+delay else np.interp(push/i/knock,TQ,IQ)
        vd=(0-d)*L/5e-5+R*d-we*L*q; vq=(qw-q)*L/5e-5+R*q+we*(psi+L*d); m=(vd*vd+vq*vq)**.5
        if m>Vm: vd*=Vm/m; vq*=Vm/m
        d+=(vd-R*d+we*L*q)/L*dt; q+=(vq-R*q-we*(psi+L*d))/L*dt
        if full<0 and q<-.9*Im: full=t
    return top,tt*1e3,seen*1e3,full*1e3
a=(IQ,TQ,i,p,J,R,L,psi,Im); O=dict(design=D['version'],J=J,R=R,L=L,volts=48,I_peak=Im,rows=[])
KG=json.load(open(H+'/../../analysis/vibration/driveline.json'))['curve'][-1]['K_median']; bend=lambda f,D,t:3*71.7e9*math.pi*(D-t)**3*t/8/.42*f          # N·m/rad of a tube 0.42 m long, held at the knee, stopped at the foot; tubes as in analysis/vibration/leg.py
KS={'leg of thin tubes':1/(1/KG+1/bend(1,.04,.002)+1/bend(1,.05,.0025)),'middle':2.5e4,'stiff leg':5e4,'tubes eight times stiffer':1/(1/KG+1/bend(8,.04,.002)+1/bend(8,.05,.0025)),'hard stop at the knee, only the gears give':KG}; O['stiffness']={k:round(v) for k,v in KS.items()}
for name,w0,push in(('running leg, motor idle',9.496,0.),('walking leg, motor idle',7.131,0.),('stopped at 5 rad/s while pushing 100 N·m',5.,100.),('stopped at 3 rad/s while pushing 140 N·m',3.,140.)):
    for where,k in KS.items():
        r=dict(case=name,what_gives=where,k=round(k),without=round(run(k,w0,push,40.,1e-4,.83,48.,False,*a)[0]))
        for s,dl in((40.,1e-4),(40.,5e-5),(40.,2.5e-4),(40.,5e-4),(20.,5e-5),(40.,1e-3)):
            x=run(k,w0,push,s,dl,.83,48.,True,*a); r['surprise %d, %d us'%(s,round(dl*1e6))]=round(x[0])
            if (s,dl)==(40.,1e-4): r.update(peak_ms=round(x[1],2),noticed_ms=round(x[2],2),full_current_ms=round(x[3],2))
        O['rows'].append(r); print(r)
for key,kw in(('no drive limit: L/4',dict(L=L/4)),('winding twice as slow',dict(L=L*2))):
    b=(IQ,TQ,i,p,J,R,kw['L'],psi,Im); print(key,[round(run(k,9.496,0.,40.,1e-4,.83,48.,True,*b)[0]) for k in(1.5e4,2.5e4,5e4)]); O[key]=[round(run(k,9.496,0.,40.,1e-4,.83,48.,True,*b)[0]) for k in(1.5e4,2.5e4,5e4)]
w=float(9.496); need=290**2/J/w**2; O['end_stop']=dict(speed_rad_s=w,rotor_energy_J=round(.5*J*w*w,2),bare_Nm=round(w*math.sqrt(KG*J)),speed_that_makes_290_bare=round(290/math.sqrt(KG*J),1),stop_must_be_softer_than_Nm_per_rad=round(1/(1/need-1/KG)),that_is_kN_per_mm_at_50mm=round(1/(1/need-1/KG)/.05**2/1e6,1),and_give_at_290_mm=round(290/(1/(1/need-1/KG))*50,2)); print(O['end_stop'])
json.dump(O,open((os.environ.get('KNEE_OUT') or H)+'/pull.json','w'),indent=1,ensure_ascii=False)
