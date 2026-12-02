#!/bin/sh
# Surveyor's spyglass: masks of the three drawn views (I1 row 1) -> game shapes from the side view's profile + each view's camera fitted
# by outline overlap -> dense sculpt (~1.1M triangles) -> paint from the three views -> bake onto the 496-triangle game shapes (one 256
# tile; pieces body, draw1, draw2) -> meta -> packed test build -> proof images (spyglass_cmp.png, spyglass_moves.png, spyglass_pip.png)
# + report
set -e
cd /home/claude/work/models/survey/spyglass
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only spyglass)
python3 tools/pipjs.py
python3 tools/cmp.py | grep -E "overlap|\{"
python3 tools/pipshot.py | tail -1
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
