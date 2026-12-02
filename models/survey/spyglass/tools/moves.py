# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> spyglass_moves.png: the glass from four sides closed, then
# play('extend') at 0 / 25 / 50 / 75 / 100 % of its 0.7 s, fully out from the side and the eyepiece end, and play('retract') halfway.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/spyglass/'
F = [('closed: side (+z)', {'t': 0, 'still': True}, 0, .1), ('closed: three-quarter', {'t': 0, 'still': True}, .75, .25), ('closed: back (-z)', {'t': 0, 'still': True}, 3.14, .1),
     ('closed: eyepiece end', {'t': 0, 'still': True}, 1.5, .15),
     ('extend 0.00 s', {'act': 'extend', 'at': 0}, 0, .1), ('extend 0.18 s', {'act': 'extend', 'at': .175}, 0, .1), ('extend 0.35 s', {'act': 'extend', 'at': .35}, 0, .1),
     ('extend 0.53 s', {'act': 'extend', 'at': .525}, 0, .1), ('extend 0.70 s (out)', {'act': 'extend', 'at': .69}, 0, .1),
     ('extended: three-quarter', {'ext': 1}, .75, .25), ('extended: eyepiece end', {'ext': 1}, 2.2, .3), ('retract 0.28 s (halfway)', {'act': 'retract', 'at': .275}, 0, .1)]
job = {'js': ['/models/survey/spyglass/out/test/survey.js', '/models/survey/spyglass/out/piptest.js'], 'tex': ['/models/survey/spyglass/out/test/survey.tex.json'],
       'w': 420, 'h': 300, 'shots': []}
for i, (nm, pose, yaw, pitch) in enumerate(F):
    # the glass lies along the stage's x axis (spyglassView turned to the side view), objective at the left
    job['shots'].append({'make': 'spyglassView', 'args': [0, 0, 0, 0], 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 2.1, 'fov': 30, 'target': [0.1, 0, 0]},
                         'bg': '#e3b88c', 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, *_), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'spyglass_moves.png'); print(S.size)
