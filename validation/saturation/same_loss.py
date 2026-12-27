"""The error that applies to a motor designed by copper loss, as ours is: torque predicted over torque measured at the same copper loss, so that turns drop out.
Copper loss of the bought motor = 0.75 I^2 R (line to line, 20 C), published. Our ampere-turns for that loss come from our rules for the unpublished slot: copper fill .45 and our end turns.
error at small current = motor-constant error; error at 4 times rated = the product of motor-constant error and saturation error."""
import os,sys,json; H0=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H0,H0+'/..',H0+'/../../analysis/em']
from predict import *; H=H0; O=[]
for i,d in enumerate(D):
    tc=d.get('torque_current_curve')
    if not tc: continue
    g,L=geo(d); e=d['electrical_star_serial']; I=np.array(tc['i_A_peak']); Y=np.array(tc['T_Nm']); P=.75*I**2*e['R_line_line_ohm_20C']
    m=Machine(g,stat='M270',rot='1018',Br=1.35,h=1.,tol=1e-3); m.find_d(); NI=np.sqrt(P/copper_loss(g,L,1.,FF_)); k=1.5*g['p']*m.lam0*L
    T=np.array([m.torque(x,npos=4)[0]*L for x in NI]); Km=k/math.sqrt(copper_loss(g,L,1.,FF_)); r=dict(id=d['id'],Km_error_pct=100*(Km/e['motor_constant_Nm_per_sqrtW_20C']-1),J_A_mm2=(NI/math.sqrt(2)/(coil(g,L)['As']*FF_)/1e6).tolist(),T_model=T.tolist(),T_measured=Y.tolist(),error_pct=(100*(T/Y-1)).round(2).tolist()); O.append(r)
    print(r['id'],'Km %+.1f'%r['Km_error_pct'],'err',r['error_pct'],'J',np.round(r['J_A_mm2'],1),flush=True); 
E=1+np.array([r['error_pct'] for r in O])[:,-1]/100; med,wst=float(np.median(E)),float(E.max())
out=dict(what='torque predicted over torque measured at the same copper loss, at 4 times rated current, eight ILM motors, widths guessed blind',median=round(med,3),worst=round(wst,3),knockdown_median=round(1/med,3),knockdown_worst=round(1/wst,3),
 our_peak_J_A_mm2=60,warning='the error still climbs where the data stop, and six of the eight stop at 24 to 48 A/mm2',motors=[dict(id=r['id'],J_at_4x=round(r['J_A_mm2'][-1],1),error_at_4x_pct=r['error_pct'][-1],climb_pct_per_10_A_mm2=round((r['error_pct'][-1]-r['error_pct'][-2])/(r['J_A_mm2'][-1]-r['J_A_mm2'][-2])*10,1),**{k:v for k,v in r.items() if k!='id'}) for r in O])
json.dump(out,open(H+'/same_loss.json','w'),indent=1); print({k:v for k,v in out.items() if k!='motors'}); [print(m['id'],m['J_at_4x'],m['error_at_4x_pct'],m['climb_pct_per_10_A_mm2']) for m in out['motors']]
