# frozen frames of each animation in a labelled grid -> puffcap_moves.png
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/puffcap/'
F = [('idle', 'idle', 0.0), ('idle', 'idle', 0.65), ('walk', 'walk', 0.0), ('walk', 'walk', 0.175), ('walk', 'walk', 0.35), ('walk', 'walk', 0.525),
     ('lob', 'lob', 0.13), ('lob', 'lob', 0.26), ('lob', 'lob', 0.34), ('lob', 'lob', 0.45), ('lob', 'lob', 0.62), ('lob', 'lob', 0.85),
     ('hurt', 'hurt', 0.06), ('hurt', 'hurt', 0.2), ('hurt', 'hurt', 0.32)]
specs = [f'{D}out/mv_{i}.png,0.55,0.18,8.5,1.25,{a},{t}' for i, (_, a, t) in enumerate(F)]
subprocess.run([sys.executable, D + 'tools/shot.py'] + specs, check=True)
ims = [Image.open(f'{D}out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cw, ch = int(w * .8), int(h * .56); y0 = int(h * .2); x0 = (w - cw) // 2
cols = 6; rows = (len(F) + cols - 1) // cols; S = Image.new('RGB', (cols * cw, rows * (ch + 26)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = ImageFont.load_default()
for i, ((name, a, t), im) in enumerate(zip(F, ims)):
    r, c = divmod(i, cols); S.paste(im.crop((x0, y0, x0 + cw, y0 + ch)), (c * cw, r * (ch + 26) + 26)); d.text((c * cw + 8, r * (ch + 26) + 3), f'{name} {t:.2f}s', fill=(59, 32, 22), font=font)
S.save(D + 'puffcap_moves.png'); print(S.size)
