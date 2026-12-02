# Frozen frames (rendered with the game's lights by tools/epic/shoot.py) -> haystack_moves.png: the haystack is still (no moves, no
# one-shots), so this shows it from six sides: front, front 3/4, side, back 3/4, back and from above, at Pip's scale (ground disc 3 m).
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/homestead/haystack/'
F = [('front (still)', 0, .22), ('front 3/4', -.6, .25), ('left side', -1.57, .2), ('back 3/4', 2.5, .25), ('back', 3.14, .22), ('from above', .3, .95)]
job = {'js': ['/models/homestead/haystack/out/test/homestead.js'], 'tex': ['/models/homestead/haystack/out/test/homestead.tex.json'], 'w': 400, 'h': 320, 'shots': []}
for i, (nm, yaw, pit) in enumerate(F):
    job['shots'].append({'make': 'makeHaystack', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': yaw, 'pitch': pit, 'dist': 6.4, 'fov': 32, 'target': [0, .95, 0]},
                         'bg': '#e3b88c', 'ground': 2.0, 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
w, h = ims[0].size; cols = 3; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
for i, ((nm, yaw, pit), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); S.paste(im, (c * w, r_ * (h + 28) + 28)); d.text((c * w + 8, r_ * (h + 28) + 5), nm, fill=(59, 32, 22), font=font)
S.save(D + 'haystack_moves.png'); print(S.size)
