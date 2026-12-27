# The dense model, its leg, and what is still wrong with both

This folder holds a second, much denser drawing of the same knee, with a leg round it: 9,188 closed solids, 4,440 of them inside the can. Every file has one builder and makes one group of parts.

**Start here:** `bash crew/run.sh` rebuilds every subsystem from its own file into `crew/out/` (not in git), saws the cutaway and counts. `blender -b -P crew/shoot.py -- --shot hero --w 900 --spp 16 --out x.jpg` takes the pictures. `python crew/look.py <names> --cut` shows anything without Blender; `python crew/check.py <name>` finds overlaps and parts that touch nothing.

| File | What |
|---|---|
| `crew/layout.py` | every axis, joint face, bolt circle, port, material; what each group must hold (`SUBS`), what an outside reader saw missing (`FIX`) |
| `crew/kit.py` | closed solids fast: true threads, screws, bearings, springs, wires, lettering, placements |
| `crew/<name>.py` | one subsystem each, one owner each |
| `crew/LOOK.md` | what real hardware looks like, with sources |

**Rules that worked:** one file per person; the layout is the only place where two people meet; rough and whole first, dense later; every part a closed solid with a job; a helper who built nothing names the five worst things each round.

**What is ours and what is dressing.** The actuator's dimensions, gears, magnets, windings, screws and bearings are those of design v3.2 (`cad/`, `design.json`, `parts.csv`), calculated, never built. Circuit boards, drives, thigh, shin, ankle, foot, harness and bench props are designed for the picture: plausible, not calculated. `crew/` adds details (chamfers, labels, seals, lacing, cable) that `parts.csv` does not weigh.

## Weakest first
1. **The weight and strength sums do not know the new details.** Pockets, ribs, seals, inserts, washers and a longer sun shaft were added for truth of appearance. Either put them into `cad/actuator.py`, `parts.csv` and the checks, or take them out again. Until then 997 g and 141 N·m/kg belong to the plain CAD of v3.2, and the caption says so.
2. **Fits are only partly proven.** `crew/check.py` tests one placement of each part and gave up on many for lack of processor time. Run it for one name against one or two neighbours at a time and raise `budget`. Each builder's known collisions are in the list below.
3. **Pictures still owed:** exploded view, four close-ups (gears, windings, board, bearing), big cutaway, big whole leg. The shots exist by name in `crew/shoot.py`; the four outsider notes per picture are in `renders/rounds/NOTES.md`.
4. **Leg:** boards show bare green, the ankle is too shiny, the foot has never been judged by an outsider; nothing in the leg is calculated.
5. **One serial number.** Housing says K04-0001, the output and the bench plate 04-0017. Printed ratings on the boards and the temperature strip are placeholders.
6. **The page still opens on the earlier picture.** `page/build.mjs` packs `renders/hero.jpg` and `renders/hero-phone.jpg`; the caption in `page/src/sheet.html` and the alt text describe the old one, and white letters need a dark corner: try the knee picture, which is dark at the left. Then `node page/build.mjs --publish`.
7. **A film** has not been started. Outer race of the rear bearing stands still, the angle magnet turns with the output, all other ratios are in `design.json`.
8. **No builder has seen a photograph of the real thing.** The notes of an outside reader stand in for that.

## Group by group, weakest first, in the words of the builders

**cover** (1,228 pieces). Never seen with `--cut`: the four copper layers of the board and the insides of two chips on the saw planes. Housing's retaining compound at the rear of the stator runs 2.1 mm3 into the six cover tabs: housing should cut it there. Wave spring behind the rear bearing: `parts.csv` has only one, in carrier 1; two would let the rotor float: decide. Outside pockets only 0.4 deep. Codes and chip values are invented patterns.

**power** (1,137). Ankle drive and communications boards show bare green: 84 small parts of the 170 planned, no copper tracks. Printed values (40 A, 0.5 mΩ, 1000 µF, R001) are placeholders, only 48 V is ours. Some loom wires cut 1 to 2.5 mm3 into each other. Fit check incomplete.

**shin** (237). Fit against the neighbours not proven: run `check.py shin`; look first at the loom saddles, the branch boot at y -193 and the cable guide at y -338, 1 to 2 mm from the ankle actuators. Plate top is now z 63.4 (layout says 62). Not seen: back, underside. Missing: scuffs, fillets where the rod lugs meet the box, a rubber stop in the ankle fork.

**bench** (191). Props never looked at after the last change; the cloth has no weave. "No 04-0017" on the shank plate reads upside down from the front. The 14 thigh screws still have tall heads and three repeated paint stripes: treat them like the ten shank screws. Second actuator on V-blocks (`bench.SIDE`) never seen in a picture.

**stage1** (153). Grease smears on the carrier rim look like orange dashes: delete the line `sm += rim(...)`. Rear pin numbers run into the pin holes. Fits not checked since the last changes: `check.py stage1 --with stage2,rotor,output`. Departures from the CAD: sun shaft 1.35 mm longer for a retaining ring, shallow panels and punch-out holes in the carrier: no strength check. **Found a real fault in `cad/actuator.py`:** the hub ring of carrier 1 is fused on after the front pin holes are cut and overlaps each pin by 9.75 mm3 (see `../faults.md`).

**stage2** (243). Fits unchecked since 05:25: first look at grease shield and snap ring in the sun bore (z 41.6 to 42.4), only 0.35 mm from the centre tube. Grease looks like even strips: vary `A, B0, B1` in `wedges()`. The threads of grease between flanks for the close-up exist only in the older version. 50 needles are right (the CAD's 60 solids are 50 needles and 10 cage rings). Missing: contact bands on the flanks, wear.

**rotor** (502). Fits last tested 05:28. Departures: magnets 0.14 mm shorter at each end for glass bands; end ring, snap ring, shim and slugs are not in `parts.csv`. Never seen close up in a real render: magnets, iron and web all look the same light grey, sawn magnets must be darker. For the film: outer bearing ring stands still, the angle magnet turns with the output.

**stator** (1,833). `check.py stator` never ran. Some strands still bite into each other by up to 0.11 mm (243 deg, front, r 32.8 and 34.7): put the span test inside `settle()`. Winding posts blocky; varnish between coils a plain strip; six different coils only. `stator_cut` is turned 3 degrees for the saw: a view, never call it the assembled angle, and use it with the lead rings off.

**housing** (76). Fits mostly unchecked (one of 64 sampled parts): run `check.py housing --with cover,stator`, then `output,thigh`, then `fixture`. Known: retaining compound 2.2 mm3 and grommet 1.3 mm3 into the wall. **Not in the engineering CAD, weight and strength not recalculated:** pockets between the ears, webs, seven cooling ribs, spanner flats, vent, earth screw, an O-ring groove that leaves 0.42 mm of wall. The 997 g on the data plate is the figure of the old CAD. The temperature strip (82 to 116 °C) is invented: remove it or give it a source. Rim counts 0 to 330 degrees, the flange counts plus and minus: make them one. Bearing seat and bores still black: they should be bare metal. 277,000 triangles: thin out the wall.

**output** (254). Last save never looked at by its builder. 54 rollers leave 0.148 mm between them, not touching as LOOK.md says. Serial number here and in `bench.py` is 04-0017, on the housing K04-0001: make them one. Not in `parts.csv`, weight or strength: dust lip, spigot O-ring, two 2 mm dowels, shim, second bush, tube seal, thread inserts (holes 5.8 instead of 5.0). Grease on the race lips too even.

**drive** (2,019). Last patch (lead ends in the phase lugs, signal cores, regulator moved) never looked at: `look.py drive --az 178 --el 20 --up y --zoom 3.6 --at 0,112,8`; the version before is not in the repository. Finned lid is the plainest area; parts under it are few. Fuse, capacitor and shunt values are placeholders, only 48 V is ours. 159 pieces untested for fit.

**ankle** (556). Windings in the opened actuator show only as a thin edge: change the saw angles `A0`, `A1` at the top of the file. Connector boxes and caps still plain blocks. Overlaps left: cross piece on the shin's axle 6.3 mm3 (press fit), a harness tie in the bearing housing 3.5, rod-end liner on the foot's ball 3.4, top pin in the bush 2.6, ankle cables in the back shells 1.9. Motor size, 6 mm lead and 28 mm stroke are assumed, and the plate prints them. Dead `X if False else Y` branches to clean out.
