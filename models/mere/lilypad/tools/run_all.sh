#!/bin/sh
# Lily pad with flower: magenta key (pink petals kept off the screen by hue, the drawing's holes filled) + grid -> pad and flower fitted to
# the K4 drawing (top row, right; the round pad says the camera looks ~32 deg down here) -> dense sculpt (~680k triangles, a small prop)
# -> paint from the drawing -> bake onto the 40-triangle game shapes (one 128 tile) -> meta -> packed test build -> proof images
# (lilypad_cmp.png, lilypad_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/lilypad
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only lilypad)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
