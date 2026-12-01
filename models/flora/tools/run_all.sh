#!/bin/sh
# flora (oak, birch, pine, mossy boulder, small rock, flower bush) from ONE three-quarter drawing each (refs/batch6/environment_kit_b.png):
# outlines -> game shapes fitted to them (clump-sphere canopies, lofted trunks, star tiers, carved hulls, 3D flowers) + dense sculpt
# (~1.5M triangles) -> paint the dense models from the drawing (depth-tested |n.d|^4, the hidden back from the same drawing seen through)
# -> bake onto the game shapes with one shared atlas -> test page -> proof images. No web server needed (tools/page.py serves from disk).
set -e
cd /home/claude/work/models/flora
python3 tools/views.py > out/views.log                  # masks -> out/masks.png
python3 tools/sculpt.py | grep -v "^    "                # -> out/dense.npz, out/low_exact.npz, out/rig.json, out/fit.png
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "painted|done" out/paint.log
python3 tools/lowbake.py > out/bake.log; head -2 out/bake.log   # -> flora.tex.json, out/flora_atlas.png
python3 build.py                                         # -> test.html
[ -f tools/cmp.py ] && python3 tools/cmp.py flora_cmp.png | grep -v "^\[agent"
[ -f tools/moves.py ] && python3 tools/moves.py | grep -v "^\[agent"
true
