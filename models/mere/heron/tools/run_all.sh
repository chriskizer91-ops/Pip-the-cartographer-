#!/bin/sh
# Heron statue: magenta key + corner points -> camera and plinth fit (fit.py: two stone boxes, yaw ~35, pitch ~9 deg) -> game shapes
# (shapes.py: plinth boxes, the heron's drawn outline lifted onto its upright plane and inflated, leaf cards, flowers, stems) -> dense sculpt
# (~1.1M triangles) -> paint from the drawing -> bake onto the ~390-triangle game shapes (one 256 tile; pieces stone + leaves) -> meta ->
# packed test build -> proof images (heron_cmp.png, heron_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/heron
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
(cd tools && python3 fit_view.py)
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only heron)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
# Reference: art/reference/epic/K4_wetland_kit.png, bottom row LEFT (one three-quarter drawing on a pure magenta screen).
