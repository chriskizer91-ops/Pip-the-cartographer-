# The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at the five drawn angles and scale, above the
# art, with the triangle count and the outline overlap (IoU) per view printed on it -> odo_cmp.png, out/cmp_iou.json
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__)); import views as V
D = V.D; fits = json.load(open(D + 'out/fits.json'))
YAWS = [0, fits['q1'][0], math.pi / 2, fits['q3'][0], math.pi]; REFX = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
NAMES = ['front', '3/4 front', 'side', '3/4 back', 'back']; KEYS = ['front', 'q1', 'side', 'q3', 'back']
FOV, DIST, TY, WW, HH = 4, 44, 1.35, 560, 800
job = {'js': ['/models/covefolk/odo/out/test/covefolk.js'], 'tex': ['/models/covefolk/odo/out/test/covefolk.tex.json'], 'w': WW, 'h': HH, 'shots': []}
for i, y in enumerate(YAWS):
    job['shots'].append({'make': 'makeOdo', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': y, 'pitch': 0, 'dist': DIST, 'fov': FOV, 'target': [0, TY, 0]},
                         'bg': '#e3b88c', 'mask': True, 'out': D + f'out/c_{i}.png'})
json.dump(job, open(D + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/cmp_job.json'], capture_output=True, text=True); print(r.stdout.strip().split('\n')[0][:300]); print(r.stderr[-500:] if r.returncode else '')
info = json.loads(r.stdout.strip().split('\n')[0])
rgb, fg, _ = V.sheet(); ref = Image.fromarray(rgb)
CW, CH = 420, 640; S = Image.new('RGB', (CW * 5, CH * 2 + 40), (255, 248, 238)); res = {}
cy_ref = V.GY - TY * V.S
for i in range(5):
    im = Image.open(D + f'out/c_{i}.png').convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2)))
    k = V.S / ppu; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    cx, cy = im.width // 2, im.height // 2; box = (cx - CW // 2, cy - CH // 2, cx + CW // 2, cy + CH // 2); S.paste(im.crop(box), (i * CW, 40))
    rx, ry = int(round(REFX[i])), int(round(cy_ref)); rbox = (rx - CW // 2, ry - CH // 2, rx + CW // 2, ry + CH // 2); S.paste(ref.crop(rbox), (i * CW, CH + 40))
    mm = Image.open(D + f'out/c_{i}_m.png').convert('RGB'); mm = mm.resize((round(mm.width * k), round(mm.height * k)), Image.NEAREST)
    a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
    rm = np.zeros((CH, CW), bool); y0, x0 = rbox[1], rbox[0]; sub = fg[max(0, y0):y0 + CH, max(0, x0):x0 + CW]; rm[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]] = sub
    lab, n = ndi.label(rm)
    if n > 1: rm = lab == (1 + int(np.argmax(ndi.sum(rm, lab, range(1, n + 1)))))
    iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[KEYS[i]] = round(float(iou), 3)
    print(f'{NAMES[i]:10s} outline overlap (IoU) {iou:.3f}')
d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
except Exception: font = ImageFont.load_default()
for i in range(5): d.text((i * CW + 10, 50), f'{NAMES[i]}  outline overlap {res[KEYS[i]]:.2f}', fill=(59, 32, 22), font=font)
bk = json.load(open(D + 'out/bake.json'))
d.text((10, 8), f"Odo game model (top) vs the C1 sheet (bottom): {bk['game_tris'] - bk['pieces']['flag']} triangles drawn here ({bk['game_tris']} with the hidden flag), "
       f"baked from a {bk['dense_tris']:,}-triangle sculpt", fill=(59, 32, 22), font=font)
S.save(D + 'odo_cmp.png'); json.dump(res, open(D + 'out/cmp_iou.json', 'w')); print(info)
