#!/bin/sh
# Driftwood: magenta key -> faceted limbs (log with hollow end, two branches, stub) fitted to the K1 drawing (bottom row fourth; K1
# camera, 15 deg pitch) -> dense sculpt (~1M triangles) -> paint from the drawing (moss once, as drawn) -> bake onto the 117-triangle
# game shapes (one 128 tile) -> meta -> packed test build -> proof images (driftwood_cmp.png, driftwood_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/driftwood
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only driftwood)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
