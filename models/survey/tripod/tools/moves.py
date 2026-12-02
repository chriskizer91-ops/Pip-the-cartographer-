# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> tripod_moves.png: the model from four sides at rest, then
# the spyglass aimed with userData.setAim(yaw, pitch) (frozen through pose.aim): turned left / right, tilted up / down, and combined
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/tripod/'
F = [('front 3/4', [0, 0], .5), ('back 3/4', [0, 0], 3.6), ('left side', [0, 0], -1.57), ('right side', [0, 0], 1.57),
     ('aim: yaw +0.8', [.8, 0], .5), ('aim: yaw -0.8', [-.8, 0], .5), ('aim: yaw 3.1 (behind)', [3.1, 0], .5),
     ('aim: pitch +0.5 (up)', [0, .5], .5), ('aim: pitch -0.4 (down)', [0, -.4], .5), ('aim: yaw -1.2, pitch +0.3', [-1.2, .3], .5),
     ('aim: yaw +1.6, pitch -0.25', [1.6, -.25], .5)]
job = {'js': ['/models/survey/tripod/out/test/survey.js'], 'tex': ['/models/survey/tripod/out/test/survey.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, aim, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeSurveyTripod', 'pose': dict(t=0, still=True, aim=aim), 'cam': {'yaw': yaw, 'pitch': .2, 'dist': 4.4, 'fov': 30, 'target': [0, .9, 0]},
                         'bg': '#e3b88c', 'ground': 1.0, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 6; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, aim, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'tripod_moves.png'); print(S.size)
