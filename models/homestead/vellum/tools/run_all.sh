#!/bin/sh
# Aunt Vellum: part outlines -> dense sculpt (~2.3M tris) -> paint from the C4 sheet -> cut down + bake (one 512 tile)
# -> meta.json -> packed test build -> proof images (vellum_cmp.png, vellum_moves.png) and report.json
set -e
cd /home/claude/work/models/homestead/vellum
mkdir -p out
python3 tools/views.py > out/views.log
python3 tools/sculpt.py > out/sculpt.log; tail -1 out/sculpt.log
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU" out/paint.log
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1      # xatlas packing can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only vellum)
python3 tools/cmp.py | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
