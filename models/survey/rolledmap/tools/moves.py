# Still frames (rendered with the game's lights by tools/epic/shoot.py) -> rolledmap_moves.png: the static model from six sides on the
# ground disc (it has no motions or one-shots)
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/survey/rolledmap/'
F = [('front 3/4 (drawn side)', dict(t=0, still=True), -.9), ('front', dict(t=0, still=True), 0.), ('back 3/4', dict(t=0, still=True), 2.3),
     ('spiral end (-x)', dict(t=0, still=True), -1.57), ('far end (+x)', dict(t=0, still=True), 1.57), ('back', dict(t=0, still=True), 3.14)]
job = {'js': ['/models/survey/rolledmap/out/test/survey.js'], 'tex': ['/models/survey/rolledmap/out/test/survey.tex.json'], 'w': 340, 'h': 400, 'shots': []}
for i, (nm, pose, yaw) in enumerate(F):
    job['shots'].append({'make': 'makeRolledMap', 'pose': pose, 'cam': {'yaw': yaw, 'pitch': .45, 'dist': 1.9, 'fov': 30, 'target': [0, .08, 0]}, 'bg': '#e3b88c',
                         'ground': .6, 'out': D + f'out/mv_{i}.png'})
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
S.save(D + 'rolledmap_moves.png'); print(S.size)
