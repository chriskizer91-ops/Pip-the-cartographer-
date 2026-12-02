# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> jetty_moves.png. The jetty does not move, so this sheet
# shows it from all round on the ground disc: front 3/4, back 3/4, both sides, end on, from high above (the plank floor) and from
# low down (plank undersides and posts).
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/jetty/'
F = [('front 3/4', .75, .3), ('back 3/4', 3.9, .3), ('left side', -1.57, .2), ('right side', 1.57, .2),
     ('near end', 0.0, .25), ('far end', 3.14, .25), ('from above (floor)', .5, 1.2), ('low, looking up', 2.3, -.12)]
job = {'js': ['/models/coveworks/jetty/out/test/coveworks.js'], 'tex': ['/models/coveworks/jetty/out/test/coveworks.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, yaw, pitch) in enumerate(F):
    tgt = [0, 1.1, 0] if pitch > -.05 else [0, 1.7, 0]
    job['shots'].append({'make': 'makeJetty', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 12.5 if pitch > -.05 else 7.5, 'fov': 32, 'target': tgt},
                         'bg': '#e3b88c', 'ground': 4.2, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'jetty_moves.png'); print(S.size)
