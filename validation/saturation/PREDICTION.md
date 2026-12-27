# Prediction, written before the measured torque was opened

Written 2026-12-24 02:15 UTC. Every torque here is **computed**. I have not opened the torque tables or plots of these reports yet.

## What is tested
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
|---|---|---|---|---|
| Camry | 29.47 | 34.7 | **+18%** | 1.15 T instead of 1.30 T |
| Prius | 51.96 | 65.0 | **+25%** | 1.04 T instead of 1.26 T |

With the published magnets the model gives far too much flux in both motors. The iron is not the reason: steel curve and stacking factor move it by about 1%.
A hand calculation (magnet area, gap, two saturated bridges) lands on the model's number, not on the measured one. Guesses, none checked: end plates that short the magnets, magnets not fully magnetised inside the rotor, or a sample re-magnetised by the test instrument.
So there are two predictions: **A**, everything as published, and **B**, magnets weakened until the no-load flux is right. **B is the test of the iron**; A shows what a designer would have got.

## Camry

| current, A | A: torque, N·m | B: torque, N·m | angle of peak in B, electrical degrees | B: tooth, T | B: yoke, T | field in that tooth, A/m |
|---|---|---|---|---|---|---|
| 25 | 21.3 | **18.5** | 110 | 1.24 | 0.92 | 189 |
| 50 | 46.8 | **42.1** | 110 | 1.45 | 1.15 | 1196 |
| 75 | 73.3 | **67.2** | 115 | 1.60 | 1.28 | 3658 |
| 100 | 98.7 | **90.6** | 115 | 1.69 | 1.40 | 6530 |
| 150 | 142.3 | **131.2** | 115 | 1.86 | 1.59 | 16767 |
| 200 | 183.3 | **169.4** | 115 | 1.96 | 1.71 | 26724 |
| 250 | 221.5 | **210.4** | 145 | 1.90 | 1.56 | 20307 |
| 300 | 261.6 | **248.0** | 145 | 1.95 | 1.68 | 25409 |

The same B prediction with other inputs, N·m:

| | 100 A | 250 A | change at 250 A |
|---|---|---|---|
| our M270 curve | 90.6 | 210.4 | +0.0% |
| M-19 (FEMM) | 91.2 | 213.9 | +1.7% |
| M235-35A (pyleecan) | 90.9 | 211.8 | +0.7% |
| our NO20 curve, low end | 89.1 | 205.6 | -2.3% |
| stacking 0.98 | 91.5 | 214.9 | +2.2% |
| magnets at 60 °C | 87.8 | 206.8 | -1.7% |
| finer mesh (0.6) | 90.6 | 210.4 | +0.0% |

## Prius

| current, A | A: torque, N·m | B: torque, N·m | angle of peak in B, electrical degrees | B: tooth, T | B: yoke, T | field in that tooth, A/m |
|---|---|---|---|---|---|---|
| 25 | 39.7 | **33.4** | 110 | 1.19 | 1.01 | 156 |
| 50 | 86.5 | **76.7** | 110 | 1.45 | 1.27 | 1178 |
| 75 | 130.6 | **118.1** | 125 | 1.54 | 1.38 | 2537 |
| 100 | 175.6 | **161.0** | 125 | 1.66 | 1.50 | 5323 |
| 150 | 256.8 | **234.2** | 125 | 1.82 | 1.71 | 13783 |
| 200 | 325.5 | **296.4** | 125 | 1.94 | 1.83 | 24253 |
| 250 | 384.8 | **355.2** | 145 | 1.95 | 1.76 | 25652 |
| 300 | 439.2 | **403.9** | 145 | 2.02 | 1.86 | 49034 |

The same B prediction with other inputs, N·m:

| | 100 A | 250 A | change at 250 A |
|---|---|---|---|
| our M270 curve | 161.0 | 355.2 | +0.0% |
| M-19 (FEMM) | 163.7 | 362.3 | +2.0% |
| M235-35A (pyleecan) | 162.2 | 358.3 | +0.9% |
| our NO20 curve, low end | 157.2 | 344.5 | -3.0% |
| stacking 0.98 | 163.9 | 364.9 | +2.7% |
| magnets at 60 °C | 157.6 | 348.9 | -1.8% |
| finer mesh (0.6) | 160.9 | 355.3 | +0.0% |

Flux density is the mean over the iron at mid tooth, stacking air removed, in the fullest tooth. All torques at all angles: `predicted_camry.json`, `predicted_prius.json`.
Between the listed currents I interpolate with a monotone cubic through zero.

## Where our own motor sits
At its peak (60 A/mm², magnets at 80 °C): fullest tooth **2.36 T**, yoke **2.35 T**, in cobalt-iron. That needs a field of about **20 kA/m** in the tooth and 17 kA/m in the yoke.
Cobalt-iron and silicon steel fill at different flux densities, so the common axis is the field in the fullest tooth: for silicon steel 20 kA/m is about 1.90 T.

## Decision rule
Score: B with our M270 curve, because that curve made the ILM predictions. e = predicted / measured − 1 at every measured current from 50 A up. g = e at the depth of our own peak (20 kA/m in the fullest tooth, or the deepest measured point if shallower) minus the mean e of the measured points from 50 to 100 A. In B that depth is first reached at about 166 A in the Camry and 180 A in the Prius; I take the first measured current at or above it, and deeper points must obey the same limits.
- **H1, the ILM miss came from guessed iron widths:** in both motors |e| at most 5% up to our depth, and g at most 5 points.
- **H2, the model misses something in full iron that would hit us too:** in both motors e or g above 10%.
- **Anything else: no verdict**, and the error stays on the headline. If the two motors disagree, the Lexus LS 600h follows as a third.
- The other steels are printed beside it. If the verdict changes with the steel, the result is "no verdict", whatever our own curve says.
- The no-load miss above is its own finding and is not excused by a good result in B.
- A good result loosens only the doubt about the solver and the iron curve. Tooth coils, cobalt-iron and the short stack stay untested.
