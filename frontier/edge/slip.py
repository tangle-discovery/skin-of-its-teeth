"""A ring that lets the rotor slip on its own shaft: what it must hold, where it must let go, what it saves, and what a leg pays for swinging a rotor it feels more. -> slip.json"""
import sys,os,json,math; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../analysis/thermal']; import numpy as np, gait
cl={r['cap_Nm']:r for r in json.load(open(H+'/clutch.json'))}; J0=.0236
def total(g,J):
    t,w,q=np.array(g['t']),np.array(g['w']),np.array(g['tq']); T=g['T']; a=np.gradient(np.concatenate([w[-3:],w,w[:3]]),T/len(t))[3:-3]; x=q+J*a; return dict(asked_rms=float(np.sqrt((q**2).mean())),with_rotor_rms=float(np.sqrt((x**2).mean())),asked_peak=float(abs(q).max()),with_rotor_peak=float(abs(x).max()),rotor_peak=float(J*abs(a).max()))
G=dict(walk=gait.walk(),squat=gait.squat(),run=gait.walk(gait='run')); O=dict(gaits={})
for J,n in((J0,'planets, 22.7 to 1'),(.05,'0.05'),(.091,'cycloid, 56 to 1'),(.119,'cycloid, 62 to 1')):
    O['gaits'][n]={k:{a:round(b,1) for a,b in total(g,J).items()} for k,g in G.items()}; print(n,J,O['gaits'][n])
wm=float(np.abs(np.array(G['run']['w'])).max()); print('fastest knee in running',wm)
for name,i,eff,J,cap in(('planets',22.67,.966,J0,240.),('cycloid',56.,.715,.091,200.),('cycloid',62.,.707,.119,240.)):
    hold=140/.83/(i*eff); go=cap/(i*eff); E=.5*J*wm**2; r=dict(name=name,ratio=i,must_hold_Nm=hold,must_slip_by_Nm=go,window=go/hold,energy_J=E,slip_deg_rotor=math.degrees(E/cap)*i); O.setdefault('ring',[]).append(r); print({k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
json.dump(O,open(H+'/slip.json','w'),indent=1)
