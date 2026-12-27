import time,sys; from motor import *
G=dict(Q=24,p=11,outrunner=0,Rso=38e-3,Rsi=26e-3,g=.4e-3,hm=2.5e-3,hry=2.2e-3,hsy=2.2e-3,bt=3.6e-3,bo=1.5e-3,ht=.6e-3,ht2=.6e-3,alpha=.86,mag='parallel')
L=.015
k=int(sys.argv[1]); G2=(G,dict(G,Q=12,p=5,bt=6.5e-3,hsy=4e-3,hry=4e-3))[k]
for ha,nl in((.5,2),(.25,2),(.12,2),(.12,3),(.07,3)):
    t0=time.time();c,s=cogging(G2,ha=ha,nlay=nl);print(G2['Q'],ha,nl,'cog pp mNm %.2f'%(c*L*1e3),'%.1fs'%(time.time()-t0),np.round((s-s.mean())*L*1e3,2),'mean %.3f'%(s.mean()*L*1e3),flush=True)
