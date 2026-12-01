# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> leaningpalm_moves.png: the model from four sides, the idle
# sway at four moments, from above and from the trunk foot looking up the walk line (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/palms/leaningpalm/'
F = [('front 3/4', dict(t=0, still=True), .55), ('right side', dict(t=0, still=True), 1.57), ('back 3/4', dict(t=0, still=True), 3.7), ('left side', dict(t=0, still=True), -1.57),
     ('wind sway 0.0 s', dict(t=0.0), .0), ('wind sway 1.0 s', dict(t=1.0), .0), ('wind sway 2.0 s', dict(t=2.0), .0), ('wind sway 3.0 s', dict(t=3.0), .0),
     ('from above', dict(t=0, still=True), .3), ('walking up the trunk (Pip\'s view)', dict(t=0, still=True), .9)]
CAMS = {'from above': {'yaw': .3, 'pitch': 1.2, 'dist': 24, 'fov': 30, 'target': [3.3, 3.5, 0]}, 'walking up the trunk (Pip\'s view)': {'yaw': -1.35, 'pitch': .25, 'dist': 6.5, 'fov': 60, 'target': [3.6, 3.6, 0]}}
job = {'js': ['/models/palms/leaningpalm/out/test/palms.js'], 'tex': ['/models/palms/leaningpalm/out/test/palms.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeLeaningPalm', 'pose': pose, 'cam': CAMS.get(nm, {'yaw': yaw, 'pitch': .2, 'dist': 23, 'fov': 30, 'target': [3.2, 3.2, 0]}), 'bg': '#e3b88c',
                         'ground': 3.0, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'leaningpalm_moves.png'); print(S.size)
