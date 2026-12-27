"""What does it cost to avoid the two-lobed force? Best actuator in the map for each number of lobes (gcd of slots and poles), same torque, same checks as the search. -> lobes.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/search',R0+'/analysis/em']
import system as S
D=[d for d in S.load() if 'r' in d]; X,R=S.combine(D); n=X[:,0].astype(int)
mk=np.array([S.makeable(d['g']) for d in D]); lob=np.array([math.gcd(d['g']['Q'],2*d['g']['p']) for d in D]); out={}
for lab,flt in (('all',np.ones(len(D),bool)),('makeable',mk)):
    o={}
    for l in sorted(set(lob)):
        q=flt[n]&(lob[n]==l)
        if not q.any(): continue
        # best (lightest) system of every motor, then the lightest few motors
        best={}; 
        for r in X[q]:
            k=int(r[0]); 
            if k not in best or r[4]<best[k][4]: best[k]=r
        b=sorted(best.values(),key=lambda r:r[4]); g=D[int(b[0][0])]['g']; o[int(l)]=dict(motors=len(b),lightest_actuator_g=round(b[0][4],1),motor_g=round(b[0][5],1),tenth_g=round(b[min(9,len(b)-1)][4],1),slots=g['Q'],poles=2*g['p'],id=D[int(b[0][0])]['id'],back_iron_mm=round(g['hsy']*1e3,2),outrunner=g['outrunner'])
    out[lab]=o
out['solved']=len(D); out['share_with_two_lobes_among_lightest_100_makeable']=None
best={}
for r in X[mk[n]]:
    k=int(r[0]); best[k]=min(best.get(k,9e9),r[4])
top=sorted(best,key=best.get)[:100]; out['share_with_two_lobes_among_lightest_100_makeable']=float(np.mean(lob[top]==2)); print(json.dumps(out,indent=1)); json.dump(out,open(H+'/lobes.json','w'),indent=1)
