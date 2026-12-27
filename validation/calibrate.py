"""Second question: do sensible internals explain the misses? Fit tooth width, yoke, magnet strength and slot opening on ONE motor
(ILM85x26: Km is matched through copper fill), then predict the other seven measured curves and all inductances with the same ratios."""
import sys,json; from predict import *
from scipy.optimize import least_squares
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
idx={d['id']:i for i,d in enumerate(D)}
def model(a):
    name,x=a; d=D[idx[name]]; g,L=geo(d); bt,ys,br,bo=x; tp=2*np.pi*g['Rsi']/g['Q']
    g=dict(g,bt=bt*tp,hsy=ys*bt*tp,bo=bo*tp); m=Machine(g,stat='M270',rot='1018',Br=br,h=1.2,tol=1e-3); m.find_d()
    tc=d['torque_current_curve']; i=np.array(tc['i_A_peak']); y=np.array(tc['T_Nm']); kt=d['electrical_star_serial']['kt_Nm_per_A_peak_phase']
    k0=m.torque(60,npos=2)[0]/60*L; N=kt/k0; s=[0,2,4,6]; T=np.array([m.torque(i[j]*N,npos=2)[0]*L for j in s]); 
    r=m.solve(0,m.currents(0,60),tol=1e-6);z=m.solve(0,(0,0,0),tol=1e-6);I=m.currents(0,60);Ls=float((r['lam']-z['lam'])@I/(I@I))*L*N*N*2
    c=coil(g,L); return dict(id=name,N=float(N),curve_err=(T/y[s]-1).tolist(),L_err=Ls/d['electrical_star_serial']['L_line_line_H']-1,Km_per_sqrtfill=km(g,L,k0/L,1.0),Km=d['electrical_star_serial']['motor_constant_Nm_per_sqrtW_20C'])
def par(x): 
    dx=[.02,.05,.05,.03]; J=[('ILM85x26',list(x))]+[('ILM85x26',[v+(dx[j] if j==k else 0) for j,v in enumerate(x)]) for k in range(4)]
    return J,dx
if __name__=='__main__':
    x=np.array([.36,.55,1.25,.25]); lo=np.array([.25,.35,1.1,.1]); hi=np.array([.55,1.0,1.42,.35]); prior=x.copy(); sg=np.array([.06,.15,.08,.06])
    f=lambda r,x: np.concatenate([np.array(r['curve_err'])/.01,[r['L_err']/.12],(x-prior)/sg*.7])
    with ProcessPoolExecutor(5) as ex:
        for it in range(4):
            J,dx=par(x); R=list(ex.map(model,J)); F=[f(r,j[1]) for r,j in zip(R,J)]; A=np.stack([(F[k+1]-F[0])/dx[k] for k in range(4)],1)
            print(it,np.round(x,3),'curve%',np.round(100*np.array(R[0]['curve_err']),1),'L%',round(100*R[0]['L_err']),'fill for Km %.2f'%((R[0]['Km']/R[0]['Km_per_sqrtfill'])**2),flush=True)
            if it<3: x=np.clip(x-np.linalg.lstsq(np.vstack([A,.3*np.diag(1/sg)]),np.append(F[0],np.zeros(4)),rcond=None)[0],lo,hi)
        fill=(R[0]['Km']/R[0]['Km_per_sqrtfill'])**2
        names=[d['id'] for d in D if d.get('torque_current_curve')]; O=list(ex.map(model,[(n,list(x)) for n in names]))
    for o in O: o['Km_err']=o['Km_per_sqrtfill']*math.sqrt(fill)/o['Km']-1; print(o['id'],'curve%',np.round(100*np.array(o['curve_err']),1),'L%',round(100*o['L_err']),'Km%',round(100*o['Km_err'],1))
    json.dump(dict(params=dict(zip(['tooth_over_pitch','yoke_over_tooth','Br20','opening_over_pitch'],map(float,x))),fill=fill,fitted_on='ILM85x26',results=O),open(H+'/calibration.json','w'),indent=1)
