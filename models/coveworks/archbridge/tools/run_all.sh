#!/bin/sh
# Stone arch footbridge: mask of the drawing -> camera + shapes fitted to the drawn outline (add "fit" as the first argument to refit;
# the fit starts from out/params.json) -> game shapes + dense sculpt (~1.5M triangles) -> paint the sculpt from the drawing -> bake onto
# the game pieces (one 512 tile) -> meta -> packed test build -> proof images + report
set -e
cd /home/claude/work/models/coveworks/archbridge/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
if [ "$1" = "fit" ]; then python3 fit.py arch left right | tail -2; python3 fit.py right --full | tail -1; fi
python3 check.py
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1
python3 meta.py
cd /home/claude/work && python3 tools/epic/pack.py coveworks --only archbridge && cd models/coveworks/archbridge/tools
python3 cmp.py | grep -v "^\[agent"
python3 moves.py | grep -v "^\[agent"
python3 report.py > /dev/null
rm -f ../out/dense.npz ../out/dense_painted.npz
