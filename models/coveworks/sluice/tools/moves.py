# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> sluice_moves.png: the model from four sides, the gate set
# to 0 / 0.5 / 1 (setGate, with the wheel turned to match), the open one-shot at five moments and close at two (front three-quarter view)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/sluice/'
F = [('front 3/4 (shut)', dict(t=0, still=True), .45), ('back 3/4', dict(t=0, still=True), 3.6), ('left side', dict(t=0, still=True), -1.4), ('right side', dict(t=0, still=True), 1.45),
     ('setGate(0.5)', dict(t=0, still=True, gate=.5), .45), ('setGate(1) fully up', dict(t=0, still=True, gate=1), .45), ('fully up, from behind', dict(t=0, still=True, gate=1), 3.6),
     ('open 0.0 s', dict(t=0, act='open', at=0), .3), ('open 0.5 s', dict(t=0, act='open', at=.5), .3), ('open 1.0 s', dict(t=0, act='open', at=1.0), .3),
     ('open 1.5 s', dict(t=0, act='open', at=1.5), .3), ('open 2.0 s', dict(t=0, act='open', at=2.0), .3), ('close 0.7 s', dict(t=0, act='close', at=.7), .3), ('close 1.4 s', dict(t=0, act='close', at=1.4), .3)]
job = {'js': ['/models/coveworks/sluice/out/test/coveworks.js'], 'tex': ['/models/coveworks/sluice/out/test/coveworks.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeSluiceGate', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .22, 'dist': 7.6, 'fov': 30, 'target': [0, 1.0, 0]}, 'bg': '#e3b88c',
                         'ground': 2.0, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'sluice_moves.png'); print(S.size)
