# Can the motor pull its own punch? Prediction, written before the run

**Why ask.** Our knee survives a landing of 290 N·m. A running leg that is stopped dead makes up to 352, because the rotor keeps spinning and winds up the gears (`../legs_calc.json`, stiffest case we assume). We have proposed a ring that lets the rotor slip (`RESULT-3.md`). But the same motor that swings the hammer can also hold it back, if it knows in time. That would weigh nothing: the knee already carries a torque sensor on its last gear and an encoder on its rotor.

**What will be done.** One rotor, one spring, a foot that stops dead. The torque sensor sees the spring wind up. When it reads more than a set surprise, the drive orders full current against the rotor. The current then climbs as fast as 48 V can push it through the winding, with the motor's own voltage helping or hindering. Time is stepped in fractions of a microsecond.

**By hand, before any run.** From the first contact to the peak takes 1.2 ms at the stiffest, 2.1 at the softest. A motor that brakes with its full 145 N·m from the very first instant would cut 352 to 236. That is the floor; no drive can beat it.

**Predicted**, with a surprise of 40 N·m, 0.1 ms to notice and answer, and 48 V:

| running leg stopped dead, motor idle at that moment | without | predicted with |
|---|---|---|
| stiffest gears (50 kN·m/rad) | 352 N·m | **305** (280 to 330) |
| middle (25 kN·m/rad) | 249 | 205 (185 to 225) |

**In one sentence:** it helps, but at the stiffest it does not reach 290, so the ring is still needed.

**What would prove it wrong.** Below 290 at the stiffest with 0.1 ms: then the ring is not needed for this case, and the cure is a few lines of software. Above 330: then the idea is not worth its trouble.
