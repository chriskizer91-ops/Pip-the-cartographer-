# Game model rendered in headless Chrome on the epic test stage (game lights and material) at each drawing's fitted camera and scale,
# beside the drawing; outline overlap (IoU) against the drawn outline from the green-screen copy. The sunk drawings are scored only
# above the drawn water (the lake is not part of the model; the level adds it).  usage: cmp.py [out.png]
import json, sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; OUT = sys.argv[1] if len(sys.argv) > 1 else ME + 'belfry_cmp.png'
CAMS = json.load(open(ME + 'out/cams.json')); rgb, fg, bg = V.sheet()
DIST, FOV = 150.0, 7.97     # far enough to look flat, near enough for the depth buffer to keep 3 cm apart
VIS = 2 * DIST * np.tan(np.radians(FOV / 2)); TY = 6.0
def shots():
    S_ = []; meta = []
    for k in V.ORDER:
        c = CAMS[k]; h = int(round(c['s'] * VIS)); out = ME + 'out/c_%s.png' % k
        S_.append({'make': 'makeSunkenBelfry', 'args': [{'state': V.STATE[k]}], 'w': h, 'h': h, 'pose': {'t': 0, 'still': True},
                   'cam': {'yaw': c['th'], 'pitch': c['ph'], 'dist': DIST, 'fov': FOV, 'target': [0, TY, 0]}, 'mask': True, 'out': out})
        meta.append((k, c, h, out))
    job = {'js': ['/models/mere/belfry/out/test/mere.js'], 'tex': ['/models/mere/belfry/out/test/mere.tex.json'], 'w': 600, 'h': 600, 'shots': S_}
    json.dump(job, open(ME + 'out/cmp_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/cmp_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tris = json.loads(r.stdout.splitlines()[0])['tris'] if r.stdout.strip() else 0
    return meta, tris, errs
def score(k, c, h, out):
    P = V.make_proj(c); u, v, _ = P(np.array([[0, TY, 0.]])); cu, cv = float(u[0]), float(v[0])
    im = np.asarray(Image.open(out).convert('RGB')); mm = np.asarray(Image.open(out.replace('.png', '_m.png')).convert('RGB')).astype(int)
    mod = ~((mm[..., 1] > 200) & (mm[..., 0] < 90) & (mm[..., 2] < 90))
    x0, y0 = int(round(cu - h / 2)), int(round(cv - h / 2)); reg = V.REG[k]
    ref = np.zeros((h, h), bool); art = np.zeros((h, h, 3), np.uint8); art[:] = (225, 179, 139)
    for yy in range(h):
        Y = y0 + yy
        if Y < reg[1] or Y >= reg[3]: continue
        xs = np.arange(x0, x0 + h); ok = (xs >= reg[0]) & (xs < reg[2]); ref[yy, ok] = fg[Y, xs[ok]]; art[yy, ok] = rgb[Y, xs[ok]]
    cut = None
    if k in V.WATER:      # score only above the drawn water: the model's part under the lake is not compared
        cut = V.WATER[k] - y0; ref[max(cut, 0):] = False
        for yy in range(max(cut, 0), min(h, V.REG[k][3] + 40 - y0)):
            Y = y0 + yy; xs = np.arange(x0, x0 + h); ok = (xs >= 0) & (xs < rgb.shape[1]) & (Y < rgb.shape[0])
            if Y < rgb.shape[0]: art[yy, ok] = rgb[Y, xs[ok]]
    best = (0, 0, 0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            q = np.roll(np.roll(mod, dx, 1), dy, 0)
            if cut is not None: q = q.copy(); q[max(cut, 0):] = False
            iou = (q & ref).sum() / max(1, (q | ref).sum())
            if iou > best[0]: best = (iou, dx, dy)
    im = np.roll(np.roll(im, best[1], 1), best[2], 0)
    if cut is not None:     # the model under the drawn water line: tinted lake blue (the level's lake covers it)
        im = im.copy(); sub = im[max(cut, 0):].astype(np.float32); lake = np.array((40, 140, 170), np.float32)
        isbg = (np.abs(sub - np.array((227, 184, 140))).max(-1) < 12)[..., None]
        im[max(cut, 0):] = np.where(isbg, sub, sub * .4 + lake * .6).astype(np.uint8)
    mm_ = mod.copy()
    if cut is not None: mm_[max(cut, 0) + 30:] = False
    ys, xs = np.nonzero(ref | mm_); bb = (max(0, ys.min() - 8), min(h, ys.max() + 8), max(0, xs.min() - 8), min(h, xs.max() + 8))
    return float(best[0]), im[bb[0]:bb[1], bb[2]:bb[3]], art[bb[0]:bb[1], bb[2]:bb[3]]
def main():
    meta, tris, errs = shots(); res = {}; tiles = []
    for k, c, h, out in meta:
        iou, im, art = score(k, c, h, out); res[k] = round(iou, 3)
        a = Image.fromarray(im); b = Image.fromarray(art); W_, H_ = a.size
        T = Image.new('RGB', (W_ * 2 + 10, H_ + 30), (255, 255, 255)); T.paste(a, (0, 28)); T.paste(b, (W_ + 10, 28)); d = ImageDraw.Draw(T)
        d.text((6, 6), '%s: game model (left) vs drawing (right)   outline overlap (IoU) %.3f' % (V.LAB[k], iou), fill=(0, 0, 0)); tiles.append(T)
    Wt = max(t.width for t in tiles[:2]) * 2 + 10; rows = [tiles[:2], tiles[2:]]
    Ht = sum(max(t.height for t in r) for r in rows) + 40; S = Image.new('RGB', (max(sum(t.width for t in r) for r in rows) + 10, Ht), (255, 255, 255)); y = 34
    for r in rows:
        x = 0
        for t in r: S.paste(t, (x, y)); x += t.width + 10
        y += max(t.height for t in r)
    m_ = json.load(open(ME + 'meta.json')); st_ = json.load(open(ME + 'out/low_stats.json'))['per_piece']
    tw = st_['whole'] + st_['bell'] + st_['wplant']; ts = st_['sunk'] + st_['splant']
    d = ImageDraw.Draw(S); d.text((8, 10), 'Sunken belfry game model: whole %d triangles, sunk %d triangles, baked from a %s-triangle painted sculpt. Same camera and scale as each drawing (top: sunk, scored above the drawn water; bottom: whole).' % (tw, ts, '{:,}'.format(m_['dense'])), fill=(0, 0, 0))
    S.save(OUT); json.dump({'iou': res, 'tris': tris}, open(ME + 'out/cmp.json', 'w'))
    print('IoU', res, 'tris', tris, 'errors', errs)
if __name__ == '__main__': main()
