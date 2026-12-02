#!/bin/sh
# snapclaw: masks -> fit the block + every drawing's camera -> fit the crab (and refine cameras) -> game pieces + dense sculpt
# -> paint the sculpt from the art (+ the cove kit's stepping-block top) -> bake onto the game pieces -> meta -> pack -> proof images
set -e
cd /home/claude/work/models/covefolk/snapclaw/tools
mkdir -p ../out ../dbg
python3 views.py > /dev/null
[ "$1" = "refit" ] && { python3 fit_shell.py | tail -1; ROUNDS=1 FEV=3000 python3 fit_crab.py | tail -1; }
python3 sculpt.py | tail -1
python3 paint.py > ../out/paint.log 2>&1 || { tail -5 ../out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 lowbake.py | tail -1
python3 meta.py
cd /home/claude/work && python3 tools/epic/pack.py covefolk --only snapclaw && cd models/covefolk/snapclaw/tools
python3 cmp.py ../snapclaw_cmp.png
python3 moves.py
python3 report.py
