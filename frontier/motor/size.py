"""Esson against Kapp, 1890: how fast does torque grow with size at the same temperature?
Our motor is redrawn at 0.6 to 2.4 times size, length with it. The copper loss leaving each square millimetre of winding surface is held at today's value (Esson's rule, no fins or fan).
A: everything scales, gap and insulation too (Esson's assumption). B: the air gap (0.35 mm), slot liner (0.2 mm) and wire enamel stay the same thickness (Kapp's point).
Speed is not in it: torque exponent = output exponent at constant revolutions; subtract 1 when the surface speed is held. -> size.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/em',R0+'/analysis/search']
from motor import *; from swarm import BR20
D=json.load(open(R0+'/design.json')); m=D['motor']; g0=m['g']; L0=m['L']; LIN=.2e-3; EN=.0195e-3; W0=.45e-3; TOUCH=.75
def solve(k,mode,Jref):
    g={a:(v*k if a in('g','hm','Rsi','hry','bt','hsy','Rso','bo','ht','ht2') else v) for a,v in g0.items()}; L=L0*k
    if mode=='B' : d=g['g']-g0['g']; g['g']=g0['g']; g['hm']=g['hm']+d*0; g['Rsi']-=0
    c=coil(g,L); h=g['Rso']-g['Rsi']-g['hsy']-g['ht']-g['ht2']; lin=LIN*(k if mode=='A' else 1); As=c['As']-lin*(h+c['w']); w=W0*k; en=EN*(k if mode=='A' else 1); ff=(w/(w+2*en))**2*(m['fill']/(1-LIN*(1))) if 0 else None
    # copper = area inside the liner x round-wire packing x enamel factor; packing fixed so that k=1 gives the design's fill of the whole slot
    pack0=m['fill']*coil(g0,L0)['As']/((coil(g0,L0)['As']-LIN*((g0['Rso']-g0['Rsi']-g0['hsy']-g0['ht']-g0['ht2'])+coil(g0,L0)['w']))*(W0/(W0+2*EN))**2); Acu=As*pack0*(w/(w+2*en))**2; fill=Acu/c['As']
    S=2*g['Q']*(h+c['w'])*L                                      # slot surface that passes the heat
    P=lambda NI: copper_loss(g,L,NI,fill,120.)/S; NI=math.sqrt(Jref/P(1.)); M=Machine(g,h=1.2,ha=.6,nlay=1,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80))
    T=M.torque(NI,npos=3)[0]*L; ma=masses(g,L,fill,m['stat'],m['rot'])['total']; return dict(k=k,torque=float(T),fill=fill,J=J_rms(g,NI,fill)/1e6,mass=ma,Nm_per_kg=T/ma,surface_W_m2=P(NI))
def flux(Tseek_J): 
    c=coil(g0,L0); h=g0['Rso']-g0['Rsi']-g0['hsy']-g0['ht']-g0['ht2']; return copper_loss(g0,L0,Tseek_J*1e6*c['As']*m['fill']*math.sqrt(2),m['fill'],120.)/(2*g0['Q']*(h+c['w'])*L0)
out={}
for nm,J in (('steady load, 12 A/mm2 at our size',12.),('peak load, 60 A/mm2 at our size',60.)):
    for mode in 'AB':
        r=[solve(k,mode,flux(J)) for k in (.6,1.,1.5,2.4)]; e=[math.log(b['torque']/a['torque'])/math.log(b['k']/a['k']) for a,b in zip(r,r[1:])]; em=math.log(r[-1]['torque']/r[0]['torque'])/math.log(4)
        out[f'{nm}; '+('A all scales' if mode=='A' else 'B gap and insulation fixed')]=dict(torque_exponent_0p6_to_2p4=em,step_exponents=e,mass_exponent=math.log(r[-1]['mass']/r[0]['mass'])/math.log(4),rows=r); print(nm,mode,round(em,2),[round(x,2) for x in e],flush=True)
json.dump(out,open(H+'/size.json','w'),indent=1)
