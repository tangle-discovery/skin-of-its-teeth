#!/bin/bash
# Reruns everything in RESULT-3.md, side by side (about a minute on a free machine), then the table.
cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=1; c="python frontier/edge/cycloid.py"
$c >/dev/null & $c 0.05 >/dev/null & $c 0.10 0.10 >/dev/null & $c 0.10 0.05 0.02 >/dev/null & $c 0.10 0.05 0.01 145 >/dev/null &
RATIOS=38,45,3 TAG=_hi1 $c >/dev/null & RATIOS=44,51,3 TAG=_hi2 $c >/dev/null & RATIOS=53,64,5 TAG=_hi3 $c >/dev/null &
for s in 200 340 400 470 560 660; do RATIOS=14,63,6 TAG=_s $c 0.10 0.05 0.01 $s >/dev/null & done; wait; python frontier/edge/cycloid_machine.py
