# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> mapcorner_moves.png: the pickup from six sides (the scene
# spins it, so every side shows), and the seal's slow glow at its dimmest, middle and brightest moments (front view)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/mapcorner/'
F = [('front', dict(t=0, still=True), 0, .05), ('front 3/4', dict(t=0, still=True), .6, .2), ('right side', dict(t=0, still=True), 1.57, .15),
     ('back 3/4', dict(t=0, still=True), 2.5, .2), ('back', dict(t=0, still=True), 3.14, .05), ('left side', dict(t=0, still=True), -1.57, .15),
     ('from above', dict(t=0, still=True), .3, .9),
     ('glow dimmest 2.1 s', dict(t=2.14), 0, .05), ('glow middle 0.0 s', dict(t=0.0), 0, .05), ('glow brightest 0.7 s', dict(t=0.714), 0, .05)]
job = {'js': ['/models/survey/mapcorner/out/test/survey.js'], 'tex': ['/models/survey/mapcorner/out/test/survey.tex.json'], 'w': 340, 'h': 340, 'shots': []}
for i, (nm, pose, yaw, pitch) in enumerate(F):
    job['shots'].append({'make': 'makeMapCorner', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 1.5, 'fov': 30, 'target': [0, 0, 0]}, 'bg': '#e3b88c',
                         'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 5; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw, pitch), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'mapcorner_moves.png'); print(S.size)
