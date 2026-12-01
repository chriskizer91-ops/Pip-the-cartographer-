# The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at each drawing's fitted camera and scale,
# beside the art, with the triangle count and the outline overlap (IoU) printed -> clam_cmp.png, out/cmp_iou.json
# Row 1: the shut drawing (lid shut, pose open = 0); row 2: the open drawing (pose open = 1). Overlap is scored against each drawn
# outline (green screen), best of small shifts (up to 3 px).
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V
D = V.ME; rig = json.load(open(D + 'out/rig.json')); bk = json.load(open(D + 'out/bake.json'))
FOV, DIST, WW, HH = 4, 70, 700, 700; TGT = [0, .85, 0]
VIEWS = [('closed', 0.0, 'shut'), ('open', 1.0, 'open')]
job = {'js': ['/models/coveworks/clam/out/test/coveworks.js'], 'tex': ['/models/coveworks/clam/out/test/coveworks.tex.json'], 'w': WW, 'h': HH, 'shots': []}
for vw, k, _ in VIEWS:
    cam = rig['cams'][vw]
    job['shots'].append({'make': 'makeGiantClam', 'pose': {'t': 0, 'still': True, 'open': k}, 'cam': {'yaw': cam['th'], 'pitch': cam['ph'], 'dist': DIST, 'fov': FOV, 'target': TGT},
                         'bg': '#e3b88c', 'mask': True, 'out': D + 'out/c_%s.png' % vw})
json.dump(job, open(D + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/cmp_job.json'], capture_output=True, text=True)
print(r.stdout.strip().split('\n')[0][:300]); print(r.stderr[-800:] if r.returncode else '')
rgb, fgs, _ = V.sheet(); CW, CH = 340, 400; Z = 2; rows = []; res = {}
edge = lambda m: m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
for vw, k, label in VIEWS:
    cam = rig['cams'][vw]; proj = V.make_proj(cam); u, v, _ = proj(np.array([TGT], float)); cu, cv = float(u[0]), float(v[0]); fg = fgs[vw]
    im = Image.open(D + 'out/c_%s.png' % vw).convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); kk = cam['s'] / ppu
    im = im.resize((round(im.width * kk), round(im.height * kk)), Image.LANCZOS)
    mm = Image.open(D + 'out/c_%s_m.png' % vw).convert('RGB').resize(im.size, Image.NEAREST)
    cx, cy = im.width / 2, im.height / 2
    box = (int(round(cx - CW / 2)), int(round(cy - CH / 2))); box = box + (box[0] + CW, box[1] + CH)
    rbox = (int(round(cu - CW / 2)), int(round(cv - CH / 2))); rbox = rbox + (rbox[0] + CW, rbox[1] + CH)
    a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
    PAD = 200; fgp = np.pad(fg, PAD); rgbp = np.pad(rgb, ((PAD, PAD), (PAD, PAD), (0, 0)), constant_values=0)
    rm = fgp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD]
    best = (0, 0, 0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
            if iou > best[0]: best = (float(iou), dx, dy)
    res[vw] = round(best[0], 3)
    shot = np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0)
    art = rgbp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD].copy(); art[~rm] = (0, 255, 0)
    q = np.roll(np.roll(mod, best[1], 1), best[2], 0)
    ov = (art * .55).astype(np.uint8); ov[edge(rm)] = (255, 40, 40); ov[edge(q)] = (0, 255, 255)
    tiles = [Image.fromarray(x).resize((CW * Z, CH * Z), Image.NEAREST) for x in (shot, art, ov)]
    R_ = Image.new('RGB', (CW * Z * 3, CH * Z + 34), (255, 248, 238)); [R_.paste(t_, (i * CW * Z, 34)) for i, t_ in enumerate(tiles)]
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    except Exception: font = ImageFont.load_default()
    ImageDraw.Draw(R_).text((10, 6), f"{label} drawing: outline overlap {best[0]:.2f}  |  camera yaw {math.degrees(cam['th']):.0f} deg, pitch {math.degrees(cam['ph']):.0f} deg", fill=(59, 32, 22), font=font)
    rows.append(R_); print(f'{label} view outline overlap (IoU) {best[0]:.3f} shift {best[1:]}')
S = Image.new('RGB', (rows[0].width, 64 + sum(r.height for r in rows)), (255, 248, 238)); d = ImageDraw.Draw(S); y = 64
for r_ in rows: S.paste(r_, (0, y)); y += r_.height
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception: font = ImageFont.load_default()
d.text((10, 6), f"Giant clam: game model {bk['game_tris']} triangles (left), the K2 drawings (middle), outlines (right: cyan = model, red = drawing)", fill=(59, 32, 22), font=font)
d.text((10, 34), f"baked from a {bk['dense_tris']:,}-triangle sculpt  |  same mesh in both rows: only the lid turns on its hinge", fill=(59, 32, 22), font=font)
S.save(D + 'clam_cmp.png'); json.dump(res, open(D + 'out/cmp_iou.json', 'w'))
