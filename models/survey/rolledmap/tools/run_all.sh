#!/bin/sh
# Rolled map: green-screen key -> camera + roll radius fitted to the K0 drawing (bottom row first), ribbon placed from sheet pixels
# -> dense sculpt (~350k triangles, a small prop) -> paint from the drawing -> bake onto the 96-triangle game shapes (one 128 tile)
# -> meta -> packed test build -> proof images (rolledmap_cmp.png, rolledmap_moves.png) + report.json
set -e
cd /home/claude/work/models/survey/rolledmap
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
RM_EDGE=.006 python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only rolledmap)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
