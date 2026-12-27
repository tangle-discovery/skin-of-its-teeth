"""How much the peak torque of OUR motor (design.json) moves with what we do not know: cobalt-iron curve, stacking, magnet strength, heat, gap.
Peak = 60 A/mm2 rms in the copper at the fill in design.json, current on the q axis, as in check.py. Torque per metre of stack, 2D."""
import sys,json,math,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../analysis/em',H+'/../../analysis/search']
import numpy as np, materials; from motor import *
D=json.load(open(H+'/../../design.json'))['motor']; G=D['g']; PUB=json.load(open(H+'/bh_published.json')); BR20={'N48UH':1.39}[D['mg']]
def add(n,H_,B_): materials.BH[n]=dict(B=B_,H=H_,rho=8120.)
# VAC table as quoted by two search excerpts of the maker's brochure; the PDF itself could not be opened
add('VAC optimum',[0,25,40,60,100,300,800,1600,4000,8000,16000,40000],[0,.2,.5,1.0,1.45,1.90,2.10,2.20,2.255,2.28,2.30,2.35])
add('VAC mechanical',[0,55,80,115,160,300,800,1600,4000,8000,16000,40000],[0,.2,.5,1.0,1.45,1.80,2.05,2.15,2.25,2.27,2.30,2.35])
for k in ('Hiperco-50 (FEMM)','Vanadium Permedur (FEMM)','Vanadium Permendur (FEMM)'): add(k,PUB[k]['H'],PUB[k]['B'])
def flux(m,r):
    """Mean flux density in the iron, T: worst tooth at mid height, worst yoke section behind a slot (stacking removed)."""
    g=m.g; rc=np.hypot(m.cx,m.cy); th=np.arctan2(m.cy,m.cx); tp=2*math.pi/g.Q; q0=slice(0,m.nband0); d=-1 if g.outrunner else 1
    r2=g.Rsi+d*(g.ht+g.ht2); ry=g.Rso-d*g.hsy; br=(r['Bx']*m.cx+r['By']*m.cy)/rc; bt=(-r['Bx']*m.cy+r['By']*m.cx)/rc; T=[];Y=[]
    k=np.floor((th%m.span)/tp).astype(int); body=(m.mat==1)&(abs(rc-(r2+ry)/2)<abs(ry-r2)*.3); yk=(m.mat==1)&((rc-ry)*d>0)
    off=(th%tp)/tp; mid=yk&((off<.12)|(off>.88))
    for i in range(m.nq):
        a=body&(k==i); T.append(abs((br*m.D)[a].sum()/m.D[a].sum()))
    ks=np.round((th%m.span)/tp).astype(int)%m.nq
    for i in range(m.nq):
        a=mid&(ks==i); u=bt*np.where((i==0)&((th%m.span)>m.span/2),m.anti,1.); Y.append(abs((u*m.D)[a].sum()/m.D[a].sum()))
    return max(T)/m.kf,max(Y)/m.kf
def case(name,stat='CoFe',kf=.95,br=1.,T=80.,dg=0.,J=60.,h=1.,full=False):
    g=dict(G,g=G['g']+dg*1e-3); m=Machine(g,stat=stat,rot=stat,Br=Temp.Br(BR20,T)*br,kf=kf,kfr=1.,h=h,tol=1e-4); m.find_d(); As=coil(G,.01)['As']; NI=J*1e6*As*D['fill']*math.sqrt(2)
    t,ts,o=m.torque(NI,npos=4,keep=True); b=np.array([flux(m,r) for r in o]).max(0); t0=1.5*g['p']*m.lam0*NI     # without saturation, from the no-load flux
    return dict(name=name,T=float(t),T_over_linear=float(t/t0),T_linear=float(t0),B_tooth=float(b[0]),B_yoke=float(b[1]),lam0=float(m.lam0))
CASES=[('as designed',{})]+[(k,dict(stat=k)) for k in ('VAC optimum','VAC mechanical','Vanadium Permedur (FEMM)','Vanadium Permendur (FEMM)','Hiperco-50 (FEMM)')]+[('stacking .92',dict(kf=.92)),('stacking .97',dict(kf=.97)),
 ('Br +2%',dict(br=1.02)),('Br -2%',dict(br=.98)),('magnets at 100 C',dict(T=100.)),('gap +0.03 mm',dict(dg=.03)),('gap -0.03 mm',dict(dg=-.03)),
 ('magnets 15% weaker',dict(br=.85)),('VAC optimum, stacking .92, Br -2%, 100 C, gap +0.03',dict(stat='VAC optimum',kf=.92,br=.98,T=100.,dg=.03)),('Hiperco-50 (FEMM), stacking .92, Br -2%, 100 C, gap +0.03',dict(stat='Hiperco-50 (FEMM)',kf=.92,br=.98,T=100.,dg=.03))]
if __name__=='__main__':
    o=[]
    for n,k in CASES:
        r=case(n,**k); r['change_pct']=round(100*(r['T']/(o[0]['T'] if o else r['T'])-1),2); o.append(r); print(n.ljust(60),{a:round(b,4) for a,b in r.items() if a!='name'},flush=True); json.dump(o,open(H+'/own.json','w'),indent=1)
    o=[]
    for J in (5,10,20,30,40,50,60,70,80):
        r=case(f'J {J}',J=J); r['J']=J; o.append(r); print(J,{a:round(b,4) for a,b in r.items() if a!='name'},flush=True); json.dump(o,open(H+'/own_curve.json','w'),indent=1)
