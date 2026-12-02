# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> stepblock_moves.png. The block does not move, so this
# sheet shows it from all round on the ground disc: front 3/4, back 3/4, both sides, front, back, from high above (the flat floor)
# and low down.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/stepblock/'
F = [('front 3/4 (drawn view)', .74, .3), ('back 3/4', 3.9, .3), ('left side', -1.57, .2), ('right side', 1.57, .2),
     ('front', 0.0, .25), ('back', 3.14, .25), ('from above (flat floor)', .5, 1.2), ('low down', 2.3, .02)]
job = {'js': ['/models/coveworks/stepblock/out/test/coveworks.js'], 'tex': ['/models/coveworks/stepblock/out/test/coveworks.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, yaw, pitch) in enumerate(F):
    job['shots'].append({'make': 'makeStepBlock', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 2.6, 'fov': 32, 'target': [0, .2, 0]},
                         'bg': '#e3b88c', 'ground': .9, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'stepblock_moves.png'); print(S.size)
