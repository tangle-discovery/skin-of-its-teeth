"""Load it until something gives. Two ways: the motor holds a torque and the winding heats; or the ground hits and the first solid part gives.
Reads design.json, analysis/thermal/duty.json, analysis/gear/first_to_give.json (list of limits, honest load factor), analysis/em/overcurrent.json -> page/data/breaks.json"""
import json,os,math; import numpy as np
R=os.path.dirname(os.path.abspath(__file__))+'/../'; O=os.environ.get('KNEE_OUT'); J=lambda p: json.load(open(R+p)); d=json.load(open(os.environ.get('KNEE_DESIGN') or R+'design.json')); D=json.load(open((O or R+'analysis/thermal')+'/duty.json')); assert D['design']==d['version'],'run duty.py first'
G=json.load(open(os.environ.get('KNEE_GIVE') or R+'analysis/gear/first_to_give.json')); M=J('analysis/em/overcurrent.json')['rows']
KDW,ACU=.83,.00393; i=d['gear']['ratio']; eff=float(d['gear']['pareto_row']['eff_fwd']); C=D['Tm_curve']; r=D['R']; c=np.array(D['C']); Rk=D['R_phase_20C']*1.5/D['turns_per_coil']**2
def NI(T,k=KDW): return float(np.interp(T/i/eff,[0]+[x*k for x in C['T']],[0]+C['NI']))
def seconds(T,x,lim=155.,cap=3600.,dt=.02):
    """winding from the settled temperatures x to its limit while holding T at the knee, same five-node network as duty.py; None = never within an hour"""
    x=np.array(x,float); n=NI(T); t=0
    g=np.zeros((5,5))
    for a,b,k in((0,1,'ws'),(1,2,'sh'),(1,3,'rs'),(3,2,'rh'),(4,2,'gh')): q=1/r[k]; g[a,a]-=q; g[b,b]-=q; g[a,b]+=q; g[b,a]+=q
    g[2,2]-=1/r['ha']
    while x[0]<lim and t<cap:
        h=dt if t<60 else .1; x=x+h*(g@x+np.array([Rk*n*n*(1+ACU*(x[0]-20)),0,25./r['ha'],0,0]))/c; t+=h
    return round(t,1) if x[0]>=lim else None
W={k:list(D['cases'][k]['steady_C'].values()) for k in('walk','squat','run')}
hit=[dict(torque_Nm=q['honest_Nm'],pessimistic_Nm=q.get('pessimistic_Nm'),part=q['part_id'],what=q['what'],sentence=q['sentence'],src=q['src']) for q in G['limits']]
hit.sort(key=lambda q:q['torque_Nm']); top=M[-1]
o=dict(design=d['version'],src=dict(tag='computed',**{'from':'analysis/breaks.py'}),
 hold=dict(limit_C=155,part='coil',torque_factor=KDW,motor_max_Nm=round(D['peak_output_worst']),what='the winding reaches its limit',sentence='We stop at 155 °C. The enamel is of the 180 °C class, but every ten degrees more cost it about half its life.',src='analysis/thermal/duty.py, five-node heat network; thigh mount 1.5 K/W assumed',
  check=[dict(torque_Nm=T,start=s,seconds=seconds(T,W[s])) for T,s in((140,'walk'),(140,'squat'),(140,'run'),(100,'walk'),(60,'walk'))]),
 hit=hit,
 last=dict(part='magN',torque_Nm=None,what='magnets',sentence=f"The magnets go last. At {top['current_over_peak']:.0f} times the peak current, hot, {100*(1-top['share_past_knee']):.1f}% of them are unharmed; the copper would have burned long before.",src='analysis/em/overcurrent.json'))
json.dump(o,open((O or R+'page/data')+'/breaks.json','w'),indent=1,ensure_ascii=False); print(json.dumps(o['hold']['check'])); [print(h['torque_Nm'],h['part'],h['what']) for h in hit]; print(o['last']['sentence'])
