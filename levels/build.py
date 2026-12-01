"""Builds one hand-made level into a single self-contained playable page.

    cd levels
    python3 build.py conch-cove   https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove/index.html
    python3 build.py conch-cove-1 https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove-1/index.html

Like builder/build.py, it reads the game's own model code straight out of src/app.js (never copies or
edits src/), and the model builder's finished epic groups (EPIC below, read from the epic-models branch). Then it adds the
shared runtime (shared/pieces.js, room.js, world.js, play.js, land.js, plants.js, folk.js),
every kit in levels/ (*-kit.js, such as cove-kit.js), the level's own level.js, and the page every level shares (page.js,
shell.html). The level's title comes from its LEVEL.name.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
level, url, out = sys.argv[1], sys.argv[2], sys.argv[3]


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
EXPORTS = ['makeMat', 'B', 'MAT', 'P', 'rng', 'hashv', 'makePip', 'pipPlay', 'makeThornbug', 'makeOak', 'makePine', 'makeBush', 'makeRock', 'tex',
           'makeFloraMat', 'makeFloraMossyBoulder', 'makeFloraSmallRock', 'makeFloraFlowerBush', 'makeThornbug2', 'makeBramble']

# the model builder's finished epic groups (docs/models-epic.md on the epic-models branch), read-only:
# from models/<group>/ if this checkout has them, otherwise straight out of git (origin/epic-models)
import subprocess
EPIC = {'covefolk': ['makeOdo', 'makeSnapclaw', 'makeShellback']}
def epic_file(group, name):
    f = os.path.join(ROOT, 'models', group, name)
    if os.path.exists(f):
        return open(f).read()
    try:
        return subprocess.run(['git', '-C', ROOT, 'show', 'origin/epic-models:models/%s/%s' % (group, name)], check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError:
        sys.exit('build.py: could not read models/%s/%s. Run: git fetch origin epic-models:refs/remotes/origin/epic-models' % (group, name))
epic_js = ''.join('\n/* <<EPIC %s>> read from the model builder */\n' % g + epic_file(g, g + '.js') for g in EPIC)
epic_tex = {}
for g in EPIC:
    epic_tex.update(json.loads(epic_file(g, g + '.tex.json')))
for name in EXPORTS:
    if not re.search(r'(function|const|let|class)\s+' + name + r'\b', models + m.group(0)):
        fail('could not find ' + name)
block = ('/* ======================= the game\'s own models, read from src/app.js ======================= */\n'
         'const MODELS = (() => {\nconst TEX = window.__TEX;\n' + m.group(0) + models + epic_js +
         '\nreturn { ' + ', '.join(EXPORTS + [n for g in EPIC for n in EPIC[g]]) + ' };\n})();\n')

art = json.load(open(os.path.join(ROOT, 'shared', 'room-art.json')))
art['types'] = {'clover_meadow': art['types']['clover_meadow']}   # sky_clover_hill and the blue mountains, as the plan says

# Christopher's epic texture tiles the land uses (64 px, nearest filtering), as data for shared/land.js
import base64
TILES = {'T1': 'T1_beach_sand', 'T2': 'T2_sandstone_block_wall', 'T3': 'T3_wet_shore_sand', 'T4': 'T4_terracotta_roof', 'T5': 'T5_cream_plaster_wall', 'T14': 'T14_pale_banded_cliff'}
landtiles = {k: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(ROOT, 'art', 'reference', 'epic', v + '.png'), 'rb').read()).decode() for k, v in TILES.items()}

lj = os.path.join(HERE, level, 'level.js')
title = re.search(r"name: '([^']+)', subtitle: '([^']*)'", open(lj).read())
js = '\n'.join(["import * as THREE from 'three';", 'const LANDTILES = ' + json.dumps(landtiles) + ';', block] +
               [open(os.path.join(ROOT, 'shared', f)).read() for f in ('pieces.js', 'room.js', 'world.js', 'play.js', 'land.js', 'plants.js', 'folk.js')] +
               [open(os.path.join(HERE, k)).read() for k in sorted(os.listdir(HERE)) if k.endswith('-kit.js')] +   # every kit: cove-kit.js, and any a level adds
               [open(lj).read(), open(os.path.join(HERE, 'page.js')).read()])
s = open(os.path.join(HERE, 'shell.html')).read()
s = s.replace('__TITLE__', (title.group(1) + ' · ' + title.group(2)) if title else level)
texj = json.load(open(os.path.join(ROOT, 'src', 'tex.json'))); texj.update(epic_tex)
s = s.replace('__TEXJSON__', json.dumps(texj))
s = s.replace('__ROOMART__', json.dumps(art))
s = s.replace('__THREEURL__', url)
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s), 'bytes')
