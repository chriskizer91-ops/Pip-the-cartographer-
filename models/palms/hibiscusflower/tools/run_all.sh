#!/bin/sh
# Hibiscus flower: magenta key (pink petals kept off the screen by hue) + grid -> petal / leaf / stamen traces fitted to the K1
# drawing (middle row fourth; camera pitch 15 deg as the other plants of the sheet) -> dense sculpt (~1.6M triangles) -> paint
# from the drawing -> bake onto the 60-triangle game shapes (one 128 tile) -> meta -> packed test build -> proof images
# (hibiscusflower_cmp.png, hibiscusflower_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/hibiscusflower
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only hibiscusflower)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
