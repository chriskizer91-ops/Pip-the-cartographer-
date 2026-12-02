#!/bin/sh
# Surveyor's tripod: mask -> camera + sizes fitted to the K0 drawing (spyglass from its measured axis, widths and lens) -> dense sculpt
# (~1.4M triangles) -> paint from the drawing -> bake onto the ~400-triangle game shapes (one 256 tile; pieces stand, yoke, glass) ->
# meta -> packed test build -> proof images (tripod_cmp.png, tripod_moves.png) + report
set -e
cd /home/claude/work/models/survey/tripod
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only tripod)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
