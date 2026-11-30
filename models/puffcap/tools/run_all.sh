#!/bin/sh
# puffcap: sculpt (dense visual hull, ~1.76M tris) -> paint from sheet a -> cut down + bake -> test page -> proof images
set -e
cd /home/claude/work/models/puffcap
(pgrep -f "http.server 8765" >/dev/null || (cd /home/claude/work && nohup python3 -m http.server 8765 >/dev/null 2>&1 &))
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri|spot at|painted" out/paint.log
python3 tools/lowbake.py | tail -1
python3 build.py
python3 tools/cmp.py puffcap_cmp.png
python3 tools/moves.py
