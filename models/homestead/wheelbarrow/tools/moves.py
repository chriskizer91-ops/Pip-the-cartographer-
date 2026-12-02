# Wheelbarrow frozen frames: the wheel turned by setRoll (0, 30, 90 deg) and the barrow from all sides. Old note: (rendered with the game's lights by tools/epic/shoot.py) -> wheelbarrow_moves.png: the haystack is still (no moves, no
# one-shots), so this shows it from six sides: front, front 3/4, side, back 3/4, back and from above, at Pip's scale (ground disc 3 m).
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/wheelbarrow/'
F = [('drawn side, wheel roll 0', .91, .35, 0), ('wheel rolled 30 deg', .91, .35, .5236), ('wheel rolled 90 deg', .91, .35, 1.5708),
     ('front', 0, .25, 0), ('other side', -1.57, .2, 0), ('back 3/4', 2.6, .3, 0), ('side on (spokes open)', 1.57, .05, 0), ('from above', .3, 1.2, 0), ('Pip-eye view', -.6, .5, 0)]
job = {'js': ['/models/homestead/wheelbarrow/out/test/homestead.js'], 'tex': ['/models/homestead/wheelbarrow/out/test/homestead.tex.json'], 'w': 400, 'h': 320, 'shots': []}
for i, (nm, yaw, pit, roll) in enumerate(F):
    job['shots'].append({'make': 'makeWheelbarrow', 'pose': {'t': 0, 'still': True, 'roll': roll}, 'cam': {'yaw': yaw, 'pitch': pit, 'dist': 3.6, 'fov': 32, 'target': [0, .3, 0]},
                         'bg': '#e3b88c', 'ground': 1.2, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 3; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, yaw, pit, roll), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'wheelbarrow_moves.png'); print(S.size)
