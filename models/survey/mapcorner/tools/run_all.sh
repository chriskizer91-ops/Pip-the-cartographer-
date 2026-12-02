#!/bin/sh
# Torn map corner: green-screen key -> torn outline (16 corners), octagonal wax seal and two ribbon tails fitted to the K0 drawing
# (top row right; face-on camera) -> curled paper, dense sculpt (~600k triangles) -> paint from the drawing (plain parchment back)
# -> bake onto the 60-triangle game shapes (one 128 tile, faint seal glow mask) -> meta -> packed test build
# -> proof images (mapcorner_cmp.png, mapcorner_moves.png) + report.json
set -e
cd /home/claude/work/models/survey/mapcorner
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only mapcorner)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
