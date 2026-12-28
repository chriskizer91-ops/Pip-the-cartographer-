import json, sys
url = sys.argv[1]
out = sys.argv[2]
s = open('shell.html').read()
s = s.replace('__TEXJSON__', open('tex.json').read())
s = s.replace('__THREEURL__', url)
js = open('app.js').read()
js = js.replace("import * as THREE from 'three';", "import * as THREE from 'three';\n" + open('../shared/pipmotion.js').read(), 1)   # how Pip moves
if 'vendor' in url: js = js.replace("setMode('pip'); resize(); tick();", "window.__dbg = { orbit, setMode, cur: () => current, scene, backdrop, bigGround, disc, camera }; setMode('pip'); resize(); tick();")
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s))
