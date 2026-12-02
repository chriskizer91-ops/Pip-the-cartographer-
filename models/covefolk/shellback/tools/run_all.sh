#!/bin/sh
# Shellback: camera + shape fit to the C3 sheet's four outlines -> dense sculpt (~1.5M tris) -> paint from the sheet -> cut down + bake
# (one 512 tile) -> meta.json -> packed test build -> proof images (shellback_cmp.png, shellback_moves.png) and report.json
set -e
cd /home/claude/work/models/covefolk/shellback
mkdir -p out dbg
[ -f out/shape.json ] || python3 tools/fitcam.py cams shapes cams shapes cams > out/fit.log      # slow (~25 min); delete out/shape.json to refit
python3 tools/sculpt.py > out/sculpt.log; tail -1 out/sculpt.log
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py covefolk --only shellback)
python3 tools/cmp.py | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
