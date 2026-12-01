#!/bin/sh
# finds (Treasure Chest, Mossy Pedestal, Sparkle Ring, Cracked Boulder) from findables_a.png:
# masks -> cameras + shapes fitted to the drawn outlines -> dense subdivision (~2.0M triangles) -> paint from the art (depth-tested,
# |n.d|^4, mirrored / see-through fills for hidden sides) -> bake onto the game shapes, one shared atlas + light swatches
# -> test page -> proof images
set -e
cd /home/claude/work/models/finds
python3 tools/views.py | tail -1                          # -> out/masks.png
python3 tools/fit.py chest ped | tail -1                   # -> out/cams.json, out/params.json, out/fit_chest.png, out/fit_ped.png
python3 tools/fit.py boulder | tail -1                     # -> out/boulder_pts.npy, out/fit_boulder.png
python3 tools/sculpt.py | tail -1                          # -> out/low_exact.npz, out/dense.npz, out/rig.json, out/cams_game.json
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "dense tri|ring:|burst" out/paint.log
python3 tools/lowbake.py | grep -E "game tri|atlas "       # -> finds.tex.json, out/finds_atlas.png
python3 build.py                                           # -> test.html
python3 tools/cmp.py finds_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
