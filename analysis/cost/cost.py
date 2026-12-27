"""Cost of one actuator at 1, 100 and 10,000 off. Every price is an ASSUMED shop estimate (method: material x scrap + machine minutes x rate + setup/quantity,
or a bought-part price by quantity). No supplier has quoted. Error band: about -30/+60% on the total. -> analysis/cost/cost.json"""
import json,os; H=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(H+'/../../design.json')); g=D['motor']['g']; M=json.load(open(H+'/../../cad/out/masses.json'))
RATE=dict(one=95.,hundred=80.,tenk=55.)   # $/h, 5-axis or turn-mill, by volume
# part: (material $/part at one / 100 / 10k, minutes at one/100/10k, setup+tooling $ per batch at one/100/10k)
nm=2*g['p']*2; q=g['Q']; P={
 'Lamination stack, 0.2 mm cobalt-iron, bonded, segmented':((160,70,38),(120,25,3),(350,1800,45000)),
 'Winding, 36 coils, 5 x 0.45 mm wire':((12,6,3),(240,70,9),(0,900,60000)),
 f'Magnets, {nm} blocks N52SH':((nm*6.5,nm*2.1,nm*.62),(90,30,5),(150,900,20000)),
 'Rotor ring and hub':((40,18,9),(150,28,7),(120,600,15000)),
 'Sun gears and carrier 1, ground':((25,12,5),(330,75,14),(900,3500,60000)),
 'Planet gears, 8, ground':((18,10,4),(400,90,16),(700,3000,60000)),
 'Ring gears, 2, nitrided':((40,20,8),(420,85,13),(900,3500,80000)),
 'Housing, bulkhead, cover, lock ring':((45,22,9),(420,85,15),(500,2500,50000)),
 'Carrier 2 and output flange':((22,11,5),(240,45,9),(250,1200,25000)),
 'Heat treatment, coating, balance':((180,35,8),(0,0,0),(0,300,0)),
 'Potting and assembly':((12,6,4),(420,110,28),(400,2500,90000))}
B={'Output bearing, crossed roller 60 x 76 x 8':(260,150,62),'Rotor and carrier bearings, 3':(75,36,12),'Needles, pins, washers':(48,20,6),'Encoder board, two sensors, magnets':(140,48,17),'Strain gauges and amplifier':(65,30,11),'Screws, wire, connector, grease, glue':(40,18,6)}
o={};N=(1,100,10000)
for j,(n,k) in enumerate(zip(N,RATE)):
    r={a:m[j]+t[j]/60*RATE[k]+s[j]/n for a,(m,t,s) in P.items()}; r.update({a:float(b[j]) for a,b in B.items()}); test={1:180,100:45,10000:9}[n]; r['Test and rework']=test; o[n]=dict(total=sum(r.values()),items=r)
json.dump(dict(basis='assumed',band='-30/+60 %',note=__doc__,quantities=o),open(H+'/cost.json','w'),indent=1)
for n in N: print(n,'off: $%.0f'%o[n]['total'],sorted(((round(v),a) for a,v in o[n]['items'].items()),reverse=True)[:3])
