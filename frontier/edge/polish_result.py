"""Best machine for each landing, with ground and with polished teeth. -> polish_result.json"""
import json,os,csv; import numpy as np; H=os.path.dirname(os.path.abspath(__file__)); import result as r; o=[]
def gear(d):
    R=list(csv.DictReader(open(f'{H}/{d}/pareto.csv'))); return R,np.array([(float(q['ratio']),float(q['mass_g']),float(q['axial_mm']),float(q['axial_beside_motor_mm']),float(q['eff_fwd']),float(q['inertia_input_gmm2']),float(q['stage1_OD_mm'])/2,float(q['backlash_mean_arcmin'])) for q in R])
C=[(290,'ground','shock_2'),(290,'polished','polish_1.17_2'),(240,'ground','polish_1_1.655'),(240,'polished','polish_1.17_1.655'),(180,'ground','polish_1_1.2414'),(180,'polished','polish_1.17_1.2414')]
for l,f,d in C: r.G[d]=gear(d)
b=r.best(g='shock_2')['mass_g']
for l,f,d in C:
    m=r.best(g=d); o.append(dict(landing_Nm=l,teeth=f,mass_g=round(m['mass_g']),lighter_pct=round(100*(1-m['mass_g']/b),1),gear_g=round(m['gear_g']),ratio=m.get('ratio'))); print(o[-1])
json.dump(o,open(H+'/polish_result.json','w'),indent=1,default=float)
