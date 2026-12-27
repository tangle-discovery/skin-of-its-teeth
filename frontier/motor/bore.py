"""What a smooth-ground bore costs. Grinding smears metal over the edges of the 0.2 mm sheets and joins them into a skin; the housing joins them again at the back.
Hand formulas on our geometry, field from em2d. Skin thickness is a guess, so three are shown. -> bore.json"""
import os,sys,json,math; os.environ['OMP_NUM_THREADS']='1'
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); R0=H+'/../..'; sys.path[:0]=[R0+'/analysis/em',R0+'/analysis/search']
from motor import *; from swarm import BR20
D=json.load(open(R0+'/design.json')); du=json.load(open(R0+'/analysis/thermal/duty.json')); m=D['motor']; g=m['g']; L=m['L']; i=D['gear']['ratio']; rho=42e-8
M=Machine(g,h=1.2,ha=.5,nlay=1,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80)); M.find_d(); n=12; per=2*M.Nb//M.npo; NI=du['Tm_curve']['NI'][2]
r=np.hypot(M.cx,M.cy); th=np.arctan2(M.cy,M.cx)%(2*np.pi/g['Q']); face=(M.mat==1)&(r<g['Rsi']+g['ht']); k=np.floor((np.arctan2(M.cy,M.cx)%(2*np.pi))/(2*np.pi/g['Q'])).astype(int)
yo=(M.mat==1)&(r>g['Rso']-g['hsy']); mid=th<.2*np.pi/g['Q']; BF=[];BY=[]
for j in range(n):
    s=M.solve(int(round(j*per/2/n)),M.currents(int(round(j*per/2/n)),NI)); br=(s['Bx']*M.cx+s['By']*M.cy)/r; bt=(-s['Bx']*M.cy+s['By']*M.cx)/r; av=lambda b,q:(b[q]*M.D[q]).sum()/M.D[q].sum()
    BF.append([av(br,face&(k==t)) for t in range(3)]); BY.append([av(bt,yo&mid&(k==t)) for t in range(3)])
amp=lambda B:float(np.mean((np.array(B).max(0)-np.array(B).min(0))/2)); Bf,By=amp(np.concatenate([BF,-np.array(BF)])),amp(np.concatenate([BY,-np.array(BY)])); b=2*math.pi*g['Rsi']/g['Q']-g['bo']; rows=[]
for wk,nm in ((3.,'walking speed 3 rad/s'),(8.,'running speed 8 rad/s'),(13.7,'top speed')):
    w=wk*i*g['p']; fe=w/2/math.pi; core=du['pfe_1kHz'][0]*(fe/1000)**1.6
    for t in (5e-6,20e-6,50e-6):
        skin=t/rho*w*w*Bf**2*b*b/24*b*L*g['Q']                                              # eddies inside the skin of each tooth face
        R=rho*L/(t*b); loop=(w*By*g['hsy']*L)**2/2/R*g['Q']                                # current down the bore skin and back along the housing, round the back-iron flux; housing side taken as perfect: upper bound
        rows.append(dict(speed=nm,skin_um=t*1e6,Hz=round(fe),skin_loss_W=round(skin,2),loop_loss_W=round(loop,2),our_iron_loss_W=round(core,2)))
o=dict(design=D['version'],B_tooth_face_T=Bf,B_back_iron_T=By,tooth_face_mm=b*1e3,rows=rows); json.dump(o,open(H+'/bore.json','w'),indent=1); print(json.dumps(o))
