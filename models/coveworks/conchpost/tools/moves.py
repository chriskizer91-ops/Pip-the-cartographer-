# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> conchpost_moves.png: the model from four sides, the idle
# swing at four moments, and the blow one-shot at six moments (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/conchpost/'
F = [('front 3/4', dict(t=0, still=True), .55), ('back 3/4', dict(t=0, still=True), 3.7), ('left side', dict(t=0, still=True), -1.57), ('right side', dict(t=0, still=True), 1.57),
     ('idle swing 0.0 s', dict(t=0.0), 1.45), ('idle swing 0.5 s', dict(t=0.5), 1.45), ('idle swing 1.0 s', dict(t=1.0), 1.45), ('idle swing 1.5 s', dict(t=1.5), 1.45),
     ('blow 0.05 s', dict(t=0, act='blow', at=.05), 1.45), ('blow 0.4 s', dict(t=0, act='blow', at=.4), 1.45), ('blow 0.9 s', dict(t=0, act='blow', at=.9), 1.45),
     ('blow 1.4 s', dict(t=0, act='blow', at=1.4), 1.45), ('blow 2.2 s', dict(t=0, act='blow', at=2.2), 1.45), ('blow 3.4 s', dict(t=0, act='blow', at=3.4), 1.45)]
job = {'js': ['/models/coveworks/conchpost/out/test/coveworks.js'], 'tex': ['/models/coveworks/conchpost/out/test/coveworks.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeConchPost', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .2, 'dist': 6.6, 'fov': 30, 'target': [.6, 1.4, 0]}, 'bg': '#e3b88c',
                         'ground': 1.6, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'conchpost_moves.png'); print(S.size)
