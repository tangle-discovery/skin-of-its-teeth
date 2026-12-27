#!/usr/bin/env python
"""What shakes, and when: every push that turns with the knee against every note of the machine.   python campbell.py -> campbell.json, campbell.png
order: Hz = (hz_per_rad_s) x (knee speed, rad/s).   mode: a note, with the low and high end of what we think it is.   crossing: the speeds at which one meets the other."""
import os, sys, json, math; H = os.path.dirname(os.path.abspath(__file__)); PI = math.pi
J = lambda n: json.load(open(H + '/' + n)); I, P = 22.6705, 17; T = I/2/PI
SPEED = [dict(id='squat', name='slow squat, 3 s', max=1.68), dict(id='walk', name='walking', max=7.13), dict(id='run', name='running', max=9.50), dict(id='free', name='leg in the air, flat out', max=13.7)]
I1, I2 = 1 + 85/20, 1 + 73/22; s1, s2 = 367.05/2/PI, 73/2/PI
pr, bz, sh, rf = J('parts.json'), J('buzz.json')['summary'], J('stator_housing.json')['rows'], J('rotor_force.json')['cases']
def band(case, n): q = [r['Hz'][0] for r in sh if r['case'] == case and r['lobes'] == n]; return round(min(q)), round(max(q))
O = [dict(id='turn', name='rotor, once a turn', hz=T, what='weight out of balance', size='G2.5 on the drawing', lobes=1),
     dict(id='offset', name='current sensor off zero', hz=P*T, what='torque ripple once per electrical turn', size='about 17 mN·m at the motor for 0.2 A (by hand)', lobes=0),
     dict(id='oval', name='two-sided pull', hz=2*P*T, what='the magnets squeeze the stator oval, and the oval turns', size='%.0f kPa coasting, %.0f kPa at 40 %% of peak current, %.0f kPa at peak; as much again sideways on the teeth' % (57, 73, 112), lobes=2),
     dict(id='square', name='four-sided pull', hz=4*P*T, what='the same with four corners', size='about 30 kPa', lobes=4),
     dict(id='sixth', name='winding ripple', hz=6*P*T, what='torque ripple, six to an electrical turn', size='30 mN·m at the motor at 40 % of peak, 96 at peak (two meshes differ by 16 to 30 %)', lobes=0),
     dict(id='mag36', name='uneven magnets, 36 a turn', hz=36*T, what='torque ripple; the rotor also feels the two-sided pull 36 times a turn', size='12 mN·m at the motor for 1 % spread, 24 in one motor of twenty', lobes=0),
     dict(id='mag72', name='uneven magnets, 72 a turn', hz=72*T, what='torque ripple', size='5 mN·m at the motor for 1 % spread', lobes=0),
     dict(id='slot612', name='cogging of a perfect motor', hz=612*T, what='torque ripple', size='0.1 mN·m: nothing', lobes=0),
     dict(id='mesh1', name='stage 1 teeth', hz=s1, what='20 teeth on 3 planets: the first two harmonics only push the sun sideways', size='1.0 µm of tooth error', lobes=1),
     dict(id='mesh1x3', name='stage 1 teeth, third harmonic', hz=3*s1, what='the first one that gives torque', size='not computed', lobes=0),
     dict(id='mesh2', name='stage 2 teeth', hz=s2, what='22 teeth on 5 planets: the first four harmonics push sideways or bend the ring', size='2.0 µm of tooth error', lobes=2),
     dict(id='mesh2x5', name='stage 2 teeth, fifth harmonic', hz=5*s2, what='the first one that gives torque', size='not computed', lobes=0),
     dict(id='ballsin', name='balls of the rear rotor bearing, inner race', hz=13/2*(1 + 1.6/12.5)*T, what='a mark on the race', size='13 balls of 1.6 mm assumed', lobes=1),
     dict(id='ballsout', name='balls of the rear rotor bearing, outer race', hz=13/2*(1 - 1.6/12.5)*T, what='a mark on the race', size='13 balls of 1.6 mm assumed', lobes=1)]
r2 = [v for k, v in pr.items() if k.startswith('rotor_1')]; c0 = band('in housing on the thigh, with cover', 2); c1 = band('in housing, nothing bolted on, with cover', 2); n0 = band('in housing, nothing bolted on, no cover', 2); c4 = band('in housing, nothing bolted on, with cover', 4); a2 = band('stator alone, loose ring', 2)
M = [dict(id='leg', name='the robot on its rubber soles', lo=16, hi=44, by=['mag36', 'sixth'], what='whole leg, foot on the ground', tag='computed on an assumed leg'),
     dict(id='buzz', name='rotor on its springy gears', lo=round(bz['squat_3s_no_cure_all_cases']['note_Hz'][0]), hi=352, by=['sixth', 'mag72', 'mag36', 'mesh1x3', 'mesh2x5', 'offset'], what='the rotor swings against the leg through both gear stages; 238 Hz at 1 N·m to 352 at 145 N·m if the leg is rigid, lower with a real leg or a softer gearbox', tag='computed; carrier 1 and tooth errors assumed'),
     dict(id='wobble', name='rotor nodding on its web', lo=min(min(v['mesh_0.4'][0], v['mesh_0.8'][0]) for v in r2), hi=max(max(v['mesh_0.4'][0], v['mesh_0.8'][0]) for v in r2), by=['mesh1', 'ballsin', 'ballsout'], what='the magnet ring tilts on the 1.1 mm web; the pull of the magnets lowers it by 4 %', tag='computed; bearing springs assumed 5 to 40 N/µm'),
     dict(id='rotor_oval', name='rotor ring going oval, slits between magnets empty', lo=1167, hi=1213, by=['mag36'], what='1 mm of steel with 68 magnets glued on, 0.04 mm apart; empty slits, so the magnets hardly help', tag='computed; glue assumed'),
     dict(id='rotor_oval_filled', name='rotor ring going oval, slits filled with glue', lo=2750, hi=3517, by=['mag36'], what='as v3.1 demands; 1,666 Hz if the glue goes soft with heat', tag='computed; glue assumed'),
     dict(id='cover', name='rear cover as a drum', lo=995, hi=1727, by=['sixth'], what='1.2 mm plate, all of it in and out; low end if it hangs on six loose screws, 1,120 to 1,160 on six tight ones, high end if its rim is gripped all round', tag='computed; screw stiffness assumed'),
     dict(id='can', name='stator in its housing, oval, covered', lo=min(c0[0], c1[0]), hi=max(c0[1], c1[1]), by=['oval'], what='as built', tag='computed; potting 0.1 to 12 GPa and ends held or free, assumed'),
     dict(id='can_open', name='the same with the cover off and nothing bolted on', lo=n0[0], hi=n0[1], by=['oval'], what='a bench test before assembly', tag='computed; potting assumed'),
     dict(id='can4', name='stator in its housing, four corners', lo=c4[0], hi=c4[1], by=['square'], what='as built, nothing bolted on', tag='computed; potting assumed'),
     dict(id='bare', name='bare stator in the hand, oval', lo=a2[0], hi=a2[1], by=[], what='not in a machine: the tap test', tag='computed; potting assumed'),
     dict(id='ring2', name='ring gear 2', lo=7240, hi=19400, by=['mesh2', 'mesh2x5'], what='low end if only its screws hold it, high end with the planets in mesh', tag='computed'),
     dict(id='ring1', name='ring gear 1', lo=18055, hi=27846, by=['mesh1', 'mesh1x3'], what='the same', tag='computed')]
X = []; byid = {o['id']: o for o in O}
for m in M:
    for o in m['by']:
        a, b = m['lo']/byid[o]['hz'], m['hi']/byid[o]['hz']; g = [s['id'] for s in SPEED if s['max'] >= a]; X.append(dict(mode=m['id'], order=o, from_rad_s=round(a, 2), to_rad_s=round(b, 2), passes_in=g, never=not g))
NOTE = {('rotor_oval', 'mag36'): {'rank': 1, 'felt': 'slits between the magnets empty: running reaches the note every stride and the ring moves more than the 0.35 mm gap, so it touches the stator', 'cure': 'fill the slits with glue, 0.1 g; tap the rotor and listen'},
        ('buzz', 'sixth'): {'rank': 2, 'felt': '3 to 5 N·m of buzz at the knee for 30 to 55 ms, near the bottom of a slow squat', 'cure': 'the drive knows its sixth harmonic and its magnets: about 0.5 N·m left'},
        ('cover', 'sixth'): {'rank': 3, 'felt': 'a hum, if the knee held that speed at 40 % of peak current: 42 to 62 dBA at 1 m with the rim gripped, 25 to 47 on its six screws alone. A stride only sweeps through it. In free air, damping assumed', 'cure': 'a damping patch on the cover, about 2 g (not computed)'}}
for x in X: x.update(NOTE.get((x['mode'], x['order']), {}))
for o in O: o['hz_per_rad_s'] = round(o.pop('hz'), 2)
out = dict(design='v3', x='knee speed, rad/s', y='Hz', speeds=SPEED, orders=O, modes=M, crossings=X, note='computed unless a line says assumed; nothing here has been measured')
json.dump(out, open(H + '/campbell.json', 'w'), indent=1, ensure_ascii=False)
for x in X: print(x)
# ---- the figure: both axes stretch by factors, so every push is a straight line
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
INK, SOFT, C = '#191919', '#666666', dict(sixth='#257de0', oval='#f47230', mag36='#00b894'); plt.rcParams.update({'font.family': 'sans-serif', 'font.size': 10, 'text.color': INK})
fig, ax = plt.subplots(figsize=(11, 8), dpi=150); x0, x1, y0, y1 = .1, 14.5, 10, 9000; ax.set(xscale='log', yscale='log', xlim=(x0, x1), ylim=(y0, y1))
for m in M:
    if m['id'] in ('bare', 'ring1', 'ring2', 'can4', 'can_open'): continue
    ax.axhspan(m['lo'], max(m['hi'], m['lo']*1.03), color='#191919', alpha=.16 if m['id'] in ('buzz', 'rotor_oval', 'rotor_oval_filled', 'cover') else .07, lw=0)
    thin = m['hi'] < m['lo']*1.15; ax.text(.5 if m['id'] == 'leg' else x0*1.05, dict(leg=20, cover=1520, rotor_oval=1080).get(m['id'], m['hi']*1.05 if thin else math.sqrt(m['lo']*m['hi'])), m['name'], va='bottom' if thin and m['id'] != 'rotor_oval' else 'center', fontsize=9.5, color=INK, zorder=6)
xs = [x0, x1]
for o in O:
    h = o['hz_per_rad_s']; k = o['id'] in C
    if o['id'] in ('offset', 'ballsin', 'ballsout', 'slot612', 'mesh1x3', 'mesh2x5', 'square'): continue
    ax.plot(xs, [h*x for x in xs], color=C.get(o['id'], '#b4b4b4'), lw=2 if k else 1, zorder=3 if k else 2)
SL = math.degrees(math.atan(math.log10(x1/x0)**-1*math.log10(y1/y0)**-1*0 + (8*.75/math.log10(y1/y0))/(11*.88/math.log10(x1/x0))))
def tag(o, x, s, up=True): h = byid[o]['hz_per_rad_s']; ax.annotate(s, (x, h*x), xytext=(0, 3 if up else -3), textcoords='offset points', rotation=SL, rotation_mode='anchor', fontsize=9, color=INK if o in C else SOFT, ha='left', va='bottom' if up else 'top', zorder=6)
tag('sixth', 1.05, 'winding ripple, 102 a rotor turn'); tag('mag36', 1.9, 'the same pull felt by the rotor, 36 a turn'); tag('oval', 2.4, 'two-sided pull on the stator, 34 a turn', False); tag('mag72', 2., 'uneven magnets, 72 a turn'); tag('mesh1', 3.4, 'stage 1 teeth'); tag('mesh2', 4., 'stage 2 teeth'); tag('turn', 5., 'rotor, once a turn')
def dot(o, f, s, dx, dy, ha='left'): h = byid[o]['hz_per_rad_s']; ax.plot(f/h, f, 'o', ms=9, mfc=C[o], mec='white', mew=2, zorder=5); ax.annotate(s, (f/h, f), xytext=(dx, dy), textcoords='offset points', fontsize=9.5, ha=ha, va='center', weight='bold', color=INK)
dot('sixth', 339, 'the squat buzz', -12, 12, 'right'); dot('sixth', 1720, 'the cover hums', -12, 12, 'right'); dot('mag36', 1190, 'the rotor ring', -12, 12, 'right')
for s in SPEED: ax.axvline(s['max'], color='#d0d0d0', lw=1, zorder=1); ax.text(s['max'], y1*1.04, s['name'].replace(', 3 s', '').replace('leg in the air, ', ''), rotation=30, fontsize=9, ha='left', va='bottom', color=SOFT)
ax.set_xticks([.1, .2, .5, 1, 2, 5, 10]); ax.set_xticklabels(['0.1', '0.2', '0.5', '1', '2', '5', '10']); ax.set_yticks([10, 30, 100, 300, 1000, 3000]); ax.set_yticklabels(['10', '30', '100', '300', '1,000', '3,000']); ax.minorticks_off()
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
for sp in ('left', 'bottom'): ax.spines[sp].set_color('#b4b4b4')
ax.tick_params(colors=SOFT, length=0); ax.set_xlabel('how fast the knee turns, rad/s', color=SOFT); ax.set_ylabel('times a second, Hz', color=SOFT)
fig.suptitle('Where a push meets a note', x=.07, y=.985, ha='left', fontsize=15, weight='bold'); fig.text(.07, .935, 'Lines: pushes that speed up with the knee. Grey bands: notes of the machine. Computed; nothing measured.', color=SOFT, fontsize=10)
fig.subplots_adjust(left=.07, right=.95, top=.83, bottom=.08); fig.savefig(H + '/campbell.png')
