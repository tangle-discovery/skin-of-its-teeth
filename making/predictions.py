"""Things a builder can check on a bench, each with our number written down before anybody has built one. Reads the result files -> PREDICTIONS.md"""
import json,os,math; import numpy as np; R=os.path.dirname(os.path.abspath(__file__))+'/../'; J=lambda p: json.load(open(R+p))
d,D,M,B,T=J('design.json'),J('analysis/thermal/duty.json'),J('cad/out/masses.json'),J('page/data/breaks.json'),J('tolerances/result.json'); i=d['gear']['ratio']; eff=float(d['gear']['pareto_row']['eff_fwd']); n=D['turns_per_coil']; p=d['motor']['g']['p']
ke=48/math.sqrt(3)/(D['noload_knee_rad_s']*i); V=ke*1000*math.pi/30*math.sqrt(3)/math.sqrt(2); Rll=2*D['R_phase_20C']; Lll=2*D['L_phase_H']*1e3; e=J('validation/saturation/errors_repaired.json'); lo,hi=1.21/1.83,2.39/1.83
def T_at(I,k): return float(np.interp(I*n,[0]+D['Tm_curve']['NI'],[0]+D['Tm_curve']['T']))*k*i*eff
def warm(I,minutes,Rha):
    """winding temperature after direct current I through two leads, machine lying in still air"""
    r=dict(D['R'],ha=Rha); c=np.array(D['C']); g=np.zeros((5,5)); x=np.full(5,22.)
    for a,b,k in((0,1,'ws'),(1,2,'sh'),(1,3,'rs'),(3,2,'rh'),(4,2,'gh')): q=1/r[k]; g[a,a]-=q; g[b,b]-=q; g[a,b]+=q; g[b,a]+=q
    g[2,2]-=1/r['ha']
    for _ in range(int(minutes*60/.05)): x=x+.05*(g@x+np.array([Rll*I*I*(1+.00393*(x[0]-20)),0,22./r['ha'],0,0]))/c
    return x[0]
Ip=D['I_peak_A_at_60']; bl=J('analysis/gear/winner_check.json')['backlash']; h=B['hit'][0]; q=[(f'Weigh it, without the motor drive',f"{M['total_g']:.0f} g",f"{.97*M['total_g']:.0f} to {1.06*M['total_g']:.0f} g",'a kitchen scale','Heavier: potting and leads. We guessed both.'),
('Turn the bare motor at 1,000 rpm with a drill, meter across two leads',f'{V:.1f} V AC',f'{.83*V:.1f} to {1.03*V:.1f} V','a drill and a multimeter','Low: the magnets are weaker than their sheet says, as they were in two car motors we checked, by 12 and 17%. Peak torque falls almost as much.'),
('Resistance between two leads, 20 °C',f'{1e3*Rll:.0f} mΩ',f'{.97*1e3*Rll:.0f} to {1.12*1e3*Rll:.0f} mΩ','a four-wire meter','High: longer coil ends. It runs hotter by the same share.'),
('Inductance between two leads',f'{Lll:.2f} mH',f'{lo*Lll:.2f} to {hi*Lll:.2f} mH','an LCR meter at 1 kHz','High: full torque ends at a lower speed. This is our widest guess; our sum leaves out the coil ends and is corrected by what 21 bought motors showed.'),
('Lock the knee. Direct current into one lead, out of the other two. Turn the rotor to the strongest spot',' / '.join(f'{T_at(I,.87):.0f}' for I in(20,40,Ip))+' N·m',' , '.join(f'{T_at(I,.83):.0f} to {T_at(I,1.):.0f}' for I in(20,40,Ip)),f'a 0.5 m bar and a luggage scale, at 20, 40 and {Ip:.0f} A, a second each','**The test that matters.** Only this checks cobalt-iron, coils on single teeth and a stack this short together. At the low end of the band our headline is just right; at the high end we were too careful by a fifth.'),
('Slack at the knee, motor held',f"{bl['median_arcmin']:.1f} arcmin",f"{bl['statistical_3sigma_arcmin'][0]:.1f} to {bl['statistical_3sigma_arcmin'][1]:.1f}; {bl['worst_case_arcmin'][1]:.1f} at the very worst",'the 0.5 m bar and a dial gauge','More: tooth thickness or the output bearing. If the bearing, the teeth suffer.'),
('Turn the output by hand before the gears go in','1 N·m','0 to 4 N·m','a torque wrench','More than 4: the housing squeezes the output bearing. Stop.'),
('Roughness when the motor is turned slowly without current',f"{T['cogging_uneven_magnets_mNm']['median_pp']:.0f} mN·m",f"one in twenty above {T['cogging_uneven_magnets_mNm']['p95_pp']:.0f}",'a string on the rotor and a small scale','We read bought motors 24 to 76% too low here. Expect worse than this.'),
('Lay it on a bench, 15 A through two leads for 10 minutes',f'{warm(15,10,4.2):.0f} °C in the winding',f'{warm(15,10,3.2):.0f} to {warm(15,10,5.5):.0f} °C','the resistance: copper gains 0.39% per degree','Hotter: air in the slots. The seconds at full torque shrink in step.'),
('Hang the bare motor in its can on a string, tap it, record it with a phone','3.7 to 5.7 kHz','the same','a phone and a free spectrum app','Below 1.7 kHz the motor could excite it: the stator sits loose or the potting has holes.'),
('Hang the finished rotor on a thread, tap its rim in several places, record it','nothing below 2,200 Hz','no note below 2,000 Hz','a phone and a free spectrum app','A note near 1,250 Hz: the hair-thin slits between the magnets are empty. Do not run it; by our sums the ring would touch the stator.'),
('Blue paste on the second sun gear, knee turned by hand against 5 N·m','the mark sits 2 mm off the middle, towards the motor','1.5 to 2.5 mm','gear marking paste and good light','The other way: a planet is in backwards. Take it apart. That the mark is large proves nothing.'),
('Slow squat, hand on the shank','a burr for a few hundredths of a second, somewhere from 130 to 339 Hz with a sturdy leg','3 to 5 N·m of it','a phone taped to the shank','Nothing to feel: our guess for the damping was too low, or the drive already knows its motor.'),
(f"Hit it once, hard, and look at the teeth: which part marks first?",f"{ {'stage2.sun':'second sun gear','stage2.needles':'second planets’ needles'}.get(h['part'],h['part']) }",f"near {h['torque_Nm']:.0f} N·m; {h['pessimistic_Nm']:.0f} on a bad day",'dye and a loupe','Another part: our load sharing is wrong.')]
s=f"""# If you build it: fourteen predictions

Nobody has built this machine. These numbers were written down before anybody did, so they can embarrass us. Each can be checked on a bench with the tool named. The band is what our own misses on bought motors and machines tell us to expect; most of it is judgement.

Design {d['version']}. Written by `making/predictions.py` from the result files.

| check | we say | we would not be surprised by | with | if it comes out otherwise |
|---|---|---|---|---|
"""+'\n'.join('| '+' | '.join(r)+' |' for r in q)+"""

**In what order.** The second and the fifth row decide most: magnets as strong as their sheet, and torque at full current. Do both with the motor alone, before a single gear is cut. They need the stator, the rotor, a drill, a bar and a scale.

**If you have only an hour and a bought motor.** Saw a TQ ILM70x18 through and measure its tooth and its yoke. Our model fits seven of the eight motors we tested it on if that iron is narrower than we guessed. If it is as wide as we guessed, our model is wrong where iron is full, and so is our headline.
"""
open(R+'PREDICTIONS.md','w').write(s); print(s)
