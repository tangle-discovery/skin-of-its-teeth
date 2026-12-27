"""Best whole machine with a cycloid beside the best with planets, motor chosen again each time from the same 32. -> cycloid_result.json"""
import sys,math; from result import *; import glob
C['Tout']=140./.83; C0=dict(C)
def table(f): return [dict(architecture='cycloidal',ratio=r['ratio'],mass_g=r['mass'],axial_mm=r['axial']+6,axial_beside_motor_mm=r['axial']+6,eff_fwd=r['eff'],inertia_input_gmm2=r['J'],stage1_OD_mm=0,backlash_mean_arcmin=6.) for r in json.load(open(f))['rows']]
K=('ratio','mass_g','axial_mm','axial_beside_motor_mm','eff_fwd','inertia_input_gmm2')
def run(R,a,same_J=None):
    system.gears=lambda: (R,a); D=[]
    for s in S: d=json.loads(json.dumps(B[s['id']])); d['r']['NI']=s['lev']['base']['NI']; d['r']['T']=s['lev']['base']['T']; d['r']['Bmin']=9.; D.append(d)
    X,R=combine(D,(60.,)); 
    if same_J: X=X[X[:,9]<=same_J]
    if not len(X): return None
    x=X[np.argmin(X[:,4])]; r=R[int(x[1])]; d=D[int(x[0])]
    return dict(mass_g=float(x[4]),motor_g=float(x[5]),gear_g=float(r['mass_g'])*C0['gear_extra'],rest_g=float(x[4]-x[5])-float(r['mass_g'])*C0['gear_extra'],ratio=float(r['ratio']),eff=float(r['eff_fwd']),stack_mm=float(x[3]),length_mm=float(x[7]),heat_W=float(x[6]),felt_inertia_kgm2=float(x[9]),motor=d['id'])
def planets(d):
    R=[r for r in csv.DictReader(open(f'{H0}/{d}/pareto.csv')) if 'two-stage' in r['architecture']]
    return R,np.array([(float(r['ratio']),float(r['mass_g']),float(r['axial_mm']),float(r['axial_beside_motor_mm']),float(r['eff_fwd']),float(r['inertia_input_gmm2']),float(r['stage1_OD_mm'])/2,float(r['backlash_mean_arcmin'])) for r in R])
def rows(R,a):
    system.gears=lambda: (R,a); D=[]
    for s in S: d=json.loads(json.dumps(B[s['id']])); d['r']['NI']=s['lev']['base']['NI']; d['r']['T']=s['lev']['base']['T']; d['r']['Bmin']=9.; D.append(d)
    return combine(D,(60.,))
if __name__=='__main__':
    J=lambda f: json.load(open(H0+'/'+f)) if os.path.exists(H0+'/'+f) else None
    O=[]; P0=None; jp=None
    for name,gear,label in((1,None,'planets, landing 290 N·m'),(None,'shock_1','planets, no landing'),('cycloid','','cycloid, landing 290 N·m'),('cycloid','_0.10_0.05_0.01_145','cycloid, no landing'),('cycloid','_0.05','cycloid, half the friction'),('cycloid','_0.10_0.10','cycloid, contacts twice as stiff'),('cycloid','_0.10_0.05_0.02','cycloid, twice the clearance')):
        if name==1: q=run(*G[1]); P0=q['mass_g']; jp=q['felt_inertia_kgm2']; L=[q]
        elif name is None:
            f=next((p for p in glob.glob(H0+'/shock_1/pareto.csv')),None)
            if not f: continue
            R=[r for r in csv.DictReader(open(f)) if 'two-stage' in r['architecture']]; a=np.array([(float(r['ratio']),float(r['mass_g']),float(r['axial_mm']),float(r['axial_beside_motor_mm']),float(r['eff_fwd']),float(r['inertia_input_gmm2']),float(r['stage1_OD_mm'])/2,float(r['backlash_mean_arcmin'])) for r in R]); L=[run(R,a)]
        else:
            f=H0+f'/cycloid{gear}.json'
            if not os.path.exists(f): continue
            R=table(f)+(sum([table(x) for x in glob.glob(H0+'/cycloid_hi*.json')],[]) if gear=='' else []); a=np.array([[float(r[k]) for k in K]+[0.,6.] for r in R]); L=[run(R,a),run(R,a,jp)]
        for q,t in zip(L,(label,label+', leg feels no more rotor than ours')):
            if q is None: print(t,': none'); O.append(dict(name=t,mass_g=None)); continue
            q.update(name=t,against_planets_pct=100*(q['mass_g']/P0-1)); O.append(q); print(f"{t:72s}{q['mass_g']:6.0f} g {q['against_planets_pct']:+6.1f}%  i={q['ratio']:.1f} eff {q['eff']:.2f} motor {q['motor_g']:.0f} gear {q['gear_g']:.0f} heat {q['heat_W']:.0f} W  felt {q['felt_inertia_kgm2']:.4f} kg m2 length {q['length_mm']:.0f}")
    # The blow in a stumble is made by the rotor itself: torque = speed x sqrt(stiffness x felt inertia) (Wensing and others 2017, equation 13). Our 290 N·m belongs to our own felt inertia; let it grow and shrink with the root of it, for both kinds.
    print(); out=[]
    for kind in('planets','cycloid'):
        best_=None; tried=[]
        T=[(145*float(d[6:]),planets(d)) for d in sorted(os.path.basename(x) for x in glob.glob(H0+'/shock_*') if os.path.exists(x+'/pareto.csv'))]+[(290.,G[1])] if kind=='planets' else [(float(f.split('_')[-1][:-5]),None) for f in glob.glob(H0+'/cycloid_s_*.json')]
        for sh,t in T:
            if t is None: R=table(H0+f'/cycloid_s_0.10_0.05_0.01_{sh:.0f}.json'); t=(R,np.array([[float(r[k]) for k in K]+[0.,6.] for r in R])) if R else None
            if not t: continue
            X,R=rows(*t); need=290*np.sqrt(X[:,9]/jp); X=X[need<=sh+1e-6]; tried.append(sh)
            if len(X):
                x=X[np.argmin(X[:,4])]
                if best_ is None or x[4]<best_['mass_g']: r=R[int(x[1])]; best_=dict(name=kind+', the blow made by the rotor',mass_g=float(x[4]),ratio=float(r['ratio']),eff=float(r['eff_fwd']),gears_sized_for_Nm=sh,blow_Nm=float(290*math.sqrt(x[9]/jp)),felt_inertia_kgm2=float(x[9]),motor_g=float(x[5]),heat_W=float(x[6]),length_mm=float(x[7]))
        if best_: best_['against_planets_pct']=100*(best_['mass_g']/P0-1); best_['shocks_tried']=sorted(tried); O.append(best_); print({k:(round(v,3) if isinstance(v,float) else v) for k,v in best_.items()})
    json.dump(O,open(H0+'/cycloid_result.json','w'),indent=1)
