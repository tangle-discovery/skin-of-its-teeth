"""Run the actuator in design.json through walking, squatting, running and a peak hold. FE torque curve and losses -> heat network -> temperatures.
Writes analysis/thermal/duty.json and page/data/gait.json. Knock-down on torque: solver x end factor x 0.87 (median blind miss; worst 0.83, see decisions.jsonl)."""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../em',H+'/../search']
from motor import *; from network import Net; import gait
from swarm import BR20
KD=.87; KDW=.83; VBUS=48.; IPK_MAX=None
try: LF=float(np.median([1/(1+r['LK']['error_pct']/100) for r in json.load(open(H+'/../../validation/errors.json')) if r['LK']['error_pct'] is not None]))   # our inductance reads low (no end turns, no slot-tip detail): median miss on 21 bought motors
except Exception: LF=1.85
def endf(L):
    """fraction of 2D flux in a stack this short, from the 3D solve"""
    try: E=json.load(open(H+'/../em/end_effect.json')); T=E['equal_length']; return float(np.interp(L*1e3,T['L_mm'],T['ratio']))
    except Exception: return 1-.55/(L*1e3)
def housing_kg(D):
    """housing, bulkhead and cover that soak up heat: from the CAD of this design, else 0.10 kg"""
    try:
        o=os.environ.get('KNEE_CAD_OUT'); M=json.load(open((o or H+'/../../cad/out')+'/masses.json')); assert M['design']==D['version'] and (o or not os.environ.get('KNEE_OUT')); return sum(p['mass_g'] for p in M['parts'] if p['id'] in('housing','plate','cover'))/1e3
    except Exception: return .10
def press(D,J):
    """share of the torque a cobalt-iron motor keeps: housing squeezes the yoke at 100 MPa (squeeze.json), published iron table (steel_curve.json); other steels: no correction"""
    try: q=json.load(open(H+'/../em/squeeze.json')); k=next(r for r in q['rows'] if r['MPa']==100)['torque_kept']
    except Exception: return np.ones(len(J))
    c=json.load(open(H+'/../em/steel_curve.json'))                          # and what it loses if the iron follows the published table instead of our own curve
    return np.interp(J/1e6,q['J_A_mm2'],k)*np.interp(J/1e6,c['J_A_mm2'],c['torque_kept']) if D['motor']['stat']=='CoFe' and D.get('version')!='v3' else np.ones(len(J))
def motor_model(D,h=1.0,TM=80.,npos=4,full=True):
    m=D['motor']; g=m['g']; L=m['L']; ff=m.get('fill',.5); M=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],TM),h=h,tol=1e-3,kfr=1.0); lam=M.find_d()
    As=coil(g,L)['As']; J=np.array([3,10,20,35,50,70])*1e6; NI=J*As*ff*math.sqrt(2); T=np.array([M.torque(x,npos=npos)[0] for x in NI])*L*endf(L)*press(D,J)
    r=dict(NI=NI,T=T,lam=lam*endf(L)*L,J=J)
    if full:
        r['pfe0']=iron_loss(M,L,1000.,0.,npos=4); r['pfe1']=iron_loss(M,L,1000.,NI[3],npos=4); s0=M.solve(0,(0,0,0)); I=M.currents(0,NI[1]); s1=M.solve(0,I); r['Ls']=float((s1['lam']-s0['lam'])@I/(I@I))*L
        # magnet eddy loss: rms dB/dt in the rotor frame, block width w; P/V = w^2 <(dB/dt)^2>/(12 rho)
        for key,ni in(('pm0',0.),('pm1',NI[3])):
            q=M.mat==3; n=6; per=2*M.Nb//M.npo; B=[]
            for k in range(n+1): sh=int(round(k*per/6/n)); x=M.solve(sh,M.currents(sh,ni)); B.append(np.stack([x['Bx'][q],x['By'][q]]))
            B=np.array(B); dt=1/1000./6/n; ms=((np.diff(B,axis=0)/dt)**2).sum(1).mean(0); w=np.pi*2*g['Rsi']/(2*g['p'])/2*(1 if g['mag']=='halbach' else 1.8)
            r[key]=float((w**2*ms/12/1.4e-6*M.D[q]).sum()*M.t*L)
    r['cog']=None; return r
def main():
    D=json.load(open(os.environ.get('KNEE_DESIGN') or H+'/../../design.json')); g=D['motor']['g']; i=D['gear']['ratio']; eff=float(D['gear']['pareto_row']['eff_fwd']); L=D['motor']['L']; mm=motor_model(D); N=Net(D,dict(housing=housing_kg(D)))
    NIof=lambda t: np.interp(t,np.append(0,mm['T']*KD),np.append(0,mm['NI'])); Tnom=np.append(0,mm['T'])
    peakT=float(np.interp(60e6,mm['J'],mm['T'])); 
    def pf(NIrms):
        x=min(1.,NIrms/mm['NI'][3]); a=mm['pfe0']+(mm['pfe1']-mm['pfe0'])*x; b=mm['pm0']+(mm['pm1']-mm['pm0'])*x
        return lambda fe:(a*(np.asarray(fe)/1000)**1.6, b*(np.asarray(fe)/1000)**2)
    Jm=N.ma['J']*1.1+float(D['gear']['pareto_row']['inertia_input_gmm2'])*1e-9; drag=.012   # N·m no-load drag at motor: bearings, seal, grease (assumed)
    out=dict(design=D['version'],end_factor=endf(L),knockdown=KD,Tm_curve=dict(J=(mm['J']/1e6).tolist(),NI=mm['NI'].tolist(),T=mm['T'].tolist()),peak_motor_Nm_at_60=peakT,peak_output_claimed=peakT*i*eff*KD,peak_output_solver=peakT*i*eff,peak_output_worst=peakT*i*eff*KDW,rotor_J=Jm,J_reflected=Jm*i*i,R=N.R,C=N.C.tolist(),pfe_1kHz=[mm['pfe0'],mm['pfe1']],pmag_1kHz=[mm['pm0'],mm['pm1']],cases={})
    # turns: no-load speed at the knee of about 14 rad/s on 48 V with 95% modulation
    w0=D.get('spec',{}).get('noload_rad_s',14)*i; psi1=mm['lam']; Nt=VBUS/math.sqrt(3)*.95/(w0*g['p']*psi1); Nt_i=max(1,round(Nt)); out['turns_per_coil']=Nt_i; ke=g['p']*psi1*Nt_i; out['noload_knee_rad_s']=VBUS/math.sqrt(3)*.95/ke/i
    out['R_phase_20C']=N.Rk*2/3*Nt_i**2; out['L_phase_2D_H']=mm['Ls']*Nt_i**2; out['L_factor']=LF; out['L_phase_H']=LF*out['L_phase_2D_H']; out['Kt_peak']=1.5*ke; out['I_peak_A_at_60']=float(np.interp(60e6,mm['J'],mm['NI']))/Nt_i
    sync=lambda I,wm,T: abs((out['R_phase_20C']*(1+ACU*(T-20))*I+ke*wm)+1j*(g['p']*wm*out['L_phase_H']*I))
    pg=dict(src=dict(tag='computed',**{'from':'analysis/thermal/duty.py: FE torque curve and losses, five-node heat network, measured human walking data scaled to 60 kg'}),cycles={})
    cyc=dict(walk=gait.walk(),squat=gait.squat(),run=gait.walk(gait='run'),squat30=gait.squat(load=30.)); names=dict(walk='Walking',squat='Squatting',run='Running',squat30='Squatting with 30 kg')
    for k,c in cyc.items():
        e=N.losses(c['tq'],c['w'],80.,NIof,pf(1.),eff,drag,Jm,c['acc']); nr=float(np.sqrt((e['NI']**2).mean())); e=N.losses(c['tq'],c['w'],80.,NIof,pf(nr),eff,drag,Jm,c['acc'])
        mean=dict(cu20=float((N.Rk*e['NI']**2).mean()),fe=float(e['fe'].mean()),mag=float(e['mag'].mean()),gear=float(e['gear'].mean())); T=N.steady(mean); ok=T[0]<155
        # one settled cycle: integrate the ripple on top
        n=len(c['t']); dt=c['T']/n; x=T.copy(); hist=[]
        for rep in range(3):
            for j in range(n):
                q=np.array([N.Rk*e['NI'][j]**2*(1+ACU*(x[0]-20)),e['fe'][j],N.p['Tamb']/N.R['ha'],e['mag'][j],e['gear'][j]]); x=x+dt*(N.G@x+q)/N.C
                if rep==2: hist.append(x.copy())
        hist=np.array(hist); xs=np.full(5,25.); ts=[];lg=[]; dtl=2.; 
        A=np.eye(5)-dtl*N.G/N.C[:,None]
        for j in range(2700):
            q=np.array([mean['cu20']*(1+ACU*(xs[0]-20)),mean['fe'],N.p['Tamb']/N.R['ha'],mean['mag'],mean['gear']]); xs=np.linalg.solve(A,xs+dtl*q/N.C)
            if j%60==0: ts.append((j+1)*dtl);lg.append(xs.copy())
        lg=np.array(lg); I=e['NI']*np.sign(e['tm'])/Nt_i; V=np.array([sync(a,w*i,T[0]) for a,w in zip(abs(I),abs(c['w']))]).max()/(VBUS/math.sqrt(3))
        out['cases'][k]=dict(T_rms=float(np.sqrt((c['tq']**2).mean())),T_peak=float(c['tq'].max()),loss_W=dict(mean,cu=mean['cu20']*(1+ACU*(T[0]-20)),total=float(mean['cu20']*(1+ACU*(T[0]-20))+mean['fe']+mean['mag']+mean['gear'])),steady_C=dict(zip(['winding','stator','housing','magnet','gear'],T.round(1).tolist())),within_limits=bool(ok and T[3]<100),voltage_use=float(V),src=c['src'])
        r=lambda a,d=2: [round(float(v),d) for v in a[::2]]
        if k in('walk','squat','run'): pg['cycles'][k]=dict(name=names[k],period_s=c['T'],src=dict(tag='computed',**{'from':c['src']}),t=r(c['t'],4),angle_deg=r(np.degrees(c['ang'])),speed_rpm=r(c['w']*30/np.pi),torque_Nm=r(c['tq']),motor_torque_Nm=r(e['tm'],3),current_A=r(I),winding_C=r(hist[:,0]),magnet_C=r(hist[:,3]),housing_C=r(hist[:,2]),long=dict(t_s=ts,winding_C=r(np.repeat(lg[:,0],2)),magnet_C=r(np.repeat(lg[:,3],2)),housing_C=r(np.repeat(lg[:,2],2))))
    # peak hold from settled walking
    w=out['cases']['walk']['steady_C']; out['peak_hold']=[]; Tgt=D.get('spec',{}).get('torque_Nm',140.); TW=Tgt*KD/KDW   # TW: current that still gives the target torque if our worst blind error is the true one
    for start,x0 in(('cold 25 C',np.full(5,25.)),*((f'settled {n}',np.array(list(out['cases'][k]['steady_C'].values()))) for k,n in(('squat','squatting'),('run','running'),('walk','walking')))):
        for Tq in (*D.get('spec',{}).get('hold_Nm',(100.,120.,145.,160.)),TW):
            NI=float(NIof(Tq/i/eff)); x=x0.copy(); t=0
            while x[0]<155 and t<120: x=x+.02*(N.G@x+np.array([N.Rk*NI**2*(1+ACU*(x[0]-20)),0,N.p['Tamb']/N.R['ha'],0,0]))/N.C; t+=.02
            out['peak_hold'].append(dict(start=start,T_out=Tq,seconds_to_155C=round(t,1),I_A=NI/Nt_i,J=float(NI/math.sqrt(2)/(coil(g,L)['As']*N.ff)/1e6),copper_W=float(N.Rk*NI**2*(1+ACU*(100-20)))))
    out['worst_case_140']=dict(T_out=Tgt,torque_error=KDW,**{k:v for k,v in next(p for p in out['peak_hold'] if p['T_out']==TW and p['start']=='settled walking').items() if k!='T_out'}); out['worst_case_hold_s']={p['start']:p['seconds_to_155C'] for p in out['peak_hold'] if p['T_out']==TW}; out['peak_hold']=[p for p in out['peak_hold'] if p['T_out']!=TW]
    out['mount']=[]
    for rha in(1.0,1.5,2.5,4.2):                       # None = no steady temperature below 200 C: it must rest
        N2=Net(D,dict(housing=housing_kg(D)),p=dict(Rha=rha)); out['mount'].append(dict(Rha_K_per_W=rha,**{k:(round(t,1) if 0<t<200 else None) for k,t in ((k,float(N2.steady({a:c['loss_W'][a] for a in('cu20','fe','mag','gear')})[0])) for k,c in out['cases'].items())}))
    # continuous torque at stall-ish slow speed: winding 125 C
    lo,hi=1.,1.5*peakT*i
    for _ in range(40):
        md=(lo+hi)/2; NI=float(NIof(md/i/eff)); lo,hi=(md,hi) if N.steady(dict(cu20=N.Rk*NI**2,fe=0,mag=0,gear=0))[0]<125 else (lo,md)
    out['continuous_Nm_125C']=lo
    json.dump(out,open((os.environ.get('KNEE_OUT') or H)+'/duty.json','w'),indent=1,default=float)
    # tooth stress over the cycle from the gear engineer's factors (analysis/gear/winner_check.json): worst gear of each stage
    try:
        F=json.load(open((os.environ.get('KNEE_GEAR_CHECK') or H+'/../gear/winner_check.json')))['stress_factors']
        for c in pg['cycles'].values():
            T=np.abs(np.array(c['torque_Nm'])); X={k:T+np.minimum(T,F[k]['T0_Nm']) for k in('stage1','stage2')}   # below T0 the offset is scaled down to zero load
            c['stress_MPa']={k:[round(float(v),1) for v in max(F[k][x] for x in('sun_root','planet_root','ring_root'))*X[k]] for k in X}
            c['contact_MPa']={k:[round(float(v)) for v in F[k]['sun_flank']*np.sqrt(X[k])] for k in X}
    except Exception as e: print('no tooth stress:',e)
    pg['limits']=dict(winding_C=155,magnet_C=100)
    json.dump(pg,open((os.environ.get('KNEE_OUT') or H+'/../../page/data')+'/gait.json','w'),separators=(',',':'),default=float); return out
if __name__=='__main__':
    o=main(); 
    for k in('end_factor','peak_motor_Nm_at_60','peak_output_solver','peak_output_claimed','J_reflected','turns_per_coil','noload_knee_rad_s','R_phase_20C','L_phase_H','Kt_peak','I_peak_A_at_60','pfe_1kHz','pmag_1kHz','continuous_Nm_125C','R'): print(k,o[k])
    for k,c in o['cases'].items(): print(k,c['steady_C'],{a:round(b,1) for a,b in c['loss_W'].items()},'V %.2f'%c['voltage_use'])
    for p in o['peak_hold']+o['mount']: print(p)
