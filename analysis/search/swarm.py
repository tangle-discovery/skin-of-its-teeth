"""Stage 1 and 2 of the search: motor cross-sections, solved with the saturated 2D FE model, magnets at 80 C.
usage: swarm.py worker_id seconds [random|evolve]   -> analysis/search/runs/<mode>_<id>.jsonl (every design tried is kept, failures too)"""
import sys,os,json,time,math,random,glob
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','em'))
from em2d import *; from motor import *
HERE=os.path.dirname(os.path.abspath(__file__)); FF=0.50; JS=(12e6,35e6,70e6)   # A/mm2 rms in copper
RMAX=38.5e-3   # largest motor radius; remix.py sets its own
BR20={'N48SH':1.40,'N52SH':1.44,'N45UH':1.35}; GRADES=tuple(BR20)   # grades the swarm draws from
BR20['N48UH']=1.39   # used only when the winner is frozen (short-circuit margin); typical catalogue value
TM=80.   # magnet temperature of every solve, C
COMB=[]
for Q in range(9,49,3):
    for p in range(4,27):
        w=winding(Q,p)
        if w and w[2]>0.90 and math.gcd(Q,2*p)>1 and Q/math.gcd(Q,2*p)<=24: COMB.append((Q,p,w[2]))
def sample(r):
    Q,p,_=r.choice(COMB); o=r.random()<.5; Rmax=r.uniform(34,38.5)*1e-3
    g=dict(Q=Q,p=p,outrunner=int(o),g=r.uniform(.3,.6)*1e-3,hm=r.uniform(1.,3.5)*1e-3,mag=r.choice(['parallel','radial','halbach']))
    g['alpha']=r.uniform(.45,.75) if g['mag']=='halbach' else r.uniform(.75,.95)
    phi=r.uniform(.6,1.2); by=r.uniform(.5,1.1)     # tooth and yoke widths as fractions of the pole-flux-carrying width
    if o: g['Rsi']=Rmax-(g['hm']+g['g'])-(hry:=r.uniform(.3,1.2)*.42*np.pi*Rmax/(2*p)); g['hry']=hry
    else: g['Rsi']=Rmax*r.uniform(.62,.86); g['hry']=r.uniform(.3,1.2)*.42*np.pi*g['Rsi']/(2*p)
    tp=2*np.pi*g['Rsi']/Q; g['bt']=tp*r.uniform(.3,.65); g['hsy']=g['bt']*r.uniform(.4,.9)
    if o: g['Rso']=g['Rsi']*r.uniform(.45,.85)
    else: g['Rso']=Rmax
    g['bo']=r.uniform(.8,min(3,max(.9,(tp-g['bt'])*1e3*.8)))*1e-3; g['ht']=r.uniform(.4,.9)*1e-3; g['ht2']=r.uniform(.2,1.)*1e-3
    return dict(g=g,stat=r.choice(['NO20','NO20','CoFe']),rot=r.choice(['1018','1018','CoFe']),mg=r.choice(GRADES))
def ok(d):
    g=d['g']; s=-1 if g['outrunner'] else 1
    if winding(g['Q'],g['p']) is None: return False
    Rout=g['Rso'] if s>0 else g['Rsi']+g['g']+g['hm']+g['hry']
    room=(g['Rso']-g['Rsi'])*s-g['hsy']-g['ht']-g['ht2']
    tp=2*np.pi*g['Rsi']/g['Q']; inner=2*np.pi*(g['Rso']-s*g['hsy'])/g['Q']
    gap=min(tp,inner)-g['bt']
    return (Rout<=RMAX and room>2.5e-3 and g['bo']>=.7e-3 and g['bo']<tp-g['bt']-.2e-3 and gap>1.2e-3 and g['bt']>1.2e-3 and g['hsy']>.8e-3 and
            g['hry']>.6e-3 and g['g']>=.3e-3 and g['hm']>=.8e-3 and .3<=g['alpha']<=.97 and g['Rso']>9e-3 and g['ht']>=.35e-3 and (s<0 or g['Rsi']-g['g']-g['hm']-g['hry']>9e-3))
KEYS=['Rso','Rsi','g','hm','hry','hsy','bt','bo','ht','ht2','alpha']
def evaluate(d,h=1.0):
    g=d['g']; m=Machine(g,tol=2e-3,stat=d['stat'],rot=d['rot'],Br=Temp.Br(BR20[d['mg']],TM),h=h,kfr=1.0)
    As=coil(g,1)['As']; NI=[J*As*FF*math.sqrt(2) for J in JS]; lam=m.find_d(); T=[];rip=0
    for x in NI:
        a,s,o=m.torque(x,npos=2,keep=True); T.append(a); rip=float(np.ptp(s)/a)
        if m.conv>4e-3: raise ValueError('no convergence')
    q=m.mat==3; b=o[0]['Bx'][q]*m.mdir[q,0]+o[0]['By'][q]*m.mdir[q,1]; i=np.argsort(b); w=np.cumsum(m.D[q][i]); bm=b[i][np.searchsorted(w,.01*w[-1])]
    ma={str(L):{k:float(v) for k,v in masses(g,L*1e-3,FF,d['stat'],d['rot']).items()} for L in (8,16)}
    c=coil(g,.01)
    return dict(kw=m.kw,lam=float(lam),NI=NI,T=[float(x) for x in T],rip=rip,Bmin=float(bm),m8=ma['8'],m16=ma['16'],As=c['As'],lend=c['lend'],aend=c['axial_end'],
                pfe=iron_loss(m,1.0,1000.,0.,npos=3))
def main(wid,secs,mode):
    os.makedirs(HERE+'/runs',exist_ok=True); r=random.Random(1000+wid+(500 if mode=='evolve' else 0)); f=open(f'{HERE}/runs/{mode}_{wid}.jsonl','a'); t0=time.time(); n=0
    pool=[]; tp=0; bad=0
    while time.time()-t0<secs:
        if mode=='evolve':
            if time.time()-tp>90: pool=[json.loads(x) for x in open(HERE+'/elite.jsonl')] if os.path.exists(HERE+'/elite.jsonl') else pool; tp=time.time()
            a,b=r.choice(pool),r.choice(pool); d=json.loads(json.dumps({k:a[k] for k in('g','stat','rot','mg')}))
            same=a['g']['Q']==b['g']['Q'] and a['g']['p']==b['g']['p'] and a['g']['outrunner']==b['g']['outrunner']
            sg=r.choice([.02,.06,.15])
            for k in KEYS:
                if same and r.random()<.4: d['g'][k]=a['g'][k]+r.uniform(-.2,1.2)*(b['g'][k]-a['g'][k])
                if r.random()<.5 and not(k in('Rso','Rsi') and r.random()<.5): d['g'][k]*=math.exp(r.gauss(0,sg*(.3 if k in('Rso','Rsi') else 1)))
            if r.random()<.08: d['g']['mag']=r.choice(['parallel','radial','halbach']); d['g']['alpha']=.6 if d['g']['mag']=='halbach' else .87
            if r.random()<.08: d['stat']=r.choice(['NO20','CoFe'])
            if r.random()<.08: d['rot']=r.choice(['1018','CoFe'])
            if r.random()<.08: d['mg']=r.choice(GRADES)
            if r.random()<.06:
                q,p,_=r.choice(COMB); k=d['g']['Q']/q; d['g'].update(Q=q,p=p); d['g']['bt']*=k; d['g']['hsy']*=k
        else: d=sample(r)
        if not ok(d): continue
        try: d['r']=evaluate(d); bad=0
        except Exception as e:
            d['fail']=str(e)[:80]; bad+=1
            if bad>20: sys.exit('20 failures in a row, last: '+d['fail'])   # a broken worker must not fill the disk
        f.write(json.dumps(d,default=float)+'\n'); f.flush(); n+=1
    print(wid,n,'designs in',round(time.time()-t0),'s')
if __name__=='__main__': main(int(sys.argv[1]),float(sys.argv[2]),sys.argv[3])
