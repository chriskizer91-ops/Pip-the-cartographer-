# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> flume_moves.png. The flume does not move, so this sheet
# shows it from all round on the ground disc (front 3/4, back 3/4, both sides, both ends, from above, low under it), with the water and
# spill pieces hidden (what the level sees when it runs its own water: the open channel), and three sections tiled end to end
# (makeFlume({ sections: 3 })) from two sides plus a close look at a joint, to show the trough meets without a seam.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/flume/'
F = [('front 3/4 (as drawn)', .68, .28, 9, [0, .9, 0], {}, None), ('back 3/4', 3.8, .3, 9, [0, .9, 0], {}, None),
     ('right side (+x)', 1.57, .12, 9, [0, .9, .3], {}, None), ('left side (-x)', -1.57, .12, 9, [0, .9, .3], {}, None),
     ('spill end (+z)', 0.0, .2, 7, [0, .9, 0], {}, None), ('far end (-z)', 3.14, .2, 7, [0, .9, 0], {}, None),
     ('from above', .5, 1.25, 8, [0, .9, 0], {}, None), ('low, looking up', 2.3, -.1, 5.5, [0, 1.0, 0], {}, None),
     ('water + spill hidden (open channel)', .6, .75, 6.5, [0, 1.1, 0], {'water': False, 'spill': False}, None),
     ('3 sections tiled', .9, .35, 19, [0, .9, -4], {}, [{'sections': 3}]), ('3 sections, other side', 4.0, .35, 19, [0, .9, -4], {}, [{'sections': 3}]),
     ('a joint up close (z = -2)', .95, .55, 3.6, [0, 1.3, -2], {}, [{'sections': 3}])]
job = {'js': ['/models/coveworks/flume/out/test/coveworks.js'], 'tex': ['/models/coveworks/flume/out/test/coveworks.tex.json'], 'w': 400, 'h': 340, 'shots': []}
for i, (nm, yaw, pitch, dist, tgt, pose, args) in enumerate(F):
    p = {'t': 0, 'still': True}; p.update(pose)
    job['shots'].append({'make': 'makeFlume', 'args': args or [], 'pose': p, 'cam': {'yaw': yaw, 'pitch': pitch, 'dist': dist, 'fov': 32, 'target': tgt},
                         'bg': '#e3b88c', 'ground': 4.2 if not args else 0, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'flume_moves.png'); print(S.size)
