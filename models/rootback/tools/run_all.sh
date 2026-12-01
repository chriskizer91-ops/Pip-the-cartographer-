#!/bin/sh
# rootback: outline -> part masks -> shell/head hulls (+ each part's 3/4 centre column) -> tree from the drawing's medial axis
# -> faceted parts placed once in 3D (legs, toenails, tail, boulders, mushrooms, sprigs, acorns) -> paint from the art
# -> cut down + bake -> test page -> proof images.
# Cameras (views.py): S = 98 px/unit; 3/4 view yaw 0.404, pitch 0.055; side view pitch 0.045; fitted to the four feet in both drawings.
set -e
cd /home/claude/work/models/rootback/tools
python3 views.py
python3 masks.py
RB_H=${RB_H:-.024} python3 hull.py | grep -E "cx|tris"
python3 tree.py | tail -1
python3 sculpt.py | tail -2
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
grep -E "dense tri|eye at" ../out/paint.log
python3 cmpdense.py ../out/cmp_dense.png
RB_RES=1152 RB_Q=72 RB_TREE=1200 python3 lowbake.py | grep -E "game tri"
cd .. && python3 build.py && cd tools
python3 cmp.py ../rootback_cmp.png | grep -E "IoU|errors"
python3 moves.py
