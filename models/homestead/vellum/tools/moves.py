# frozen frames of each motion and one-shot (rendered with the game's lights by tools/epic/shoot.py), labelled -> vellum_moves.png
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/vellum/'
F = [('idle', dict(t=0.4), .5), ('idle', dict(t=2.1), .5),
     ('walk', dict(t=0.0, moving=True), .3), ('walk', dict(t=0.26, moving=True), .3), ('walk', dict(t=0.52, moving=True), .3), ('walk', dict(t=0.78, moving=True), .3),
     ('talk', dict(t=1, act='talk', at=0.6), .5), ('talk', dict(t=1, act='talk', at=1.4), .5),
     ('nod', dict(t=1, act='nod', at=0.2), 1.2), ('nod', dict(t=1, act='nod', at=0.4), 1.2),
     ('give', dict(t=1, act='give', at=0.3), .9), ('give', dict(t=1, act='give', at=0.7), .9), ('give', dict(t=1, act='give', at=1.4), .9),
     ('give', dict(t=1, act='give', at=2.6), .9), ('give', dict(t=1, act='give', at=1.4), -.4), ('give', dict(t=1, act='give', at=3.1), .9)]
job = {'js': ['/models/homestead/vellum/out/test/homestead.js'], 'tex': ['/models/homestead/vellum/out/test/homestead.tex.json'], 'w': 300, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeAuntVellum', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .12, 'dist': 9.6, 'fov': 30, 'target': [0, 1.6, 0]}, 'bg': '#e3b88c',
                         'ground': 1.6, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 8; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28))
    lab = f"{nm} {pose.get('at', pose['t']):.2f}s"; d.text((c * w + 8, r_ * (h + 28) + 4), lab, fill=(59, 32, 22), font=font)
S.save(D + 'vellum_moves.png'); print(S.size)
