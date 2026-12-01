# frozen frames of each animation in a labelled grid -> mosslug_moves.png
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mosslug/'
F = [('idle', 'idle', 0.0), ('idle', 'idle', 1.0), ('crawl', 'walk', 0.0), ('crawl', 'walk', 0.44), ('crawl', 'walk', 0.87), ('crawl', 'walk', 1.31),
     ('guard', 'guard', 0.15), ('guard', 'guard', 0.3), ('guard (held)', 'guard', 2.0), ('unguard', 'unguard', 0.15), ('unguard', 'unguard', 0.3), ('unguard', 'unguard', 0.6),
     ('hurt', 'hurt', 0.06), ('hurt', 'hurt', 0.2), ('hurt', 'hurt', 0.35), ('hurt', 'hurt', 0.5)]
specs = [f'{D}out/mv_{i}.png,1.3,0.25,10,1.15,{a},{t}' for i, (_, a, t) in enumerate(F)]
subprocess.run([sys.executable, D + 'tools/shot.py'] + specs, check=True)
ims = [Image.open(f'{D}out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cw, ch = int(w * .96), int(h * .44); y0 = int(h * .25); x0 = (w - cw) // 2
cols = 6; rows = (len(F) + cols - 1) // cols; S = Image.new('RGB', (cols * cw, rows * (ch + 26)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = ImageFont.load_default()
for i, ((name, a, t), im) in enumerate(zip(F, ims)):
    r, c = divmod(i, cols); S.paste(im.crop((x0, y0, x0 + cw, y0 + ch)), (c * cw, r * (ch + 26) + 26)); d.text((c * cw + 8, r * (ch + 26) + 3), f'{name} {t:.2f}s', fill=(59, 32, 22), font=font)
S.save(D + 'mosslug_moves.png'); print(S.size)
