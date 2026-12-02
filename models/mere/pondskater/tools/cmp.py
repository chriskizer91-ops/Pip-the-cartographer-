# The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at each drawing's fitted camera and scale,
# beside the art, with the triangle count and the outline overlap (IoU) per view printed on it -> pondskater_cmp.png, out/cmp.json
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V
ME = V.ME; C = json.load(open(ME + 'out/fit_hand.json'))['cams']; DZ = json.load(open(ME + 'out/rig.json'))['dz']
FOV, DIST, WW, HH = 4, 60, 700, 560
NAMES = {'front': 'front', 'q': 'three-quarter', 'side': 'side', 'top': 'top-down'}
T = np.array([0, .45, 0.]); job = {'js': ['/models/mere/pondskater/out/test/mere.js'], 'tex': ['/models/mere/pondskater/out/test/mere.tex.json'], 'w': WW, 'h': HH, 'shots': []}
for k in V.ORDER:
    c = C[k]; job['shots'].append({'make': 'makePondskater', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': c['th'], 'pitch': min(c['ph'], 1.5703), 'dist': DIST, 'fov': FOV, 'target': T.tolist()},
                                   'bg': '#e3b88c', 'mask': True, 'out': ME + f'out/c_{k}.png'})
json.dump(job, open(ME + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', ME + 'out/cmp_job.json'], capture_output=True, text=True)
lines = r.stdout.strip().split('\n'); errs = [l for l in lines if l.startswith('PAGE ERRORS')] + ([r.stderr[-600:]] if r.returncode else [])
info = json.loads(lines[0])
rgb, fg, _ = V.sheet(); ref = Image.fromarray(rgb)
CW, CH = 620, 380; S = Image.new('RGB', (CW * 4, CH * 2 + 70), (255, 248, 238)); res = {}; labs = []
for i, k in enumerate(V.ORDER):
    c = C[k]; proj = V.make_proj(c); uT, vT, _ = proj((T + [0, 0, DZ])[None]); uT, vT = float(uT[0]), float(vT[0])
    im = Image.open(ME + f'out/c_{k}.png').convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2)))
    kk = c['s'] / ppu; im = im.resize((round(im.width * kk), round(im.height * kk)), Image.LANCZOS)
    cx, cy = im.width / 2, im.height / 2
    x0, y0, x1, y1 = V.REG[k]; rc = ((x0 + x1) // 2, (y0 + y1) // 2)
    box = (round(cx + rc[0] - uT - CW / 2), round(cy + rc[1] - vT - CH / 2)); box = box + (box[0] + CW, box[1] + CH)
    S.paste(im.crop(box), (i * CW, 70)); rbox = (rc[0] - CW // 2, rc[1] - CH // 2, rc[0] + CW // 2, rc[1] + CH // 2); S.paste(ref.crop(rbox), (i * CW, 70 + CH))
    mm = Image.open(ME + f'out/c_{k}_m.png').convert('RGB'); mm = mm.resize((round(mm.width * kk), round(mm.height * kk)), Image.NEAREST)
    a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
    rm = V.region(fg, V.REG[k])[rbox[1]:rbox[3], rbox[0]:rbox[2]]
    iou = (mod & rm).sum() / max(1, (mod | rm).sum()); res[k] = round(float(iou), 3)
    print(f'{NAMES[k]:14s} outline overlap (IoU) {iou:.3f}'); labs.append((i * CW + 10, 44, f'{NAMES[k]}: outline overlap {iou:.2f}'))
d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 19)
except Exception: font = ImageFont.load_default()
for x, y, t in labs: d.text((x, y), t, fill=(59, 32, 22), font=font)
dense = json.load(open(ME + 'meta.json'))['dense']
d.text((10, 10), f"Pondskater game model (upper row) vs the C5 sheet (lower row), same camera and scale: {info['tris']} triangles, baked from a {dense:,}-triangle painted sculpt",
       fill=(59, 32, 22), font=font)
S.save(ME + 'pondskater_cmp.png'); json.dump({'iou': res, 'tris': info['tris']}, open(ME + 'out/cmp.json', 'w')); print(info, 'errors', errs)
