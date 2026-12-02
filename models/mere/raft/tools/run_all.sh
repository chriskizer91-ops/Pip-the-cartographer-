#!/bin/sh
# Log raft: magenta key + grid -> five 8-sided logs / two cross-sticks / ropes / four lashings / pole fitted to the K4 drawing (middle row,
# middle; camera yaw and pitch fitted from the raft's outline) -> dense sculpt (~1.9M triangles) -> paint from the drawing -> bake onto the
# 260-triangle game shapes (one 256 tile; pieces raft + pole) -> meta -> packed test build -> proof images (raft_cmp.png, raft_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/raft
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -2
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py > out/bake.log 2>&1 || python3 tools/lowbake.py > out/bake.log 2>&1; tail -1 out/bake.log     # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only raft)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
