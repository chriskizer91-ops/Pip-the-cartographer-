# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> scarecrow_moves.png: the model from four sides, the wind
# (straw sway + the arm's creak) at four moments, and the pointing arm aimed six ways with setPoint (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/scarecrow/'
F = [('front 3/4', dict(t=0, still=True), -.5), ('back 3/4', dict(t=0, still=True), 2.6), ('left side', dict(t=0, still=True), -1.57), ('right side', dict(t=0, still=True), 1.57),
     ('wind 0.0 s', dict(t=0.0), -.5), ('wind 0.7 s', dict(t=0.7), -.5), ('wind 1.4 s', dict(t=1.4), -.5), ('wind 2.1 s', dict(t=2.1), -.5),
     ('point 0 (as drawn)', dict(t=0, still=True, point=0), -.5), ('point -0.7 (front)', dict(t=0, still=True, point=-.7), -.5), ('point -1.4 (forward)', dict(t=0, still=True, point=-1.4), -.5),
     ('point +0.6 (back)', dict(t=0, still=True, point=.6), -.5), ('point +1.2 (back)', dict(t=0, still=True, point=1.2), -.5), ('point -1.4 from above', dict(t=0, still=True, point=-1.4), .3)]
job = {'js': ['/models/homestead/scarecrow/out/test/homestead.js'], 'tex': ['/models/homestead/scarecrow/out/test/homestead.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeScarecrow', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .6 if 'above' in nm else .2, 'dist': 5.6, 'fov': 30, 'target': [.1, 1.3, 0]}, 'bg': '#e3b88c',
                         'ground': .9, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'scarecrow_moves.png'); print(S.size)
