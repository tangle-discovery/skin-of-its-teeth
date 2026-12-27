# Does polishing the teeth make this knee lighter? The answer, beside the prediction

**Yes, and it pays twice once the landing is softened.** Polished teeth alone save 2.8% of the machine. A landing capped at 240 N·m alone saves 3.4%. Both together save **8.7%**, about 80 g: more than the two added up, because one hard blow and ten million strides ask for nearly the same tooth, and only when both ask for less may the tooth shrink.

| the hardest blow | ground teeth | polished teeth | predicted, polished (`PREDICTION-5.md`, committed first) |
|---|---|---|---|
| 290 N·m, today | 917 g | 891 g, 2.8% lighter | 0%, **wrong** |
| 240, with a slip ring or a leg that gives | 885 g, 3.4% (predicted 2.8) | **837 g, 8.7%** | 6% (4 to 8), above the range |
| 180 | 881 g, 3.9% | 793 g, 13.5% | 9% (6 to 12), above the range |

Computed; the best of 32 motors and about 100 gear sets each time (`polish.py`, `polish_result.py`). Masses come from the search's weight model, which reads our own finished machine 8% too light.

**Why we were too low.** We had written down as "known" that the running strength changes nothing at 290 N·m. That came from an old program that raised one safety factor and forgot a second rule in the same file: a line through NASA's own gear tests. That line was quietly holding the teeth as well.

## What stands behind the 17%
T. L. Krantz and others ran case-hardened gears at 1.71 GPa in hot oil at 10,000 rpm. A tenth of the ground ones had failed after 12 million cycles, a tenth of the polished ones after 46 million: "The lives of gears with superfinished teeth were about four times greater" ([NASA/TM-2000-210044](https://ntrs.nasa.gov/citations/20000054668)). The two sets also differed in how their steel was melted, and the test is sure of the difference to 91%. We turn four times the life into 17% more stress with the slope of 8.4 that NASA's tests of the same steel gave us.

## The trap
The same T. L. Krantz rocked gears in grease eight years later. There, "gear teeth having surface roughness of 0.7-0.8 micrometer were somewhat more resistant to fretting than were smoother surfaces" ([An experimental study of fretting of gear teeth, 2008](https://ntrs.nasa.gov/citations/20080047432)). In oil and running round, smooth wins. In grease and rocking, rough won. **A robot's knee is greased and rocks.** Nobody we found has rocked a truly polished gear in grease.

So 80 g hang on one test that a small laboratory could do in a week: two pairs of our second-stage gears, one ground, one polished, the same grease, rocking through a stride for ten million strides.

Until then our teeth stay ground, and the weight stays on.
