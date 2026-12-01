"""Shrinks Christopher's world art to game size for the room loader.

Ground tiles -> 64 x 64 PNG.  Skies -> 256 x 128 JPEG.  Far mountains and near hills ->
green screen keyed out, cropped to the painted part, 512 wide PNG with a hard alpha edge.
Writes shared/room-art.json (data URLs), which builder/build.py inlines into the page.

    python3 tools/room-art.py
"""
import base64, io, json, os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'art', 'reference', 'world')
PACK = os.path.join(ROOT, 'art', 'clover-hill-packs', 'Clover-Hill-06-Ground-Textures')

TILES = {  # ground letter -> source picture
    'g': os.path.join(W, 'tile_clover_grass_a.png'),
    'd': os.path.join(W, 'tile_dirt_path.png'),
    'c': os.path.join(W, 'tile_cobblestone_a.png'),
    'b': os.path.join(W, 'tile_mossy_creekbank.png'),
    'p': os.path.join(W, 'tile_plank_bridge.png'),
    'l': os.path.join(W, 'tile_autumn_leaves.png'),
    'm': os.path.join(W, 'tile_mushroom_soil_a.png'),
    'w': os.path.join(PACK, 'tex_water.png'),
}
TYPES = {  # room type -> sky, far mountains, near hills
    'clover_meadow': ('sky_clover_hill.png', 'far_mountains_meadow_a.png', 'near_hills_clover_meadow.png'),
    'mirror_creek': ('sky_clover_hill_b.png', 'far_mountains_blue_a.png', 'near_hills_mirror_creek.png'),
    'amber_woods': ('sky_amber_woods_a.png', 'far_mountains_amber_woods.png', 'near_hills_amber_woods_a.png'),
    'glowcap_hollow': ('sky_glowcap_dusk_a.png', 'far_mountains_glowcap_hollow.png', 'near_hills_glowcap_hollow.png'),
    'windmill_ridge': ('sky_windmill_ridge.png', 'far_mountains_windmill_ridge_a.png', 'near_hills_windmill_ridge_a.png'),
}


def url(im, fmt):
    b = io.BytesIO()
    if fmt == 'jpeg':
        im.convert('RGB').save(b, 'JPEG', quality=86)
    else:
        im.save(b, 'PNG', optimize=True)
    return f'data:image/{fmt};base64,' + base64.b64encode(b.getvalue()).decode()


def keyed(path, width=512):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = (g > 120) & (g > r * 1.35) & (g > b * 1.35)
    rows = np.where((~key).mean(1) > 0.01)[0]
    top = max(0, rows.min() - 4)
    a, key = a[top:], key[top:]
    # take the green tint off the edge pixels that stay
    spill = a[..., 1] > np.maximum(a[..., 0], a[..., 2])
    a[..., 1] = np.where(spill & ~key, np.maximum(a[..., 0], a[..., 2]) * .5 + a[..., 1] * .5, a[..., 1])
    rgba = np.dstack([a, np.where(key, 0, 255)]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    al = np.asarray(im)[..., 3]
    im.putalpha(Image.fromarray(np.where(al > 127, 255, 0).astype(np.uint8)))
    return im


out = {'tiles': {}, 'types': {}}
for k, p in TILES.items():
    out['tiles'][k] = url(Image.open(p).convert('RGB').resize((64, 64), Image.LANCZOS), 'png')
for k, (s, m, h) in TYPES.items():
    sky = Image.open(os.path.join(W, s)).convert('RGB').resize((256, 128), Image.LANCZOS)
    mi, hi = keyed(os.path.join(W, m)), keyed(os.path.join(W, h))
    out['types'][k] = {'sky': url(sky, 'jpeg'), 'mtn': url(mi, 'png'), 'hills': url(hi, 'png'),
                       'mtnAspect': mi.width / mi.height, 'hillsAspect': hi.width / hi.height}
# walls: stone blocks for the sides, flagstone for the tops, and a cracked version of each for secret walls
from PIL import ImageDraw
def cracked(im, seed):
    im = im.convert('RGB').resize((256, 256), Image.LANCZOS); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    for _ in range(4):
        x, y = r.uniform(30, 226), r.uniform(0, 50)
        for _ in range(10):
            nx, ny = x + r.uniform(-40, 40), y + r.uniform(16, 30)
            d.line([(x, y), (nx, ny)], fill=(40, 26, 18), width=12); d.line([(x + 4, y), (nx + 4, ny)], fill=(200, 190, 175), width=3)
            if r.random() < .35:   # a side branch
                bx, by = nx + r.uniform(-30, 30), ny + r.uniform(-6, 18); d.line([(nx, ny), (bx, by)], fill=(40, 26, 18), width=7)
            x, y = nx, ny
    # a warmer, darker stone so the secret wall reads as different from a step away
    a = np.asarray(im).astype(np.float32) * np.array([.86, .78, .7]); return Image.fromarray(a.clip(0, 255).astype(np.uint8))
side = Image.open(os.path.join(PACK, 'tex_stone_side.png')).convert('RGB')
top = Image.open(os.path.join(PACK, 'tex_stone_top.png')).convert('RGB')
out['walls'] = {'side': url(side.resize((64, 64), Image.LANCZOS), 'png'), 'top': url(top.resize((64, 64), Image.LANCZOS), 'png'),
                'crackSide': url(cracked(side, 3).resize((64, 64), Image.LANCZOS), 'png'), 'crackTop': url(cracked(top, 5).resize((64, 64), Image.LANCZOS), 'png')}
out['walls']['cliff'] = url(Image.open(os.path.join(PACK, 'tex_cliff.png')).convert('RGB').resize((64, 64), Image.LANCZOS), 'png')
# the coin: Christopher's painted star coin (the one the Clover Hill museum spins), cropped to the coin and
# shrunk to 64 x 64 so it has the game's pixel grain. Its rim colour comes from the darkest gold at its edge.
COIN = os.path.join(ROOT, 'reference', 'clover-hill-museum', 'assets', 'coin_front.png')
ci = Image.open(COIN).convert('RGBA'); ca = np.asarray(ci); ys, xs = np.where(ca[..., 3] > 127)
side_ = max(xs.max() - xs.min(), ys.max() - ys.min()) + 1; cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
ci = ci.crop((cx - side_ // 2, cy - side_ // 2, cx - side_ // 2 + side_, cy - side_ // 2 + side_)).resize((64, 64), Image.LANCZOS)
cf = Image.new('RGB', (64, 64), (178, 120, 20)); cf.paste(ci, (0, 0), ci)          # fill the corners with dark gold, no see-through
out['items'] = {'coin': url(cf, 'png')}
dst = os.path.join(ROOT, 'shared', 'room-art.json')
json.dump(out, open(dst, 'w'))
print(dst, os.path.getsize(dst), 'bytes')
for k, v in out['types'].items():
    print(k, {kk: (len(vv) if isinstance(vv, str) else round(vv, 2)) for kk, vv in v.items()})
