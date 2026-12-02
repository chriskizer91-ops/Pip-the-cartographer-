# frozen frames of each motion and one-shot (rendered with the game's lights by tools/epic/shoot.py), labelled -> fennimore_moves.png
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/fennimore/'
F = [('idle', dict(t=0.4), .5), ('idle', dict(t=2.1), -2.4),
     ('walk', dict(t=0.0, moving=True), .3), ('walk', dict(t=0.25, moving=True), .3), ('walk', dict(t=0.49, moving=True), .3), ('walk', dict(t=0.74, moving=True), .3),
     ('cast', dict(t=1, act='cast', at=0.3), 1.3), ('cast', dict(t=1, act='cast', at=0.7), 1.3), ('cast', dict(t=1, act='cast', at=1.15), 1.3),
     ('cast', dict(t=1, act='cast', at=1.5), 1.3), ('cast', dict(t=1, act='cast', at=2.3), 1.3), ('cast', dict(t=1, act='cast', at=3.1), 1.3),
     ('reel', dict(t=1, act='reel', at=0.5), 1.2), ('reel', dict(t=1, act='reel', at=1.1), 1.2), ('reel', dict(t=1, act='reel', at=2.0), 1.2),
     ('reel', dict(t=1, act='reel', at=3.1), 1.2), ('talk', dict(t=1, act='talk', at=0.6), .5), ('talk', dict(t=1, act='talk', at=1.4), .5)]
job = {'js': ['/models/mere/fennimore/out/test/mere.js'], 'tex': ['/models/mere/fennimore/out/test/mere.tex.json'], 'w': 300, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    far = nm in ('cast', 'reel')
    job['shots'].append({'make': 'makeFennimore', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .12, 'dist': 12.5 if far else 9.0, 'fov': 30,
                         'target': [0, 1.1, 1.6 if nm == 'cast' else (.9 if far else 0)]}, 'bg': '#e3b88c', 'ground': 1.6, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l or 'rror' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 6; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28))
    lab = f"{nm} {pose.get('at', pose['t']):.2f}s"; d.text((c * w + 8, r_ * (h + 28) + 4), lab, fill=(59, 32, 22), font=font)
S.save(D + 'fennimore_moves.png'); print(S.size)
