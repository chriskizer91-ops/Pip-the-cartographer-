#!/bin/sh
# Weeping willow: magenta key + grid -> five drooping crowns + bushes fitted to the K4 drawing (top row left) -> dense sculpt
# (~1.5M triangles) -> paint from the drawing -> bake onto the ~850-triangle game shapes (one 256 tile; crown strips facing away
# share their mirror partner's texture) -> meta -> packed test build -> proof images (willow_cmp.png, willow_moves.png) + report.json
set -e
cd /home/claude/work/models/mere/willow
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | tail -1
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
for i in 1 2 3; do python3 tools/lowbake.py > out/bake.log 2>&1 && break; echo 'bake retry (xatlas)'; done     # xatlas crashes now and then: retry
tail -1 out/bake.log
test -s out/game.npz
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only willow)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
