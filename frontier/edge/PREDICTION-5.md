# Does polishing the teeth make this knee lighter? Prediction, written before the run

**Why ask.** Our own sums say that the skin of the gear teeth limits this knee (`RESULT.md`). There is a known cure for tooth skin that costs minutes in a vibrating tub of stones: superfinishing. T. L. Krantz of the US Army laboratory at NASA Glenn ran polished gears against ground ones in 2000. At 1.71 GPa in hot oil the polished ones lived about four times as long: 46 million cycles against 12 million for the first tenth to fail. On the slope we use for these tests (life falls with the 8.4th power of stress) four times the life is 17% more stress.

The same T. L. Krantz rocked gears in space grease in 2008, and there the rougher of two ground finishes lasted longer (`../gear.jsonl`, gear-polish-or-not). Our knee rocks, in grease.

**What will be done.** Take only the running strength of the tooth flank up by 17%. Leave the strength against one hard blow alone, because polish does not help there. Choose the best machine again: once with today's landing of 290 N·m, once with the blow capped at 240 by a ring that slips or a leg that gives.

**Known before the run, so not predictions.** Raising only the running strength changes nothing at 290 N·m: an earlier program did it by mistake and no gear got lighter (`gear_levers.py`, first lines). Capping the landing at 1.5 times the peak without polish saves 3.9%, at 1.75 times 2.3% (`shock.json`).

**Predicted.**

| | lighter than today |
|---|---|
| polish alone, landing 290 | 0% |
| landing capped at 240, no polish | 2.8% |
| landing capped at 240, with polish | **6%** (4 to 8) |
| landing capped at 180, with polish | 9% (6 to 12) |

**In one sentence:** polish is worth nothing until the landing is softened, and then the two together are worth twice either one.

**What would prove it wrong.** With the landing capped at 240, polish that adds less than 1%.
