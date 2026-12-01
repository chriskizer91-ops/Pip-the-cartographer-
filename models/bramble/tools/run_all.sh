#!/bin/sh
# bramble: part outlines -> sculpt (dense, ~2.2M tris: organic fields + exact faceted props) -> paint from sheet A (3/4 views fitted,
# props registered to the drawings, face from the front drawing) -> cut down + bake (one atlas) -> test page -> proof images
set -e
cd /home/claude/work/models/bramble
(pgrep -f "http.server 8765" >/dev/null || (cd /home/claude/work && nohup python3 -m http.server 8765 >/dev/null 2>&1 &))
python3 tools/views.py > out/views.log                 # traced outlines -> out/parts_*.png
python3 tools/sculpt.py > out/sculpt.log; tail -1 out/sculpt.log
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri" out/paint.log
python3 tools/lowbake.py | tail -1
python3 build.py
python3 tools/cmp.py bramble_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/scene.py | grep -v "^\[agent"
