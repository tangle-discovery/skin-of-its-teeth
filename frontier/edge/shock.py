"""The best machine for each assumed landing shock. -> shock.json"""
import json,os; H=os.path.dirname(os.path.abspath(__file__)); import result as r, csv; P={1:11.,1.25:11.,1.5:9.,1.75:4.5,2:0.,2.5:-9.}; o=[]
def gear(x): 
    R=list(csv.DictReader(open(f'{H}/shock_{x:g}/pareto.csv'))); import numpy as np
    return R,np.array([(float(q['ratio']),float(q['mass_g']),float(q['axial_mm']),float(q['axial_beside_motor_mm']),float(q['eff_fwd']),float(q['inertia_input_gmm2']),float(q['stage1_OD_mm'])/2,float(q['backlash_mean_arcmin'])) for q in R])
for x in P: r.G['s%g'%x]=gear(x)
b=r.best(g='s2')['mass_g']
for x in sorted(P):
    m=r.best(g='s%g'%x); s=100*(1-m['mass_g']/b); m.update(shock=x,saving_pct=s,predicted_saving_pct=P[x]); o.append(m); print(f"shock x{x:<4g} {m['mass_g']:.0f} g  {m['Nm_per_kg']:.0f} N·m/kg  saves {s:5.1f}%  predicted {P[x]}  gear {m['gear_g']:.0f} motor {m['motor_g']:.0f} i={m['ratio']:.1f}")
json.dump(dict(rows=o,note='computed; same candidates as result.json; clutch or spring not counted'),open(H+'/shock.json','w'),indent=1)
