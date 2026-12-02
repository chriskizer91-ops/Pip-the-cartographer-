# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> well_moves.png: the well from four sides, looking down the
# open shaft, the bucket set to 0.5 and 1 (setBucket), the crank one-shot at six moments, and a wind frame
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/well/'
F = [('front 3/4', dict(t=0, still=True), -.35), ('back 3/4', dict(t=0, still=True), 2.8), ('left side', dict(t=0, still=True), -1.57), ('right side', dict(t=0, still=True), 1.57),
     ('down the shaft (from above)', dict(t=0, still=True), -.35, 1.25), ('setBucket(0.5)', dict(t=0, still=True, bucket=.5), -.35), ('setBucket(1) bucket down', dict(t=0, still=True, bucket=1), -.35, .75),
     ('crank 0.0 s', dict(t=0, act='crank', at=0), -.35), ('crank 0.8 s', dict(t=0, act='crank', at=.8), -.35), ('crank 1.6 s (bottom)', dict(t=0, act='crank', at=1.6), -.35, .75),
     ('crank 2.4 s', dict(t=0, act='crank', at=2.4), -.35), ('crank 3.0 s', dict(t=0, act='crank', at=3.0), -.35), ('crank 3.6 s (up)', dict(t=0, act='crank', at=3.6), -.35), ('wind (leaves, rope end)', dict(t=2.3), -.35)]
job = {'js': ['/models/homestead/well/out/test/homestead.js'], 'tex': ['/models/homestead/well/out/test/homestead.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, pose, yaw, *pt) in enumerate(F):
    job['shots'].append({'make': 'makeStoneWell', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pt[0] if pt else .3, 'dist': 5.6, 'fov': 30, 'target': [0, .9, 0]}, 'bg': '#e3b88c',
                         'ground': 2.0 if not pt or pt[0] < 1 else 0, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 7; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, *_), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'well_moves.png'); print(S.size)
