# Gear model against outside data
`validate.py` -> errors.csv. `fe_tooth.py` -> fe_tooth.csv. `ccx_teeth.py` -> ccx_*.csv. `nitride_ring.py` -> nitride_ring.csv (how far the nitriding furnace moves the rings; a calculation, nothing measured to compare it with). Error = ours/reference - 1.

| check | reference | error |
|---|---|---|
| Shigley ex. 14-4 (AGMA), pinion root / gear root / flank | textbook values; seen only as a garbled scan excerpt, gear value recalled | -6 / +17 / -3 % |
| NASA 28-tooth rig, Hertz at pitch point, 3 loads | published, NTRS 19770025559 | -0.2 % |
| same rig, L10 pitting life vs the ISO line we use | measured | **ISO 2.8 to 7.4 times too long** |
| OH-58C planetary, flanks: sun-planet / planet-ring | published AGMA calculation, NTRS 19830011854 | -8 / -12 % |
| OH-58C planetary, roots | same | +18 to +49 % (tooth thickness unpublished, x = 0 used) |
| OH-58 sun fillet, strain gauges | measured 380 MPa range, NTRS 19920017312 | -4 % (range against our tensile peak: partly luck) |
| our tooth FE, 3 external + 2 internal teeth | second code, three meshes agree | +7 to +20 % (we read high) |
| RAIPAL 3K 22:1 efficiency, forward / backward | measured 0.90 / 0.84, arXiv 2611.04334 | -0.4 % (**calibrated**) / +5.5 % |
| C-QDD cycloid 10:1 backlash | measured 7.0 +/- 1.3 arcmin, arXiv 2410.16591 | -9.5 % (rests on an assumed clearance) |
| K8x11x10 needle cage C / C0 | listed, SKF | -1 / +1 % (**calibrated**) |

Root stress of a single tooth errs on the safe side, flank stress is 3-12 % low, and ISO pitting life is optimistic. That is why flank safety is 1.1 and sun life is also checked on the NASA line.

**Flank contact in CalculiX, sun 2, not converged.** Highest nodal pressure 2828 MPa on the coarse mesh and 2216 on the fine one, against 1834 by Hertz and 1752 by the ISO code: a mesh spike, not a result. The contact half width, 0.065-0.068 mm, agrees with Hertz's 0.064, which supports the hand value (`ccx_flank2_wall2.80.csv`).

**Whole rings are another matter.** ISO treats one tooth. The full-ring model shows the thin rim bending between planets: at the loaded tooth of ring 2 (2.56 mm wall) FE gives 352 MPa against 450 by hand and 716 by ISO, because there the bending pushes the root into compression. Elsewhere the same root sees 579 MPa, and the swing reaches -1137. ISO misses that swing. See `analysis/gear/NOTES.md`.
NASA measured the same thing on the Black Hawk ring gear: strain gauges in the fillets read +400 and -280 MPa against a handbook figure of 330, a swing 2.1 times as large (Oswald 1987, TP-2698, p. 3, opened). Ours is 2.2 times the ISO figure. Different gear, same effect; this is a comparison, not a validation.
The ring sweep was solved with our own solver (`--solver own`) on the mesh CalculiX used. On ring 2 at 2.56 mm the two agree within 2 MPa.

Missing: no robot reducer with published tooth numbers, face width **and** tested rating was found. The full-geometry checks are one helicopter planetary and one test-rig gear pair; the robot actuators check only efficiency and backlash.
