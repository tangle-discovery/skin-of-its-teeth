"""Hand calculation for hand.md: slotless surface-magnet field (Zhu & Howe form, infinite-permeability iron), Carter, winding factor.
Magnetised layer r in [magnet], relative permeability mur, bounded by iron at r=Rb (behind magnet) and r=Rs (bore).
The boundary-value problem is solved harmonic by harmonic; n*p is large so powers are scaled. No finite elements, no saturation."""
import numpy as np, math, json, os
from materials import nu_table
MU0=4e-7*np.pi
def carter(g,bo,tp,hm,mur):
    ge=g+hm/mur; x=bo/2/ge
    gam=4/np.pi*(x*math.atan(x)-math.log(math.sqrt(1+x*x)))
    return tp/(tp-gam*ge)
def Mn(n,p,alpha,mag,out):
    """Fourier coefficients of magnetisation/ (Br/mu0): Mr=sum mr cos(n p t), Mt=sum mt sin(n p t); numeric quadrature."""
    t=(np.arange(20000)+.5)/20000*np.pi/p-np.pi/2/p; e=alpha*np.pi/2/p; main=abs(t)<e
    if mag=='parallel': r=np.where(main,np.cos(t),0);q=np.where(main,-np.sin(t),0)
    else:
        d=1 if out else -1                    # side blocks: uniform, tangential at the pole edge, pointing to the pole feeding the gap
        a=np.sign(t)*np.pi/2/p; s=np.sign(t)*d
        r=np.where(main,np.cos(t),s*np.sin(t-a)); q=np.where(main,-np.sin(t),s*np.cos(t-a))
    w=np.pi/p/20000*2*p/np.pi
    return (r*np.cos(n*p*t)).sum()*w,(q*np.sin(n*p*t)).sum()*w
def bore_field(p,Rs,Rm,Rb,Br,mur,alpha,mag,n=1):
    """Peak of harmonic n of the radial field at the bore Rs. Scalar potential phi=f(r)cos(npt); H=-grad phi."""
    k=n*p; out=Rs<Rb; mr,mt=[Br/MU0*x for x in Mn(n,p,alpha,mag,out)]
    # magnet: lap(phi)=div(M)/mur; M const in r -> div M=(mr+k*mt)/r cos ; particular phi=c r, c(1-k^2)=(mr+k mt)/mur
    c=(mr+k*mt)/mur/(1-k*k); u=lambda r,R:(r/R)**k; v=lambda r,R:(R/r)**k
    # unknowns: magnet a,b ; gap e,f with scale radius Rm;  phi=0 at Rb and Rs; phi and Br continuous at Rm
    A=np.array([[u(Rb,Rm),v(Rb,Rm),0,0],[0,0,u(Rs,Rm),v(Rs,Rm)],[1,1,-1,-1],[-mur*k/Rm,mur*k/Rm,k/Rm,-k/Rm]])
    a,b,e,f=np.linalg.solve(A,[-c*Rb,0,-c*Rm,mur*c-mr])
    return MU0*(-k/Rs)*(e*u(Rs,Rm)-f*v(Rs,Rm))
def saturate(phi,F0,G,p,kf=.95):
    """One-loop magnetic circuit per pole: x F0 + tooth drop + half a pole pitch of each yoke = F0, all flux scaled by x."""
    b2,nu,_=nu_table('NO20',kf); H=lambda B: np.interp(np.minimum(B*B,9),b2,nu)*B
    d=-1 if G['outrunner'] else 1; Rs=G['Rsi']; ltooth=abs(G['Rso']-Rs)-G['hsy']; s=np.sin((np.arange(50)+.5)/50*np.pi/2)
    Rr=Rs-d*(G['g']+G['hm']+G['hry']/2); Ry=G['Rso']-d*G['hsy']/2; kp=math.sin(p*np.pi/G['Q'])
    def f(x):
        bt=x*phi*kp/G['bt']; drop=H(bt)*ltooth+sum(H(x*phi/2/h*s).mean()*np.pi*r/2/p for h,r in ((G['hry'],Rr),(G['hsy'],Ry)))
        return x*F0+drop-F0
    lo,hi=0.,1.
    for _ in range(50): m=(lo+hi)/2; lo,hi=(m,hi) if f(m)<0 else (lo,m)
    return lo
def case(G,Br=1.4,mur=1.05):
    Q,p=G['Q'],G['p'];d=-1 if G['outrunner'] else 1;Rs=G['Rsi'];g=G['g'];hm=G['hm']; tp=2*np.pi*Rs/Q
    kc=carter(g,G['bo'],tp,hm,mur); Rm=Rs-d*g; Rb=Rm-d*hm
    # effective gap: move the bore outwards by (kc-1)*(g+hm/mur), keep the flux at the true bore
    Re=Rs+d*(kc-1)*(g+hm/mur); B=bore_field(p,Re,Rm,Rb,Br,mur,G['alpha'],G['mag'])*Re/Rs
    kw=math.sin(np.pi/6)/(4*math.sin(np.pi/24))*math.sin(p*np.pi/Q) if Q==24 and p==11 else None
    lam=2*B*Rs/p*kw*Q/3                      # flux of one full pole x winding factor x coils per phase in series
    phi=2*B*Rs/p; x=saturate(phi,B/MU0*kc*(g+hm/mur),G,p)
    return dict(carter=kc,B1_bore=B,kw=kw,lam=lam,T300=1.5*p*lam*300,sat_factor=x,lam_sat=lam*x,T300_sat=1.5*p*lam*x*300,B_tooth=phi*math.sin(p*np.pi/Q)/G['bt']/.95,B_rotor_yoke=phi/2/G['hry']/.95,B_stator_yoke=phi/2/G['hsy']/.95)
if __name__=='__main__':
    G0=dict(Q=24,p=11,outrunner=0,Rso=38e-3,Rsi=26e-3,g=.4e-3,hm=2.5e-3,hry=2.2e-3,hsy=2.2e-3,bt=3.6e-3,bo=1.5e-3,ht=.6e-3,ht2=.6e-3,alpha=.86,mag='parallel')
    o=dict(outrunner=1,Rso=22e-3,Rsi=33e-3); R={}
    for n,G in dict(in_parallel=G0,in_halbach=dict(G0,mag='halbach'),out_parallel=dict(G0,**o),out_halbach=dict(G0,mag='halbach',**o)).items():
        R[n]=case(G); print(n,{k:round(float(v),4) for k,v in R[n].items()})
    json.dump(R,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hand.json'),'w'),indent=1)
