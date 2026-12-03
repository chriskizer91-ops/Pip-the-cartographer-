#!/bin/bash
# Build the level builder into a test folder, check its code parses, serve it,
# and run one test. Usage, from anywhere:  builder/tests/run.sh test_land.py
# Screenshots land in $PIPTEST/shots (default /tmp/pip-test/shots).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; W="${PIPTEST:-/tmp/pip-test}"
mkdir -p "$W/site" "$W/shots"
if [ ! -f "$W/site/three.module.js" ]; then
  (cd "$W" && npm pack three@0.170.0 >/dev/null 2>&1 && tar xzf three-0.170.0.tgz && cp package/build/three.module.js site/)
fi
(cd "$HERE/.." && python3 build.py ./three.module.js "$W/site/builder.html" >/dev/null)
python3 - "$W" <<'P'
import sys; w=sys.argv[1]; s=open(w+'/site/builder.html').read()
a=s.index('<script type="module">')+len('<script type="module">'); b=s.index('</script>',a)
open(w+'/check.mjs','w').write(s[a:b])
P
node --check "$W/check.mjs" && echo "build + syntax OK"
for t in "$@"; do cp "$HERE/$t" "$W/"; done
cd "$W/site" && python3 -m http.server 8765 >/dev/null 2>&1 & SRV=$!; sleep 1
cd "$W"; for t in "$@"; do echo "== $t"; timeout 600 python3 "$t" 2>&1 | grep -v "GPU stall" || true; done
kill $SRV 2>/dev/null || true
