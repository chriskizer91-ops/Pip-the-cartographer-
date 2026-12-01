# Hibiscus flower frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> hibiscusflower_moves.png: the model from four sides, the wind
# sway at four moments (front view), from above and low from the right (on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/palms/hibiscusflower/'
F = [('front 3/4', dict(t=0, still=True), .55), ('right side', dict(t=0, still=True), 1.57), ('back 3/4', dict(t=0, still=True), 3.7), ('left side', dict(t=0, still=True), -1.57),
     ('wind sway 0.0 s', dict(t=0.0), .0), ('wind sway 1.0 s', dict(t=1.0), .0), ('wind sway 2.0 s', dict(t=2.0), .0), ('wind sway 3.0 s', dict(t=3.0), .0),
     ('from above', dict(t=0, still=True), .3), ('low, from the right', dict(t=0, still=True), .9)]
CAMS = {'from above': {'yaw': .3, 'pitch': 1.2, 'dist': 2.0, 'fov': 30, 'target': [0, .3, 0]}, 'low, from the right': {'yaw': .9, 'pitch': .05, 'dist': 1.8, 'fov': 30, 'target': [0, .3, 0]}}
job = {'js': ['/models/palms/hibiscusflower/out/test/palms.js'], 'tex': ['/models/palms/hibiscusflower/out/test/palms.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeHibiscusFlower', 'pose': pose, 'cam': CAMS.get(nm, {'yaw': yaw, 'pitch': .2, 'dist': 1.9, 'fov': 30, 'target': [0, .3, 0]}), 'bg': '#e3b88c',
                         'ground': .5, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'hibiscusflower_moves.png'); print(S.size)
