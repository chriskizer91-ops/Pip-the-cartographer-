#!/bin/sh
# Wheelbarrow: shapes (shapes.py, read off the K3 drawing through a nominal camera) -> camera fit (yaw / pitch / scale / position grid)
# -> dense sculpt (~1.7M triangles) -> paint from the drawing -> bake onto the 234-triangle game shape (one 256 tile, pieces body + wheel)
# -> meta -> packed test build -> proof images (wheelbarrow_cmp.png, wheelbarrow_moves.png) + report
set -e
cd /home/claude/work/models/homestead/wheelbarrow
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1      # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only wheelbarrow)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
