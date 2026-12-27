"""Second half of remix.py: choose, check everything, draw, report. Called by remix.py; every number comes from the same scripts the main design uses."""
import os,sys,json,math,time,csv,subprocess,traceback,shutil,html
def cpu(): t=os.times(); return t[0]+t[1]+t[2]+t[3]   # processor seconds of this process and finished children
import numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__)); KD,KDW=.87,.83
class Checks(list):
    def add(s,group,name,value,limit,ok,unit='',src='',hint='',info=False): s.append(dict(group=group,name=name,value=value,limit=limit,ok=None if info else bool(ok),unit=unit,src=src,hint=hint))
def choose(s,E,O,R,D,margin=0.):
    """Every motor x gear row, best score first, then the real packing (cad Layout: length, diameter, clearances) and the real wire (round strands in the slot). First row that passes all wins."""
    import numpy as np, system as S, drive, actuator as cad; from motor import coil
    keep=S.C['len_mm']; S.C['len_mm']=s['length']*1.12; A,G=S.combine(D,Jpk=(30.,35.,40.,45.,50.,55.,s['copper_limit'])); S.C['len_mm']=keep
    if not len(A): return None,[]
    sc=A[:,4]+s['w_heat']*A[:,6]+s['w_cost']*A[:,8]+s['w_len']*A[:,7]; n={}; tried=[]; best=None
    for j in np.argsort(sc):
        x=A[j]; k=int(x[0])
        if n.get(k,0)>=8: continue
        n[k]=n.get(k,0)+1; v=design(s,E,D[k],G[int(x[1])],x,S); v['envelope_mm']['l_max']=s['length']-margin; g=v['motor']['g']; L=v['motor']['L']
        Nt=max(1,round(48/math.sqrt(3)*.95/(s['speed']*v['gear']['ratio']*g['p']*D[k]['r']['lam']*L*S.endfac(L*1e3)))); W=[w for w in drive.strands(v,Nt)[0] if w['passes_opening']]; fill=max([w['copper_fill'] for w in W],default=.01)
        Jr=x[2]*S.FF/fill; v['motor']['fill']=round(min(fill,.60),4); P=[]
        if Jr>s['copper_limit']*1.005: P.append(f'copper at {Jr:.0f} A/mm2 with wire that fits the slot, limit {s["copper_limit"]:g}')
        P+=v['gear'].get('weak',[])
        try: l=cad.Layout(v); P+=l.problems(); size=(2*l.OD,l.len)
        except Exception as e: P.append('layout: '+repr(e)[:90]); size=(0,99)
        bad=len(P)*1000+max(0,Jr/s['copper_limit']-1)*3000+max(0,size[1]-s['length']+margin)*100; tried.append(P)
        v['search_estimate'].update(copper_at_peak_with_real_wire=Jr); v['packing']=dict(diameter_mm=size[0],length_mm=size[1],problems=P)
        if not P: return v,tried
        if best is None or bad<best[0]: best=(bad,v)
        if len(tried)>=1500: break
    return best[1],tried
RIMS={}; TEETH={}
def post(q,pin):
    """Cross-section of one of the wedges that join the two plates of carrier 2, mm2, from the same rules as cad/actuator.py (rcore, frame); 18.6 on our machine."""
    import numpy as np; m,a,n=q['m_mm'],q['a_mm'],q['n']; k=q['xs']+q['xp']-(a/m-(q['zs']+q['zp'])/2); rp=m*(q['zp']/2+q['xp']+1-k); rar=m*(q['zr']/2+q['xr']-1); Rc=min(a+pin/2+2,rar-.4); h=math.pi/n
    rc=next((x for x in np.arange(.84*a,1.3*a,.05) if math.hypot(a-x*math.cos(h),x*math.sin(h))-rp-.55>=.75),.84*a)
    r,t=np.meshgrid(np.linspace(rc,Rc,200),np.linspace(0,h,300)); free=(np.hypot(r*np.cos(t)-a,r*np.sin(t))>rp+.55)&~((r>a)&(t<rp/a*.985)); return float((r*free).mean()*(Rc-rc)*h*2)
LEAN2=dict(al=11.7,ti=9.3)          # um at 145 N·m on our machine, stage 2 carrier in 7075 and in Ti-6Al-4V (analysis/gear/carrier_solid.py: 10.8 and 8.4, plus 0.9 of bearing rocking)
def lean(V):
    """How far the planet pins lean over the face at peak torque, um, both stages. Solved on our carriers (winner.TILT, LEAN2), scaled here, not solved for this carrier.
    Stage 1: up with the pin force, never down (its number comes from a plain-plate model). Stage 2, solved on the real solid: with the pin force, and up again where the wedges between its plates are thin for their length."""
    import winner; g=V['gear']['stages']; T=V['loads']['peak_Nm']; i2=1+g[1]['zr']/g[1]['zs']; F=(T/i2/(g[0]['n']*g[0]['a_mm']*1e-3),T/(g[1]['n']*g[1]['a_mm']*1e-3)); w=post(g[1],float(str(V['gear']['pareto_row']['pin_mm']).split('/')[1]))
    return [round(max(4.,winner.TILT0[0])*max(1.,F[0]/835.),2),round(LEAN2['ti' if 'Ti' in V['gear'].get('carrier2','') else 'al']*F[1]/1492.*max(1.,g[1]['b_mm']/10.5*18.6/w),2)]          # 835 and 1492 N, 10.5 mm face, 18.6 mm2: our machine at 145 N·m
def taper(V):
    """Lead taper to grind on the second planets, um per flank, rear end thicker: 0.85 of the lean, as on our machine (10 for 11.7), in whole um. None below 4 um of lean, which is less than the lead error we assume anyway."""
    z=lean(V)[1]; return round(.85*z) if z>=4 else 0
def lay(st,V):
    for q,a,t in zip(st,lean(V),(0.,float(taper(V)))): q['tilt']=a; q['taper']=t
    return st
def rimmod():
    sys.path.append(ROOT+'/analysis/gear') if ROOT+'/analysis/gear' not in sys.path else None; import winner
    if not hasattr(winner,'TILT0'): winner.TILT0=tuple(winner.TILT)
    import rim; return rim
def teeth(C,W,st):
    """What analysis/gear/winner_check.py will say about this gear pair, so that a pair that fails there is not chosen here. gears.py sizes with an older, smaller carrier lean."""
    o=[]; T=W.T_PEAK; c=C.check(st,C.W1()); lim=dict(sun_SF=1.4,planet_SF=1.4,ring_SF=1.4,sun_SH=1.,ring_SH=1.,planet_SH=1.)
    for x in st:
        a,b=C.static(x,T),C.static(x,2*T); d=c[x['name']]; m=min([a[k]/l for k,l in lim.items() if k in a]+[b[k] for k in lim if k in b]+[d[k]/l for k,l in lim.items() if k in d]+[d['needle_s0_peak']/1.5,d['needle_L10_over_need']])
        if m<1.002: o.append(f"{x['name']} teeth or needles reach {m:.2f} of the safety wanted")
    return o
def rims(V):
    """Steel outside the tooth roots of both rings, mm: the larger of the sizing floor and the bending-fatigue rule of analysis/gear/rim.py. Ring theory fitted to finite-element points of one 80 mm machine."""
    k=json.dumps([V['gear']['stages'],V['loads']]); 
    if k not in RIMS:
        import tempfile; rim=rimmod(); z=lean(V)
        with tempfile.NamedTemporaryFile('w',suffix='.json',delete=False) as f: json.dump(V,f,default=float)
        st=lay(rim.stages(['--design',f.name]),V); os.unlink(f.name); RIMS[k]=[math.ceil(10*max(1.6,3.2*q['m_mm'],rim.rim_min(st,i,tilt=z[i]) or 0)-1e-6)/10 for i,q in enumerate(V['gear']['stages'])]; TEETH[k]=teeth(rim.C,rim.W,st)
    return RIMS[k]
def rimcheck(O,C):
    rim=rimmod(); V=json.load(open(O+'/design.json')); z=lean(V); st=lay(rim.stages(['--design',O+'/design.json']),V); t2=st[1]['taper']; T=rim.W.T_PEAK; src='remix_checks.py lean(): '+f"{LEAN2['ti' if 'Ti' in V['gear'].get('carrier2','') else 'al']}"+' um on our machine, scaled by pin force and by the wedges between the plates; not solved for this carrier'
    C.add('Gears','Stage 2, lean of the planet pins over the face at the peak',z[1],'-',True,'um',src,info=True)
    if t2: C.add('Gears','Stage 2, taper to grind on the planets against that lean, rear end thicker',t2,'-',True,'um',src+'. Every check of stage 2 counts on this taper',info=True)
    C.add('Gears','Stage 2, fatigue at the pin holes of the carrier','not checked','-',True,'','not computed for a remix. Our own knee in 7075 had a fatigue safety of only 0.83 in running, so it went to Ti-6Al-4V: analysis/gear/pin_hole.py',info=True)
    x=rim.C.static(dict(st[1],taper=0.),2*T); C.add('Gears',f'Stage 2, one landing at twice the peak with no taper (1 wanted, not required)' if t2 else 'Stage 2, landing, no taper needed',min(x[k] for k in('sun_SF','planet_SF','ring_SF','sun_SH','ring_SH')),1.,True,'safety','analysis/gear/winner_check.py static()',info=True)
    for i,q in enumerate(V['gear']['stages']):
        r=rim.rim_check(st,i,q['rim_mm'],tilt=z[i]); a='analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean '+f'{z[i]:.1f} um'+' scaled from our machine, not solved for this one'+('; OUTSIDE that range in '+', '.join(r['outside_fit']) if r['outside_fit'] else ''); h=f'The ring bends between planets. Thicker wall: gear.stages[{i}].rim_mm; needs a larger --diameter.'
        for key,n,l in(('SF_honest',f'wall {q["rim_mm"]:g} mm, bending fatigue at the root as planets pass',1.4),('SF_shock_static_honest','same, one landing at twice the peak',1.)): x=float(r[key]); C.add('Gears',f'Ring {i+1}, {n}',x,l,x>=l,'safety',a,h)
        C.add('Gears',f'Ring {i+1}, fatigue if it only ever runs (1.4 wanted, not required)',float(r['SF_run_honest']),1.4,True,'safety',a,info=True); C.add('Gears',f'Ring {i+1}, fatigue with the pessimistic load share',float(r['SF_bound']),1.4,True,'safety',a,info=True)
def design(s,E,d,r,x,S):
    zz=[[int(t[1:]) for t in p.split()] for p in r['teeth'].split(' / ')]; q=lambda k:[float(t) for t in str(r[k]).split('/')]; L=math.ceil(x[3]*10)/1e4
    st=[dict(zs=z[0],zp=z[1],zr=z[2],n=int(q('planets')[k]),m_mm=q('module_mm')[k],b_mm=q('face_mm')[k],a_mm=q('centre_mm')[k],xs=q('x_sun')[k],xp=q('x_planet')[k],xr=q('x_ring')[k]) for k,z in enumerate(zz)]
    V=dict(version='remix-'+os.path.basename(s['out']),note='Made by remix.py. Lengths in metres unless the key says mm.',spec=dict(s,torque_Nm=s['torque'],noload_rad_s=s['speed'],hold_Nm=[round(s['torque']*k,1) for k in(.7,.85,1.,1.1)]),
      loads=dict(peak_Nm=s['torque'],shock_Nm=2*s['torque'],radial_N=s['radial_N'],tilt_Nm=s['tilt_Nm']),motor=dict(design_id=d['id'],g={k:(round(v,6) if isinstance(v,float) else v) for k,v in d['g'].items()},stat=d['stat'],rot=d['rot'],mg=d['mg'],fill=S.FF,L=round(L,4)),
      gear=dict(type='two_stage_planetary',ratio=round((1+zz[0][2]/zz[0][0])*(1+zz[1][2]/zz[1][0]),4),stages=st,pareto_row=dict(r),mass_g=float(r['mass_g'])),envelope_mm=dict(d=s['diameter'],l=round(float(x[7]),1),l_max=s['length']),search_estimate=dict(zip(S.COLS[2:],map(float,x[2:]))))
    g0=[q['b_mm'] for q in st]
    for _ in range(9):                                      # gears.py sizes with its own, older load rule: where the final check says no, widen that stage by 0.5 mm until it says yes
        k=json.dumps([V['gear']['stages'],V['loads']]); w_=rims(V); weak=TEETH.get(k,[]); thin=[q for i,q in enumerate(st) if any(t.startswith(f'stage{i+1} ') for t in weak)]
        if not thin or _==8: break
        for q in thin: q['b_mm']+=.5
    if [q['b_mm'] for q in st]!=g0:
        pin=[float(t)+2*float(u) for t,u in zip(str(r['pin_mm']).split('/'),str(r['needle_mm']).split('/'))]
        dm=sum((q['b_mm']-b)*7.85e-3*math.pi/4*(.7*(q['m_mm']*q['zs'])**2+q['n']*((q['m_mm']*q['zp'])**2-p*p)+4*q['m_mm']*q['zr']*(w+1.25*q['m_mm'])) for q,b,p,w in zip(st,g0,pin,w_))
        V['gear']['mass_g']+=dm; V['search_estimate']['mass_g']=V['search_estimate'].get('mass_g',0)+dm; V['gear']['pareto_row'].update(face_mm='/'.join(f"{q['b_mm']:g}" for q in st),mass_g=str(round(V['gear']['mass_g'],1))); V['gear']['widened_mm']=[round(q['b_mm']-b,2) for q,b in zip(st,g0)]
    for q,w in zip(st,w_): q['rim_mm']=w
    if weak: V['gear']['weak']=weak
    V['gear']['planet2_taper_um']=taper(V)
    return V
def settle(s,V,R):
    """Magnet grade that survives a phase short at 100 C, then the stack that still gives the torque at the worst blind error. Same method as analysis/search/finalize.py. Returns how much longer the stack became, mm."""
    from motor import Machine,Temp,coil,demag_field; from swarm import BR20; from system import knee; from duty import endf,press; import numpy as np
    m=V['motor']; g=m['g']; NI=s['copper_limit']*1e6*coil(g,.01)['As']*m['fill']*math.sqrt(2); M=lambda mg,T,h: Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[mg],T),kfr=1.,tol=1e-4,h=h); m['mg_search']=m['mg']
    for mg in dict.fromkeys((m['mg'],'N48UH','N45UH')):
        a=M(mg,100.,1.); a.find_d(); s0=a.solve(0,(0,0,0)); I=a.currents(0,50.); L1=float((a.solve(0,I)['lam']-s0['lam'])@I/(I@I)); b=demag_field(a,a.lam0/L1,gamma=math.pi/2); p=demag_field(a,NI); k=float(knee(mg,100.)); m['mg']=mg; m['magnet_check']=dict(knee_100C_T=k,lowest_at_peak_T=float(p),lowest_shorted_T=float(b)); R.say(f'  magnets {mg}: knee {k:.3f} T at 100 C, lowest at peak {p:.3f}, with the phases shorted {b:.3f}')
        if min(b,p)>k+.03: break
    import drive; a=M(m['mg'],80.,.7); lam=float(a.find_d()); As=coil(g,.01)['As']; k=V['gear']['ratio']*float(V['gear']['pareto_row']['eff_fwd'])*s['safety_blind']*float(press(V,np.array([s['copper_limit']*1e6]))[0]); L=m['L']; need=s['torque']*1.02; f=m['fill']; low=1.; seen=set()
    for _ in range(6):                                      # stack, whole turns and the wire that fits depend on each other
        T=a.torque(s['copper_limit']*1e6*As*f*math.sqrt(2),npos=4)[0]
        for _ in range(8): L=need/(T*k*endf(L))
        Nt=max(1,round(48/math.sqrt(3)*.95/(s['speed']*V['gear']['ratio']*g['p']*lam*L*endf(L)))); f1=round(min(max([w['copper_fill'] for w in drive.strands(V,Nt)[0] if w['passes_opening']],default=.01),.60),4)
        if abs(f1-f)<1e-4: break
        if Nt in seen: f1=min(f1,f)                         # two turn counts chase each other: keep the poorer fill, which is safe for torque
        seen.add(Nt); f=f1
    m['fill']=f; V['search_estimate']['copper_at_peak_with_real_wire']=s['copper_limit']; R.say(f'  {Nt} turns, copper fill {f:.3f}')
    old=m['L']; m['L']=math.ceil(L*1e4)/1e4; R.say(f"  stack {old*1e3:.1f} -> {m['L']*1e3:.1f} mm on the fine mesh"); return (m['L']-old)*1e3
def script(R,O,name,path,*args,env=None,before=None):
    """Run one of the project's own check scripts on the new design. Its output is kept in log/."""
    t=time.time(); os.makedirs(O+'/log',exist_ok=True); p=subprocess.run([sys.executable,*(['-c',before+f"; import runpy; sys.argv=['{path}']; runpy.run_path({ROOT+'/'+path!r},run_name='__main__')"] if before else [ROOT+'/'+path]),*args],env=dict(os.environ,**(env or {})),capture_output=True,text=True); open(f'{O}/log/{name}.txt','w').write(p.stdout+p.stderr)
    R.say(f'{path}: '+('done' if p.returncode==0 else 'FAILED, see log/'+name+'.txt')+f' in {time.time()-t:.0f} s'); 
    if p.returncode: raise RuntimeError(f'{path} stopped: '+(p.stderr.strip().splitlines() or ['no message'])[-1][:160])
def magnets(s,O,V):
    """Finer mesh torque at peak current, and the worst magnet flux density at 100 C against the grade's knee."""
    from motor import Machine,Temp,coil,demag_field; from swarm import BR20; from system import knee,endfac
    m=V['motor']; g=m['g']; d=json.load(open(O+'/data/duty.json')); T=V['spec']['torque_Nm']/V['gear']['ratio']/float(V['gear']['pareto_row']['eff_fwd']); NI=[p for p in d['peak_hold'] if p['T_out']==V['spec']['hold_Nm'][2]][0]['I_A']*d['turns_per_coil']
    o={}
    for h in(1.,.7):
        M=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80.),h=h,tol=1e-3,kfr=1.0); o[f'T_h{h}']=float(M.torque(NI,npos=4)[0]*m['L']*endfac(m['L']*1e3))
    H=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],100.),h=.7,tol=1e-3,kfr=1.0); o.update(NI_peak=NI,B_low_100C=float(demag_field(H,NI,npos=3)),knee_100C=float(knee(m['mg'],100.)),T_needed_claimed=T,mesh_change_pct=100*(o['T_h0.7']/o['T_h1.0']-1)); json.dump(o,open(O+'/data/magnets.json','w'),indent=1); return o
def judge(s,E,O,V,C,early=False):
    """Read what the scripts wrote and hold it against the limits."""
    J=lambda n: json.load(open(O+'/data/'+n)); T=s['torque']; i=V['gear']['ratio']; g=V['motor']['g']; F=1.2
    def grp(name,f):
        try: f()
        except Exception as e: C.add(name,'not computed',str(e)[:140] or repr(e)[:140],'must run',False,src='remix_checks.py',hint='See log/ for the script that stopped. An unchecked item counts as failed.')
    def torque():
        d=J('duty.json'); m=J('magnets.json'); z=V['motor']['magnet_check']; c=d['peak_output_claimed']; w=d['peak_output_worst']; a='analysis/thermal/duty.py'; import numpy as np; q=lambda x: float(np.interp(x,d['Tm_curve']['J'],d['Tm_curve']['T'])); f=(1+min(0,m['mesh_change_pct'])/100)*q(s['copper_limit'])/q(60.)
        C.add('Torque',f'Peak torque at {s["copper_limit"]:g} A/mm2 and the worst blind error (x0.83)',w*f,T,w*f>=T,'N·m',a,'Longer stack: raise --length or --diameter, or lower --torque.'); C.add('Torque','Same at the median blind error (x0.87)',c*f,T,c*f>=T,'N·m',a,'As above.')
        C.add('Torque','Torque change on a mesh 0.7 as coarse',m['mesh_change_pct'],'within 3',abs(m['mesh_change_pct'])<3,'%','remix_checks.py magnets()','Mesh error; re-run duty.py with a smaller h.')
        C.add('Magnets','Lowest flux density in the magnets at peak current, 100 C',m['B_low_100C'],round(m['knee_100C']+.03,3),m['B_low_100C']>=m['knee_100C']+.03,'T','remix_checks.py magnets(); knee from the grade minimum, analysis/search/system.py','Thicker magnets, a higher-coercivity grade (N45UH), or lower --copper-limit.')
        C.add('Magnets','Lowest flux density with all phases shorted at speed, 100 C',z['lowest_shorted_T'],round(z['knee_100C_T']+.03,3),z['lowest_shorted_T']>=z['knee_100C_T']+.03,'T','remix_checks.py settle(), same method as analysis/search/finalize.py','Thicker magnets: raise MAKE["hm"] in analysis/search/system.py.')
    def heat():
        d=J('duty.json')
        for k,nm in(('walk','Walking'),('squat','Squatting')):
            q=d['cases'][k]['steady_C']; C.add('Heat',nm+', winding, for ever',q['winding'],155,q['winding']<155,'C','analysis/thermal/duty.py; housing to thigh 1.5 K/W is assumed','Raise --w-heat (more copper and magnet), or lower --mass-robot.'); C.add('Heat',nm+', magnets, for ever',q['magnet'],100,q['magnet']<100,'C','analysis/thermal/duty.py','As above; or a UH magnet grade.')
        q=d['cases']['run']['steady_C']; C.add('Heat','Running, winding, for ever (not required)',q['winding'],155,q['winding']<155,'C','analysis/thermal/duty.py',info=True)
        h=[p for p in d['peak_hold'] if p['start']=='settled walking' and p['T_out']==V['spec']['hold_Nm'][2]][0]; C.add('Heat',f'Peak {T:g} N·m held from settled walking until 155 C',h['seconds_to_155C'],s['hold_s'],h['seconds_to_155C']>=s['hold_s'],'s','analysis/thermal/duty.py peak_hold','Lower --copper-limit (heavier motor), or accept a shorter peak with --hold-s.')
        z=d['worst_case_140']; C.add('Heat',f'Same {T:g} N·m held if our worst torque error (x{z["torque_error"]:g}) is the true one',z['seconds_to_155C'],s['hold_s'],z['seconds_to_155C']>=s['hold_s'] and abs(z['T_out']-T)<1e-6,'s','analysis/thermal/duty.py worst_case_140 (named after our machine, computed for this torque)','Lower --copper-limit (heavier motor), or accept a shorter peak with --hold-s.')
        C.add('Torque','Current for the peak at the worst torque error',z['I_A'],'-',True,'A','analysis/thermal/duty.py worst_case_140',info=True)
        C.add('Heat','Torque it can hold for ever at stall, winding 125 C',d['continuous_Nm_125C'],'-',True,'N·m','analysis/thermal/duty.py',info=True)
        C.add('Torque','Current for the peak',h['I_A'],'-',True,'A','analysis/thermal/duty.py; size the drive for this',info=True)
    def drive():
        d=J('duty.json'); e=J('drive.json'); C.add('Speed','No-load joint speed on 48 V',d['noload_knee_rad_s'],s['speed'],d['noload_knee_rad_s']>=.9*s['speed'],'rad/s','analysis/thermal/duty.py; whole turns, so within 10% is accepted','Turns are whole numbers: try --speed a little higher.')
        C.add('Speed','Full torque up to this joint speed',e['speed_at_full_torque_fw'],'-',True,'rad/s','analysis/em/drive.py, winding at 100 C, with field weakening',info=True)
        import gait,numpy as np; w=[x[0] for x in e['envelope']]; t=[x[2] for x in e['envelope']]
        for k,c in(('walking',gait.walk()),('squatting',gait.squat())): m=float(np.max(np.abs(c['tq'])/np.maximum(np.interp(np.abs(c['w']),w,t),1e-9))); C.add('Speed',f'Share of the torque-speed envelope used in {k}',m,1,m<=1,'','analysis/em/drive.py against analysis/thermal/gait.py','Raise --speed (fewer turns, more current) or --torque.')
        b=e['wire']; C.add('Winding','Copper fill with round wire that passes the slot opening',b['copper_fill'],round(V['motor']['fill'],3),b['copper_fill']>=V['motor']['fill']-.005,'',f"analysis/em/drive.py: {e['turns']} turns, {b['in_hand']} strands of {b['wire_mm']} mm",'A wider slot opening or another turn count (--speed).')
    def gears():
        w=J('winner_check.json'); a='analysis/gear/winner_check.py, ISO 6336 method'
        for k,n in(('stage1','Stage 1'),('stage2','Stage 2')):
            p=w['walk_squat'][k]; q=p['peak145']; h='Gears are sized for --torque and --mass-robot; delete gears.csv and re-run, or allow a larger --diameter.'
            x=min(q['sun_SF'],q['planet_SF'],q['ring_SF']); C.add('Gears',n+', tooth root at peak, highest stress %.0f MPa'%max(q['root_MPa'].values()),x,1.4,x>=1.395,'safety',a,h); x=min(q['sun_SH'],q['ring_SH']); C.add('Gears',n+', tooth flank at peak',x,1.0,x>=1,'safety',a,h)
            x=min(p['sun_SF'],p['planet_SF'],p['ring_SF']); C.add('Gears',n+', tooth root over 10 million cycles',x,1.4,x>=1.395,'safety',a,h); x=min(p['sun_SH'],p['planet_SH'],p['ring_SH']); C.add('Gears',n+', tooth flank over 10 million cycles',x,1.0,x>=1,'safety',a,h)
            C.add('Bearings',n+', planet needles at peak',p['needle_s0_peak'],1.5,p['needle_s0_peak']>=1.5,'static safety',a,h); C.add('Bearings',n+', planet needles, life over need',p['needle_L10_over_need'],1,p['needle_L10_over_need']>=1,'x',a,h); z=w['shock'][k]; x=min(z['sun_SF'],z['planet_SF'],z['ring_SF'],z['sun_SH'],z['ring_SH']); C.add('Gears',f'{n}, one landing at twice the peak ({2*T:g} N·m)',x,1.0,x>=1,'safety',a,h)
        b=w['backlash']; C.add('Tolerances','Lost motion at the output, median',b['median_arcmin'],'-',True,'arcmin',a+'; worst %.1f to %.1f'%tuple(b['worst_case_arcmin']),info=True)
    def bearing():
        r=[dict(q) for q in csv.DictReader(open(O+'/data/bearing.csv'))]; b=E['bearing']
        for q in r:
            if q['case'] in('rated peak','shock x2'): x=min(float(q['s0_solved']),float(q['s0_formula'])); C.add('Bearings',f"Output bearing, {q['case']}: {float(q['radial_N']):.0f} N and {float(q['tilt_Nm']):.0f} N·m of tilt",x,1.5 if q['case']=='rated peak' else 1.0,x>=(1.5 if q['case']=='rated peak' else 1.0),'static safety','analysis/gear/bearing.py, '+V['packing'].get('bearing','')+(' (rating ASSUMED, scaled from a neighbour size)' if V['packing'].get('assumed') else ''),'A larger --diameter takes a larger bearing; or lower --tilt-Nm / --radial-N if your joint is gentler.')
    def tol():
        t=J('tolerances.json'); q=t['gap']; a='tolerances/stack.py, assumed shop tolerances'; C.add('Tolerances','Air gap left, everything at its worst',q['worst_case_min_mm'],0.05,q['worst_case_min_mm']>=.05,'mm',a,'Larger air gap: raise MAKE["g"] in analysis/search/system.py.'); C.add('Tolerances','Air gap left, 1 in 740 machines',q['stat_min_3sigma_mm'],0.10,q['stat_min_3sigma_mm']>=.1,'mm',a,'As above.')
        x=100*t['at_knee_pp_Nm']/T; C.add('Tolerances','Cogging at the joint, peak to peak, 95% of machines',x,3,x<=3,'% of peak torque',a+'; magnets +-1% (sigma)','Another slot/pole pair, or sorted magnets.')
        C.add('Tolerances','Side pull on a rotor off centre by the worst stack',t['side_pull_N']['at_worst_ecc'],'-',True,'N',a,info=True)
    def body():
        m=json.load(open(O+'/cad/masses.json')); a='cad/actuator.py'; C.add('Size','Outside diameter',m['diameter_mm'],s['diameter'],m['diameter_mm']<=s['diameter']+.01,'mm',a,'Raise --diameter.'); C.add('Size','Length',m['length_mm'],s['length'],m['length_mm']<=s['length']+.01,'mm',a,'Raise --length, or --w-len to favour short machines.')
        C.add('Size','Mass, every part',m['total_g'],'-',True,'g',a+', volumes x density, bought parts at catalogue mass',info=True); C.add('Size','Peak torque per kilogram, at the worst blind error',T/m['total_g']*1e3,'-',True,'N·m/kg',a+'; peak for the seconds listed under Heat',info=True)
        e=V['search_estimate']['mass_g']; x=100*(m['total_g']/e-1); C.add('Size','CAD mass against the quick estimate of the search',x,'within 15',abs(x)<15,'%',a+' and analysis/search/system.py','A large gap usually means a solid that failed to build, so do not trust the mass. Look for parts with next to no volume in cad/masses.json.')
        import trimesh; q=trimesh.load(O+'/cad/page.glb').geometry; r=lambda n: float(np.hypot(*q[n].vertices[:,:2].T).max()*2) if n in q else 0.; g=2e3*V['motor']['g']['Rso']; h=r('housing'); C.add('Size','Housing solid built whole: its diameter in the CAD mesh',h,round(g,1),h>=g,'mm',a+' page.glb','The housing solid failed. Mass and section are wrong until it is repaired; change --diameter or --length slightly, or report it.')
        for p in [p for p in V['packing']['problems'] if 'static safety' not in p]: C.add('Size','Packing problem',p,'none',False,'','cad/actuator.py Layout.problems()','Change the envelope, or the clearances in cad/actuator.py Layout.')
        f=O+'/cad/clearance.json'
        rb=O+'/cad/validity.json'
        if os.path.exists(rb): z=[k for k,v in json.load(open(rb))['files'].items() if not v['valid']]; C.add('Size','STEP files the CAD kernel rejects',len(z),0,not z,'files','cad/validity.py: '+(', '.join(z) or 'none'),'The machine is not wrong, its drawing file is: another CAD program may refuse or repair it. Try a millimetre more or less of --diameter.')
        if os.path.exists(f): q=json.load(open(f)); n=q['interferences']; near=sorted({b[0] for b in q['bad_solids'] if b[2] and abs(b[1]/b[2]-1)<=.03 and ('needles' in b[0] or not b[0].startswith(('stage1.','stage2.')))}); q['bad_solids']=[b for b in q['bad_solids'] if b[0] not in near]; C.add('Size','Parts checked with a mesh 1 to 3% off in volume',len(near),'-',True,'parts','cad/check.py: '+(', '.join(near) or 'none')+'; small round bearing parts, coarse facets',info=True); u=q.get('not_checked') or []; C.add('Size','Parts left out of the interference check',len(u),0,not u,'parts','cad/check.py: '+(', '.join(str(x[0] if isinstance(x,(list,tuple)) else x) for x in u[:6]) or 'none'),'These have no watertight mesh, so nothing is known about them. Look at them in cad/actuator.step.'); C.add('Size','Parts that cut into each other, three rotor angles',len(n)+len(q['bad_solids']),0,not n and not q['bad_solids'],'pairs','cad/check.py: '+(', '.join(f"{x['a']} x {x['b']} {max(x['mm3'])} mm3" for x in n[:4]) or 'none')+(('; faulty solids: '+', '.join(str(b[0]) for b in q['bad_solids'][:4])) if q['bad_solids'] else ''),'Look at cad/clearance.json for the pair and its volume.')
        else: C.add('Size','Parts that cut into each other','not computed','0',False,src='cad/check.py',hint='See log/cadcheck.txt')
    for n,f in(('Torque',torque),('Heat',heat),('Speed',drive),('Gears',gears),('Gears',lambda: rimcheck(O,C)),('Bearings',bearing),('Tolerances',tol)): grp(n,f)
    def packed():
        q=V['packing']; a='cad/actuator.py Layout: positions of every part, before any solid is drawn'; C.add('Size','Outside diameter',q['diameter_mm'],s['diameter'],q['diameter_mm']<=s['diameter']+.01,'mm',a,'Raise --diameter.'); C.add('Size','Length',q['length_mm'],s['length'],q['length_mm']<=s['length']+.01,'mm',a,'Raise --length.')
        for p in [p for p in q['problems'] if 'static safety' not in p and not p.startswith('length')]: C.add('Size','Packing problem',p,'none',False,'',a,'Change the envelope.')
        C.add('Size','Mass, estimate',V['search_estimate']['mass_g'],'-',True,'g','analysis/search/system.py; the solids give the real sum, within about 6% on two machines',info=True); C.add('Size','Parts that cut into each other','not checked yet' if early else 'not checked (--no-cad)','-',True,src='cad/check.py',info=True)
    if s['cad'] and not early: grp('Size',body)
    else: grp('Size',packed)
def advice(s,E,O,R,D):
    """Nothing fits: say what would. Uses the solved or scaled motors, only the packing limit is relaxed."""
    import numpy as np, system as S; o=[]; rows=S.gears()[0]
    if not rows: return [f'No gear pair carries {s["torque"]:g} N·m inside a {2*E["R_ring"]:.0f} mm ring that passes the {E["bearing"][0]} bearing. Raise --diameter, or lower --torque or --mass-robot.']
    if not D: return ['No motor of the archive survives the shop floors (tooth 1.8 mm, yoke 1.2, ring 1.0, magnet 1.5, gap 0.35) at this diameter. Raise --diameter, or lower the floors in MAKE, analysis/search/system.py, if your shop is better.']
    L0,T0=S.C['len_mm'],S.C['Tout']; S.C['len_mm']=200.; A,_=S.combine(D,Jpk=(s['copper_limit'],))
    if not len(A): S.C['len_mm']=L0; return [f'No motor holds the torque with its magnets safe at 100 C at {s["copper_limit"]:g} A/mm2. Lower --torque, raise --diameter, or lower --copper-limit.']
    o.append(f'Shortest estimate at this diameter and torque: {A[:,7].min():.1f} mm. You allowed {s["length"]:g} mm. Add 2 to 4 mm for packing.'); S.C['len_mm']=L0; lo,hi=.05,1.
    for _ in range(12):
        k=(lo+hi)/2; S.C['Tout']=T0*k; lo,hi=(k,hi) if len(S.combine(D,Jpk=(s['copper_limit'],))[0]) else (lo,k)
    S.C['Tout']=T0; o.append(f'Most torque this envelope allows with these gears: about {s["torque"]*lo:.0f} N·m.'); o.append('Diameter helps most: torque per metre of motor grows with its square, and a larger bearing opens room for a larger ring gear.'); return o
PACK=('report.html','report.md','checks.json','spec.json','design.json','page.html','gears.csv','data/parts.csv','data/build.json','data/duty.json','data/drive.json','cad/masses.json','cad/clearance.json')
def pack(O,to,limit=5e6):
    """The small files of a finished remix, for the repository: refuses a machine with any FAIL and anything over 5 MB. The report's links to files left behind become plain text."""
    c=json.load(open(O+'/checks.json')); bad=[x['name'] for x in c['checks'] if x['ok'] is False]
    if bad or c['verdict'].startswith('No machine') or 'so far' in c['verdict'] or not c['spec']['cad']: sys.exit('not packed, it does not pass: '+('; '.join(bad) or c['verdict']))
    F=[f for f in PACK if os.path.exists(O+'/'+f)]+['drawings/'+f for f in sorted(os.listdir(O+'/drawings'))]; miss=[f for f in ('page.html','drawings/general-arrangement.pdf','data/parts.csv') if f not in F]; n=sum(os.path.getsize(O+'/'+f) for f in F)
    if miss or n>limit: sys.exit(f'not packed: missing {miss}, {n/1e6:.2f} MB of {limit/1e6:g} allowed')
    if os.path.exists(to) and os.listdir(to): sys.exit(to+' is not empty: move it away first')
    import re
    for f in F:
        os.makedirs(os.path.dirname(to+'/'+f),exist_ok=True)
        if not f.startswith('report.'): shutil.copy(O+'/'+f,to+'/'+f); continue
        t=open(O+'/'+f).read(); no=lambda m: m[0] if m[1] in F else m[1]+' (not kept here: run the command to make it)'
        t=re.sub(r'<a href="([^"]+)">[^<]*</a>',no,t) if f.endswith('html') else re.sub(r'(?m)(?<=^- )\[[^\]]*\]\(([^)]+)\)',no,t); open(to+'/'+f,'w').write(t)
    q=json.load(open(O+'/spec.json')); print(f'{len(F)} files, {n/1e6:.2f} MB in {to}'); return q
def tries(s,V,C):
    """One concrete thing to type for each FAIL that has one."""
    import actuator as cad,copy; up=lambda x: int(math.ceil(x-1e-6)); q=[c for c in C if c['ok'] is False]
    for c in q:
        n,v,l=c['name'],c['value'],c['limit']; t=''
        try:
            if n=='Length': t=f'too long by {v-l:.1f} mm; try --length {up(v+.5)}'
            elif n=='Outside diameter': t=f'too wide by {v-l:.1f} mm; try --diameter {up(v+.5)}'
            elif n.startswith('Peak torque at') or n.startswith('Same at'): t=f"short by {l-v:.1f} N·m; try --torque {int(s['torque']*v/l)} in the same envelope, or --length {up(s['length']+3)}"
            elif n.startswith('Output bearing, '):
                for d in range(up(s['diameter'])+1,up(s['diameter'])+41):
                    W=copy.deepcopy(V); W['envelope_mm']['d']=d; L=cad.Layout(W)
                    if L.xr_s0>=1.5: t=f"static safety {v:.2f}, needs {l:g}; try --diameter {d} (takes {L.xr.name}), or --radial-N {int(s['radial_N']*v/l)} --tilt-Nm {int(s['tilt_Nm']*v/l)} if your joint is that gentle"; break
            elif n=='No-load joint speed on 48 V': t=f"slow by {l-v:.1f} rad/s; try --speed {l*1.12:.1f}"
            elif n.startswith(('Peak ','Same ')) and 'held' in n: t=f"lasts {v:g} s, needs {l:g}; try --copper-limit {int(s['copper_limit']*math.sqrt(max(v,.3)/l)*.95)} (heavier motor)"
            elif ', for ever' in n: t=f"{v:.0f} C, limit {l:g}; try --w-heat {s['w_heat']*2:g}"
            elif n.startswith('Parts that cut'): t=c['src'].split(': ',1)[-1]+'. A clearance in cad/actuator.py, not your numbers; a millimetre more or less of --diameter may avoid it'
        except Exception: t=''
        c['try']=t or c['hint']
    return q
def show(v): return v if isinstance(v,str) else str(v) if isinstance(v,int) else f'{v:.0f}' if abs(v)>=100 else f'{v:.3g}' if abs(v)>=1 else f'{v:.3f}'
def report(s,E,O,R,V,C,st,note,times,files,early=False):
    fails=tries(s,V,C) if V else [c for c in C if c['ok'] is False]; [c.setdefault('try',c['hint']) for c in fails]; ok=sum(c['ok'] is True for c in C); T=s['torque']; name=os.path.basename(O)
    head='No machine: '+note[0].rstrip('.') if V is None else (f'{len(fails)} of {len(fails)+ok} checks FAIL' if fails else f'All {ok} checks pass')+(' so far; the solids are still being built' if early else ''); m=None
    try: m=json.load(open(O+'/cad/masses.json'))
    except Exception: pass
    I=[f'{T:g} N·m peak in {s["diameter"]:g} x {s["length"]:g} mm, {s["speed"]:g} rad/s with no load on 48 V, for a {s["mass_robot"]:g} kg robot.']
    if V:
        g=V['motor']['g']; t=V['gear']['stages']; I.append(f"Motor: {g['Q']} slots, {2*g['p']} poles, {g['mag']} {V['motor']['mg']} magnets, {V['motor']['stat']} stator, stack {V['motor']['L']*1e3:.1f} mm, {2e3*g['Rso']:.1f} mm across. Gears: {t[0]['zs']}/{t[0]['zp']}/{t[0]['zr']} x{t[0]['n']} then {t[1]['zs']}/{t[1]['zp']}/{t[1]['zr']} x{t[1]['n']}, {V['gear']['ratio']:.2f} to 1."+(f" {m['total_g']:.0f} g, {m['diameter_mm']:.1f} x {m['length_mm']:.1f} mm." if m else ''))
    I.append('Made with the rules, tables and CAD of our own machine at version '+json.load(open(ROOT+'/design.json'))['version']+', on '+time.strftime('%Y-%m-%d',time.gmtime())+'.')
    I.append(f"Search: {st.get('archive','?')} archive motors scaled, {st.get('solved',0)} solved again for this envelope ({st.get('failed',0)} did not converge)."+(f" Scaling law checked on one motor: torque off by {max(map(abs,st['similarity']['error_pct'])):.2f}%." if st.get('similarity') else ''))
    L=[f'# {name}: {head}','']+[x+'\n' for x in I]
    if note: L+=['## What to change','']+['- '+x for x in note]+['']
    if fails: L+=['## What failed','']+[f"- **FAIL {c['group']}: {c['name']}**: {show(c['value'])} {c['unit']}, limit {show(c['limit'])}. {c['try']}" for c in fails]+['']
    if C: L+=['## Every check','','| | Check | Value | Limit | Unit | From |','|---|---|---|---|---|---|']+[f"| {'info' if c['ok'] is None else 'PASS' if c['ok'] else '**FAIL**'} | {c['group']}: {c['name']} | {show(c['value'])} | {show(c['limit'])} | {c['unit']} | {c['src']} |" for c in C]+['']
    if files: L+=['## Files','']+[f'- [{f}]({f})' for f in files]+['']
    L+=['## What this does not check','','Computed only: nothing here has been built. The duty is a human knee walking and squatting, scaled by robot mass, whatever joint you are making. Not covered: housing stress, screw slip beyond the CAD layout rule, the drive electronics, cost. Texts in parts.csv and build.json were written for the 80 mm machine; masses, counts and names of bought parts are of this machine. Bearing ratings marked assumed need the maker\'s sheet.','','## Time','']+['| Step | Clock, min | Processor, min |','|---|---|---|']+[f'| {k} | {v/60:.1f} | {c/60:.1f} |' for k,v,c in times]+[f'| total | {sum(t[1] for t in times)/60:.1f} | {sum(t[2] for t in times)/60:.1f} |','',f'{os.cpu_count()} cores seen, load average {os.getloadavg()[0]:.0f}. On an idle computer the clock time of every step but the search approaches its processor time.']
    open(O+'/report.md','w').write('\n'.join(L)+'\n'); json.dump(dict(spec=s,verdict=head,checks=C,advice=note,search=st,seconds={k:dict(clock=v,processor=c) for k,v,c in times}),open(O+'/checks.json','w'),indent=1,default=float)
    e=html.escape; rows=''.join(f"<tr class={'i' if c['ok'] is None else 'p' if c['ok'] else 'f'}><td>{'info' if c['ok'] is None else 'PASS' if c['ok'] else 'FAIL'}<td>{e(c['group'])}: {e(c['name'])}<td class=n>{e(show(c['value']))}<td class=n>{e(show(c['limit']))}<td>{e(c['unit'])}<td class=s>{e(c['src'])}" for c in C); im=[f for f in files if f.endswith('.svg')]
    open(O+'/report.html','w').write(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>{e(name)}</title><style>body{{background:#dfe5e3;color:#15242c;font:16px/1.5 "Libre Franklin","Helvetica Neue",Arial,sans-serif;margin:0 auto;padding:28px 16px;max-width:1100px}}h1,h2{{font-weight:400;line-height:1.15}}h1{{font-size:38px;margin:0 0 14px}}h2{{border-top:1px solid #15242c;padding-top:10px;margin-top:34px}}.w{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{text-align:left;padding:5px 9px;border-bottom:1px solid #c3cdcc;vertical-align:top}}.n{{text-align:right;font-variant-numeric:tabular-nums}}.s{{color:#475860}}.f td:first-child,.f .n{{color:#9c2f22;font-weight:700}}.i{{color:#475860}}img{{width:100%;background:#eef2f0;border:1px solid #15242c;margin:6px 0 18px}}li b{{color:#9c2f22}}a{{color:#17458f}}</style><h1>{e(name)}: {e(head)}</h1>{''.join('<p>'+e(x)+'</p>' for x in I)}"""+(f"<h2>What to change</h2><ul>{''.join('<li>'+e(x) for x in note)}</ul>" if note else '')+(f"<h2>What failed</h2><ul>{''.join('<li><b>'+e(c['group']+': '+c['name'])+'</b>: '+e(show(c['value'])+' '+c['unit'])+', limit '+e(show(c['limit']))+'. '+e(c['hint']) for c in fails)}</ul>" if fails else '')+(f"<h2>Every check</h2><div class=w><table><tr><th><th>Check<th class=n>Value<th class=n>Limit<th>Unit<th>From{rows}</table></div>" if C else '')+(''.join(f'<h2>{e(os.path.basename(f)[:-4].replace("-"," ").capitalize())}</h2><a href="{f}"><img src="{f}" alt="{e(f)}"></a>' for f in im))+(f"<h2>Files</h2><ul>{''.join(f'<li><a href={chr(34)}{f}{chr(34)}>{f}</a>' for f in files)}</ul>" if files else '')+f"<h2>What this does not check</h2><p>{e(L[L.index('## What this does not check')+2])}</p>")
    for c in fails: R.say(f"FAILS  {c['group']}, {c['name']}: {c['try']}")
    for x in note or []: R.say('NOTE  '+x)
    R.say(head+'. Report: '+O+'/report.html'); return not fails and V is not None
def parts(R,O):
    """parts.csv and build.json from cad/tables.py; it writes them one folder above the CAD"""
    script(R,O,'parts','cad/tables.py'); [shutil.move(f'{O}/{x}',f'{O}/data/{x}') for x in('parts.csv','build.json')]
    n=json.load(open(O+'/design.json'))['gear']['stages'][1]['n']; t=open(O+'/data/build.json').read()          # two phrases in the steps are about our own knee
    for x,y in(('All five dots',f'All {n} dots'),('must sit 1.5 to 2.5 mm off the middle','must sit off the middle')): t=t.replace(x,y)
    open(O+'/data/build.json','w').write(t)
def materials(O,C):
    """check_materials.py on this machine: is every part weighed in the metal the parts list gives it?"""
    p=subprocess.run([sys.executable,ROOT+'/check_materials.py'],capture_output=True,text=True,env=dict(os.environ,KNEE_PARTS=O+'/data/parts.csv')); open(O+'/log/materials.txt','w').write(p.stdout+p.stderr); t=(p.stdout.strip().splitlines() or ['no output: '+p.stderr.strip()[-120:]])
    C.add('Size','Parts weighed in another metal than the parts list says',sum(x.startswith('MISMATCH') for x in t) if p.returncode in(0,1) and 'compared' in t[-1] else 'not computed',0,p.returncode==0,'parts','check_materials.py: '+t[-1][:200],'See log/materials.txt')
def page(s,E,O,R,V,C,D):
    """The interactive page for this machine: same builder, this design's data."""
    if not shutil.which('node'): R.say('node is not installed: page skipped'); C.add('Run','page.html skipped, node is not installed','-','-',True,info=True); return None
    import system as S, make_data as M; from export_field import export
    export(V['motor'],V['motor']['L'],O+'/data/field.json'); S.load=lambda: D
    for f in(M.errors,):           # no atlas: its sheet is drawn for 140 N·m, which would be false here
        try: f()
        except Exception as e: R.say('! page data',f.__name__,'missing:',repr(e)[:120])
    shutil.copy(O+'/design.json',O+'/data/design.json'); m=json.load(open(O+'/cad/masses.json')) if os.path.exists(O+'/cad/masses.json') else dict(parts=[])
    if m['parts'] and not os.path.exists(O+'/data/parts.csv'): w=csv.writer(open(O+'/data/parts.csv','w',newline='')); w.writerow(['id','name','count','material','process','supplier part','mass_g']); [w.writerow([p['id'],p['name'],p['count'],'','','',round(p['mass_g'],2)]) for p in m['parts']]
    json.dump(dict(items=[dict(title=c['group']+': '+c['name'],text=c['hint'],number=show(c['value']),unit=c['unit'],src=dict(tag='computed',**{'from':c['src']}),status='open') for c in C if c['ok'] is False]),open(O+'/data/weak.json','w'))
    a=['node',ROOT+'/page/build.mjs','--remix','--data',O+'/data','--out',O+'/page.html']; g=O+'/cad/page.glb'; a+=['--cad',g] if os.path.exists(g) else ['--no-cad']; p=subprocess.run(a,capture_output=True,text=True); open(O+'/log/page.txt','w').write(p.stdout+p.stderr); 
    if p.returncode or not os.path.exists(O+'/page.html'): raise RuntimeError('page/build.mjs stopped: '+next((l.strip() for l in p.stderr.splitlines() if 'rror' in l),'no message')[:160]+'; see log/page.txt')
    R.say('page: page.html, '+f"{os.path.getsize(O+'/page.html')/1e6:.1f} MB"); return True
def run(s,E,O,R):
    C=Checks(); times=[]; note=[]; V=None; st={}; files=[]; D=[]; sys.path[:0]=[ROOT+'/page',ROOT]
    def step(name,f):
        t=time.time(); c=cpu()
        try: return f()
        except Exception as e:
            os.makedirs(O+'/log',exist_ok=True); open(f'{O}/log/{name.split()[0]}-error.txt','w').write(traceback.format_exc()); R.say('!',name,'stopped:',repr(e)[:200]); C.add('Run',name+' stopped',repr(e)[:140],'must run',False,src='log/',hint='An unchecked item counts as failed.')
        finally: times.append((name,time.time()-t,cpu()-c))
    old=[n for n in('data','cad','log','drawings','report.md','report.html','checks.json','design.json','page.html') if os.path.exists(O+'/'+n)]      # results of an earlier run must never be read as this one's
    if [n for n in old if os.path.isfile(O+'/'+n) or any(f for _,_,f in os.walk(O+'/'+n))]:
        P=O+time.strftime('/previous-%Y%m%d-%H%M%S'); os.makedirs(P); [os.rename(O+'/'+n,P+'/'+n) for n in old]; R.say('results of the earlier run moved to '+P)
    for n in('data','cad/parts','log'): os.makedirs(O+'/'+n,exist_ok=True)
    b=E['bearing']; R.say(f"envelope {s['diameter']:g} x {s['length']:g} mm: output bearing up to {b[0]} ({b[1]}x{b[2]}x{b[3]}), motor up to {2*E['R_motor']:.0f} mm, ring gear up to {2*E['R_ring']:.1f} mm")
    if not(s['resume'] and os.path.exists(O+'/gears.csv')): step('gears',lambda: R.size_gears(s,E,O))
    R.setup(s,E,O); import system as S
    if S.gears()[0]: D,st=step('motor search',lambda: R.search_motors(s,E,O)) or ([],{})
    def pick():
        import actuator as cad; margin=0.; best=None; last=None
        for _ in range(4):
            V,tried=choose(s,E,O,R,D,margin)
            if V is None: return None
            settle(s,V,R); V['envelope_mm']['l_max']=s['length']; l=cad.Layout(V); V['packing']=dict(diameter_mm=2*l.OD,length_mm=l.len,problems=l.problems()); over=l.len-s['length']; bad=(max(0,over)+max(0,2*l.OD-s['diameter']),len(l.problems()))
            if best is None or bad<best[0]: best=(bad,V)
            R.say(f'{len(tried)} motor and gear pairs packed in full; chosen: {2*l.OD:.1f} x {l.len:.1f} mm; '+('; '.join(l.problems()) or 'no packing problem'))
            if over<=0 or over>4 or over==last: break
            last=over
            margin+=over+.1
        return best[1]
    if [d for d in D if 'r' in d]: V=step('choice',pick)
    if V is None: note=['A step stopped with an error, so this says nothing about your torque or envelope. Read the last line of log/*-error.txt in its folder.'] if any(c['group']=='Run' for c in C) else step('advice',lambda: advice(s,E,O,R,D)) or ['No advice; see log/.']; report(s,E,O,R,V,C,st,note,times,files); return False
    import actuator as cad; l=cad.Layout(V); xr=next(r for r in cad.XR if r[0]==l.xr.name); V['packing'].update(bearing=xr[0],assumed=xr[-1]=='A'); json.dump(V,open(O+'/design.json','w'),indent=1,default=float); E=dict(E,bearing=xr)
    if V['packing']['problems']: note=advice(s,E,O,R,D)
    sc=lambda n,*a,**k: step(n,lambda: script(R,O,n.split()[0],*a,**k))
    rimmod(); sc('gears checked','analysis/gear/winner_check.py',before=f"import sys; sys.path[:0]=[{ROOT+'/analysis/gear'!r}]; import winner; winner.TILT={tuple(lean(V))}; winner.TAPER={(0.,float(taper(V)))}"); sc('tolerances','tolerances/stack.py','--fe')
    sc('bearing','analysis/gear/bearing.py','--bore',str(xr[1]),'--od',str(xr[2]),'--radial',str(s['radial_N']),'--tilt',str(s['tilt_Nm']),'--C0',str(xr[6]*1e3),'--C',str(xr[5]*1e3),'--out',O+'/data')
    heat=lambda: (sc('heat and torque','analysis/thermal/duty.py'),sc('drive and winding','analysis/em/drive.py'),step('magnets',lambda: magnets(s,O,V))); heat()
    if s['cad']:                                              # the answer comes first; the solids only confirm it
        C1=Checks(C); judge(s,E,O,V,C1,early=True); report(s,E,O,R,V,C1,st,note,times,['design.json','gears.csv'],early=True); R.say('That is the answer before any solid is drawn. Solids, overlap check and drawings follow; Ctrl-C now keeps this report.')
    def solids():                                             # the overlap check builds its own solids, so both run at the same time
        import threading; err=[]
        def chk():
            try: script(R,O,'cadcheck','cad/check.py')
            except Exception as e: err.append(e)
        t=threading.Thread(target=chk); t.start()
        try: script(R,O,'cad','cad/actuator.py',env=dict(KNEE_CACHE=O+'/cad/mesh.pkl'))
        finally: t.join()
        if err: raise err[0]
    def readback():                                           # as another CAD program would: each STEP file read in again and tested by the CAD kernel
        try: script(R,O,'readback','cad/validity.py')
        except Exception:
            if not os.path.exists(O+'/cad/validity.json'): raise
    if s['cad']: step('cad and overlap check',solids); step('solids read back',readback)
    if s['cad']:
        heat()                                                # again: the housing that soaks up heat now has its real mass
        sc('fits, cold and hot','analysis/structure/hot_fits.py'); step('parts list',lambda: parts(R,O)); step('materials',lambda: materials(O,C))
    judge(s,E,O,V,C)
    def draw(): import remix_drawings as RD; return RD.sheets(V,O,C)
    if s['cad']: files+=step('drawings',draw) or []
    if s['page']: step('page',lambda: page(s,E,O,R,V,C,D))
    files+=[f for f in('page.html','design.json','data/parts.csv','data/build.json','gears.csv','cad/actuator.step','cad/page.glb','cad/masses.json','cad/section.png','cad/drawings/knee_actuator.pdf','checks.json') if os.path.exists(O+'/'+f)]; return report(s,E,O,R,V,C,st,note,times,files)
