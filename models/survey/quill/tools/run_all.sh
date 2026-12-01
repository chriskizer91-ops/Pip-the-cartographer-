#!/bin/sh
# Inkwell Quill: masks of the three drawn views (I1 row 4) -> game shapes cut from the front view's outline, the feather's depth picked by
# the edge view, each view's camera fitted by outline overlap -> dense sculpt (~1.2M triangles) -> paint from the three views (clean
# colours) + glow on the nib's point and the drop -> bake onto the 298-triangle game shapes (one 128 tile, alpha = glow; pieces body, drop)
# -> meta -> packed test build -> proof images (quill_cmp.png, quill_moves.png) + report
set -e
cd /home/claude/work/models/survey/quill
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -4
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log      # xatlas now and then crashes: one retry
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only quill)
python3 tools/viewjs.py
python3 tools/cmp.py | grep -E "overlap|\{"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
