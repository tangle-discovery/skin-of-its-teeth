# Reducer: what was computed, by hand and by code

Design v3.2: i = (20+85)(22+73)/(20·22) = 22.67. Stage 1: 20/32/85, module 0.5, face 11.5 mm, 3 planets, ring wall 2.4 mm. Stage 2: 22/25/73, module 0.8, face 10.5 mm, 5 planets, ring wall 2.8 mm.
Crown 5 µm on the planets only, suns straight. Stage-2 planet teeth also 8 µm thicker per flank at the rear end. Carrier 1 steel, carrier 2 titanium (Ti-6Al-4V, annealed).
Gear mass 386 g by this model, which counts both carriers in steel. The CAD weighs the real parts.

Peak 145 N·m, shock 290 N·m once (**assumed**, 2 x peak). Duty: 1e7 cycles, half walking strides, half squats, plus 1 % of travel running (`analysis/thermal/gait.py`).
Unless marked, numbers are computed. "Honest" and "pessimistic" are two ways to spread the load along a tooth; both are explained under *Thin rings*.

| to rebuild | run |
|---|---|
| every ratio | `run_pareto.py [--torque 60 --od 60 --out DIR]` |
| one gear set in full | `winner.py`, then `winner_check.py`, both `--design ../../design.json` or `--ratio 27` |
| ring walls | `../../validation/gear/ccx_teeth.py --part ring --stage 1`, then `rim.py --design ...` |
| lean of the planet pins on the CAD's own solid | `carrier_solid.py ../../design.json ../../cad/out/parts/stage2.carrier.step` |
| the same with plain plates, pin holes, bearing | `carrier_fe.py ../../design.json 2`, `pin_hole.py`, `bearing.py`, `bearing_press.py [--ti]` |
| wider posts on carrier 2 | `carrier_posts.py ../../design.json` |
| the sun that tilts when hot | `sun_tilt.py --design ...` |
| what gives first | `first_to_give.py --design ...` |
| the nitriding furnace | `../../validation/gear/nitride_ring.py --ring 1 --case .12` |

Tried at 60 N·m in 60 mm and 220 N·m in 100 mm: both give complete sets on paper.

## Which architecture
Lightest found, grams, and mm beside the motor (9 mm of that is the output bearing).

| ratio near | nested two-stage | cycloid, 2 discs | Wolfrom 3K | stepped planet |
|---|---|---|---|---|
| 10 | 254 g, 21 mm | 275 g, 24 mm | none | 408 g, 40 mm |
| 15 | 285 g, 23 mm | 272 g, 24 mm | 549 g, 54 mm | 619 g, 59 mm |
| 20 | 314 g, 23 mm | 267 g, 26 mm | 443 g, 45 mm | none |
| 25 | 367 g, 23 mm | 268 g, 24 mm | 436 g, 41 mm | none |
| 30 | 417 g, 24 mm | 274 g, 24 mm | 446 g, 41 mm | none |

The two-stage column was sized just before a last rule was added (root fillets must fit between ring teeth), so it can move by a few grams; pareto.csv is current. These masses do not include the thicker ring walls below.

**One constant in that search was wrong.** It let the planet pins lean 4.0 µm at peak, a figure from a steel stage-2 carrier with plain plates. The drawn one gives 9.3 in titanium (11.7 in aluminium), of which a taper on the planets takes back 8. Repeating the search from 20:1 to 25:1 with 5.6 for both stages picked the same teeth at all five ratios, with faces 0.5 to 1 mm wider and 21 to 26 g more. So up to 5.6 it shaped the masses, not the choice; we did not repeat it higher. `gears.py` still searches with 4.0; the checks of v3.2 do not.

**The cycloid is lighter on paper from about 14:1 up. Not chosen because** its efficiency (0.85) is assumed, not computed, and its model leaves out shock, misalignment and eccentric-bearing life under them, all of which the planetary set pays for. The one measured cycloid actuator we compared with loses more: 82 % electrical to mechanical at 10:1. With those costs included it could still win.

- The Wolfrom result leans on our misalignment and ring-rim rules. A laxer first version gave about 190 g.
- A single stage stops near 6:1 in this envelope.
- Strain wave: nothing fits, by search excerpts of Harmonic Drive catalogues (CSG-20-50: 73 N·m repeated, 127 momentary; CSG-25-50: 127 / 242, about 107-110 mm unit). The catalogues did not open, so this is **not checked**.

## Hand calculation at 15, 20, 25, 30 (`detail.json`)
F = Kγ T / (i n r_sun); Hertz = 0.418 √(F K E / (cos20 b ρ)) at the pitch point; root = 2.75 F K / (b m), 2.75 from our tooth FE. K is the pessimistic load factor. Ring-1 radius up to 24 mm. These are rows as the search left them, before v3.1's changes.

| i | stage | sun/planet/ring, planets | m, b, a mm | F N, K | Hertz MPa hand / code | sun root MPa hand / code | SH, SF fatigue | SH, SF at 145 | mass |
|---|---|---|---|---|---|---|---|---|---|
| 15.45 | 1 | 23/31/85, 3 | 0.5, 11, 13.70 | 612, 2.17 | 1910 / 1760 | 663 / 727 | 1.13, 2.21 | 1.69, 2.11 | |
| | 2 | 31/20/71, 6 | 0.8, 7, 21.04 | 853, 1.54 | 1862 / 1769 | 643 / 806 | 1.27, 2.64 | 1.51, 2.14 | 292 g |
| 20.02 | 1 | 22/29/80, 3 | 0.5, 10, 13.15 | 492, 2.30 | 1806 / 1745 | 623 / 719 | 1.13, 2.49 | 1.74, 2.49 | |
| | 2 | 22/25/73, 5 | 0.8, 9, 19.44 | 1030, 1.57 | 1846 / 1782 | 618 / 723 | 1.23, 2.83 | 1.51, 2.05 | 322 g |
| 25.00 | 1 | 20/32/85, 3 | 0.5, 11, 13.40 | 435, 2.57 | 1728 / 1689 | 559 / 645 | 1.19, 3.06 | 1.88, 2.85 | |
| | 2 | 21/29/79, 4 | 0.8, 10, 20.32 | 1133, 1.58 | 1906 / 1770 | 614 / 681 | 1.25, 2.81 | 1.52, 2.15 | 380 g |
| 30.57 | 1 | 20/32/85, 3 | 0.5, 10, 13.40 | 356, 2.71 | 1683 / 1645 | 530 / 612 | 1.24, 3.37 | 1.98, 3.16 | |
| | 2 | 17/32/82, 3 | 0.8, 14, 19.92 | 1343, 1.68 | 1895 / 1793 | 554 / 625 | 1.20, 3.29 | 1.53, 2.40 | 429 g |

Hertz differs by 2-9 % because ISO credits tooth overlap. Roots differ by 9-20 % because ISO's notch factor reads higher than our FE.

## Safety of v3.2 (`winner_check.json`, pessimistic load factor, housing at 91 °C with the loosest output bearing)
Limits: flank 1.1 fatigue, 1.0 peak and shock; root 1.4 fatigue and peak, 1.0 shock; needles 1.5 static.

| | gait + 1 % running | running only | 145 N·m | 290 N·m |
|---|---|---|---|---|
| sun 1 flank | 1.17 | **1.06** | 1.41 | 1.08 |
| sun 2 flank | **1.08** | **1.08** | 1.42 | **0.99** |
| ring 2 root, by ISO | see below | see below | 2.00 | **0.99** |
| lowest other gear root | 1.61 (planet 2) | 1.49 (planet 2) | 2.6 (planet 2) | 1.30 (planet 2) |
| stage 2 needles | | | 2.7 | 1.35 |

- **At 290 N·m stage 2 misses 1.0 by a hair** (286 N·m), with the pessimistic factor and a hot, loose bearing. With the honest factor it reaches 329.
- Sun 2 stands at 1.08 in that hot state, under our 1.1. Without the bearing's play it has 1.15 on both duties, 1.51 at 145 and 1.02 at 290 N·m.
- Sun 1 misses our 1.1 target if the robot only ever runs. With the honest load factor it is 1.31. A thicker ring does nothing for it, and 2 mm more face would cost about 15 g. Not bought.
- Needles: K 10x14x10, C0 5450 N, and in stage 1 K 8x11x10, 4100 N, static safety 4.4 at 145 N·m (NTN and INA, search excerpts, pages not opened).
- Sun 1 L10 on NASA's 9310 line: 1.2e7 running strides, 1.7e7 on the gait duty.

**What gives first** at one sudden load, honest / pessimistic (`first_to_give.json`): sun 2 flank dents at 329 / 286 N·m; stage 2 needles dent at 392; planet 2 root breaks at 419 / 376; sun 1 flank dents at 454 / 351. The ISO formula also puts ring 2's root at 329; the whole-ring FE puts it at 452.

| sun 2 dents at, N·m | bearing without play | hot, loosest bearing |
|---|---|---|
| **as drawn, 8 µm taper** | 346 / 303 | **329 / 286** |
| no taper | 295 / 251 | 279 / 234 |
| a planet in backwards | 249 / 203 | 236 / 190 |
| as drawn, bearing also pushed 5 µm sideways | | 304 / 261 |

**The sideways push** (`sun_tilt.py`). At 91 °C the housing lets go of the bearing and 2 kN from the side can shift it 5 µm (CAD engineer, by hand; 12 µm with v3.1's 40 µm press). Sun 2 follows by 1.84 times the shift, twice the cosine of the mean pressure angle, and tilts, because the other end of carrier 1 stays. Free tilt 4.2 µm over the face; the teeth push back only 0.3 to 0.9 of that. Side stiffness is assumed. It turns about the stage-1 planets, because its own bearing has play. Each planet meets this tilt with both signs, so no taper removes it.
**For the next build: a crown of 8 instead of 5 µm on the stage-2 planets.** Hot, sun 2 would dent at 344 instead of 329 N·m, with the push at 324 instead of 304 (honest). Its fatigue on the normal duty stays level: 1.39 instead of 1.40 hot, 1.40 instead of 1.46 without the bearing's play. Ring 2 pays a little, 1.81 instead of 1.90. The pessimistic factor knows no crown, so its figures (1.08 hot, 1.15 without play) do not move.

## Thin rings bend: what ISO does not show
As a planet passes, the free ring bends and each root fillet swings from tension to compression. ISO counts only the tension. The swing was computed on the whole ring, free outside (`rim.csv`).
NASA measured the same effect with strain gauges on the Black Hawk ring gear (Oswald 1987, TP-2698): the swing was 2.1 times the handbook's figure. Ours is 2.2 times ISO's.

| wall outside the roots | fatigue, gait + 1 % running: honest / pessimistic | running only | 290 N·m, static |
|---|---|---|---|
| ring 1, 2.0 mm (the wall in v3) | 1.67 / 1.12 | 1.28 / 0.86 | 1.55 / 1.17 |
| **ring 1, 2.4 mm** | **2.12 / 1.42** | 1.63 / 1.09 | 2.09 / 1.58 |
| **ring 2, 2.8 mm** | **1.90 / 1.23** | 1.48 / 1.10 | 1.66 / 1.42 |

- *Pessimistic*: no crown, face peak 2.48 (stage 1) and 1.66 (stage 2) times the mean at 145 N·m. *Honest*: 5 µm crown, 1.72 and 1.39. Both use 4.7 µm lead error (half the tolerances combined, **assumed**) plus the computed lean of the pins, less the taper, plus 2.6 µm in stage 2 for the hot bearing's play. Ring 2 pessimistic is under our 1.4; without that play it has 1.39.
- **Corrected 24 December.** An earlier version let the tooth spring go soft at light load and so found full contact at any torque. The gear historian caught it. The spring is now constant, 15 N/mm per µm; a Hertz-like one gives the same within 3 %. All honest ring safeties fell.
- Mean stress correction M = 0.3 and the root limit of 840 MPa (0 to maximum) are **assumed**, the second from memory of ISO.
- Other sizes: `rim.rim_min()` uses ring theory with two factors fitted to our FE points (misfit up to 10 %). On three rings it was not fitted to, its stress was within 6 % of the FE.

**Crowns add up in one mesh and not in the other.** Our drawing had 3 µm on suns and planets. The sun mesh then sees 6, but the ring mesh only the planet's 3, and the rings are what needs it. Hence 5 µm on the planets and none on the suns.

## The furnace moves the rings
Both rings are nitrided. The case wants to grow, and the teeth give the inside of the ring twice as much skin as the outside, so the free end opens like a bell. 3-D CalculiX on half a tooth pitch, case at 800 MPa of compression (opened: doi 10.1007/s10010-026-00945-z, for nitrided layers in general). Everything scales with that number (`validation/gear/nitride_ring.csv`).

| rest of the ring masked | ring 1, 0.12 mm case | ring 2, 0.175 mm case |
|---|---|---|
| pitch diameter, mounted end / free end | 0 / +16 µm | +7 / +23 µm |
| lead error over the face | 3.0 µm | 3.2 µm |
| mounting face dishes | 1 µm | 10 µm |

With elements in the teeth about 1.4 times finer (0.10 and 0.15 mm, about as thick as the case itself) the lead error moved by 1 % and 4 %; the table shows the finer runs.
A shell formula by hand gives the same shape and about 1.5 times the movement at the free end. We believe the FE, because the formula treats the teeth crudely, but the gate uses the larger figure.
Leaving the rest of the ring unmasked would halve the lead error (1.0 and 1.9 µm), because both sides then grow alike, but the seat grows by 21 and 35 µm and the soft faces would have to be ground hard. A deeper case costs lead: 3.7 µm at 0.15 mm on ring 1, 4.5 µm at 0.25 mm on ring 2.
How far a ring goes *oval* cannot be computed, and we found no opened measurement. A plasma-nitriding firm claims under 25 µm on ten ring gears (search excerpt).

**What the teeth can stand**, lead error from making and mounting, pin lean already counted:

| | 1.4 on the normal duty | 1.0 running only | 1.0 at 290 N·m |
|---|---|---|---|
| ring 1, 5 µm crown | 17.1 µm | 18.6 | not limiting |
| ring 2, 5 µm crown | 13.4 µm | 17.1 | 10.9 by ISO, 33 by FE |
| ring 1 / ring 2, 3 µm crown | 12.0 / 8.7 | 13.4 / 12.7 | 8.1 by ISO (ring 2) |
| ring 1 / ring 2, no crown | 4.9 / 2.0 | 6.1 / 6.7 | 4.1 by ISO (ring 2) |

**With the furnace counted, the crown is required on both stages and must be measured.**

**The gate**, ring screwed to a flat, round master seat: lead slope 7 µm at most, both flanks of eight teeth; out of round 15 µm at most at the pitch circle (assumed). With a ring at that gate and planets and pins at their full tolerances (13.2 µm together) fatigue is 1.67 / 1.28 for ring 1 and 1.41 / 1.15 for ring 2 (normal duty / running only). At 290 N·m ring 2 is then **0.95 by ISO, under 1.0**, and 1.37 by the whole-ring FE.

**The route:** rough turn; stress relieve near 560 °C; finish turn with stock on seat, face and neck; skive the teeth with a 3 µm counter-taper; mask; nitride near 510 °C; hold on a toothed mandrel; grind seat and face; drill; turn ring 2's neck from 1.1 to 0.8 mm; check. A first trial ring sets the counter-taper. Temperatures and stock are assumed.
- *Teeth run as nitrided.* Machines listed for internal grinding from module 0.5 exist (search excerpt), but we found no shop that offers it at 43 mm.
- *The mandrel must hold the teeth round while the seat is cut.* Then screwing the seat round makes the teeth round again: smooth-ring FE leaves 6 to 9 % of an oval at ring 2's teeth, at most 15 % at ring 1's.
- *The neck is masked and also left thick*, because cutting soft steel hardly moves the ring and the last cut removes any leak in the mask before the gauges go on.

**Is so thin a case enough?** The greatest shear under the flank at 290 N·m lies 0.07 mm deep in ring 1 and 0.11 mm in ring 2, inside cases of 0.10-0.15 and 0.15-0.20 mm. Ring 1's teeth are 0.42 mm thick at the tip, so the 0.20-0.30 mm this folder first gave both rings would have hardened them through. With no credit for the case at all (root limit about 646 MPa, **assumed**, from memory) the roots, with a 3 µm crown, keep 1.67 and 1.51 on the normal duty. The same opened review reports pulsator tests on 31CrMoV9 at module 0.45, 29 % above ISO, and says that series had manufacturing and heat-treatment trouble.

## Flank finish
Decided: ground, then the grinding fuzz lightly removed; no mirror finish on both faces of a mesh. Fuzz breaks off and grinds. Two mirrors touch at more points and hold no grease: in greased tests in 1963 the smoother steel lost more in all but one case, and NASA saw somewhat more damage on smoother gear teeth in 2008 (sources in `frontier/gear.jsonl`).

## Wear: the open question
At the rate NASA measured on greased, rocking gears, sun 1 would lose its hard skin in 1.1 million strides, about 340 hours of walking (`frontier/gear_wear.py`). To lose no more than a third in 1e7 strides it must wear 27 times slower; sun 2, 14 times (v3).

**Does the scaling to half-millimetre teeth hold?** The arithmetic does. Depth per pass is a constant times load per mm times slip, so contact width cancels and tooth size enters only through load, number of passes and case depth. The constant is the weak part. NASA's teeth carried 255 N/mm and slid 0.37 mm per pass; ours carry about 4 N/mm in walking and slide 0.01 mm. That is a stretch of 60 and 37 times. So the figure is a warning, not a life.

| change | sun 1 must wear slower by | cost |
|---|---|---|
| as built, sun shift 0.5 | 27 | |
| sun shift 0.6, planet 0.28 | 22 | none; strength moves under 2 %, sun flank 1 % up |
| sun shift 0.7 | 18 | tooth tip only 0.24 mm thick |
| module 0.4, 26/40 teeth | 19-23 | lower ratio, thinner case |
| module 0.6, 17/26 teeth | 22-33 | no better: coarser teeth slide more |

No geometry closes a gap of 27. NASA's own gears wore 600 times slower in oil at high speed, but that mixes oil with speed. Our film in walking is 0.05-0.09 µm, thinner than any ground finish, so oil would touch metal too; it would carry debris away, at the price of seals. **We cannot say which side of 27 our grease falls.** It needs a test: one gearbox, rocking, opened after 1e5 strides. If shifts are changed later, take 0.6 on sun 1.

## Carriers
Pins are held at both ends, in two plates joined by pillars between the planets. The stage-2 front plate is the output and carries the inner ring of the output bearing, so the two share length. The stage-1 front plate and sun 2 are one piece; it floats, centred by both planet sets.
**The pins of carrier 2 lean 8.4 µm over the face at 145 N·m** in titanium (`carrier_solid.csv`, FE on the CAD's own solid): 7.9 held at the output flange, 8.4 at the bearing seat. In 7075 it was 10.0 and 10.8. We use 8.4 plus 0.9 for the rocking bearing. A finer mesh, run in 7075 only, moved the lean by 1 %.
- **We had this wrong three times.** First the carrier was checked in steel (2.4 µm). Then in aluminium, but with plain plates and round posts of 34 mm² (4.7). The CAD's five posts are wedges of 18.6 mm², because the carrier's outer radius stops at 26.44 mm between the plates, and its front plate had pockets. The outer thickness had been checked, the pockets and posts had not. Filling the pockets saved under 1 µm.
- **The cure in the drawing: a taper.** Each stage-2 planet tooth is 8 µm thicker per flank at the rear end. There the pin gives way most and the planet moves away from the sun and the ring, which touch opposite flanks, so both flanks need metal at the same end. Reversed torque mirrors it all. It cancels the lean at 125 N·m. The sign was derived by hand, twice, by two of us; no model or test has checked it. 10 µm would add 12 N·m at a shock but take sun 2's fatigue from 1.15 to 1.09.
- **A planet put in backwards is worse than no taper.** The rear end carries a mark.
- **Wider posts help little.** With the carrier's outer radius at 28.5 instead of 26.44 mm between the plates, a clean copy of the carrier in 7075 leans 10.2 µm instead of 11.0 held at the flange, 10.0 instead of 11.3 held at the seat, for 4 g (`carrier_posts.csv`; the copy reads 5 to 10 % higher than the real solid). We had first blamed the posts for most of the lean. Pockets and posts together explain only a part of it; the rest we have not separated.

**Carrier 1** (steel) on the CAD's solid: the pins lean 3.1 µm, held where sun 2 grows out of it (one mesh). The checks use 3.8, from the plain-plate model, so they are on the safe side.

**Checking the taper** (computed from the same load model, not tried).
- *At the bench, for direction:* paint the planet teeth and turn the output by hand at about 5 N·m. The mark must run to the rear edge and leave roughly the front third clean; at the lead error we allow, the front fifth. A planet in backwards shows the opposite, front marked and rear clean.
- *Under load, for amount:* hold the output at 125 N·m. Strain gauges in ring 2's tooth roots at the front and the rear half of the face should read about equal, no worse than 60 to 40. Without the taper it is 67 to 33 with the front half carrying more; with a planet backwards 80 to 20. The bending ring will blur these a little.

## Which shapes our strength models used
The third time a sum and a drawing disagreed, we made this list. "Solid" means the CAD's own STEP file; v3.2 changed the metal of carrier 2, not its shape.

| model | shape used | against the solid |
|---|---|---|
| carrier 2, lean of the pins | the solid | same |
| carrier 1, lean of the pins | the solid; the checks keep the older 3.8 µm | same |
| `carrier_fe.py`, both carriers | plain plates, round posts | **wrong for carrier 2**: posts 34 mm² against 18.6. Kept only for comparison |
| pin holes in carrier 2 | drawn plates, bosses and ribs, but round posts | close at the hole, not the solid |
| ring roots | the toothed ring with its true wall, no neck, flange or holes | wall and outside diameter measured in the solid: agree. Neck and flange **not checked** |
| furnace | half a tooth with neck and flange from the CAD's layout, no holes | sizes shared with the CAD |
| suns and planets, ISO | formulas, solid gear bodies | bores measured: metal under the roots is 1.5 tooth heights on sun 1 and 1.25 on sun 2, above ISO's 1.2 (from memory). Planet 1's bore is 11 mm in the solid; we had 12. Corrected |
| output bearing press | ring sections and wall from the CAD, but a round housing without pads and holes | **not checked** against the solid |
| ovality of the rings | smooth rings without teeth | **not checked** |
| twist of sun 2 | hand formula | not checked, not used |
| sensing neck | not ours: `analysis/structure/` | not checked by us |

**An effect in our favour, not verified and not used.** Sun 2 is driven at its rear and twists about 3.5 µm over the face by hand formula. The carrier is held at the front, so its pins lean the same way, and in the sun mesh the two should nearly cancel. It needs a 3-D run with carrier and sun together.

## Pin holes in carrier 2: why it became titanium
Pressing in a pin leaves the hole's edge stretched, and every step pulls there again. FE with contact that can open (`pin_hole.csv`), 104 N·m on every step, worst point at the front boss. Compared with a smooth bar's strength at 1e7 full reversals, cut for the pin rubbing in the hole. Nobody can tell us how large that cut is, so all three are shown.

| carrier 2 | stress | bar strength | cut to 1/2 | to 1/3 | to 1/4 |
|---|---|---|---|---|---|
| 7075, 16 µm press, 20 °C | 71 MPa | 117 | **0.83** | 0.55 | 0.41 |
| **titanium**, 16 µm, 90 °C | 81 MPa | 310 | **1.9** | 1.3 | 0.96 |
| titanium, 8 µm, 20 °C | 64 MPa | 310 | 2.4 | 1.6 | 1.2 |

- **So titanium holds unless rubbing costs three quarters of its strength.** Our target is 1.3. It costs 28 g.
- **Since 04:15 UTC there is better than a rule of thumb** (`pin_rub.py`, `pin_rub.json`; reports opened on archive.org). Lockheed 1972, polished annealed Ti-6Al-4V with pads pressed on: ran 4 and 5 million cycles at 35 ksi, 162 MPa by the rule of this table, so 2.0 times ours. 7075-T6 in the same machine: 69 MPa, against 71 needed. Kaman 1970, annealed lugs with pressed steel liners, peened, ten million cycles: 2.0 times ours for nine in ten, 1.2 for 999 in 1,000, taking the pulling part of our swing as 57 MPa at most.
- *Bar strengths, both opened:* 117 MPa is the bottom of the band for 7075 in a NASA handbook (NTRS 19720022809, p. 101). 310 MPa (45 ksi) is read from MMPDS in a NASA report (NTRS 20210020774, p. 25), and that is for aged bar, while ours is annealed.
- *Seen only as search excerpts:* a Japanese study finds 130 MPa for this titanium with rubbing, which would give 1.6. A British one reports a cut to a fifth, which would give 0.77.
- *From memory:* stiffness 114 GPa, Poisson 0.34, expansion 8.6 (titanium), 23.4 (7075) and 11.5 (steel) millionths per kelvin.
- *Not covered:* one mesh; round posts in this model; the stress is read 0.08 mm from the hole, because at the sharp contact edge it has no limit.
- Press 8-16 µm. Titanium grows less than the pin, so heat tightens it by 2 µm.
- *Titanium galls* (from memory): cool the pins and slide them in with Loctite 648, never press them dry; grease steel screws in its threads; the bronze washers should turn on the planet's side. None of this was tried.

## Backlash
At the output: median 12.6 arcmin, 10.5-14.7 at 3 sigma, 7.3-17.9 worst case. At the foot (0.42 m): 1.54 mm median, 2.19 worst. Tolerances are our choice, no supplier has quoted them. Carrier 2 twists another 1.2 arcmin at peak (FE).

## Output bearing
**IKO CRBS608VUUC1** (class C1 kept on purpose; play measured on arrival, 10 to 15 um accepted), slim crossed roller, 60 x 76 x 8 mm, C 7600 N, C0 11700 N, about 94 g (weight listed for sister variants). Figures from distributor listings in search results; IKO's catalogue was blocked.
By hand: P0 = 2000 + 2 x 60000/68 = 3765 N, so static safety 3.1, and 1.55 at twice both loads. L10 = 1.0e7 turns if the peak never let up; the need is about 5e6.
Solving every roller (`bearing.py`, roller size assumed to match the listed C0) gives 3.6, and 1.8 at twice the load.
The caged CRBS608 (5350 / 7310 N) gives 1.9 by hand.
**Fits, v3.2** (`bearing_press.py --ti`): 55-65 µm of press outside, 5-12 µm inside on titanium, C1 bearing with 10-15 µm of play before mounting, inner ring clamped by the output flange.
- *Cold, -20 °C:* the rollers are squeezed by 28 µm. Drag up to 3.4 N·m by our FE, 4.9 by the CAD engineer's formula with rigid rollers. The formula is the safer one, and it is over the 4 N·m at which the builder must stop at room temperature; there the two give 1.7 and 2.5. Rolling friction 0.01 is assumed in both.
- *Hot, 91 °C:* both presses are gone, and the full 15 µm of play is back. The carrier rocks 3.7 µm over the stage-2 face at peak, against 0.9 without play. Every stage-2 number above includes it. In v3.1 the aluminium carrier tightened the inner ring when hot; titanium does not. More press inside does not help: at 12-20 µm the rock is the same.
- The thin housing passes only 30 % of the press on to the raceway. We go against THK here, which recommends no press for slim rings and a housing 4.8 mm thick, not 2. NSK gives 5-20 µm for its C1 play at this bore; IKO's table did not open. The ring sections are ours.
Housing: a 76 mm bearing leaves 2 mm of wall at 80 mm, so no axial screws fit outside it. Hold the outer ring with a threaded ring, the inner one with the output flange screwed to the carrier.

## What sizes the gears
A single shock, not fatigue, sets the stage-2 face. In the sizing code sun 2 flank and ring 2 root reach 1.0 together, at 286 N·m pessimistic and 329 honest; the ring figure is ISO's, and the ring FE is kinder, so the sun flank is the real limit.
Its limit, 1.6 x 1500 = 2400 MPa, is ISO's for up to 1e5 loads (from memory). Rolling bearings accept 4000 MPa once (ISO 76), but our hard case is only 0.15-0.20 mm deep: by hand the core under it starts to yield at 2250-2790 MPa (core yield 850-1000 MPa, assumed). We found no source for a single-shock allowable on a carburised gear.

## Weak points
- ISO 6336 allowables (1500/500 MPa carburised, 1250/420 nitrided) are from memory; the standard is paywalled. Check before release.
- Mesh friction 0.10 was set on one measured 3K actuator. No planetary efficiency here is independently validated.
- Case depths, stock and the inspection gate are our figures; no supplier has agreed to them.
- The contact FE of the sun 2 flank has not converged: 2828 then 2216 MPa on a finer mesh, against 1834 by hand. Its contact width agrees with Hertz within 6 %, which supports the hand value but does not prove it.
- Wear is not settled (above). Scuffing and grease life are not analysed.
- trades.csv is the study on v1 (326.8 g), with the older misalignment and mass model. Its script no longer runs and was removed.
