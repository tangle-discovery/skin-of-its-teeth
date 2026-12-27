"""Python side of the browser-solver check. Draws designs from analysis/search/runs (fixed seed, one or more from every class that exists:
rotor in or out, magnet pattern, periodic or antiperiodic sector) and solves each with analysis/em/em2d.py.
The search was still adding designs when this was run, so a new draw can pick other motors; the motors compared are stored in the output.
Writes validation/browser_solver_ref.json, which test.mjs compares with."""
import sys,os,json,glob,random,math
for k in("OMP_NUM_THREADS","MKL_NUM_THREADS"): os.environ[k]="1"   # more threads only wait for each other here
import numpy as np
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'); sys.path.insert(0,R+'/analysis/em'); from motor import *
BR20={'N48SH':1.40,'N52SH':1.44,'N45UH':1.35}; cls={}
for f in sorted(glob.glob(R+'/analysis/search/runs/*_[1-6].jsonl')):
    for i,l in enumerate(open(f)):
        try: d=json.loads(l)
        except ValueError: continue
        if 'r' not in d: continue
        g=d['g']; per=(2*g['p']//math.gcd(g['Q'],2*g['p']))%2==0; d['id']=os.path.basename(f)[:-6]+':'+str(i); cls.setdefault((g['outrunner'],g['mag'],per),[]).append(d)
r=random.Random(7); pick=[]
for k in sorted(cls):
    n=1 if k[2] else 2; L=sorted(cls[k],key=lambda d:d['id'])
    a=r.choice(L); pick.append(a); co=[d for d in L if d['stat']=='CoFe' and d['id']!=a['id']]
    if n>1 and co: pick.append(r.choice(co))
D=json.load(open(R+'/design.json'))['motor']; pick.append(dict(D,id='design.json'))
out=[]
for d in pick:
    g=d['g']; o=dict(id=d['id'],motor={k:d[k] for k in('g','stat','rot','mg')},stored=d.get('r') and {k:d['r'][k] for k in('lam','NI','T')},h={})
    NI=d['r']['NI'] if 'r' in d else [J*coil(g,1)['As']*.5*math.sqrt(2) for J in(12e6,35e6,70e6)]; o['NI']=NI
    for h in(1.0,1.4):
        m=Machine(g,stat=d['stat'],rot=d['rot'],Br=Temp.Br(BR20[d['mg']],80.),h=h,kfr=1.0,tol=1e-6); lam=m.find_d(); T=[];S=[]
        for x in NI: a,s,q=m.torque(x,npos=2,keep=True); T.append(a); S.append(s.tolist())
        A=q[0]['A']; o['h'][str(h)]=dict(nn=int(m.nn),ntri=len(m.T),Nb=int(m.Nb),t=m.t,anti=m.anti,lam=lam,T=T,Tpos=S,A=[float('%.6g'%v) for v in A[::7]],Amax=float(abs(A).max()))
    out.append(o); print(o['id'],g['Q'],g['p'],o['h']['1.0']['T'],flush=True)
json.dump(out,open(R+'/validation/browser_solver_ref.json','w'),default=float)
