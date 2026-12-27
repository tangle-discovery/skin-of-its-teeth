# Our field model against two motors we did not design

**No verdict.** The model passes our test on one motor and fails it on the other. The 13% and 17% that we take off the peak torque stay as they are: 147 N·m at the usual error, 140 N·m at the worst.

**The weak spot:** on the eight bought motors behind those two numbers, the error is still climbing where the data stop, by 5 to 13 points for every 10 A/mm² of current density. Six of the eight stop at 24 to 48 A/mm². Our motor peaks at 60. The worst of eight motors is not a limit.

![Model error against how full the iron is](error_vs_depth.png)

Cars: prediction B below. Bought motors: the model is set right at rated current, so the lines show only what goes wrong as the iron fills. Drawn by `plot.py`.

## What we asked
When iron is full of magnetic flux, more current brings less and less extra torque. On eight bought motors our model misses part of that drop. There are two possible reasons:
- **H1:** we had to guess the widths of the iron in those motors, and guessed too wide. Then our own motor is safe, because we know its iron.
- **H2:** the model itself is wrong when iron is full. Then our own motor is hit as well.

So we took two motors whose iron is published, the 2004 Toyota Prius and 2007 Camry drive motors, and predicted their torque before opening the measurements. The prediction and the rule were committed at 02:15:52 UTC on 24 December 2026 (`PREDICTION.md`; commit 80d69e8 of the team's own history, which is not public). The measured torque was opened at 02:16:10.

## Prediction against measurement
Highest torque over all rotor angles, rotor locked, direct current. This is prediction B, with the magnets weakened until the voltage at no load is right.

| Prius: current | predicted | measured | error |
|---|---|---|---|
| 50 A | 76.7 N·m | 74.0 | +3.6% |
| 75 A | 118.1 | 117.7 | +0.3% |
| 100 A | 161.0 | 158.0 | +1.9% |
| 125 A | 199.1 | 199.0 | +0.1% |
| 150 A | 234.2 | 229.0 | +2.3% |
| 200 A, as full as our motor | 296.4 | 286.6 | +3.4% |
| 250 A | 355.2 | 339.0 | +4.8% |

| Camry: current | predicted | measured | error |
|---|---|---|---|
| 50 A | 42.5 N·m | 39.5 | +7.5% |
| 102 A | 92.5 | 85.8 | +7.8% |
| 150 A | 131.4 | 126.0 | +4.3% |
| 200 A, as full as our motor | 169.4 | 159.6 | **+6.1%** |
| 250 A | 210.8 | 191.8 | **+9.9%** |
| 300 A | 248.2 | 218.9 | **+13.4%** |
| 350 A, solved after opening | 280.1 | 243.1 | +15.2% |
| 400 A, solved after opening | 307.3 | 259.1 | +18.6% |
| 440 A, solved after opening | 326.0 | 268.8 | +21.3% |

"As full" means the same magnetic field in the fullest tooth, about 20 kA/m. In the Camry the 250 A point has that field too, because the torque peak has moved to another angle.

**With the magnets as published** (prediction A) the model reads 9 to 17% high on the Prius and 13 to 20% high on the Camry, at every current. At our depth it is 13.6% and 14.9%. This matters more to us than B does, because we also design with published magnet strengths.

## The rule and the verdict
| | needed | Prius | Camry |
|---|---|---|---|
| H1 | error within 5% up to our depth, in both | yes, 4.8% at most | **no, 6.1%** |
| H1 | growth from low current of 5 points at most, in both | yes, 2.9 | at our depth yes, at 300 A no, 5.8 |
| H2 | error or growth above 10%, in both | no | yes, but only at 300 A |

Neither is met, so there is no verdict. The Prius pass is not solid either: with two other published steel curves the error at 250 A is 5.7% and 6.9% instead of 4.8%.

What the numbers do show: up to our depth, neither car shows the steep climb of the eight bought motors. Beyond it the Camry does climb. We have not found out why. Warmer magnets would explain a part: at 60 °C the model gives 1.7% less at 250 A.

## What was not blind
- The voltage at no load was compared first and used: it sets the magnets in B. With published magnets the model gives 25% (Prius) and 18% (Camry) too much. That is a miss of its own, and we have not explained it.
- The Prius slot radius on the drawing did not fit the measured core weight. We read it as a diameter, before any torque was seen.
- The three Camry points from 350 A up were solved after the data were open. The model was not changed.
- I knew from general reading that the Prius motor is rated 400 N·m.

## How good the measurements are
- Prius: a printed table. A bar chart in the same report differs from it by up to 3.5%. [ORNL/TM-2006/423](https://www.osti.gov/servlets/purl/890029), table 3.2, page 20.
- Camry: read off a plot, to about 1.5 N·m. That is 4% at 50 A and below 1% from 200 A. [ORNL/TM-2007/190](https://www.osti.gov/servlets/purl/928684), figure 3.15, page 65.

## What we take off our peak torque, and why
Our motor is computed from its drawing and the heat in its copper. The fair question to the eight bought motors is therefore: at the same copper heat, how far off is the torque? At four times rated current the model reads 12.7% high in the middle and 18.6% high at worst (`same_loss.py`). Multiplying our result by 0.89 and 0.84 corrects that. We use 0.87 and 0.83, which is a little more careful.

The copper heat still rests on our guess for how much copper is in those slots.

## What this did not test
Coils wound on single teeth, cobalt-iron, and a stack only 13.8 mm long. Our motor has all three. The cars have none.

## What would settle it
1. **Cut open one ILM motor and measure its teeth and yoke.** Fitted on one of them, narrower iron and weaker magnets bring six of the other seven to within about 5% and the last to 11 or 12%. If the real iron is that narrow, H1 holds. If it is as wide as we guessed, H2 is the likelier. This is the cheapest decisive test we know.
2. **A third car, the Lexus LS 600h, predicted by somebody who has not read its report.** Our rule calls for it, because the two cars disagree. We have the report ([ORNL/TM-2008/185](https://www.osti.gov/servlets/purl/947393)) and stopped, for two reasons. It does not print the width of the teeth, which is the very thing H1 is about. And the page with the voltage at no load also gives away two points of the torque curve, so for the person who read it the test is no longer blind.
3. **Our own first motor, rotor locked, to full current.** Only this tests all three things that the cars leave out.
