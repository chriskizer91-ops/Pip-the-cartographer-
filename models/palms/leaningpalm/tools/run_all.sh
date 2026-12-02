#!/bin/sh
# Leaning palm: magenta key + grid -> trunk rings and frond traces fitted to the K1 drawing (top row middle; camera measured from the
# trunk foot) -> dense sculpt (~2.0M triangles) -> paint from the drawing -> bake onto the 366-triangle game shapes (one 256 tile)
# -> meta (crown pivot, walk line) -> packed test build -> proof images (leaningpalm_cmp.png, leaningpalm_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/leaningpalm
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only leaningpalm)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
