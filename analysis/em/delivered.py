"""What the motor can deliver beside what the knee is asked for, moment by moment: fresh and cool, then hot on a low battery.
Voltage circle with field weakening and a current limit. Inductance corrected by what our blind test on 20 bought motors missed.
Reads design.json, analysis/thermal/duty.json, validation/errors.json, page/data/gait.json -> analysis/em/delivered.json, page/data/delivered.json"""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R=H+'/../../'; sys.path[:0]=[H,R+'analysis/thermal']; import gait
J=lambda p: json.load(open(R+p)); D=json.load(open(os.environ.get('KNEE_DESIGN') or R+'design.json')); OUT=os.environ.get('KNEE_OUT'); U=json.load(open((OUT or R+'analysis/thermal')+'/duty.json')); assert U['design']==D['version'],'run duty.py first'
ACU=.00393; i=D['gear']['ratio'];p=D['motor']['g']['p'];eff=float(D['gear'].get('pareto_row',{}).get('eff_fwd',.95)); N=U['turns_per_coil']; IM=U['I_peak_A_at_60']; C=U['Tm_curve']
F=sorted(1/(1+r['LK']['error_pct']/100) for r in J('validation/errors.json') if r['LK']['error_pct'] is not None); Lmed,Lmax,Lmin=float(np.median(F)),F[-1],F[0]
CASES=dict(fresh=dict(name='Cool, 48 V',V=48.,Tcu=80.,Tmag=80.,kd=.87,Lx=Lmed),
 low=dict(name='Hot, low battery',V=39.,Tcu=155.,Tmag=100.,kd=.87,Lx=Lmed),              # 39 V: 13 lithium cells at 3.0 V (assumed)
 worst=dict(name='Hot, low battery, every error against us',V=39.,Tcu=155.,Tmag=100.,kd=.83,Lx=Lmax),
 old=dict(name='As we first published it: 48 V, inductance uncorrected',V=48.,Tcu=100.,Tmag=80.,kd=.87,Lx=1.))
g=np.linspace(-1,0,61); q=np.linspace(0,1,141); ID,IQ=np.meshgrid(g*IM,q*IM); OK=ID**2+IQ**2<=IM**2*1.0001; AT=np.interp(IQ*N,[0]+C['NI'],[0]+C['T'])
def avail(c,w,brake=False):
    """largest torque at the knee at speed w (rad/s, positive), driving or braking, N·m"""
    br=1-.0012*(c['Tmag']-80); Rs=U['R_phase_20C']*(1+ACU*(c['Tcu']-20)); Ls=U['L_phase_2D_H']*c['Lx']; ps=U['Kt_peak']/1.5/p*br; we=w*i*p; s=-1 if brake else 1
    v2=(Rs*ID-we*Ls*s*IQ)**2+(Rs*s*IQ+we*(ps+Ls*ID))**2; T=np.where(OK&(v2<=(c['V']/math.sqrt(3)*.95)**2),AT,-1).max()
    return max(0.,float(T))*c['kd']*br*i*(1/eff if brake else eff)
def full_to(c):
    """speed at which the torque has fallen to 99% of what it gives standing, rad/s"""
    lo,hi=0.,20.; T0=avail(c,0.)
    for _ in range(14): m=(lo+hi)/2; lo,hi=(m,hi) if avail(c,m)>=.99*T0 else (lo,m)
    return round(lo,1)
W=np.arange(0,18.01,.5); res=dict(design=D['version'],L_factor=dict(median=Lmed,min=Lmin,max=Lmax,n=len(F)),I_limit_A=IM,cases={})
for k,c in CASES.items():
    e=[avail(c,w) for w in W]; b=[avail(c,w,True) for w in W]; res['cases'][k]=dict(c,speed=W.tolist(),drive_Nm=np.round(e,1).tolist(),brake_Nm=np.round(b,1).tolist(),full_torque_to=full_to(c),noload=float(max([w for w,x in zip(W,e) if x>1] or [0])))
cyc=dict(walk=gait.walk(),up=gait.walk(grade='up15'),squat=gait.squat(),run=gait.walk(gait='run'),squat30=gait.squat(load=30.)); pg=dict(src=dict(tag='computed',**{'from':'analysis/em/delivered.py; battery low = 13 cells at 3.0 V, assumed'}),speed=W.tolist(),cases={k:dict(name=v['name'],V=v['V'],drive_Nm=v['drive_Nm'],brake_Nm=v['brake_Nm'],full_torque_to=v['full_torque_to']) for k,v in res['cases'].items() if k!='old'},cycles={})
for n,c in cyc.items():
    row={}
    for k in('fresh','low','worst'):
        s=np.sign(c['tq'])*np.sign(c['w']); A=np.array([avail(CASES[k],abs(w),x<0) for w,x in zip(c['w'][::2],s[::2])]); a=np.abs(c['tq'][::2]); m=np.where(a>2,A/np.maximum(a,1e-9),99.); j=int(m.argmin()); row[k]=dict(available_Nm=np.round(A,1).tolist(),least_ratio=round(float(m[j]),2),at_s=round(float(c['t'][::2][j]),3),asked_Nm=round(float(a[j]),1),given_Nm=round(float(A[j]),1),speed_rad_s=round(float(abs(c['w'][::2][j])),2))
    res.setdefault('cycles',{})[n]={k:{a:b for a,b in v.items() if a!='available_Nm'} for k,v in row.items()}
    if n not in('walk','squat','run'): continue
    g_=pg['cycles'][n]={k:v['available_Nm'] for k,v in row.items() if k!='worst'}; g_['least']=res['cycles'][n]
    for k in('fresh','low'):   # both ways at every instant: extending the knee (up), bending it (down)
        for d_,s in(('_up',1),('_down',-1)): g_[k+d_]=[round(avail(CASES[k],abs(w),s*w<0),1) for w in c['w'][::2]]
json.dump(res,open((OUT or H)+'/delivered.json','w'),indent=1); json.dump(pg,open((OUT or R+'page/data')+'/delivered.json','w'),separators=(',',':'))
if __name__=='__main__':
    print('inductance: truth/ours median %.2f, range %.2f to %.2f, %d motors'%(Lmed,Lmin,Lmax,len(F)))
    for k,c in res['cases'].items(): print(k.ljust(6),'standing %.0f N·m, full torque to %.1f rad/s, runs out at %.1f |'%(c['drive_Nm'][0],c['full_torque_to'],c['noload']),' '.join('%d:%.0f'%(w,x) for w,x in zip(c['speed'],c['drive_Nm']) if w%2==0))
    for n,r in res['cycles'].items(): print(n.ljust(8),{k:(v['least_ratio'],'asked',v['asked_Nm'],'given',v['given_Nm'],'at',v['speed_rad_s'],'rad/s') for k,v in r.items()})
