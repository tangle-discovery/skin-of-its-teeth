"""Motor constants of all bought motors again, with the torque constant taken from the no-load flux instead of a torque at small current (see README.md, 'A fault we found')."""
import os,sys,json; H0=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H0+'/..',H0+'/../../analysis/em']
from predict import *; O=[]; old={r['id']:r for r in json.load(open(H0+'/../errors.json'))}
for i,d in enumerate(D):
    if 'QDD' in d['id'] or d['id'] not in old: continue
    g,L=geo(d)
    if not L: continue
    m=Machine(g,stat='M270',rot='1018',Br=1.35,h=1.,tol=1e-4); m.find_d(); k=1.5*g['p']*m.lam0; e=d.get('electrical_star_serial') or {}; f=d.get('electrical_foc') or {}
    pub=e.get('motor_constant_Nm_per_sqrtW_20C') or f.get('motor_constant_Nm_per_sqrtW'); K=km(g,L,k,FF_); o=old[d['id']]
    r=dict(id=d['id'],k_per_m=k,Km_published=pub,Km_model=K,error_pct=round(100*(K/pub-1),1) if pub else None,error_pct_before=o['Km']['error_pct'],k_before_over_now=o['k0']/(k*L)); O.append(r); print(r['id'].ljust(24),r['error_pct'],'was',r['error_pct_before'],'k ratio %.3f'%r['k_before_over_now'],flush=True); json.dump(O,open(H0+'/km_repaired.json','w'),indent=1)
E=[r['error_pct'] for r in O if r['error_pct'] is not None]; print('median',np.median(E),'range',min(E),max(E))
