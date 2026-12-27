# Near-ideal iron (mu_r 1e5), one rotor position: separates slot geometry from saturation in hand.md. Writes hand_linear_fe.json.
from check_fenics import *
o={}
for n,g in CASES.items():
    S=Solver(g,0.,h=1.3); S.tb={k:(x,np.full_like(y,1/MU0/1e5)) for k,(x,y) in S.tb.items()}
    r=S.solve([0,0,0],tol=1e-7); ld,_=dq(r['lam'],S.ax,0.)
    o[n]=ld; print(n,ld,flush=True)
json.dump(o,open(os.path.join(HERE,'hand_linear_fe.json'),'w'),indent=1)
