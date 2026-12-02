#!/bin/sh
# Frog standing stone: magenta key + grid -> torso / head / eyes / legs / feet / boulders hand-placed from the K4 drawing (bottom row,
# middle), camera + torso + head + boulders fitted to the drawn outline, leaves and hibiscus placed from their drawn picture points ->
# dense sculpt (~2.3M triangles) -> paint from the drawing (hidden right side mirrored, backs from the drawn fronts reflected) ->
# bake onto the 289-triangle game shapes (one 256 tile; pieces stone + plants) -> meta -> packed test build ->
# proof images (frogstone_cmp.png, frogstone_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/frogstone
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/wire.py out/fit.json
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only frogstone)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
