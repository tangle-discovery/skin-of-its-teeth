"""Interior-magnet machines (Toyota Camry 2007, Prius 2004) solved with the project's own field code.
em2d.Machine keeps its Newton iteration, B-H tables, sliding band and stress torque; only the mesh is new: one pole (six slots) from gmsh
instead of the polar strips, which cannot hold a V-shaped magnet. SI units. Dimensions from ORNL/TM-2007/190, table 2.8, figs 2.68 and 2.69;
those marked 'drawn' are read off the figure (scale error about 4%)."""
import os,sys,math
for _k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[_k]='1'
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../../analysis/em')
import numpy as np
import materials
from em2d import Machine,Geo,MU0,nu_table
MM=1e-3; TILT=math.radians(17.5)       # half of 180-145 degrees
# pocket outline in magnet axes: s along the outer face away from the pole centre, d into the depth; origin at the magnet's inner end, outer face
CARS={
 'camry':dict(OD=264.,ID=161.93,Ls=60.7,Lr=62.0,Rro=80.235,Rri=52.5,slot=30.94,bo=1.88,tip=1.02,w1=3.28,w2=6.36,mag=(19.1,6.6),
   x0=69.9,y0=1.4,bridge=1.65,Br20=1.305,turns=14,paths=2,coils_series=4,
   outer=[(19.3,0.),(22.6,3.4),(19.8,5.9),(19.9,6.6)],inner=[(2.6,6.6),(2.2,7.6),(.4,7.6),(-.3,6.6)],dip=(12.0,4.3,.33)),
 'prius':dict(OD=269.,ID=161.93,Ls=84.0,Lr=83.6,Rro=80.235,Rri=55.5,slot=33.5,bo=1.93,tip=1.02,w1=3.15,w2=5.64,mag=(18.9,6.5),
   x0=69.35,y0=0.,bridge=0.,Br20=1.258,turns=9,paths=1,coils_series=8,
   outer=[(21.95,0.),(23.2,1.8),(23.3,3.3),(21.36,5.6),(19.3,5.6),(19.2,6.5)],inner=[(0.,6.5)],dip=(11.0,3.9,.3)),
}
def xy(c,s,d):
    return c['x0']+s*math.sin(TILT)-d*math.cos(TILT), c['y0']+s*math.cos(TILT)+d*math.sin(TILT)
def pocket(c):
    """Right half pocket (y>0) in the pole frame, mm, and the magnet rectangle."""
    m=[(0,0),(c['mag'][0],0),(c['mag'][0],c['mag'][1]),(0,c['mag'][1])]
    return [xy(c,*q) for q in m],[xy(c,*q) for q in c['outer']],[xy(c,*q) for q in c['inner']]
def check(c):
    """Distances the drawing prints, from our outline: bridge to rotor surface, iron rib between poles, pocket to bore."""
    m,o,i=pocket(c); P=np.array(o); r=np.hypot(P[:,0],P[:,1]); q=P[:,0]*math.sin(math.pi/8)-P[:,1]*math.cos(math.pi/8)
    I=np.array(i+m); return dict(bridge=c['Rro']-r.max(),rib=2*q.min(),to_bore=np.hypot(I[:,0],I[:,1]).min()-c['Rri'])
def mesh(c,Nb=360,h=1.0,dip=True):
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal',0); gmsh.model.add('m'); G=gmsh.model.geo; pc=math.pi/8
    P=lambda x,y,s: G.addPoint(x,y,0,s*h)
    pol=lambda r,a,s: P(r*math.cos(a),r*math.sin(a),s)
    rot=lambda q: (q[0]*math.cos(pc)-q[1]*math.sin(pc),q[0]*math.sin(pc)+q[1]*math.cos(pc))
    O=P(0,0,1); L=G.addLine; arc=lambda a,b: G.addCircleArc(a,O,b); reg={}
    def surf(loops,t): reg.setdefault(t,[]).append(G.addPlaneSurface(loops))
    def loop(*cs): return G.addCurveLoop(list(cs),reorient=True)
    gap=c['ID']/2-c['Rro']; rA=c['Rro']+.36*gap; rB=c['Rro']+.64*gap; Rs=c['ID']/2; Rso=c['OD']/2; e=math.pi/4
    # rotor
    b0,b1=pol(c['Rri'],0,2.5),pol(c['Rri'],e,2.5); s0,s1=pol(c['Rro'],0,.5),pol(c['Rro'],e,.5); a0,a1=pol(rA,0,.2),pol(rA,e,.2)
    n=120; ang=np.linspace(0,e,n+1); rad=np.full(n+1,c['Rro'])
    if dip:
        da,w,dep=c['dip']; hw=w/2/c['Rro']
        for sg in (-1,1):
            u=(ang-(pc+sg*math.radians(da)))/hw; k=abs(u)<1; rad[k]-=dep*np.cos(u[k]*math.pi/2)**2*1.3 if False else dep*np.minimum(1,2*(1-abs(u[k])))
    pts=[s0]+[pol(r,a,.45) for r,a in zip(rad[1:-1],ang[1:-1])]+[s1]; sur=[L(a,b) for a,b in zip(pts,pts[1:])]
    bore=arc(b0,b1); e0,e1=L(b0,s0),L(b1,s1); g0,g1=L(s0,a0),L(s1,a1); cA=arc(a0,a1)
    holes=[]
    def side(sg):
        m,o,i=pocket(c); T=lambda q: P(*rot((q[0],sg*q[1])),0)
        f=lambda q,s: P(*rot((q[0],sg*q[1])),s)
        M=[f(q,.8) for q in m]; Oo=[f(q,.4) for q in o]
        ml=[L(M[k],M[(k+1)%4]) for k in range(4)]
        ol=[L(a,b) for a,b in zip([M[1]]+Oo,Oo+[M[2]])]
        surf([loop(*ml)],3 if sg>0 else 4); surf([loop(ml[1],*ol)],0)
        return M,ml,ol,f
    if c['bridge']>0:
        for sg in (1,-1):
            M,ml,ol,f=side(sg); _,_,i=pocket(c); yb=c['bridge']/2; m,_,_=pocket(c)
            xt=m[0][0]-(m[0][1]-yb)*math.tan(TILT)     # outer face carried on to the bridge
            xl=i[-1][0]-.3; Q=[f((xt,yb+.0),.5),f((xl,yb),.5)]
            I=[f(q,.5) for q in i[1:3]]; k0=f(i[0],.5)
            # inner face from M3 (0,6.6) to i0 is iron boundary on the magnet edge: split magnet bottom edge there is avoided by letting the bulge start at the magnet corner
            il=[L(M[0],Q[0]),L(Q[0],Q[1]),L(Q[1],I[1]),L(I[1],I[0]),L(I[0],M[3])]
            surf([loop(ml[3],*il)],0); holes.append(loop(ml[0],*ol,ml[2],*il))
    else:
        M1,ml1,ol1,f=side(1); M2,ml2,ol2,_=side(-1)       # apexes coincide on the pole axis; join them
        G.synchronize(); raise_=None
    if c['bridge']<=0:
        gmsh.finalize(); return mesh_joined(c,Nb,h,dip)
    surf([loop(e0,*sur,e1,bore)]+holes,2)
    surf([loop(*sur,g1,cA,g0)],0)
    return finish(c,gmsh,G,reg,P,pol,L,arc,loop,surf,(b0,b1,a0,a1),(e0,e1,g0,g1),bore,cA,Nb,h,rA,rB,Rs,Rso,e)
def mesh_joined(c,Nb,h,dip):
    """Prius: the two pockets meet at the pole centre, so the two magnets share one air cavity."""
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal',0); gmsh.model.add('m'); G=gmsh.model.geo; pc=math.pi/8
    P=lambda x,y,s: G.addPoint(x,y,0,s*h); pol=lambda r,a,s: P(r*math.cos(a),r*math.sin(a),s)
    f=lambda x,y,s: P(x*math.cos(pc)-y*math.sin(pc),x*math.sin(pc)+y*math.cos(pc),s)
    O=P(0,0,1); L=G.addLine; arc=lambda a,b: G.addCircleArc(a,O,b); reg={}
    def surf(loops,t): reg.setdefault(t,[]).append(G.addPlaneSurface(loops))
    def loop(*cs): return G.addCurveLoop(list(cs),reorient=True)
    gap=c['ID']/2-c['Rro']; rA=c['Rro']+.36*gap; rB=c['Rro']+.64*gap; Rs=c['ID']/2; Rso=c['OD']/2; e=math.pi/4
    b0,b1=pol(c['Rri'],0,2.5),pol(c['Rri'],e,2.5); s0,s1=pol(c['Rro'],0,.5),pol(c['Rro'],e,.5); a0,a1=pol(rA,0,.2),pol(rA,e,.2)
    n=120; ang=np.linspace(0,e,n+1); rad=np.full(n+1,c['Rro'])
    if dip:
        da,w,dep=c['dip']; hw=w/2/c['Rro']
        for sg in (-1,1):
            u=(ang-(pc+sg*math.radians(da)))/hw; k=abs(u)<1; rad[k]-=dep*np.minimum(1,2*(1-abs(u[k])))
    pts=[s0]+[pol(r,a,.45) for r,a in zip(rad[1:-1],ang[1:-1])]+[s1]; sur=[L(a,b) for a,b in zip(pts,pts[1:])]
    bore=arc(b0,b1); e0,e1=L(b0,s0),L(b1,s1); g0,g1=L(s0,a0),L(s1,a1); cA=arc(a0,a1)
    m,o,i=pocket(c); ap=f(*m[0],.5); low=f(c['x0']-4.0,0.,.6); rim=[]; 
    for sg in (1,-1):
        M=[ap]+[f(q[0],sg*q[1],.8) for q in m[1:]]; Oo=[f(q[0],sg*q[1],.4) for q in o]
        ml=[L(M[k],M[(k+1)%4]) for k in range(4)]; ol=[L(a,b) for a,b in zip([M[1]]+Oo,Oo+[M[2]])]
        surf([loop(*ml)],3 if sg>0 else 4); surf([loop(ml[1],*ol)],0); lo=L(M[3],low); rim.append((ml,ol,lo))
    surf([loop(rim[0][0][3],rim[0][2],rim[1][2],rim[1][0][3])],0)
    hole=loop(rim[0][0][0],*rim[0][1],rim[0][0][2],rim[0][2],rim[1][2],rim[1][0][2],*rim[1][1],rim[1][0][0])
    surf([loop(e0,*sur,e1,bore),hole],2); surf([loop(*sur,g1,cA,g0)],0)
    return finish(c,gmsh,G,reg,P,pol,L,arc,loop,surf,(b0,b1,a0,a1),(e0,e1,g0,g1),bore,cA,Nb,h,rA,rB,Rs,Rso,e)
def finish(c,gmsh,G,reg,P,pol,L,arc,loop,surf,rp,re,bore,cA,Nb,h,rA,rB,Rs,Rso,e):
    b0,b1,a0,a1=rp; e0,e1,g0,g1=re; tp=e/6
    # stator: slot k centred at (k+.5) tp
    B0,B1=pol(rB,0,.2),pol(rB,e,.2); q0,q1=pol(Rs,0,.4),pol(Rs,e,.4); y0,y1=pol(Rso,0,4),pol(Rso,e,4); z0,z1=pol(Rso+5,0,4),pol(Rso+5,e,4)
    cB=arc(B0,B1); borel=[]; zig=[]; prev=q0
    rb=Rs+c['slot']; rc=rb-c['w2']/2
    for k in range(6):
        ac=(k+.5)*tp
        def S(r,u,s,ac=ac): return P(r*math.cos(ac)-u*math.sin(ac),r*math.sin(ac)+u*math.cos(ac),s)
        bo,w1,w2=c['bo']/2,c['w1']/2,c['w2']/2; rr=lambda u: math.sqrt(Rs**2-u*u)
        A=[S(rr(bo),-bo,.3),S(rr(bo),bo,.3)]; T=[S(Rs+c['tip'],-bo,.4),S(Rs+c['tip'],bo,.4)]; W=[S(Rs+c['tip']+.12,-w1,.6),S(Rs+c['tip']+.12,w1,.6)]
        C=[S(rc,-w2,1.2),S(rc,w2,1.2)]; cc=S(rc,0,1.2); top=S(rb,0,1.2)
        t=arc(prev,A[0]); op=arc(A[0],A[1]); borel+=[t,op]
        l=[L(A[0],T[0]),L(T[0],W[0]),L(W[0],C[0]),G.addCircleArc(C[0],cc,top),G.addCircleArc(top,cc,C[1]),L(C[1],W[1]),L(W[1],T[1]),L(T[1],A[1])]; mid=L(T[0],T[1])
        surf([loop(op,l[7],mid,l[0])],0); surf([loop(*l[1:7],mid)],10+k); zig+=[t]+l; prev=A[1]
    t=arc(prev,q1); borel.append(t); zig.append(t)
    h0,h1=L(B0,q0),L(B1,q1); k0,k1=L(q0,y0),L(q1,y1); j0,j1=L(y0,z0),L(y1,z1); so,sz=arc(y0,y1),arc(z0,z1)
    surf([loop(cB,h1,*borel,h0)],0); surf([loop(*zig,k1,so,k0)],1); surf([loop(so,j1,sz,j0)],0)
    G.synchronize(); M=gmsh.model.mesh
    for x in (cA,cB): M.setTransfiniteCurve(x,Nb+1)
    R=[math.cos(e),-math.sin(e),0,0,math.sin(e),math.cos(e),0,0,0,0,1,0,0,0,0,1]
    M.setPeriodic(1,[e1,g1,h1,k1,j1],[e0,g0,h0,k0,j0],R)
    for t,s in reg.items(): gmsh.model.addPhysicalGroup(2,s,t+1)
    gmsh.option.setNumber('Mesh.Algorithm',6); M.generate(2)
    ids,co,_=M.getNodes(); idx=np.zeros(int(ids.max())+1,int)-1; X=co.reshape(-1,3)[:,:2]
    tri=[];mat=[]
    for t in reg:
        for s in reg[t]:
            et,_,nn=M.getElements(2,s)
            for a,b in zip(et,nn):
                if a==2: tri.append(b.reshape(-1,3).astype(int)); mat+=[t]*(len(b)//3)
    tri=np.concatenate(tri); idx[ids.astype(int)]=np.arange(len(ids)); tri=idx[tri]; gmsh.finalize()
    return X,tri,np.array(mat),rA,rB,e
class IPM(Machine):
    def __init__(s,car,stat='M270',rot=None,T=21.,Br=None,mur=1.05,kf=.95,Nb=360,h=1.0,dip=True,tol=1e-5,**over):
        c=dict(CARS[car],**over); s.c=c; X,tri,mat,rA,rB,e=mesh(c,Nb,h,dip); X=X*MM; rA*=MM; rB*=MM; rot=rot or stat
        s.car=car; s.tol=tol; s.g=Geo(Q=48,p=4,outrunner=0); s.t=8; s.anti=-1; s.span=e; s.nq=6; s.npo=1; s.Nb=Nb; s.mur=mur
        s.Br=Br=Br or c['Br20']*(1-.0011*(T-20)); s.rA,s.rB=rA,rB
        r=np.hypot(*X.T); th=np.arctan2(X[:,1],X[:,0]); eps=1e-7
        hi=np.abs(th-e)<eps; lo=np.abs(th)<eps; used=np.zeros(len(X),bool); used[tri.ravel()]=True
        A=np.where(used&(abs(r-rA)<1e-8)&~hi)[0]; B=np.where(used&(abs(r-rB)<1e-8)&~hi)[0]; A=A[np.argsort(th[A])]; B=B[np.argsort(th[B])]
        assert len(A)==len(B)==Nb,(len(A),len(B)); 
        # numbering: circle A first, circle B second, then the rest; the far edge takes the near edge's nodes with the other sign
        new=-np.ones(len(X),int); new[A]=np.arange(Nb); new[B]=Nb+np.arange(Nb); rest=np.where(used&~hi&(new<0))[0]; new[rest]=2*Nb+np.arange(len(rest)); cnt=2*Nb+len(rest)
        L=np.where(lo&used)[0]; HI=np.where(hi&used)[0]
        for k in HI: j=L[np.argmin(abs(r[L]-r[k]))]; assert abs(r[j]-r[k])<1e-8; new[k]=new[j]
        s.nA0,s.nB0=0,Nb; s.nband0=len(tri); x=X[tri][:,:,0]; y=X[tri][:,:,1]; wrap=hi[tri]; T_=new[tri]
        a=np.append(A,np.where(used&hi&(abs(r-rA)<1e-8))[0]); b=np.append(B,np.where(used&hi&(abs(r-rB)<1e-8))[0]); bt=[]
        for k in range(Nb):
            q=((a[k],a[k+1],b[k+1]),(a[k],b[k+1],b[k])) if k%2 else ((a[k],a[k+1],b[k]),(a[k+1],b[k+1],b[k])); bt+=q
        bt=np.array(bt); x=np.vstack([x,X[bt][:,:,0]]); y=np.vstack([y,X[bt][:,:,1]]); wrap=np.vstack([wrap,hi[bt]]); T=np.vstack([T_,new[bt]])
        m=np.concatenate([mat,np.zeros(len(bt),int)]); s.tag=m; s.x,s.y=x,y; s.nn=cnt; s.T=T; s.S=np.where(wrap,-1.,1.)
        b_=np.stack([y[:,1]-y[:,2],y[:,2]-y[:,0],y[:,0]-y[:,1]],1); c_=np.stack([x[:,2]-x[:,1],x[:,0]-x[:,2],x[:,1]-x[:,0]],1)
        A2=(x[:,1]-x[:,0])*(y[:,2]-y[:,0])-(x[:,2]-x[:,0])*(y[:,1]-y[:,0]); neg=A2<0; b_[neg]*=-1; c_[neg]*=-1; s.D=abs(A2)/2; s.b,s.c=b_,c_; assert s.D.min()>1e-13
        s.K1=(b_[:,:,None]*b_[:,None,:]+c_[:,:,None]*c_[:,None,:])/(4*s.D[:,None,None]); s.cx,s.cy=x.mean(1),y.mean(1)
        s.mat=np.where(m==1,1,np.where(m==2,2,np.where((m==3)|(m==4),3,np.where(m>=10,4,0))))
        s.mdir=np.zeros((len(T),2)); an=e/2
        for t,sg in ((3,1),(4,-1)): q=m==t; s.mdir[q]=[math.cos(an-sg*TILT),math.sin(an-sg*TILT)]     # normal to each magnet, outwards
        num=1/(MU0*mur); s.fm=np.zeros(cnt); np.add.at(s.fm,T,num*Br*(s.mdir[:,0:1]*c_-s.mdir[:,1:2]*b_)/2*s.S)
        s.pc=np.zeros((3,cnt)); ph=(0,2,1); sg=(1,-1,1); s.Aslot=s.D[m==10].sum()      # belts a, -c, b; one conductor per slot
        for k in range(6):
            q=m==10+k; np.add.at(s.pc[ph[k//2]],T[q],(sg[k//2]*s.D[q]/3/s.D[q].sum())[:,None]*s.S[q])
        s.tab=np.stack([np.stack(nu_table(stat,kf)[1:]),np.stack(nu_table(rot,kf)[1:])]); s.kf=kf; s.stat,s.rot=stat,rot
        s.nl=np.where(s.mat==1,0,np.where(s.mat==2,1,-1)); s.nulin=np.where(s.mat==3,num,1/MU0)
        s.free=np.ones(cnt,bool); rr=np.zeros(cnt); rr[T.ravel()]=np.hypot(x,y).ravel(); s.free[(rr<c['Rri']*MM+1e-7)|(rr>(c['OD']/2+5)*MM-1e-7)]=False
        s.fmap=-np.ones(cnt,np.int64); s.fmap[s.free]=np.arange(s.free.sum()); s.A0=np.zeros(cnt); s.f=None
        s.Tband=T[s.nband0:].copy(); s.Sband=s.S[s.nband0:].copy(); s.isA=s.Tband<Nb
        s.zs=c['turns']/c['paths']; s.L=c['Ls']*MM; s.cc=c
        # places where flux density is read: middle of each tooth and of the yoke behind each slot
        rc=np.hypot(s.cx,s.cy)/MM; s.rc=rc
    def emf(s,npos=60):
        """Line-to-neutral rms volts per 1000 rpm at no load, whole wave (what a true-rms meter reads), and the fundamental."""
        l=np.array([s.solve(int(round(k*s.Nb/npos)),(0,0,0))['lam'][0] for k in range(npos)])/s.t*8*s.zs*s.L   # one phase, all poles in series times conductors
        l=np.append(l,-l); w=1000/60*2*math.pi*4; k=np.fft.rfft(l)/len(l)*2; n=np.arange(len(k)); r=math.sqrt((abs(k*n)**2).sum()/2)*w; return r,abs(k[1])*w/math.sqrt(2),abs(k[1])
    def dc(s,I,shift,phase=0):
        """Torque with direct current I into one phase and back through the other two (locked-rotor test). shift in band steps."""
        a=[I*s.zs*v for v in (1,-.5,-.5)]; return s.solve(shift,a)
    def fluxd(s,r):
        """Mean flux density in the iron, T: largest over teeth at mid height (iron share kf removed) and largest over the yoke cross-sections."""
        A=r['A']; R=s.cc; pitch=math.pi/24; o=[]; yk=[]
        # flux through a tooth = A(slot k)-A(slot k-1) at mid slot height, from mean A over a small patch
        rt=(R['ID']/2+R['tip']+(R['ID']/2+R['slot']-R['w2']/2))/2
        def at(rr,k):
            th=np.arctan2(s.cy,s.cx); d=np.hypot((s.rc-rr),(th-(k+.5)*pitch)*rr); q=np.argsort(d)[:6]; w=s.S[q]*A[s.T[q]]; return w.mean()
        a=[at(rt,k) for k in range(6)]; a.append(-a[0]); w=2*rt*math.sin(pitch/2)-(R['w1']+R['w2'])/2
        bt=[abs(a[k+1]-a[k])/(w*MM)/s.kf for k in range(6)]
        rb=R['ID']/2+R['slot']+.6; yk=[abs(at(rb,k))/((R['OD']/2-rb)*MM)/s.kf for k in range(6)]
        return max(bt),max(yk)
if __name__=='__main__':
    import time
    for car in CARS: print(car,{k:round(v,2) for k,v in check(CARS[car]).items()})
    for car in (sys.argv[1:] or CARS):
        t=time.time(); m=IPM(car); print(car,'nodes',m.nn,'tri',len(m.T),round(time.time()-t,1),'s'); t=time.time(); r=m.solve(0,(0,0,0)); print('no-load its',m.it,m.conv,round(time.time()-t,2),'s T',r['T'],'tooth, yoke T',m.fluxd(r)); print('V rms per krpm (whole, fundamental), peak linkage',m.emf(24),flush=True)
