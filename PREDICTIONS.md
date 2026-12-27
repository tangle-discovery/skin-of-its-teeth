# If you build it: fourteen predictions

Nobody has built this machine. These numbers were written down before anybody did, so they can embarrass us. Each can be checked on a bench with the tool named. The band is what our own misses on bought motors and machines tell us to expect; most of it is judgement.

Design v3.2. Written by `making/predictions.py` from the result files.

| check | we say | we would not be surprised by | with | if it comes out otherwise |
|---|---|---|---|---|
| Weigh it, without the motor drive | 997 g | 968 to 1057 g | a kitchen scale | Heavier: potting and leads. We guessed both. |
| Turn the bare motor at 1,000 rpm with a drill, meter across two leads | 11.8 V AC | 9.8 to 12.2 V | a drill and a multimeter | Low: the magnets are weaker than their sheet says, as they were in two car motors we checked, by 12 and 17%. Peak torque falls almost as much. |
| Resistance between two leads, 20 °C | 149 mΩ | 145 to 167 mΩ | a four-wire meter | High: longer coil ends. It runs hotter by the same share. |
| Inductance between two leads | 0.25 mH | 0.17 to 0.33 mH | an LCR meter at 1 kHz | High: full torque ends at a lower speed. This is our widest guess; our sum leaves out the coil ends and is corrected by what 21 bought motors showed. |
| Lock the knee. Direct current into one lead, out of the other two. Turn the rotor to the strongest spot | 48 / 94 / 147 N·m | 46 to 56 , 90 to 108 , 140 to 169 | a 0.5 m bar and a luggage scale, at 20, 40 and 68 A, a second each | **The test that matters.** Only this checks cobalt-iron, coils on single teeth and a stack this short together. At the low end of the band our headline is just right; at the high end we were too careful by a fifth. |
| Slack at the knee, motor held | 12.6 arcmin | 10.5 to 14.7; 17.9 at the very worst | the 0.5 m bar and a dial gauge | More: tooth thickness or the output bearing. If the bearing, the teeth suffer. |
| Turn the output by hand before the gears go in | 1 N·m | 0 to 4 N·m | a torque wrench | More than 4: the housing squeezes the output bearing. Stop. |
| Roughness when the motor is turned slowly without current | 30 mN·m | one in twenty above 54 | a string on the rotor and a small scale | We read bought motors 24 to 76% too low here. Expect worse than this. |
| Lay it on a bench, 15 A through two leads for 10 minutes | 88 °C in the winding | 84 to 91 °C | the resistance: copper gains 0.39% per degree | Hotter: air in the slots. The seconds at full torque shrink in step. |
| Hang the bare motor in its can on a string, tap it, record it with a phone | 3.7 to 5.7 kHz | the same | a phone and a free spectrum app | Below 1.7 kHz the motor could excite it: the stator sits loose or the potting has holes. |
| Hang the finished rotor on a thread, tap its rim in several places, record it | nothing below 2,200 Hz | no note below 2,000 Hz | a phone and a free spectrum app | A note near 1,250 Hz: the hair-thin slits between the magnets are empty. Do not run it; by our sums the ring would touch the stator. |
| Blue paste on the second sun gear, knee turned by hand against 5 N·m | the mark sits 2 mm off the middle, towards the motor | 1.5 to 2.5 mm | gear marking paste and good light | The other way: a planet is in backwards. Take it apart. That the mark is large proves nothing. |
| Slow squat, hand on the shank | a burr for a few hundredths of a second, somewhere from 130 to 339 Hz with a sturdy leg | 3 to 5 N·m of it | a phone taped to the shank | Nothing to feel: our guess for the damping was too low, or the drive already knows its motor. |
| Hit it once, hard, and look at the teeth: which part marks first? | second sun gear | near 329 N·m; 286 on a bad day | dye and a loupe | Another part: our load sharing is wrong. |

**In what order.** The second and the fifth row decide most: magnets as strong as their sheet, and torque at full current. Do both with the motor alone, before a single gear is cut. They need the stator, the rotor, a drill, a bar and a scale.

**If you have only an hour and a bought motor.** Saw a TQ ILM70x18 through and measure its tooth and its yoke. Our model fits seven of the eight motors we tested it on if that iron is narrower than we guessed. If it is as wide as we guessed, our model is wrong where iron is full, and so is our headline.
