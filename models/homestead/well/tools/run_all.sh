#!/bin/sh
# Stone well: mask -> camera + sizes fitted to the K3 drawing -> dense sculpt (~1.5M triangles) -> paint from the drawing -> bake onto
# the ~430-triangle game shapes (one 256 tile; pieces body, roller, rope, bucket) -> meta -> packed test build -> proof images
# (well_cmp.png, well_moves.png) + report
set -e
cd /home/claude/work/models/homestead/well
mkdir -p out dbg
python3 tools/views.py > /dev/null
python3 tools/fit.py | grep -E "^yaw" | cut -c1-80
python3 - <<'PY'
import json; f = json.load(open('out/fit.json')); f['P']['yw'] = .74; json.dump(f, open('out/fit.json', 'w'), indent=1)   # the drawn water line
PY
python3 tools/sculpt.py | tail -1
python3 tools/paint.py > out/paint.log 2>&1 || { tail -5 out/paint.log; echo "PAINT FAILED"; exit 1; }
python3 tools/lowbake.py | tail -1 || python3 tools/lowbake.py | tail -1        # xatlas can crash now and then: retry once
python3 tools/meta.py
(cd /home/claude/work && python3 tools/epic/pack.py homestead --only well)
python3 tools/cmp.py | grep overlap
python3 tools/moves.py | grep -v "^\[agent"
python3 tools/report.py
[ -n "$KEEP" ] || rm -f out/dense.npz out/dense_painted.npz      # big intermediates (rebuilt by this script)
