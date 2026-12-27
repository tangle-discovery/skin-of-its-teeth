# Is it the teeth at every size? The answer, beside the prediction

**Yes, and it is almost the same number each time.** We asked for an ankle of 60 mm and a hip of 100 mm what we had asked for the knee of 80 mm. If tooth steel carried 10% more stress, the best machine would lose 8.1%, 7.7% and 8.7% of its weight. We had bet that at 60 mm the teeth would lead only just. Wrong: they lead by more than two to one.

| 10% better | 60 mm, 59 N·m | we predicted | 80 mm, 140 N·m | 100 mm, 273 N·m | we predicted |
|---|---|---|---|---|---|
| **tooth steel** | **8.1%** | 5% (4 to 7), **wrong** | **7.7%** | **8.7%** | 9% (8 to 10.5) |
| can, bearings, sensors | 3.5% | 4% (3.5 to 4.5) | 3.0% | 2.6% | 2.5% (2 to 3) |
| magnets | 1.7% | 3% (2 to 4), **wrong** | 1.7% | 1.5% | 1% (0.5 to 1.5) |
| motor iron | 1.1% | not predicted | 1.2% | 1.3% | not predicted |
| best machine | 562 g | | 917 g | 1,425 g | |
| **torque per kilogram** | **105** | 115 (105 to 125) | **153** | **192** | 180 (170 to 195) |

Computed, `size.py`, `size_result.json`. The prediction was committed at 03:32 UTC on 24 December, the run started after it. Each number is a new choice among 32 motors and 51 to 133 gear sets.

**Why we were wrong about the small one.** We thought walls and bearings would weigh it down, and they do. But the small gears are heavier than they should be too: 214 g, where shrinking ours would give 164. One reason we know of: crooked shafts are measured in micrometres and do not shrink with the machine, so a small tooth carries more of its load at one end. We have not split the 50 g into its causes. The magnets we simply overrated.

## What a builder can take from it
**Torque per kilogram grows with the width of the machine: 105, 153, 192.** From 60 to 100 mm it nearly doubles, with the same motors, the same steel, the same rules. So the number alone does not say who built better. An actuator of 100 mm with 160 N·m/kg would be behind this line; one of 60 mm with 110 would be ahead of it. If you compare two actuators, compare their widths first.

**At every size, spend on the teeth:** cleaner steel, a better finish, a softer landing. Not on magnets.

## Do real actuators do the same?
**Yes, on the average of 103 of them, by a study we found only after our run.** Nguyen, Coelho and Kim (MIT, 2026) collected 114 rotary actuators, motor, gears, bearings and housing in one, and fitted their mass to their peak torque: 0.0653 times torque to the power 0.666, so "mass grows slower than torque" ([arXiv 2609.38405](https://arxiv.org/abs/2609.38405), table I and page 3). Our three machines give 0.61.

| peak torque | average real actuator, by their fit | our best on paper | ours over theirs |
|---|---|---|---|
| 59 N·m | 0.99 kg, 60 N·m/kg | 0.56 kg, 105 | 1.8 |
| 140 N·m | 1.75 kg, 80 N·m/kg | 0.92 kg, 153 | 1.9 |
| 273 N·m | 2.74 kg, 100 N·m/kg | 1.42 kg, 192 | 1.9 |

The growth agrees, and that part we can stand on. **The factor of 1.9 is the other half of the truth** (1.8 for our knee as drawn, 141 N·m/kg). They fit what is sold; we computed the best that could be. Some of theirs carry a motor drive, all of them exist, and none was cut to the last gram for one knee. But whoever doubts our number has a good reason here, and only a built one will answer it. Their fit does not say why mass grows this way; our calculation offers a reason, the teeth.

Our own small table says less: 14 published actuators, 80 to 170 mm wide, torque per kilogram as the width to the power 1.0, give or take 0.6; ours 1.2 (`size_check.py`). At 96 to 98 mm it holds everything from 35 to 141. What sorts those better is how much torque they ask of each cubic millimetre, and all 14 ask less than ours.

## What could overturn it
- The torque asked grows with the cube of the width. Ask for something else and the numbers move.
- The weight model was fitted to our own 80 mm drawing. Walls, hubs and screws are scaled by rule, and the bearing at 60 mm (72 g) is our guess, because the maker's own light one (27 g) is too weak for a leg. With the light one it would be 517 g and 114 N·m/kg, and the teeth would save 8.8%.
- The gear sets are a grid. Single lines are good to about 1%, so 8.1, 7.7 and 8.7 are the same number.
- The gear program gives the crooked shafts the same few micrometres at every size. On our own knee the real figure turned out more than twice as large (`analysis/gear/NOTES.md`). That would probably make the small machine worse still.
- Nobody has built any of the three.

**What was known.** That big motors do better per kilogram was argued in London in 1890 (`motor-esson-kapp` in `frontier.jsonl`). That whole actuators grow lighter for their torque is in the study above. Saerens and others have studied how gearboxes scale; we could not open their paper of 2020 and know it only from the MIT authors, who say it treats the transmission apart from the motor. What we add is which part sets the weight at each size. Two web searches and four papers read; that is a short look, so we do not call it new.
