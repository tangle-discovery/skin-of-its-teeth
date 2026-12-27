"""2D nonlinear magnetostatic FE for surface-magnet machines with tooth-wound coils.
Linear triangles on a polar mapped mesh, sliding band, (anti)periodic sector, Newton iteration.
All results are per metre of stack; coils are one turn unless stated. SI units."""
import os
for _k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[_k]=os.environ.get('KNEE_THREADS','1')   # small systems: 8 threads spin and cost 50x the processor time
import numpy as np, math
from numba import njit
from scipy.sparse import csc_matrix,csr_matrix
from scipy.sparse.linalg import splu
try: from .materials import nu_table, MU0
except ImportError: from materials import nu_table, MU0

try:
    import pypardiso
    _PS=pypardiso.PyPardisoSolver(mtype=2)
except Exception: _PS=None
def _spd(U,b,first):
    """Solve the symmetric positive definite tangent system from its upper triangle; the ordering is reused within one Newton solve."""
    if first: 
        _PS.set_phase(-1)
        try: _PS._call_pardiso(U,b)
        except Exception: pass
    _PS.set_phase(13 if first else 23); return _PS._call_pardiso(U,b)

def winding(Q,p):
    """Double-layer tooth coils: phase and sign of each tooth, and the fundamental winding factor."""
    ang=(np.arange(Q)*p*2*np.pi/Q)%(2*np.pi)
    sec=np.floor((ang+1e-9)/(np.pi/3)).astype(int)%6
    ph=np.array([0,2,1,0,2,1])[sec]; sg=np.array([1,-1,1,-1,1,-1])[sec]
    v=[np.sum(sg[ph==k]*np.exp(1j*ang[ph==k])) for k in range(3)]
    n=[np.sum(ph==k) for k in range(3)]
    if min(n)!=max(n) or min(n)==0: return None
    m=np.abs(v)
    if m.max()-m.min()>1e-6*Q: return None
    kd=m[0]/n[0]; kp=abs(math.sin(p*math.pi/Q))
    return ph,sg,kd*kp

class Geo(dict):
    """Q,p, outrunner(0/1), Rso: radius of stator back; Rsi: stator bore; g, hm, hry, hsy, bt, bo, ht (tip edge),
    ht2 (tip taper), alpha (magnet arc/pole), mag: 'radial','parallel','halbach'; beta side-magnet uses the rest."""
    __getattr__=dict.__getitem__

def _merge(ia,ta,ib,tb):
    """Triangulate the strip between two node circles, each given as closed interval of angles."""
    tri=[];i=j=0;na=len(ia);nb=len(ib)
    while i<na-1 or j<nb-1:
        if j==nb-1 or (i<na-1 and ta[i+1]<=tb[j+1]): tri.append((ia[i],ia[i+1],ib[j]));i+=1
        else: tri.append((ib[j],ib[j+1],ia[i]));j+=1
    return tri

class Machine:
    AIR,STAT,ROT,MAG,CU=0,1,2,3,4
    def __init__(s,g,stat='NO20',rot='NO20',Br=1.40,mur=1.05,kf=0.95,kfr=None,h=1.0,ha=None,nlay=0,Nb=None,tol=1e-5):
        """h: mesh size factor, 1=search grade, 0.5=twice as fine."""
        s.tol=tol; s.g=g=Geo(g); Q,p=g.Q,g.p
        w=winding(Q,p)
        if w is None: raise ValueError('unbalanced winding')
        s.ph,s.sg,s.kw=w
        s.t=t=math.gcd(Q,2*p); s.anti=-1 if (2*p//t)%2 else 1
        s.span=2*np.pi/t; s.nq=Q//t; s.npo=2*p//t; s.Br=Br; s.mur=mur
        n=lambda x: max(1,int(round(x/h))); ha=ha or h; na=lambda x: max(1,int(round(x/ha)))
        d=-1 if g.outrunner else 1
        tp=2*np.pi/Q; pp=np.pi/p
        gn=g.g
        Rs=g.Rsi; Rm=Rs-d*gn                       # stator bore, magnet face
        Rmb=Rm-d*g.hm; Rrb=Rmb-d*g.hry             # magnet back, rotor back
        R=[];TH=[];ID=[];cnt=0;s.sgnn=[]
        def circle(r,th,last):  # th excludes the periodic end; returns ids incl. wrap marker
            nonlocal cnt
            ids=np.arange(cnt,cnt+len(th)); cnt+=len(th)
            R.append(np.full(len(th),r));TH.append(np.asarray(th)); ID.append(ids)
            return ids
        X=[];Y=[]; tri=[];tth=[];mat=[];aux=[]
        # each triangle stores node ids; ids>=OFF mean wrapped (sign s.anti)
        OFF=10**7
        def closed(ids,th): return np.append(ids,ids[0]+OFF),np.append(th,th[0]+s.span)
        def strip(c0,c1,mats,auxs=None):
            (i0,t0),(i1,t1)=c0,c1; m=len(i0)
            for k in range(m-1):
                a,b,c,e=i0[k],i0[k+1],i1[k],i1[k+1]
                if k%2: T=((a,b,e),(a,e,c))
                else: T=((a,b,c),(b,e,c))
                for q in T:
                    tri.append(q);mat.append(mats[k]);aux.append(auxs[k] if auxs is not None else 0)
        # --- rotor angular lines
        nm=na(10 if g.mag!='halbach' else 8); ng=na(3 if g.mag!='halbach' else 4)
        rth=[];rseg=[]
        for k in range(s.npo):
            a0=k*pp; e=(1-g.alpha)*pp/2; kk=max(1,int(round(ng/2)))
            rth+=list(a0+np.linspace(0,e,kk+1)[:-1]);rseg+=[(k,-1)]*kk
            rth+=list(a0+np.linspace(e,pp-e,nm+1)[:-1]);rseg+=[(k,0)]*nm
            rth+=list(a0+np.linspace(pp-e,pp,kk+1)[:-1]);rseg+=[(k,1)]*kk
        rth=np.array(rth)
        air=4e-3 if Rrb>6e-3 or d<0 else Rrb*0.5
        rr=[(Rrb-d*air,None)]
        rr+=[(x,'air') for x in np.linspace(Rrb-d*air,Rrb,n(2)+1)[1:]]
        rr+=[(x,'yoke') for x in np.linspace(Rrb,Rmb,n(3)+1)[1:]]
        rr+=[(x,'mag') for x in np.linspace(Rmb,Rm,n(3)+1)[1:]]
        prev=None; s.fix=[]
        for r,kind in rr:
            c=closed(circle(r,rth,0),rth)
            if prev is None: s.fix+=list(c[0][:-1])
            else:
                if kind=='air': strip(prev,c,[0]*len(rseg))
                elif kind=='yoke': strip(prev,c,[2]*len(rseg))
                else:
                    if g.mag=='halbach': strip(prev,c,[3]*len(rseg),[q[0]*4+2+q[1] for q in rseg])
                    else: strip(prev,c,[3 if q[1]==0 else 0 for q in rseg],[q[0]*4+2 for q in rseg])
            prev=c
        # --- gap: uniform circles A and B with Nb nodes in the sector
        base=int(round(900/ha/ t)); lc=6*s.npo*1       # elec 60 deg = span/(npo*3) must be divisible
        Nb=max(1,int(round(base/(12*s.npo))))*12*s.npo if Nb is None else Nb; s.Nb=Nb; f=1 if nlay else 0
        u=np.arange(Nb)*s.span/Nb
        rA=Rm+d*gn*(0.44 if nlay else 0.36); rB=Rm+d*gn*(0.56 if nlay else 0.64)
        for r in (list(Rm+d*gn*np.linspace(0,.44,nlay+2)[1:-1]) if nlay else [])+[rA]:
            cA=closed(circle(r,u,0),u)
            if prev[1] is not u and len(prev[0])!=Nb+1 or not hasattr(s,'_u'):
                for q in _merge(*prev,*cA): tri.append(q);mat.append(0);aux.append(0)
                s._u=1
            else: strip(prev,cA,[0]*Nb)
            prev=cA
        s.nrot=cnt-Nb; s.nA0=int(cA[0][0]); s.rA,s.rB=rA,rB; s.nrtri=len(tri)
        cB=closed(circle(rB,u,0),u); s.nB0=int(cB[0][0]); cB0=cB
        for r in (Rs-d*gn*np.linspace(.44,0,nlay+2)[1:-1] if nlay else []):
            c=closed(circle(r,u,0),u); strip(cB,c,[0]*Nb); cB=c
        # --- stator angular lines, teeth centred at (k+.5)*tp
        n1=na(5);n2=na(3);n3=na(2)  # tooth, tip overhang, half opening
        def sth(r,b):  # b: half-angle of the tip breakpoint
            at=math.asin(min(.98,g.bt/2/r)); at=min(at,0.93*tp/2); b=max(b,at+0.12*(tp/2-at)); b=min(b,tp/2-0.06*(tp/2-at)) 
            o=[]
            for k in range(s.nq):
                c=(k+.5)*tp
                o+=list(c+np.linspace(-tp/2,-b,n3+1)[:-1])+list(c+np.linspace(-b,-at,n2+1)[:-1])
                o+=list(c+np.linspace(-at,at,n1+1)[:-1])+list(c+np.linspace(at,b,n2+1)[:-1])
                o+=list(c+np.linspace(b,tp/2,n3+1)[:-1])
            return np.array(o)
        seg=([0]*n3+[1]*n2+[2]*n1+[3]*n2+[4]*n3)*s.nq
        tooth=[k for k in range(s.nq) for _ in range(2*n3+2*n2+n1)]
        ao=lambda r: tp/2-math.asin(min(.95,g.bo/2/r))
        rt1=Rs+d*g.ht; rt2=rt1+d*g.ht2; ry=g.Rso-d*g.hsy; Rb=g.Rso
        if max(g.bt/2/Rs,g.bt/2/ry)>.98 or max(math.asin(min(.98,g.bt/2/r)) for r in(rt2,ry))>.93*tp/2 or ao(Rs)<math.asin(min(.98,g.bt/2/Rs)):
            import warnings; warnings.warn('teeth or slot openings do not fit this slot pitch: the solver narrows them, so it is not solving the motor you drew')
        full=lambda r:0.55*(tp/2)+0.45*math.asin(min(.98,g.bt/2/r))
        L=[(Rs,ao(Rs),None)]
        for x in np.linspace(0,1,n(2)+1)[1:]: L.append((Rs+(rt1-Rs)*x,ao(Rs+(rt1-Rs)*x),'tip'))
        for x in np.linspace(0,1,n(2)+1)[1:]:
            r=rt1+(rt2-rt1)*x; at=math.asin(min(.98,g.bt/2/r)); L.append((r,ao(r)*(1-x)+x*(at+.18*(tp/2-at)),'tap'))
        nsl=max(3,n(abs(ry-rt2)/1.3e-3))
        for x in np.linspace(0,1,nsl+1)[1:]: r=rt2+(ry-rt2)*x; L.append((r,full(r),'slot'))
        for x in np.linspace(0,1,n(3)+1)[1:]: r=ry+(Rb-ry)*x; L.append((r,full(r),'yoke'))
        for x in np.linspace(0,1,n(2)+1)[1:]: r=Rb+d*min(4e-3,abs(Rb)*.4)*x; L.append((r,full(r),'air'))
        prev=None
        for r,b,kind in L:
            th=sth(r,b); c=closed(circle(r,th,0),th)
            if prev is None:
                for q in _merge(*cB,*c): tri.append(q);mat.append(0);aux.append(0)
            elif kind in('tip','tap'): strip(prev,c,[1 if q in(1,2,3) else 0 for q in seg])
            elif kind=='slot': strip(prev,c,[1 if q==2 else 4 for q in seg],[2*k+(1 if q>2 else 0) for k,q in zip(tooth,seg)])
            elif kind=='yoke': strip(prev,c,[1]*len(seg))
            else: strip(prev,c,[0]*len(seg))
            prev=c
        s.fix+=list(prev[0][:-1])
        # --- band
        s.nband0=len(tri); a=cA[0];b=cB0[0]
        for k in range(Nb):
            if k%2: q=((a[k],a[k+1],b[k+1]),(a[k],b[k+1],b[k]))
            else: q=((a[k],a[k+1],b[k]),(a[k+1],b[k+1],b[k]))
            for z in q: tri.append(z);mat.append(0);aux.append(0)
        s.R=np.concatenate(R);s.TH=np.concatenate(TH);s.nn=cnt
        T=np.array(tri,np.int64); wrap=T>=OFF; T=T-OFF*wrap
        th=s.TH[T]+wrap*s.span; x=s.R[T]*np.cos(th); y=s.R[T]*np.sin(th)
        s.x,s.y=x,y
        b_=np.stack([y[:,1]-y[:,2],y[:,2]-y[:,0],y[:,0]-y[:,1]],1); c_=np.stack([x[:,2]-x[:,1],x[:,0]-x[:,2],x[:,1]-x[:,0]],1)
        A2=(x[:,1]-x[:,0])*(y[:,2]-y[:,0])-(x[:,2]-x[:,0])*(y[:,1]-y[:,0])
        neg=A2<0; b_[neg]*=-1;c_[neg]*=-1; s.D=np.abs(A2)/2; s.b,s.c=b_,c_
        if s.D.min()<=1e-14: raise ValueError('degenerate mesh')
        s.wrapmask=(wrap@np.array([1,2,4]))[:s.nband0]; s.T=T; s.S=np.where(wrap,float(s.anti),1.0); s.mat=np.array(mat); s.aux=np.array(aux)
        s.K1=(b_[:,:,None]*b_[:,None,:]+c_[:,:,None]*c_[:,None,:])/(4*s.D[:,None,None])
        s.cx,s.cy=x.mean(1),y.mean(1)
        # sources
        s.mdir=np.zeros((len(T),2)); im=np.where(s.mat==3)[0]; pole=s.aux[im]//4; side=s.aux[im]%4-2
        thc=(pole+.5)*pp; sgn=np.where(pole%2,-1.,1.); the=np.arctan2(s.cy[im],s.cx[im])
        dirn=thc.copy()
        if g.mag=='radial': dirn=the
        s.mdir[im,0]=sgn*np.cos(dirn);s.mdir[im,1]=sgn*np.sin(dirn)
        if g.mag=='halbach':
            q=side!=0; edge=(pole+(side+1)/2.)*pp; sg2=np.where(side>0,1,-1)*sgn*(-1 if d>0 else 1)*1.0
            # side magnets push flux tangentially toward the face pole (inrunner) 
            s.mdir[im[q],0]=(-np.sin(edge)*sg2)[q]; s.mdir[im[q],1]=(np.cos(edge)*sg2)[q]
        num=1/(MU0*mur)
        s.fm=np.zeros(cnt); fe=num*Br*(s.mdir[:,0:1]*c_-s.mdir[:,1:2]*b_)/2
        np.add.at(s.fm,T,fe*s.S)
        s.cu=np.where(s.mat==4)[0]; k=s.aux[s.cu]//2; sd=np.where(s.aux[s.cu]%2,1.,-1.)
        s.cuph=s.ph[k]; s.cusg=s.sg[k]*sd
        s.Acoil=s.D[s.cu].sum()/s.nq/2             # copper-region area of one coil side
        s.pc=np.zeros((3,cnt))
        for f in range(3):
            q=s.cu[s.cuph==f]; np.add.at(s.pc[f],T[q],(s.cusg[s.cuph==f]*s.D[q]/3/s.Acoil)[:,None]*s.S[q])
        s.tab=np.stack([np.stack(nu_table(stat,kf)[1:]),np.stack(nu_table(rot,kfr or (kf if rot!='1018' else 1))[1:])])
        s.nl=np.where(s.mat==1,0,np.where(s.mat==2,1,-1)); s.nulin=np.where(s.mat==3,num,1/MU0)
        s.free=np.ones(cnt,bool); s.free[s.fix]=False; s.fmap=-np.ones(cnt,np.int64); s.fmap[s.free]=np.arange(s.free.sum())
        s.stat,s.rot,s.kf=stat,rot,kf; s.A0=np.zeros(cnt)
        s.theta_d=None
        s.Tband=T[s.nband0:].copy(); s.Sband=s.S[s.nband0:].copy(); s.isA=(s.Tband>=s.nA0)&(s.Tband<s.nA0+Nb); s.f=None
    def conn(s,shift):
        """Rotor turned forward by shift band steps: stator-frame slot k meets rotor node k-shift."""
        T=s.T.copy();S=s.S.copy()
        kk=np.where(s.isA,s.Tband-s.nA0-shift,0); turns=np.floor_divide(kk,s.Nb)
        T[s.nband0:]=np.where(s.isA,s.nA0+kk%s.Nb,s.Tband)
        S[s.nband0:]=np.where(s.isA,s.Sband*np.where(turns%2,float(s.anti),1.),s.Sband)
        return T,S
    def solve(s,shift,I3,A=None,tol=None,maxit=40):
        """I3: ampere-turns per coil of phases a,b,c."""
        tol=tol or s.tol; T,S=s.conn(shift); f=s.fm+I3[0]*s.pc[0]+I3[1]*s.pc[1]+I3[2]*s.pc[2]
        A=s.A0.copy() if A is None else A.copy()
        n=int(s.free.sum()); ref=np.linalg.norm(f[s.free])+1e-30; om=1.0; last=None; it=0
        data=np.empty(9*len(T));ii=np.empty(9*len(T),np.int64);jj=ii.copy()
        res,b2=_residual(T,S,s.K1,s.D,s.nl,s.nulin,s.tab,A,f); rn=np.linalg.norm(res[s.free])
        while it<maxit and rn>tol*ref:
            m=_assemble(T,S,s.K1,s.D,s.nl,s.nulin,s.tab,A,s.fmap,data,ii,jj)
            dA=np.zeros(s.nn)
            if _PS is not None:
                q=ii[:m]<=jj[:m]; U=csr_matrix((data[:m][q],(ii[:m][q],jj[:m][q])),shape=(n,n)); U.sort_indices(); dA[s.free]=_spd(U,-res[s.free],it==0)
            else: K=csc_matrix((data[:m],(ii[:m],jj[:m])),shape=(n,n)); dA[s.free]=splu(K,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.0,options=dict(SymmetricMode=True)).solve(-res[s.free])
            om=1.0
            for _ in range(6):
                A1=A+om*dA; r1,b1=_residual(T,S,s.K1,s.D,s.nl,s.nulin,s.tab,A1,f); r1n=np.linalg.norm(r1[s.free])
                if r1n<rn*(1-0.1*om) : break
                om*=.5
            A,res,rn,b2=A1,r1,r1n,b1; it+=1
        s.A0=A; s.it=it; s.conv=rn/ref
        AL=(A[T]*S); Bx=(s.c*AL).sum(1)/(2*s.D); By=-(s.b*AL).sum(1)/(2*s.D)
        q=slice(s.nband0,None); r=np.hypot(s.cx[q],s.cy[q]); cr=s.cx[q]/r; sr=s.cy[q]/r
        Br=Bx[q]*cr+By[q]*sr; Bt=-Bx[q]*sr+By[q]*cr
        # sign: torque on the rotor
        w=(r*Br*Bt*s.D[q]).sum()/(MU0*abs(s.rB-s.rA)); d=-1 if s.g.outrunner else 1
        tq=w*s.t*d*1.0
        lam=np.array([s.pc[k]@A for k in range(3)])*s.t
        return dict(T=tq,lam=lam,Bx=Bx,By=By,A=A)
    # --- electrical angle bookkeeping
    def mech(s,shift): return shift*s.span/s.Nb
    def dq(s,lam,shift):
        th=s.g.p*s.mech(shift); a=np.exp(-2j*np.pi/3*np.arange(3)); v=2/3*(lam*np.exp(2j*np.pi/3*np.arange(3))).sum()
        return v,th
    def find_d(s):
        """Flux-vector angle at shift 0 and its direction of rotation, from two no-load solves."""
        r0=s.solve(0,(0,0,0)); k=s.Nb//(s.npo*12); r1=s.solve(k,(0,0,0))
        v0,_=s.dq(r0['lam'],0); v1,_=s.dq(r1['lam'],k); s.rotdir=1 if np.angle(v1/v0)>0 else -1
        s.th0=np.angle(v0); s.lam0=abs(v0); return s.lam0
    def currents(s,shift,NI,gamma=0.0):
        """Peak ampere-turns per coil NI, gamma = advance from q axis [rad]; positive torque on the rotor."""
        if not hasattr(s,'th0'): s.find_d()
        ph=s.th0+s.rotdir*(s.g.p*s.mech(shift)+np.pi/2+gamma)
        return NI*np.cos(ph-2*np.pi/3*np.arange(3))
    def torque(s,NI,npos=4,gamma=0.0,keep=False):
        """Mean and samples of torque per metre over 60 electrical degrees."""
        step=s.Nb//(s.npo*3)/npos; o=[]
        for k in range(npos):
            sh=int(round(k*step)); o.append(s.solve(sh,s.currents(sh,NI,gamma)))
        t=np.array([x['T'] for x in o]); return (t.mean(),t,o) if keep else (t.mean(),t)
@njit(cache=True)
def _nu(tab,n,b2):
    x=b2/9.0*(tab.shape[2]-1); i=int(x)
    if i>=tab.shape[2]-1: return tab[n,0,-1],0.0
    w=x-i; return tab[n,0,i]*(1-w)+tab[n,0,i+1]*w,(tab[n,0,i+1]-tab[n,0,i])*(tab.shape[2]-1)/9.0
@njit(cache=True)
def _residual(T,S,K1,D,nl,nulin,tab,A,f):
    r=-f.copy(); B2=np.empty(len(T)); a=np.empty(3)
    for e in range(len(T)):
        for i in range(3): a[i]=A[T[e,i]]*S[e,i]
        q=0.0; k0=K1[e,0,0]*a[0]+K1[e,0,1]*a[1]+K1[e,0,2]*a[2];k1=K1[e,1,0]*a[0]+K1[e,1,1]*a[1]+K1[e,1,2]*a[2];k2=K1[e,2,0]*a[0]+K1[e,2,1]*a[1]+K1[e,2,2]*a[2]
        b2=(k0*a[0]+k1*a[1]+k2*a[2])/D[e]; B2[e]=b2
        nu=nulin[e] if nl[e]<0 else _nu(tab,nl[e],b2)[0]
        r[T[e,0]]+=nu*k0*S[e,0];r[T[e,1]]+=nu*k1*S[e,1];r[T[e,2]]+=nu*k2*S[e,2]
    return r,B2
@njit(cache=True)
def _assemble(T,S,K1,D,nl,nulin,tab,A,fmap,data,ii,jj):
    m=0;a=np.empty(3);k=np.empty(3)
    for e in range(len(T)):
        for i in range(3): a[i]=A[T[e,i]]*S[e,i]
        for i in range(3): k[i]=K1[e,i,0]*a[0]+K1[e,i,1]*a[1]+K1[e,i,2]*a[2]
        if nl[e]<0: nu=nulin[e];dn=0.0
        else: nu,dn=_nu(tab,nl[e],(k[0]*a[0]+k[1]*a[1]+k[2]*a[2])/D[e]); dn=max(dn,0.0)
        for i in range(3):
            I=fmap[T[e,i]]
            if I<0: continue
            for j in range(3):
                J=fmap[T[e,j]]
                if J<0: continue
                data[m]=(nu*K1[e,i,j]+2*dn*k[i]*k[j]/D[e])*S[e,i]*S[e,j];ii[m]=I;jj[m]=J;m+=1
    return m
