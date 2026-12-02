# Leaning palm proof. The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at the drawing's fitted camera and scale,
# beside the art, with the triangle count and the outline overlap (IoU) printed on it -> leaningpalm_cmp.png, out/cmp_iou.json
# The overlap is scored against the drawn outline (magenta screen keyed out), best of small shifts (up to 3 px).
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V
D = V.ME; rig = json.load(open(D + 'out/rig.json')); cam = rig['cam']; bk = json.load(open(D + 'out/bake.json'))
FOV, DIST, TY, WW, HH = 4, 130, 3.2, 1040, 900; TX = 3.2
job = {'js': ['/models/palms/leaningpalm/out/test/palms.js'], 'tex': ['/models/palms/leaningpalm/out/test/palms.tex.json'], 'w': WW, 'h': HH, 'shots': [
    {'make': 'makeLeaningPalm', 'pose': {'t': 0, 'still': True}, 'cam': {'yaw': cam['th'], 'pitch': cam['ph'], 'dist': DIST, 'fov': FOV, 'target': [TX, TY, 0]},
     'bg': '#e3b88c', 'mask': True, 'out': D + 'out/c_q.png'}]}
json.dump(job, open(D + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/cmp_job.json'], capture_output=True, text=True)
print(r.stdout.strip().split('\n')[0][:300]); print(r.stderr[-800:] if r.returncode else '')
info = json.loads(r.stdout.strip().split('\n')[0])
rgb, fg, _ = V.sheet(); proj = V.make_proj(cam); u, v, _ = proj(np.array([[TX, TY, 0.]])); cu, cv = float(u[0]), float(v[0])
im = Image.open(D + 'out/c_q.png').convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); k = cam['s'] / ppu
im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
mm = Image.open(D + 'out/c_q_m.png').convert('RGB').resize(im.size, Image.NEAREST)
CW, CH = 520, 440; cx, cy = im.width / 2, im.height / 2
box = (int(round(cx - CW / 2)), int(round(cy - CH / 2))); box = box + (box[0] + CW, box[1] + CH)
rbox = (int(round(cu - CW / 2)), int(round(cv - CH / 2))); rbox = rbox + (rbox[0] + CW, rbox[1] + CH)
a = np.asarray(mm.crop(box)).astype(int); mod = ~((a[..., 1] > 200) & (a[..., 0] < 90) & (a[..., 2] < 90))
PAD = 200; fgp = np.pad(fg, PAD); rgbp = np.pad(rgb, ((PAD, PAD), (PAD, PAD), (0, 0)), constant_values=0); rgbp[:PAD] = rgbp[PAD + 2, None]
rm = fgp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD]
best = (0, 0, 0)
for dx in range(-3, 4):
    for dy in range(-3, 4):
        q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & rm).sum() / max(1, (q | rm).sum())
        if iou > best[0]: best = (float(iou), dx, dy)
shot = np.roll(np.roll(np.asarray(im.crop(box)), best[1], 1), best[2], 0)
art = rgbp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD].copy(); 
# outline overlay: model outline (cyan) on the art, drawn outline (red) on the model
q = np.roll(np.roll(mod, best[1], 1), best[2], 0)
edge = lambda m: m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ov = (rgbp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD] * .55).astype(np.uint8); ov[edge(rm)] = (255, 40, 40); ov[edge(q)] = (0, 255, 255)
meta = json.load(open(D + 'meta.json')); LP = np.array(meta['rig']['line']['pts']); lu, lv, _ = proj(LP)
import cv2
lp = np.round(np.stack([lu - rbox[0], lv - rbox[1]], 1)).astype(np.int32)
cv2.polylines(ov, [lp], False, (255, 230, 0), 2); [cv2.circle(ov, tuple(int(c) for c in q), 3, (255, 230, 0), -1) for q in lp[[0, -1]]]
Z = 2; art = art.copy(); bgm = ~rm; art[bgm] = (227, 184, 140); tiles = [Image.fromarray(x).resize((CW * Z, CH * Z), Image.NEAREST) for x in (shot, art, ov)]
S = Image.new('RGB', (CW * Z * 3, CH * Z + 60), (255, 248, 238)); [S.paste(t_, (i * CW * Z, 60)) for i, t_ in enumerate(tiles)]
d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception: font = ImageFont.load_default()
d.text((10, 6), f"Leaning palm: game model {bk['game_tris']} triangles (left), the K1 drawing (middle), outlines (right: cyan = model, red = drawing, yellow = Pip's walk line)", fill=(59, 32, 22), font=font)
d.text((10, 32), f"outline overlap {best[0]:.2f}  |  baked from a {bk['dense_tris']:,}-triangle sculpt  |  camera yaw {math.degrees(cam['th']):.0f} deg, pitch {math.degrees(cam['ph']):.0f} deg", fill=(59, 32, 22), font=font)
S.save(D + 'leaningpalm_cmp.png'); json.dump({'q': round(best[0], 3)}, open(D + 'out/cmp_iou.json', 'w'))
print(f'three-quarter view outline overlap (IoU) {best[0]:.3f} shift {best[1:]}', info.get('tris'))
