import time,sys; from em2d import *
G=dict(Q=24,p=11,outrunner=0,Rso=38e-3,Rsi=26e-3,g=.4e-3,hm=2.5e-3,hry=2.2e-3,hsy=2.2e-3,bt=3.6e-3,bo=1.5e-3,ht=.6e-3,ht2=.6e-3,alpha=.86,mag='parallel')
for q,p,o,mg in [(24,11,0,'parallel'),(36,21,0,'radial'),(12,5,0,'parallel'),(24,11,0,'halbach'),(24,11,1,'parallel'),(24,11,1,'halbach')]:
    H=dict(G,Q=q,p=p,outrunner=o,mag=mg)
    if q==12: H.update(bt=6.5e-3,hsy=4e-3,hry=4e-3)
    if q==36: H.update(bt=2.6e-3,hsy=1.8e-3)
    if o: H.update(Rso=22e-3,Rsi=33e-3)
    for h in (1,.5):
        t0=time.time(); m=Machine(H,h=h); t1=time.time(); l=m.find_d(); t2=time.time()
        a=m.torque(300)[0]; it=m.it; b,s=m.torque(1500); t3=time.time()
        print(q,p,o,mg,'h',h,'nn',m.nn,'kw %.3f'%m.kw,'lam0 %.4f'%l,'T300 %.1f'%a,'1.5p*lam*I %.1f'%(1.5*p*l*300),'T1500 %.1f'%b,'rip %.3f'%((s.max()-s.min())/b),'it',it,m.it,'conv %.0e'%m.conv,'s %.2f %.2f %.2f'%(t1-t0,t2-t1,t3-t2),flush=True)
