#!/bin/sh
# Ink blot: green-screen key -> puddle outline (14 corners on the ground) and three six-sided droplet domes fitted to the K0 drawing
# (bottom row, third; camera yaw 0, pitch 28 deg) -> dense sculpt (~540k triangles) -> paint from the drawing (puddle and droplets
# each from their own cleaned pixels, no green fringe) -> bake onto the 58-triangle game shape (one 128 tile, no glow) -> meta
# -> packed test build -> proof images (inkblot_cmp.png, inkblot_moves.png) + report.json
set -e
cd /home/claude/work/models/survey/inkblot
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only inkblot)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
