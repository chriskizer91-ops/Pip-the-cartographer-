#!/bin/sh
# Pondskater: masks -> cameras + shape fitted to the C5 sheet's four outlines (slow part, only with "refit": landmarks, then outline
# overlap) -> hand corrections -> dense sculpt (~1.9M tris) -> paint from the sheet -> bake onto the game pieces (one 512 tile)
# -> meta.json -> packed test build -> proof images (pondskater_cmp.png, pondskater_moves.png) and report.json
set -e
cd /home/claude/work/models/mere/pondskater/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
if [ "$1" = "refit" ] || [ ! -f ../out/fit.json ]; then
  python3 lmfit.py | tail -9
  ROUNDS=4 LEVELS=5 python3 fit.py --fresh | tail -1
  NOCAM=1 ROUNDS=2 LEVELS=5 python3 fit.py | tail -1
fi
python3 fix_hand.py
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1 || python3 lowbake.py | tail -1      # xatlas can crash now and then: one retry
python3 meta.py
(cd /home/claude/work && python3 tools/epic/pack.py mere --only pondskater)
python3 cmp.py > ../out/cmp.log; head -4 ../out/cmp.log
python3 moves.py
python3 report.py
rm -f ../out/dense.npz ../out/dense_painted.npz      # big intermediates (rebuilt by this script)
