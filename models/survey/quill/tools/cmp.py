# The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at each drawn view's fitted camera and
# scale (front, edge, back), beside the art, with the triangle count and the outline overlap (IoU) printed -> quill_cmp.png,
# out/cmp_iou.json. The overlap is scored against the drawn outline (tan sheet keyed out, shadows removed), best of shifts up to 3 px.
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V
D = V.ME; fit = json.load(open(D + 'out/fit.json')); bk = json.load(open(D + 'out/bake.json'))
FOV, DIST, WW, HH = 4, 20, 1800, 1800     # 20 m at 4 deg: ~1290 px per metre, sharper than the drawing (~600)
JS = ['/models/survey/quill/out/test/survey.js', '/models/survey/quill/out/viewtest.js']
TX = ['/models/survey/quill/out/test/survey.tex.json']
VIEWS = [('f', 'front'), ('e', 'edge'), ('b', 'back')]
job = {'js': JS, 'tex': TX, 'w': WW, 'h': HH, 'shots': []}
for k, _ in VIEWS:
    c = fit[k]['cam']
    job['shots'].append({'make': 'surveyQuillView', 'args': [c['a'], c['b'], c['g']], 'pose': {'t': 0, 'still': True},
                         'cam': {'yaw': 0, 'pitch': 0, 'dist': DIST, 'fov': FOV, 'target': [0, 0, 0]}, 'bg': '#e3b88c', 'mask': True, 'out': D + f'out/c_{k}.png'})
json.dump(job, open(D + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/cmp_job.json'], capture_output=True, text=True)
print(r.stdout.strip().split('\n')[0][:300]); print(r.stderr[-800:] if r.returncode else '')
rgb, fg, _ = V.sheet(); res = {}; rows = []
for k, lab in VIEWS:
    c = fit[k]['cam']; im = Image.open(D + f'out/c_{k}.png').convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); z = c['s'] / ppu
    im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS)
    mm = Image.open(D + f'out/c_{k}_m.png').convert('RGB').resize(im.size, Image.NEAREST)
    x0, y0, x1, y1 = V.REG[k]; CW, CH = x1 - x0, y1 - y0
    cx, cy = im.width / 2 + (x0 - c['u0']), im.height / 2 + (y0 - c['v0'])      # sheet (x0, y0) in the scaled shot
    box = (int(round(cx)), int(round(cy)), int(round(cx)) + CW, int(round(cy)) + CH)
    a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
    rm = fg[k][y0:y1, x0:x1]; best = (0, 0, 0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
            if iou > best[0]: best = (float(iou), dx, dy)
    res[k] = round(best[0], 3)
    shot = np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0); art = rgb[y0:y1, x0:x1].copy()
    q = np.roll(np.roll(mod, best[1], 1), best[2], 0)
    edge = lambda m: m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    ov = (art * .55).astype(np.uint8); ov[edge(rm)] = (255, 40, 40); ov[edge(q)] = (0, 255, 255)
    rows.append((lab, best[0], [Image.fromarray(x) for x in (shot, art, ov)]))
    print(f'{lab}: outline overlap (IoU) {best[0]:.3f} shift {best[1:]}')
Z = 3; Wt = max(t[2][0].width for t in rows) * Z
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception: font = fs = ImageFont.load_default()
Hs = [t[2][0].height * Z + 34 for t in rows]; S = Image.new('RGB', (Wt * 3, 64 + sum(Hs)), (255, 248, 238)); d = ImageDraw.Draw(S)
d.text((10, 6), f"Inkwell Quill: game model {bk['game_tris']} triangles (left), the I1 drawing (middle), outlines (right: cyan = model, red = drawing)", fill=(59, 32, 22), font=font)
d.text((10, 34), f"baked from a {bk['dense_tris']:,}-triangle sculpt  |  one 128 x 128 tile  |  nib point and drop glowing (pulse at rest)", fill=(59, 32, 22), font=font)
y = 64
for (lab, iou, tiles), h in zip(rows, Hs):
    d.text((10, y + 6), f'{lab} view   outline overlap {iou:.2f}', fill=(59, 32, 22), font=fs)
    for i, t in enumerate(tiles): S.paste(t.resize((t.width * Z, t.height * Z), Image.NEAREST), (i * Wt, y + 34))
    y += h
S.save(D + 'quill_cmp.png'); json.dump(res, open(D + 'out/cmp_iou.json', 'w')); print(res)
