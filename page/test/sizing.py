"""Fresh python answers for sizing.test.mjs: runs system.combine on the motors in atlas.json's own order, at three torques. Prints JSON."""
import sys,os,json; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../../analysis/search'); import system as S
a=json.load(open(H+'/../data/atlas.json')); ids=a['cols']['id']; D={d['id']:d for d in S.load()}; r=np.random.default_rng(7); pick=[ids[i] for i in r.permutation(len(ids))[:150]]; o=[]
# same inputs as the page (the constants and gear table inside atlas.json), so this tests the algebra and not whether another file has moved on since
now=dict(S.C); S.C.update({k:v for k,v in a['model'].items() if k in S.C}); G=a['gears']
S.gears=lambda:([dict(architecture=g['arch'],ratio=g['ratio']) for g in G],np.array([[g[k] for k in('ratio','mass_g','axial','axial_beside','eff','J_gmm2','s1_R','backlash')] for g in G],float))
T0=S.C['Tout']
for T in(100,140,190):
    S.C['Tout']=T*T0/140; A,_=S.combine([D[i] for i in pick]); s=A[:,4]+3*A[:,6]+.7*A[:,8]
    for n in np.unique(A[:,0]):
        q=np.where(A[:,0]==n)[0]; b=A[q[np.argmin(s[q])]]; o.append(dict(zip(S.COLS,map(float,b)),knee=T,id=pick[int(n)]))
json.dump(dict(rows=o,stale=[k for k in now if a['model'].get(k)!=now[k]],tried=[[i,T] for i in pick for T in(100,140,190)]),sys.stdout)
