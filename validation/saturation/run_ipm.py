"""Locked-rotor torque of the two Toyota motors, predicted. usage: run_ipm.py car case out.json
Direct current I into phase a, half back through b and c; rotor stepped through the torque-producing angles; torque per position, tooth and yoke flux."""
import sys,json,time; from ipm import *
PUB=json.load(open(H+'/bh_published.json'))
for k in ('M19','M235'): materials.BH[k]=dict(B=PUB[k]['B'],H=PUB[k]['H'],rho=7650.)
def aligned(m):
    """Band step at which the magnets put the most flux through phase a (rotor d axis on the phase a axis)."""
    l=np.array([m.solve(k*m.Nb//12,(0,0,0))['lam'][0] for k in range(12)]); c=np.fft.rfft(np.append(l,-l))[1]; return -np.angle(c)/math.pi*m.Nb   # l ~ cos(pi (k-k0)/Nb)
CUR=[25,50,75,100,150,200,250,300]
def run(car,cur=CUR,ang=range(80,166,5),**kw):
    """ang: electrical degrees the current vector leads the magnet axis (90 = pure q)."""
    m=IPM(car,**kw); k0=aligned(m); o=dict(car=car,Br=m.Br,kf=m.kf,stat=m.stat,ang=list(ang),I=list(cur),T=[],Btooth=[],Byoke=[],conv=[])
    sg=None
    for I in cur:
        T=[];bt=0;by=0;best=-1e9
        for a in ang:
            for s in ((1,-1) if sg is None else (sg,)):
                sh=k0-s*a/180*m.Nb; w=int(round(sh)); 
                r=m.dc(I,w); t=r['T']*m.L
                if sg is None and t>0: sg=s; break
            T.append(t); o['conv'].append(m.conv)
            if t>best: best=t; bt,by=m.fluxd(r)
        o['T'].append(T); o['Btooth'].append(bt); o['Byoke'].append(by); print(car,I,'peak %.1f at %d'%(max(T),list(ang)[int(np.argmax(T))]),'B %.2f %.2f'%(bt,by),m.it,'%.0e'%m.conv,flush=True)
    return o
EMF={'camry':29.47,'prius':52.0}
CASES={'A':{},'B':{},'B_M19':dict(stat='M19'),'B_M235':dict(stat='M235'),'B_NO20':dict(stat='NO20'),'A_M19':dict(stat='M19'),'A_M235':dict(stat='M235'),'A_NO20':dict(stat='NO20'),'B_kf98':dict(kf=.98),'A_kf98':dict(kf=.98),'B_60C':dict(T=60.),'B_fine':dict(h=.6)}
if __name__=='__main__':
    print(__doc__)
    car=sys.argv[1]; fn=H+f'/predicted_{car}.json'; R=json.load(open(fn)) if os.path.exists(fn) else {}; bm=json.load(open(H+f'/emf_{car}.json'))['Br_matching_emf']
    for n in (sys.argv[2:] or CASES):
        if n in R: continue
        k=dict(CASES[n]); t=time.time()
        if n[0]=='B': k['Br']=bm*(1-.0011*(k.pop('T',21.)-21)) 
        main=n in('A','B'); print('==',n,k,flush=True)
        a=[] if main else [R[n[0]]['ang'][int(np.argmax(R[n[0]]['T'][R[n[0]]['I'].index(I)]))] for I in (100,250)]     # variants: only around the angle of peak found before
        R[n]=run(car,CUR if main else [100,250],range(80,166,5) if main else range(min(a)-5,max(a)+6,5),**k); R[n]['seconds']=time.time()-t; json.dump(R,open(fn,'w'),indent=0)
