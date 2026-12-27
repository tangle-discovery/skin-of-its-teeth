"""Writes PREDICTION.md from the solved numbers. Run once, before the measured torque is opened."""
import json,time,os; import numpy as np; H=os.path.dirname(os.path.abspath(__file__))
from ipm import *
import json as _j
PUB=_j.load(open(H+'/bh_published.json'))
for k in ('M19','M235'): materials.BH[k]=dict(B=PUB[k]['B'],H=PUB[k]['H'],rho=7650.)
def field(stat,b,kf=1.):
    b2,nu,_=nu_table(stat,kf); return float(np.interp(b*b,b2,nu)*b)
R={c:json.load(open(H+f'/predicted_{c}.json')) for c in CARS}; E={c:json.load(open(H+f'/emf_{c}.json')) for c in CARS}; own=json.load(open(H+'/own.json'))[0]
pk=lambda r,I: max(r['T'][r['I'].index(I)]); at=lambda r,I: r['ang'][int(np.argmax(r['T'][r['I'].index(I)]))]
Ho=field('CoFe',own['B_tooth']); hy=field('CoFe',own['B_yoke']); L=[]; w=L.append
w('# Prediction, written before the measured torque was opened\n'); w('Written '+time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime())+'. Every torque here is **computed**. I have not opened the torque tables or plots of these reports yet.\n')
w('''## What is tested
Two motors that we did not design, with iron and magnets published: the 2007 Toyota Camry and 2004 Prius traction motors.
Question: does our field model stay right when the iron is as full as in our own motor at its peak?
Not tested: tooth coils, cobalt-iron, a 13.8 mm stack. Both motors have distributed windings, magnets buried in a V, silicon steel and stacks of 61 and 84 mm.

Sources, opened: ORNL/TM-2007/190 (osti.gov/servlets/purl/928684): table 2.8 (p. 47), figs 2.68 and 2.69 (p. 48), magnet strength fig. 2.78 (p. 54), back-EMF figs 3.8 and 3.9 (pp. 61, 62).
ORNL/TM-2006/423 (osti.gov/servlets/purl/890029): back-EMF table 3.4 (p. 21).
What I have seen of the torque data: that it exists, that direct current was used on the Camry, and the figure titles. I also know from general reading that the Prius motor is rated 400 N·m.

## How
- `ipm.py`: our own solver (`em2d.py`: same Newton iteration, B-H tables, sliding band, torque from the stress in the gap). Only the mesh is new, one pole with six slots, because the polar mesh cannot hold a V of magnets.
- Current: I into one phase, I/2 back through each of the other two, as in a direct-current locked-rotor test. The rotor steps by 5 electrical degrees (1.25 mechanical); the prediction is the highest torque over the angle, as the reports give it.
- Prius slot: the drawing says R5.64 for the round slot bottom. Only a *diameter* of 5.64 fits the 8.8 mm tooth, the core mass and the copper, so I use that.
- Pocket ends and the two shallow dips in the rotor surface are read off the figure (about 4% scale error).
- Stacking factor 0.95 as in our own design. The published core masses suggest 0.98; that is a separate row.
- Magnets at 21 °C: the back-EMF tests ran near room temperature. A test at high current warms them; 60 °C is a separate row.
- Steel: the reports do not name it. Four curves: ours for M270-35A (`materials.py`, from memory), M-19 29 gauge from the FEMM library, M235-35A from the pyleecan library (links in `bh_published.json`), and our NO20 curve as the low end.

## A miss before we start: the flux at no load
Back-EMF was compared first. It is not part of the blind test, and I used it.

| | measured, V per phase per 1000 rpm | model, magnets as published | error | magnet strength that would match |
|---|---|---|---|---|''')
for c in CARS: w(f"| {c.title()} | {[29.47,51.96][c=='prius']} | {E[c]['ours']['V_per_krpm']:.1f} | **+{100*(E[c]['ours']['V_per_krpm']/[29.47,51.96][c=='prius']-1):.0f}%** | {E[c]['Br_matching_emf']:.2f} T instead of {E[c]['ours']['Br']:.2f} T |")
w('''
With the published magnets the model gives far too much flux in both motors. The iron is not the reason: steel curve and stacking factor move it by about 1%.
A hand calculation (magnet area, gap, two saturated bridges) lands on the model's number, not on the measured one. Guesses, none checked: end plates that short the magnets, magnets not fully magnetised inside the rotor, or a sample re-magnetised by the test instrument.
So there are two predictions: **A**, everything as published, and **B**, magnets weakened until the no-load flux is right. **B is the test of the iron**; A shows what a designer would have got.
''')
for c in CARS:
    a,b=R[c]['A'],R[c]['B']; w(f'## {c.title()}\n'); w('| current, A | A: torque, N·m | B: torque, N·m | angle of peak in B, electrical degrees | B: tooth, T | B: yoke, T | field in that tooth, A/m |'); w('|---|---|---|---|---|---|---|')
    for k,I in enumerate(b['I']): w(f"| {I} | {pk(a,I):.1f} | **{pk(b,I):.1f}** | {at(b,I)} | {b['Btooth'][k]:.2f} | {b['Byoke'][k]:.2f} | {field('M270',b['Btooth'][k]):.0f} |")
    w('\nThe same B prediction with other inputs, N·m:\n'); w('| | 100 A | 250 A | change at 250 A |'); w('|---|---|---|---|')
    for n,t in (('B','our M270 curve'),('B_M19','M-19 (FEMM)'),('B_M235','M235-35A (pyleecan)'),('B_NO20','our NO20 curve, low end'),('B_kf98','stacking 0.98'),('B_60C','magnets at 60 °C'),('B_fine','finer mesh (0.6)')):
        if n in R[c]: w(f"| {t} | {pk(R[c][n],100):.1f} | {pk(R[c][n],250):.1f} | {100*(pk(R[c][n],250)/pk(b,250)-1):+.1f}% |")
    w('')
w(f'''Flux density is the mean over the iron at mid tooth, stacking air removed, in the fullest tooth. All torques at all angles: `predicted_camry.json`, `predicted_prius.json`.
Between the listed currents I interpolate with a monotone cubic through zero.

## Where our own motor sits
At its peak (60 A/mm², magnets at 80 °C): fullest tooth **{own['B_tooth']:.2f} T**, yoke **{own['B_yoke']:.2f} T**, in cobalt-iron. That needs a field of about **{Ho/1e3:.0f} kA/m** in the tooth and {hy/1e3:.0f} kA/m in the yoke.
Cobalt-iron and silicon steel fill at different flux densities, so the common axis is the field in the fullest tooth: for silicon steel {Ho/1e3:.0f} kA/m is about {float(np.interp(Ho,materials.BH['M270']['H'],materials.BH['M270']['B'])):.2f} T.

## Decision rule
Score: B with our M270 curve, because that curve made the ILM predictions. e = predicted / measured − 1 at every measured current from 50 A up. g = e at the depth of our own peak ({Ho/1e3:.0f} kA/m in the fullest tooth, or the deepest measured point if shallower) minus the mean e of the measured points from 50 to 100 A. In B that depth is first reached at about 166 A in the Camry and 180 A in the Prius; I take the first measured current at or above it, and deeper points must obey the same limits.
- **H1, the ILM miss came from guessed iron widths:** in both motors |e| at most 5% up to our depth, and g at most 5 points.
- **H2, the model misses something in full iron that would hit us too:** in both motors e or g above 10%.
- **Anything else: no verdict**, and the error stays on the headline. If the two motors disagree, the Lexus LS 600h follows as a third.
- The other steels are printed beside it. If the verdict changes with the steel, the result is "no verdict", whatever our own curve says.
- The no-load miss above is its own finding and is not excused by a good result in B.
- A good result loosens only the doubt about the solver and the iron curve. Tooth coils, cobalt-iron and the short stack stay untested.''')
open(H+'/PREDICTION.md','w').write('\n'.join(L)+'\n'); print('\n'.join(L))
