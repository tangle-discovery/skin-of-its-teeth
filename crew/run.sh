#!/bin/bash
# Builds every subsystem, saws the cutaway, counts.   bash crew/run.sh [names]      (kernel: manifold3d, numpy, matplotlib for lettering, numba for look.py)
cd "$(dirname "$0")"; mkdir -p out/cut view
N=${*:-$(python -c "import layout; print(*layout.SUBS)")}
echo $N | tr ' ' '\n' | xargs -P 3 -I{} sh -c '[ -f {}.py ] && (timeout 400 python {}.py 2>&1 | tail -3) || echo "{}: no file"'
python assemble.py
