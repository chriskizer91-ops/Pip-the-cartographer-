#!/bin/sh
# mosslug: sculpt (dense visual hull + shell coil, ~1.64M tris) -> paint from sheet a (flowers placed once) -> cut down + bake ->
# test page -> proof images (mosslug_cmp.png with outline overlap per view, mosslug_moves.png)
set -e
cd /home/claude/work/models/mosslug
(pgrep -f "http.server 8765" >/dev/null || (cd /home/claude/work && nohup python3 -m http.server 8765 >/dev/null 2>&1 &))
python3 tools/views.py > out/views.log            # part outlines -> out/parts.png
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri|painted|flower" out/paint.log
python3 tools/lowbake.py | tail -1
python3 build.py
python3 tools/cmp.py mosslug_cmp.png | grep -v "^\[agent"
python3 tools/moves.py | grep -v "^\[agent"
