"""The coin's picture: Christopher's painted star coin from the Clover Hill museum (reference/clover-hill-museum/
assets/coin_front.png and coin_edge.png), made a little brighter and more vivid, as one small atlas:
  left  128 x 128  the face (both faces use it)
  right 128 x 128  the rim: a strip of the edge picture's gold, stretched round the coin
Writes shared/coin-art.js (const COIN_ART = 'data:image/png;base64,...'), which shared/pieces.js uses.
  python3 tools/coin-art.py [brightness] [saturation]      (defaults 1.12 and 1.3)"""
import os, sys, io, base64
import numpy as np
from PIL import Image, ImageEnhance
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'reference', 'clover-hill-museum', 'assets')
BRIGHT = float(sys.argv[1]) if len(sys.argv) > 1 else 1.12
SAT = float(sys.argv[2]) if len(sys.argv) > 2 else 1.3

def crop_to(im):
    a = np.asarray(im); ys, xs = np.where(a[..., 3] > 127)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def vivid(im):
    rgb = im.convert('RGB'); rgb = ImageEnhance.Color(rgb).enhance(SAT); rgb = ImageEnhance.Brightness(rgb).enhance(BRIGHT)
    out = rgb.convert('RGBA'); out.putalpha(im.getchannel('A')); return out

face = crop_to(Image.open(os.path.join(SRC, 'coin_front.png')).convert('RGBA'))
s = max(face.size); sq = Image.new('RGBA', (s, s)); sq.paste(face, ((s - face.width) // 2, (s - face.height) // 2))
face = vivid(sq.resize((128, 128), Image.LANCZOS))
bg = Image.new('RGBA', (128, 128), (200, 136, 24, 255)); bg.alpha_composite(face); face = bg   # dark gold behind the corners

edge = vivid(crop_to(Image.open(os.path.join(SRC, 'coin_edge.png')).convert('RGBA')))
# the middle of the edge picture is the rim seen side on: take its middle column band, top to bottom, as the rim's colours
e = edge.crop((edge.width // 4, edge.height // 10, edge.width * 3 // 4, edge.height * 9 // 10)).resize((128, 128), Image.LANCZOS).rotate(90)
rim = Image.new('RGBA', (128, 128), (200, 136, 24, 255)); rim.alpha_composite(e)

atlas = Image.new('RGBA', (256, 128)); atlas.paste(face, (0, 0)); atlas.paste(rim, (128, 0))
atlas = atlas.convert('RGB')
buf = io.BytesIO(); atlas.save(buf, 'PNG', optimize=True)
url = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
dst = os.path.join(ROOT, 'shared', 'coin-art.js')
open(dst, 'w').write('/* shared/coin-art.js: made by tools/coin-art.py from Christopher\'s painted museum coin. Face on the left, rim on the right. */\n'
                     'const COIN_ART = \'' + url + '\';\n')
atlas.save(os.path.join(ROOT, 'docs', 'screens', 'coin-atlas.png'))
print(dst, len(url), 'chars; brightness', BRIGHT, 'saturation', SAT)
