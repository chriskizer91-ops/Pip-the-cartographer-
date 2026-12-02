#!/bin/sh
# Conch horn: masks of the three drawn views (I1 row 2) -> game shapes from the side view's outline + each view's camera fitted by
# outline overlap -> dense sculpt (~1.4M triangles) -> paint from the views -> bake onto the 498-triangle game shapes (one 256 tile;
# pieces horn, rope) -> meta -> packed test build -> proof images (conchhorn_cmp.png, conchhorn_moves.png, conchhorn_pip.png) + report
set -e
cd /home/claude/work/models/survey/conchhorn
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py survey --only conchhorn)
python3 tools/pipjs.py
python3 tools/cmp.py | grep -E "overlap|\{"
python3 tools/pipshot.py | tail -1
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
