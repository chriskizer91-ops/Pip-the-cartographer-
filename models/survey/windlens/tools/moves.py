# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> windlens_moves.png: the lens from five sides at rest, then
# the glass disc turning (its wind curls drift round, glowing) at 0 / 3 / 6 / 9 / 12 s, and one frame in a dark scene to show the glow.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/windlens/'
F = [('front', 0, 0, 0.05, '#e3b88c'), ('three-quarter', 0, .7, .2, '#e3b88c'), ('edge (+x side)', 0, 1.5708, .1, '#e3b88c'), ('back (-z)', 0, 3.1416, .1, '#e3b88c'),
     ('from above', 0, .3, 1.2, '#e3b88c'), ('curls turning: 0 s', 0, 0, 0.05, '#e3b88c'), ('3 s', 3, 0, .05, '#e3b88c'), ('6 s', 6, 0, .05, '#e3b88c'),
     ('9 s', 9, 0, .05, '#e3b88c'), ('12 s', 12, 0, .05, '#e3b88c'), ('back at 6 s (curls mirrored)', 6, 3.1416, .1, '#e3b88c'), ('glow on a dark ground', 1.5, .35, .15, '#1c2430')]
job = {'js': ['/models/survey/windlens/out/test/survey.js', '/models/survey/windlens/out/viewtest.js'], 'tex': ['/models/survey/windlens/out/test/survey.tex.json'],
       'w': 420, 'h': 320, 'shots': []}
for i, (nm, t, yaw, pitch, bg) in enumerate(F):
    job['shots'].append({'make': 'windlensView', 'args': [0, 0, 0], 'pose': {'t': t, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 1.25, 'fov': 30, 'target': [0, .05, 0]},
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
S.save(D + 'windlens_moves.png'); print(S.size)
