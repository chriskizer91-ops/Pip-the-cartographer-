"""Builds levels/conch-cove/index.html: one self-contained playable page of Conch Cove.

Like builder/build.py, it reads the game's own model code straight out of src/app.js (never copies
or edits src/), then adds the shared runtime (shared/*.js) and this level's code.

    cd levels/conch-cove
    python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js index.html
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
url, out = sys.argv[1], sys.argv[2]


def fail(msg):
    sys.exit('build.py: ' + msg + '\nThe model code in src/app.js has moved. Update the markers here and in builder/build.py.')


app = open(os.path.join(ROOT, 'src', 'app.js')).read()
START, STOP = 'const V3 = THREE.Vector3', '/* ======================= RENDERER + BACKDROP'
if START not in app or STOP not in app:
    fail('could not find the model section markers')
models = app[app.index(START):app.index(STOP)]
m = re.search(r'const loader = new THREE\.TextureLoader\(\);\nfunction tex\(.*?\n}\n', app, re.S)
if not m:
    fail('could not find the texture loader')
EXPORTS = ['makeMat', 'B', 'MAT', 'P', 'rng', 'hashv', 'makePip', 'pipPlay', 'makeThornbug', 'makeOak', 'makePine', 'makeBush', 'makeRock', 'tex']
for name in EXPORTS:
    if not re.search(r'(function|const|let|class)\s+' + name + r'\b', models + m.group(0)):
        fail('could not find ' + name)
block = ('/* ======================= the game\'s own models, read from src/app.js ======================= */\n'
         'const MODELS = (() => {\nconst TEX = window.__TEX;\n' + m.group(0) + models +
         '\nreturn { ' + ', '.join(EXPORTS) + ' };\n})();\n')

art = json.load(open(os.path.join(ROOT, 'shared', 'room-art.json')))
art['types'] = {'clover_meadow': art['types']['clover_meadow']}   # sky_clover_hill and the blue mountains, as the plan says

js = '\n'.join(["import * as THREE from 'three';", block] +
               [open(os.path.join(ROOT, 'shared', f)).read() for f in ('pieces.js', 'room.js', 'world.js', 'play.js')] +
               [open(os.path.join(HERE, f)).read() for f in ('cove.js', 'page.js')])
s = open(os.path.join(HERE, 'shell.html')).read()
s = s.replace('__TEXJSON__', open(os.path.join(ROOT, 'src', 'tex.json')).read())
s = s.replace('__ROOMART__', json.dumps(art))
s = s.replace('__THREEURL__', url)
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s), 'bytes')
