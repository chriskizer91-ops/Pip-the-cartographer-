"""Builds builder/index.html: one self-contained page.

It does NOT copy the models. It reads the game's own model code straight out of src/app.js
(everything from the top of the file down to the RENDERER + BACKDROP section, plus the texture
loader), so whenever Pip, the Thornbug or the trees change in src/, rebuilding the builder picks
the new versions up. src/ is never written to.

    cd builder
    python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js index.html [room types]

Room types default to clover_meadow (the only one this first slice uses); pass a comma list,
or "all", to include more skies and backdrops.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
url, out = sys.argv[1], sys.argv[2]
want = sys.argv[3] if len(sys.argv) > 3 else 'all'


def fail(msg):
    sys.exit('build.py: ' + msg + '\nThe model code in src/app.js has moved. Update the markers in builder/build.py.')


app = open(os.path.join(ROOT, 'src', 'app.js')).read()
START, STOP = 'const V3 = THREE.Vector3', '/* ======================= RENDERER + BACKDROP'
if START not in app or STOP not in app:
    fail('could not find the model section markers')
models = app[app.index(START):app.index(STOP)]
m = re.search(r'const loader = new THREE\.TextureLoader\(\);\nfunction tex\(.*?\n}\n', app, re.S)
if not m:
    fail('could not find the texture loader')
EXPORTS = ['makeMat', 'B', 'MAT', 'P', 'rng', 'hashv', 'makePip', 'pipPlay', 'pipSetBlade', 'pipHold', 'pipMood', 'bakeSit', 'SIT', 'makeThornbug', 'makeOak', 'makePine', 'makeBush', 'makeRock', 'tex']
for name in EXPORTS:
    if not re.search(r'(function|const|let|class)\s+' + name + r'\b', models + m.group(0)):
        fail('could not find ' + name)
block = ('/* ======================= the game\'s own models, read from src/app.js by builder/build.py ======================= */\n'
         'const MODELS = (() => {\nconst TEX = window.__TEX;\n' + m.group(0) + models +
         '\nreturn { ' + ', '.join(EXPORTS) + ' };\n})();\n')

art = json.load(open(os.path.join(ROOT, 'shared', 'room-art.json')))
types = list(art['types']) if want == 'all' else want.split(',')
art['types'] = {k: v for k, v in art['types'].items() if k in types}

js = '\n'.join([
    "import * as THREE from 'three';",
    block,
    open(os.path.join(ROOT, 'shared', 'pipmotion.js')).read(),
    open(os.path.join(ROOT, 'shared', 'look.js')).read(),
    open(os.path.join(ROOT, 'shared', 'pieces.js')).read(),
    open(os.path.join(ROOT, 'shared', 'room.js')).read(),
    open(os.path.join(ROOT, 'shared', 'world.js')).read(),
    open(os.path.join(ROOT, 'shared', 'fx.js')).read(),
    open(os.path.join(ROOT, 'shared', 'view.js')).read(),
    open(os.path.join(ROOT, 'shared', 'play.js')).read(),
    open(os.path.join(ROOT, 'shared', 'combat.js')).read(),
    open(os.path.join(ROOT, 'shared', 'inkmap.js')).read(),
    open(os.path.join(HERE, 'editor.js')).read(),
])
s = open(os.path.join(HERE, 'shell.html')).read()
s = s.replace('__TEXJSON__', open(os.path.join(ROOT, 'src', 'tex.json')).read())
s = s.replace('__ROOMART__', json.dumps(art)).replace('window.__ROOMART = ', 'window.__LOOKART = ' + open(os.path.join(ROOT, 'shared', 'look-art.json')).read() + '; window.__ROOMART = ', 1)
s = s.replace('__DEMO__', json.dumps(open(os.path.join(ROOT, 'rooms', 'dungeon-demo.room.json')).read()))
s = s.replace('__THREEURL__', url)
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s), 'bytes; room types:', ', '.join(art['types']))
