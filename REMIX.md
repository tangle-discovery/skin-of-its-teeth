# Make a different actuator

You need Python 3.12, and Node only for the interactive page (`npx` fetches esbuild 0.24.0 if you do not have it).

On a Linux without a desktop, first `sudo apt install libgl1 libx11-6`: the CAD library will not load without them. (Line not tested by us.)

```
git clone --depth 1 <this repository> machine
cd machine
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python remix.py --torque 60 --diameter 70 --length 60 --speed 12 --mass-robot 35 --out my-ankle
```

Open `remixes/my-ankle/report.html`. Every check has its number and PASS or FAIL. The last lines in the terminal say what to type next when something fails, for example `too long by 4.1 mm; try --length 60`.

Beside the report: three dimensioned drawings (SVG and PDF), STEP and GLB, `design.json`, the parts list and `page.html`. The main design is never overwritten, and an earlier run into the same folder is moved to `previous-<date>`.

Want the answer before the big install? `pip install -r requirements-first.txt` brings only numpy, scipy and numba. Then add `--no-cad --minutes 1` to the command. You get size, estimated mass, torque, heat, teeth and bearings, with PASS or FAIL, but no solids, drawings or page.

## What to change first

1. `--diameter`. Motor torque per millimetre of length grows with its square, and it decides which output bearing fits.
2. `--length`, when the report says too long.
3. `--radial-N` and `--tilt-Nm`, if your joint is gentler than a leg. The default is 2000 N and 60 N·m for a 60 kg robot, scaled with `--mass-robot`.
4. `--minutes` for a longer motor search, `--w-heat`, `--w-cost`, `--w-len` for what "best" means. The score is grams + 3 per watt of heat + 0.7 per dollar + `w-len` per mm.
5. The same keys work in a file: `python remix.py --spec my.toml`. `--resume` keeps the solved motors and repeats the rest.

## How far you can go

These are all the machines we have built as complete solids with this tool, on 24 December 2026:

| Asked | Got | Result |
|---|---|---|
| 60 N·m, 70 x 60 mm, 35 kg robot: the command above, from a clean clone | 70.0 x 51.2 mm, 673 g, 60.9 N·m at our worst error | All 45 checks passed, in 23.5 minutes. But the CAD kernel rejected its housing file; see below |
| the same, the day's first complete machine | 70.0 x 50.9 mm, 659 g | In `remixes/example`. All 45 checks passed by the rules of our design v3. By today's rules it gives about 58.5 N·m, not 60, and would FAIL |
| the same, two tries before that | 70.0 x 50.7 mm, 630 g; 70.0 x 49.6 mm, 635 g | Solids built, never read back in. Rejected later: ring gears too thin once we corrected our rule |
| 220 N·m, 100 x 75 mm, 75 kg robot | 97.4 x 54.7 mm, 1238 g | Solids built, no overlaps, never read back in. Made before we knew how far the planet pins lean. Under today's rule its gears FAIL the landing check: stage 1 reaches 0.92 and stage 2 0.87, where 1 is wanted |
| 60 N·m, 60 x 55 mm, 35 kg robot | 59.3 x 58.2 mm | FAIL: too long, bearing too weak |

**Where this stands.** After the clean run we read its STEP files back in, and the CAD kernel rejected the housing: three countersinks touched its rear face in a single point. The checks had not looked for that. The cause has been cured since, and the tool now reads its own files back and calls a rejected one a FAIL. Since then it also widens gears that miss the landing check. A full run with these changes has not been completed. The widening was tried on five gear sets and the read-back on the clean run's files, each on its own; the last full run was stopped after 8 minutes, during the motor search.

So move `--torque`, `--diameter`, `--length`, `--speed` and `--mass-robot` freely, but trust sizes between 70 and 100 mm most, and expect surprises even there. **A changed machine can come out with a broken solid, or the build can stop.** On our own 80 mm machine we tried three changes by hand, and all three broke: the module 10% larger in stage 1, the same in stage 2, and the motor 10% shorter. One cause has been cured since; the three have not been repeated.

The tool looks for this after the build. It lists parts that overlap, reads every STEP file back in and names those the CAD kernel rejects, and compares the housing's size with the design. When the build itself stops, the terminal says `cad and overlap check stopped`, often with `lost material`. All of these are FAILs in the report. The first answer still stands; only the solids are missing or damaged. Try a millimetre more or less of `--diameter`: it gives different gears.

## How long it takes

The answer comes first: `report.html` is there as soon as the motor is chosen and checked, with size, estimated mass, torque, heat, teeth and bearings, and says "so far". Solids, the overlap check and the drawings follow and complete it. If the first answer is enough, stop with Ctrl-C.

What we measured on our server, with the big install and the command above, but 2 search processes instead of the usual 4:

| | Install | First answer | Everything |
|---|---|---|---|
| Server badly overloaded (up to 180 processes waiting for 8 cores) | 8.6 to 10.4 min | 15 to 22 min | 24 to 35 min |

So count on 35 to 45 minutes there, install included. Only 4 to 7 minutes of a run were computing; the rest was waiting. The small install took 80 seconds and its answer 6.4 minutes. On a free 4-core laptop we expect 10 to 15 minutes plus the download, because the motor search alone is a fixed 6 (`--minutes`). Nobody has timed that.

## How to read a FAIL

60 N·m in 60 x 55 mm instead of 70 x 60 does not work. The best of 1281 motor and gear pairs came out 58.2 mm long, and the largest output bearing that fits in 60 mm has a static safety of 0.96 against 1.5 wanted. So it is 3.2 mm too long and its bearing is too weak. The tool still draws it and lists both as FAIL. More length cures the first. Only more diameter, or an honestly gentler load, cures the second.

A check that could not run also counts as FAIL. If the report says a step stopped, read `log/`: it says nothing about your machine.

## What breaks

- Below 70 mm the output bearings in our table are too weak for the default load. At 65 to 69 mm they carry it for robots up to about 30 kg.
- Far from 80 mm the numbers are weaker. The end effect of the short motor was solved in 3D for our machine only. The rule for ring gear walls was fitted to our 80 mm machine; finite elements on three other rings agreed within 6%. The report says when a ring lies outside the fitted range.
- The planet pins lean over the tooth face under load. We solved that for our own carrier only (stage 2: 11.7 µm in 7075 aluminium, 9.3 in titanium). For yours the tool scales it with the pin force and with the wedges between the carrier plates, then proposes a taper to grind on the second planets, 0.85 of the lean. The report gives lean, taper and the landing check without any taper. A real solution needs `ngsolve` and `analysis/gear/carrier_solid.py`. The tool does not make the wedges thicker for you.
- **The pin holes of the output carrier are not checked for fatigue.** The tool builds that carrier in 7075 aluminium. Our own knee, also in 7075, would have cracked there if it ran a lot (safety 0.83, where 1 is wanted), and needed titanium. Your joint may load its pins less, as the 60 N·m example does, but nobody has computed it: see `analysis/gear/pin_hole.py`.
- The landing check, a single hit at twice the peak torque, uses the stricter of our two ways to share load along a tooth. By that reading our own knee reaches 0.98 of the 1 we ask of yours.
- The play and preload limits of the output bearing in the build steps were chosen for our 80 mm machine.
- The torque allowance, x0.83 at worst, comes from comparing our solver with published motors, not with yours.
- Heat uses a human knee's walk and squat scaled by robot mass, whatever joint you build.
- Housing stress and the drive electronics are not checked for a remix.
- Two-stage planetary gears and a motor with the rotor inside only.
- `page.html` shows your machine but not the map of all motors, which is drawn for 140 N·m.
- `pypardiso` is optional and makes each field solve faster on Intel and AMD. Without it SciPy's own solver is used.
