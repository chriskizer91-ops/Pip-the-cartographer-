# frozen frames of each motion and one-shot (rendered with the game's lights by tools/epic/shoot.py), labelled -> shellback_moves.png
# The dive / surface frames are side-on with the waterline drawn in (blue), to show the deck going just under it.
import json, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/work/models/covefolk/shellback/'
rig = json.load(open(D + 'out/rig.json')); WL = rig['waterline']
F = [('idle', dict(t=0.6), .6, 0), ('idle', dict(t=2.4), .6, 0), ('swim', dict(t=0.0, moving=True), .6, 0), ('swim', dict(t=0.6, moving=True), .6, 0),
     ('swim', dict(t=1.2, moving=True), .6, 0), ('swim', dict(t=1.8, moving=True), .6, 0),
     ('dive', dict(t=1, act='dive', at=0.6), 1.5708, 1), ('dive', dict(t=1, act='dive', at=1.6), 1.5708, 1), ('dive', dict(t=1, act='dive', at=2.6), 1.5708, 1),
     ('dive', dict(t=1, act='dive', at=4.0), 1.5708, 1), ('surface', dict(t=1, act='surface', at=0.3), 1.5708, 1), ('surface', dict(t=1, act='surface', at=0.9), 1.5708, 1),
     ('surface', dict(t=1, act='surface', at=1.4), 1.5708, 1), ('surface', dict(t=1, act='surface', at=2.2), 1.5708, 1), ('lamp+flag', dict(t=3.1), .9, 0), ('top', dict(t=0.6), 0, 2)]
W, H = 360, 300; TY = 1.0
job = {'js': ['/models/covefolk/shellback/out/test/covefolk.js'], 'tex': ['/models/covefolk/shellback/out/test/covefolk.tex.json'], 'w': W, 'h': H, 'shots': []}
for i, (nm, pose, yaw, kind) in enumerate(F):
    if kind == 1: cam = {'yaw': yaw, 'pitch': 0, 'dist': 40, 'fov': 7, 'target': [0, TY, 0]}
    elif kind == 2: cam = {'yaw': 1.5708, 'pitch': 1.5703, 'dist': 40, 'fov': 7, 'target': [0, TY, 0]}
    else: cam = {'yaw': yaw, 'pitch': .22, 'dist': 7.2, 'fov': 32, 'target': [0, TY - .1, 0]}
    job['shots'].append({'make': 'makeShellback', 'pose': pose, 'cam': cam, 'bg': '#e3b88c', 'out': D + f'out/mv_{i}.png'})
json.dump(job, open(D + 'out/moves_job.json', 'w'))
r = subprocess.run([sys.executable, '/home/claude/work/tools/epic/shoot.py', D + 'out/moves_job.json'], capture_output=True, text=True)
errs = [l for l in r.stdout.split('\n') if 'ERROR' in l]; print('page errors:', errs or 'none', r.stderr[-300:] if r.returncode else '')
ims = [Image.open(D + f'out/mv_{i}.png').convert('RGB') for i in range(len(F))]
cols = 4; rows = (len(F) + cols - 1) // cols
S = Image.new('RGB', (cols * W, rows * (H + 28)), (255, 248, 238)); d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
except Exception: font = ImageFont.load_default()
ppu = H / (2 * 40 * math.tan(math.radians(7 / 2)))
for i, ((nm, pose, yaw, kind), im) in enumerate(zip(F, ims)):
    r_, c = divmod(i, cols); x0, y0 = c * W, r_ * (H + 28) + 28; S.paste(im, (x0, y0))
    if kind == 1:
        yl = y0 + H / 2 - (WL - TY) * ppu; d.line([(x0, yl), (x0 + W, yl)], fill=(40, 110, 220), width=2); d.text((x0 + 6, yl - 18), 'waterline', fill=(40, 110, 220), font=font)
    lab = f"{nm} {pose.get('at', pose['t']):.1f}s"; d.text((x0 + 8, r_ * (H + 28) + 4), lab, fill=(59, 32, 22), font=font)
S.save(D + 'shellback_moves.png'); print(S.size)
