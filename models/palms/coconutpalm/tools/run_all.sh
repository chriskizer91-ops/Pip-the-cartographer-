#!/bin/sh
# Coconut palm: magenta key + grid -> frond traces fitted to the K1 drawing (camera measured from the trunk foot) -> dense sculpt
# (~1.3M triangles) -> paint from the drawing -> bake onto the 324-triangle game shapes (one 256 tile) -> meta -> packed test build
# -> proof images (coconutpalm_cmp.png, coconutpalm_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/coconutpalm
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only coconutpalm)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
