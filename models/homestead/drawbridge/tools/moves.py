# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> drawbridge_moves.png: the bridge up and down from several
# sides, half way, the lower one-shot at six moments and the raise one-shot at five (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/drawbridge/'
up = lambda: dict(t=0, still=True, deck=0); dn = lambda: dict(t=0, still=True, deck=1)
F = [('up, front 3/4', up(), .5), ('up, back 3/4', up(), 3.6), ('up, left side', up(), -1.57), ('down, front 3/4', dn(), .5), ('down, back 3/4', dn(), 3.6),
     ('down, right side', dn(), 1.57), ('half way (setDeck .5)', dict(t=0, still=True, deck=.5), .5),
     ('lower 0.3 s', dict(t=0, act='lower', at=.3, deck=0), .5), ('lower 0.8 s', dict(t=0, act='lower', at=.8, deck=0), .5), ('lower 1.3 s', dict(t=0, act='lower', at=1.3, deck=0), .5),
     ('lower 1.8 s', dict(t=0, act='lower', at=1.8, deck=0), .5), ('lower 2.15 s (lands)', dict(t=0, act='lower', at=2.15, deck=0), .5), ('lower 2.3 s (bump)', dict(t=0, act='lower', at=2.3, deck=0), .5),
     ('raise 0.5 s', dict(t=0, act='raise', at=.5, deck=1), .5), ('raise 1.0 s', dict(t=0, act='raise', at=1.0, deck=1), .5), ('raise 1.5 s', dict(t=0, act='raise', at=1.5, deck=1), .5),
     ('raise 2.0 s', dict(t=0, act='raise', at=2.0, deck=1), .5), ('raise 2.45 s', dict(t=0, act='raise', at=2.45, deck=1), .5),
     ('down, from above', dn(), .3), ('up, low close (Pip eye)', up(), .25), ('banners sway (t 1.3)', dict(t=1.3, deck=1), .5)]
pitch = {18: 1.0, 19: .05}
job = {'js': ['/models/homestead/drawbridge/out/test/homestead.js'], 'tex': ['/models/homestead/drawbridge/out/test/homestead.tex.json'], 'w': 360, 'h': 300, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    dist = 9.0 if i == 19 else 17.0
    job['shots'].append({'make': 'makeDrawbridge', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch.get(i, .38), 'dist': dist, 'fov': 38, 'target': [0, 1.4, 0]}, 'bg': '#e3b88c',
                         'ground': 6.5, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 7; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'drawbridge_moves.png'); print(S.size)
