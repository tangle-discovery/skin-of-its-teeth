"""Recompute the headline numbers from source and compare them with headline.json. usage: check.py [name ...] [--write]
Each check runs in its own process so check.sh can run them side by side."""
import sys,os,json,math; R=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[R+'/analysis/em',R+'/analysis/thermal',R+'/analysis/search',R+'/validation',R+'/tolerances']
D=json.load(open(R+'/design.json')); g=D['motor']['g']
def torque():
    from motor import Machine,Temp,coil; from swarm import BR20; o={}
    from duty import endf,press; import numpy as np
    m=Machine(g,stat=D['motor']['stat'],rot=D['motor']['rot'],Br=Temp.Br(BR20[D['motor']['mg']],80.),kfr=1.0,tol=1e-4); m.find_d(); As=coil(g,.01)['As']; L=D['motor']['L']
    k=L*endf(L)*D['gear']['ratio']*float(D['gear']['pareto_row']['eff_fwd']); t=m.torque(60e6*As*D['motor']['fill']*math.sqrt(2),npos=4)[0]*k*float(press(D,np.array([60e6]))[0])      # press on the stator and the published iron table, as in duty.py
    return dict(solver_peak_Nm=t,claimed_peak_Nm=.87*t,worst_case_peak_Nm=.83*t)
def demag():
    from motor import Machine,Temp,coil,demag_field; from swarm import BR20; from system import knee
    mg=D['motor']['mg']; m=Machine(g,stat=D['motor']['stat'],rot=D['motor']['rot'],Br=Temp.Br(BR20[mg],100.),kfr=1.0,tol=1e-4); m.find_d(); NI=60e6*coil(g,.01)['As']*D['motor']['fill']*math.sqrt(2)
    s0=m.solve(0,(0,0,0)); I=m.currents(0,50.); L1=float((m.solve(0,I)['lam']-s0['lam'])@I/(I@I)); NIsc=m.lam0/L1   # steady three-phase short: current that cancels the magnets, on the -d axis
    return dict(magnet_lowest_B_100C_T=demag_field(m,NI,npos=3),knee_100C_T=float(knee(mg,100.)),short_circuit_NI_over_peak_NI=NIsc/NI,magnet_lowest_B_short_circuit_100C_T=demag_field(m,NIsc,npos=2,gamma=math.pi/2))
def heat():
    import duty; duty.H=duty.H; o=json.load(open(R+'/analysis/thermal/duty.json')); mm=duty.motor_model(D,full=False)
    from network import Net; N=Net(D); import numpy as np
    i=D['gear']['ratio'];eff=float(D['gear']['pareto_row']['eff_fwd']); NI=float(np.interp(145/i/eff,np.append(0,mm['T']*duty.KD),np.append(0,mm['NI']))); x=np.array(list(o['cases']['walk']['steady_C'].values())); t=0
    while x[0]<155 and t<120: x=x+.02*(N.G@x+np.array([N.Rk*NI**2*(1+.00393*(x[0]-20)),0,N.p['Tamb']/N.R['ha'],0,0]))/N.C; t+=.02
    return dict(hold_145Nm_from_walking_s=t,squat_winding_C=o['cases']['squat']['steady_C']['winding'])
def blind():
    from predict import section,geo,finish,D as MD; r=[]
    for want in('ILM70x18','ILM85x26','EC frameless DT 85 L'):
        i=[k for k,d in enumerate(MD) if d['id']==want][0]; gg,L=geo(MD[i]); f=finish(i,1.,gg,L,section((gg,False))); d=MD[i]; pub=(d.get('electrical_star_serial') or {}).get('motor_constant_Nm_per_sqrtW_20C') or d['electrical_foc']['motor_constant_Nm_per_sqrtW']; r.append(100*(f['Km']/pub-1))
    return {f'blind_Km_error_{n}_pct':v for n,v in zip(('ILM70x18','ILM85x26','DT85L'),r)}
def mass():
    p=R+'/cad/out/masses.json'; m=json.load(open(p)); return dict(cad_mass_g=m['total_g'],length_mm=m['length_mm'],diameter_mm=m['diameter_mm'])
ALL=dict(torque=torque,demag=demag,heat=heat,blind=blind,mass=mass); TOL=dict(blind=.0)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x in ALL] or list(ALL); F=R+'/headline.json'; H=json.load(open(F)) if os.path.exists(F) else {}; bad=0
    for n in a:
        for k,v in ALL[n]().items():
            if '--write' in sys.argv: H[k]=round(float(v),4); print('wrote',k,H[k]); continue
            ref=H.get(k); tol=max(.02*abs(ref),.5 if 'pct' in k else .3 if k.endswith('_s') or k.endswith('_C') else .004) if ref is not None else 0; ok=ref is not None and abs(v-ref)<=tol; bad+=not ok; print('ok   ' if ok else 'DRIFT',k,'now %.4g'%v,'headline',ref)
    if '--write' in sys.argv: json.dump(H,open(F,'w'),indent=1)
    sys.exit(bad>0)
