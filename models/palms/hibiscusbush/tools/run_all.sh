#!/bin/sh
# Hibiscus bush: magenta key -> carved volume (drawn outline x round dome, camera pitch 15 deg as the sheet's palms) -> dense sculpt
# (~1.6M triangles) + flowers placed once in 3D where drawn -> paint from the drawing -> bake onto the 296-triangle game shapes
# (one 256 tile) -> meta -> packed test build -> proof images (hibiscusbush_cmp.png, hibiscusbush_moves.png) + report.json
set -e
cd /home/claude/work/models/palms/hibiscusbush
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py palms --only hibiscusbush)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
