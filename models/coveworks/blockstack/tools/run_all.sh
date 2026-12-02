#!/bin/sh
# Sandstone block stack: mask -> camera + three blocks fitted to the K2 drawing (bottom row, first) -> dense sculpt (~1.67M triangles)
# -> paint from the drawing (stone and grass apart) -> bake onto the 294-triangle game shapes (one 256 tile, pieces a, b, c with sway)
# -> meta -> packed test build -> proof images (blockstack_cmp.png, blockstack_moves.png, blockstack_vs_snapclaw.png) + report
set -e
cd /home/claude/work/models/coveworks/blockstack
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py coveworks --only blockstack)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/snapcmp.py | tail -1
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
