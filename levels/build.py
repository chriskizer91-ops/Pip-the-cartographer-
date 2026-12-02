"""Builds one hand-made level into a single self-contained playable page.

    cd levels
    python3 build.py conch-cove   https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove/index.html
    python3 build.py conch-cove-1 https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove-1/index.html

Like builder/build.py, it reads the game's own model code straight out of src/app.js (never copies or
edits src/). Then it adds the shared runtime (shared/pieces.js, room.js, world.js, play.js, land.js, plants.js),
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
           'makeFloraMat', 'makeFloraMossyBoulder', 'makeFloraSmallRock', 'makeFloraFlowerBush',
           # the real models, for the hand-made levels (Christopher, Dec 1 2026: swap every stand-in for the real models)
           'makeBramble', 'makeTreasureChest', 'makeSparkleRing', 'makeMosslug', 'makeGlimmerwing', 'makePuffcap', 'makeBramblehog', 'makeRootback',
           'makeThistleShield', 'makeStarCompass', 'makeEmberAcorn', 'makeGaleFeather', 'makeGlowcapLantern',
           'makeSignpost', 'makeFence', 'makeBounceMushroom', 'makeTorch', 'makeWindmill', 'makeFloraOak', 'makeFloraBirch', 'makeFloraPine',
           # and their materials
           'makeBrambleBakeMat', 'makeFindsMat', 'makeFindsFxMat', 'makeMosslugBakeMat', 'makeGlimmerwingMat', 'makePuffcapBakeMat', 'makeBramblehogMat',
           'makeRootbackMat', 'makeRelicsMat', 'makeRelicsRingMat', 'makeCharmsMat', 'makeBuildsMat', 'makeBuildsFxMat',
           # batch 2 (Homestead, Lake), the survey kit and the cove pieces the guide lets Windmill Rise and Mirrormere reuse
           'makeMapCottage', 'makeAuntVellum', 'makeScarecrow', 'makeStoneWell', 'makeLaundryLine', 'makeTurnipPatch', 'makeHaystack',
           'makeWheelbarrow', 'makeDrawbridge', 'makeSunkenBelfry', 'makeWillow', 'makeCattails', 'makeLilyPad', 'makeMooringPost',
           'makeLogRaft', 'makeBellBuoy', 'makeHeronStatue', 'makeFrogStone', 'makeBoardwalk', 'makePondskater', 'makeFennimore',
           'makeSurveyPin', 'makeSurveyTripod', 'makeMapCorner', 'makeRolledMap', 'makeInkBottle', 'makeMapBoard', 'makeSpyglass',
           'makeJetty', 'makeConchPost', 'makeDriftwood']
for name in EXPORTS:
    if not re.search(r'(function|const|let|class)\s+' + name + r'\b', models + m.group(0)):
        fail('could not find ' + name)
block = ('/* ======================= the game\'s own models, read from src/app.js ======================= */\n'
         'const MODELS = (() => {\nconst TEX = window.__TEX;\n' + m.group(0) + models +
         '\nreturn { ' + ', '.join(EXPORTS) + ' };\n})();\n')

art = json.load(open(os.path.join(ROOT, 'shared', 'room-art.json')))
art['types'] = {'clover_meadow': art['types']['clover_meadow']}   # sky_clover_hill and the blue mountains, as the plan says

# Christopher's epic texture tiles the land uses (64 px, nearest filtering), as data for shared/land.js
import base64
TILES = {'T1': 'T1_beach_sand', 'T2': 'T2_sandstone_block_wall', 'T3': 'T3_wet_shore_sand', 'T4': 'T4_terracotta_roof', 'T5': 'T5_cream_plaster_wall', 'T14': 'T14_pale_banded_cliff'}
landtiles = {k: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(ROOT, 'art', 'reference', 'epic', v + '.png'), 'rb').read()).decode() for k, v in TILES.items()}

lj = os.path.join(HERE, level, 'level.js')
title = re.search(r"name: '([^']+)', subtitle: '([^']*)'", open(lj).read())
js = '\n'.join(["import * as THREE from 'three';", 'const LANDTILES = ' + json.dumps(landtiles) + ';', block] +
               [open(os.path.join(ROOT, 'shared', f)).read() for f in ('pieces.js', 'room.js', 'world.js', 'play.js', 'land.js', 'plants.js')] +
               [open(os.path.join(HERE, k)).read() for k in sorted(os.listdir(HERE)) if k.endswith('-kit.js')] +   # every kit: cove-kit.js, and any a level adds
               [open(lj).read(), open(os.path.join(HERE, 'page.js')).read()])
s = open(os.path.join(HERE, 'shell.html')).read()
s = s.replace('__TITLE__', (title.group(1) + ' · ' + title.group(2)) if title else level)
s = s.replace('__TEXJSON__', open(os.path.join(ROOT, 'src', 'tex.json')).read())
s = s.replace('__ROOMART__', json.dumps(art))
s = s.replace('__THREEURL__', url)
s = s.replace('__APPJS__', js)
open(out, 'w').write(s)
print(out, len(s), 'bytes')
