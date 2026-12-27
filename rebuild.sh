#!/bin/bash
# Rebuild every result, solid, drawing and the page from design.json. Independent steps run side by side; a failed step is named and the script exits 1.
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; L=scratch/rebuild; mkdir -p $L; bad=0; P="python -W ignore"
run(){ local n=$1; shift; local t=$SECONDS; if "$@" > $L/$n.log 2>&1; then echo "ok    $n ($((SECONDS-t)) s)"; else echo "FAIL  $n, see $L/$n.log"; return 1; fi; }
stage(){ local p=() x; for x in "$@"; do eval "run $x" & p+=($!); done; for x in ${p[@]}; do wait $x || bad=1; done; }
[ "$1" = page ] || {
stage "gears $P analysis/gear/winner_check.py"
stage "heat $P analysis/thermal/duty.py" "tolerances $P tolerances/stack.py --fe" "solids $P cad/actuator.py"
stage "drive $P analysis/em/drive.py" "delivered $P analysis/em/delivered.py" "breaks $P analysis/breaks.py" "costs $P analysis/cost/cost.py" "drawings $P cad/drawings.py" "loads $P analysis/structure/load_path.py" "seconds $P frontier/motor/seconds.py" "airfilm $P frontier/motor/heat.py" "punch $P frontier/edge/pull.py"
}
stage "pagedata $P page/make_data.py"
stage "weak $P making/weak.py"
stage "readme $P making/readme.py" "predictions $P making/predictions.py" "page node page/build.mjs --publish"
[ $bad = 0 ] && echo "rebuilt" || echo "something failed"; exit $bad
