"""Aluminium housing shrunk on a cobalt-iron stator: how much interference is left when hot, what holds the torque, what the shrink does cold.
Thin rings in contact (hand formula). Temperatures from analysis/thermal/duty.json. -> stator_fit.json"""
import json,os,math; H=os.path.dirname(os.path.abspath(__file__))+'/'; R=H+'../../'; J=lambda p: json.load(open(R+p))
D,d=J('analysis/thermal/duty.json'),J('design.json'); g=d['motor']['g']; L=d['motor']['L']
A_AL,A_CF=23.4e-6,10.0e-6      # 1/K. 7075: handbook 23.4-23.6; 49% CoFe: 9.5-10.4 (assumed from memory of maker sheets, to be linked)
E_AL,E_CF,MU=71.7e9,210e9,.12  # Pa; dry friction, low side, assumed
r=g['Rso']; ty=g['hsy']; tw=1.2e-3; dia=2*r; area=2*math.pi*r*L*.95; comp=r*r*(1/(E_CF*ty)+1/(E_AL*tw))   # m of radius per Pa of pressure; teeth and potting left out
TQ=J('analysis/thermal/duty.json')['Tm_curve']['T'][-1]  # N·m at 70 A/mm2, solver, more than the drive will ever ask
def state(fit_um,Th,Ts):
    d_=fit_um*1e-6-dia*(A_AL*(Th-20)-A_CF*(Ts-20)); p=max(d_,0)/2/comp
    return dict(housing_C=Th,stator_C=Ts,interference_um=round(d_*1e6,1),pressure_MPa=round(p/1e6,3),housing_hoop_MPa=round(p*r/tw/1e6,1),yoke_hoop_MPa=round(-p*r/ty/1e6,1),torque_by_friction_Nm=round(MU*p*area*r,1))
C={k:(c['steady_C']['housing'],c['steady_C']['stator']) for k,c in D['cases'].items()}
lim=D['cases']['squat30']['steady_C']; f=(155-25)/(lim['winding']-25); C['winding held at its 155 C limit']=(25+f*(lim['housing']-25),25+f*(lim['stator']-25)); C['cold store']=(-20.,-20.); C['at rest']=(20.,20.); C.pop('squat30')
F={'as it was drawn: no number; a 30 um press assumed here':30,'proposed, loosest':125,'proposed, tightest':155}
out=dict(loss_um_per_100K=round(dia*(A_AL-A_CF)*1e8,1),motor_torque_Nm=TQ,pressure_needed_MPa=TQ/(MU*area*r)/1e6,interference_needed_um=TQ/(MU*area*r)*comp*2e6,fits={n:{k:state(x,*t) for k,t in C.items()} for n,x in F.items()},
 warm_up_K_to_drop_in=round((155+30)*1e-6/(dia*A_AL),0),housing_OD_growth_um_at_rest=round(2*1e6*r*state(155,20.,20.)['housing_hoop_MPa']*1e6/E_AL,0),src='hand formula, computed; expansion and friction assumed')
json.dump(out,open(H+'stator_fit.json','w'),indent=1)
print('lost per 100 K: %.0f um; needed to hold %.1f N·m: %.3f MPa = %.1f um'%(out['loss_um_per_100K'],TQ,out['pressure_needed_MPa'],out['interference_needed_um']))
for n,s in out['fits'].items():
    print(n); [print('   %-34s'%k,v) for k,v in s.items()]
print('heat housing by',out['warm_up_K_to_drop_in'],'K; housing outside grows',out['housing_OD_growth_um_at_rest'],'um')
