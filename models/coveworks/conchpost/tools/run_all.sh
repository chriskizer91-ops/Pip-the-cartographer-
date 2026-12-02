#!/bin/sh
# Conch post: mask -> camera + shapes fitted to the K2 drawing -> dense sculpt (~1.25M triangles) -> paint from the drawing -> bake onto
# the 295-triangle game shapes (one 256 tile) -> meta -> packed test build -> proof images (conchpost_cmp.png, conchpost_moves.png) + report
set -e
cd /home/claude/work/models/coveworks/conchpost
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py coveworks --only conchpost)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
