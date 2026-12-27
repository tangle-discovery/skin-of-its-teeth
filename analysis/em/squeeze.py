"""What the shrink fit costs in torque: the housing squeezes the stator yoke along its flux, and squeezed cobalt-iron needs more field.
H = 1.5 sigma d(lambda)/dB with lambda = LS (B/BS)^2, added to the B-H curve of the yoke only (the teeth carry flux across the squeeze). usage: squeeze.py MPa"""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../search']; import numpy as np, em2d, materials; from motor import *; from swarm import BR20
LS,BS=65e-6,2.35          # saturation stretch of 49% CoFe (assumed, handbook 60-70 ppm from memory) and saturation, T
def run(MPa,J=(15.,60.),npos=4,h=1.0):
    D=json.load(open(H+'/../../design.json')); m=D['motor']; g=m['g']; a=em2d.Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80.),kfr=1.,h=h,tol=1e-3)
    if MPa:
        b2,nu,_=materials.nu_table(m['stat'],.95); s=MPa*1e6; n2=np.minimum(nu+3*s*LS/BS**2,1/materials.MU0); n2=np.maximum.accumulate(n2) if (np.diff(nu)>=0).all() else n2
        xy=[q.mean(1) if q.ndim==2 and len(q)==len(a.T) else q[a.T].mean(1) for q in(a.x,a.y)]; r=np.hypot(*xy); ry=g['Rso']-g['hsy']; y=(a.mat==1)&(r>ry)
        a.tab=np.concatenate([a.tab,np.stack([n2,np.gradient(n2,b2)])[None]]); a.nl=a.nl.copy(); a.nl[y]=2; share=float(y.sum())
    a.find_d(); As=coil(g,.01)['As']; return dict(MPa=MPa,yoke_elements=share if MPa else 0,**{f'T_{j:g}':float(a.torque(j*1e6*As*m['fill']*math.sqrt(2),npos=npos)[0]) for j in J})
if __name__=='__main__': print(json.dumps(run(float(sys.argv[1]))))
