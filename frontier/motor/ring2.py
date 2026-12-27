"""The two-lobed bend and ring note of stator plus housing, second method: a body of revolution, displacement written as cos(2 theta) by hand,
so the 3D problem becomes a small one in the r-z plane. Housing drawn from its turned profile in cad/actuator.py: 1.2 mm wall, 3 mm bulkhead, front wall, bearing ring.
The unknown is the tooth zone: teeth with copper and resin between them, smeared into one stiffness. Three guesses bracket it. -> ring2.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
from ngsolve import *; from netgen.occ import *; import ngsolve, numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import eigsh,splu
ngsolve.SetNumThreads(1); H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path.insert(0,R0+'/analysis/em'); from motor import masses,coil,D_CU
D=json.load(open(R0+'/design.json')); m=D['motor']; g=m['g']; L=m['L']*1e3; M=json.load(open(R0+'/cad/out/masses.json')); fe=M['fe']; gear=D['gear']['ratio']; zc=[p for p in M['parts'] if p['id']=='stator'][0]['centroid_mm'][2]
P=json.load(open(H+'/ring.json'))['36 slots 34 poles']; pr={k:max(v['pressure_Pa_by_time_order']['2'],v['pressure_Pa_by_time_order']['-2']) for k,v in P.items() if 'current' in k}
Ri,Ro=g['Rsi']*1e3,g['Rso']*1e3; Ry=Ro-g['hsy']*1e3; z0,z1=zc-L/2,zc+L/2; zb0,zb1=fe['pad'][0],fe['zb']; Rh=Ro+1.2; n=2
rect=lambda r0,r1,a,b: MoveTo(r0,a).Rectangle(r1-r0,b-a).Face()
def mesh_(h,cover,bare=False):
    hs=rect(Rh,fe['OD'],zb0,zb1)+rect(Ro,Rh,0,zb1)+rect(13.5,Rh,zb0,zb1)+rect(fe['Rsh']-.6,fe['Rsh']+.6,zb1,fe['z0']-1)+rect(fe['ro'],fe['OD'],fe['z0']-1,fe['z1'])+rect(fe['Rsh']-.6,fe['OD'],fe['z0']-2,fe['z0'])
    st=rect(fe['rm']+1.2,fe['ro'],fe['z0'],fe['z1']); yk=rect(Ry,Ro,z0,z1); tz=rect(Ri,Ry,z0,z1); hs.faces.name='al'; yk.faces.name='yoke'; tz.faces.name='teeth'; st.faces.name='steel'; parts=[yk,tz] if bare else [hs,yk,tz,st]
    if cover: c=rect(.01,Ro,0,1.2); c.faces.name='al'; parts.append(c)
    geo=Glue(parts); 
    for e in geo.edges:
        c=e.center
        if abs(c.x-Ri)<.01: e.name='bore'
        if abs(c.x-fe['OD'])<.01 and zb0<c.y<zb1: e.name='pad'
    return Mesh(OCCGeometry(geo,dim=2).GenerateMesh(maxh=h))
A=coil(g,1)['As']*2*g['Q']; w=masses(g,1.,m['fill'],m['stat'],m['rot']); Af=math.pi*(Ro**2-Ry**2)*1e-6; rt=(w['fe']-Af*.95*8120+A*m['fill']*D_CU+A*(1-m['fill'])*1600)/(math.pi*(Ry**2-Ri**2)*1e-6)
def run(Et,h=.6,held=True,cover=False,bare=False):
    held=held and not bare; me=mesh_(h,cover,bare); S_=H1(me,order=2,dirichlet='pad' if held else ''); V=FESpace([S_,S_,S_]); (u,v,q),(a_,b_,c_)=V.TnT(); r=x
    E=me.MaterialCF({'al':71700.,'yoke':200000.,'teeth':Et,'steel':208000.}); nu=.3; rho=me.MaterialCF({'al':2.81e-9,'yoke':.95*8.12e-9,'teeth':rt*1e-12,'steel':7.85e-9}); mu=E/2/(1+nu); lam=E*nu/(1+nu)/(1-2*nu)
    e=lambda u,v,q:(grad(u)[0],(u+n*v)/r,grad(q)[1],grad(u)[1]+grad(q)[0],-n*u/r+grad(v)[0]-v/r,grad(v)[1]-n*q/r)
    s,t=e(u,v,q),e(a_,b_,c_); tr=lambda z:z[0]+z[1]+z[2]
    a=BilinearForm(V,symmetric=False); a+=r*(lam*tr(s)*tr(t)+2*mu*sum(s[k]*t[k] for k in range(3))+mu*sum(s[k]*t[k] for k in range(3,6)))*dx; b=BilinearForm(V,symmetric=False); b+=r*rho*(u*a_+v*b_+q*c_)*dx; f=LinearForm(V); f+=r*1e-6*a_*ds('bore')
    a.Assemble();b.Assemble();f.Assemble(); fr=np.array([i for i in range(V.ndof) if V.FreeDofs()[i]]); mt=lambda B:sp.csc_matrix(sp.csr_matrix(B.mat.CSR()))[fr][:,fr]; K=mt(a); Mm=mt(b); K=(K+K.T)/2; Mm=(Mm+Mm.T)/2
    G=GridFunction(V); X=np.zeros(V.ndof); X[fr]=splu(K+(1e-9*Mm if not held else 0*Mm)).solve(f.vec.FV().NumPy()[fr]); G.vec.FV().NumPy()[:]=X; B=me.Boundaries('bore'); give=Integrate(G.components[0],B)/L; end=[G.components[0](me(Ri+.01,z)) for z in (z0+.05,z1-.05)]
    W,Z=eigsh(K,k=5,M=Mm,sigma=-1e3,which='LM'); o=[]
    for wq,z in zip(W,Z.T): X[:]=0; X[fr]=z; G.vec.FV().NumPy()[:]=X; o.append((math.sqrt(max(wq,0))/2/math.pi, Integrate(r*rho*G.components[0]**2,me)/max(Integrate(r*rho*(G.components[0]**2+G.components[1]**2+G.components[2]**2),me),1e-30)*Integrate(G.components[0]**2,B)))
    o.sort(); tot=sum(q[1] for q in o); hz=[q[0] for q in o]; main=max(o,key=lambda q:q[1])[0]
    return dict(tooth_zone_GPa=Et/1e3,held_at_thigh_pads=held,rear_cover=cover,bare_stator_in_the_hand=bare,mesh_mm=h,ring_note_Hz=round(hz[0]),main_note_Hz=round(main),notes_Hz=[round(q) for q in hz],knee_rad_s_at_ring_note=round(hz[0]/2/g['p']*2*math.pi/gear,2),bend_um_full_current=round(give*pr['full current']*1e3,2),bend_um_no_current=round(give*pr['no current']*1e3,2),bend_um_rear_front_ends=[round(q*pr['full current']*1e3,2) for q in end])
if __name__=='__main__':
    R=[]
    for kw in (dict(Et=200.),dict(Et=200.,held=False),dict(Et=200.,cover=True),dict(Et=3000.),dict(Et=10000.),dict(Et=10000.,h=.35),dict(Et=30000.),dict(Et=30000.,cover=True)): R.append(run(**kw)); print(json.dumps(R[-1]),flush=True)
    json.dump(dict(design=D['version'],tooth_zone_density_kg_m3=rt,pressure_Pa=pr,rows=R,note='tooth zone 0.2 GPa = coils loose; 3 to 30 = potted, guessed: resin alone is about 3 to 10, copper wire and cobalt-iron teeth stiffen it'),open(H+'/ring2.json','w'),indent=1)
