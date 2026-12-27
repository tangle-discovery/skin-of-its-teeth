"""Five-node heat network: winding, stator iron, housing, rotor+magnets, gearbox -> ambient. Checked against maxon DT 85 published K/W."""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../em',H]
from motor import coil,masses,RHO_CU20,ACU
import gait
P=dict(k_wind=2.0,  # effective W/mK, potted stator incl. end-turn paths. Fitting maxon DT 85 M needs 2.8; that value predicts the other three within -22..+8%. 2.0 is the cautious choice

 t_liner=.15e-3,k_liner=.40,t_bond=.05e-3,k_bond=.8,  # slot liner; stator to housing adhesive (assumed)
 h_gap=70.,          # rotor to stator air film W/m2K, both surfaces (assumed, k_air/gap = .027/.4mm = 68)
 Rrh=3.5,            # rotor to housing through bearings, grease and cover air K/W (assumed)
 Rgh=.6,             # gearbox to housing K/W (assumed: ring gears bolted to the shell)
 Rha=1.5,            # housing to ambient K/W, bolted to an aluminium thigh (assumed; maxon states 1.1 for its housing on a plate)
 Tamb=25.)
def R_ws(g,L,ff=.5,p=P):
    c=coil(g,L); d=-1 if g['outrunner'] else 1; h=abs((g['Rso']-g['Rsi']))-g['hsy']-g['ht']-g['ht2']
    # heat leaves each coil side into the tooth flank, and into the yoke; end turns conduct along copper to the slot (good) 
    A=2*g['Q']*(h+c['w'])*L; return (c['w']/3/p['k_wind']+p['t_liner']/p['k_liner'])/A
def R_sh(g,L,p=P):
    d=abs(g['Rso']-g['Rsi'])/2; A=2*np.pi*g['Rso']*L; return d/(25*A*.45)+p['t_bond']/p['k_bond']/A
class Net:
    def __init__(s,D,masses_kg=None,p=None):
        """D: design.json"""
        s.p=dict(P,**(p or {})); s.D=D; m=D['motor']; g=s.g=m['g']; L=s.L=m['L']; s.ff=m.get('fill',.5); ma=masses(g,L,s.ff,m['stat'],m['rot']); s.ma=ma
        mh=(masses_kg or {}).get('housing',.10); mg=(masses_kg or {}).get('gear',D['gear'].get('mass_g',307)/1e3)
        s.C=np.array([ma['cu']*385,ma['fe']*450,mh*880,(ma['mag']+ma['yoke'])*450,mg*460])
        s.R=dict(ws=R_ws(g,L,s.ff,s.p),sh=R_sh(g,L,s.p),rs=1/(s.p['h_gap']*2*np.pi*g['Rsi']*L),rh=s.p['Rrh'],gh=s.p['Rgh'],ha=s.p['Rha'])
        G=np.zeros((5,5)); 
        def c(i,j,R): G[i,i]-=1/R;G[j,j]-=1/R;G[i,j]+=1/R;G[j,i]+=1/R
        c(0,1,s.R['ws']);c(1,2,s.R['sh']);c(1,3,s.R['rs']);c(3,2,s.R['rh']);c(4,2,s.R['gh']); G[2,2]-=1/s.R['ha']; s.G=G
        cc=coil(g,L); s.Rk=g['Q']/2*cc['lturn']/(cc['As']*s.ff)*RHO_CU20    # W per (peak A-t per coil)^2 at 20 C
    def losses(s,tq,w,Tw,kt_NI,pfe,eff=.957,Tdrag=.0,Jm=0.,acc=0.):
        """tq,w at the knee (motoring positive); kt_NI(T_motor)-> peak A-t; pfe(f_e)-> W stator iron, magnet W"""
        i=s.D['gear']['ratio']; P=tq*w; tm=np.where(P>=0,tq/(i*eff),tq*eff/i)+Jm*acc*i+Tdrag*np.sign(w); NI=kt_NI(np.abs(tm)); fe=np.abs(w)*i*s.g['p']/(2*np.pi)
        pf,pm=pfe(fe); return dict(tm=tm,NI=NI,cu=s.Rk*NI**2*(1+ACU*(Tw-20)),fe=pf,mag=pm,gear=(1-eff)*np.abs(P)+Tdrag*i*np.abs(w))
    def steady(s,L):
        """mean losses dict of functions of Tw -> temperatures"""
        T=np.full(5,60.)
        for _ in range(30):
            q=np.array([L['cu20']*(1+ACU*(T[0]-20)),L['fe'],s.p['Tamb']/s.R['ha'],L['mag'],L['gear']]); T=np.linalg.solve(-s.G,q)
        return T
def check_maxon():
    sys.path.insert(0,H+'/../../validation'); from predict import D,geo; o=[]
    for d in D:
        t=d.get('thermal') or {}
        if d['maker']=='maxon' and t.get('Rth_winding_housing_K_per_W'):
            g,L=geo(d); r=R_ws(g,L,.45)+R_sh(g,L); o.append(dict(id=d['id'],published=t['Rth_winding_housing_K_per_W'],predicted=round(r,3),error_pct=round(100*(r/t['Rth_winding_housing_K_per_W']-1)),
              tau_published=t.get('tau_winding_s'),tau_predicted=round(r*masses(g,L,.45,'M270','1018')['cu']*385,1)))
    return o
if __name__=='__main__':
    o=check_maxon(); [print(x) for x in o]; json.dump(o,open(H+'/../../validation/thermal_check.json','w'),indent=1)
