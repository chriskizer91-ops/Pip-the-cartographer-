# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> mapboard_moves.png: the still map board from six sides
# (it has no motions or one-shots), on the ground disc, with Pip's height for scale in mind (camera at about Pip's eye height)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/mapboard/'
F = [('front', 0.0, .15), ('front 3/4 left', -.6, .2), ('front 3/4 right', .6, .2), ('left side', -1.57, .15), ('back 3/4', 2.6, .2), ('back', 3.14, .15),
     ('from Pip\'s eyes, close', -.25, .35)]
job = {'js': ['/models/survey/mapboard/out/test/survey.js'], 'tex': ['/models/survey/mapboard/out/test/survey.tex.json'], 'w': 360, 'h': 360, 'shots': []}
for i, (nm, yaw, pitch) in enumerate(F):
    job['shots'].append({'make': 'makeMapBoard', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 4.4 if i < 6 else 2.6, 'fov': 30, 'target': [0, .9, 0]},
                         'bg': '#e3b88c', 'ground': 1.4, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, yaw, pitch), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'mapboard_moves.png'); print(S.size)
