#!/bin/sh
# bramblehog: outlines -> hulls (+ view angles) -> find drawn thorns/leaves -> place them once in 3D -> dense sculpt -> paint from the art
# -> cut down + bake -> test page -> proof images. Thorn size TH_LS / TH_RS (length / base width) chosen by outline overlap.
set -e
cd /home/claude/work/models/bramblehog/tools
python3 views.py > /dev/null
python3 measure.py | tail -1
python3 hull.py | grep -E "fit|IoU|tris"
python3 detect.py
python3 place.py | grep -E "body:|ball:|thorn check"
TH_LS=1.0 TH_RS=1.45 python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "IoU|dense tri" ../out/paint.log
python3 lowbake.py | grep -E "game tri|atlas "
cd .. && python3 build.py && cd tools
python3 cmp.py ../bramblehog_cmp.png | grep -E "IoU|errors"
python3 moves.py
