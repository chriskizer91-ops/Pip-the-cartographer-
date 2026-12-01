#!/bin/sh
# builds (Fence, Signpost, Bounce Mushroom, Torch, Windmill) from environment_kit_b.png (one three-quarter drawing each):
# masks -> each drawing's camera + shapes fitted to the drawn outline -> small parts placed once in 3D, dense subdivision (~1.9M
# triangles) -> paint from the art (depth-tested, |n.d|^4, per-part colour sources, mirrored / turned fills for hidden sides)
# -> bake onto the game shapes, one shared atlas + flame swatches -> test page -> proof images
set -e
cd /home/claude/work/models/builds
python3 tools/views.py | tail -1                           # -> out/masks.png
python3 tools/fit.py | grep -E "^(fence|sign|mush|torch|mill) "   # -> out/cams.json, out/params.json, out/fit_*.png
python3 tools/sculpt.py | tail -1                          # -> out/low_exact.npz, out/dense.npz, out/rig.json
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "dense tri|flame" out/paint.log
BD_Q=80 python3 tools/lowbake.py | grep -E "game tri|atlas "   # -> builds.tex.json, out/builds_atlas.png
python3 build.py                                           # -> test.html
python3 tools/cmp.py builds_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
