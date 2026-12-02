#!/bin/sh
# Odo: part outlines -> hat fit -> dense sculpt (~2.2M tris) -> paint from the C1 sheet (+ the flag from K0) -> cut down + bake (one 512 tile)
# -> meta.json -> packed test build -> proof images (odo_cmp.png, odo_moves.png) and report.json
set -e
cd /home/claude/work/models/covefolk/odo
mkdir -p out
python3 tools/views.py > out/views.log
python3 tools/hatfit.py > out/hatfit.log; tail -1 out/hatfit.log
python3 tools/sculpt.py > out/sculpt.log; tail -1 out/sculpt.log
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU" out/paint.log
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py covefolk --only odo)
python3 tools/cmp.py | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
