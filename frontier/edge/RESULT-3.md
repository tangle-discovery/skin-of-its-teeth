# Does a cycloid beat planets in a knee? The answer, beside the prediction

**The prediction was wrong** (`PREDICTION-3.md`, committed first). Asked the same questions as our planets, the best machine with a cycloid drive comes out at 819 g against 917 g: **11% lighter**, not 6% heavier.

**Then it turned out to be the wrong question.** The light cycloid is light because it gears down 63 to 1, and at 63 to 1 the leg feels five times as much spinning rotor as in ours. We had held the landing at 290 N·m for everybody. But in a stumble it is the rotor that makes the blow: the leg stops, the rotor does not, and the torque is speed times the square root of stiffness times felt inertia (Wensing and others 2017, equation 13). Let the blow grow with the rotor, and the best cycloid machine is **24% heavier** than ours: 1,141 g, at 26 to 1.

**In one sentence:** the lighter gearbox brings its own hammer.

This second step was thought of after seeing the first result, so it is an explanation and not a prediction that came true.

| best machine for 140 N·m, motor and gears chosen again each time | mass | against planets | ratio | motor to knee | rotor felt at the knee |
|---|---|---|---|---|---|
| two stages of planets | 917 g | | 22.7 | 0.97 | 0.024 kg·m² |
| cycloid, no landing at all | 750 g | -18% | 36 | 0.75 | 0.056 |
| planets, no landing at all | 881 g | -4% | 25 | 0.96 | 0.026 |
| cycloid, landing of 290 N·m whatever the ratio | 819 g | -11% | 63 | 0.71 | 0.120 |
| **cycloid, the blow made by its own rotor** | **1,141 g** | **+24%** | 26 | 0.75 | 0.039 |
| planets, the blow made by their own rotor | 917 g | 0% | 22.7 | 0.97 | 0.024 |
| cycloid, the leg may feel no more rotor than ours | 1,195 g | +30% | 16 | 0.77 | 0.022 |

All computed: `cycloid.py`, `cycloid_machine.py`, run `cycloid.sh`. The row without a landing was only searched up to 36 to 1.

| | predicted | came out |
|---|---|---|
| mass against planets, same questions | +6% (from -3 to +15) | -11%, **wrong** |
| motor to knee, near 20 to 1 | 0.78 | 0.77 |
| what sizes it | the crank's needle bearings | those, and the output pins just as often |
| pins that carry load at once | 35% | 50%, **wrong** |

Half the friction, twice the clearance or contacts twice as stiff change the 290 N·m answer by 2% at most (checked up to 36 to 1).

## The step after: let the rotor slip on its own shaft

If the rotor is the hammer, take the hammer off its handle. The blow has to pass the joint between rotor and shaft, and there the torque is 22 times smaller than at the knee. A corrugated ring of spring steel, a tolerance ring, can be made to slip at a set torque; such rings are sold as overload clutches, also for robots (known to us only from search excerpts of [one maker's pages](https://www.bearings.saint-gobain.com/blog/torque-limiter); we could not open them). It would weigh grams.

| the ring slips at, measured at the knee | our planets | cycloid | cycloid, crank of half the inertia |
|---|---|---|---|
| no ring | 917 g | 1,141 g | 1,141 g |
| 240 N·m | 912 g | 1,082 g | 975 g |
| 200 N·m | 896 g | 994 g | 939 g |

**It does not rescue the cycloid.** We hoped it would, and our first sum said so: 815 g. That sum forgot the crank. The crank turns as fast as the rotor and sits on the wrong side of the ring, so it goes on winding up the teeth while the ring pushes. A cycloid has two hammers. With both counted (two masses and a spring; the formula agrees with stepping through time to the newton-metre, `slip_machine.py check`) the planets keep their lead.

**It does something better for us.** It saves little weight, but it would take the top off the rare blows (how stiff the leg must be for each of them is in `RESULT-4.md`):

| the blow without a ring | with a ring that slips at 240 N·m |
|---|---|
| walking leg stopped dead, up to 264 N·m | 256 |
| our assumed landing, 290 | 265 |
| 10 cm drop onto bare metal, 329 | 275 |
| running leg stopped dead, very stiff leg, 352 | 281, inside the 290 the teeth are built for |
| knee run into a bare metal end stop, 577 | 322, still too much: the leg needs a rubber stop |

At the rotor that means: hold 7.7 N·m always, slip by 11.0. The window is 1.4 wide. Whether a ring this small keeps to it, hot, cold and after its hundredth slip, we do not know; that is the test to do. The rotor's own position sensor must sit on the rotor's side of the ring, or the motor loses its place when it slips. In our design it does not matter how far it slips: 1 to 2 J, a few degrees.

This is a proposal for the next build. It is not in the solids.

**A target for somebody else.** If a slipping clutch sat behind the gearbox, at the knee, and capped the blow at 240 N·m, a cycloid machine could spend 130 g on it before it is as heavy as planets; at 290 N·m, 97 g; at 175, 148 g (`clutch.py`). We know of no such clutch for 240 N·m at that weight, and did not search hard.

**Who says otherwise.** Zhu, Tanaka, Rafeedi and Hong built a legged robot's drive on a cycloid in 2024 because planets, they write, are "less resilient to significant impulse loads, such as those experienced during a fall" (arXiv 2410.16591). That is their reason for a design choice; they did not measure it. They compare at one ratio, 10 to 1, inside one motor. At one ratio the rotor's blow is the same for both, so their argument and ours do not collide; they answer different questions. They also found that their cycloid was "limited by the output pins", as ours is.

**Who said it before.** That a high ratio breaks legs is known: "if the gear ratios used in a robot are too high for its application, they may improve energetics in theory but can break a leg upon contact" (Wensing and others, MIT Cheetah, 2017). What we add is what it does to the choice of gearbox, in grams, at one size, with the motor chosen again each time. We looked with two searches and read one paper; we do not call it new.

**What could overturn it.**
- A cycloid does not snap. Half its pins share a blow, where a planet has one tooth. We only ask "does it dent?", and that gives it no credit.
- The stiffness between rotor and leg is taken as equal for both. A softer cycloid would soften its own blow.
- Friction 0.10 in sliding. With needles on every pin it could be a third of that; they do not fit at this size as far as we can see.
- Disc bending, tilt, heat and noise of the cycloid are left out. They count against it.

**What this says to a designer.** Do not compare gearboxes at one landing torque. Compare them each with the rotor they invite.
