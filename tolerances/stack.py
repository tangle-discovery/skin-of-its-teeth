"""What the tolerances do, in units you can feel. Air gap, magnetic side pull, cogging from uneven magnets, play at the foot.
usage: stack.py [--fe]   --fe re-solves the cogging sensitivity (about a minute); otherwise the stored one is used. -> tolerances/result.json"""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../analysis/em',H+'/../analysis/search']
from motor import *; from swarm import BR20
O=os.environ.get('KNEE_OUT') or H; D=json.load(open(os.environ.get('KNEE_DESIGN') or H+'/../design.json')); m=D['motor']; g=m['g']; L=m['L']; i=D['gear']['ratio']; LF=.42; rng=np.random.default_rng(7)
# (name, half-width mm on RADIUS, how it is held to that, what it does: "off" moves the rotor off centre, "gap" narrows the gap all round or in places)
# normal, +-3 sigma = half-width. Assumed shop tolerances, except the three shrink lines: contact finite elements, analysis/structure/stator_fit_fe.py
GAP=[('stator bore, wire-cut in the bonded stack, never ground',.005,'+-0.010 on diameter, assumed','gap'),('stator bore to its own outside',.005,'both cut in one setting, assumed','off'),
 ('shrink: what is left after cutting the bore 0.033 larger',.002,'fit bored to each measured stack','gap'),('shrink: taper along the length',.011,'computed','gap'),('shrink: out of round beside the stop teeth',.0075,'highest minus lowest; the two finest meshes give 7.3 and 7.5 um','gap'),('shrink: out of round from ribs',.0034,'computed','gap'),
 ('housing bore to front bearing seat',.010,'one clamping, coaxial 0.02','off'),('rear cover spigot',.012,'H7/g6','off'),('rear bearing play and fit',.006,'C2 clearance, light press','off'),('front bearing play and fit',.006,'C2 clearance','off'),
 ('front bearing seat looser when hot, 90 C',.008,'aluminium lets go of the steel ring; computed, analysis/structure/hot_fits.py','off'),('rear bearing seat looser when hot, 90 C',.004,'the same','off'),
 ('rotor ring runout',.010,'turned on its own bearing seats','off'),('magnet face, ground after bonding',.015,'+-0.03 on diameter','gap'),('banding sleeve thickness',.010,'if fitted','gap')]
def gap():
    t=np.array([x[1] for x in GAP]); o=np.array([x[3]=='off' for x in GAP]); n=200000; s=(rng.normal(size=(n,len(t)))*t/3); off=np.abs(s[:,o].sum(1)); size=s[:,~o].sum(1); mn=g['g']*1e3-off-np.abs(size)
    return dict(nominal_mm=g['g']*1e3,worst_case_min_mm=g['g']*1e3-t.sum(),stat_min_3sigma_mm=float(np.quantile(mn,.00135)),items=[dict(name=a,half_mm=b,how=c,kind=k) for a,b,c,k in GAP],ecc_rms_mm=float(np.sqrt((off**2).mean())),ecc_worst_mm=float(t[o].sum()))
def pull(B,ecc):
    """Side pull N of a rotor off centre by ecc (mm): B^2/(2 mu0) x pi r L x ecc/effective gap. Linear, no saturation: an upper bound."""
    r=g['Rsi']; ge=(g['g']+g['hm']/1.05)*1e3; return B**2/(2*MU0)*np.pi*r*L*2*ecc/ge
def fe():
    kw=dict(stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],20)); Q,p=g['Q'],g['p']; t=math.gcd(Q,2*p)
    c,s=cogging(g,n=8,h=1.0,ha=.3,nlay=2,**kw)
    # response to one pole 1% strong: solve over one slot pitch, subtract the perfect machine
    n=12; ha=.45; per=Q//t; k=max(1,round(900/ha/t/(per*n))); Nb=per*n*k; out=[]
    lp=2*(2*p//t); 
    M=Machine(g,h=1.2,ha=ha,nlay=1,Nb=Nb,**kw); im=np.where(M.mat==3)[0]; pole=M.aux[im]//4; base=M.fm.copy(); num=1/(MU0*M.mur); q=im[pole==0]
    d=np.zeros(M.nn); f=num*M.Br*.01*(M.mdir[q,0:1]*M.c[q]-M.mdir[q,1:2]*M.b[q])/2; np.add.at(d,M.T[q],f*M.S[q])
    for j in range(n):
        M.fm=base; a=M.solve(j*k,(0,0,0),tol=1e-7)['T']; M.fm=base+d; b=M.solve(j*k,(0,0,0),tol=1e-7)['T']; out.append((b-a)/t)   # one sector's share: one pole out of 2p
    M.fm=base; r=M.solve(0,(0,0,0)); q=slice(M.nband0,None); rr=np.hypot(M.cx[q],M.cy[q]); Br=(r['Bx'][q]*M.cx[q]+r['By'][q]*M.cy[q])/rr; Bg=float(np.sqrt((Br**2*M.D[q]).sum()/M.D[q].sum()))
    return dict(cog_pp=c*L,cog=(s*L).tolist(),one_pole_1pct=(np.array(out)*L).tolist(),Bgap_rms=Bg)
def cog_mc(F,sig=1.0):
    """Every magnet pole has its own strength (sigma 1%): sum the 2p responses, each shifted by its pole angle, over one slot pitch."""
    r=np.array(F['one_pole_1pct']); Q,p=g['Q'],g['p']; n=len(r); fr=np.fft.fft(r)/n; k=np.fft.fftfreq(n,1/n); th=np.linspace(0,1,48,endpoint=False); pp=[]
    ph=np.exp(-2j*np.pi*np.outer(np.arange(2*p)*Q/(2*p),k)); 
    for _ in range(4000):
        e=rng.normal(0,sig,2*p); c=(e[:,None]*ph).sum(0)*fr; pp.append(np.ptp((c[None,:]*np.exp(2j*np.pi*np.outer(th,k))).sum(1).real))
    return dict(median_pp=float(np.median(pp)),p95_pp=float(np.quantile(pp,.95)))
def main():
    fn=O+'/fe.json'
    if '--fe' in sys.argv or not os.path.exists(fn): F=fe(); json.dump(F,open(fn,'w'))
    else: F=json.load(open(fn))
    G=gap(); o=dict(design=D['version'],gap=G,Bgap_rms_T=F['Bgap_rms'],side_pull_N=dict(at_rms_ecc=pull(F['Bgap_rms'],G['ecc_rms_mm']),at_worst_ecc=pull(F['Bgap_rms'],G['ecc_worst_mm']),rotor_touching=pull(F['Bgap_rms'],g['g']*1e3)),
      axial_insertion_N=F['Bgap_rms']**2/(2*MU0)*2*np.pi*g['Rsi']*(g['g']+g['hm']/1.05),cogging_perfect_pp_mNm=F['cog_pp']*1e3,cogging_uneven_magnets_mNm={k:v*1e3 for k,v in cog_mc(F).items()})
    tot=o['cogging_perfect_pp_mNm']/1e3+o['cogging_uneven_magnets_mNm']['p95_pp']/1e3; o['at_knee_pp_Nm']=tot*i; o['at_foot_pp_N']=tot*i/LF
    json.dump(o,open(O+'/tolerances.json' if O!=H else H+'/result.json','w'),indent=1,default=float); return o
if __name__=='__main__': print(json.dumps({k:v for k,v in main().items() if k!='gap'},indent=1,default=float))
