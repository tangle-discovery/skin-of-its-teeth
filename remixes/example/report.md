# my-ankle: All 45 checks pass

60 N·m peak in 70 x 60 mm, 12 rad/s with no load on 48 V, for a 35 kg robot.

Motor: 30 slots, 32 poles, halbach N48UH magnets, CoFe stator, stack 13.4 mm, 66.9 mm across. Gears: 19/30/80 x3 then 20/22/65 x5, 22.14 to 1. 659 g, 70.0 x 50.9 mm.

Made with the rules, tables and CAD of our own machine at version v3, on 2026-12-24.

Search: 1498 archive motors scaled, 86 solved again for this envelope (0 did not converge). Scaling law checked on one motor: torque off by 0.14%.

**By today's rules this machine would FAIL.** We later learned that the housing squeezes the stator and that the published iron table is poorer than our own curve; together they cost about 2.7% of the torque. That leaves about 58.5 N·m at our worst error, where 60 is wanted. Its solids were never read back in by the CAD kernel, and they are not in this folder. The report below is unchanged and follows the rules of v3.

How this example was made. The request was `python remix.py --torque 60 --diameter 70 --length 60 --speed 12 --mass-robot 35 --out my-ankle`, with the rules and CAD of our design v3 (24 December 2026). It took three passes, not one: the first gears failed the shock check and were sized again, then the coils touched the stator by 0.4 mm3 and one line of the CAD was repaired. Both repairs are in the tool now. The time table below is the last pass only.

One thing to know about the gears. The v3 output carrier has thin pockets, and on our own machine they let the planet pins lean 11.6 um. This machine loads its pins 0.46 times as hard, which scales to 5.4 um; the checks used 5.6. That is scaling, not a solution for this carrier. If the lean were 8 um, the landing check of stage 2 would fall to 0.98 and fail.

## Every check

| | Check | Value | Limit | Unit | From |
|---|---|---|---|---|---|
| PASS | Size: Parts weighed in another metal than the parts list says | 0 | 0 | parts | check_materials.py: 51 weights and 0 stiffnesses compared with parts.csv, 0 mismatched. Not compared: encoder, ring.rotor, coilA, coilB, coilC, rbrg.in, rbrg.out, rbrg.balls, rbrg2.in, rbrg2.out, cbrg.in, cbrg.out, gauge |
| PASS | Torque: Peak torque at 60 A/mm2 and the worst blind error (x0.83) | 60.1 | 60 | N·m | analysis/thermal/duty.py |
| PASS | Torque: Same at the median blind error (x0.87) | 63 | 60 | N·m | analysis/thermal/duty.py |
| PASS | Torque: Torque change on a mesh 0.7 as coarse | 0.102 | within 3 | % | remix_checks.py magnets() |
| PASS | Magnets: Lowest flux density in the magnets at peak current, 100 C | 0.284 | -0.099 | T | remix_checks.py magnets(); knee from the grade minimum, analysis/search/system.py |
| PASS | Magnets: Lowest flux density with all phases shorted at speed, 100 C | 0.139 | -0.099 | T | remix_checks.py settle(), same method as analysis/search/finalize.py |
| PASS | Heat: Walking, winding, for ever | 35.8 | 155 | C | analysis/thermal/duty.py; housing to thigh 1.5 K/W is assumed |
| PASS | Heat: Walking, magnets, for ever | 35 | 100 | C | analysis/thermal/duty.py |
| PASS | Heat: Squatting, winding, for ever | 83.8 | 155 | C | analysis/thermal/duty.py; housing to thigh 1.5 K/W is assumed |
| PASS | Heat: Squatting, magnets, for ever | 76.6 | 100 | C | analysis/thermal/duty.py |
| info | Heat: Running, winding, for ever (not required) | 99.6 | 155 | C | analysis/thermal/duty.py |
| PASS | Heat: Peak 60 N·m held from settled walking until 155 C | 25.4 | 3 | s | analysis/thermal/duty.py peak_hold |
| PASS | Heat: Same 60 N·m held if our worst torque error (x0.83) is the true one | 20.1 | 3 | s | analysis/thermal/duty.py worst_case_140 (named after our machine, computed for this torque) |
| info | Torque: Current for the peak at the worst torque error | 24.9 | - | A | analysis/thermal/duty.py worst_case_140 |
| info | Heat: Torque it can hold for ever at stall, winding 125 C | 25.4 | - | N·m | analysis/thermal/duty.py |
| info | Torque: Current for the peak | 23.6 | - | A | analysis/thermal/duty.py; size the drive for this |
| PASS | Speed: No-load joint speed on 48 V | 12.2 | 12 | rad/s | analysis/thermal/duty.py; whole turns, so within 10% is accepted |
| info | Speed: Full torque up to this joint speed | 7 | - | rad/s | analysis/em/drive.py, winding at 100 C, with field weakening |
| PASS | Speed: Share of the torque-speed envelope used in walking | 0.346 | 1 |  | analysis/em/drive.py against analysis/thermal/gait.py |
| PASS | Speed: Share of the torque-speed envelope used in squatting | 0.536 | 1 |  | analysis/em/drive.py against analysis/thermal/gait.py |
| PASS | Winding: Copper fill with round wire that passes the slot opening | 0.453 | 0.418 |  | analysis/em/drive.py: 12 turns, 2 strands of 0.45 mm |
| PASS | Gears: Stage 1, tooth root at peak, highest stress 527 MPa | 2.55 | 1.4 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 1, tooth flank at peak | 1.55 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 1, tooth root over 10 million cycles | 2.07 | 1.4 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 1, tooth flank over 10 million cycles | 1.16 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Bearings: Stage 1, planet needles at peak | 7.11 | 1.5 | static safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Bearings: Stage 1, planet needles, life over need | 934 | 1 | x | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 1, one landing at twice the peak (120 N·m) | 1.19 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 2, tooth root at peak, highest stress 624 MPa | 2.18 | 1.4 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 2, tooth flank at peak | 1.39 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 2, tooth root over 10 million cycles | 1.97 | 1.4 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 2, tooth flank over 10 million cycles | 1.16 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Bearings: Stage 2, planet needles at peak | 2.51 | 1.5 | static safety | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Bearings: Stage 2, planet needles, life over need | 128 | 1 | x | analysis/gear/winner_check.py, ISO 6336 method |
| PASS | Gears: Stage 2, one landing at twice the peak (120 N·m) | 1.05 | 1 | safety | analysis/gear/winner_check.py, ISO 6336 method |
| info | Tolerances: Lost motion at the output, median | 13.9 | - | arcmin | analysis/gear/winner_check.py, ISO 6336 method; worst 8.0 to 19.8 |
| PASS | Gears: Ring 1, wall 1.8 mm, bending fatigue at the root as planets pass | 1.57 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| PASS | Gears: Ring 1, same, one landing at twice the peak | 1.87 | 1 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| info | Gears: Ring 1, fatigue if it only ever runs (1.4 wanted, not required) | 1.2 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| info | Gears: Ring 1, fatigue with the pessimistic load share | 0.960 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| PASS | Gears: Ring 2, wall 2.6 mm, bending fatigue at the root as planets pass | 1.74 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| PASS | Gears: Ring 2, same, one landing at twice the peak | 2.09 | 1 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| info | Gears: Ring 2, fatigue if it only ever runs (1.4 wanted, not required) | 1.33 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| info | Gears: Ring 2, fatigue with the pessimistic load share | 1.31 | 1.4 | safety | analysis/gear/rim.py: ring theory with two factors fitted to six finite-element points of one 80 mm machine; within 6% on three rings it was not fitted to; carrier lean taken from our machine, not solved for this one |
| PASS | Bearings: Output bearing, rated peak: 1167 N and 35 N·m of tilt | 4.13 | 1.5 | static safety | analysis/gear/bearing.py, CRBS 508 V UU |
| PASS | Bearings: Output bearing, shock x2: 2333 N and 70 N·m of tilt | 2.06 | 1 | static safety | analysis/gear/bearing.py, CRBS 508 V UU |
| PASS | Tolerances: Air gap left, everything at its worst | 0.257 | 0.050 | mm | tolerances/stack.py, assumed shop tolerances |
| PASS | Tolerances: Air gap left, 1 in 740 machines | 0.318 | 0.100 | mm | tolerances/stack.py, assumed shop tolerances |
| PASS | Tolerances: Cogging at the joint, peak to peak, 95% of machines | 1.3 | 3 | % of peak torque | tolerances/stack.py, assumed shop tolerances; magnets +-1% (sigma) |
| info | Tolerances: Side pull on a rotor off centre by the worst stack | 23.7 | - | N | tolerances/stack.py, assumed shop tolerances |
| PASS | Size: Outside diameter | 70 | 70 | mm | cad/actuator.py |
| PASS | Size: Length | 50.9 | 60 | mm | cad/actuator.py |
| info | Size: Mass, every part | 659 | - | g | cad/actuator.py, volumes x density, bought parts at catalogue mass |
| info | Size: Peak torque per kilogram, at the worst blind error | 91 | - | N·m/kg | cad/actuator.py; peak for the seconds listed under Heat |
| PASS | Size: CAD mass against the quick estimate of the search | 4.06 | within 15 | % | cad/actuator.py and analysis/search/system.py |
| PASS | Size: Housing solid built whole: its diameter in the CAD mesh | 70 | 66.9 | mm | cad/actuator.py page.glb |
| info | Size: Parts checked with a mesh 1 to 3% off in volume | 3 | - | parts | cad/check.py: cbrg.in, rbrg.balls, rbrg2.in; small round bearing parts, coarse facets |
| PASS | Size: Parts left out of the interference check | 0 | 0 | parts | cad/check.py: none |
| PASS | Size: Parts that cut into each other, three rotor angles | 0 | 0 | pairs | cad/check.py: none |

## Files

- [drawings/general-arrangement.svg](drawings/general-arrangement.svg)
- [drawings/general-arrangement.pdf](drawings/general-arrangement.pdf)
- [drawings/motor-section.svg](drawings/motor-section.svg)
- [drawings/motor-section.pdf](drawings/motor-section.pdf)
- [drawings/gears.svg](drawings/gears.svg)
- [drawings/gears.pdf](drawings/gears.pdf)
- [page.html](page.html)
- [design.json](design.json)
- [data/parts.csv](data/parts.csv)
- [data/build.json](data/build.json)
- [gears.csv](gears.csv)
- cad/actuator.step (not kept here: run the command to make it)
- cad/page.glb (not kept here: run the command to make it)
- [cad/masses.json](cad/masses.json)
- cad/section.png (not kept here: run the command to make it)
- cad/drawings/knee_actuator.pdf (not kept here: run the command to make it)
- [checks.json](checks.json)

## What this does not check

Computed only: nothing here has been built. The duty is a human knee walking and squatting, scaled by robot mass, whatever joint you are making. Not covered: housing stress, screw slip beyond the CAD layout rule, the drive electronics, cost. Texts in parts.csv and build.json were written for the 80 mm machine; masses, counts and names of bought parts are of this machine. Bearing ratings marked assumed need the maker's sheet.

## Time

| Step | Clock, min | Processor, min |
|---|---|---|
| motor search | 0.0 | 0.0 |
| choice | 0.0 | 0.0 |
| gears checked | 0.2 | 0.0 |
| tolerances | 1.9 | 0.3 |
| bearing | 0.1 | 0.0 |
| heat and torque | 1.9 | 0.2 |
| drive and winding | 1.0 | 0.1 |
| magnets | 0.9 | 0.1 |
| cad and overlap check | 9.0 | 1.8 |
| heat and torque | 1.5 | 0.2 |
| drive and winding | 0.5 | 0.1 |
| magnets | 0.5 | 0.1 |
| parts list | 0.0 | 0.0 |
| materials | 0.0 | 0.0 |
| drawings | 0.6 | 0.1 |
| page | 1.4 | 0.2 |
| total | 19.6 | 2.9 |

8 cores seen, load average 191. On an idle computer the clock time of every step but the search approaches its processor time.
