#!/bin/sh
# Sandstone stepping block: mask -> camera + shape fitted to the K2 drawing (bottom row, second) -> dense sculpt (~1.16M triangles)
# -> paint from the drawing -> bake onto the 54-triangle game shape (one 128 tile) -> meta -> packed test build -> proof images
# (stepblock_cmp.png, stepblock_moves.png, stepblock_vs_snapclaw.png) + report
set -e
cd /home/claude/work/models/coveworks/stepblock
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py coveworks --only stepblock)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/snapcmp.py | tail -1
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
