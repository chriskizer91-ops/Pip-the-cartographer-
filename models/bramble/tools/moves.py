# frozen frames of each animation in a labelled grid -> bramble_moves.png (wave seen from his right, the rest from his left)
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/bramble/'
F = [('idle', 'idle', 0.0, 0), ('idle look-round', 'idle', 1.2, .5), ('idle look-round', 'idle', 1.2, -.5),
     ('walk', 'walk', 0.0, 0), ('walk', 'walk', 0.25, 0), ('walk', 'walk', 0.5, 0), ('walk', 'walk', 0.75, 0),
     ('wave', 'wave', 0.35, 0), ('wave', 'wave', 0.6, 0), ('wave', 'wave', 0.85, 0), ('wave', 'wave', 1.95, 0),
     ('talk', 'talk', 0.3, 0), ('talk', 'talk', 0.75, 0), ('talk', 'talk', 1.2, 0),
     ('nod', 'nod', 0.18, 0), ('nod', 'nod', 0.36, 0), ('nod', 'nod', 0.56, 0), ('nod', 'nod', 0.8, 0)]
specs = [f'{D}out/mv_{i}.png,{-0.45 if a == "wave" else 0.45},0.12,12.5,1.75,{a},{t},{lk}' for i, (_, a, t, lk) in enumerate(F)]
subprocess.run([sys.executable, D + 'tools/shot.py'] + specs, check=True)
ims = [Image.open(f'{D}out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cw, ch = int(w * .8), int(h * .5); y0 = int(h * .25); x0 = (w - cw) // 2
cols = 6; rows = (len(F) + cols - 1) // cols; S = Image.new('RGB', (cols * cw, rows * (ch + 26)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = ImageFont.load_default()
for i, ((name, a, t, lk), im) in enumerate(zip(F, ims)):
    r, c = divmod(i, cols); S.paste(im.crop((x0, y0, x0 + cw, y0 + ch)), (c * cw, r * (ch + 26) + 26)); d.text((c * cw + 8, r * (ch + 26) + 3), f'{name} {t:.2f}s', fill=(59, 32, 22), font=font)
S.save(D + 'bramble_moves.png'); print(S.size)
