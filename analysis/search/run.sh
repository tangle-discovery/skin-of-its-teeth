#!/bin/bash
# full search: random stage, then evolution seeded from the elites. usage: run.sh workers random_s evolve_s
cd "$(dirname "$0")/../.."; W=$1
for i in $(seq $W); do python analysis/search/swarm.py $i $2 random & done; wait
python analysis/search/system.py
for i in $(seq $W); do python analysis/search/swarm.py $i $3 evolve & done
E=$((SECONDS+$3)); while [ $SECONDS -lt $E ]; do sleep 150; python analysis/search/system.py | tee -a scratch/evolve.log; done; wait
