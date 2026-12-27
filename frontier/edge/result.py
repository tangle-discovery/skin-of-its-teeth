"""Best possible machine under each lever, chosen again from all candidates and gear sets. -> result.json, printed table. The prediction is in PREDICTION.md, committed first."""
import sys,os,json,glob,csv; H0=os.path.dirname(os.path.abspath(__file__)); A=H0+'/../../analysis/'; sys.path[:0]=[A+'em',A+'search']
import numpy as np; from system import *; import system
C['k3d']=.305; B={d['id']:d for d in json.load(open(H0+'/candidates.json'))}; S=[json.loads(l) for f in glob.glob(H0+'/solved_*.jsonl') for l in open(f)]
def gear(x):
    R=[r for r in csv.DictReader(open(f'{H0}/gear_{x:g}/pareto.csv'))]; return R,np.array([(float(r['ratio']),float(r['mass_g']),float(r['axial_mm']),float(r['axial_beside_motor_mm']),float(r['eff_fwd']),float(r['inertia_input_gmm2']),float(r['stage1_OD_mm'])/2,float(r['backlash_mean_arcmin'])) for r in R])
G={x:gear(x) for x in(1,1.1,1.3)}; HS=('shell_g_mm','plates_g','brg_g','elec_g','screws_g','rotor_etc_g'); C0=dict(C)
def best(lev='base',J=60.,g=1,can=1.,err=.83,free_motor=False):
    system.gears=lambda: G[g]; C.update(C0); C['Tout']=140./err
    for k in HS: C[k]=C0[k]*can
    D=[]
    for s in S:
        d=json.loads(json.dumps(B[s['id']])); d['r']['NI']=s['lev'][lev]['NI']; d['r']['T']=s['lev'][lev]['T']; d['r']['Bmin']=9.; D.append(d)   # demagnetisation is not a limit in this comparison
    if free_motor: C['motor_extra']=0.
    X,R=combine(D,(J,)); 
    if free_motor: C['motor_extra']=C0['motor_extra']
    j=int(np.argmin(X[:,4])); x=X[j]; d=D[int(x[0])]; r=R[int(x[1])]
    return dict(mass_g=float(x[4]),Nm_per_kg=140e3/float(x[4]),motor_g=float(x[5]),gear_g=float(r['mass_g'])*C0['gear_extra'],rest_g=float(x[4]-x[5])-float(r['mass_g'])*C0['gear_extra'],stack_mm=float(x[3]),ratio=float(r['ratio']),motor=d['id'],QP=f"{d['g']['Q']}/{2*d['g']['p']}")
if __name__=='__main__':
    L=[('today','',{},None),('cooling','copper carries 10% more current',dict(J=66.),1.6),('magnet','remanence 10% higher',dict(lev='magnet'),1.9),('steel','iron saturates 10% higher',dict(lev='steel'),1.5),('all three','cooling, magnet and steel',dict(lev='both',J=66.),5.),
       ('gears','tooth steel carries 10% more stress',dict(g=1.1),2.0),('can','can, bearings, sensors 10% lighter',dict(can=.9),3.6),('model error','our worst torque error gone',dict(err=1.),5.),
       ('cooling x2','copper carries twice the current',dict(J=120.),10.),('magnet +30%','no such magnet exists',dict(lev='magnet_big'),None),('steel +30%','no such steel exists',dict(lev='steel_big'),None),('gears +30%','',dict(g=1.3),None),('can -30%','',dict(can=.7),None),('motor of no mass','a bound, not a machine',dict(free_motor=True),None)]
    o=[]; b=best()
    for n,t,k,p in L:
        x=best(**k); x.update(name=n,text=t,predicted_saving_pct=p,saving_pct=100*(1-x['mass_g']/b['mass_g']),same_motor=best(**k)['motor']==b['motor'] if n!='today' else True); o.append(x)
        print(f"{n:16s} {x['mass_g']:6.1f} g {x['Nm_per_kg']:6.1f} N·m/kg  saves {x['saving_pct']:5.2f}%  predicted {p}  motor {x['motor_g']:.0f} gear {x['gear_g']:.0f} rest {x['rest_g']:.0f}  i={x['ratio']:.1f} L={x['stack_mm']:.1f} {x['QP']} {x['motor']}")
    json.dump(dict(candidates=len(S),gear_sets={str(k):len(v[1]) for k,v in G.items()},rows=o,note='computed; 140 N·m left after the worst blind torque error (0.83) unless stated; N·m/kg at that same torque'),open(H0+'/result.json','w'),indent=1)
