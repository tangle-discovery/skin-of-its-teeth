# Faults

Written by the skeptic, who designed none of this. Fourth pass, 24 December 2026, against design v3.2; four entries brought up to date by the lead after it (pin holes, solids, pins, shank). "Fixed" means a file shows it. "Open" carries the number.
Nothing here has been built, so "fixed" never means that anybody tried it.

**Verdict.** The claim stands as a calculation: 140 N·m at our worst torque error, 997 g without a motor drive, 141 N·m/kg. By hand I get the same. In v3.1 the output carrier would have cracked in running, on paper, so v3.2 makes it of titanium. That cost 28 g and 4 N·m/kg, and it was the right trade. It did not end the matter: how much strength a pin rubbing in titanium takes away we know only from other people's tests. A hot knee can still fall short of its hardest landing. And nothing here survives a bare metal end stop in the leg.

## What is still wrong, worst first

### A bare metal end stop in the leg. Open: 577 N·m against 290
- If the knee runs into a hard stop at 9.5 rad/s, only the gears give, and they are stiff: 132 kN·m/rad. The blow is 577 N·m. Above 4.8 rad/s it is already too much (`frontier/edge/RESULT-4.md`).
- **What would close it:** the leg's stop must give at least 0.33 mm at 50 mm from the axis when pushed with 290 N·m. A rubber pad does that. It belongs to whoever builds the leg, and `build.json` says so at the last step.

### The pin holes in the output carrier. Open: 2.0 and 1.2 against two old tests, our target is 1.3
- At 104 N·m, the top of a running stride, the hole's edge sees a swing worth 81 MPa. How much strength a rubbing pin takes away was a guess here until 04:15 UTC. Then the lead found two American reports with this very alloy, annealed as ours is (`analysis/gear/pin_rub.json`).
- **Lockheed, 1972:** polished sheet with pads pressed on it ran five million swings at 35 ksi, which is worth 162 MPa by the same rule. That is **2.0** times ours. Without pads it ran at 115 ksi, so rubbing cost 70 %. In the same machine 7075-T6 aluminium held 69 MPa for 2.4 million swings; our old aluminium carrier needed 71.
- **Kaman for the US Army, 1970:** titanium lugs with pressed-in steel liners, ten million swings, holes shot-peened. The swing that nine in ten survive is at least 2.0 times ours; the one that 999 in 1,000 survive, **1.2** times.
- So the holes are now shot-peened on sheet 4. A third report (General Electric, 1971) found that rubbing cost peened titanium nothing at ten million swings.
- **Still open:** the Lockheed pads were titanium, not steel, and pressed on more softly. One mesh, round posts instead of the drawn ones. The three rules of thumb we had before give 1.91, 1.28 and 0.96 (`pin_hole.csv`).
- **What would close it:** one titanium plate with one pin in it, shaken ten million times.

### The hardest landing, when the knee is hot. Open: 261 to 304 N·m against 290
- At 91 °C both presses of the output bearing are gone. The carrier rocks 3.7 µm over the gear face, and the second sun dents at 329 N·m on the honest load factor, 286 on the pessimistic one (`analysis/gear/first_to_give.json`).
- 2 kN from the side can also shift the bearing by 5 µm. By hand I get 4.6. Then it is **304 and 261** (`analysis/gear/sun_tilt.json`, `NOTES.md`). Springs assumed. In v3.1 the shift was 12 µm.
- Below 81 °C at the housing the outer press holds. Squatting settles at 70, running at 91. A 60 kg runner puts about 1.5 kN through the leg at every step (by hand), so in a long run it may shift at every step. What that does over ten million strides is not computed.
- The planets carry a taper of 8 µm against the lean of their pins, now 8.4 µm. **With one planet put in backwards: 236 and 190.** Three of us worked out the direction by hand and agree. No model has checked it.
- **What would close it:** a rule for the robot, no running once the housing passes 81 °C. The first change for the next build is a crown of 8 µm instead of 5 on the second planets: hot 344 instead of 329, with the shift 324 instead of 304, honest factor, no weight.

### How fast the small teeth wear in grease. Open: nobody knows within a factor of 27
- At the worst rate anyone has measured, the first sun loses its hard skin after 1.1 million strides. We want 10 million (`frontier/gear_wear.json`). At the rate of oiled gears it loses almost nothing. All our strength sums assume no wear.
- **What would close it:** one gearbox, rocked 100,000 times, taken apart.

### Peak torque at full current was never solved in 3D. Open: 98 to 99 % is a judgement
- For the magnets alone two meshes agree: 0.9874 (`analysis/em/end_effect.json`). With current in the coils no 3D solve was affordable. Each percent less costs 1.4 N·m, and at the worst error we have 0.45 to spare.
- Our 17 % allowance comes from bought motors predicted without any end loss, so part of it is taken off twice, in our disfavour. But none of those motors has cobalt-iron.
- **What would close it:** the motor alone, a bar and a luggage scale (`PREDICTIONS.md`, fifth row).

### Nobody has wound the coil. Open: copper fill 0.48
- 7 turns of 5 wires, 0.45 mm, through a slot opening of 2.16 mm. The sum assumes that enamelled wire fills 70 % of the room, which I take for a good winder's best (`analysis/em/drive.json`).
- With 4 wires instead of 5 the peak lasts 8.5 s instead of 14.4 (`frontier.jsonl`, motor-wires-in-hand).
- **What would close it:** three printed teeth and an afternoon with a reel of wire.

### How long the peak lasts. Open: 14 s, 7 s or 4 s
- 145 N·m lasts 14 s after walking, 7 s after squatting, 4 s after running (`analysis/thermal/duty.json`). README now says all three.
- It rests on potting without air. A film of 0.05 mm along the slot liners halves it (`frontier.jsonl`, motor-dead-air).

### It needs a thigh that takes heat. Open: 1.5 K/W is assumed
- At 2.5 K/W squatting goes from 77 to 117 °C and running from 99 to 160, over the limit of 155. Squatting with 30 kg fails even at 1.5 (`analysis/thermal/duty.json`).

### Does the output bearing turn freely once pressed in. Open: up to 4.9 N·m in frost, our own limit is 4
- The presses squeeze the bearing's play away. The tightest pair drags 2.5 N·m at 20 °C and 4.9 at -20 °C by hand formula with rigid rollers (`analysis/structure/hot_fits.json`). The gear engineer's finite elements say 1.7 and 3.4. Our limit of 4, by hand in a warm room, becomes 6 or 7 in frost (`build.json`, first step). Nothing was measured.
- Titanium made this worse, not better. The aluminium carrier grew when hot and took up the play that the housing gave away. Now the rollers are squeezed by 28 µm when cold and have all their 10 to 15 µm of play when hot.
- No maker's table was seen. THK recommends no press for its slim rings. We go against that. The load rating (static safety 3.1, by hand the same) is from a distributor's listing.
- **What would close it:** one bought bearing, one ring of each metal, a freezer and an oven.

### The solids are not the drawings. Open: crown and taper, 5 and 8 µm, stand only on the sheets
- Until 04:16 UTC the carrier's front face stood 0.02 mm above the bearing's inner ring in the solid, so the output flange would have clamped the wrong part. It now lies 0.03 below, as on sheet 4, and the flange's holes are 6.2 in both (`cad/validity.json`, `cad/out/clearance.json`).
- It matters: by hand the ring loses its press somewhere between 49 and 89 °C, and from then on only this clamp holds it. The clamp force is only estimated.
- The crown and the taper of the planets are only on the sheets. The output flange has no sheet of its own; its holes stand as text on sheet 4. Where they differ, the sheet wins.
- Found 05:45 UTC by the builder of the first gear stage (`crew/stage1.py`): in `cad/actuator.py` the hub ring of carrier 1 is joined on after the front pin holes are drilled, so in the published solid it reaches into each hole by 9.75 mm3, right through the pin. The drawing is meant with open holes. **What would close it:** drill the holes last, write the STEP file again.

### Steel pins into a titanium carrier. Open: 8 to 16 µm of room, never tried
- A pin must never be pressed in dry, because steel seizes in titanium. So the pins are cooled in liquid nitrogen, which makes them 18.5 µm thinner. Against a press of 8 to 16 that leaves 2.5 at the tight end. The step in `build.json` now also warms the carrier to 90 °C, front side up so that the bearing stays put. That leaves 8 to 16.
- Whether the retaining compound sets on a pin that cold, nobody here knows. The rear holes end in a small shoulder, so a hone cannot run through them; no relief is drawn.
- **What would close it:** try one pin.

### A bad ring gear that still passes inspection. Open: 0.95
- With ring 2 at the inspection limit and planets and pins at their full tolerance, its tooth root is at 0.95 at 290 N·m by the ISO formula. The whole-ring finite elements say 1.37. Fatigue just passes: 1.41 against 1.4 (`analysis/gear/NOTES.md`).
- The 5 µm crown on the planets is a strength requirement. It must be measured on every planet.

### The magnet ring in a run. Open: cured on paper, not on a part
- If the 0.04 mm slits between the magnets stay empty, the ring's oval note lies at 1,172 to 1,213 Hz and the motor meets it at 9.0 to 9.3 rad/s. In a run it would then touch the stator across a gap of 0.35 mm.
- The drawing demands filled slits and a tap test on the finished rotor (sheet 9). Filled, the note is at 2,750 Hz or more and is never met. The glue must stay stiff when hot: soft as rubber it puts the note at 12.8 rad/s, above running but inside a free swing at full speed.
- New in v3.2: the glue is cured at 80 °C, because glue that set cold is torn in the slits (computed). The rotor is heated once to 100 °C and tapped again. The ground magnets get a thin coat, because grinding takes their nickel off (sheet 9, `build.json`).
- **What would close it:** does an epoxy without beads really flow into a slit of 0.04 mm? Nobody has tried.

### The stop notches in the stator iron. Open: about 590 MPa
- The press on the stator is carried partly by three stop notches. A flat model puts about 590 MPa at their roots, more than annealed cobalt-iron holds without yielding, as far as we remember; no datasheet opened. The notches are only 1.2 mm long, so the flat model overstates it. Not solved in 3D (`cad/NOTES.md`).

### The housing's two stresses were never added up. Open: 106 MPa from the landing, up to 240 from the press
- The landing gives 106 MPa in a sharp corner, and it still grows as the mesh gets finer (`analysis/structure/housing_fe.json`). The press of the stator and of the bearing is not in that run. v3.2 has the same housing. The bearing seat moves 11.6 µm and tips by 0.142 mrad.
- The stator press leaves 85 to 98 MPa in the wall for good, and up to 240 beside the stop teeth at -20 °C (`stator_fit_fe.json`). If both peaks sat in one spot it would be about 350 against a yield of 386. They probably do not. Nobody has looked.
- **What would close it:** one run with the press in it.

### Two sun gears under our own target. Open: 1.06 and 1.08
- Our target for the flank is 1.10. Sun 1 has 1.06 if the robot only ever runs, 1.17 on walking and squatting. Sun 2 has 1.08 when the knee is hot and its bearing loose, 1.15 without that play. All on the pessimistic load factor; on the honest one 1.31 and 1.40 (`analysis/gear/winner_check.json`, `NOTES.md`). Not bought: 2 mm and about 15 g for sun 1.

### The torque sensor. Open: accuracy not known
- The neck shears by 263 microstrain at 145 N·m, 131 along each gauge; by hand I get 266 and 133. It is now calibrated twice, once on the bench and once in the finished knee. No file shows how side load, tilt, heat or passing planets disturb the reading.

### A sudden short circuit when hot. Open: 0.3 to 1.4 % of the torque lost for good
- Computed on v3, whose magnets are the same (`analysis/em/check_design_short.json`). It takes the first swing as twice the steady current; it is not a transient solve.

## What v3.2 repaired

### The output carrier cracked in running, on paper. Fixed: 0.83 to 1.91 by the mildest rule
- Titanium, 28 g more. By the other two rules 0.55 to 1.28 and 0.41 to 0.96. What is left stands above (`pin_hole.csv`).

### The output bearing slid aside when hot. Fixed: 12 to 5 µm
- Press 55 to 65 µm instead of 40 to 65. It lets go at 81 °C, not at 64. By hand the same (`hot_fits.json`). The 5 µm stand above.

### The leg's screws were in nobody's list. Fixed: 71 g, named and not counted
- 14 at the thigh and 10 at the shank are in `parts.csv` with their weight in words, and the README says that they are not in the 997 g. With them it would be 131 N·m/kg. We do not know whether our rivals count theirs.

### Threads that a normal spanner would strip. Fixed: no figure to 1.2 and 6 N·m
- On sheets 2 and 4. By hand, 6 N·m pulls 6 to 8 kN in an M5 thread that yields near 17 in titanium. In aluminium it yielded near 8. 1.2 N·m pulls 2 to 2.7 kN in M3; its thread yields near 4.4.

### The housing's STEP file failed the CAD kernel's own test. Fixed: 6 bad countersinks to none
- In v3 and v3.1 they just touched the rear face. Now they are 3.86 mm wide instead of 3.90. Every published solid reads back valid (`cad/validity.json`).

## What v3.1 repaired

### The thigh screws slipped under shock and side load. Fixed: 0.89 to 1.52
- 14 shoulder screws, 4 mm. The old number was at 290 N·m with friction 0.15. The new one is at 350 N·m with 3,000 N of side load, friction not counted. The load on the worst screw comes out the same by hand; at 290 N·m with 2,000 N it is 2.0 (`analysis/structure/joints.json`, sheet 2). Bearing strengths assumed.

### The shank joint. Fixed: 0.82 to 1.42
- 10 shoulder screws, 6 mm. With the shoulder that a 5 mm shank plate allows, 11.4 mm long, it is 1.42 by hand. With the full depth, which `joints.json` still has, it was 1.51. Hot, the aluminium plate grows 26 µm more than the carrier and pushes on the screws: 1.45 at full depth, so about 1.36 here. That is now the closest joint in the machine.

### The dowels behind ring 2. Fixed: 0.51 to 1.42
- Ten of 4 mm instead of five of 3 mm. The load is the same by hand; 1.72 at 290 N·m (`joints.json`, sheet 3).

### What stops the stator turning when it is hot. Fixed: no number to 25 N·m
- Press 0.125 to 0.145 mm. In steady running the loosest fit still holds 25 N·m, where the motor makes 7.7. In the hottest case we allow (winding 155 °C) it holds only 3.3, and three teeth in the housing stand behind it; they could carry all of it at 105 MPa (`stator_fit_fe.json`, sheet 6). By hand I get 57 N·m at 20 °C; the file says 56.9.

### The output carrier was checked in steel and drawn in aluminium. Fixed: 2.4 to 8.4 µm of lean
- Now computed on the drawn solid, in the metal it is drawn in (`carrier_solid.csv`). It was 10.8 in aluminium. The gear faults above count it. For a while this list blamed the five thin posts and asked for thicker ones. That was wrong: they would take away 7 % (`carrier_posts.csv`, `next-build.md`).

### Ring 1 when it only ever runs. Fixed: 0.86 to 1.09
- Wall 2.4 mm instead of 2.0, pessimistic load factor, no crown. On the normal duty 1.12 to 1.42 (`analysis/gear/rim.csv`).

### Stage 2 needle cages. Fixed: 0.98 to 1.35 at 290 N·m
- A cage 10 mm long instead of 8. By hand 4,028 N on the worst planet against 5,450. The rating is from a search excerpt (`winner_check.json`).

### No drawing said what the furnace does to the rings. Fixed: sheets 3 and 5
- Case depth, stock, order of work and a gate for every ring are on the sheets. The limits are our own; no shop has agreed to them.

### Mass. Fixed: 924 to 997 g
- 76 weights in `cad/out/masses.json` add up to 997.5 g, and so does `parts.csv`. Potting, leads, grease and glue are in it. The motor drive and the leg's screws are not.

### End losses of the short stack, magnets alone. Closed: 0.987
- Two meshes agree to 0.004 %. What is left stands above, under full current.

## The first pass, brought up to date
| # | fault | now | evidence |
|---|---|---|---|
| 1 | Torque allowance too small | fixed | 0.87 usual, 0.83 worst: 147.2 and 140.5 N·m (`duty.json`) |
| 2 | Mass optimistic | fixed for what is drawn | 997.5 g. No drive inside, none named; it must supply 68 A peak per phase |
| 3 | "Record" wording | fixed | README claims no record and says wider machines do better |
| 4 | Cooling assumed | open | 1.5 K/W, see above |
| 5 | No shock case | open | the case exists: hot 329 N·m honest, 286 pessimistic; with a side push 304 and 261; against 290 |
| 6 | design.json missed the target | fixed | 140.5 N·m at 60 A/mm² |
| 7 | Demagnetisation at one temperature | fixed at 100 °C for peak and steady short | lowest 1 % of the magnet at 0.27 and 0.10 T, limit -0.13 (`headline.json`). Sudden short: above |
| 8 | Peak only at low speed | fixed as a published limit | 6.2 rad/s cool on 48 V, 4.5 hot on 39 V, 3.8 with every error against us (`delivered.json`). We had printed 8.3 |
| 9 | Winding may not fit | open | passes the opening on paper; nobody has wound it |
| 10 | End effect a placeholder | closed for the magnets alone | 0.987 |
| 11 | Teaching | fixed in the README | steel curves and gear strengths are still from memory |

## Is 290 N·m enough?
We assumed it: twice the peak. All at running speed, 9.5 rad/s, computed (`frontier/edge/pull.py`), leg assumed:
- foot caught, leg of two ordinary aluminium tubes: 188 N·m. No danger.
- very stiff leg, 50 kN·m/rad with the gears: 355. The second sun dents.
- bare metal end stop: 577. See above.
- 10 cm onto a bare metal foot with the motor holding: 254 to 383. On a rubber sole under 200.
- Motor pushing 100 N·m when the leg stops at 5 rad/s: 199, 287 and 404 in the first three cases.

Nobody we found has measured a real fall.

## Is the gear load factor honest?
Argued, not convenient. Two factors are printed everywhere: honest (crown counted, half the lead tolerance) and pessimistic (no crown). In v3 the tooth spring was too kind; the gear engineer corrected it and all honest numbers fell. For v3.2, hot: ring 1 2.12 and 1.42, ring 2 1.90 and 1.23 on the normal duty (`rim.csv`). Our target is 1.4, so **ring 2 needs its crown**, and with the furnace counted both rings do. The ISO rules behind it are quoted from memory.

## The edge claim (`frontier/edge/RESULT.md`)
It holds inside its own fence: two-stage planetary gears.
- 10 % better in every tooth strength saves 7.7 % of the mass. The flank alone saves 5.5, the root alone nothing. The README gives both.
- I chose again from the 500 lightest of 7,482 makeable motors: 7.7 %. With 10 % more torque from every motor: 2.4. The ranking stands.
- Another kind of gear is another question: a cycloid is 11 % lighter at the same landing and 24 % heavier with the blow its own rotor makes (`RESULT-3.md`).
- Two searches found related papers (arXiv 2506.16356, 2510.05923, 2510.07197) and no such table. I read only extracts. Do not call it new.

## Walking-machine history (`frontier/legs.jsonl`)
16 of 17 quotations match the saved text by machine; the other I confirmed in the paper. I also read Pratt and Williamson 1995 and Meng 2025 myself: words and numbers are right.

## Material values checked
| value | ours | published | verdict |
|---|---|---|---|
| NO20 at 2500 / 5000 / 10000 A/m | 1.47 / 1.58 / 1.70 T | thyssenkrupp minimum 1.48 / 1.59 / 1.69 | fair, slightly cautious |
| NO20 loss, 1 T 400 Hz | 12.0 W/kg | Tata NO20-1200H 12 | agrees |
| CoFe at 1000 A/m | about 2.12 T | VACOFLUX 48, trade article, 2.2 | cautious |
| N52SH Br / Br coefficient | 1.44 T / -0.11 %/K | Arnold 1.44 / -0.12 | 0.6 % high at 80 °C |
| N45UH Br | 1.35 T | [Arnold](https://www.arnoldmagnetics.com/wp-content/uploads/2017/11/N45UH-151021.pdf) 1.35 | agrees |
| CRBS608 mass | 94 g | distributor listing 94 g | agrees |

The steel, cobalt-iron and bearing figures come from search extracts, not from the datasheets themselves. The losses of cobalt-iron were not checked. Pressing the stator raises them; by how much we do not know.

## What I tried to break and could not
- **The headline,** by hand from the motor's own torque: 7.73 N·m x 22.67 x 0.966 x 0.83 = 140.5 N·m, over 997.5 g = 140.8.
- **The torque joints,** by hand, all three, at two loads. The side load and the tilt are in them. I checked the load on the worst screw. How the pressure peaks at the edge of its hole I took from the script.
- **The direction of the taper,** derived again without looking at the first two.
- **The titanium decision.** I looked for what it would spoil: the play of the bearing, the first taper of 10 µm, the pins, the threads. Each was real, and v3.2 answers it or it stands above. The decision held.
- **The field solution:** a second code agreed within 0.5 % on torque for v3 (`validation/second_code.md`). It shares the steel curves, so it does not check them.
- **The allowance for error,** by adding the motor-constant error to the high-current error.
- **The search:** the ten best motors lie within 3 g of each other. More searching will not change the answer.
- **AC loss** in 0.45 mm strands: 0.1 % at 14 rad/s, slot leakage only.
- **Rotor pull:** about 28 N at the worst eccentricity; the gap never closes below 0.238 mm in the tolerance stack.
- **Overlaps in the solids:** none at three rotor angles. The smallest running gap is 0.016 mm, planet 2 to ring 2 (`cad/out/clearance.json`).
- **The ranking of the levers,** by motor choice, gear grid or mass model.

Not reviewed: cost, build times, the page, `remix.py`, the gear and motor history rows. I did not run `check.sh`.
