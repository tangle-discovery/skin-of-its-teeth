#!/usr/bin/env python
"""Change the torque and the envelope, run this once, get another complete, checked actuator in remixes/<name>/.
  python remix.py --torque 60 --diameter 60 --length 55 --speed 12 --mass-robot 35 --out my-ankle
  python remix.py --spec my-ankle.toml            same keys: torque, diameter, length, speed, mass_robot, out, minutes, ...
Read REMIX.md first. Nothing of the main design is written to. A check that fails is reported as FAIL and the run still finishes."""
import os
for _k in('OMP','MKL','OPENBLAS','NUMEXPR'): os.environ[_k+'_NUM_THREADS']='1'      # forced: with more, the sparse solver spins and one field solve takes 15 times the processor time
import sys,json,math,time,argparse,subprocess,glob,random,csv,shutil
ROOT=os.path.dirname(os.path.abspath(__file__)); PATHS=[ROOT+'/analysis/'+x for x in('em','search','thermal','gear')]+[ROOT+'/cad']; sys.path[:0]=PATHS
T0=time.time(); LOG=[]
def say(*a): s=f'[{(time.time()-T0)/60:5.1f} min] '+' '.join(map(str,a)); print(s,flush=True); LOG.append(s)
DEFAULT=dict(torque=60.,diameter=60.,length=55.,speed=12.,mass_robot=35.,out='my-ankle',minutes=6.,workers=0,seed=1,w_heat=3.,w_cost=.7,w_len=0.,safety_blind=.83,copper_limit=60.,hold_s=3.,radial_N=0.,tilt_Nm=0.,cad=True,page=True)
HELP=dict(torque='peak joint torque, N·m; the solver must reach torque/safety_blind',diameter='largest outside diameter, mm',length='largest length, mm',speed='joint speed with no load on 48 V, rad/s; sets the number of turns',mass_robot='robot mass, kg; scales the walking and squatting duty',
 out='name of the folder in remixes/',minutes='minutes of motor search after the archive has been scaled',workers='search processes (0 = cores - 1, at most 4)',seed='random seed',w_heat='score: grams one watt of duty heat is worth',w_cost='score: grams one dollar is worth',w_len='score: grams one mm of length is worth',
 safety_blind='worst measured/computed torque in our blind test (validation/errors.json)',copper_limit='peak current density in copper, A/mm2 rms',hold_s='seconds the peak must last from settled walking',radial_N='radial load on the output bearing, N (0 = 2000 N per 60 kg of robot)',tilt_Nm='tilting moment on the output bearing, N·m (0 = 60 N·m per 60 kg of robot)',cad='build solids, GLB, STEP',page='build the interactive page (needs node)')
def arguments():
    A=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('--spec',help='TOML or JSON file with the same keys'); A.add_argument('--resume',action='store_true',help='reuse the gears and motors already found in the output folder'); A.add_argument('--worker',nargs=3,help=argparse.SUPPRESS); A.add_argument('--pack',metavar='FOLDER',help='copy the small files of the finished remix named by --out into FOLDER; only if every check passes'); A.add_argument('--make-seeds',action='store_true',help='rebuild analysis/search/remix_seeds.jsonl from the search archive')
    for k,v in DEFAULT.items():
        f='--'+k.replace('_','-')
        if isinstance(v,bool): A.add_argument(f,action=argparse.BooleanOptionalAction,default=None,help=HELP[k])
        else: A.add_argument(f,type=type(v),default=None,help=HELP[k]+f' (default {v})')
    a=vars(A.parse_args()); s=dict(DEFAULT)
    if a['spec']:
        t=open(a['spec'],'rb').read(); u=json.loads(t) if a['spec'].endswith('.json') else __import__('tomllib').loads(t.decode()); bad=set(u)-set(DEFAULT)
        if bad: sys.exit(f'unknown keys in {a["spec"]}: {sorted(bad)}; known: {sorted(DEFAULT)}')
        s.update(u)
    s.update({k:a[k] for k in DEFAULT if a[k] is not None}); s['radial_N']=s['radial_N'] or 2000*s['mass_robot']/60; s['tilt_Nm']=s['tilt_Nm'] or s['mass_robot']; return s,a
# ---------------------------------------------------------------- envelope
def bearings():
    """(name, bore, OD, width, mass g, C kN, C0 kN) from the CAD table, read without importing the CAD kernel."""
    import ast
    for n in ast.parse(open(ROOT+'/cad/actuator.py').read()).body:
        if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='XR': return [ast.literal_eval(e) for e in n.value.elts]
def envelope(s):
    """What the outside diameter leaves for motor and gears; wall thicknesses as in cad/actuator.py Layout."""
    B=[b for b in bearings() if b[2]/2+2<=s['diameter']/2+1e-6]
    if not B: m=min(b[2] for b in bearings()); sys.exit(f"No output bearing in cad/actuator.py XR fits inside {s['diameter']} mm: the smallest is {m} mm across and needs 4 mm of housing round it. Make the diameter at least {m+4:.0f} mm or add a bearing to XR.")
    b=max(B,key=lambda b:b[2]); return dict(bearing=b,R_motor=s['diameter']/2-1.5,R_ring=b[2]/2-1.4,R_carrier=b[1]/2-.1)
# ---------------------------------------------------------------- gears
def size_gears(s,E,O):
    import numpy as np, gears as G; cwd=os.getcwd(); full=G.gait_duty; G.gait_duty=lambda *a,**k: (np.ones(2),np.ones(2))      # run_pareto sizes its own 145 N·m default on import; that must not meet this robot's duty
    import run_pareto as rp; G.gait_duty=full; os.chdir(cwd); d=full(); T=s['torque']; k=s['diameter']/80; d=(np.clip(d[0],-T,T),d[1])      # the drive cannot give more than the peak
    rp.rq=G.dataclasses.replace(rp.rq,T_peak=T,T_eq=float((np.sum(d[1]*abs(d[0])**3)/d[1].sum())**(1/3)),duty=d,rev_per_cycle=float(d[1].sum()/1e7),n_in=s['speed']*22*30/math.pi,R_env=E['R_ring'],R_carrier=E['R_carrier'],T_shock=2.2*T*max(1.,T/145*80/s['diameter'])**.25,b_brg=E['bearing'][3])
    rp.BB=rp.rq.b_brg+1.; rp.W=4.*k; rp.M2,rp.M1=((.5,.6,.8),(.4,.5)) if k<.875 else ((.6,.8),(.5,.6)) if k<1.125 else ((.8,1.),(.5,.6,.8)); got=[]; rp.write=lambda n,rows: got.extend(rows); rp.log=lambda m: say('  gears:',m)
    rp.two(tuple(round(x*k*2)/2 for x in(19,21,22,23,24,26)))
    # T_shock 10% up, more where the pins are loaded harder than ours: gears.py sizes with 4.0 um of carrier lean, the final check uses 5.6 or more
    # the carrier must pass through the bearing bore, the ring through its seat
    ok=[r for r in got if float(r['ring_OD_mm'])/2<=E['R_ring']+1e-6 and float(str(r['centre_mm']).split('/')[1])+float(str(r['pin_mm']).split('/')[1])/2+2<=E['R_carrier']+.11]
    with open(O+'/gears.csv','w',newline='') as f: w=csv.DictWriter(f,rp.COL); w.writeheader(); w.writerows(ok)
    say(f'{len(got)} two-stage gear sets sized for {T:g} N·m, {len(ok)} fit the bearing'); return ok
# ---------------------------------------------------------------- motors
KEEP=('g','stat','rot','mg'); FLOORS=('bt','hsy','hry','hm','g','ht')
def setup(s,E,O):
    """Point the search modules at this spec. Returns them."""
    import numpy as np, swarm as W, system as S, gait
    W.RMAX=E['R_motor']*1e-3; k=s['diameter']/80; W.FF=S.FF=.50 if s['diameter']>=75 else .46; b=E['bearing']; q=lambda x: (x**2).mean(); a,c=gait.walk(),gait.squat()
    S.C.update(Tout=s['torque']/s['safety_blind'],Trms=float(math.sqrt((q(a['tq'])+q(c['tq']))/2)),wrms=float(math.sqrt((q(a['w'])+q(c['w']))/2)),shell_g_mm=S.C['shell_g_mm']*k,plates_g=S.C['plates_g']*k*k,brg_g=b[4],rotor_etc_g=S.C['rotor_etc_g']*k,screws_g=S.C['screws_g']*k,Lmax=45.,len_mm=s['length'])
    rows=list(csv.DictReader(open(O+'/gears.csv'))) if os.path.exists(O+'/gears.csv') else []
    f=lambda r,c: float(r[c]); arr=np.array([(f(r,'ratio'),f(r,'mass_g'),f(r,'axial_mm'),f(r,'axial_beside_motor_mm'),f(r,'eff_fwd'),f(r,'inertia_input_gmm2'),f(r,'stage1_OD_mm')/2,f(r,'backlash_mean_arcmin')) for r in rows]); S.gears=lambda: (rows,arr); return W,S
def scaled(d,k,W,S):
    """The same section k times larger. Similar fields need ampere-turns x k; torque per metre then grows k^2. Gap and shop floors do not scale, so clamp them and mark for re-solving."""
    g=dict(d['g']); [g.__setitem__(x,g[x]*k) for x in W.KEYS if x!='alpha']
    for x in FLOORS: g[x]=max(g[x],S.MAKE[x])
    g['g']=max(S.MAKE['g'],min(g['g'],d['g']['g'])); g['bo']=max(g['bo'],.8e-3); n=dict(g=g,stat=d['stat'],rot=d['rot'],mg=d['mg'],parent=d.get('id'),scale=k)
    if g['outrunner'] or not S.makeable(g) or not W.ok(n): return None
    r=d['r']; c=W.coil(g,.01); m={f'm{L}':{a:float(b) for a,b in W.masses(g,L*1e-3,W.FF,d['stat'],d['rot']).items()} for L in(8,16)}
    n['r']=dict(NI=[x*k for x in r['NI']],T=[x*k*k for x in r['T']],Bmin=r['Bmin'],lam=r['lam']*k,pfe=r['pfe']*k*k,As=c['As'],lend=c['lend'],aend=c['axial_end'],kw=r['kw'],rip=r['rip'],**m); return n
def rank(D,S,s,n=40,per=4):
    """Best score first: grams + w_heat per watt + w_cost per dollar + w_len per mm. At most `per` rows per slot/pole pair."""
    import numpy as np
    A,R=S.combine(D,Jpk=(35.,50.,s['copper_limit'])) if D else ([],None)
    if not len(A): return [],R
    sc=A[:,4]+s['w_heat']*A[:,6]+s['w_cost']*A[:,8]+s['w_len']*A[:,7]; o=[]; seen={}; fam={}
    for j in np.argsort(sc):
        i=int(A[j,0]); g=D[i]['g']; f=(g['Q'],g['p'])
        if i in seen or fam.get(f,0)>=per: continue
        seen[i]=1; fam[f]=fam.get(f,0)+1; o.append((float(sc[j]),i,A[j]))
        if len(o)>=n: break
    return o,R
def mutate(a,b,r,W,S):
    d=json.loads(json.dumps({k:a[k] for k in KEEP})); g=d['g']; same=all(a['g'][k]==b['g'][k] for k in('Q','p')); sg=r.choice([.02,.06,.15])
    for k in W.KEYS:
        if same and r.random()<.4: g[k]=a['g'][k]+r.uniform(-.2,1.2)*(b['g'][k]-a['g'][k])
        if r.random()<.5: g[k]*=math.exp(r.gauss(0,sg*(.3 if k in('Rso','Rsi') else 1)))
    if r.random()<.08: g['mag']=r.choice(['parallel','radial','halbach']); g['alpha']=.6 if g['mag']=='halbach' else .87
    if r.random()<.08: d['stat']=r.choice(['NO20','CoFe'])
    if r.random()<.08: d['rot']=r.choice(['1018','CoFe'])
    if r.random()<.08: d['mg']=r.choice(list(W.BR20))
    if r.random()<.10:
        q,p,_=r.choice([c for c in W.COMB if c[0]<=S.MAKE['Q']]); k=g['Q']/q; g.update(Q=q,p=p); g['bt']*=k; g['hsy']*=k
    for x in FLOORS: g[x]=max(g[x],S.MAKE[x])
    g['Rso']=min(g['Rso'],W.RMAX); return d
def worker(O,i,secs):
    """Solve whatever is in todo_<i>.jsonl, then evolve from elite.jsonl until time is up."""
    s=json.load(open(O+'/spec.json')); W,S=setup(s,envelope(s),O); r=random.Random(1000*s['seed']+i); t0=time.time(); f=open(f'{O}/search/run_{i}.jsonl','a'); todo=[json.loads(l) for l in open(f'{O}/search/todo_{i}.jsonl')]; pool=[]; tp=0
    while time.time()-t0<secs or todo:
        if todo: d=todo.pop(0); d={k:d[k] for k in KEEP+('parent','scale') if k in d}
        else:
            if time.time()-tp>20:
                try: pool=[json.loads(x) for x in open(O+'/search/elite.jsonl')]
                except Exception: pass
                tp=time.time()
            if not pool: time.sleep(2); continue
            d=mutate(r.choice(pool),r.choice(pool),r,W,S)
        if not W.ok(d): continue
        try: d['r']=W.evaluate(d)
        except Exception as e: d['fail']=str(e)[:80]
        f.write(json.dumps(d,default=float)+'\n'); f.flush()
def solved(O):
    D=[]
    for f in sorted(glob.glob(O+'/search/run_*.jsonl')):
        for i,l in enumerate(open(f)):
            try: d=json.loads(l); d['id']=os.path.basename(f)[:-6]+':'+str(i); D.append(d)
            except Exception: pass
    return D
def similarity(d,k,W):
    """One archive motor solved again k times larger, every length scaled: torque per metre must be k^2 times the archive value."""
    g={x:(v*k if x in W.KEYS and x!='alpha' else v) for x,v in d['g'].items()}; ff,js=W.FF,W.JS; W.FF=.5; W.JS=tuple(j/k for j in js)
    try: e=W.evaluate(dict(d,g=g))
    finally: W.FF=ff; W.JS=js
    return dict(archive_motor=d['id'],scale=round(k,4),T_archive=d['r']['T'],T_scaled=e['T'],error_pct=[round(100*(a/b/k/k-1),3) for a,b in zip(e['T'],d['r']['T'])])
SEEDS=ROOT+'/analysis/search/remix_seeds.jsonl'
def archive(S): return [json.loads(l) for l in open(SEEDS)] if os.path.exists(SEEDS) else [d for d in S.load() if 'r' in d and not d['g']['outrunner']]
def make_seeds(n=14):
    """Condense the search archive: for each slot/pole count, steel and magnet layout keep the n motors with most torque per kg and the n with least copper loss per torque and kg. python remix.py --make-seeds"""
    import system as S; F={}
    for d in S.load():
        if 'r' in d and not d['g']['outrunner'] and d['g']['Q']<=36: F.setdefault((d['g']['Q'],d['g']['p'],d['stat'],d['g']['mag']),[]).append(d)
    keep={}
    for L in F.values():
        for f in(lambda d: d['r']['T'][2]/d['r']['m16']['total'],lambda d: d['r']['T'][0]/math.sqrt(d['g']['Q']*d['r']['As'])/d['r']['m16']['total']):
            for d in sorted(L,key=f,reverse=True)[:n]: keep[d['id']]=d
    sig=lambda v: float(f'{v:.6g}') if isinstance(v,float) else {k:sig(x) for k,x in v.items()} if isinstance(v,dict) else [sig(x) for x in v] if isinstance(v,list) else v
    with open(SEEDS,'w') as f: [f.write(json.dumps(sig(d),separators=(',',':'))+'\n') for d in keep.values()]
    print(len(keep),'seeds from',sum(map(len,F.values())),'motors,',os.path.getsize(SEEDS)//1000,'kB')
def search_motors(s,E,O):
    W,S=setup(s,E,O); os.makedirs(O+'/search',exist_ok=True); arch=archive(S); k0=W.RMAX/38.5e-3; G=[]
    if s.get('resume') and solved(O): D=solved(O); say(len(D),'motors reused'); return D,json.load(open(O+'/search/stats.json')) if os.path.exists(O+'/search/stats.json') else dict(solved=len(D))
    [os.remove(f) for f in glob.glob(O+'/search/*.json*')]
    for d in arch:
        for k in {k0,min(k0,W.RMAX/d['g']['Rso'])}:
            n=scaled(d,k,W,S)
            if n: G.append(n)
    keep=S.C['len_mm']; S.C['len_mm']=keep*1.15; o,R=rank(G,S,s,n=48,per=5); S.C['len_mm']=keep            # a little too long is fine: these are seeds
    if o:                                                                  # the quick length estimate against the real packing (cad Layout) on the first seeds
        import remix_checks as K, actuator as cad, statistics as st_; dl=[cad.Layout(K.design(s,E,dict(G[i],id='seed'),R[int(x[1])],x,S)).len-x[7] for _,i,x in o[:12]]; off=st_.median(dl); keep-=off; S.C['len_mm']=keep; o2,_=rank(G,S,s,n=48,per=5); o=o2 if len(o2)>=8 else o; say(f'real packing is {off:+.1f} mm against the quick length estimate; corrected')
    say(f'{len(arch)} archive motors scaled by {k0:.3f}; {len(G)} can still be made; {len(o)} seeds')
    if not o: return [],dict(archive=len(arch),makeable=len(G),seeds=0,solved=0)
    seeds=[G[i] for _,i,_ in o]; sim=similarity(next(d for d in arch if d['id']==seeds[0]['parent']),k0,W); say('scaling law, one motor solved again: torque error',sim['error_pct'],'%')
    nw=s['workers'] or max(1,min(4,(os.cpu_count() or 2)-1)); secs=s['minutes']*60
    with open(O+'/search/elite.jsonl','w') as f: [f.write(json.dumps(d,default=float)+'\n') for d in seeds[:16]]
    P=[]
    for i in range(nw):
        with open(f'{O}/search/todo_{i}.jsonl','w') as f: [f.write(json.dumps(d,default=float)+'\n') for d in seeds[:min(48,int(secs*nw/6)+nw)][i::nw]]
        P.append(subprocess.Popen([sys.executable,ROOT+'/remix.py','--worker',O,str(i),str(secs)],env=dict(os.environ)))
    tl=time.time()
    while any(p.poll() is None for p in P):
        time.sleep(2)
        if time.time()-tl<30: continue
        tl=time.time(); D=solved(O); o,_=rank(D,S,s,n=24,per=6)
        if not o: S.C['len_mm']=keep*1.3; o,_=rank(D,S,s,n=24,per=6); S.C['len_mm']=keep
        if o:
            with open(O+'/search/elite.tmp','w') as f: [f.write(json.dumps(D[i])+'\n') for _,i,_ in o]
            os.replace(O+'/search/elite.tmp',O+'/search/elite.jsonl'); x=o[0][2]; say(f'  {len(D)} motors solved, best so far {x[4]:.0f} g, {x[6]:.1f} W, {x[7]:.1f} mm')
    bad=[p.returncode for p in P if p.returncode]; D=solved(O)
    if bad: say('! search workers ended with',bad)
    st=dict(archive=len(arch),makeable=len(G),seeds=len(seeds),solved=sum('r' in d for d in D),failed=sum('fail' in d for d in D),workers=nw,similarity=sim); json.dump(st,open(O+'/search/stats.json','w'),indent=1); return D,st
def main():
    s,a=arguments()
    if a['pack']: import remix_checks as K; K.pack(s['out'] if os.path.isabs(s['out']) else ROOT+'/remixes/'+s['out'],os.path.abspath(a['pack'])); return
    if a['make_seeds']: return make_seeds()
    if a['worker']: return worker(a['worker'][0],int(a['worker'][1]),float(a['worker'][2]))
    try: import build123d
    except ImportError as e:
        if s['cad']: sys.exit(f'The CAD library build123d does not load: {e}\n'+('It needs two system libraries that a bare Linux lacks. Debian or Ubuntu: sudo apt install libgl1 libx11-6' if '.so' in str(e) else 'Run: pip install -r requirements.txt, or add --no-cad for the answer without solids'))
        import types; m=types.ModuleType('build123d'); m.__getattr__=lambda n: None if n[:2]!='__' else (_ for _ in ()).throw(AttributeError(n)); sys.modules['build123d']=m; s['page']=False      # Layout packs the parts with plain arithmetic, no solids
    O=s['out'] if os.path.isabs(s['out']) else ROOT+'/remixes/'+s['out']; os.makedirs(O,exist_ok=True); s['resume']=a['resume']; json.dump(s,open(O+'/spec.json','w'),indent=1)
    os.environ.update(KNEE_DESIGN=O+'/design.json',KNEE_OUT=O+'/data',KNEE_CAD_OUT=O+'/cad',KNEE_GEAR_CHECK=O+'/data/winner_check.json',KNEE_ROBOT_KG=str(s['mass_robot'])); os.makedirs(O+'/data',exist_ok=True); os.makedirs(O+'/cad/parts',exist_ok=True)
    import remix_checks as K; K.run(s,envelope(s),O,sys.modules[__name__])
if __name__=='__main__': main()
