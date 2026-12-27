# CAD of the knee actuator

`python cad/actuator.py` rebuilds every solid from `design.json` in about three minutes on a busy machine.

| run | gives |
|---|---|
| `actuator.py` (`--quick`: no STEP, no drawings) | `out/actuator.step`, `out/parts/*.step`, `out/masses.json`, `out/page.glb`, `out/section.png`, `out/drawings/` |
| `drawings.py` | redraws the nine A3 sheets from the last build |
| `check.py` | `out/clearance.json`: overlaps and smallest gaps at three rotor angles |
| `tables.py` | `parts.csv` and `build.json`; stops if any CAD part has no row |
| `validity.py` | `validity.json`: the CAD kernel's own test on every STEP file, read back in |
| `test_params.py` | `test_params.json`: every main dimension moved by 10 % each way |
| `../analysis/structure/load_path.py`, `housing_fe.py` | hand calculation and finite elements of the load path |
| `../analysis/structure/stator_fit_fe.py` | contact finite elements of the stator shrink fit; sheet 6 reads its result |
| `../analysis/structure/joints.py`, `pins.py`, `hot_fits.py` | shear path at every torque joint, planet pins, steel seats in aluminium hot and cold. `Layout` sizes the joints with the first one |

`KNEE_DESIGN` picks another design file, `KNEE_CAD_OUT` another output folder. `Layout(design).problems()` says what does not fit, without building anything.

## How it goes together
Rear to front: cover with the sensor board, rotor web, motor with stage 1 inside the rotor, bulkhead, stage 2, output bearing, output flange.

- **One housing, one datum.** The bulkhead is part of the housing. The output-bearing bore, the ring-2 pilot and the carrier-bearing seat are bored in one clamping. The stator bore is cut last, from the rear, to the measured stack.
- **Ring gear walls** are `gear.stages[i].rim_mm` in `design.json`: steel outside the tooth roots.
- **Knee load path.** Shank, carrier 2, output bearing, housing shell, thigh screws. Ring 2 carries torque only: its reaction goes through the neck and bulkhead into the same thigh screws, so the front shell never sees torque.
- **Rotor** runs on two bearings with the magnets between them: one in the rear cover, one inside carrier 1. A wave spring removes their play.
- **Carrier 1** has one bearing, in the bulkhead. Its far end, sun 2, is centred by the stage-2 planets.
- **Stator.** Shrunk into the housing, 0.125 to 0.145 mm on diameter at 20 C. Three teeth on a stop ring at its front end sit in notches of the first six sheets and would carry the motor torque if the fit were ever lost. Tabs on the cover stand behind it. The compound only fills the gap.
- **The stator bore is never ground.** The stack is wire-cut bore and outside in one setting, wound on the bench, then shrunk in. After potting nothing is machined.
- **The slits between the magnets are filled with epoxy.** Left empty, they make the rotor ring almost as soft as its bare steel: its oval note is then computed at 1,172 to 1,213 Hz, which the motor excites at 9.0 to 9.3 rad/s of knee speed, inside running. Filled, it is 2,750 to 3,517 Hz and is never reached (`analysis/vibration/rotor_ring.py`; glue stiffness assumed). A tap test before balancing tells the two apart.
- **The stage-2 planets have a rear end.** Both flanks are 8 um thicker there than at the front, on top of the 5 um crown, because the pins lean about 8 um under load in the titanium carrier (gear engineer, FE of this solid). A laser dot marks the rear face; all five dots face the motor. The solids are drawn without crown and taper.
- **Gauge wires run outside** the housing, between two low ribs, not in a groove inside it.
- **Torque never relies on friction.** Thigh and shank use shoulder screws, ring 2 has ten 4 mm dowels, ring 1 its ten countersunk screws. Sheet 2 has the safeties and the assumed strengths.
- **No axial screws at the outside**, because a 76 mm bearing inside 80 mm leaves 2 mm. The cover is held by radial screws, the output bearing by a threaded ring, the thigh link by radial screws.
- **Two angles, one board.** The rotor ring faces the board. The output angle comes back through both hollow suns on a 4 mm tube.

## Steel seats in aluminium, cold and hot
Aluminium grows more than steel, so a fit that is right on the bench can be loose in a warm knee. Press on diameter in micrometres; minus is play. Computed by hand formula in `analysis/structure/hot_fits.py`; the bands are my choice.

| seat | size, mm | 20 C | 90 C | -20 C | what holds it when loose |
|---|---|---|---|---|---|
| output bearing in housing | 76 | +55 to +65 | -8.3 to +1.7 | +91.2 to +101.2 | loose above about 81 C; still clamped along the axis between the housing shoulder and the lock ring |
| output bearing on carrier 2 | 60 | +5 to +12 | -7.2 to -0.2 | +12 to +19 | light press to centre it; hot, the output flange holds it, if the carrier face lies below the ring (sheet 4) |
| carrier 1 bearing in bulkhead | 27 | +2 to +10 | -20.5 to -12.5 | +14.9 to +22.9 | C3 play; Loctite 641 against creep; a full press would lock the bearing |
| rear rotor bearing in cover | 15 | 0 to +8 | -12.5 to -4.5 | +7.1 to +15.1 | Loctite 641; the wave spring takes the play |
| planet pins in carrier 2 | 10 | +8 to +16 | +10 to +18 | +6.8 to +14.8 | stays pressed |
| ring 2 dowels in bulkhead | 4 | 0 to +6 | -3.3 to +2.7 | +1.9 to +7.9 | 10 dowels round the ring keep it central |
| ring 2 pilot in bulkhead | 65.73 | -49 to 0 | -103.8 to -54.8 | -17.7 to +31.3 | dowels and clamped face hold the centre, not the pilot |
| ring 1 seat in bulkhead | 49.25 | -41 to 0 | -82 to -41 | -17.6 to +23.4 | clamped face and countersinks hold the centre; a press would bend the teeth |
| rotor web on sun shaft | 19 | +22 to +34 | +6.2 to +18.2 | +31 to +43 | stays pressed |

The two small ball bearings that let go are thin, and a press that survives 90 C would lock them when cold. The ring pilots are left loose because a press there would bend the teeth; dowels, countersinks and the clamped faces hold the rings central.

**The output bearing is a compromise.** Its two seats take up to 38 um of its play, so a tight press makes the knee stiff to push back and a loose one lets it rock. We chose 55 to 65 um outside and 5 to 12 um inside. With 10 to 15 um of play on arrival that leaves -14 to +4 um at 20 C, where minus means squeezed rollers. In frost, at -20 C, the tightest pair allowed needs about 4.9 N·m to turn by hand, against 2.5 at 20 C. Above about 81 C at the housing the outer press can be gone. Hours of squatting (70 C) or running (91 C) are steady states to compare with that. The lock ring still sits in front of it, but cannot hold it central by friction (`hot_fits.json`, `output_bearing_clamp`). So count on it shifting up to 4 um on radius at 90 C.

## Four mistakes worth knowing
- **The rear pin holes of carrier 2 were open on their inner side**, in version 3 too. The plate began at radius 15.3 mm and the pins reached in to 14.4. The strength model had closed holes, so it could not show the fault; the drawn section did. The plate now begins at 12.9.
- **The front plate of carrier 2 was pocketed to 1.3 mm** between its bosses, while the sheet said 3. The gear engineer loaded the real solid and found that the pins lean 11.6 um over the gear face, where the gear model had 4.7, so that sun 2 would dent at 261 N·m, below the 290 N·m shock. The plate is now a full 3.0 mm. In v3.1 the pins still leaned 10 to 11 um; the titanium carrier of v3.2 brings it to about 8. The planets are ground with a taper to match.
- **Long key pins on the stator joint line are wrong here**, though most people would draw them. The pin hole cuts the 1.2 mm yoke, the ring bends there under the press, and the bore goes out of round, highest to lowest, by 110 um on radius in a 353 um air gap. A wire groove inside the housing does the same (61 um). The short teeth used instead cost about 7.5 um; that figure is scaled by length from a plane model, not solved in 3D. The first, coarser meshes gave 1.7 um: a thin yoke needs small elements before its bending is right.
- **The five 3 mm dowels of version 3 at ring 2 were too weak**: without friction they reached a safety of only 0.51 at 350 N·m, and nobody had seen it.

## Getting the rotor in
The magnets pull it in along the axis and to whichever side is nearer (`build.json`, `pull_force`). The front is still open at that step. A plug in the output-bearing bore holds a ground 6 mm mandrel, which passes through the hollow sun shaft and into a plate on the rear face. A screw lowers the rotor along it. The mandrel comes out only after the rear cover holds the shaft. Its sag under the worst pull is in `analysis/structure/load_path.json`.

## Choices where I departed from the brief
- Carrier 2 is Ti-6Al-4V, not aluminium: 28 g more, but stiffer, so the planet pins lean less. Nothing about it was measured. Its pin holes are shot-peened and then honed: rubbing cost polished Ti-6Al-4V 70 % of its fatigue strength in one test (Lockheed 1972, archive.org DTIC_AD0743515) and peened Ti-6Al-4V nothing in another (GE 1971, DTIC_AD0753412). Our stress sums do not count on the peening.
- All 7075 is T7351, not T6. The shrink fit keeps the housing in tension for good, and T6 can crack slowly under lasting tension in damp air. T7351 yields at 386 MPa at least (supplier table, seen as a search excerpt).
- The bulkhead is one piece with the housing, not a separate plate.
- Walls are 1.2 mm where the finite elements show low stress.

## For the next build
- **Not the posts.** We first wanted thicker posts in carrier 2, outer radius between the plates 26.44 to 28.5 mm. The gear engineer computed what that buys: 10.2 µm of pin lean instead of 11.0 in aluminium, for 4 g. Not worth it. See `next-build.md`.

## Weak points
- **Mass** is above the 880 g target, and no motor drive is inside. See `out/masses.json`.
- **Nothing has been built.** Masses are CAD volume times density, or catalogue figures.
- **Output bearing and needle ratings** come from search excerpts or show no static rating. The needle contact stress on sheet 7 assumes how many needles the cage holds.
- **The aluminium shank plate sits on a titanium carrier.** At 90 C it grows 26 um more on radius and pushes each shoulder screw outward with about 744 N. That takes the joint from 1.51 to 1.45 (computed by hand). Slots along the radius would free it but cost more: 1.29. So the plate keeps round holes. The leg's shoulder screws must end just short of the bottom of their holes, 7.9 mm long at the thigh and 11.4 at the shank for 5 mm plates; that takes the two joints to 1.51 and 1.42.
- **The inner ring of the output bearing** loses its press on the titanium before 90 C. From there only the output flange holds it, and only if the carrier's front face lies 0.02 to 0.04 mm below the ring. The solid has it at 0.03. Until 04:17 UTC on 24 December the solid had it 0.02 above. The clamp was not computed in detail.
- **The rear pin holes of carrier 2 end in a small shoulder**, so a hone cannot run through them. They need a relief groove at the bottom or a short-stroke hone; neither is drawn.
- **Planet play** is 0.016 to 0.020 mm at the tightest point in the CAD. That leaves little for tooth error and heat.
- **Joint strengths** use assumed bearing yields and an assumed 0.7 load sharing. The closest is ring 2, at 1.42.
- **We do not know that the bought output bearing turns freely once it is pressed in.** No maker's table for it was opened. By hand formula the tightest case drags about 2.5 N·m at 20 C and 4.9 at -20 C. The build therefore stops for a check by hand before any gear goes in: more than 4 N·m, stop.
- **The stator squeeze** costs about 1.9 % of peak torque (`analysis/em/squeeze.py`).
- **Grease** can creep past the rotor web into the air gap. There is no seal there.
- **The iron yields at the roots of the three stop notches.** The plane model gives about 590 MPa there at the middle of the fit, above what annealed cobalt-iron holds. It overstates it, because the notches are only 1.2 mm long and the sheets behind them are whole. Not solved in 3D.
- **Every published STEP file is read back in and passes the CAD kernel's validity test** (`validity.py`, `validity.json`). At first the housing failed, in version 3 too: six countersinks touched its rear face in one point each. Their mouths are now 3.86 mm instead of 3.90.
- **Parameter test:** not passed. Only three of the 17 cases were run on version 3.1, and all three failed. Two had an invalid housing, probably from the countersinks above. A second run after the cure was stopped before any case had finished, so nobody knows whether they pass now. With the stage 1 module 10 % larger the layout also says that it does not fit. With the stage 2 module 10 % larger a join of two solids loses material and the build stops.
- **Highest housing stress** sits in a sharp corner and still grows as the mesh gets finer; seat movement does not.
- **Assembly times** in `build.json` are guesses.
