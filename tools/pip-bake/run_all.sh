#!/bin/sh
# sculpt (dense) -> paint from the art -> cut down + bake -> faces -> build the test page
set -e
cd /home/claude/work
[ "$1" = "nohead" ] || python3 tools/head_carve.py | tail -1
[ "$1" = "nobody" ] || python3 tools/body_parts.py | tail -1
python3 tools/paint.py > out2/paint.log 2>&1 || { tail -5 out2/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri" out2/paint.log
python3 tools/lowbake.py | grep -E "game tri|atlas "
python3 tools/faces.py | tail -1
python3 build.py ./vendor/three.module.js test.html
