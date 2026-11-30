#!/bin/sh
# glimmerwing: measure outlines -> (refit antennae + folded wing pose) -> sculpt (dense) -> paint from the art -> cut down + bake -> test page -> proof images
# usage: run_all.sh [refit]
set -e
cd /home/claude/work/models/glimmerwing/tools
python3 measure.py | tail -2
if [ "$1" = "refit" ]; then
  rm -f ../out/antenna.json; python3 fit_ant.py | grep final
  WSTART=6 python3 fit_wings.py | grep final      # start 6 of the restarts scored best (see out/wings_prm.json)
fi
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri" ../out/paint.log
python3 lowbake.py | grep -E "game tri|atlas "
cd .. && python3 build.py && cd tools
python3 cmp.py ../glimmerwing_cmp.png | grep -E "IoU|errors"
python3 moves.py | grep errors
