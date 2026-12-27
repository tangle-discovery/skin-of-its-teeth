"""From a cross-section to numbers: torque curve, copper loss, iron loss, cogging, demagnetisation, mass. Per metre unless a length is given."""
import numpy as np, math
try: from .em2d import Machine,Geo,winding,MU0
except ImportError: from em2d import Machine,Geo,winding,MU0
RHO_CU20=1.724e-8; ACU=0.00393; D_CU=8960.; D_MAG=7600.
D_FE={'NO20':7650.,'M270':7650.,'CoFe':8120.,'1018':7870.}
# loss model P[W/kg]=kh f B^2 + kc (f B)^2, fitted to maker-typical points (assumed-typical; see NOTES)
#   NO20 0.2 mm: 12 W/kg at 1 T 400 Hz; 1.6 at 1 T 50 Hz-ish hysteresis share.  M270-35A: 1.1 W/kg@1T50Hz, 19@1T400Hz
LOSS={'NO20':(0.0235,1.6e-5),'M270':(0.0205,6.6e-5),'CoFe':(0.0170,3.4e-5),'1018':(0.06,2.5e-3)}
class Temp:
    @staticmethod
    def Br(Br20,T): return Br20*(1-0.0011*(T-20))
    @staticmethod
    def Hcj(H20,T): return H20*(1-0.0055*(T-20))
def coil(g,L,over=1.0e-3):
    """Coil-side area, centroid width, mean turn length for tooth coils on a stack L."""
    d=-1 if g['outrunner'] else 1; rt=g['Rsi']+d*(g['ht']+g['ht2']); ry=g['Rso']-d*g['hsy']
    A=abs(ry**2-rt**2)/2*2*np.pi/g['Q']-abs(ry-rt)*g['bt']; As=A/2
    w=As/abs(ry-rt)                                    # mean width of one coil side
    lend=np.pi*(g['bt']/2+w/2)                           # half-round end turn at mid coil
    return dict(As=As,w=w,lend=lend,lturn=2*(L+lend),axial_end=w+over)
def masses(g,L,ff,stat='NO20',rot='NO20',kf=.95,Lm=None):
    d=-1 if g['outrunner'] else 1; Lm=Lm or L
    Rs=g['Rsi'];Rm=Rs-d*g['g'];Rmb=Rm-d*g['hm'];Rrb=Rmb-d*g['hry'];ry=g['Rso']-d*g['hsy']
    c=coil(g,L); teeth=g['Q']*(abs(ry-Rs)*g['bt']+(2*np.pi*Rs/g['Q']-g['bt']-g['bo'])*(g['ht']+g['ht2']/2))
    fe=(np.pi*abs(g['Rso']**2-ry**2)+teeth)*L*kf*D_FE[stat]
    cu=g['Q']*c['As']*ff*c['lturn']*D_CU
    mg=np.pi*abs(Rm**2-Rmb**2)*(1 if g['mag']=='halbach' else g['alpha'])*Lm*D_MAG
    ry_=np.pi*abs(Rmb**2-Rrb**2)*Lm*D_FE[rot]
    J=mg*(Rm**2+Rmb**2)/2+ry_*(Rmb**2+Rrb**2)/2
    return dict(fe=fe,cu=cu,mag=mg,yoke=ry_,total=fe+cu+mg+ry_,J=J)
def copper_loss(g,L,NI_pk,ff,T=20.):
    """W total for peak ampere-turns per coil side NI_pk."""
    c=coil(g,L); rho=RHO_CU20*(1+ACU*(T-20))
    return g['Q']*NI_pk**2/2*rho*c['lturn']/(c['As']*ff)
def J_rms(g,NI_pk,ff): return NI_pk/math.sqrt(2)/(coil(g,1)['As']*ff)
def km(g,L,TperA_m,ff,T=20.):
    """Motor constant N·m/sqrt(W) from low-current torque per metre per peak ampere-turn."""
    return TperA_m*L/math.sqrt(copper_loss(g,L,1.,ff,T))
def iron_loss(m,L,f_e,NI=0.,npos=6,gamma=0.):
    """Stator iron loss W at electrical frequency f_e, from the peak-to-peak swing of B in each element over half a cycle."""
    if not hasattr(m,'th0'): m.find_d()
    half=m.Nb//m.npo; o=[]
    for k in range(npos):
        sh=int(round(k*half/npos)); r=m.solve(sh,m.currents(sh,NI,gamma)); o.append(np.stack([r['Bx'],r['By']]))
    o=np.array(o); o=np.concatenate([o,-o]) ; q=m.mat==1     # half-wave symmetry
    if m.anti: pass
    B2=(((o[:,:,q].max(0)-o[:,:,q].min(0))/2)**2).sum(0)/m.kf**2
    kh,kc=LOSS[m.stat]; # include harmonics through mean square derivative
    dB=np.diff(np.concatenate([o[:,:,q],o[:1,:,q]]),axis=0)*(2*npos)*f_e/m.kf; ms=(dB**2).sum(1).mean(0)
    w=kh*f_e*B2+kc*ms/(2*np.pi**2)
    return float((w*m.D[q]).sum()*m.t*L*m.kf*D_FE[m.stat]*1.6)   # 1.6: build factor for cutting/stacking (assumed)
def demag_field(m,NI,npos=2,gamma=0.):
    """Lowest 1st-percentile (area-weighted) B along the magnetisation in magnets, T, over positions."""
    o=[]; q=m.mat==3
    for k in range(npos):
        sh=int(round(k*m.Nb/(m.npo*3)/npos)); r=m.solve(sh,m.currents(sh,NI,gamma))
        b=r['Bx'][q]*m.mdir[q,0]+r['By'][q]*m.mdir[q,1]; i=np.argsort(b); w=np.cumsum(m.D[q][i]); o.append(b[i][np.searchsorted(w,.01*w[-1])])
    return min(o)
def cogging(g,n=8,ha=.12,h=.7,nlay=2,**kw):
    """Peak-to-peak cogging torque per metre over one period 360/lcm(Q,2p). Angular mesh is refined separately and the band
    pitch is an exact fraction of the period, so the sampling never lands between nodes."""
    t=math.gcd(g['Q'],2*g['p']); nper=math.lcm(g['Q'],2*g['p'])//t       # periods in the sector
    k=max(1,int(round(900/ha/t/(nper*n)))); Nb=nper*n*k
    m=Machine(g,h=h,ha=ha,nlay=nlay,Nb=Nb,**kw)
    x=np.array([m.solve(j*k,(0,0,0),tol=1e-7)['T'] for j in range(n)])
    return float(np.ptp(x)),x
