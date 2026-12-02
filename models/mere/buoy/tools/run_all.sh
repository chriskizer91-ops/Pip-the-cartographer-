#!/bin/sh
# Bell buoy: magenta key + grid -> float / brackets / bent posts / ring / bell link / bell / clapper shapes placed from the K4 drawing
# (middle row, right; camera yaw 2 deg, pitch 19.5 deg) -> dense sculpt (~1.1M triangles) -> paint from the drawing (round parts' hidden
# facets from the drawn facets turned round) -> bake onto the 259-triangle game shapes (one 256 tile) -> meta -> packed test build ->
# proof images (buoy_cmp.png, buoy_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/buoy
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only buoy)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
