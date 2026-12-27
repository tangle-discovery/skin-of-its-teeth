import sys,json,math; sys.path[:0]=['analysis/em','analysis/search','analysis/thermal']   # run from the repo root: overcurrent.py <times peak current>
from motor import *; from swarm import BR20; import numpy as np
import system; k=float(sys.argv[1]); D=json.load(open('design.json')); mm=D['motor']; g=mm['g']; mg=mm['mg']
m=Machine(g,stat=mm['stat'],rot=mm['rot'],Br=Temp.Br(BR20[mg],100.),kfr=1.0,tol=1e-3,h=1.0); m.find_d(); NI=k*60e6*coil(g,.01)['As']*mm['fill']*math.sqrt(2)
kn=system.knee(mg,100.); im=m.mat==3; w=[]
for sh in (0,3,6):
    r=m.solve(sh,m.currents(sh,NI)); 
    b=(r['Bx'][im]*np.cos(0)+0); q=np.where(im)[0]; pole=m.aux[q]//4
    # field along each magnet's own direction, in the rotor frame of the solver
    d=m.mdir[q]; bb=r['Bx'][q]*d[:,0]+r['By'][q]*d[:,1]; o=np.argsort(bb); a=np.cumsum(m.D[q][o])/m.D[q].sum(); w.append((float(bb[o][np.searchsorted(a,.01)]),float((m.D[q]*(bb<kn)).sum()/m.D[q].sum())))
T=m.torque(NI,npos=2)[0]; print(json.dumps(dict(k=k,B1=min(x[0] for x in w),below=max(x[1] for x in w),knee=kn,T=float(T))))
