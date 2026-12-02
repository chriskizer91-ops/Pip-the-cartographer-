#!/bin/bash
# Builds one level for testing and runs tests against it, all in one command (a server left running is
# stopped between turns, so this starts its own each time).
#   levels/tests/run.sh <level> <test> [args...]
#   levels/tests/run.sh conch-cove-1 traps.py
#   levels/tests/run.sh conch-cove-1 walk.py
#   levels/tests/run.sh conch-cove-1 trapmap.py                 -> $OUTDIR/traps-map.png
#   levels/tests/run.sh conch-cove-1 shots.py a:phone:at=16,276 b:laptop:top c:concept:postcard
#   levels/tests/run.sh conch-cove-1 zoomout.py index.html "40,200" .25 zoom.png
#   levels/tests/run.sh conch-cove-1 moves.py                   (jump, dash and climb numbers)
# Uses /tmp/pip-level (change with PIPLEVEL=), port 8765 (change with PORT=). Pictures go to $OUTDIR.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; LEVELS="$(dirname "$HERE")"
W="${PIPLEVEL:-/tmp/pip-level}"; export PORT="${PORT:-8765}" OUTDIR="${OUTDIR:-$W/shots}" PAGE="${PAGE:-index.html}"
mkdir -p "$W/srv" "$OUTDIR"
if [ ! -f "$W/srv/three.module.js" ]; then (cd "$W" && npm pack three@0.170.0 >/dev/null 2>&1 && tar xzf three-0.170.0.tgz && cp package/build/three.module.js srv/); fi
python3 "$LEVELS/build.py" "$1" ./three.module.js "$W/srv/index.html" >/dev/null
lvl="$1"; t="$2"; shift 2
pkill -f "http.server $PORT" 2>/dev/null || true; sleep .5   # an old test server on this port would serve stale pages
(cd "$W/srv" && setsid python3 -m http.server "$PORT" </dev/null >/dev/null 2>&1 &) ; sleep 1
trap 'pkill -f "http.server $PORT" 2>/dev/null || true' EXIT   # the server goes when the test is done, so nothing is left holding the output
set +e
timeout 900 python3 "$HERE/$t" "$@" 2>&1 | grep -v "GPU stall\|404 (File not found)"
