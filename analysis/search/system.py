"""Combine every solved motor cross-section with every gear design: stack length follows from the torque, then mass, heat, length, cost.
usage: system.py  -> analysis/search/elite.jsonl (seeds for evolve), systems.npz, front.json"""
import sys,os,json,glob,math,csv; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../em')
from motor import coil,RHO_CU20,ACU,Temp,MU0
from swarm import FF,JS,BR20
C=dict(Tout=140./.83,Trms=27.4,wrms=2.4,  # solver must reach 169 N·m: 140 survives the worst blind torque miss (0.83), 147 at the median one (0.87)
  motor_extra=1.12,gear_extra=1.137,rotor_etc_g=40.,  # potting+insulation+leads (21 bought kits weigh ~15% more than our bare sum); pillars and hubs in gear; rotor hub, rotor bearings, ring-1 support, seal, grease (calibrated: the model gives the v1 CAD mass, 885 g + 14 g potting)
  shell_g_mm=1.16,plates_g=52.,brg_g=94.,elec_g=22.,screws_g=12.,  # covers, bulkhead, bearing, electronics; calibrated on cad v1
  Tw=120.,end_mm=1.2,Rth=1.6)
COST=dict(NO20=6.,CoFe=95.,steel=4.,mag=dict(N48SH=85.,N52SH=105.,N45UH=125.,N48UH=140.),cu=14.) # $/kg finished material, 10k volume, assumed
def endfac(Lmm): return 1-C.get('k3d',.55)/np.maximum(Lmm,3)   # fraction of 2D flux kept in a stack this short (from end_effect.json)
def gears():
    R=[r for r in csv.DictReader(open(H+'/../gear/pareto.csv')) if 'cycloid' not in r['architecture']]; o=[]   # cycloids left out: their efficiency is assumed, not computed
    for r in R:
        s1=float(r.get('stage1_OD_mm') or 0)/2 if 'two-stage' in r['architecture'] else 0
        o.append((float(r['ratio']),float(r['mass_g']),float(r['axial_mm']),float(r['axial_beside_motor_mm']),float(r['eff_fwd']),float(r['inertia_input_gmm2']),s1,float(r['backlash_mean_arcmin'])))
    return R,np.array(o)
def load():
    D=[];seen=set()
    for f in sorted(glob.glob(H+'/runs/*.jsonl')):
        for i,l in enumerate(open(f)):
            try: d=json.loads(l)
            except: continue
            k=json.dumps([d['g'],d['stat'],d['rot'],d['mg']],sort_keys=True)
            if k in seen: continue                              # the same motor sent home by two workers counts once
            seen.add(k); d['id']=os.path.basename(f)[:-6]+':'+str(i); D.append(d)
    return D
MAKE=dict(bt=1.8e-3,hsy=1.2e-3,hry=1.0e-3,hm=1.5e-3,g=.35e-3,Q=36,ht=.5e-3)  # shop floors: tooth, yoke, rotor ring, magnet, air gap, most slots, tip
HCJ={'N48SH':1592e3,'N52SH':1592e3,'N45UH':1990e3,'N48UH':1990e3}   # A/m at 20 C, grade minimum (SH 20 kOe, UH 25 kOe)
def knee(mg,T):
    """Flux density where the magnet starts to lose strength for good: Br - mu0 mur 0.95 Hcj, both at temperature T."""
    return Temp.Br(BR20[mg],T)-MU0*1.05*.95*Temp.Hcj(HCJ[mg],T)
def makeable(g): return g['bt']>=MAKE['bt'] and g['hsy']>=MAKE['hsy'] and g['hry']>=MAKE['hry'] and g['hm']>=MAKE['hm'] and g['g']>=MAKE['g'] and g['Q']<=MAKE['Q'] and g['ht']>=MAKE['ht']
def combine(D,Jpk=(35.,50.,60.)):
    R,G=gears(); out=[]
    for n,d in enumerate(D):
        if 'r' not in d: continue
        g,r=d['g'],d['r']; NI=np.array([0]+r['NI']); T=np.array([0]+r['T']); inn=not g['outrunner']
        bore=(g['Rsi']-g['g']-g['hm']-g['hry'] if inn else g['Rso'])*1e3-1.0
        s=(r['m16']['total']-r['m8']['total'])/8; m0=r['m8']['total']-8*s; js=(r['m16']['J']-r['m8']['J'])/8
        for J in Jpk:
            ni=J*1e6*r['As']*FF*math.sqrt(2); t=np.interp(ni,NI,T)*1e-3      # N·m per mm
            Tm=C['Tout']/(G[:,0]*G[:,4]); L=Tm/t; 
            for _ in range(3): L=Tm/(t*endfac(L))
            nest=(G[:,6]>0)&(G[:,6]<bore); ax=np.where(nest,G[:,3],np.where(G[:,6]>0,G[:,2],G[:,2]))
            Lm=L+2*(r['aend']*1e3)+2*.5; tot=Lm+ax+5.                    # 5 mm: covers, encoder
            mm=(m0+s*L)*1e3*C['motor_extra']; hs=C['shell_g_mm']*tot+C['plates_g']+C['brg_g']+C['elec_g']+C['screws_g']+C['rotor_etc_g']
            if not inn: hs=hs+10.                                        # rotor can hub
            M=mm+G[:,1]*C['gear_extra']+hs
            k=r['T'][0]/r['NI'][0]*1e-3*endfac(L); nir=C['Trms']/(G[:,0]*G[:,4])/(k*L)
            rho=RHO_CU20*(1+ACU*(C['Tw']-20)); lt=2*(L*1e-3+r['lend']); pc=g['Q']*nir**2/2*rho*lt/(r['As']*FF)
            fe=C['wrms']*G[:,0]*g['p']/(2*np.pi); pf=r['pfe']*L*1e-3*(fe/1000)**1.5
            q=(L>=5)&(L<=C.get('Lmax',30.))&(tot<=C.get('len_mm',70.))&(r['Bmin']*Temp.Br(1,100)/Temp.Br(1,80)>knee(d['mg'],100.)+.03)
            cost=(r['m8']['fe']*COST[d['stat']]*1.8+0)*L/8+ (r['m8']['mag']*COST['mag'][d['mg']]*(1.35 if g['mag']=='halbach' else 1))*L/8+r['m16']['cu']*COST['cu']+(r['m8']['yoke']*(COST['CoFe'] if d['rot']=='CoFe' else COST['steel']))*L/8+.12*g['Q']+.05*2*g['p']*(2 if g['mag']=='halbach' else 1)+18+G[:,1]*.06
            i=np.where(q)[0]
            if len(i): out.append(np.column_stack([np.full(len(i),n),i,np.full(len(i),J),L[i],M[i],mm[i],pc[i]+pf[i],tot[i],cost[i],(js*L[i]+r['m8']['J']-8*js)*G[i,0]**2+G[i,5]*1e-9*G[i,0]**2,Tm[i]]))
    return (np.concatenate(out) if out else np.zeros((0,11))),R
COLS=['design','gear','Jpk','L_mm','mass_g','motor_g','heat_W','length_mm','cost','Jrefl','Tm']
def pareto(X):
    """indices of non-dominated rows, minimise all columns"""
    i=np.lexsort(X.T[::-1]); keep=[]
    for k in i:
        if not any((X[j]<=X[k]).all() for j in keep): keep.append(k)
    return keep
def chosen_family(D,S,R,Jmax=60.):
    """Rows that match the frozen architecture, can be made, and hold peak for 4 s even with no conduction (J <= 60 A/mm2)."""
    mk=np.array([('r' in d) and makeable(d['g']) and not d['g']['outrunner'] for d in D]); ts=np.array(['two-stage' in r['architecture'] for r in R])
    return mk[S[:,0].astype(int)]&ts[S[:,1].astype(int)]&(S[:,2]<=Jmax)
def line(D,R,s):
    d=D[int(s[0])];g=d['g']; return f"{g['Q']}/{2*g['p']} "+('out' if g['outrunner'] else 'in')+f" {g['mag']} {d['stat']} {d['rot']} {d['mg']} | {R[int(s[1])]['architecture'][:12]} {R[int(s[1])]['ratio']} | "+' '.join(f'{c}={v:.4g}' for c,v in zip(COLS[2:],s[2:]))
def main():
    D=load(); S,R=combine(D); ok=sum('r' in d for d in D); print(len(D),'designs tried,',ok,'solved,',len(S),'feasible actuators'); best={}
    q=chosen_family(D,S,R); mk=np.array([('r' in d) and makeable(d['g']) for d in D])[S[:,0].astype(int)]
    for tag,X,k in(('chosen',S[q],14),('makeable',S[mk],6),('any',S,4)):
        for w in(0.,6.,15.):
            if not len(X): continue
            o=np.argsort(X[:,4]+w*X[:,6]); seen=[]; fam={}
            for j in o:
                n=int(X[j,0])
                if n not in seen and len(seen)<k: seen.append(n)
                g=D[n]['g']; f=(g['Q'],g['p'],g['outrunner'],D[n]['stat'])
                if f not in fam and len(fam)<k: fam[f]=n
                if len(seen)>=k and len(fam)>=k: break
            for n in seen+list(fam.values()): best[n]=1
            print(tag,'w',w,line(D,R,X[o[0]]))
    with open(H+'/elite.tmp','w') as f:
        for n in best: f.write(json.dumps(D[n])+'\n')
    os.replace(H+'/elite.tmp',H+'/elite.jsonl'); np.savez_compressed(H+'/systems.npz',S=S,cols=COLS); return D,S,R
if __name__=='__main__': main()
