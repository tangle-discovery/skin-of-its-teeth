"""Pick the winner from all runs and write its motor and gear into design.json. Score = mass[g] + 3 g per watt of duty heat + 0.7 g per dollar."""
import sys,json,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from system import *
def pick(show=6):
    D=load();S,R=combine(D);X=S[chosen_family(D,S,R)];o=np.argsort(X[:,4]+3*X[:,6]+.7*X[:,8]);seen=[]
    for j in o:
        n=int(X[j,0]);
        if n in seen: continue
        seen.append(n); print('%.0f'%(X[j,4]+3*X[j,6]+.7*X[j,8]),D[n]['id'],line(D,R,X[j]))
        if len(seen)>=show: break
    return D,R,X[o[0]]
if __name__=='__main__':
    D,R,s=pick()
    if len(sys.argv)>1:
        d=D[int(s[0])];r=dict(R[int(s[1])]); F=H+'/../../design.json'; v=json.load(open(F)); zz=[[int(''.join(c for c in t if c.isdigit())) for t in p.split()] for p in r['teeth'].split('/')]; q=lambda k:[float(x) for x in str(r[k]).split('/')]
        v['version']=sys.argv[1]; v.setdefault('loads',dict(peak_Nm=145,shock_Nm=290,radial_N=2000,tilt_Nm=60)); v['motor']=dict(design_id=d['id'],g={k:(round(x,6) if isinstance(x,float) else x) for k,x in d['g'].items()},stat=d['stat'],rot=d['rot'],mg=d['mg'],fill=FF,L=round(float(s[3])*1e-3,4))
        v['gear']=dict(type='two_stage_planetary',ratio=round(float((1+zz[0][2]/zz[0][0])*(1+zz[1][2]/zz[1][0])),4),stages=[dict(zs=z[0],zp=z[1],zr=z[2],n=int(q('planets')[k]),m_mm=q('module_mm')[k],b_mm=q('face_mm')[k],a_mm=q('centre_mm')[k],xs=q('x_sun')[k],xp=q('x_planet')[k],xr=q('x_ring')[k]) for k,z in enumerate(zz)],pareto_row=r)
        v['envelope_mm']=dict(d=80,l=round(float(s[7]),1)); v['search_estimate']=dict(zip(COLS[2:],map(float,s[2:]))); json.dump(v,open(F,'w'),indent=1); print('frozen',sys.argv[1])
