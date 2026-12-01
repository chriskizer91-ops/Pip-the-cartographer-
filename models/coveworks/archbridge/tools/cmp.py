# Game model rendered in headless Chrome on the epic test stage (game lights and material) at the drawing's fitted camera and scale,
# beside the drawing; outline overlap (IoU) against the drawn outline (green screen key). usage: cmp.py [out.png]
import json, sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V, model
ME = V.ME; OUT = sys.argv[1] if len(sys.argv) > 1 else ME + 'archbridge_cmp.png'
Q, CAM = model.params(); RIG = json.load(open(ME + 'out/rig.json')); OFF = np.array(RIG['off'])
rgb, fg, gk = V.sheet()
DIST, FOV = 150.0, 7.97
VIS = 2 * DIST * np.tan(np.radians(FOV / 2)); TY = 1.6
def shoot():
    h = int(round(CAM['s'] * VIS)); out = ME + 'out/c_q.png'
    job = {'js': ['/models/coveworks/archbridge/out/test/coveworks.js'], 'tex': ['/models/coveworks/archbridge/out/test/coveworks.tex.json'], 'w': 600, 'h': 600,
           'shots': [{'make': 'makeArchBridge', 'w': h, 'h': h, 'pose': {'t': 0, 'still': True}, 'bg': '#e3b88c',
                      'cam': {'yaw': CAM['th'], 'pitch': CAM['ph'], 'dist': DIST, 'fov': FOV, 'target': [0, TY, 0]}, 'mask': True, 'out': out}]}
    json.dump(job, open(ME + 'out/cmp_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/cmp_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tris = json.loads(r.stdout.splitlines()[0])['tris'] if r.stdout.strip() else 0
    return h, out, tris, errs
def score(h, out):
    P = V.make_proj(CAM); u, v, _ = P(np.array([[0, TY, 0.]]) + OFF); cu, cv = float(u[0]), float(v[0])
    im = np.asarray(Image.open(out).convert('RGB')); mm = np.asarray(Image.open(out.replace('.png', '_m.png')).convert('RGB')).astype(int)
    mod = ~((mm[..., 1] > 200) & (mm[..., 0] < 90) & (mm[..., 2] < 90))
    x0, y0 = int(round(cu - h / 2)), int(round(cv - h / 2)); reg = V.REG
    ref = np.zeros((h, h), bool); art = np.zeros((h, h, 3), np.uint8); art[:] = (227, 184, 140)
    for yy in range(h):
        Y = y0 + yy
        if Y < reg[1] or Y >= reg[3]: continue
        xs = np.arange(x0, x0 + h); okk = (xs >= reg[0]) & (xs < reg[2]); ref[yy, okk] = fg[Y, xs[okk]]
        row = rgb[Y, xs[okk]].copy(); row[~fg[Y, xs[okk]]] = (227, 184, 140); art[yy, okk] = row
    best = (0, 0, 0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & ref).sum() / max(1, (q | ref).sum())
            if iou > best[0]: best = (iou, dx, dy)
    im = np.roll(np.roll(im, best[1], 1), best[2], 0)
    ys, xs = np.nonzero(ref | mod); bb = (max(0, ys.min() - 8), min(h, ys.max() + 8), max(0, xs.min() - 8), min(h, xs.max() + 8))
    return float(best[0]), im[bb[0]:bb[1], bb[2]:bb[3]], art[bb[0]:bb[1], bb[2]:bb[3]]
def main():
    h, out, tris, errs = shoot(); iou, im, art = score(h, out)
    a = Image.fromarray(im).resize((im.shape[1] * 2, im.shape[0] * 2), Image.NEAREST); b = Image.fromarray(art).resize((art.shape[1] * 2, art.shape[0] * 2), Image.NEAREST)
    W_, H_ = a.size; S = Image.new('RGB', (W_, H_ * 2 + 70), (255, 255, 255)); S.paste(a, (0, 40)); S.paste(b, (0, H_ + 66)); d = ImageDraw.Draw(S)
    dense = json.load(open(ME + 'meta.json'))['dense']
    d.text((8, 6), 'Stone arch footbridge game model: %d triangles, baked from a %s-triangle painted sculpt. Same camera and scale as the drawing.' % (tris, '{:,}'.format(dense)), fill=(0, 0, 0))
    d.text((8, 22), 'top: game model (game lights)    outline overlap with the drawing (IoU) %.3f' % iou, fill=(0, 0, 0))
    d.text((8, H_ + 48), 'bottom: the drawing (K2 sheet, top row middle)', fill=(0, 0, 0))
    S.save(OUT); json.dump({'iou': {'q': round(iou, 3)}, 'tris': tris}, open(ME + 'out/cmp.json', 'w'))
    print('IoU', round(iou, 3), 'tris', tris, 'errors', errs)
if __name__ == '__main__': main()
