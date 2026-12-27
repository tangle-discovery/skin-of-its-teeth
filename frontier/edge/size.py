"""Does the same limit hold for a smaller and a larger joint? Prediction in PREDICTION-6.md, committed first.
usage: size.py gears K X      gear sets for a machine K times 80 mm, torque x K^3, tooth steel X times as strong -> size_K_X/pareto.csv
       size.py solve K I N    part I of N: the 32 leading motors K times as large, air gap kept at 0.35 mm -> size_K/solved_I.jsonl
       size.py result         -> size_result.json
Scaling used for the motors: a section K times larger with K times the ampere-turns has the same field and K^2 times the torque per metre.
So each motor is solved at its own size with the air gap 0.35/K and K times its ampere-turns; the same copper loading gives K^2 times, a factor K remains."""
import sys,os,json,csv,glob,math; H=os.path.dirname(os.path.abspath(__file__)); A=os.path.abspath(H+'/../../analysis')
def gears(K,X):
    G=A+'/gear'; W=f'{H}/size_{K:g}_{X:g}'; T=W+'/tmp_gears'; os.makedirs(T,exist_ok=True); s=open(G+'/gears.py').read(); i=s.index('def b_mesh('); j=s.index('FCX =',i); b=s[i:j]
    for a,n in(('(1500., 1000., 1.6, 2.5)',f'({1500*X}, {1000*X}, 1.6, 2.5)'),('(1250., 840., 1.3, 1.6)',f'({1250*X}, {840*X}, 1.3, 1.6)'),('p1 = 1500*',f'p1 = {1500*X}*'),('min(1500*1.6',f'min({1500*X}*1.6'),('q1 = 1000*',f'q1 = {1000*X}*'),('(2500*ym1)',f'({2500*X}*ym1)'),('(1531*',f'({1531*X}*')):
        assert a in b,a; b=b.replace(a,n)
    open(T+'/gears.py','w').write((s[:i]+b+s[j:]).replace('os.path.dirname(os.path.abspath(__file__))',repr(G))); sys.path.insert(0,T); import gears; assert gears.__file__.startswith(T)
    sys.argv=['run_pareto.py','two','--torque',str(145*K**3),'--od',str(80*K),'--out',W]
    exec(compile(open(G+'/run_pareto.py').read().replace('os.path.abspath(__file__)',repr(G+'/run_pareto.py')).replace('from gears import *','import sys; sys.path.insert(0,%r); from gears import *'%T),'run_pareto.py','exec'),dict(__name__='__main__'))
def solve(K,k,n):
    sys.path[:0]=[A+'/em',A+'/search']; import materials,em2d; from motor import Machine,Temp; from swarm import BR20,FF
    T0=materials.nu_table; os.makedirs(f'{H}/size_{K:g}',exist_ok=True); f=open(f'{H}/size_{K:g}/solved_{k}.jsonl','w')
    for d in json.load(open(H+'/candidates.json'))[k::n]:
        g=dict(d['g'],g=.35e-3/K); o=dict(id=d['id'],lev={})
        for name,b,s in(('base',1,1),('magnet',1.1,1),('steel',1,1.1)):
            em2d.nu_table=lambda m,kf=1.0,s=s,**kw: T0(m,kf*s,**kw); m=Machine(g,tol=1e-3,stat=d['stat'],rot=d['rot'],Br=b*Temp.Br(BR20[d['mg']],80.),h=1.0,kfr=1.0); m.find_d()
            q=60e6*d['r']['As']*FF*math.sqrt(2); o['lev'][name]=dict(NI=[q*K*K],T=[K*K*float(m.torque(q*K,npos=2)[0])])          # both already at the new size
        f.write(json.dumps(o)+'\n'); f.flush()
if __name__=='__main__':
    v=sys.argv
    if v[1]=='gears': gears(float(v[2]),float(v[3]))
    elif v[1]=='solve': solve(float(v[2]),int(v[3]),int(v[4]))
def result():
    """The best machine at each size, chosen again under each lever. The mass model is the one fitted at 80 mm; what is scaled, and how, stands here."""
    sys.path.insert(0,H); import numpy as np, result as r, system; from swarm import masses,coil,FF; o=[]; C=system.C; C0=dict(r.C0); B0=dict(r.B); BRG={.75:(72.,'our guess: the wide ring carried down; the maker\'s light one, 27 g, is too weak'),1.:(94.,'CRBS 608'),1.25:(122.,'CRBS 808')}
    def big(d,k):
        g={a:(v*k if a in('Rsi','Rso','hm','hry','bt','hsy','bo','ht','ht2') else v) for a,v in d['g'].items()}; g['g']=.35e-3 if k!=1 else d['g']['g']; c=coil(g,.01); q=dict(d['r'],As=c['As'],lend=c['lend'],aend=c['axial_end'],Bmin=9.)
        for L in(8,16): q[f'm{L}']={a:float(b) for a,b in masses(g,L*1e-3,FF,d['stat'],d['rot']).items()}
        return dict(d,g=g,r=q)
    for k in(.75,1.,1.25):
        S=r.S if k==1 else [json.loads(l) for f in glob.glob(f'{H}/size_{k:g}/solved_*.jsonl') for l in open(f)]; base={s['id']:big(B0[s['id']],k) for s in S}
        for x in(1,1.1): r.G[f'{k}:{x}']=r.G[x] if k==1 else gearset(f'{H}/size_{k:g}_{x:g}/pareto.csv')
        def best(lev='base',x=1,can=1.,J=60.):
            system.gears=lambda: r.G[f'{k}:{x}']; C.update(C0); C.update(Tout=140*k**3/.83,shell_g_mm=C0['shell_g_mm']*k*can,plates_g=C0['plates_g']*k*k*can,brg_g=BRG[k][0]*can,elec_g=C0['elec_g']*can,screws_g=C0['screws_g']*k*can,rotor_etc_g=C0['rotor_etc_g']*k*k*can,k3d=.305*k,len_mm=70*k)
            D=[]
            for s in S: d=json.loads(json.dumps(base[s['id']])); d['r']['NI']=s['lev'][lev]['NI'][:1]; d['r']['T']=s['lev'][lev]['T'][:1]; D.append(d)
            X,R=r.combine(D,(J,)); 
            if not len(X): return None
            j=int(np.argmin(X[:,4])); g=float(R[int(X[j,1])]['mass_g'])*C0['gear_extra']; m=float(X[j,4]); return dict(mass_g=m,motor_g=float(X[j,5]),gear_g=g,rest_g=m-g-float(X[j,5]),stack_mm=float(X[j,3]),length_mm=float(X[j,7]),ratio=float(R[int(X[j,1])]['ratio']),module=R[int(X[j,1])]['module_mm'],motor=D[int(X[j,0])]['id'])
        b=best(); e=dict(OD_mm=80*k,torque_Nm=140*k**3,Nm_per_kg=140e3*k**3/b['mass_g'],bearing=BRG[k][1],motors=len(S),gear_sets=len(r.G[f'{k}:1'][1]),best=b); 
        e['saves_pct']={n:100*(1-best(**a)['mass_g']/b['mass_g']) for n,a in(('tooth steel',dict(x=1.1)),('magnets',dict(lev='magnet')),('motor iron',dict(lev='steel')),('can, bearings, sensors',dict(can=.9)))}; o.append(e)
        print(f"{80*k:4.0f} mm {e['torque_Nm']:5.0f} N·m {b['mass_g']:6.0f} g {e['Nm_per_kg']:5.0f} N·m/kg | motor {b['motor_g']:.0f} gear {b['gear_g']:.0f} rest {b['rest_g']:.0f} | i {b['ratio']:.1f} L {b['stack_mm']:.1f} | "+', '.join(f'{n} {v:.1f}%' for n,v in e['saves_pct'].items()),len(S),e['gear_sets'])
    json.dump(o,open(H+'/size_result.json','w'),indent=1)
def gearset(p):
    import numpy as np; R=list(csv.DictReader(open(p))); return R,np.array([(float(q['ratio']),float(q['mass_g']),float(q['axial_mm']),float(q['axial_beside_motor_mm']),float(q['eff_fwd']),float(q['inertia_input_gmm2']),float(q['stage1_OD_mm'])/2,float(q['backlash_mean_arcmin'])) for q in R])
if __name__=='__main__' and v[1]=='result': result()
