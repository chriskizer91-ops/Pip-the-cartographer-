# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> blockstack_moves.png. The block does not move, so this
# sheet shows it from all round on the ground disc: front 3/4, back 3/4, both sides, front, back, from high above (the flat floor)
# and low down.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/blockstack/'
F = [('front 3/4 (drawn view)', .72, .3, None), ('back 3/4', 3.9, .3, None), ('left side', -1.57, .2, None), ('right side', 1.57, .2, None),
     ('from above', .5, 1.2, None), ('wind t=0 s (top cap)', .72, .35, 0.), ('wind t=0.8 s', .72, .35, .8), ('wind t=1.6 s', .72, .35, 1.6)]
job = {'js': ['/models/coveworks/blockstack/out/test/coveworks.js'], 'tex': ['/models/coveworks/blockstack/out/test/coveworks.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, yaw, pitch, tw) in enumerate(F):
    close = tw is not None
    job['shots'].append({'make': 'makeBlockStack', 'pose': {'t': tw or 0, 'still': not close},
                         'cam': {'yaw': yaw, 'pitch': pitch, 'dist': 2.6 if close else 4.6, 'fov': 32, 'target': [-.23, 1.25, -.35] if close else [0, .75, 0]},
                         'bg': '#e3b88c', 'ground': .9, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, yaw, pitch, tw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'blockstack_moves.png'); print(S.size)
