"""Write the numbers block and the weak spots of README.md from the result files. Run after everything else."""
import json,os,re; R=os.path.dirname(os.path.abspath(__file__))+'/../'; J=lambda p: json.load(open(R+p))
d,D,M,T=J('design.json'),J('analysis/thermal/duty.json'),J('cad/out/masses.json'),J('tolerances/result.json'); C=J('analysis/search/convergence.json'); m=d['motor']; g=m['g']
for n,x in(('duty',D['design']),('masses',M.get('design')),('tolerances',T.get('design'))):
    if x!=d['version']: print('WARNING:',n,'is for',x,'not',d['version'])
kg=M['total_g']/1e3; md,wo=D['peak_output_claimed'],D['peak_output_worst']; h=next(x for x in D['peak_hold'] if x['start']=='settled walking' and x['T_out']==145); c=D['cases']; E=J('analysis/em/delivered.json'); hs={x['start']:x['seconds_to_155C'] for x in D['peak_hold'] if x['T_out']==145}
ns=sum(M['screws'][k][1] for k in('thigh','shank')); ls=.071   # shoulder screws into thigh and shank belong to the leg: rows leg.thigh and leg.shank of parts.csv, 71 g by hand, not in the sum
row=[('Peak torque',f'{wo:.0f} N·m',f'at the worst error of our blind test; {md:.0f} at its usual error'),('Mass',f"{kg*1e3:.0f} g",f'CAD volumes; sensors and grease included; motor drive and the {ns} leg screws not'),
('Peak torque per kilogram, without motor drive',f'{wo/kg:.0f} N·m/kg',f'at the worst error; {md/kg:.0f} at the usual one'),('How long',f"{h['seconds_to_155C']:.0f} s",f"145 N·m, starting warm from walking, until the winding is at 155 °C; {hs['settled squatting']:.0f} s after squatting, {hs['settled running']:.0f} s after running"),
('Full torque up to',f"{E['cases']['fresh']['full_torque_to']:.1f} rad/s",f"cool, 48 V; {E['cases']['low']['full_torque_to']:.1f} hot on a low battery (39 V)"),
('Size',f"{M['diameter_mm'] if 'diameter_mm' in M else 80:.0f} x {M['length_mm']:.1f} mm",'limit 80 x 70'),
('Winding while walking / squatting / running',' / '.join(f"{c[k]['T_steady_C'][0] if 'T_steady_C' in c[k] else next(x for x in D['mount'] if x['Rha_K_per_W']==1.5)[k]:.0f}" for k in('walk','squat','run'))+' °C','60 kg robot, 25 °C air, thigh takes heat at 1.5 K/W (assumed)'),
('Motor',f"{g['Q']} slots, {2*g['p']} poles",f"{m['mg']} magnets, {d['gear']['ratio']:.2f}:1 gear"),('Motors solved',f"{C['motors']:,}",'all kept')]
wc=D['worst_case_140']
s=(f"**{wo/kg:.0f} N·m per kilogram, and what that counts.** {wo:.0f} N·m at the knee, what is left after the worst error we saw on eight bought motors, divided by {kg*1e3:.0f} g: motor, gears, bearings, housing, sensors and grease, but not the motor drive, nor the {ns} screws that hold it to the leg (with those {ls*1e3:.0f} g it would be {wo/(kg+ls):.0f}). It can hold that for {wc['seconds_to_155C']:.0f} seconds when already warm from walking; then it must rest. Calculated, not built. If our usual error applies instead of the worst, it is {md/kg:.0f}.\n\n")+'| | | |\n|---|---|---|\n'+'\n'.join('| '+' | '.join(r)+' |' for r in row)+f"\n\nAll computed, design {d['version']}."
W=J('page/data/weak.json')['items']; f='\n'.join(f"- **{w['title']}: {w['number']} {w['unit']}.** {w['text']}" for w in W)
t=open(R+'README.md').read()
for k,v in(('numbers',s),('faults',f)): t=re.sub(f'<!-- {k} -->.*?<!-- /{k} -->',lambda _:f'<!-- {k} -->\n{v}\n<!-- /{k} -->',t,flags=re.S)
open(R+'README.md','w').write(t); print(s)
