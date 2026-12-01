#!/bin/sh
# Giant clam: masks -> both drawings' cameras + one shared shape (shut and open lid angles) fitted to the K2 drawings -> dense sculpt
# (~1.5M triangles) -> paint from both drawings -> bake onto the 566-triangle game shapes (one 256 tile; pieces body, lid, pearl) -> meta
# -> packed test build -> proof images (clam_cmp.png, clam_moves.png) + report
set -e
cd /home/claude/work/models/coveworks/clam
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py coveworks --only clam)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
