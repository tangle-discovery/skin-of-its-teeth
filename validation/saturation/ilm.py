"""The eight bought TQ motors again, now against tooth flux density and not only against current: once with the guessed iron widths of the blind test, once with
the widths fitted on ONE of them (calibration.json). Turns come from the published torque constant.
Two repairs against predict.py, found here: there the model's torque constant is read at a small current from three positions that all fall on the same phase of
the cogging, so it carries 4 to 6% of mesh torque and the turns come out as much too low. Here the turns make
the model give the published constant at rated current, as TQ defines it, and four positions are used."""
import os,sys,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..',H+'/../../analysis/em']
from predict import *; from own import flux; H=os.path.dirname(os.path.abspath(__file__))
C=json.load(open(H+'/../calibration.json'))['params']; O=[]
for i,d in enumerate(D):
    tc=d.get('torque_current_curve')
    if not tc: continue
    g0,L=geo(d); tp=2*np.pi*g0['Rsi']/g0['Q']; bt=C['tooth_over_pitch']*tp; I=np.array(tc['i_A_peak']); Y=np.array(tc['T_Nm']); kt=d['electrical_star_serial']['kt_Nm_per_A_peak_phase']
    for name,g,Br in (('guessed widths, blind',g0,1.35),('fitted on ILM85x26',dict(g0,bt=bt,hsy=C['yoke_over_tooth']*bt,bo=C['opening_over_pitch']*tp),C['Br20'])):
        m=Machine(g,stat='M270',rot='1018',Br=Br,h=1.,tol=1e-3); m.find_d(); N=kt/(1.5*g['p']*m.lam0*L); T=[];B=[]
        for _ in range(2): N*=kt*I[0]/(m.torque(I[0]*N,npos=4)[0]*L)     # TQ defines kt at rated current, the first point of the curve
        for x in I: t,_,o=m.torque(x*N,npos=4,keep=True); T.append(float(t*L)); B.append(np.array([flux(m,r) for r in o]).max(0).tolist())
        r=dict(id=d['id'],widths=name,I=I.tolist(),T_measured=Y.tolist(),T_model=T,T_over_linear_measured=(Y/(kt*I)).tolist(),T_over_linear_model=(np.array(T)/(kt*I)).tolist(),error_pct=(100*(np.array(T)/Y-1)).round(2).tolist(),B_tooth=[b[0] for b in B],B_yoke=[b[1] for b in B],turns=float(N))
        O.append(r); print(r['id'],name,'err%',r['error_pct'],'tooth',np.round(r['B_tooth'],2),'yoke',np.round(r['B_yoke'],2),flush=True); json.dump(O,open(H+'/ilm.json','w'),indent=1)
