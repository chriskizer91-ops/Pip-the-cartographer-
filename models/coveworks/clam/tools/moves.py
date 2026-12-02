# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> clam_moves.png: the clam shut from four sides, open from
# four sides, the open one-shot at six moments and the close one-shot at five (front three-quarter view, on the ground disc)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/coveworks/clam/'
F = [('shut front 3/4', dict(t=0, still=True, open=0), .55), ('shut back 3/4', dict(t=0, still=True, open=0), 3.7), ('shut left', dict(t=0, still=True, open=0), -1.57), ('shut right', dict(t=0, still=True, open=0), 1.57),
     ('open front 3/4', dict(t=0, still=True, open=1), .55), ('open back 3/4', dict(t=0, still=True, open=1), 3.7), ('open left', dict(t=0, still=True, open=1), -1.57),
     ('open 0.1 s', dict(t=0, act='open', at=.1, open=0), .45), ('open 0.3 s', dict(t=0, act='open', at=.3, open=0), .45), ('open 0.55 s', dict(t=0, act='open', at=.55, open=0), .45),
     ('open 0.9 s', dict(t=0, act='open', at=.9, open=0), .45), ('open 1.15 s', dict(t=0, act='open', at=1.15, open=0), .45), ('open 1.4 s', dict(t=0, act='open', at=1.4, open=0), .45),
     ('half open (setOpen .5)', dict(t=0, still=True, open=.5), .45),
     ('close 0.15 s', dict(t=0, act='close', at=.15, open=1), .45), ('close 0.35 s', dict(t=0, act='close', at=.35, open=1), .45), ('close 0.5 s', dict(t=0, act='close', at=.5, open=1), .45),
     ('close 0.62 s (bump)', dict(t=0, act='close', at=.62, open=1), .45), ('close 0.8 s', dict(t=0, act='close', at=.8, open=1), .45)]
job = {'js': ['/models/coveworks/clam/out/test/coveworks.js'], 'tex': ['/models/coveworks/clam/out/test/coveworks.tex.json'], 'w': 340, 'h': 340, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeGiantClam', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .35, 'dist': 6.4, 'fov': 30, 'target': [0, .85, 0]}, 'bg': '#e3b88c',
                         'ground': 1.8, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 7; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'clam_moves.png'); print(S.size)
