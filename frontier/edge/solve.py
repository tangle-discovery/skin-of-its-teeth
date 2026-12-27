"""Re-solve the best motors with stronger magnets and better steel. usage: solve.py PART PARTS -> solved_PART.jsonl ; solve.py pick -> candidates.json
Candidates: from every makeable inner-rotor motor in the archive, the 20 that make the lightest machine at 60 A/mm2 and the 20 that do so at 120 A/mm2."""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); A=H+'/../../analysis/'; sys.path[:0]=[A+'em',A+'search']
import numpy as np, materials
from system import *; import system; H=os.path.dirname(os.path.abspath(__file__))
LEV=dict(base=(1,1,(60.,66.,120.)),magnet=(1.1,1,(60.,)),steel=(1,1.1,(60.,)),both=(1.1,1.1,(66.,)),magnet_big=(1.3,1,(60.,)),steel_big=(1,1.3,(60.,)))   # magnet strength, steel, A/mm2 needed
N=20
def pick():
    D=load(); D=[d for d in D if 'r' in d and makeable(d['g']) and not d['g']['outrunner']]; ids={}
    for J in (60.,120.):
        E=D
        if J>70:                                    # the archive stops at 70 A/mm2: carry the last slope on to 120, only to choose whom to solve
            E=[]
            for d in D:
                e=dict(d); r=dict(d['r']); x,y=r['NI'],r['T']; s=(y[-1]-y[-2])/(x[-1]-x[-2]); n=120/70*x[-1]; r['NI']=x+[n]; r['T']=y+[y[-1]+s*(n-x[-1])]; e['r']=r; E.append(e)
        S,R=combine(E,(J,)); ts=np.array(['two-stage' in r['architecture'] for r in R]); S=S[ts[S[:,1].astype(int)]]; k=0
        for j in np.argsort(S[:,4]):
            i=E[int(S[j,0])]['id']
            if i not in ids or J not in ids[i]: ids.setdefault(i,[]).append(J); k+=1
            if k>=N: break
    json.dump(sorted([dict(id=d['id'],g=d['g'],stat=d['stat'],rot=d['rot'],mg=d['mg'],r=d['r'],rank=list(ids).index(d['id'])) for d in D if d['id'] in ids],key=lambda d:d['rank']),open(H+'/candidates.json','w')); print(len(ids),'candidates from',len(D),'makeable inner-rotor motors')
def main(k,n):
    from motor import Machine,Temp,demag_field; from motor import coil
    T0=materials.nu_table; f=open(f'{H}/solved_{k}.jsonl','w')
    import em2d
    for d in json.load(open(H+'/candidates.json'))[k::n]:
        o=dict(id=d['id'],lev={})
        for name,(b,s,JX) in LEV.items():
            em2d.nu_table=lambda m,kf=1.0,s=s,**kw: T0(m,kf*s,**kw)     # the steel carries s times the flux density at every field strength
            m=Machine(d['g'],tol=1e-3,stat=d['stat'],rot=d['rot'],Br=b*Temp.Br(BR20[d['mg']],80.),h=1.0,kfr=1.0); NI=[J*1e6*d['r']['As']*FF*math.sqrt(2) for J in JX]; m.find_d(); o['lev'][name]=dict(NI=NI,T=[float(m.torque(x,npos=2)[0]) for x in NI])
        f.write(json.dumps(o)+'\n'); f.flush()
if __name__=='__main__': pick() if sys.argv[1]=='pick' else main(int(sys.argv[1]),int(sys.argv[2]))
