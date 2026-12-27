#!/bin/bash
# Reruns the headline numbers from source, side by side. Fails if any has drifted by more than 2%, or if a part was weighed or checked in a material it is not made of.
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; T=$(mktemp -d); P=()
for n in torque demag heat blind mass; do python -W ignore check.py $n > $T/$n 2>&1 & P+=($!); done
python -W ignore check_materials.py > $T/materials 2>&1 & P+=($!)
bad=0; for p in ${P[@]}; do wait $p || bad=1; done; cat $T/*; [ $bad = 0 ] && echo "all headline numbers hold" || echo "SOMETHING DRIFTED"; exit $bad
