#!/bin/sh
# builds (Fence, Signpost, Bounce Mushroom, Torch, Windmill) from environment_kit_b.png (one three-quarter drawing each):
# masks -> each drawing's camera + shapes fitted to the drawn outline -> small parts placed once in 3D, dense subdivision (~2.3M
# triangles) -> paint from the art (depth-tested, |n.d|^4, per-part colour sources, mirrored / turned fills for hidden sides)
# -> bake onto the game shapes, one shared atlas + flame swatches -> test page -> proof images
# Windmill Rise upgrade: the windmill's sails are four pieces with a board each, and a balcony rings the timber band; those parts are
# not in the drawing and are painted from the drawn band / sail timber (paint.py paint_extra). BD_TPU keeps the drawn parts' texel
# density at its pre-upgrade value; BD_XK = the upgrade parts' density vs the drawn parts. The windmill is baked 4x larger (BD_MS, 22 m)
# at 2x its old texel density (BD_WK); its boards are level Ferris seats on pins (tools/clear.py checks a full turn).
set -e
cd /home/claude/work/models/builds
python3 tools/views.py | tail -1                           # -> out/masks.png
python3 tools/fit.py | grep -E "^(fence|sign|mush|torch|mill) "   # -> out/cams.json, out/params.json, out/fit_*.png
python3 tools/sculpt.py | tail -1                          # -> out/low_exact.npz, out/dense.npz, out/rig.json
python3 tools/clear.py | tail -1                           # boards vs sails / hub / shaft / balcony / each other over a full turn
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "dense tri|flame" out/paint.log
{ BD_TPU=121.7 BD_XK=0.5 BD_Q=70 python3 tools/lowbake.py || BD_TPU=121.7 BD_XK=0.5 BD_Q=70 python3 tools/lowbake.py; } | grep -E "game tri|atlas "   # -> builds.tex.json, out/builds_atlas.png
python3 build.py                                           # -> test.html
python3 tools/cmp.py builds_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/ride.py | grep -v "^\[agent" | cut -c1-120          # -> windmill_ride.png
