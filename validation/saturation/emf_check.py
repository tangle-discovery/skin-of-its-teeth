"""No-load check, before any torque: measured back-EMF against the model with the printed magnet strength, and the strength that would match it.
Measured: Prius 539.8 V rms line to line at 5998 rpm (ORNL/TM-2006/423 table 3.4) = 51.96 V per phase per 1000 rpm; Camry 400.9 V per phase at 13602 rpm, digitised
from fig. 3.8 of ORNL/TM-2007/190 (+-1%) = 29.47."""
import sys,json; from run_ipm import *
car=sys.argv[1]; o={}
for k,kw in (('ours',{}),('kf98',dict(kf=.98)),('M19',dict(stat='M19')),('Br-15%',dict(Br=CARS[car]['Br20']*.85))):
    m=IPM(car,**kw); v,f,l=m.emf(12); o[k]=dict(Br=m.Br,V_per_krpm=v,fundamental=f,peak_linkage=l,ratio=v/EMF[car]); print(car,k,o[k],flush=True)
a,b=o['ours'],o['Br-15%']; o['Br_matching_emf']=b['Br']+(EMF[car]-b['V_per_krpm'])*(a['Br']-b['Br'])/(a['V_per_krpm']-b['V_per_krpm'])
print(car,'Br matching',o['Br_matching_emf']); json.dump(o,open(H+f'/emf_{car}.json','w'),indent=1)
