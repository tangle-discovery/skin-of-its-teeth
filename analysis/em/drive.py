"""A winding a person can wind, and what a 48 V drive can do with it. Reads design.json and analysis/thermal/duty.json -> analysis/em/drive.json"""
import sys,os,json,math; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../thermal']; from motor import *
def strands(D,Nt):
    """Largest copper fill with round parallel strands of grade-1 enamelled wire: 70% random-wound packing of coated wire in the slot half less liner."""
    g=D['motor']['g'];L=D['motor']['L'];c=coil(g,L);t=.15e-3;d=-1 if g['outrunner'] else 1; h=abs((g['Rso']-g['Rsi']))-g['hsy']-g['ht']-g['ht2']; A=(c['w']-1.5*t)*(h-2*t); o=[]
    for w in(.25,.28,.315,.355,.40,.45,.50,.56,.63,.71): # bare mm
        ins=w+.03+.02*w; n=int(.70*A*1e6/(np.pi/4*ins**2)/Nt)
        if n>=1: o.append(dict(wire_mm=w,over_enamel_mm=round(ins,3),in_hand=n,copper_fill=n*Nt*np.pi/4*w**2*1e-6/c['As'],passes_opening=bool(ins<g['bo']*1e3-.3)))
    return o,A
def prox(D,NI,fe,w):
    """Extra copper loss ratio of round strands in the slot leakage field (B rises linearly up the slot to mu0 NI/w_slot)."""
    g=D['motor']['g'];c=coil(g,1); B=MU0*NI/(2*c['w']); om=2*np.pi*fe; rho=RHO_CU20*1.24
    ps=(om*w)**2*(B**2/3)/(32*rho)*2/2   # W/m3 for transverse peak field, mean of B^2 over depth = B^2/3 (peak^2/2 included)
    J=NI/math.sqrt(2)/(c['As']*D['motor'].get('fill',.5)); return ps/(J**2*rho)
def envelope(D,U,V=48.,Imax=None):
    """Torque at the knee against knee speed: voltage circle with field weakening, current limit. psi, Ls, Rs per phase for the chosen turns."""
    i=D['gear']['ratio'];p=D['motor']['g']['p'];eff=float(D['gear'].get('pareto_row',{}).get('eff_fwd',.95));Rs=U['R_phase_20C']*(1+ACU*80);Ls=U['L_phase_H'];ps=U['Kt_peak']/1.5/p;Vm=V/math.sqrt(3)*.95;Imax=Imax or U['I_peak_A_at_60']; C=U['Tm_curve'];N=U['turns_per_coil']; o=[]
    Tn=lambda iq: float(np.interp(iq*N,[0]+C['NI'],[0]+C['T']))*U['knockdown']*i*eff
    for w in np.arange(0,20.01,.5):
        we=w*i*p; best=[0,0]
        for k,idd in ((0,np.array([0.])),(1,np.linspace(0,-Imax,41))):
            for d in idd:
                for q in np.linspace(math.sqrt(max(Imax**2-d*d,0)),0,60):
                    if (Rs*d-we*Ls*q)**2+(Rs*q+we*(ps+Ls*d))**2<=Vm**2: best[k]=max(best[k],Tn(q)); break
        o.append((float(w),best[0],best[1]))
    return o
if __name__=='__main__':
    D=json.load(open(os.environ.get('KNEE_DESIGN') or H+'/../../design.json'));U=json.load(open((os.environ.get('KNEE_OUT') or H+'/../thermal')+'/duty.json'));Nt=U['turns_per_coil'];assert U['design']==D['version'],'duty.json is for another design: run analysis/thermal/duty.py first';S,A=strands(D,Nt);[print(x) for x in S]
    g=D['motor']['g'];NI=U['I_peak_A_at_60']*Nt; b=max((x for x in S if x['passes_opening']),key=lambda x:x['copper_fill']); i=D['gear']['ratio']; pr={str(w):prox(D,NI,w*i*g['p']/2/np.pi,b['wire_mm']*1e-3) for w in(3.,7.,14.)}
    E=envelope(D,U); full=E[0][2]; res=dict(turns=Nt,wire=b,options=S,ac_over_dc_at_knee_rad_s=pr,envelope=E,speed_at_full_torque=max(w for w,a,_ in E if a>=.98*full),speed_at_full_torque_fw=max(w for w,_,a in E if a>=.98*full)); json.dump(res,open((os.environ.get('KNEE_OUT') or H)+'/drive.json','w'),indent=1,default=float)
    print(b,pr,'full torque to',res['speed_at_full_torque'],res['speed_at_full_torque_fw'],'rad/s');print([(a,round(b),round(c)) for a,b,c in E[::4]])
