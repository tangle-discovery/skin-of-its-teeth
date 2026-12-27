# Second code: FEniCSx against em2d.py

Every number here is **computed**. No measured motor is involved: this checks the solver, not the materials.

**Result: on five machines, torque and no-load flux agree within 1.3%. No torque or flux bug was found in `em2d.py`.**

## What is independent and what is shared
| | `em2d.py` | `check_fenics.py` |
|---|---|---|
| mesh | mapped polar strips, half machine, sliding band | gmsh, whole 360 degrees, remeshed at each rotor angle |
| elements | linear triangles | quadratic triangles, about 80 000 to 95 000 unknowns |
| slot | taper stops short of the tooth, polar steps | straight tooth sides, true taper, sharp corners |
| outside air | 4 mm | 15 mm, and the bore filled |
| torque | stress in one band | stress in the middle third of the gap, 1.5 p (lambda x i), and virtual work |

**Shared, so not tested:** the B-H curves in `materials.py` (assumed-typical) and the stacking formula H(B/0.95).

## Test machines (`analysis/em/check_fenics.json`)
Per metre of stack; peak ampere-turns per coil on the q axis; mean of 4 rotor positions in 60 electrical degrees.
The em2d results were known before these runs, so this was not a blind test; the first complete run is the one shown and nothing was tuned to match.

| machine | no-load flux, Wb/m: FEniCSx / em2d | torque 300 A-t, N·m/m | torque 1500 A-t |
|---|---|---|---|
| inrunner parallel | .0436 / .0436 (0.0%) | 206.3 / 205.6 (-0.3%) | 605.5 / 606.7 (+0.2%) |
| inrunner halbach | .0463 / .0461 (-0.5%) | 221.1 / 219.4 (-0.8%) | 677.2 / 674.1 (-0.5%) |
| outrunner parallel | .0500 / .0495 (-0.9%) | 243.2 / 240.2 (-1.2%) | 829.6 / 827.8 (-0.2%) |
| outrunner halbach | .0532 / .0526 (-1.1%) | 259.0 / 255.8 (-1.2%) | 917.7 / 914.9 (-0.3%) |

Inside FEniCSx, mean stress torque and 1.5 p (lambda x i) agree within 0.3%. Virtual work, at one position, agrees within
0.7 N·m/m (0.25% of the torque at 300 A-t).

## The machine in design.json v3 (`check_design.json`, `check_design_em2d.json`)
36 slots, 34 poles, halbach N48UH, cobalt-iron. Peak = 60 A/mm2 rms at fill 0.485 = 473.6 peak ampere-turns per coil.
Per metre of stack, before the end factor. em2d at h = 0.5.

| | FEniCSx | em2d | em2d minus FEniCSx |
|---|---|---|---|
| no-load flux, 80 C, Wb/m | .0533 | .0531 | -0.2% |
| torque 300 A-t, 80 C, N·m/m | 393.0 | 392.6 | -0.1% |
| torque at peak, 80 C | 581.9 | 579.4 (576.9 at h 0.7) | -0.4% (-0.9%) |
| torque at peak, 100 C (FEniCSx: 2 positions) | 571.7 | 569.2 | -0.4% |
| steady short from 2D inductance, ampere-turns, 100 C | 508 (saturated) | 512 (linear inductance) | +0.9% |
| 1st-percentile magnet B at peak, 100 C, T | 0.255 | 0.223 (0.269 in the search run) | see below |
| 1st-percentile magnet B at that 2D short current, 100 C, T | 0.165 | 0.153 (0.100 in the search run) | see below |

Mesh, on the v2 cross-section at peak and 100 C: 50 000, 81 000 and 155 000 unknowns give 501.63, 501.64 and 501.64 N·m/m at one position.

## Demagnetisation at 100 C (`check_short.py`, `check_design_short.json`)
Knee taken as -0.129 T: Br - mu0 mu_r 0.95 Hcj, with catalogue-type Br, Hcj and temperature slopes (**assumed**; the maker's 100 C curve would settle it).

**In plain words: a sudden short at 100 C would permanently weaken a thin edge of the side magnets.** The main magnets stay above the knee.

The steady short current is flux over inductance. The 2D inductance has no end turns, so 508 A-t is too high. On 21 bought motors the true
inductance was 1.26 to 2.53 times the 2D one, median 1.85 (`errors.json`, LK; after a mesh error was repaired later that night 1.21 to 2.39, median 1.83; the runs here keep the first numbers). Both cases are given; this motor's own ratio is unknown until one is built.

| load | current, peak A-t | 1st-percentile B, T | side-block area below knee | torque lost at peak |
|---|---|---|---|---|
| peak torque (one position) | 474 on q | 0.256 | 0.10% | |
| steady short, factor 1.26 | 403 on -d | 0.197 | 0.17% | |
| first swing, factor 1.26 (cautious) | 806 on -d | 0.041 | 0.68% | 0.7 to 1.4% |
| steady short, factor 1.85 | 275 on -d | 0.238 | 0.09% | |
| first swing, factor 1.85 (median) | 549 on -d | 0.148 | 0.29% | 0.3 to 0.8% |

- Short rows: worst of two rotor positions. No main-block area falls below the knee in any row.
- "First swing" is twice the steady current with no damping (**assumed**), not a transient solve.
- Torque lost: every element touched by a field below the knee is set to zero magnetisation, then peak torque is solved again. That is harsher than
  the real partial loss. The two ends of each range are the stress torque and 1.5 p (lambda x i); they differ because damage breaks the
  symmetry between poles and two positions do not average that out.
- With the bare 2D inductance (factor 1) the first swing gave 1.4% of side-block area. That row is superseded.
- The lowest point (-0.48 T at peak) sits on a side-block corner. It is a singularity: it falls with every refinement. Do not quote it.
- **The one gap over 3%.** Both codes use the same component and the same magnet area. On v2, same position and current, em2d gives
  0.261, 0.242, 0.275 T at h = 1, 0.5, 0.3, and FEniCSx 0.269, 0.275, 0.276 T on three meshes. So it is em2d's mesh, and it does not
  converge steadily. At search settings `demag_field` can be off by about 0.03 T, and more in the short; take margins accordingly.

## Read before trusting em2d on other shapes
`em2d.py` silently limits the tooth width (93% of the slot pitch) and the slot opening when the inputs do not fit. It solves the
clipped shape and reports nothing. None of the machines here is affected; I read this in the source and did not map where it starts.

## End effect in 3D (`analysis/em/end_effect.py`, `end_effect.json`)
Ratio of 3D to 2D flux per metre of stack; magnets and rotor ring as long as the stack. One tooth faces one pole, with the tooth pitch set
equal to the pole pitch (really 34/36). Three things of different weight, kept apart:

1. **Solved, no current.** Real B-H curve, Newton residual below 1e-8.

   | stack, mm | 8 | 12 | 13.8 | 16 |
   |---|---|---|---|---|
   | ratio | 0.978 | 0.986 | **0.987** | 0.989 |

   At 13.8 mm two meshes (25 000 and 61 000 unknowns) give 0.98745 and 0.98741. The other lengths are on the coarse mesh.
   Linear iron (mu_r 2000) gives 0.983.
2. **Proxy for fuller iron, still no current.** Magnets 1.3 times stronger push 8% more flux through the tooth: 0.995, coarse mesh. Fuller iron
   loses less at the ends here. This has no armature field, so it is a hint about load, not a result.
3. **Judgement under load: 0.98 to 0.99** (**assumed**). No loaded 3D case was solved; it was too heavy for our computer.

**A mistake on the way.** The first real-iron runs gave 0.979 (v2) and 0.969 (v3). They stopped before converging. A tighter run of the
same iteration gave 0.981, still below Newton. The likely cause is that it let axial field saturate the laminations; that is a guess, not isolated by a test.
