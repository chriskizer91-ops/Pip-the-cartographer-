#!/bin/sh
# Turnip patch: perspective camera from the drawn border corners (K3 drawing, top row fourth; 2 x 2 m bed, 31 deg pitch) -> faceted
# shapes placed through it (border ring, soil, six double-cone turnips, 30 folded leaves) -> dense sculpt (~1.05M triangles)
# -> paint from the drawing -> bake onto the 146-triangle game shapes (one 256 tile) -> meta -> packed test build
# -> proof images (turnips_cmp.png, turnips_moves.png) + report
set -e
cd /home/claude/work/models/homestead/turnips
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/camfit.py > out/camfit.log; head -1 out/camfit.log
python3 tools/fit.py
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1      # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only turnips)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
