#!/bin/sh
# thornbug: measure outlines -> (refit spikes) -> sculpt (dense) -> paint from the art -> cut down + bake -> test page -> proof images
set -e
cd /home/claude/work/models/thornbug/tools
python3 measure.py
[ "$1" = "refit" ] && { rm -f ../out/spikes.json; python3 sculpt.py | tail -1; python3 fit_spikes.py; }
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri" ../out/paint.log
python3 lowbake.py | grep -E "game tri|atlas "
cd .. && python3 build.py && cd tools
python3 cmp.py ../thornbug_cmp.png | grep IoU
python3 moves.py | grep errors
