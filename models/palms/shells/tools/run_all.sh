#!/bin/sh
# Seashell cluster: magenta key (pink shells: colours from 2 px inside the shells only) -> four shells laid out from picture
# measurements of the K1 drawing (bottom row third; K1 camera, 15 deg pitch) and fitted to its outline -> dense sculpt (~360k
# triangles) -> paint from the drawing -> bake onto the 80-triangle game shapes (one 128 tile) -> meta -> packed test build ->
# proof images (shells_cmp.png, shells_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/shells
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only shells)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
