# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> boardwalk_moves.png. The boardwalk does not move, so this
# sheet shows one section from all round (on the ground disc), from above and low, then three sections tiled end to end
# (makeBoardwalk({ sections: 3 })) from both sides and a close look at a joint, to show the planks meet without a seam.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/boardwalk/'
F = [('front 3/4 (as drawn)', .95, .33, 9, [0, .8, 0], None), ('back 3/4', 4.1, .33, 9, [0, .8, 0], None),
     ('right side (+x)', 1.57, .12, 9, [0, .8, 0], None), ('left side (-x)', -1.57, .12, 9, [0, .8, 0], None),
     ('near end (+z)', 0.0, .2, 7, [0, .8, 0], None), ('far end (-z)', 3.14, .2, 7, [0, .8, 0], None),
     ('from above', .5, 1.25, 8, [0, .8, 0], None), ('low, looking up', 2.3, -.12, 5.5, [0, .9, 0], None),
     ('3 sections tiled', .95, .35, 19, [0, .8, -4], [{'sections': 3}]), ('3 sections, other side', 4.1, .35, 19, [0, .8, -4], [{'sections': 3}]),
     ('a joint up close (z = -2)', .9, .6, 3.6, [0, 1.2, -2], [{'sections': 3}]), ('along the walk (Pip\'s view)', 3.14, .25, 6, [0, 1.9, -4], [{'sections': 3}])]
job = {'js': ['/models/mere/boardwalk/out/test/mere.js'], 'tex': ['/models/mere/boardwalk/out/test/mere.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, yaw, pitch, dist, tgt, args) in enumerate(F):
    job['shots'].append({'make': 'makeBoardwalk', 'args': args or [], 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': dist, 'fov': 32, 'target': tgt},
                         'bg': '#e3b88c', 'ground': 3.6 if not args else 0, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l or 'rror' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, (f_, im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), f_[0], fill=(59, 32, 22), font=font)
S.save(D + 'boardwalk_moves.png'); print(S.size)
