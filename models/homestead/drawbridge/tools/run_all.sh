#!/bin/sh
# Drawbridge: masks -> both drawings' cameras + one shared shape fitted to the K3 drawings (hand-measured landmarks, then outlines and
# colour areas) -> dense sculpt (~1.5M triangles) -> paint from both drawings -> bake onto the game shapes (one 512 tile; pieces base,
# deck, link) -> meta -> packed test build -> proof images (drawbridge_cmp.png, drawbridge_moves.png) + report
set -e
cd /home/claude/work/models/homestead/drawbridge
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw"
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
for i in 1 2 3; do python3 tools/lowbake.py > out/bake.log 2>&1 && break; echo "bake try $i crashed (xatlas), retrying"; done; tail -1 out/bake.log   # xatlas can crash now and then
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only drawbridge)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
