"""Turn results into the small JSON files the page reads (see page/data/FORMAT.txt). Nothing is computed here that is not in the source files."""
import json,os,sys,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R=H+'/..'; sys.path.insert(0,R+'/analysis/search')
W=lambda n,o: json.dump(o,open((os.environ.get('KNEE_OUT') or H+'/data')+'/'+n,'w'),separators=(',',':'),default=float,ensure_ascii=False)
def errors():
    E=json.load(open(R+'/validation/errors.json')); C=json.load(open(R+'/validation/calibration.json')); D=json.load(open(R+'/validation/datasheets.json')); D=D if isinstance(D,list) else D['motors']; url={d['id']:d['dimensions']['src'].split(' ')[0] for d in D if isinstance(d.get('dimensions'),dict)}
    Q=dict(Km=('Motor constant','N·m/√W'),T20=('Torque where the curve sags 20%','N·m'),T30=('Torque where the curve sags 30%','N·m'),LK=('Inductance / Kt²','H·A²/N²m²'),cog=('Cogging torque','N·m'),Tcont=('Continuous torque, heat-sunk','N·m'),J=('Rotor inertia','kg·m²'),mass=('Kit mass','kg'))
    rows=[]
    for r in E:
        for k,(n,u) in Q.items():
            q=r[k]
            if q['error_pct'] is not None: rows.append(dict(motor=r['id'],url=url.get(r['id'],''),quantity=n,unit=u,published=q['published'],computed=q['predicted'],note='blind: unpublished internals filled by one rule'))
        s=r.get('sat_curve')
        if s: rows.append(dict(motor=r['id'],url=url.get(r['id'],''),quantity='Torque at 4× rated current',unit='N·m',published=s['measured'][-1],computed=s['predicted'][-1],note='blind; published curve digitised to ±1%'))
    for r in C['results']:
        m=[e for e in E if e['id']==r['id']][0]['sat_curve']['measured'][-1]; rows.append(dict(motor=r['id'],url=url.get(r['id'],''),quantity='Torque at 4× rated current, after fitting internals on one motor',unit='N·m',published=m,computed=round(m*(1+r['curve_err'][-1]),3),note='fitted on this motor' if r['id']==C['fitted_on'] else 'internals fitted on '+C['fitted_on']+' only'))
    os.makedirs(H+'/data',exist_ok=True); W('errors.json',dict(src=dict(tag='computed',**{'from':'validation/predict.py and calibrate.py against maker data'}),rows=rows)); return len(rows)
def search(nmax=6000):
    import system as S
    D=S.load(); A,G=S.combine(D); eff=None
    # one point per motor: its lightest actuator, in each gear family; plus everything near the front
    fam=np.array([G[int(j)]['architecture'] for j in A[:,1]]); keep=[]; seen=set()
    for i in np.argsort(A[:,4]):
        k=(int(A[i,0]),fam[i])
        if k not in seen: seen.add(k); keep.append(i)
    keep=np.array(keep); rest=np.argsort(A[:,4]+6*A[:,6])[:600]; keep=np.unique(np.concatenate([keep,rest]))
    if len(keep)>nmax: keep=keep[np.random.default_rng(1).permutation(len(keep))[:nmax]]
    X=A[keep]; g=[D[int(n)]['g'] for n in X[:,0]]; d=[D[int(n)] for n in X[:,0]]; r=lambda a,n: [round(float(v),n) for v in a]
    mk=[S.makeable(x) for x in g]; T=S.C['Tout']*.87
    cols=dict(density=r(T/X[:,4]*1e3,1),mass_kg=r(X[:,4]/1e3,4),heat_W=r(X[:,6],2),cost_usd=r(X[:,8],1),length_mm=r(X[:,7],1),motor_g=r(X[:,5],0),stack_mm=r(X[:,3],2),J_peak=r(X[:,2],0),inertia=r(X[:,9],4),ratio=r([float(G[int(j)]['ratio']) for j in X[:,1]],2),
      type=[('outrunner' if x['outrunner'] else 'inrunner')+' / '+G[int(j)]['architecture'].split(',')[0] for x,j in zip(g,X[:,1])],slots=[x['Q'] for x in g],poles=[2*x['p'] for x in g],magnets=[x['mag'] for x in g],steel=[x['stat'] for x in d],grade=[x['mg'] for x in d],makeable=['yes' if m else 'no' for m in mk],gap_mm=r([x['g']*1e3 for x in g],2),magnet_mm=r([x['hm']*1e3 for x in g],2))
    win=None; dz=json.load(open(os.environ.get('KNEE_DESIGN') or R+'/design.json')); wid=dz['motor'].get('design_id')
    if wid: win=next((i for i,(x,j) in enumerate(zip(d,X[:,1])) if x['id']==wid and abs(float(G[int(j)]['ratio'])-dz['gear']['ratio'])<.05),None)
    ax=dict(mass_kg=dict(name='Mass',unit='kg',better='low'),density=dict(name='Peak torque per kilogram',unit='N·m/kg',better='high'),heat_W=dict(name='Heat, half walking half squatting',unit='W',better='low'),cost_usd=dict(name='Motor and gear material at 10,000 off, assumed prices',unit='$',better='low'),length_mm=dict(name='Length',unit='mm',better='low'),inertia=dict(name='Motor inertia felt at the knee',unit='kg·m²',better='low'),ratio=dict(name='Gear ratio',unit=':1'),stack_mm=dict(name='Magnet length',unit='mm'))
    W('search.json',dict(src=dict(tag='computed',**{'from':'analysis/search: saturated 2D field solve per motor, combined with every gear set; all sized for %.0f N·m after a 13%% knock-down'%T}),axes=ax,cols=cols,defaults=dict(x='mass_kg',y='heat_W'),winner=win,tried=len(D),combinations=len(A)*1)); return len(D),len(A),len(keep),win
def atlas(nmax=20000):
    """Every solved motor: its full cross-section and raw per-metre results, so the page can redraw it, resize it for any torque and re-rank it.
    The page repeats system.combine() in JS; `check` holds python answers for it to test itself against."""
    import system as S
    D=[d for d in S.load() if 'r' in d]
    if len(D)>nmax: D=D[-nmax:]
    q=lambda f,n: [round(float(f(d)),n) for d in D]; g=lambda k,s=1e3,n=3: q(lambda d:d['g'][k]*s,n); r=lambda k,j=None,s=1,n=3: q(lambda d:(d['r'][k] if j is None else d['r'][k][j])*s,n)
    mats=dict(stat=['NO20','CoFe'],rot=['1018','CoFe'],mg=list(S.BR20),mag=['parallel','radial','halbach'])
    c=dict(id=[d['id'] for d in D],Q=[d['g']['Q'] for d in D],p=[d['g']['p'] for d in D],out=[d['g']['outrunner'] for d in D],**{k:g(k) for k in('Rso','Rsi','g','hm','hry','hsy','bt','bo','ht','ht2')},alpha=g('alpha',1,3),
      **{k:[v.index(d['g'][k] if k=='mag' else d[k]) for d in D] for k,v in mats.items()},
      NI1=r('NI',0,1,1),NI2=r('NI',1,1,1),NI3=r('NI',2,1,1),T1=r('T',0,1,1),T2=r('T',1,1,1),T3=r('T',2,1,1),Bmin=r('Bmin'),As=r('As',None,1e6,2),lend=r('lend',None,1e3,2),aend=r('aend',None,1e3,2),pfe=r('pfe',None,1,0),lam=r('lam',None,1e3,2),
      **{f'{k}{L}':q(lambda d,k=k,L=L:d['r'][f'm{L}'][k]*1e3,1) for k in('fe','cu','mag','yoke') for L in(8,16)},J8=q(lambda d:d['r']['m8']['J']*1e9,0),J16=q(lambda d:d['r']['m16']['J']*1e9,0),makeable=[int(S.makeable(d['g'])) for d in D],
      knee100=q(lambda d:S.knee(d['mg'],100.)+.03,3))
    R,G=S.gears(); gears=[dict(arch=R[i]['architecture'],teeth=R[i]['teeth'],module=R[i]['module_mm'],face=R[i]['face_mm'],planets=R[i]['planets'],ratio=float(G[i][0]),mass_g=float(G[i][1]),axial=float(G[i][2]),axial_beside=float(G[i][3]),eff=float(G[i][4]),J_gmm2=float(G[i][5]),s1_R=float(G[i][6]),backlash=float(G[i][7]),**{k:R[i].get(k,'') for k in('centre_mm','x_sun','x_planet','x_ring','pin_mm','needle_mm')}) for i in range(len(R))]
    A,_=S.combine(D); pick=np.random.default_rng(0).permutation(len(A))[:40]
    W('atlas.json',dict(src=dict(tag='computed',**{'from':'analysis/search/runs: saturated 2D field solve of each motor, magnets at 80 C'}),
      note='lengths mm, angles none, masses g for stacks of 8 and 16 mm, T1..T3 N·m per metre of stack at NI1..NI3 peak ampere-turns per coil (12, 35, 70 A/mm2), Bmin T at NI3, pfe W per metre at 1 kHz no load, lam mWb per metre per turn, J g·mm2',
      mats=mats,cols=c,gears=gears,model=dict(S.C,FF=S.FF,Jpk=[35,50,60],COST=S.COST,MAKE=S.MAKE,ACU=S.ACU,rho20=S.RHO_CU20),check=[dict(zip(['design','gear','Jpk','L_mm','mass_g','motor_g','heat_W','length_mm','cost','Jrefl','Tm'],map(float,A[i]))) for i in pick]))
    return len(D)
if __name__=='__main__':
    # usage: make_data.py [errors] [atlas] [search]   (search is the old scatter file, no longer read by the page)
    for n in sys.argv[1:] or ['errors','atlas']: print(n,globals()[n]())
