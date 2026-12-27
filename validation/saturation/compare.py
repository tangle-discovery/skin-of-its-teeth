"""Scores the committed prediction by the committed rule. Nothing is tuned here."""
import json,os; import numpy as np; from scipy.interpolate import PchipInterpolator as P; H=os.path.dirname(os.path.abspath(__file__))
from ipm import *
PUB=json.load(open(H+'/bh_published.json'))
M=json.load(open(H+'/measured.json')); O={}
h=lambda b: float(np.interp(b,materials.BH['M270']['B'],materials.BH['M270']['H']))
def field(b): b2,nu,_=nu_table('M270',1.); return float(np.interp(b*b,b2,nu)*b)
OWN=json.load(open(H+'/own.json'))[0]; b2,nu,_=nu_table('CoFe',1.); Hown=float(np.interp(OWN['B_tooth']**2,b2,nu)*OWN['B_tooth'])
for c in ('prius','camry'):
    R=json.load(open(H+f'/predicted_{c}.json')); I=np.array(M[c]['I_A']); Y=np.array(M[c]['T_Nm']); X=json.load(open(H+'/after_opening_camry.json'))['B'] if c=='camry' else None; O[c]={}
    for n in ('A','B'):
        r=R[n]; i=list(r['I']); t=[max(x) for x in r['T']]; bt=list(r['Btooth'])
        if n=='B' and X: i+=X['I']; t+=[max(x) for x in X['T']]; bt+=list(X['Btooth'])
        f=P([0]+i,[0]+t); ok=I<=max(i)+1; T=f(np.minimum(I[ok],max(i))); e=100*(T/Y[ok]-1); d=np.array([field(x) for x in np.interp(I[ok],i,bt)])
        O[c][n]=dict(I=I[ok].tolist(),measured=Y[ok].tolist(),model=T.round(1).tolist(),error_pct=e.round(1).tolist(),H_tooth=d.round(0).tolist(),blind=(I[ok]<=301).tolist())
        print(c,n); [print('  %5.1f A  measured %6.1f  model %6.1f  %+5.1f%%  tooth field %6.0f A/m %s'%(a,y,q,z,k,'' if a<=301 else '(after opening)')) for a,y,q,z,k in zip(I[ok],Y[ok],T,e,d)]
    b=O[c]['B']; I_,e,d=map(np.array,(b['I'],b['error_pct'],b['H_tooth'])); low=e[(I_>=50)&(I_<=103)].mean(); full=dict(prius=180,camry=166)[c]; k=int(np.argmax(I_>=full)); g=e-low
    O[c]['score']=dict(own_depth_A_per_m=Hown,first_point_at_depth_A=float(I_[k]),e_there=float(e[k]),mean_low=float(low),g_there=round(float(g[k]),1),worst_e_blind=float(e[I_<=301].max()),worst_g_blind=round(float(g[I_<=301].max()),1)); print('  score',O[c]['score'])
    for n in ('B_M19','B_M235','B_NO20','B_kf98','B_60C'):
        r=R[n]; f=P([0]+list(R['B']['I']),[0]+[max(x) for x in R['B']['T']]); v=[]
        for j,x in enumerate(r['I']):
            kk=int(np.argmin(abs(I-x))); s=max(r['T'][j])/f(x); v.append(round(100*(float(f(I[kk]))*s/Y[kk]-1),1))
        O[c][n]=dict(I=r['I'],error_pct=v); print('  ',n,r['I'],v)
json.dump(O,open(H+'/comparison.json','w'),indent=1)
