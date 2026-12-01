#!/bin/sh
# Map board: mask -> camera + shapes fitted to the K0 drawing (map outline, studs, cleat and plank ends placed from its pixels) -> dense
# sculpt (~1.2M triangles) -> paint from the drawing -> bake onto the 246-triangle game shapes (one 256 tile) -> meta -> packed test
# build -> proof images (mapboard_cmp.png, mapboard_moves.png) + report
set -e
cd /home/claude/work/models/survey/mapboard
mkdir -p out dbg
python3 tools/views.py > /dev/null
MB_FRESH=1 python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only mapboard)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
