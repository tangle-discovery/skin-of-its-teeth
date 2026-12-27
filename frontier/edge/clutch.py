"""If a slipping clutch between gearbox and leg capped the blow, whatever the rotor: best machine of each kind against the cap. The difference is what the clutch may weigh. -> clutch.json"""
import sys,math; from result import *; import glob; from cycloid_machine import table,rows,planets,K
C['Tout']=140./.83; o=[]
def light(R,a): X,_=rows(R,a); x=X[np.argmin(X[:,4])]; return float(x[4]),float(R[int(x[1])]['ratio']),float(x[9])
P={145*float(os.path.basename(d)[6:]):light(*planets(os.path.basename(d))) for d in glob.glob(H0+'/shock_*') if os.path.exists(d+'/pareto.csv')}
Y={}
for f in glob.glob(H0+'/cycloid_s_*.json'):
    R=table(f)
    if R: Y[float(f.split('_')[-1][:-5])]=light(R,np.array([[float(r[k]) for k in K]+[0.,6.] for r in R]))
s=sorted(P); m=np.minimum.accumulate([P[k][0] for k in s][::-1])[::-1]
for c in sorted(Y):
    p=float(np.interp(c,s,m)) if c<=s[-1] else None; o.append(dict(cap_Nm=c,cycloid_g=round(Y[c][0]),cycloid_ratio=Y[c][1],felt_inertia_kgm2=round(Y[c][2],3),planets_g=None if p is None else round(p),clutch_may_weigh_g=None if p is None else round(p-Y[c][0]),against_ours_uncapped_g=round(P[290.][0]-Y[c][0]))); print(o[-1])
json.dump(o,open(H0+'/clutch.json','w'),indent=1)
