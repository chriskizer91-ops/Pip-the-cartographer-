# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> conchhorn_moves.png: the horn from four sides at rest,
# the idle rope swing, and play('blow') at 0 / 0.1 / 0.2 / 0.35 / 0.5 / 0.65 s of its 0.7 s (swell, then shake and the rope flung).
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/conchhorn/'
F = [('rest: side (+x)', {'t': 0, 'still': True}, 0, .1), ('rest: three-quarter (bell)', {'t': 0, 'still': True}, -.85, .15),
     ('rest: other side (-x)', {'t': 0, 'still': True}, 3.14, .1), ('rest: mouthpiece end', {'t': 0, 'still': True}, 1.4, .15),
     ('idle rope swing t 0.9 s (end on)', {'t': .9}, 1.4, .15), ('idle rope swing t 2.7 s (end on)', {'t': 2.7}, 1.4, .15),
     ('blow 0.00 s', {'act': 'blow', 'at': 0}, 0, .1), ('blow 0.10 s', {'act': 'blow', 'at': .1}, 0, .1),
     ('blow 0.20 s (biggest swell)', {'act': 'blow', 'at': .2}, 0, .1), ('blow 0.35 s', {'act': 'blow', 'at': .35}, 0, .1),
     ('blow 0.50 s', {'act': 'blow', 'at': .5}, 0, .1), ('blow 0.65 s', {'act': 'blow', 'at': .65}, 0, .1)]
job = {'js': ['/models/survey/conchhorn/out/test/survey.js', '/models/survey/conchhorn/out/piptest.js'], 'tex': ['/models/survey/conchhorn/out/test/survey.tex.json'],
       'w': 420, 'h': 320, 'shots': []}
for i, (nm, pose, yaw, pitch) in enumerate(F):
    # the horn lies along the stage's x axis (conchView turned to the side view): mouthpiece at x = 0 on the right, bell toward -x
    job['shots'].append({'make': 'conchView', 'args': [0, 0, 0], 'pose': pose, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 2.0, 'fov': 30, 'target': [-0.45, -0.02, 0]},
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
S.save(D + 'conchhorn_moves.png'); print(S.size)
