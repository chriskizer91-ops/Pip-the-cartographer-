# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> frogstone_moves.png: the frog stone from six sides
# (still) and the leaves' wind sway at four moments (the only motion; the stone never moves)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/frogstone/'
S0 = dict(t=0, still=True)
F = [('front 3/4', S0, .35), ('front', S0, 0.), ('left side', S0, 1.57), ('back 3/4', S0, 2.6), ('back', S0, 3.14), ('right side', S0, -1.57),
     ('sway 0.0 s', dict(t=0.0), .35), ('sway 0.7 s', dict(t=.7), .35), ('sway 1.4 s', dict(t=1.4), .35), ('sway 2.1 s', dict(t=2.1), .35)]
job = {'js': ['/models/mere/frogstone/out/test/mere.js'], 'tex': ['/models/mere/frogstone/out/test/mere.tex.json'], 'w': 340, 'h': 320, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    cam = {'yaw': yaw, 'pitch': .25, 'dist': 6.2, 'fov': 30, 'target': [0.1, .85, 0]}
    job['shots'].append({'make': 'makeFrogStone', 'pose': pose, 'cam': cam, 'bg': '#e3b88c', 'ground': 1.8, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 5; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'frogstone_moves.png'); print(S.size)
