# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> buoy_moves.png: the buoy from four sides and from below
# the waterline line, the idle bob at four moments, and the ring one-shot at six moments (side view, so the bell's swing shows)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/buoy/'
S0 = dict(t=0, still=True)
F = [('front 3/4', S0, .6), ('right side', S0, 1.57), ('back 3/4', S0, 3.7), ('left side', S0, -1.57), ('low, at the waterline', S0, .3),
     ('idle bob 0.0 s', dict(t=0.0), .6), ('idle bob 1.2 s', dict(t=1.2), .6), ('idle bob 2.4 s', dict(t=2.4), .6), ('idle bob 3.6 s', dict(t=3.6), .6),
     ('ring 0.08 s', dict(t=0, act='ring', at=.08), 1.57), ('ring 0.3 s', dict(t=0, act='ring', at=.3), 1.57), ('ring 0.9 s', dict(t=0, act='ring', at=.9), 1.57),
     ('ring 1.5 s', dict(t=0, act='ring', at=1.5), 1.57), ('ring 2.2 s', dict(t=0, act='ring', at=2.2), 1.57), ('ring 3.0 s', dict(t=0, act='ring', at=3.0), 1.57)]
job = {'js': ['/models/mere/buoy/out/test/mere.js'], 'tex': ['/models/mere/buoy/out/test/mere.tex.json'], 'w': 300, 'h': 380, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    cam = {'yaw': yaw, 'pitch': .22, 'dist': 5.6, 'fov': 30, 'target': [0, .85, 0]}
    if nm.startswith('low'): cam = {'yaw': yaw, 'pitch': -.02, 'dist': 5.0, 'fov': 32, 'target': [0, .75, 0]}
    job['shots'].append({'make': 'makeBellBuoy', 'pose': pose, 'cam': cam, 'bg': '#e3b88c', 'ground': 1.4 if not nm.startswith('low') else 0, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'buoy_moves.png'); print(S.size)
