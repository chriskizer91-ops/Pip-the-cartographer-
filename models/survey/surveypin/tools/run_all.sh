#!/bin/sh
# Survey pin: mask -> shapes placed from the K0 drawing through its camera, stones nudged to the outline -> dense sculpt (~1.3M triangles)
# -> paint from the drawing -> bake onto the ~315-triangle game shapes (one 256 tile, brass glow mask) -> meta -> packed test build
# -> proof images (surveypin_cmp.png, surveypin_moves.png) + report
set -e
cd /home/claude/work/models/survey/surveypin
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only surveypin)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
