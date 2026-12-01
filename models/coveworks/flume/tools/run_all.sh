#!/bin/sh
# Water flume section: mask -> camera + shapes fitted to the K2 drawing -> dense sculpt (~1.77M triangles) -> paint from the drawing (ends
# blended so sections tile) -> bake onto the 364-triangle game shapes (one 256 tile) -> meta -> packed test build -> proof images
# (flume_cmp.png, flume_moves.png) + report
set -e
cd /home/claude/work/models/coveworks/flume
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py coveworks --only flume)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
