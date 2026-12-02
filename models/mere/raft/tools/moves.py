# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> raft_moves.png: the model from six sides,
# from above and low, close (on the ground disc), and the pole lifted on its pivot (what the level can do). No one-shots.
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/mere/raft/'
F = [('front 3/4 (drawn side)', dict(t=0, still=True), .65), ('right side', dict(t=0, still=True), 1.57), ('back', dict(t=0, still=True), 3.14), ('back 3/4', dict(t=0, still=True), 3.8),
     ('left side', dict(t=0, still=True), -1.57), ('front', dict(t=0, still=True), 0.), ('from above', dict(t=0, still=True), .3), ('low, close', dict(t=0, still=True), .9),
     ('pole lifted 0.6 m (level)', dict(t=0, still=True, lift=.6), .65)]
CAMS = {'from above': {'yaw': .3, 'pitch': 1.2, 'dist': 9.0, 'fov': 30, 'target': [0, .6, 0]}, 'low, close': {'yaw': .9, 'pitch': .05, 'dist': 5.5, 'fov': 45, 'target': [0, .6, 0]}}
job = {'js': ['/models/mere/raft/out/test/mere.js'], 'tex': ['/models/mere/raft/out/test/mere.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeLogRaft', 'pose': pose, 'cam': CAMS.get(nm, {'yaw': yaw, 'pitch': .3, 'dist': 9.0, 'fov': 30, 'target': [0, .8, 0]}), 'bg': '#e3b88c',
                         'ground': 2.6, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 3; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, pose, yaw), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'raft_moves.png'); print(S.size)
