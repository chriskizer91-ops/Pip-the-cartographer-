#!/bin/sh
# Watermill: masks -> cameras of the four drawings fitted to the measured game shapes -> game shapes + dense sculpt (~2.3M triangles)
# -> paint the sculpt from the art -> bake onto the game pieces (one 1024 tile) -> meta -> packed test build -> proof images + report
# (add "fit" as the first argument to refit the cameras)
set -e
cd /home/claude/work/models/coveworks/watermill/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
[ "$1" = "fit" ] && python3 fit.py front side back q
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1
python3 meta.py
cd /home/claude/work && python3 tools/epic/pack.py coveworks --only watermill && cd models/coveworks/watermill/tools
python3 cmp.py | grep -v "^\[agent"
[ -f moves.py ] && python3 moves.py | grep -v "^\[agent"
[ -f report.py ] && python3 report.py > /dev/null
rm -f ../out/dense.npz ../out/dense_painted.npz
