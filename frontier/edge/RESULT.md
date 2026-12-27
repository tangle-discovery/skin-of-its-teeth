# What limits torque per kilogram at 80 mm, with two-stage planetary gears? The answer, beside the predictions

All computed, in our model, for 140 N·m left after our worst torque error. Every line is a new choice among 32 leading motors and about 100 two-stage gear sets. `result.py`, `shock.py`.

| if this were 10% better | best machine gets lighter by | we predicted (`PREDICTION.md`) |
|---|---|---|
| **tooth steel, every allowable stress** | **7.7%** | **2.0%, wrong** |
| of that, the strength of the tooth flank alone | 5.5% | not predicted |
| of that, the strength of the tooth root alone | 0.0% | not predicted |
| can, bearings, sensors | 3.0% | 3.6% |
| cooling, 66 instead of 60 A/mm² | 1.8% | 1.6% |
| magnets | 1.7% | 1.9% |
| motor iron | 1.2% | 1.5% |
| cooling, magnets and iron together | 4.7% | 5.0% |

Twice the current saves 10.3%. We had said less than 10, so that is a miss too, a narrow one.

**Why we were wrong about gears.** A tooth flank carries load as the square of its stress (Hertz, 1882). We had counted it as a straight line.

**Then we asked about the landing** (`PREDICTION-2.md`), because the gears are sized for one 290 N·m shock and that number is assumed.

| shock, times peak | lighter by | we predicted |
|---|---|---|
| 1.5 or less | 3.9% | 9 to 11%, wrong |
| 1.75 | 2.3% | 4.5% |
| 2.0 | today | |
| 2.5 | 8% heavier | 9% heavier |

**What it means.** One bad landing and ten million good strides ask for nearly the same tooth. Soften the landing and wear takes over within 4%. So a clutch, a spring or a soft sole buys little weight; it buys safety against the harder fall, which costs twice as much as the softer one saves. Within this kind of gearbox, only stronger tooth flanks move both limits at once.

**What was known.** Pratt and Williamson wrote in 1995 that in light actuators the gears' load rating, more often than the motor, limits peak torque. What we add is by how much, at one size, with motor and gear chosen again each time. We looked for such a table with four web searches and read one co-design study in full (Huang, Dong and Zhao, arXiv 2609.22795, 2026); it does not ask this question. Two others we could not open: a 2026 review of gear ratios (Electronics 15, 3834) and Saerens and others on scaling laws of motors with gearboxes (IROS 2020). That is a short search. Do not call the result new until those are read.

**What could overturn it.** The mass model was fitted to our own CAD. The search does not include the bending of thin rings between planets, which would take back part of the 7.7%. The gear sets are a grid, so single lines are good to about 1%. The shock strength of a carburised flank is ISO's, and our hard case is thin: its core would start to yield at about that load. The shock is held at 290 N·m while the ratio changes; in a real dead stop it grows with ratio, so machines with a high ratio are flattered.

**A different gearbox?** We asked the cycloid afterwards, properly: `RESULT-3.md`. At the same landing it is 11% lighter; when its own rotor makes the blow, 24% heavier. Strain-wave gears were not compared.

**Who checked.** Our skeptic, who designed none of this, chose again from 500 motors instead of 32: gears still save 7.7%, and 10% more torque from every motor saves 2.4%. Near every ratio from 18 to 26 the lightest gear set falls 17 to 22%, so it is not one lucky tooth count (`faults.md`).

**What would settle it.** Weigh and break two gearboxes of this size in two steels, and put a torque sensor in a knee that trips.
