"""A one-stage, two-disc cycloid asked the same questions as our planets (PREDICTION-3.md was committed first). -> cycloid.json
Load on every pin from the true geometry: pins at Rp, eccentricity e, pitch point P at e*(z+1); force along pin -> P; elastic contacts, clearance GAP; worst crank position.
usage: cycloid.py [mu] [k N/mm per um per mm] [gap mm] [shock N.m]"""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../analysis/gear',H+'/../../analysis/em',H+'/../../analysis/search']
import numpy as np; from numba import njit; from gears import make_req,needle,RHO
rq=make_req(145.,80.,2.,None,None); SHARE=.55     # one disc takes 55% (assumed, as in the old rows)
@njit(cache=True)
def disc(zc,Rp,K1,rp,b,Td,kb,gap,nw,Rw,nph):
    """one disc carrying Td [N mm]: worst contact stress, worst and mean crank bearing force, sliding sums, pins in contact, worst output pin force"""
    zp=zc+1; e=K1*Rp/zp; Px=e*zp; k=kb*b*1e3; sH=0.;Fb=0.;Fm=0.;Sl=0.;n=0.;l=np.zeros(zp);F=np.zeros(zp);d=np.zeros(zp);px=np.zeros(zp); Qm=0.
    for h in range(nph):
        for i in range(zp):
            t=2*math.pi*(i+h/nph)/zp; x=Rp*math.cos(t);y=Rp*math.sin(t); d[i]=math.hypot(Px-x,y); l[i]=e*zc*max(-y,0.)/d[i]; px[i]=x
        lo=gap/l.max(); hi=lo+Td/(k*(l*l).sum())*zp+1e-3
        for _ in range(60):
            m=.5*(lo+hi); s=0.
            for i in range(zp): s+=max(m*l[i]-gap,0.)*l[i]*k
            if s<Td: lo=m
            else: hi=m
        fx=0.;fy=0.;c=0;sl=0.
        for i in range(zp):
            F[i]=max(hi*l[i]-gap,0.)*k
            if F[i]<=0: continue
            c+=1; t=2*math.pi*(i+h/nph)/zp; x=Rp*math.cos(t);y=Rp*math.sin(t); fx+=F[i]*(Px-x)/d[i]; fy+=F[i]*(-y)/d[i]; sl+=F[i]*(d[i]-rp)
            q=1+K1*K1-2*K1*math.cos(t); den=K1*(1+zp)*math.cos(t)-(1+zp*K1*K1); r0=Rp*q**1.5/den; r=r0+rp   # curvature of the disc flank there; negative = convex
            sH=max(sH,.418*math.sqrt(206e3*F[i]/b*abs(r0/(r*rp))))
        qs=0.;fo=0.
        for j in range(nw):
            t=2*math.pi*(j+.5*h/nph)/nw; s=max(-math.sin(t),0.); qs+=s*s
        for j in range(nw):
            t=2*math.pi*(j+.5*h/nph)/nw; s=max(-math.sin(t),0.); Q=Td/(Rw*qs)*s; fo+=Q; Qm=max(Qm,Q)
        B=math.hypot(fx-fo,fy); Fb=max(Fb,B); Fm+=B/nph; Sl+=sl/nph; n+=c/nph
    return sH,Fb,Fm,Sl,n/zp,Qm,e
@njit(cache=True)
def znt(N): return min(1.6,max(.85,(5e7/max(N,1e5))**.0756)) if N<5e7 else max(.85,(5e7/N)**.0157)
@njit(cache=True)
def mass(i,Rp,K1,rp,b,d,nw,Rw,e,dw):
    """the mass sums of the old rows: discs, pins, ring, output pins and their two plates, crank"""
    Rd=Rp-rp; Rb=d/2+2.5; hole=dw/2+1.25+e; m=2*RHO*b*math.pi*(Rd**2-Rb**2-nw*hole**2)*.95+(i+1)*RHO*math.pi*rp**2*(2*b+1)+RHO*math.pi*((Rp+rp+1.5)**2-Rp**2)*(2*b+1)*.8
    return m+nw*RHO*math.pi*(dw/2+1)**2*(2*b+7)+2*RHO*math.pi*((Rw+5)**2-100)*3*.65+RHO*math.pi*(Rb**2-(d/2-4)**2)*(2*b+1)*.8
WM=250.     # g of motor per unit of loss: a motor of 250 g must grow in step with the torque that friction eats
@njit(cache=True)
def search(i,kb,gap,shock,Rmax,s33,Teq,flank,Nmesh,mu,wm):
    """every size on the grid; returns the best that passes (mass, plus wm grams of motor per unit of loss) and how often each question refused one"""
    zp=i+1; best=1e9; g=np.zeros(9); why=np.zeros(5)
    for iR in range(int(Rmax-3.5-24)+1):
        Rp=24.+iR
        for K1 in(.5,.6,.7,.8):
            e=K1*Rp/zp
            for rp in(1.,1.5,2.,2.5,3.):
                if 2*Rp*math.sin(math.pi/zp)<2*rp+.8 or Rp+rp+1.5>Rmax: continue
                bad=False
                for q in range(200):
                    c=math.cos(.01+q*(math.pi-.02)/199); r0=Rp*(1+K1**2-2*K1*c)**1.5/(K1*(1+zp)*c-(1+zp*K1**2))
                    if r0<0 and r0+rp>=0: bad=True; break                                  # undercut
                if bad: continue
                for dw in(4.,5.,6.,7.,8.):
                    hole=dw/2+1.25+e                                                       # output pins of dw with 1.25 mm bushes
                    for b in range(4,21):
                        done=False
                        for d in range(10,38,2):
                            Rd=Rp-rp; Rb=d/2+2.5; Rw=(Rd-e+Rb)/2; nw=8
                            if Rw-Rb<hole+1.: break                                        # 1 mm of disc between hole and crank bearing
                            if 2*Rw*math.sin(math.pi/nw)<2*hole+2: nw=6
                            if 2*Rw*math.sin(math.pi/nw)<2*hole+1.5: continue
                            c,c0=needle(float(d),2.5,b-1.5,.55)
                            if c0<shock*1e3*SHARE*.8/(i*e): why[1]+=1; continue            # far too small, no need to solve
                            S=disc(i,Rp,K1,rp,b,shock*1e3*SHARE,kb,gap,nw,Rw,4)
                            if S[0]>2400: why[0]+=1; break
                            if c0<S[1]: why[1]+=1; continue
                            if S[5]*(b*1.5+2)/2/(math.pi*dw**3/32)>1200: why[2]+=1; continue
                            if disc(i,Rp,K1,rp,b,s33*1e3*SHARE,kb,gap,nw,Rw,4)[0]>flank: why[3]+=1; break
                            f=disc(i,Rp,K1,rp,b,Teq*1e3*SHARE,kb,gap,nw,Rw,4)[2]
                            if (c/f)**(10/3)*1e6/Nmesh<1: why[4]+=1; continue
                            m=mass(i,Rp,K1,rp,b,d,nw,Rw,e,dw); done=True
                            T=145e3*SHARE; p=disc(i,Rp,K1,rp,b,T,kb,gap,nw,Rw,4); loss=mu*p[3]/T+mu*4/math.pi*e*i/Rw*dw/(dw+2.5)+.0025*p[2]*(d+2.5)/2*(i+1)/T
                            if m+wm*loss<best: best=m+wm*loss; g[:]=np.array([Rp,K1,rp,b,d,nw,Rw,e,dw])
                            break
                        if done: break
    return best,g,why
def drive(i,mu=.10,kb=.05,gap=.01,shock=290.,Rmax=39.):
    """lightest drive of ratio i; kb in N/um per mm of width (two Hertz contacts and the disc in series, assumed)"""
    Nm=rq.N_out*rq.rev_per_cycle*(i+1); q,g,w=search(i,kb,gap,shock,Rmax,rq.eq(6.6),rq.T_eq,1500*rq.ZLVR*znt(Nm)/rq.SH,Nm,mu,WM)
    if q>1e8: return None
    Rp,K1,rp,b,d,nw,Rw,e,dw=[float(x) for x in g]; nw=int(nw); c,c0=needle(d,2.5,b-1.5,.55); T=145e3*SHARE; p=disc(i,Rp,K1,rp,b,T,kb,gap,nw,Rw,12); S=disc(i,Rp,K1,rp,b,shock*1e3*SHARE,kb,gap,nw,Rw,12); f=disc(i,Rp,K1,rp,b,rq.T_eq*1e3*SHARE,kb,gap,nw,Rw,4)[2]
    ring=mu*p[3]/T; out=mu*4/math.pi*e*i/Rw*dw/(dw+2.5); crank=.0025*p[2]*(d+2.5)/2*(i+1)/T
    return dict(ratio=float(i),mass=mass(i,Rp,K1,rp,b,d,nw,Rw,e,dw),out_pin=dw,Rp=Rp,K1=K1,rp=rp,e=round(e,3),b=b,crank_d=d,nw=nw,OD=2*(Rp+rp+1.5),axial=2*b+8.,SH_shock=2400/S[0],s0_shock=c0/S[1],crank_kN_shock=S[1]/1e3,crank_life=(c/f)**(10/3)*1e6/Nm,eff=1/(1+ring+out+crank),loss_ring=ring,loss_out=out,loss_crank=crank,pins_loaded=p[4],J=float(.5*RHO*math.pi*(d/2)**4*2*b),
        refused=dict(zip(('pins dent at the landing','crank needles dent at the landing','output pins bend at the landing','pins wear','crank needles wear'),w.tolist())))
if __name__=='__main__':
    A=[float(x) for x in sys.argv[1:]]; kw=dict(zip(('mu','kb','gap','shock'),A)); o=[]
    for i in range(*[int(x) for x in os.environ.get('RATIOS','10,37,2').split(',')]):
        r=drive(i,**kw); 
        if r: o.append(r); print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()},flush=True)
    json.dump(dict(options=kw,rows=o),open(H+'/cycloid'+os.environ.get('TAG','')+('_'+'_'.join(sys.argv[1:]) if A else '')+'.json','w'),indent=1)
