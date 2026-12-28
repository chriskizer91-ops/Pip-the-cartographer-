#!/bin/sh
# Builds the practice field and runs a fighting test on it:   tools/tests/combat/run.sh fight.js [arguments]
cd "$(dirname "$0")/../../.." && OUT="${OUT:-/tmp/pip-arena}" && mkdir -p "$OUT" && cp levels/three.module.js "$OUT/"
(cd levels && NOSOUND=1 python3 build.py ../tools/tests/combat/arena ./three.module.js "$OUT/index.html") > /dev/null || exit 1
if [ -n "$1" ]; then T="$1"; shift; DIST="$OUT" exec node "tools/tests/combat/$T" "$@"; fi
