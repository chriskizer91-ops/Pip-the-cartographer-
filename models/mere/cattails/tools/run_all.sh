#!/bin/sh
# Cattail reeds: magenta key (pool = background) + grid -> leaf / cattail / stone traces fitted to the K4 drawing (pitch 15 deg as the
# sheet's willow) -> dense sculpt (~650k triangles, a small prop) -> paint from the drawing -> bake onto the 100-triangle game shapes
# (one 128 tile) -> meta -> packed test build -> proof images (cattails_cmp.png, cattails_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/cattails
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only cattails)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
