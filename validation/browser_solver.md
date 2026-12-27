# The field solver in the browser, against the Python one

Computed by `page/src/solve/test.mjs`; reference values by `page/src/solve/reference.py`, which runs `analysis/em/em2d.py` on 19 motors (the current design.json and a seeded draw from every class in analysis/search/runs).
This compares two programs with the same method, mesh and material tables. It shows the port is faithful. It says nothing about whether the model matches a real motor; that is validation/errors.json.

**19 of 19 pass** (torque within 2% at 12, 35 and 70 A/mm², flux linkage within 1%, same mesh, h = 1 and 1.4).
Worst on the same mesh: torque <0.0001%, flux linkage <0.0001%, vector potential 0.0003% of its maximum at a sampled node.
Worst against the values stored by the search (its looser tolerance): torque -0.19%, flux -0.07%.

## Same mesh, same inputs
| motor | slots/poles | rotor | magnets | stator / rotor iron | sector | nodes h=1 | torque error % at 3 currents, h=1 | same, h=1.4 | flux error %, h=1 / 1.4 | result |
|---|---|---|---|---|---|---|---|---|---|---|
| evolve_4:235 | 24/28 | inside | halbach | CoFe / 1018 | 1/4 antiperiodic | 2430 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_2:271 | 24/28 | inside | halbach | CoFe / 1018 | 1/4 antiperiodic | 2430 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_4:184 | 27/30 | inside | halbach | NO20 / CoFe | 1/3 periodic | 3585 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_1:54 | 24/28 | inside | parallel | NO20 / CoFe | 1/4 antiperiodic | 2646 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_1:212 | 24/28 | inside | parallel | CoFe / 1018 | 1/4 antiperiodic | 2646 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_5:56 | 30/32 | inside | parallel | CoFe / 1018 | 1/2 periodic | 6384 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_3:12 | 24/20 | inside | radial | NO20 / 1018 | 1/4 antiperiodic | 2370 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_5:9 | 42/46 | inside | radial | CoFe / 1018 | 1/2 antiperiodic | 8412 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_3:82 | 18/16 | inside | radial | NO20 / 1018 | 1/2 periodic | 3858 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_2:130 | 24/26 | outside | halbach | CoFe / 1018 | 1/2 antiperiodic | 5760 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_5:148 | 42/46 | outside | halbach | CoFe / CoFe | 1/2 antiperiodic | 8313 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_1:162 | 30/32 | outside | halbach | CoFe / CoFe | 1/2 periodic | 5421 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| evolve_4:164 | 36/44 | outside | parallel | NO20 / 1018 | 1/4 antiperiodic | 3939 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_1:153 | 12/34 | outside | parallel | CoFe / 1018 | 1/2 antiperiodic | 4578 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_3:66 | 18/16 | outside | parallel | NO20 / 1018 | 1/2 periodic | 4803 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_3:155 | 12/10 | outside | radial | NO20 / CoFe | 1/2 antiperiodic | 2940 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_1:157 | 42/46 | outside | radial | CoFe / 1018 | 1/2 antiperiodic | 8097 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| random_2:89 | 45/40 | outside | radial | NO20 / 1018 | 1/5 periodic | 3957 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |
| design.json | 36/34 | inside | halbach | CoFe / CoFe | 1/2 antiperiodic | 6432 | <0.0001 <0.0001 <0.0001 | <0.0001 <0.0001 <0.0001 | <0.0001 / <0.0001 | pass |

## What a visitor's browser runs
Coarser mesh (h = 1.4), Newton residual 3e-4, triangle diagonals restarted at each pole and tooth so that every pole is meshed alike. Four rotor positions are solved at each current; the other twenty follow from the machine's 60 degree electrical symmetry. The torque column compares with Python at h = 1, at the same two rotor positions, so it contains the error of the coarser mesh, largest at low current; the page must not quote this torque as the motor's rating. Option h:1 uses the mesh size of the search at 1.7 to 3 times the time (four motors timed).
The symmetry columns compare those frames with solving all 24 directly: largest torque difference as a percentage of the torque at 70 A/mm², and RMS difference of the potential. Times are CPU milliseconds in Node on the build machine (shared and busy), not on a phone.
| motor | torque error % at 3 currents | symmetry: torque % | symmetry: potential % | first field ms | 5 currents x 24 positions ms | all solved directly ms |
|---|---|---|---|---|---|---|
| evolve_4:235 | -4.91 -1.43 -0.92 | 0.00 | 0.38 | 113 | 620 | 1160 |
| evolve_2:271 | -4.55 -0.83 -0.39 | 0.00 | 1.20 | 29 | 261 | 1198 |
| evolve_4:184 | +1.72 +0.83 +1.40 | 0.06 | 0.22 | 26 | 448 | 1845 |
| evolve_1:54 | +2.90 +2.03 +2.79 | 0.00 | 0.19 | 18 | 260 | 1266 |
| evolve_1:212 | +9.39 +3.57 +2.31 | 0.02 | 0.99 | 21 | 230 | 953 |
| random_5:56 | -0.63 -0.37 -0.22 | 0.05 | 0.17 | 34 | 829 | 4512 |
| evolve_3:12 | +3.54 +1.60 +0.70 | 0.76 | 0.35 | 68 | 268 | 1073 |
| evolve_5:9 | -4.40 -1.92 -0.48 | 0.02 | 0.80 | 82 | 530 | 2461 |
| random_3:82 | +0.62 +0.11 +0.34 | 0.21 | 0.13 | 33 | 379 | 1714 |
| evolve_2:130 | -1.55 -0.61 -0.31 | 0.12 | 1.93 | 56 | 815 | 4517 |
| random_5:148 | -1.39 -0.81 -0.21 | 0.02 | 0.18 | 70 | 777 | 3828 |
| random_1:162 | +1.24 +0.38 -0.18 | 0.38 | 0.31 | 54 | 565 | 2544 |
| evolve_4:164 | -1.85 -1.17 -0.56 | 0.11 | 0.58 | 19 | 261 | 1233 |
| random_1:153 | -2.26 -0.29 -0.93 | 0.93 | 0.26 | 63 | 1009 | 5745 |
| random_3:66 | -0.07 +0.01 +0.99 | 0.04 | 0.14 | 43 | 764 | 4039 |
| random_3:155 | -4.43 -1.28 -1.01 | 0.55 | 0.21 | 38 | 365 | 1836 |
| random_1:157 | -9.81 -4.39 -2.90 | 0.04 | 0.99 | 64 | 278 | 852 |
| random_2:89 | -1.50 -0.99 -0.51 | 0.02 | 0.24 | 29 | 406 | 2156 |
| design.json | -5.17 -2.50 -1.40 | 0.38 | 0.48 | 47 | 623 | 3205 |

Worst: torque -9.81% against Python at h = 1; symmetry 0.93% of peak torque, 1.93% RMS in the potential.
