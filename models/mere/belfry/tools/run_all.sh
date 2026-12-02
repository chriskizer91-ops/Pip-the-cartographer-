#!/bin/sh
# The sunken belfry, both states: masks -> leaf places from the drawn vines -> cameras of the four drawings (+ the sunk tower's lean,
# turn and waterline, fitted to the two sunk drawings) -> game shapes + dense sculpt (~2.6M triangles) -> paint the sculpt from the
# art (each state from its own two drawings) -> bake onto the game pieces (one 1024 tile) -> meta -> packed test build -> proof
# images + report.   (add "fit" as the first argument to refit the cameras and the lean)
set -e
cd /home/claude/work/models/mere/belfry/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
python3 vines.py
[ "$1" = "fit" ] && python3 fit.py whole sunk
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1 || python3 lowbake.py | tail -1      # xatlas can crash now and then: one retry
python3 meta.py
cd /home/claude/work && python3 tools/epic/pack.py mere --only belfry && cd models/mere/belfry/tools
python3 cmp.py | grep -v "^\[agent"
python3 moves.py | grep -v "^\[agent"
python3 report.py > /dev/null
rm -f ../out/dense.npz ../out/dense_painted.npz
