#!/bin/sh
# charms (Ember Acorn + Gale Feather): measured outlines -> faceted game shapes fitted to them + dense subdivision (~1.16M triangles)
# -> paint the dense models from sheets B (depth-tested, |n.d|^4) + crack/soft glow masks + fit the acorn's throw pose
# -> bake onto the game shapes, one shared atlas + art swatches (fire trail, wind ribbons) -> test page -> proof images
set -e
cd /home/claude/work/models/charms
python3 tools/views.py                                   # masks -> out/a_masks.png, out/f_masks.png
python3 tools/sculpt.py | tail -1                        # -> out/dense.npz, out/low_exact.npz, out/sculpt_fit.png
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri|throw" out/paint.log
python3 tools/lowbake.py | grep -E "game tri|atlas "      # -> charms.tex.json, out/charms_atlas.png
python3 build.py                                         # -> test.html
python3 tools/cmp.py charms_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
