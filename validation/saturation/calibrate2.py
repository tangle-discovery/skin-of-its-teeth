"""validation/calibrate.py once more with the turns taken correctly (see ilm.py): fit tooth, yoke, magnet strength and slot opening on ILM85x26 alone, then predict the
other seven. Same priors and weights as calibrate.py, except that the magnet strength may now go down to 1.0 T, because the old fit sat on its lower bound of 1.10."""
import os,sys,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..',H+'/../../analysis/em']
from predict import *; H=os.path.dirname(os.path.abspath(__file__))
idx={d['id']:i for i,d in enumerate(D)}
def model(name,x,full=False):
    d=D[idx[name]]; g,L=geo(d); bt,ys,br,bo=x; tp=2*np.pi*g['Rsi']/g['Q']; g=dict(g,bt=bt*tp,hsy=ys*bt*tp,bo=bo*tp); m=Machine(g,stat='M270',rot='1018',Br=br,h=1.2,tol=1e-3); m.find_d()
    tc=d['torque_current_curve']; i=np.array(tc['i_A_peak']); y=np.array(tc['T_Nm']); e=d['electrical_star_serial']; kt=e['kt_Nm_per_A_peak_phase']; N=kt/(1.5*g['p']*m.lam0*L)
    for _ in range(2): N*=kt*i[0]/(m.torque(i[0]*N,npos=4)[0]*L)
    s=range(7) if full else (2,4,6); T=np.array([m.torque(i[j]*N,npos=4)[0]*L for j in s]); r=m.solve(0,m.currents(0,60),tol=1e-6); z=m.solve(0,(0,0,0),tol=1e-6); I=m.currents(0,60); Ls=float((r['lam']-z['lam'])@I/(I@I))*L*N*N*2
    k0=1.5*g['p']*m.lam0; return dict(id=name,N=float(N),curve_err=(T/y[list(s)]-1).tolist(),L_err=Ls/e['L_line_line_H']-1,Km_per_sqrtfill=km(g,L,k0,1.0),Km=e['motor_constant_Nm_per_sqrtW_20C'])
if __name__=='__main__':
    x=np.array([.354,.40,1.10,.25]); prior=np.array([.36,.55,1.25,.25]); lo=np.array([.25,.35,1.0,.1]); hi=np.array([.55,1.0,1.42,.35]); sg=np.array([.06,.15,.08,.06]); dx=[.02,.05,.05,.03]
    f=lambda r,x: np.concatenate([np.array(r['curve_err'])/.01,[r['L_err']/.12],(x-prior)/sg*.7]); n='ILM85x26'
    for it in range(4):
        r=model(n,x); F=f(r,x); print(it,np.round(x,3),'curve%',np.round(100*np.array(r['curve_err']),1),'L%%%.0f'%(100*r['L_err']),'fill %.2f'%((r['Km']/r['Km_per_sqrtfill'])**2),flush=True)
        if it==3: break
        A=np.stack([(f(model(n,x+dx[k]*np.eye(4)[k]),x+dx[k]*np.eye(4)[k])-F)/dx[k] for k in range(4)],1); x=np.clip(x-np.linalg.lstsq(np.vstack([A,.3*np.diag(1/sg)]),np.append(F,np.zeros(4)),rcond=None)[0],lo,hi)
    fill=(r['Km']/r['Km_per_sqrtfill'])**2; O=[]
    for d in D:
        if d.get('torque_current_curve'): o=model(d['id'],x,True); o['Km_err']=o['Km_per_sqrtfill']*math.sqrt(fill)/o['Km']-1; O.append(o); print(o['id'],'curve%',np.round(100*np.array(o['curve_err']),1),'L%% %.0f'%(100*o['L_err']),'Km%% %.1f'%(100*o['Km_err']),flush=True); json.dump(dict(params=dict(zip(['tooth_over_pitch','yoke_over_tooth','Br20','opening_over_pitch'],map(float,x))),fill=fill,fitted_on=n,results=O),open(H+'/calibration2.json','w'),indent=1)
