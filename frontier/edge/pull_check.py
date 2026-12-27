"""Two hand calculations against pull.py."""
import os
h=os.path.abspath(__file__)
s=open(os.path.dirname(h)+'/pull.py').read().split("a=(IQ,TQ")[0].replace('os.path.abspath(__file__)','h')
exec(s); a=(IQ,TQ,i,p,J,R,L,psi,Im)
for k in(2.5e4,5e4):
    B=9.496*math.sqrt(k*J); T=np.interp(Im,IQ,TQ)*.83*i; print('limp',round(B,1),round(run(k,9.496,0.,1e9,0.,.83,48.,True,*a)[0],1),'| instant full brake by hand',round(math.hypot(B,T)-T,1),'stepped with 100x the volts, no delay',round(run(k,9.496,0.,0.,0.,.83,4800.,True,*a)[0],1))
