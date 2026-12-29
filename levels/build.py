"""Builds one hand-made level into a single self-contained playable page.

    cd levels
    python3 build.py conch-cove   https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove/index.html
    python3 build.py conch-cove-1 https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js conch-cove-1/index.html

Like builder/build.py, it reads the game's own model code straight out of src/app.js (never copies or
edits src/). Every model there is exported (each make… function and …_LIST), and the page carries only the texture
groups its models use (see "Textures" below). Then it adds the shared runtime (shared/pieces.js, room.js, world.js, play.js, land.js, plants.js, folk.js),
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
# every model: each make… function and each …_LIST in the model section, so a new model needs no list edited here
HELPERS = ['makeMat', 'B', 'MAT', 'P', 'rng', 'hashv', 'pipPlay', 'pipSetBlade', 'pipHold', 'pipMood', 'bakeSit', 'SIT', 'tex']
MAKES = re.findall(r'^function (make\w+)\s*\(', models, re.M)
LISTS = re.findall(r'^(?:const|let|var) (\w+_LIST)\b', models, re.M)
EXPORTS = HELPERS + [n for n in MAKES if n not in HELPERS] + LISTS
for name in HELPERS:
    if not re.search(r'(function|const|let|class)\s+' + name + r'\b', models + m.group(0)):
        fail('could not find ' + name)

# which texture groups each model needs. A model group's textures load the first time one of its models is made
# (thornbugInit, coveworksInit, …), so a page only needs the groups of the models it makes. Found by following the
# model section's own function calls down to its texture reads (tex('coveworks_atlas'), TEX.coveworks_rig, …).
fpos = [(x.start(), x.group(1)) for x in re.finditer(r'^(?:async )?function (\w+)\s*\(', models, re.M)]
BODY = {n: models[p:(fpos[i + 1][0] if i + 1 < len(fpos) else len(models))] for i, (p, n) in enumerate(fpos)}
CALLS = {n: set(re.findall(r'\b(\w+)\s*\(', b)) & set(BODY) - {n} for n, b in BODY.items()}
READS = {n: set(re.findall(r"(?:\btex\(\s*['\"]|\bTEX\.|__TEX\.|\bTEX\[\s*['\"])([a-z]+)", b)) for n, b in BODY.items()}
def groups_of(names):
    seen, todo, out = set(), [n for n in names if n in BODY], set()
    while todo:
        n = todo.pop()
        if n in seen: continue
        seen.add(n); out |= READS[n]; todo += CALLS[n]
    return out
art = json.load(open(os.path.join(ROOT, 'shared', 'room-art.json')))
art['types'] = {'clover_meadow': art['types']['clover_meadow']}   # sky_clover_hill and the blue mountains, as the plan says

# Christopher's epic texture tiles the land uses (64 px, nearest filtering), as data for shared/land.js
import base64
TILES = {'T1': 'T1_beach_sand', 'T2': 'T2_sandstone_block_wall', 'T3': 'T3_wet_shore_sand', 'T4': 'T4_terracotta_roof', 'T5': 'T5_cream_plaster_wall', 'T14': 'T14_pale_banded_cliff'}
landtiles = {k: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(ROOT, 'art', 'reference', 'epic', v + '.png'), 'rb').read()).decode() for k, v in TILES.items()}

lj = os.path.join(HERE, level, 'level.js')
level_src = open(lj).read()
title = re.search(r"name: '([^']+)', subtitle: '([^']*)'", level_src)
SHARED = ('pipmotion.js', 'coin-art.js', 'look.js', 'pieces.js', 'room.js', 'world.js', 'fx.js', 'view.js', 'play.js', 'combat.js', 'land.js', 'grass.js', 'plants.js', 'folk.js', 'journey.js', 'finds.js', 'glide.js', 'climb.js', 'draw.js', 'skyrace.js', 'cast.js', 'sound.js', 'life.js')
shared_src = {f: open(os.path.join(ROOT, 'shared', f)).read() for f in SHARED}
kits = {k: open(os.path.join(HERE, k)).read() for k in sorted(os.listdir(HERE)) if k.endswith('-kit.js')}   # every kit: cove-kit.js, and any a level adds
shared_src.update({f: open(os.path.join(ROOT, 'shared', f)).read() for f in ('hud.js', 'goals.js', 'shop.js')})   # the screen: hearts, buttons, talking, goals, Bramble's shop

# every model name the code asks for must exist, or the page would fail later with something unclear
def asked(src):
    return set(re.findall(r'MODELS\.(\w+)', src)) | set(re.findall(r"""['"]model:(\w+)['"]""", src)) | set(re.findall(r"""\bmake:\s*['"](make\w+)['"]""", src))
for f, src in [('levels/%s/level.js' % level, level_src)] + [('levels/' + k, v) for k, v in kits.items()] + [('shared/' + k, v) for k, v in shared_src.items()]:
    missing = sorted(n for n in asked(src) if n not in EXPORTS)
    if missing:
        sys.exit('build.py: %s asks for %s, which src/app.js does not have (its models: %s …). Check the spelling, or merge main for newer models.'
                 % (f, ', '.join(missing), ', '.join(MAKES[:8])))

block = ('/* ======================= the game\'s own models, read from src/app.js ======================= */\n'
         'const MODELS = (() => {\nconst TEX = window.__TEX;\n' +
         m.group(0).replace('function tex(key, rep = 1, alpha = false) {', 'function tex(key, rep = 1, alpha = false) {\n  if (!(key in TEX)) throw new Error("This level page has no texture \'" + key + "\'. Add its group (" + key.split("_")[0] + ") to textures: [...] in the level\'s level.js.");', 1) +
         models + '\nreturn { ' + ', '.join(EXPORTS) + ' };\n})();\n')

js = '\n'.join(["import * as THREE from 'three';", 'const LANDTILES = ' + json.dumps(landtiles) + ';', block] +
               list(shared_src.values()) + list(kits.values()) + [level_src, open(os.path.join(HERE, 'page.js')).read()] +
               ([open(os.path.join(HERE, 'game.js')).read()] if os.environ.get('GAME') else []))
# The full game (game/build.py) sets GAME to a JSON file: the world's levels, their files and Atlas sheets, and which
# level this page is. levels/game.js then adds the title, the Atlas, travel and options. A level built alone has none.
s = open(os.path.join(HERE, 'shell.html')).read()
s = s.replace('__TITLE__', (title.group(1) + ' · ' + title.group(2)) if title else level)

# Textures: only the groups this level's models use (src/tex.json holds every group and is 8.5 MB).
#  - always: Pip's own;
#  - the models named in level.js and in the kits level.js uses (COVEKIT → cove-kit.js), followed down to their textures;
#  - any extra groups the level lists as  textures: ['thornbug', 'covefolk']  (models made by shared code, such as foes).
# A model whose group is missing stops with a clear message the moment it is made.
texall = json.load(open(os.path.join(ROOT, 'src', 'tex.json')))
src_for = level_src + ''.join(v for k, v in kits.items() if re.search(r'const (\w+) = ', v) and re.search(r'\b' + re.search(r'const (\w+) = ', v).group(1) + r'\b', level_src))
names = (set(re.findall(r'\b(make[A-Z]\w*)\b', src_for)) | asked(src_for)) & set(BODY)
# a foe asked for by its kind (FOLK.foe(L, 'bramblehog', ...), { k: 'mosslug', ... }) needs its model's textures too
names |= {'make' + n for n in ('Bramblehog', 'Puffcap', 'Mosslug', 'Glimmerwing', 'Pondskater', 'Snapclaw') if re.search(r"['\"]" + n.lower() + r"['\"]", src_for)}
if 'DRAW.' in level_src: names |= {'makeMapBoard', 'makeBounceMushroom'}   # what the drawing patches put in a level (shared/draw.js)
want = groups_of({'makePip', 'makeTreasureChest'} | names) | {'thornbug', 'charms', 'relics'}   # and the items Pip may carry anywhere, with the foe every level has
listed = re.search(r'textures:\s*\[([^\]]*)\]', level_src)
if listed:
    want |= set(x for x in re.findall(r"""['"]([a-z]+)['"]""", listed.group(1)) if not x.startswith('make'))
    want |= groups_of(set(re.findall(r"""['"](make\w+)['"]""", listed.group(1))))   # a maker's name brings everything that model needs
grp = lambda k: re.match(r'[a-z]+', k).group(0)
unknown = sorted(g for g in want if not any(grp(k) == g for k in texall))
if unknown:
    sys.exit('build.py: no texture group %s in src/tex.json (groups: %s)' % (', '.join(unknown), ', '.join(sorted({grp(k) for k in texall}))))
texj = {k: v for k, v in texall.items() if grp(k) in want}
# models from Christopher's other libraries (src/extra/<group>.json, made by tools/cast/): the blades on every page, and the
# groups the level's own  cast: ['hare', …]  names
named = re.search(r"\bcast:\s*\[([^\]]*)\]", level_src)
for g in ['blades'] + (re.findall(r"['\"](\w+)['\"]", named.group(1)) if named else []):
    f = os.path.join(ROOT, 'src', 'extra', g + '.json')
    if not os.path.exists(f): sys.exit('build.py: no models group %s in src/extra (make it with tools/cast)' % g)
    texj.update(json.load(open(f)))
# the paint goes in as several small scripts, so the loading sheet can show how much of the page has really arrived (levels/shell.html)
chunks, part, n = [], {}, 0
for k, v in texj.items():
    part[k] = v; n += len(v) if isinstance(v, str) else 0
    if n > 600000: chunks.append(part); part, n = {}, 0
chunks.append(part)
s = s.replace('__TEXCHUNKS__', '<script>window.__TEX = {};</script>\n' + '\n'.join('<script>Object.assign(__TEX, %s);</script>__AT__' % json.dumps(c) for c in chunks))
s = s.replace('__LNAME__', json.load(open(os.environ['GAME']))['levels'][level]['name'] if os.environ.get('GAME') else title.group(1) if title else '')
print('textures: %s (%d KB of %d KB)' % (' '.join(sorted(want)), len(json.dumps(texj)) // 1024, len(json.dumps(texall)) // 1024))
s = s.replace('__ROOMART__', json.dumps(art))
# the painted skies, mountains and ground pictures for shared/look.js: all the tiles, and only this level's own mood
look = json.load(open(os.path.join(ROOT, 'shared', 'look-art.json')))
MOOD = {'conch-cove': 'cove', 'conch-cove-1': 'cove', 'windmill-rise': 'rise', 'mirrormere': 'mere', 'amberfall': 'amber', 'lantern-deep': 'dusk'}
look['moods'] = {k: v for k, v in look['moods'].items() if k == MOOD.get(level, 'rise')}
s = s.replace('window.__ROOMART = ', 'window.__LOOKART = ' + json.dumps(look) + '; window.__ROOMART = ', 1)

# Sounds (shared/sound.js plays them; audio/sounds.json says which file is which moment). The page carries only what
# this level uses: every effect, step and creature sound, the music, the level's background bed (its `bed: 'amb_…'`,
# else the one for its journey id), and the placed sounds its code names ('spot_waterfall', …).
# NOSOUND=1 builds a page without them.
if os.environ.get('NOSOUND'):
    s = s.replace('__SOUNDS__', 'null')
else:
    sndt = json.load(open(os.path.join(ROOT, 'audio', 'sounds.json')))
    src_all = level_src + ''.join(kits.values())
    used = set(re.findall(r"""['"]((?:amb|spot)_\w+)['"]""", src_all))
    jid = re.search(r"journey: '(\w+)'", level_src)
    BEDS = {'cove': 'amb_seaside', 'rise': 'amb_hilltop', 'mere': 'amb_creek', 'amber': 'amb_meadow'}
    if jid and jid.group(1) in BEDS and not any(u.startswith('amb_') for u in re.findall(r"bed:\s*'(\w+)'", level_src)):
        used.add(BEDS[jid.group(1)])
    used |= set(re.findall(r"bed:\s*'(\w+)'", level_src))
    if not any(u.startswith('amb_') for u in used):
        used.add('amb_meadow')
    files = {}
    for e in sndt['sounds']:
        if e['group'] in ('Sword', 'Moving', 'Steps', 'Treasure', 'Creatures', 'Map') or e['event'] == 'music' or e['event'] in used:
            for f in e['files']:
                files[f] = base64.b64encode(open(os.path.join(ROOT, 'audio', f), 'rb').read()).decode()
    s = s.replace('__SOUNDS__', json.dumps({'table': sndt, 'files': files}))
    print('sounds: %d files, %d KB (%s)' % (len(files), sum(len(v) for v in files.values()) * 3 // 4 // 1024, ', '.join(sorted(u for u in used))))
if os.environ.get('GAME'):
    gj = json.load(open(os.environ['GAME'])); gj['cur'] = level
    s = s.replace('__GAME__', json.dumps(gj))
else:
    s = s.replace('__GAME__', 'null')
s = s.replace('__THREEURL__', url)
s = s.replace('__APPJS__', js)
total, bits = len(s), s.split('__AT__'); at = 0
for i in range(len(bits) - 1):   # after each piece: how much of the page that was (the last third of the route is the building and the painting)
    at += len(bits[i]); bits[i] += '<script>BOOT.at(%.3f)</script>' % (.66 * at / total)
s = ''.join(bits)
open(out, 'w').write(s)
print(out, len(s), 'bytes')
