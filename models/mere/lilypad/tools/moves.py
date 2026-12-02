# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> lilypad_moves.png: the lily pad has no moves, so these
# are still views from every side, from above, low and close, and far away as it would be placed
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/lilypad/'
F = [('front 3/4', .55), ('right side', 1.57), ('back 3/4', 3.7), ('left side', -1.57), ('front (notch)', -.6),
     ('from above', .3), ('low, close', .9), ('back', 3.14), ('front, game height', 0.), ('far, as placed', 2.)]
CAMS = {'from above': {'yaw': .3, 'pitch': 1.45, 'dist': 3.0, 'fov': 30, 'target': [0, .1, 0]}, 'low, close': {'yaw': .9, 'pitch': .08, 'dist': 2.0, 'fov': 40, 'target': [0, .15, 0]},
        'front, game height': {'yaw': 0, 'pitch': .6, 'dist': 4.0, 'fov': 30, 'target': [0, .1, 0]}, 'far, as placed': {'yaw': 2., 'pitch': .7, 'dist': 9.0, 'fov': 30, 'target': [0, .1, 0]}}
job = {'js': ['/models/mere/lilypad/out/test/mere.js'], 'tex': ['/models/mere/lilypad/out/test/mere.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeLilyPad', 'pose': {'t': 0, 'still': True}, 'cam': CAMS.get(nm, {'yaw': yaw, 'pitch': .45, 'dist': 3.2, 'fov': 30, 'target': [0, .12, 0]}), 'bg': '#e3b88c',
                         'ground': 1.2, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 5; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'lilypad_moves.png'); print(S.size)
