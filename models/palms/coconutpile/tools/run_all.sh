#!/bin/sh
# Coconut pile: magenta key -> three faceted coconuts fitted to the K1 drawing (bottom row second; K1 camera, 15 deg pitch) -> dense
# sculpt (~400k triangles) -> paint from the drawing (eyes once, as drawn) -> bake onto the 78-triangle game shapes (one 128 tile)
# -> meta -> packed test build -> proof images (coconutpile_cmp.png, coconutpile_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/coconutpile
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only coconutpile)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
