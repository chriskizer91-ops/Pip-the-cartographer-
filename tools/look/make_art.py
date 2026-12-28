"""Packs Christopher's full-size painted art for the high-resolution look (shared/look.js), as shared/look-art.json.

    python3 tools/look/make_art.py

  tiles   his ground and wall paintings, 256 px each, with their average colour (the shader uses each painting as
          detail over a colour, so it needs to know what "average" is)
  moods   for each kind of level: his sky (2048 px wide) and his far mountains (cut out of their green screen)
A level's page carries only the tiles and its own mood (levels/build.py)."""
import base64, io, json, os
import numpy as np
from PIL import Image, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORLD = os.path.join(ROOT, 'art/reference/world'); EPIC = os.path.join(ROOT, 'art/reference/epic')
# in the order of LAND.TILE (shared/land.js)
TILES = [('grass', WORLD + '/tile_clover_grass_a.png'), ('sand', EPIC + '/T1_beach_sand.png'), ('block', EPIC + '/T2_sandstone_block_wall.png'),
         ('wet', EPIC + '/T3_wet_shore_sand.png'), ('cobble', WORLD + '/tile_cobblestone_b.png'), ('plank', WORLD + '/tile_plank_bridge.png'),
         ('water', EPIC + '/T6_still_mere_water.png'), ('dirt', WORLD + '/tile_dirt_path_b.png'), ('roof', EPIC + '/T4_terracotta_roof.png'),
         ('plaster', EPIC + '/T5_cream_plaster_wall.png'), ('cliff', EPIC + '/T14_pale_banded_cliff.png'), ('leaves', WORLD + '/tile_autumn_leaves.png'),
         ('bank', WORLD + '/tile_mossy_creekbank.png'), ('soil', WORLD + '/tile_mushroom_soil_a.png'), ('cave', EPIC + '/T11_cave_rock_wall.png'), ('bark', EPIC + '/T9_giant_bark_wall.png')]
MOODS = {'rise': ('sky_clover_hill', 'far_mountains_meadow_a'), 'cove': ('sky_clover_hill_b', 'far_mountains_blue_a'),
         'mere': ('sky_clover_hill_c', 'far_mountains_blue_b'), 'amber': ('sky_amber_woods_a', 'far_mountains_amber_woods'),
         'dusk': ('sky_glowcap_dusk_a', 'far_mountains_glowcap_hollow')}


def uri(im, **kw):
    b = io.BytesIO(); im.save(b, 'WEBP', method=6, **kw); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


def tile(path):
    im = Image.open(path).convert('RGB')
    if im.width > 256:
        im = im.resize((256, 256), Image.LANCZOS)
    else:
        # the 64 px pictures: enlarged with the tile wrapped round itself, so the edges still meet, then softly sharpened
        a = np.asarray(im); a = np.tile(a, (3, 3, 1)); big = Image.fromarray(a).resize((768, 768), Image.BICUBIC).filter(ImageFilter.UnsharpMask(2, 90, 2)); im = big.crop((256, 256, 512, 512))
    lin = (np.asarray(im, float) / 255) ** 2.2
    return {'src': uri(im, quality=80), 'avg': [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)]}


def mountains(name):
    a = np.asarray(Image.open(os.path.join(WORLD, name + '.png')).convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = np.clip((g - np.maximum(r, b) - 60) / 90, 0, 1); al = 1 - key
    g2 = np.minimum(g, np.maximum(r, b) * 1.0 + 25 * al); a[..., 1] = np.where(al < 1, g2, g)     # no green fringe
    top = int(np.argmax(al.max(1) > .5)); top = max(0, top - 6)
    im = Image.fromarray(np.dstack([a, al * 255]).clip(0, 255).astype(np.uint8), 'RGBA').crop((0, top, a.shape[1], a.shape[0]))
    im = im.resize((2048, round(im.height * 2048 / im.width)), Image.LANCZOS)
    return {'src': uri(im, quality=82), 'aspect': round(im.width / im.height, 4)}


out = {'tiles': [dict(name=n, **tile(p)) for n, p in TILES], 'moods': {}}
for m, (sky, mt) in MOODS.items():
    s = Image.open(os.path.join(WORLD, sky + '.png')).convert('RGB').resize((2048, 683), Image.LANCZOS)
    px = np.asarray(s); out['moods'][m] = {'sky': uri(s, quality=84), 'top': [int(v) for v in px[:4].mean((0, 1))], 'low': [int(v) for v in px[-6:].mean((0, 1))], 'mtn': mountains(mt)}
p = os.path.join(ROOT, 'shared/look-art.json'); json.dump(out, open(p, 'w'))
print('tiles', sum(len(t['src']) for t in out['tiles']) // 1024, 'KB;', {k: (len(v['sky']) + len(v['mtn']['src'])) // 1024 for k, v in out['moods'].items()}, 'KB; low', {k: v['low'] for k, v in out['moods'].items()})
