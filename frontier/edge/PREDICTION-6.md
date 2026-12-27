# Is it the teeth at every size? Prediction, written before the run (24 December 2026, 03:33 UTC)

**Question.** At 80 mm the skin of the gear teeth keeps the machine from being lighter, not magnets, iron or copper (`RESULT.md`). Does that hold for an ankle of 60 mm and a hip of 100 mm? A remixer needs to know which part to spend on.

**How we ask.** Three machines that differ only in size: the torque asked grows with the cube of the diameter (59, 140 and 273 N·m), so each asks the same of every cubic millimetre. For each size the best of the same 32 motors, scaled, with about 100 gear sets sized anew; then once more with one thing 10% better. Air gap 0.35 mm and copper at 60 A/mm² at every size, because neither the turning shop nor the four seconds at peak care how big the motor is.

**The argument.** A gear tooth twice as big carries eight times the torque at the same stress: gears scale with the machine, neither better nor worse. A motor at the same current density gets more ampere-turns for each millimetre of its rim as it grows, so its share shrinks. Bearing, encoder and walls do not shrink as fast as the torque when the machine gets small, so the can weighs on the small one.

| 10% better | 60 mm | 80 mm (known) | 100 mm |
|---|---|---|---|
| tooth steel | 5% (4 to 7) | 7.7% | 9% (8 to 10.5) |
| magnets | 3% (2 to 4) | 1.7% | 1% (0.5 to 1.5) |
| can, bearings, sensors | 4% (3.5 to 4.5) | 3.0% | 2.5% (2 to 3) |
| **best torque per kilogram, worst error counted** | **115** (105 to 125) | 153 | **180** (170 to 195) |

**In one sentence:** the teeth lead at every size, but at 60 mm only just.

**What would prove us wrong.** At 60 mm the can or the magnets buy more than the teeth; or torque per kilogram does not rise with size.

**Known weakness before we start.** The mass model was fitted at 80 mm; walls and hubs are scaled by rule, bearings come from the makers' list. Stiffness in micrometres does not scale: small teeth suffer more from the same crooked shaft, and the gear program counts that only roughly.
