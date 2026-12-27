#!/bin/bash
# Size the gears again for softer and harder landings, then choose the best machine for each. -> shock.json
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
for x in ${1:-1 1.25 1.5 1.75 2 2.5}; do python -W ignore ../../analysis/gear/run_pareto.py two --shock $x --out $PWD/shock_$x > /dev/null 2>&1 & done; wait
ls shock_{1,1.25,1.5,1.75,2,2.5}/pareto.csv >/dev/null 2>&1 && python -W ignore shock.py
