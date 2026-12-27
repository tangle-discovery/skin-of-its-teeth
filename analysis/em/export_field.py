"""Field frames for the page. Writes page/data/field.json: one sector mesh, node potentials for nf rotor positions over one
electrical period at a few currents. The page repeats the sector t times (sign flips every sector when anti=-1)."""
import sys,os,json; import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); from motor import *
def export(d,L,path,nf=24,h=1.4,levels=(-.5,-.2,0.,.2,.5,1.),NIpk=None,TM=80.):
    sys.path.insert(0,HERE+'/../search'); from swarm import BR20   # same grade table as the search
    g=d['g']; m=Machine(g,stat=d['stat'],rot=d['rot'],Br=Temp.Br(BR20[d['mg']],TM),h=h,tol=1e-4,kfr=1.0); m.find_d()
    NIpk=NIpk or 60e6*coil(g,1)['As']*.5*np.sqrt(2); per=2*m.Nb//m.npo; fr=[]
    st=np.arange(m.nband0); isr=st<m.nrtri
    amax=0;out=[]
    for lv in levels:
        A=[];T=[]
        for k in range(nf):
            sh=int(round(k*per/nf)); r=m.solve(sh,m.currents(sh,NIpk*lv)); A.append(r['A']); T.append(r['T']*L)
        amax=max(amax,np.abs(A).max()); out.append(dict(level=lv,NI_pk=NIpk*lv,torque_Nm=[round(float(x),4) for x in T],A=A,shift=[int(round(k*per/nf)) for k in range(nf)]))
    q=lambda A:[int(x) for x in np.round(np.asarray(A)/amax*9999)]
    for o in out: o['A']=[q(a) for a in o['A']]
    J=dict(note='A = vector potential / Amax * 9999, node order as x,y in mm at rotor shift 0; rotor nodes (index<nrot) turn by shift*step_rad. tri = node triples, wrap bit mask says which corner belongs to the next sector (rotate by span, multiply A by anti). mat 0 air 1 stator iron 2 rotor iron 3 magnet 4 copper',
      Amax_Wb_per_m=float(amax),t=m.t,span=m.span,anti=m.anti,nrot=int(m.nrot+m.Nb),step_rad=m.span/m.Nb,Q=g['Q'],p=g['p'],outrunner=g['outrunner'],
      xy=[[round(float(a*np.cos(b)*1e3),3),round(float(a*np.sin(b)*1e3),3)] for a,b in zip(m.R,m.TH)],
      tri=m.T[:m.nband0].tolist(),wrap=[int((s!=1)@[1,2,4]) if m.anti<0 else 0 for s in m.S[:m.nband0]],ntri_rotor=int(m.nrtri),mat=m.mat[:m.nband0].tolist(),
      coil_phase=m.ph.tolist(),coil_sign=m.sg.tolist(),L=L,frames=out)
    if m.anti>0: J['wrap']=m.wrapmask.tolist()
    os.makedirs(os.path.dirname(path),exist_ok=True); json.dump(J,open(path,'w'),separators=(',',':')); return J
if __name__=='__main__':
    D=json.load(open(HERE+'/../../design.json')); J=export(D['motor'],D['motor']['L'],HERE+'/../../page/data/field.json'); print(len(J['xy']),'nodes',[np.mean(f['torque_Nm']).round(2) for f in J['frames']],os.path.getsize(HERE+'/../../page/data/field.json')//1000,'kB')
