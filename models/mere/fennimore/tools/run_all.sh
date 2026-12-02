#!/bin/sh
# Fennimore: hat fit -> part outlines -> dense sculpt (~2.2M tris) -> paint from the C6 sheet -> cut down + bake (one 512 tile)
# -> meta.json -> packed test build -> proof images (fennimore_cmp.png, fennimore_moves.png) and report.json
set -e
cd /home/claude/work/models/mere/fennimore
mkdir -p out dbg
[ -f out/hat.json ] || python3 tools/hatfit.py > out/hatfit.log
python3 tools/views.py > out/views.log
python3 tools/sculpt.py > out/sculpt.log; tail -1 out/sculpt.log
FN_REFIT=1 python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU" out/paint.log
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1      # xatlas packing can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only fennimore)
python3 tools/cmp.py | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
