# What shakes, what hums, and what to do about it

Everything here is **computed** unless a line says otherwise. **Nothing has been measured.** *Assumed* means we chose a number because nobody has given us a better one. *Published* means the text was read; *excerpt* means we saw only a few lines in a search result and could not open the page.
Computed for design v3 and not run again. Since then the stack is 0.3 mm longer, the housing the same 80 mm, the output carrier titanium; the magnet ring, its glue and the tap test are unchanged. The machine: 36 teeth in the stator, 34 magnet poles on the rotor, two gear stages, 22.67 rotor turns for one turn of the knee. Speeds are at the knee, in rad/s (6.3 is one full turn a second).

A machine is troubled when a push that repeats meets a note the machine would sing by itself. Pushes get faster with the knee; notes mostly stay where they are. `campbell.png` draws both, `campbell.json` holds the numbers.

## The three that matter

### 1. The magnet ring of the rotor can go oval, and touch
The rotor is a ring of steel one millimetre thick with 68 magnets glued on. It turns 0.35 mm from the stator. The motor squeezes it from two sides, and the rotor feels that squeeze 36 times a turn. The ring has a note of its own for that shape. Where it lies hangs on one detail: whether glue fills the slits, 0.04 mm wide, between the magnets.

| | note in the motor, Hz | met at knee speed | ring moves in walking | in running |
|---|---|---|---|---|
| slits empty | 1,172 to 1,213 | 9.0 to 9.3 rad/s | 70 to 85 µm | **more than the 353 µm gap: it touches** |
| slits filled, glue hot and soft (100 MPa, assumed) | 1,666 | 12.8 | 22 µm | 34 µm |
| slits filled, ordinary epoxy (700 to 2,500 MPa, assumed) | 2,750 to 3,517 | 21 to 27, never reached | 4 to 6 µm | 4 to 7 µm |

*Does a running robot get there?* With empty slits, yes, every stride. Our running data (people, 2.25 m/s) peak at 9.49 rad/s, and the knee lingers at its peak speed: the ring stays near its note for 25 to 55 ms. With filled slits, no.
*How sure is "touches"?* The sum is linear and gives 0.5 to 1.3 mm at 3 to 1 % damping (assumed). A real ring cannot do that inside the gap, so read it as "it touches", not as a distance. With 5 % damping or more it would just miss. The push itself still differs by about 15 % between two field meshes.
*Why does the glue matter so much?* When the ring bends, empty slits just open and close: magnets glued only to the steel make it 1.1 to 1.25 times as stiff. With the slits filled, steel and magnet bend as one thick ring, 15 to 23 times as stiff (4.8 with hot, soft glue).

*Cure:* fill the slits. **0.1 g, no torque.** In metal, with empty slits, starting from 9.0 rad/s:

| change | grams | note now met at |
|---|---|---|
| aluminium sleeve 1.0 mm under the ring | 4.7 | 13.3 rad/s |
| web twice as thick | 5.6 | 13.0 |
| ring 0.4 mm thicker | 7.1 | 12.0 |
| steel hoop 1 x 2 mm at the open end | 2.5 | 11.3 |
| aluminium sleeve 0.6 mm | 2.8 | 11.1 |

*Test:* hang the finished rotor on a thread through its shaft, tap the rim lightly in several places, record it.

| shape | slits empty, Hz | slits filled, Hz |
|---|---|---|
| oval | **1,236 to 1,274** | **2,777 to 3,538** |
| in and out on the web | 2,229 | 2,232 to 2,234 |
| nodding on the web | 2,294 | 2,300 to 2,303 |
| three-cornered | 2,883 to 2,987 | 7,063 to 8,918 |

Pass: nothing below 2,000 Hz. Fail: any note below 2,000. Do not judge by a note near 2,900; a bad rotor has one too. (Free, the oval note is about 5 % higher than in the motor, where the magnets pull at the stator.)

### 2. The knee buzzes near the bottom of a slow squat
The winding does not push quite evenly: 102 small pulses a rotor turn. The rotor swinging on its springy gears has a note between about 80 and 350 Hz, and a slow squat sweeps the pulses through it when the knee carries most.

One squat of 3 s, robot of 60 kg (assumed), 1 % spread between magnets (assumed), leg assumed, gear damping 2 to 10 % of critical (assumed; no source we could open):

| | ripple at the knee | hip | shank | foot |
|---|---|---|---|---|
| middle damping, four gear and leg pairs | 3.2 to 5.0 N·m, 33 to 54 ms a pass | 0.3 to 1.6 m/s² | 1.6 to 6.8 m/s² | 7 to 8 N |
| all 27 cases | 2.3 to 8.3 N·m, 14 to 95 ms | 0.2 to 2.0 | 1.6 to 13.9 (0.3 to 30 µm) | 7 to 12 N |
| drive knows its winding and its magnets, 10 % and 5° wrong | 0.44 to 0.68 N·m | 0.05 to 0.2 | 0.2 to 0.9 | 1 N |

The knee carries 53 to 58 N·m at that moment. A hand on the shank would feel a short burr. (A fingertip feels about 0.3 µm above 100 Hz: *excerpt* of a JoVE protocol, not opened.) The teeth stay pressed together in the squat; in walking and running they cross their play, because the torque changes sign. In walking the ripple is 1.4 to 1.9 N·m, in running 3.6 to 6.1; cured, 0.2 to 0.3 and 0.6 to 0.8.

*Better magnets do not cure it.* With perfect magnets it is still 3.3 to 4.2 N·m, because the peak comes from the winding. Magnets alone give, per 1 % of spread, 1.1 to 2.2 N·m in a typical motor and 2.3 to 4.6 in one motor of twenty. They matter above about 2 %, or once the winding is cured.

*Half a cure is not a cure:*

| what the drive does | left, N·m |
|---|---|
| nothing | 3.2 to 5.0 |
| cancels the winding ripple only | 1.1 to 2.2 |
| cancels the magnets only | 3.4 to 4.9 |
| both, turned forward by its own known lag | 0.44 to 0.68 |
| both, lag ignored, 1 kHz current loop | 0.5 to 1.8 |
| both, lag ignored, 300 Hz loop | 1.3 to 3.8 |
| both, and brakes the rotor by its speed signal (ideal signal, a promise and not a result) | 0.14 to 0.17 |

*What to ask of a drive (by hand, from these runs):* current loop of 1 kHz or more, and the table turned forward by the known lag. Rotor angle true to ±0.05° (about 13 bits of accuracy, 15 to 16 of resolution). A table of 2,048 points a turn, plus size and phase of the sixth harmonic against current. **Grams: none.**

### 3. The rear cover is a drum; the stator is quiet
The cover, 1.2 mm of aluminium, moves in and out at 1,716 to 1,727 Hz if its rim is gripped all round, and at 1,120 to 1,160 Hz if only its six screws hold it (995 if they are loose). The true cover lies between. The winding ripple meets that at 2.7 to 4.7 rad/s. **In free air, damping assumed** (loss factor 0.01 to 0.10), at 1 m, at 40 % of peak current, *if the knee held that speed*: 42 to 62 dBA with a gripped rim, 25 to 47 on the screws alone. A stride only sweeps through it (0 to 10 dB less, worked out for the gripped rim). *Cure:* a damping patch, a few grams; we have not computed one.

The stator itself, long our main fear, is quiet. The motor pulls it oval, but in its housing its note is 3,680 to 5,740 Hz (cover gripped), and the push reaches only 1,681 Hz flat out. **In free air, damping assumed**, at 1 m, cover on:

| | Hz | wall moves | sound |
|---|---|---|---|
| slow squat | 206 | 0.7 to 1.4 µm | cannot be heard (about -30 dBA) |
| walking, fastest | 875 | 0.6 to 1.2 µm | 24 to 29 dBA |
| running, fastest | 1,165 | 0.8 to 1.5 µm | 37 to 42 dBA |
| flat out, no load | 1,681 | 0.6 to 1.4 µm | 48 to 53 dBA |

A real thigh and shank can radiate more than the bare can. We did not compute that. The cover does two jobs: without it, and with nothing bolted to the housing, the note falls to 1,725 Hz and flat out it would be 64 to 88 dBA. **Keep the cover's spigot and all six screws, and fill the slots without voids.**

*Do six screws really hold it round?* Yes, for this. With the spigot left out and only six M2 screws holding (50 kN/mm each, assumed), the oval note of the unbolted housing is 3,526 to 3,531 Hz, against 3,772 gripped all round and 2,285 with no cover. With loose screws, a tenth as stiff, it is 2,897. The push stops at 1,681 Hz in every case.

## How the oval pull was counted, and why ours is twice the historian's
Our historian worked out the two-sided pull as **104 kPa at full current and 49 kPa without**. Those figures are right for what they count: the pull straight inward. But the field also drags the teeth sideways, and that drag is as large and rocks the teeth the same way. In our housing model the two together move the wall 1.72 to 1.76 times as far as the inward pull alone. Adding up tooth by tooth raises the inward pull a little as well (57 and 112). Taken together, nearly twice the historian's push:

| | inward, kPa | sideways, kPa |
|---|---|---|
| no current | 57 | 62 |
| 40 % of peak | 73 | 75 |
| peak | 112 | 115 |

We looked at leaving 36 teeth and 34 poles to avoid this pull, for 6 to 10 g. **We advise against it**, on three conditions: the cover and press fit stay, the slots are filled, and the slits between the rotor's magnets are filled. The last one we learned late. The same pull is what shakes the magnet ring, so without that glue the advice would be wrong.

**Does the cobalt iron stretch in the field and hum by itself?** It does stretch, about 47 millionths at 2 T (material figure: *excerpt* from the maker's page, not opened; field assumed). By hand, the part that turns the ring oval acts like 3 kPa, 2 to 5 % of the magnets' pull and less than half a decibel. It does not matter.

## All the notes
| part | note, Hz | which push, and when |
|---|---|---|
| robot on its rubber soles (leg assumed) | 16 to 44 | magnets, below 0.4 rad/s |
| rotor on its gears | 78 to 352 | winding, magnets, teeth: 0.2 to 6 rad/s |
| rotor nodding on its web (bearing springs 5 to 40 N/µm assumed) | 488 to 541 | stage 1 teeth, sideways, 8.4 to 9.3 rad/s; size not computed |
| magnet ring | see 1 | |
| rear cover | 995 (six loose screws) to 1,727 (rim gripped) | winding, 2.7 to 4.7 rad/s |
| stator loose in the hand | 312 to 2,068 | none: it is not in a machine |
| stator in housing, cover on, oval | 3,680 to 5,740 | never |
| the same, four-cornered | 4,410 to 8,800 | never |
| housing as mounted, side to side; with 370 g of shank bracket | 3,590; 3,050 | never |
| ring gear 2 on its 0.8 mm neck, lowest | 7,240 held only at its screws; 11,100 held all round; 19,400 with the planets in mesh | never |
| ring gear 1, lowest, the same three | 18,100; 19,700; 27,800 | never |

The wide ranges for the stator come from the copper: loose wire counts as weight, wire set in resin counts as structure (0.1 to 12 GPa, assumed). The magnets' side pull on the rotor lowers its nodding note by 4 %.

**Rotor on its gears.** Against a leg that cannot move: 238 Hz at 1 N·m, 311 at 20, 343 at 40, 352 at 145. Gears are softer when lightly loaded, because only part of each tooth touches (crown, lead and position errors assumed). With real leg tubes the leg is often the softer spring, so the note belongs to the robot as much as to the gearbox.

**Gear teeth.** Stage 1 meshes at 58.4 Hz per rad/s, stage 2 at 11.6. The tooth counts are kind: with 20 teeth on 3 planets and 22 on 5, the pushes at tooth rate cancel as torque. The first that does not is the third harmonic in stage 1 and the fifth in stage 2.

## Do two meshes agree?
| what | coarse | fine |
|---|---|---|
| thin ring test, oval, against a hand formula (527.4 Hz) | 533.0 | 532.9 |
| stator in housing with cover, 1 GPa | 5,736 Hz | 5,733 |
| housing free, no cover, 1 GPa | 1,885 | 1,883 |
| ring gear 2 on its neck | 12,788 | 12,745 |
| rotor nodding | 541 | 535 |
| magnet ring, slits empty | 1,172 | 1,167 |
| rear cover, rim gripped | 1,727 | 1,716 |
| rear cover on six screws | 1,162 | 1,123 |
| housing with the cover on six screws | 3,531 | 3,526 |
| housing side of the gears, twist | 1.632 MN·m/rad | 1.629 |
| oval pull on the stator, no current / peak | 67 / 115 kPa | 57 / 112 |
| oval pull on the rotor, no current, outward / sideways | 49 / 56 kPa | 41 / 51 |
| winding ripple at the motor, 40 % / peak | 35.9 / 73.5 mN·m | 30.1 / 95.9 |
| squat buzz, half the time step | 4.31 N·m | 4.41 |

Two rows are **not** settled: the pull (about 15 %) and the winding ripple (16 to 30 %). The buzz grows in step with the ripple; we used the fine mesh. The squat program was also checked at steady speed against a separate solution in frequency: 1 % apart at the note, up to about 7 % beside it. An earlier version had a fault that hid the buzz; that check found it.

## What we could not compute
- Damping. Every size at a note depends on it, and none of ours is measured.
- The thigh and shank as loudspeakers.
- How hard the gear teeth push at each harmonic, and so the rotor's nodding in running.
- The ripple from the drive's switching; no drive has been chosen.
- Bearing rattle, marks on races, grease, wear.
- The magnet ring once it moves far enough to change the pull. Ours is a straight-line sum.
- The housing as a true 3D solid. The CAD shapes would not mesh. All bodies here are rings with averaged properties; the six cover screws are springs spread round the rim.
- One stiffness is a placeholder: the first planet carrier in twist (assumed). It is stiff beside the teeth.

## Sources
- Walking and running: Nuckols et al., open data set (CC0), https://doi.org/10.5061/dryad.ns1rn8pqc , as kept in `validation/gait_knee.csv`; people, scaled to 60 kg (assumed). Published.
- Q. Graham, S. Beckwith, F. H. Milliken, *Magnetic Noise in Synchronous Machines*, Trans. AIEE vol. 50, 1931, p. 1060, https://archive.org/details/transactions-american-institute-of-electrical-engineers_1931-09_50_3 : whether coils count as weight or stiffness. Published; read in our saved copy.
- Tooth stiffness was compared with the formula of ISO 6336-1: ours 23.7 to 32.2 N/(mm·µm), the formula 18.0 to 24.4, which includes a factor of 0.8 for measured gears. The formula is from memory; the standard is sold, and we did not open it.
- Seen only as excerpts: the maker's page for 49 % cobalt iron; the JoVE protocol on touch.

## Files
`forces.py` pull on the stator. `rotor_force.py` pull on the rotor. `magnet_bond.py`, `rotor_ring.py`, `tap_rotor.py` the magnet ring. `shell.py` stator and housing. `whine.py`, `cover.py` sound. `teeth.py`, `driveline.py`, `leg.py`, `buzz.py` the squat. `parts.py` ring gears, rotor, housing. `campbell.py` the picture. Each writes a `.json` of the same name; `shell.py` writes `stator_housing.json`, `buzz.py` also `buzz_trace.json`. `screws.py` the cover on its six screws.
