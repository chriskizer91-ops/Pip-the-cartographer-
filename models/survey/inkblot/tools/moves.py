# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> inkblot_moves.png: the puddle has no motion, so this shows
# it from every side, from above, from a game-like high view and close on the droplets
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/inkblot/'
F = [('drawing angle (front 3/4)', dict(t=0, still=True), 0, .49), ('front, low', dict(t=0, still=True), 0, .15), ('right side', dict(t=0, still=True), 1.57, .4),
     ('back', dict(t=0, still=True), 3.14, .45), ('left side', dict(t=0, still=True), -1.57, .4), ('from above', dict(t=0, still=True), .3, 1.3),
     ('game-like high view', dict(t=0, still=True), .5, .8), ('close: droplets', dict(t=0, still=True), .6, .5)]
job = {'js': ['/models/survey/inkblot/out/test/survey.js'], 'tex': ['/models/survey/inkblot/out/test/survey.tex.json'], 'w': 340, 'h': 340, 'shots': []}
for i, (nm, pose, yaw, pitch) in enumerate(F):
    job['shots'].append({'make': 'makeInkBlot', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': (1.0 if 'close' in nm else 2.6), 'fov': 30, 'target': ([.3, 0, .45] if 'close' in nm else [0, 0, 0])}, 'bg': '#e3b88c',
                         'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw, pitch), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'inkblot_moves.png'); print(S.size)
