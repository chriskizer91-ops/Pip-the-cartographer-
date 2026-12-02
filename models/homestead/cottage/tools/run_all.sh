#!/bin/sh
# Pip's map cottage: masks -> cameras of the four drawings fitted to the measured game shapes -> game shapes + dense sculpt (~2M triangles)
# -> paint the sculpt from the art -> bake onto the game pieces (one 1024 tile) -> meta -> packed test build -> proof images + report
# (add "fit" as the first argument to refit the cameras; the three-quarter camera's tilt is held at 24 degrees)
set -e
cd /home/claude/work/models/homestead/cottage/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
[ "$1" = "fit" ] && python3 fit.py front side back q
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1 || python3 lowbake.py | tail -1      # xatlas can crash now and then: one retry
python3 meta.py
cd /home/claude/work && python3 tools/epic/pack.py homestead --only cottage && cd models/homestead/cottage/tools
python3 cmp.py | grep -v "^\[agent"
python3 moves.py | grep -v "^\[agent"
python3 report.py > /dev/null
rm -f ../out/dense.npz ../out/dense_painted.npz
