"""Best machine of each kind when the rotor may slip on its shaft at a set torque. What stays on the gear side (sun, or crank and its inertia) still hits: the teeth must survive what both do together.
Two masses against one spring, no damping: they wind it up as one until the ring slips, at T1 = cap x total / rotor; then the ring pushes with its cap and the crank's own speed adds to it. -> slip_machine.json
slip_machine.py check   compares that formula with stepping through time"""
import sys,math; from result import *; import glob; from cycloid_machine import table,rows,planets,K
C['Tout']=140./.83; J0=.0236; o=[]
def blow(Jt,Jg,cap):
    """peak torque at the output, N·m; B is the blow without a ring"""
    B=290*np.sqrt(Jt/J0); T1=cap*Jt/(Jt-Jg); return np.where(B<=T1,B,cap+np.sqrt((T1-cap)**2+Jg/Jt*np.maximum(B*B-T1*T1,0)))
def step(Jt,Jg,cap,k=2.5e4):
    w=290/math.sqrt(k*J0); Jr=Jt-Jg; x=0.; vg=vr=w; dt=2e-7; top=0.; slip=False
    for _ in range(400000):
        T=k*x; top=max(top,T); a=-T/Jt
        if not slip and Jr*-a>cap: slip=True
        if slip: vr-=cap/Jr*dt; vg+=(cap-T)/Jg*dt
        else: vg+=a*dt; vr=vg
        x+=vg*dt
        if vg<0: break
    return top
if 'check' in sys.argv:
    for q in((.0236,.0006,240.),(.075,.0156,240.),(.119,.0155,240.),(.0236,.0006,200.)): print(q,'formula %.0f'%blow(*q),'stepped %.0f N·m'%step(*q))
    sys.exit()
T={'planets':[(145*float(os.path.basename(d)[6:]),planets(os.path.basename(d))) for d in glob.glob(H0+'/shock_*') if os.path.exists(d+'/pareto.csv')],'cycloid':[]}
for f in glob.glob(H0+'/cycloid_s_*.json'):
    R=table(f)
    if R: T['cycloid'].append((float(f.split('_')[-1][:-5]),(R,np.array([[float(r[k]) for k in K]+[0.,6.] for r in R]))))
M={k:[(sh,g,rows(*g)[0]) for sh,g in v] for k,v in T.items()}
for hollow in(1.,.5):
    for cap in(None,240.,200.):
        for kind in('planets','cycloid'):
            b=None
            for sh,(R,a),X in M[kind]:
                gi=a[X[:,1].astype(int),5]*1e-9*(hollow if kind=='cycloid' else 1)*a[X[:,1].astype(int),0]**2; need=290*np.sqrt(X[:,9]/J0) if cap is None else blow(X[:,9],gi,cap); Y=X[need<=sh+1]
                if len(Y):
                    j=int(np.argmin(Y[:,4])); x=Y[j]; hit=float(need[need<=sh+1][j])
                    if b is None or x[4]<b['mass_g']: q=a[int(x[1])]; b=dict(kind=kind,cap_Nm=cap,crank_inertia_x=hollow,mass_g=round(float(x[4])),ratio=float(q[0]),blow_Nm=round(hit),gears_sized_for_Nm=sh,felt_inertia=round(float(x[9]),3),gear_side_inertia=round(float(q[5]*1e-9*(hollow if kind=='cycloid' else 1)*q[0]**2),4))
            if not (kind=='planets' and hollow<1): o.append(b); print(b)
json.dump(o,open(H0+'/slip_machine.json','w'),indent=1)
