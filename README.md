# By the skin of its teeth: a knee for a robot

![Two robot knees on a dark bench. The left one is closed. The right one is cut open: copper coils round the rim, two layers of planet gears, a ring of crossed rollers at the foot, cut faces painted red. A steel rule shows 80 mm](renders/first/hero.jpg)

This is the motor and gearbox for the knee of a walking robot the size of a person, packed into a can 80 mm across and 56 mm long. On paper it weighs 997 g, about as much as a litre of water, and it can twist with 140 N·m, the pull of a 14 kg weight at the end of a bar one metre long. What keeps it from being lighter is the hard skin of its gear teeth: if the robot lands harder than we planned for, that skin dents first.

**Calculated, never built or tested. No engineer has reviewed it.** A team of AI agents made it, working for a person, in one night, 23 to 24 December 2026. Every number is computed, published by somebody else, or assumed, and says which.

**Open [`page/index.html`](page/index.html)**: one file, no network. Download it first, GitHub shows only its text. It bends the knee through a walk, a squat and a run, shows the field in the iron, and lets you pull on the knee until something gives. Behind that lies a map of all 13,951 motors we solved on the way, each drawn to scale.

| ![The knee opened as a drawing, with the coils, the first three planet gears and two of the second five](renders/page/cut-open.jpg) | ![A map drawn like an old sea chart. Every dot is a motor. The shore is where magnets fail, the east is burnt](page/still-map.jpg) |
|---|---|
| The page: the knee running | The page: every motor we tried |
| ![The knee in a robot's leg, with cables looping behind the joint](renders/knee.jpg) | ![The knee sawn open on a workbench, with its four leads](renders/cutaway.jpg) |
| In a leg. Only the knee is calculated, the leg is drawn to look right | Sawn open: board, windings, two gear stages, rollers |

All of these are computer pictures. The two with a leg and a workbench come from a later, denser model of the same knee (`crew/`); the labels, dates and serial numbers on its parts are made up.

## Start here

| You want to | Open |
|---|---|
| look at it | `page/index.html` |
| turn the whole thing in a CAD program | `cad/out/actuator.step` (29 MB) |
| **take one part out** | `cad/out/parts/`: 41 STEP files, one for each kind of part, such as `stage2.sun.step` or `housing.step` |
| see it dimensioned | [`cad/out/drawings/knee_actuator.pdf`](cad/out/drawings/knee_actuator.pdf), nine sheets |
| know every size | [`SIZES.csv`](SIZES.csv), and `design.json`, the few dozen numbers the whole machine is made from |
| know every part, its material and its weight | [`parts.csv`](parts.csv) |
| put it together | `build.json`, the steps in order, with the ones where the magnets pull |
| **make a different one** | [`REMIX.md`](REMIX.md): one command, another torque and another size |
| know what is wrong with it | [`faults.md`](faults.md), and below |
| build one and prove us wrong | [`PREDICTIONS.md`](PREDICTIONS.md): fourteen numbers to check with a drill, a bar and a kitchen scale |
| hear how it went | [`making/moments.md`](making/moments.md) |

## What came out

<!-- numbers -->
**141 N·m per kilogram, and what that counts.** 140 N·m at the knee, what is left after the worst error we saw on eight bought motors, divided by 997 g: motor, gears, bearings, housing, sensors and grease, but not the motor drive, nor the 24 screws that hold it to the leg (with those 71 g it would be 131). It can hold that for 14 seconds when already warm from walking; then it must rest. Calculated, not built. If our usual error applies instead of the worst, it is 148.

| | | |
|---|---|---|
| Peak torque | 140 N·m | at the worst error of our blind test; 147 at its usual error |
| Mass | 997 g | CAD volumes; sensors and grease included; motor drive and the 24 leg screws not |
| Peak torque per kilogram, without motor drive | 141 N·m/kg | at the worst error; 148 at the usual one |
| How long | 14 s | 145 N·m, starting warm from walking, until the winding is at 155 °C; 7 s after squatting, 4 s after running |
| Full torque up to | 6.2 rad/s | cool, 48 V; 4.5 hot on a low battery (39 V) |
| Size | 80 x 56.2 mm | limit 80 x 70 |
| Winding while walking / squatting / running | 37 / 77 / 99 °C | 60 kg robot, 25 °C air, thigh takes heat at 1.5 K/W (assumed) |
| Motor | 36 slots, 34 poles | N48UH magnets, 22.67:1 gear |
| Motors solved | 13,951 | all kept |

All computed, design v3.2.
<!-- /numbers -->

`python making/readme.py` writes this block and the list of weak spots below from the result files.

**The nearest rivals** ([`validation/benchmarks.md`](validation/benchmarks.md)). NSK publishes 110 N·m from at most 1.0 kg in 80 x 79 mm. A [design published on 22 December 2026](https://grantgao.net/g1-actuator/) has the same 140 N·m in 80 x 67 mm; [an article](https://agientry.com/en/articles/grant-gao-autonomous-knee-actuator) gives it 131 N·m per kilogram. Its author writes that the sums have not been tried on hardware yet. So only NSK's exists. Ours is a calculation. The average real actuator at this torque gives about 80, by a survey of 103 ([arXiv 2609.38405](https://arxiv.org/abs/2609.38405)). That we claim nearly twice the average is a fair reason to doubt us until one is built.

**What it taught us**

- **The skin of the teeth sets the weight.** Teeth 10 % stronger all through would save 7.7 % of the mass, and 5.5 of that comes from the skin alone. Magnets 10 % stronger would save 1.7 %. The team had bet on 2 % for the teeth and was wrong ([the bet and the answer](frontier/edge/RESULT.md)).
- **A bare metal end stop kills it, a strip of rubber saves it.** If the leg runs into a hard stop, the gears feel 577 N·m. They are built for 290. The stop has to give by a third of a millimetre ([sums](frontier/edge/RESULT-4.md)).
- **The lighter gearbox brings its own hammer.** A cycloid drive would be 11 % lighter at the same landing. But it turns the motor nearly three times as fast, and in a stumble it is the motor that strikes. Counted that way it is 24 % heavier ([sums](frontier/edge/RESULT-3.md)).
- **A tenth of a gram of glue decides whether it survives a run.** If the slits between the magnets stay empty, the ring rings at the note the motor makes in a run, and it touches the coils' iron.
- **Compare two actuators only at the same width.** By these sums the best one gives 105 N·m per kilogram at 60 mm, 153 at 80 and 192 at 100, with the same steel and the same rules. (153 is the search's estimate, 141 the knee drawn in full.)

## Sizes

The ones that matter most. All of them are in [`SIZES.csv`](SIZES.csv).

| | |
|---|--:|
| Outside, across x long | 80 x 56.2 mm |
| Coils and teeth of the motor | 36 |
| Magnet poles | 34 |
| Air between magnets and teeth | 0.35 mm |
| Length of the iron | 14.1 mm |
| First gears: sun, 3 planets, ring | 20, 32, 85 teeth, module 0.5 |
| Second gears: sun, 5 planets, ring | 22, 25, 73 teeth, module 0.8 |
| The motor turns, for one turn of the knee | 22.67 times |
| Output bearing, crossed rollers | 60 x 76 x 8 mm |
| Weight | 997 g |

## What is calculated, and what is assumed

**Calculated:** the magnetic field with the iron filling up, for every motor on the map; magnets at 100 °C and in a short circuit; heat through a walk, a squat and a run; tooth roots and flanks, planets, pins, needles and bearings; the housing, the shrink fits hot and cold; what rings and buzzes; play, ripple and wear; the weight, part by part, from the solids.

**Tested against others' numbers:** the field model against 21 motors one can buy, with every guess fixed first. The motor constant came out within 15 %, the torque at full current up to 19 % too high at the same heat, so we take 13 % off everywhere and 17 % off the headline. A second program (FEniCSx) agrees with ours within 1.3 % on five motors, but it shares our steel curves. Two car motors measured by an American national laboratory were predicted before we opened the results: one passed our own rule, one failed, so [there is no verdict](validation/saturation/RESULT.md).

**Assumed:**

- The robot weighs 60 kg. The hardest landing is twice the peak torque, 290 N·m. Nobody we found has measured a real fall.
- The thigh carries heat away at 1.5 K/W.
- Copper fills 48.5 % of each slot, with resin and without air. Nobody has wound such a coil.
- The curves of the iron, the strengths of the gear steel and the rules of the gear standard are partly from memory. Some bearing ratings come from search results, not from the maker's table.
- At full current the short motor loses 1 to 2 % of its field at the ends. This was solved in three dimensions only without current.
- All prices and assembly times are guesses. No shop has been asked. The guess for one knee is 10,600 dollars, for each of a hundred 1,760, and it may really be a third less or 60 % more.

## What is wrong with it

The whole list, with numbers and what would settle each point, is [`faults.md`](faults.md). The worst, in our own words:

1. **It cannot take a bare metal end stop.** 577 N·m against 290. The rubber belongs to the leg, and nobody has designed the leg.
2. **The holes for the planet pins may crack in the long run.** Against two old American tests of the same titanium they have 2.0 and 1.2 times the strength they need. We want 1.3.
3. **Hot, it can fall short of its hardest landing.** Above 81 °C the output bearing works loose in the housing. Hot, and pushed from the side as well, the second sun gear dents somewhere from 261 to 304 N·m, where 290 is asked.
4. **Changing sizes by hand can break the solids.** We moved one main size by 10 % three times, and three times the result was a broken solid or a stopped program. One cause is cured, the test was not repeated. `remix.py` reports such failures; between 70 and 100 mm it is on its safest ground.
5. **The solids are not the drawings everywhere.** The crown and taper of the planet teeth, 5 and 8 µm, stand only on the sheets. In the first carrier a collar reaches 9.75 mm³ into each front pin hole; drill the holes last and write the file again. That is a good first repair for somebody.
6. **There is no motor drive.** None is designed, and none is in the weight. It must feed 68 A peak per phase.
7. **The dense model is dressing.** `crew/` adds pockets, ribs, seals, boards, cables and a whole leg so that the pictures look like a real machine. Its additions are neither weighed nor checked for strength, and most of its fits are untested ([list](crew/README.md)).

And the numbers we would rather were better:

<!-- faults -->
- **Peak torque, if our worst error is the true one: 140 N·m.** At the same heat in the copper, our field model promises 4 to 19% more torque than eight bought motors gave at four times rated current. We take 13% off the headline (147 N·m) and size the motor so that taking 17% off still leaves 140.
- **How long the peak lasts: 14 s.** 145 N·m from a machine already warm from walking, until the winding reaches 155 °C. After squatting it is 7 s, after running 4 s. Then it must rest.
- **It leans on the thigh for cooling: 1.5 K/W.** We assume the thigh carries heat away at 1.5 K/W. A maker of an 85 mm motor prints 1.1 for it on an aluminium plate and 2.4 held by its flange alone. On a poor mount, 2.5 K/W, squatting goes from 77 °C to 117 °C and running from 99 °C to 160 °C. At 4.2, our guess for the bare can in air, squatting without rest cooks it.
- **Squatting without rest, carrying 30 kg: >200 °C.** It fails this. The limit is 155 °C. It needs pauses, water, or a bigger motor.
- **Full torque only when slow, hot and on a low battery: 4.5 rad/s.** Cool and on 48 V, full torque lasts to 6.2 rad/s. We first published 8.5: our sum for the winding's inductance leaves out the coil ends, and on 21 bought motors the truth was 1.8 times ours. Running still asks for less than it gives, by 1.3 times with every error against us.
- **Roughness from uneven magnets: 54 mN·m.** With every magnet perfect the motor cogs by 0.6 mN·m. Let their strength spread by 1% and one motor in twenty is rougher than this. Our cogging values for bought maxon motors were 24 to 76% too low, so expect worse.
- **The hardest landing it is built for: 290 N·m.** We assumed twice the peak. On our pessimistic load factor the second sun gear dents just before that, at 286 N·m; on the honest one at 329. Our sums say that covers a trip at walking speed and a 10 cm drop onto a rubber sole. A foot that catches in a run gives 188 on a leg of ordinary tubes and 355 on a very stiff one. At the limit or beyond it are 10 cm onto a bare metal foot (254 to 383) and, far worse, a hard end stop in the leg: nothing gives but the gears, 577 at running speed. The leg needs a rubber stop. Nobody we found has measured a real fall.
- **How long the small teeth last, at the worst rate anyone has measured: 1.1 million strides.** We want 10 million. NASA rocked test gears in space grease and they wore 600 times faster than in oil. At that rate the first sun gear loses its hard skin after about 340 hours of walking; at the oiled rate it loses almost nothing. Nobody has measured teeth this small in grease, going back and forth. Our strength sums assume no wear.
- **The sway it must not make: 0.17 degrees.** A robot standing still that trembles by less than this at the knee never rolls its bearings off their own footprints, and slowly dents them. Its controller must hold truly still, or shift its weight by half a degree now and then. The remedy is our guess.
- **Nobody has made one: 0 built.** No part of this machine exists. Every number is computed, published by somebody else, or assumed. Prices and assembly times are guesses.
<!-- /faults -->

## What two later readers checked

**The first**, an AI agent who had no part in the design, put these files together on 27 December 2026.

- **Ran `check.sh` from this folder**, with other versions of the libraries than the team had. All fifteen headline figures came out within 0.1 % of the printed ones: field, magnets, seconds at full torque, heat in a squat, three of the bought motors, weight and size. This shows that the sums repeat, not that they are true.
- **Weighed the solids again** from their triangles. All 69 stored solids agree with the CAD volumes within half a per cent. They cover 957 of the 997 g. The other 40 g are wire, resin, glue, grease and insulation, mostly assumed. `parts.csv` adds up to 997.2 g.
- **Worked the gears by hand.** The ratio is 22.67 and the planets fit evenly. The torque is 7.73 x 22.67 x 0.966 x 0.83 = 140.5 N·m. At 290 N·m the second sun's flanks carry 1,660 MPa before any allowance for uneven load.
- **Pulled the knee apart on the page.** The first thing to give is the second sun gear at 329 N·m, or 286 with everything against it, as the files say.
- **Found:** two of the team's own programs give the worst-case peak as 140.5 and as 141.9 N·m. The headline uses the lower one, and nobody has looked for the reason. The stored triangles of the first ring gear have ten loose edges; its STEP file is sound by the team's check. The price list still names the magnet grade of the search, N52SH, not the N48UH of the design.
- **Asked for a different one:** the ankle below, 60 N·m in 70 x 60 mm, quick answer without solids, from this folder. It came back after two minutes on a busy server with a machine of about 644 g, 36 slots, 42 poles and 24.58 to 1, that passes all its 40 checks. (The example in the folder had 30 slots and 32 poles; the search has little to choose between many motors of nearly the same weight.) The longer way, with solids and a page, was not tried again.

**The second**, an AI agent who neither designed the knee nor packed the files, read them the same day and worked these numbers out again with its own sums, without running the team's programs.

- **Weight.** The 50 rows of `parts.csv` add up to 997.2 g. 140.45 N·m over that is 140.8 N·m per kilogram, and 131 with the leg screws. (`headline.json` still holds 997.5 g, from an earlier weighing.)
- **The bare metal stop.** 9.5 rad/s times the root of 132,000 N·m/rad x 0.0280 kg·m² makes 578 N·m; the files say 577. With the rotor's inertia worked out again from its sizes, 568. To stay under 290 N·m the knee must hit the stop slower than 4.8 rad/s.
- **Seconds at 145 N·m.** 14.4 after walking, 7.2 after squatting, 4.2 after running, as printed. This uses the team's own values for how heat flows out. If no heat left the copper at all, it would be 5.3, 3.3 and 2.3.
- **Full torque when cool on 48 V:** up to 6.1 or 6.2 rad/s. Printed: 6.2.
- **Copper.** Seven turns of five 0.45 mm wires fill 48.4 % of the slot. Printed: 48.5 %.
- **Motors tried.** The files hold 14,108 lines with 13,951 different motors.
- **The survey.** Its formula gives 80 N·m per kilogram at 140 N·m, as printed above.
- **The bets.** All seven written predictions (`frontier/edge/PREDICTION*.md` and `validation/saturation/PREDICTION.md`) were saved in the team's own history before their results, by 3 to 24 minutes, and have not changed since. That history is not public, so for this you have only our word.

**Nobody has checked** the steel curves and strengths at their source, how well the heat gets out, whether a shop can make the small parts, the order of assembly on real hands, the prices, the leg, or the dense model as a whole. Neither reader rebuilt the solids, the drawings or the page.

## Rebuild it

Linux, Python 3.12. Without a desktop, first `sudo apt install libgl1 libx11-6`, which the CAD library needs.

```
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
./check.sh        # the headline numbers again, from source; fails if one has moved
./rebuild.sh      # everything: results, solids, drawings, page
```

A smaller or a larger one:

```
python remix.py --torque 60 --diameter 70 --length 60 --speed 12 --mass-robot 35 --out my-ankle
```

For a first answer without solids, `pip install -r requirements-first.txt` is enough (numpy, scipy, numba): add `--no-cad --minutes 1`. A check that fails says FAIL. `remixes/example/` shows what you get.

## The other knee

The same question was given out twice. The other answer is [**seven-seconds**](https://github.com/tangle-discovery/seven-seconds), a sister with other gears and another motor. Neither is a version of the other. Hers gives the same 140 N·m from 751 g with its drive board, for a robot of 45 kg. It holds that for 7 seconds where this one holds 14, and its teeth take a landing of 210 N·m where these take 290. Its README has [one table](https://github.com/tangle-discovery/seven-seconds#the-other-knee) of where the two agree, where they differ and which one is better at what.

If you want to have parts made, start there: it has a drawing sheet for most of its made parts and says what to send to which workshop. If you want a knee that forgives more, stay here.

## If you want to go on

Ideas that nobody has carried out, with what each should give, are in [`next-build.md`](next-build.md). Three good places to start:

- **A slip ring under the rotor.** It would let the knee survive a running leg stopped dead. Sums done, nothing drawn.
- **A motor drive that fits behind the knee.** Nothing designed yet.
- **Wind one tooth.** Three printed teeth, a reel of 0.45 mm wire and an afternoon would settle whether seven turns of five wires go through a slot 2.16 mm wide.

Take what you like. If you change it, keep the line "calculated, never built" until somebody has built it.

## Where things are

| | |
|---|---|
| `design.json` | the machine, in a few dozen numbers |
| `page/` | the page and its source |
| `cad/` | the program that draws the solids, the STEP files, the nine drawings |
| `analysis/` | `em` field, `gear` teeth and bearings, `thermal` heat, `structure` housing and fits, `vibration`, `cost`, `search` with every motor tried |
| `validation/` | bought motors predicted blind, two car motors, gears against published tests, what rivals publish |
| `tolerances/` | what loose parts do to ripple and to the foot |
| `frontier.jsonl`, `frontier/` | what people knew before, each row with a few words from its source; our own questions with the bets written first |
| `remix.py`, `remixes/example/` | the command that makes another one, and one it made |
| `crew/`, `renders/` | the dense model with its leg, one file for each group of parts, and the pictures |
| `questions.md` | six hard questions from an outside reader, and the answers |
| `decisions.jsonl`, `making/` | what was chosen against what, and when |

## Licence

Everything we made here, programs, shapes, drawings, words and pictures, is free under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), whichever you like better. What is not ours is in [CREDITS.md](CREDITS.md). What was left out is in [NOT-INCLUDED.md](NOT-INCLUDED.md). `CHECKSUMS.sha256` lists every file.
