"""Predict published motors with one fixed rule set. RULES WERE FIXED BEFORE THE FIRST COMPARISON (see git log and decisions.jsonl).
Where a dimension is published or measured it is used. Where it is not, the same rule fills it for every motor:
  slots 18 for 10 pole pairs, 27 for 15;  bore = 0.725 x stator OD (the two TQ sizes that print it give .725 and .726)
  gap .52 mm at 85 mm OD, .25 at 50, linear between, .6 at 115;  magnet thickness 2.8 mm x OD/85;  magnet width/pole pitch .81
  rotor ring = whatever is left to the published rotor bore; tooth body .45 of slot pitch at bore; yoke .55 of tooth body
  slot opening .32 of slot pitch (photo);  tip .012 x OD + equal taper;  copper fill .45;  M270 lamination, kf .95;  mild steel ring
  magnets 1.35 T at 20 C (N45-class typical), blocks magnetised parallel;  stack = magnet length (maxon STEP) or the number in the TQ name
2D solve, no end-effect correction in the headline column. Turns: not published, so only turn-independent quantities are judged.
REPAIRED 2026-12-24, after the first comparison: the torque constant was read from a torque at small current at 3 rotor positions, which all fall on the same phase of the
cogging, so mesh torque leaked into it (-13 to +5%). It now comes from the no-load flux, and torque is averaged over 4 positions. The rules above did not change."""
import json,sys,os,math; import numpy as np
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../analysis/em')
from motor import *
D=json.load(open(H+'/datasheets.json')); D=D if isinstance(D,list) else D['motors']
def get(d,*k):
    for x in k:
        d=d.get(x) if isinstance(d,dict) else None
        if d is None: return None
    return d
def geo(d,bt=1.):
    dm=d['dimensions']; od=dm['stator_od_m']; p=d['layout']['pole_pairs']; c=d.get('internals_from_cad') or {}; ph=d.get('internals_from_photo') or {}
    src=[]; Q=18 if p==10 else 27
    Rsi=c.get('stator_bore_radius_m') or (get(d,'dimensions','stator_bore_m') or .725*od)/2
    g=c.get('mechanical_gap_m') or (np.interp(od,[.05,.085,.115],[.25e-3,.52e-3,.60e-3]) if d['maker'][:2]=='TQ' else .36e-3)
    if c.get('magnet_top_radius_m') and not c.get('mechanical_gap_m'): g=Rsi-c['magnet_top_radius_m']
    hm=c.get('magnet_thickness_centre_m') or 2.8e-3*od/.085
    w=c.get('magnet_width_m'); al=min(.95,w/(np.pi*(Rsi-g-hm/2)/p)) if w else .81
    rb=(dm.get('rotor_bore_m') or 2*(c.get('rotor_ring_inner_radius_m') or (Rsi-g-hm-2.5e-3)))/2
    tp=2*np.pi*Rsi/Q; b=.45*tp*bt; tip=.012*od
    G=dict(Q=Q,p=p,outrunner=0,Rso=od/2,Rsi=Rsi,g=g,hm=hm,hry=max(.8e-3,Rsi-g-hm-rb),hsy=.55*b,bt=b,bo=.32*tp,ht=tip*.7,ht2=tip*.7,alpha=al,mag='parallel')
    L=c.get('magnet_length_m')
    if not L:
        import re; m=re.search(r'x(\d+)',d['id']); L=float(m.group(1))*1e-3 if m else None
    return {k:(float(v) if isinstance(v,(float,np.floating)) else v) for k,v in G.items()},L
FF_=.45
def section(a):
    """One cross-section per metre: torque curve, synchronous inductance per turn squared, cogging if someone published it."""
    g,docog=a; m=Machine(g,stat='M270',rot='1018',Br=1.35,h=1.0,tol=1e-3); m.find_d(); As=coil(g,.01)['As']
    NI=np.array([2,6,12,20,30,45,65,95])*1e6*As*FF_*math.sqrt(2); T=np.array([m.torque(x,npos=4)[0] for x in NI]); k=1.5*g['p']*m.lam0
    r=m.solve(0,m.currents(0,NI[0]),tol=1e-6); s0=m.solve(0,(0,0,0),tol=1e-6); dl=r['lam']-s0['lam']; I=m.currents(0,NI[0]); Ls=float(dl@I/(I@I))
    cog=cogging(g,h=1.,ha=.3,nlay=2,stat='M270',rot='1018',Br=1.35)[0] if docog else None
    print('done',g['Q'],g['p'],round(g['Rso']*2e3),round(g['bt']*1e3,2),flush=True); return NI,T,Ls,cog,k
def finish(i,bt,g,L,sec):
    d=D[i]; NI,T1,Ls,cog,k=sec; T=T1*L; k0=k*L; lin=T/(k0*NI); ff=FF_
    f=lambda x: float(np.interp(-x,-lin,T)) if lin.min()<x else None
    Km=km(g,L,k0/L,ff); Rth=get(d,'thermal','Rth_winding_housing_K_per_W'); Tc=None
    if Rth and get(d,'thermal','Rth_housing_ambient_K_per_W'):
        Rt=Rth+d['thermal']['Rth_housing_ambient_K_per_W']; tw=d['thermal']['max_winding_C']; Tc=Km*math.sqrt((tw-25)/Rt/(1+ACU*(tw-20)))*.95
    ma=masses(g,L,ff,'M270','1018')
    return dict(i=i,bt=bt,g=g,L=L,Km=Km,T20=f(.8),T30=f(.7),LK=2*Ls*L/k0**2,Tcont=Tc,cog=cog*L if cog else None,mass=ma['total'],J=ma['J'],curve=[NI.tolist(),T.tolist(),lin.tolist()],k0=k0)
def main():
    ids=[i for i,d in enumerate(D) if 'QDD' not in d['id'] and geo(d)[1]]; jobs=[(i,b,*geo(D[i],b)) for i in ids for b in(1.,.8,1.2)]
    kk=lambda g: json.dumps(g,sort_keys=True); has=lambda i: isinstance(D[i].get('cogging_torque_Nm'),dict) and D[i]['cogging_torque_Nm'].get('value')
    U={}
    for i,b,g,L in jobs: k=kk(g); U[k]=(g,bool((U.get(k) or (0,0))[1] or (b==1. and has(i))))
    print(len(jobs),'cases',len(U),'distinct sections',flush=True)
    with ProcessPoolExecutor(int(os.environ.get('NP',5))) as ex: S=dict(zip(U,ex.map(section,U.values())))
    R=[finish(i,b,g,L,S[kk(g)]) for i,b,g,L in jobs]
    out=[]
    for i in ids:
        d=D[i]; q={r['bt']:r for r in R if r['i']==i}; n=q[1.]; e=d.get('electrical_star_serial') or {}; f=d.get('electrical_foc') or {}; c=d.get('electrical_catalogue') or {}
        kt=e.get('kt_Nm_per_A_peak_phase') or f.get('kt_Nm_per_A_peak_phase_computed'); LL=e.get('L_line_line_H') or c.get('L_line_line_H'); tq=d['torque']
        pub=dict(Km=e.get('motor_constant_Nm_per_sqrtW_20C') or f.get('motor_constant_Nm_per_sqrtW'),T20=tq.get('peak_Nm') if 'peak_Nm' in tq else None,T30=tq.get('peak_30pct_linearity_Nm'),
          LK=LL/kt**2 if LL and kt else None,cog=(d.get('cogging_torque_Nm') or {}).get('value') if isinstance(d.get('cogging_torque_Nm'),dict) else None,
          Tcont=tq.get('continuous_FOC_with_heat_sink_Nm') if n['Tcont'] else None,mass=(d['mass'].get('kit_kg') or d['mass'].get('for_integration_kg')),J=(d.get('rotor_inertia_kgm2') or {}).get('value'))
        row=dict(id=d['id'],L=n['L'],geo=n['g'],curve=n['curve'],k0=n['k0'],turns_from_kt=kt/n['k0'] if kt else None)
        for k,v in pub.items():
            b=[q[x][k] for x in(.8,1.2) if q[x][k]] ; pr=n[k]
            row[k]=dict(published=v,predicted=pr,error_pct=round(100*(pr/v-1),1) if v and pr else None,band_pct=[round(100*(min(b+[pr])/v-1),1),round(100*(max(b+[pr])/v-1),1)] if v and pr and b else None)
        # saturation curve error against digitised points, turns taken from kt
        tc=d.get('torque_current_curve')
        if tc and kt:
            NN=kt/n['k0']; f=lambda q: np.interp(q,[0]+n['curve'][0],[0]+n['curve'][1]); x=np.array(tc['i_A_peak'])
            for _ in range(4): NN*=kt*x[0]/f(x[0]*NN)      # TQ defines kt at rated current, the first point
            y=f(x*NN); row['sat_curve']=dict(i=tc['i_A_peak'],measured=tc['T_Nm'],predicted=y.round(3).tolist(),max_err_pct=round(float(100*np.abs(y/np.array(tc['T_Nm'])-1).max()),1))
        out.append(row)
    fn=sys.argv[1] if len(sys.argv)>1 else H+'/errors.json'; json.dump(out,open(fn,'w'),indent=1)
    K=['Km','T20','T30','LK','cog','Tcont','mass','J']; print('motor'.ljust(24),*[k.rjust(7) for k in K],' satcurve')
    for r in out: print(r['id'].ljust(24),*[str(r[k]['error_pct']).rjust(7) for k in K],r.get('sat_curve',{}).get('max_err_pct'),r['Km']['band_pct'])
if __name__=="__main__": main()
