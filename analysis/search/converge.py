"""Did the search converge? Best score by source, by family, and how the best improved with designs tried. -> analysis/search/convergence.json"""
import sys,os,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from system import *
D=load();S,R=combine(D);q=chosen_family(D,S,R);X=S[q];sc=X[:,4]+3*X[:,6]+.7*X[:,8]; n=X[:,0].astype(int)
best=np.full(len(D),np.inf);np.minimum.at(best,n,sc); src=np.array([d['id'].split('_')[0] for d in D]); o={}
for s in np.unique(src): k=np.where(src==s)[0]; j=k[np.argmin(best[k])]; o[s]=dict(tried=len(k),best=float(best[j]),id=D[j]['id']); print(s,o[s])
W=json.load(open(H+'/../../design.json'))['motor']['design_id']; w=[i for i,d in enumerate(D) if d['id']==W][0]; print('frozen',W,best[w],'above the best by %.2f%%'%(100*(best[w]/best.min()-1)))
fam={}
for i in np.argsort(best):
    if not np.isfinite(best[i]): break
    g=D[i]['g'];k=f"{g['Q']}/{2*g['p']}"
    if k not in fam: fam[k]=dict(best=float(best[i]),id=D[i]['id'])
print({k:round(v['best']) for k,v in list(fam.items())[:9]})
json.dump(dict(score='g + 3 g/W + 0.7 g/$',motors=len(D),actuators=len(S),by_source=o,frozen=dict(id=W,score=float(best[w]),above_best_pct=float(100*(best[w]/best.min()-1))),families=fam),open(H+'/convergence.json','w'),indent=1)
