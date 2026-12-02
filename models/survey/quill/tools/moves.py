# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> quill_moves.png: the quill from five sides, then the slow
# glow pulse (nib point and drop) at 0 / 0.75 / 1.5 / 2.25 s of its ~3 s breath, two frames on a dark ground, and a close-up of the nib.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/quill/'
F = [('front', 0, 0, 0.05, '#e3b88c'), ('three-quarter', 0, .7, .2, '#e3b88c'), ('edge (+x side)', 0, 1.5708, .1, '#e3b88c'), ('back (-z)', 0, 3.1416, .1, '#e3b88c'),
     ('from above', 0, .3, 1.2, '#e3b88c'), ('pulse: 0 s', 0, 0, 0.05, '#e3b88c'), ('0.75 s (brightest)', .75, 0, .05, '#e3b88c'), ('1.5 s', 1.5, 0, .05, '#e3b88c'),
     ('2.25 s (dimmest)', 2.25, 0, .05, '#e3b88c'), ('dark ground, brightest', .75, .35, .15, '#1c2430'), ('dark ground, dimmest', 2.25, .35, .15, '#1c2430'), ('nib close-up', .75, .4, .2, '#e3b88c')]
job = {'js': ['/models/survey/quill/out/test/survey.js', '/models/survey/quill/out/viewtest.js'], 'tex': ['/models/survey/quill/out/test/survey.tex.json'],
       'w': 420, 'h': 320, 'shots': []}
for i, (nm, t, yaw, pitch, bg) in enumerate(F):
    job['shots'].append({'make': 'surveyQuillView', 'args': [0, 0, 0], 'pose': {'t': t, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': (.32 if nm == 'nib close-up' else 1.0), 'fov': 30, 'target': ([0, -.08, 0] if nm == 'nib close-up' else [0, .09, 0])},
                         'bg': bg, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'quill_moves.png'); print(S.size)
