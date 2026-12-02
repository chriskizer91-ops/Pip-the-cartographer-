#!/bin/sh
# Mooring post: magenta key + grid -> post / coil / trailing rope / knot / fray shapes fitted to the K4 drawing (middle row, left;
# camera yaw and pitch fitted from the post's outline) -> dense sculpt (~1.0M triangles) -> paint from the drawing -> bake onto the
# 117-triangle game shapes (one 128 tile) -> meta -> packed test build -> proof images (mooring_cmp.png, mooring_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/mooring
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -2
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only mooring)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
