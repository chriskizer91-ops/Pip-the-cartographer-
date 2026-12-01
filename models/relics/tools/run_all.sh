#!/bin/sh
# relics (Glowcap Lantern + Thistle Shield): measured outlines -> faceted game shapes fitted to them + dense subdivision (~1.0M triangles)
# -> paint the dense models from the sheets (depth-tested, |n.d|^4; rivets and vines from the drawn colours) + glow mask
# -> bake onto the game shapes, one shared atlas + glow-circle swatches -> test page -> proof images
set -e
cd /home/claude/work/models/relics
python3 tools/views.py | tail -1                         # masks -> out/l_masks.png, out/s_masks.png
python3 tools/sculpt.py | tail -2                        # -> out/dense.npz, out/low_exact.npz, out/rig.json, out/sculpt_fit.png
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri|glow circle" out/paint.log
python3 tools/lowbake.py | grep -E "game tri|atlas "     # -> relics.tex.json, out/relics_atlas.png
python3 build.py                                         # -> test.html
python3 tools/cmp.py relics_cmp.png | grep -v "^\[agent"
[ -f tools/moves.py ] && python3 tools/moves.py | grep -v "^\[agent"
