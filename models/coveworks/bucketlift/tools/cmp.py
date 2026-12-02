# The game model (packed test build, rendered by tools/epic/shoot.py with the game's lights) at the drawing's fitted camera and scale,
# (the bucket lift, cage raised rig.drawnLift as drawn) beside the art, with the triangle count and the outline overlap (IoU) printed on it -> bucketlift_cmp.png, out/cmp_iou.json
# The overlap is scored against the drawn outline (green screen), best of small shifts (up to 3 px).
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__)); import views as V
D = V.ME; rig = json.load(open(D + 'out/rig.json')); cam = rig['cam']; bk = json.load(open(D + 'out/bake.json'))
FOV, DIST, TY, WW, HH = 4, 200, 3.0, 900, 900; TX = 0.0
job = {'js': ['/models/coveworks/bucketlift/out/test/coveworks.js'], 'tex': ['/models/coveworks/bucketlift/out/test/coveworks.tex.json'], 'w': WW, 'h': HH, 'shots': [
    {'make': 'makeBucketLift', 'pose': {'t': 0, 'still': True, 'lift': rig['drawnLift']}, 'cam': {'yaw': cam['th'], 'pitch': cam['ph'], 'dist': DIST, 'fov': FOV, 'target': [TX, TY, 0]},
     'bg': '#e3b88c', 'mask': True, 'out': D + 'out/c_q.png'}]}
json.dump(job, open(D + 'out/cmp_job.json', 'w'))
r = subprocess.run([sys.executable, V.W + 'tools/epic/shoot.py', D + 'out/cmp_job.json'], capture_output=True, text=True)
print(r.stdout.strip().split('\n')[0][:300]); print(r.stderr[-800:] if r.returncode else '')
info = json.loads(r.stdout.strip().split('\n')[0])
rgb, fg, _ = V.sheet(); proj = V.make_proj(cam); u, v, _ = proj(np.array([[TX, TY, 0.]])); cu, cv = float(u[0]), float(v[0])
im = Image.open(D + 'out/c_q.png').convert('RGB'); ppu = im.height / (2 * DIST * math.tan(math.radians(FOV / 2))); k = cam['s'] / ppu
im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
mm = Image.open(D + 'out/c_q_m.png').convert('RGB').resize(im.size, Image.NEAREST)
CW, CH = 350, 350; cx, cy = im.width / 2, im.height / 2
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
art = rgbp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD].copy(); art[~fgp[rbox[1] + PAD:rbox[3] + PAD, rbox[0] + PAD:rbox[2] + PAD] & (art.sum(2) == 0)] = (0, 255, 0)
# outline overlay: model outline (cyan) on the art, drawn outline (red) on the model
q = np.roll(np.roll(mod, best[1], 1), best[2], 0)
edge = lambda m: m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
ov = (art * .55).astype(np.uint8); ov[edge(rm)] = (255, 40, 40); ov[edge(q)] = (0, 255, 255)
Z = 2; ZW, ZH = int(CW * Z), int(CH * Z); tiles = [Image.fromarray(x).resize((ZW, ZH), Image.NEAREST) for x in (shot, art, ov)]
S = Image.new('RGB', (ZW * 3, ZH + 60), (255, 248, 238)); [S.paste(t_, (i * ZW, 60)) for i, t_ in enumerate(tiles)]
d = ImageDraw.Draw(S)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception: font = ImageFont.load_default()
d.text((10, 6), f"Bucket lift: game model {bk['game_tris']} triangles (left), the K2 drawing (middle), outlines (right: cyan = model, red = drawing outline)", fill=(59, 32, 22), font=font)
d.text((10, 32), f"outline overlap {best[0]:.2f}  |  baked from a {bk['dense_tris']:,}-triangle sculpt  |  camera yaw {math.degrees(cam['th']):.0f} deg, pitch {math.degrees(cam['ph']):.0f} deg", fill=(59, 32, 22), font=font)
S.save(D + 'bucketlift_cmp.png'); json.dump({'q': round(best[0], 3)}, open(D + 'out/cmp_iou.json', 'w'))
print(f'three-quarter view outline overlap (IoU) {best[0]:.3f} shift {best[1:]}', info.get('tris'))
