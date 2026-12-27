# What limits torque per kilogram at 80 mm? Prediction, written before the run

**Question.** A knee actuator must give 140 N·m and fit in 80 x 70 mm. What stops it from being lighter: cooling, magnets, steel, gears, or the can around them? If one of those got 10% better tomorrow, how much lighter would the *best possible* machine be?

**Why our map can answer it.** For each lever we can choose the best motor and gear again out of about 13,000 motors and 2,500 gear sets. A single design cannot say this, because a better magnet changes which motor and which ratio you should pick.

**The argument.** At the best design every free choice is already balanced, so shifting the choices gains nothing to first order. A lever that improves by 10% then saves only what it acts on: its own share of the mass, times how strongly it acts. In our winner the motor is about 28% of the mass, the gears about 36%, bearings, can, sensors and screws about 36%. At peak the iron is saturated, so 10% more current or magnet gives much less than 10% more torque.

**Predicted fall in mass of the best machine (torque per kilogram rises by the same share):**

| lever, 10% better | predicted |
|---|---|
| cooling: copper may carry 66 instead of 60 A/mm² | 1.6% |
| magnets: remanence 10% higher | 1.9% |
| steel: saturation 10% higher | 1.5% |
| all three together | 5% |
| gears: tooth steel carries 10% more stress | 2.0% |
| can, bearings, sensors 10% lighter | 3.6% |
| our model error gone (0.83 becomes 1.00, a 20% lever on torque) | 5% |

**In one sentence:** the limit at this size is not magnetic. No single 10% buys 4%, and the dullest lever, the can and its bearing, buys the most.

**Second prediction.** Cooling is a trap: doubling the allowed current density (120 A/mm²) lightens the machine by less than 10%, because the iron is already full.

**What would prove it wrong.** Any electromagnetic lever above 3%, or the can below 2.5%, or a doubling of current that saves more than 10%.

**Known weakness before we start.** The mass shares above were known to me from the finished design; the prediction is the rule that turns them into savings, not the shares. Levers act on the search's own mass model, which was fitted to one CAD model.
