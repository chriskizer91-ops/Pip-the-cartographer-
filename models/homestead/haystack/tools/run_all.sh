#!/bin/sh
# Haystack: shapes (shapes.py, read off the K3 drawing's outline) -> camera fit (small pitch / scale / position grid) -> dense sculpt
# (~1.27M triangles) -> paint from the drawing -> bake onto the 199-triangle game shape (one 256 tile) -> meta -> packed test build
# -> proof images (haystack_cmp.png, haystack_moves.png) + report
set -e
cd /home/claude/work/models/homestead/haystack
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1      # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only haystack)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
