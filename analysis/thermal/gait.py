"""Knee duty: measured human walking (Nuckols et al., CC0, validation/gait_knee.csv) scaled to the robot, plus a computed squat.
Assumed: robot mass 60 kg on the human torque-per-kg curve, level walking 1.25 m/s; settled by motion data from the real robot."""
import csv,os; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); M=float(os.environ.get('KNEE_ROBOT_KG') or 60.); GR=9.81
def _tab(gait='walk',grade='level'):
    R=[r for r in csv.DictReader(open(H+'/../../validation/gait_knee.csv')) if r['gait']==gait and r['grade']==grade]
    f=lambda k: np.array([float(r[k]) for r in R]); return f('phase_pct_from_heel_strike')/100,f('knee_flexion_deg'),f('knee_extension_moment_Nm_per_kg'),float(R[0]['speed_m_s'])
def walk(n=200,grade='level',gait='walk',T=None):
    ph,a,m,v=_tab(gait,grade); T=T or (1.10 if gait=='walk' else .74)     # stride s
    t=np.arange(n)/n; per=lambda y: np.interp(t,ph,np.where(ph==1,y[0],y))
    ang=np.radians(per(a)); tq=per(m)*M
    F=np.fft.rfft(ang); k=np.arange(len(F)); F[k>12]=0; ang=np.fft.irfft(F,n); w=np.fft.irfft(F*2j*np.pi*k/T,n); ac=np.fft.irfft(-F*(2*np.pi*k/T)**2,n)
    return dict(name=f'{gait}_{grade}',T=T,t=t*T,ang=ang,w=w,acc=ac,tq=tq,src='measured human data x 60 kg (published dataset, scale assumed)')
def squat(n=200,T=3.0,depth=100.,mass=M,load=0.):
    """Two-leg squat. Torque = half the weight above the knee x thigh lever, with the shank inclined so the centre of mass stays over mid-foot.
    thigh .42 m; mass above knees 0.88 M; the centre of mass sits 45% of the way from knee to hip horizontally (assumed)."""
    t=np.arange(n)/n; c=(1-np.cos(2*np.pi*t))/2; a0=np.radians(8); d=np.radians(depth)-a0; ang=a0+d*c; w0=2*np.pi/T
    w=d/2*w0*np.sin(2*np.pi*t); ac=d/2*w0**2*np.cos(2*np.pi*t); th=.6*ang                       # 60% of flexion is thigh tilt
    lev=.42*np.sin(th)*.55; az=-(.42*(np.cos(th)*(.6*w)**2+np.sin(th)*.6*ac)+.42*(np.cos(.4*ang)*(.4*w)**2+np.sin(.4*ang)*.4*ac))  # vertical acceleration of hip
    tq=.5*(.88*mass+load)*(GR+az)*lev
    return dict(name='squat',T=T,t=t*T,ang=ang,w=w,acc=ac,tq=tq,src='computed, planar statics + inertia')
if __name__=='__main__':
    for g in (walk(),walk(grade='up15'),walk(gait='run'),squat(),squat(load=30.)):
        r=lambda x: float(np.sqrt((x**2).mean())); c=float((abs(g['tq'])**3).mean()**(1/3)); print(g['name'],'peak T %.0f rms %.1f cube %.1f | w max %.1f rms %.2f | P max %.0f W mean |P| %.0f'%(g['tq'].max(),r(g['tq']),c,abs(g['w']).max(),r(g['w']),abs(g['tq']*g['w']).max(),abs(g['tq']*g['w']).mean()))
