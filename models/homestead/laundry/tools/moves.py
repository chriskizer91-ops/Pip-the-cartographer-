# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> laundry_moves.png: the model from four sides, the wind
# (cloth swing + flutter, grass sway) at six moments from the front three-quarter view, and a gusty moment (setWind 2) seen side-on.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/laundry/'
F = [('front 3/4', dict(t=0, still=True), -.5, .25), ('back 3/4', dict(t=0, still=True), 2.6, .25), ('left side', dict(t=0, still=True), -1.57, .2),
     ('from above', dict(t=0, still=True), .3, .9),
     ('wind 0.0 s', dict(t=0.0), -.5, .25), ('wind 0.6 s', dict(t=0.6), -.5, .25), ('wind 1.2 s', dict(t=1.2), -.5, .25), ('wind 1.8 s', dict(t=1.8), -.5, .25),
     ('wind 2.4 s', dict(t=2.4), -.5, .25), ('wind 1.2 s side', dict(t=1.2), -1.45, .15), ('wind 3.6 s side', dict(t=3.6), -1.45, .15)]
job = {'js': ['/models/homestead/laundry/out/test/homestead.js'], 'tex': ['/models/homestead/laundry/out/test/homestead.tex.json'], 'w': 400, 'h': 320, 'shots': []}
for i, (nm, pose, yaw, pit) in enumerate(F):
    job['shots'].append({'make': 'makeLaundryLine', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pit, 'dist': 7.2, 'fov': 32, 'target': [0, 1.35, 0]}, 'bg': '#e3b88c',
                         'ground': 2.4, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw, pit), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'laundry_moves.png'); print(S.size)
