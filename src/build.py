import json, sys
url = sys.argv[1]
out = sys.argv[2]
s = open('shell.html').read()
s = s.replace('__TEXJSON__', open('tex.json').read())
s = s.replace('__THREEURL__', url)
js = open('app.js').read()
if 'vendor' in url: js = js.replace("setMode('pip'); resize(); tick();", "window.__dbg = { orbit, setMode, cur: () => current, scene, backdrop, bigGround, disc, camera }; setMode('pip'); resize(); tick();")
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s))
