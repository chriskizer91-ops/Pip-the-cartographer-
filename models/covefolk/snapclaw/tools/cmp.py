# Game model (rendered in headless Chrome on the epic test stage, game lights and material) at each drawing's fitted camera and scale,
# above the drawing; outline overlap (IoU) against the drawn outline from the green-screen copy. Six columns: the five standing views
# and the tucked block (for the tucked drawing the camera pitch is re-chosen, since the block now rests flat on its bottom face).
# usage: cmp.py [out.png]
import json, sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; OUT = sys.argv[1] if len(sys.argv) > 1 else ME + 'snapclaw_cmp.png'
CF = json.load(open(ME + 'out/crab_fit.json')); FS = json.load(open(ME + 'out/shell_fit.json'))
CAMS = dict(CF['cams']); CAMS['tuck'] = FS['cams'].get('tuck_rest', FS['cams']['tuck'])
rgb, fg, bg = V.sheet()
DIST, FOV = 80.0, 2.0; VIS = 2 * DIST * np.tan(np.radians(FOV / 2)); TY = .62
LAB = {'front': 'front', 'q1': 'front three-quarter', 'side': 'side', 'q3': 'back three-quarter', 'back': 'back', 'tuck': 'tucked'}
TUCK_PH = [None]   # the tucked drawing's own fitted camera (fit_shell.py, resting block)
def shots():
    S_ = []; meta = []
    for k in V.ORDER + ['tuck'] * len(TUCK_PH):
        i = len([m for m in meta if m[0] == k]); c = dict(CAMS[k])
        if k == 'tuck' and TUCK_PH[i] is not None: c['ph'] = TUCK_PH[i]
        h = int(round(c['s'] * VIS)); ty = .45 if k == 'tuck' else TY
        out = ME + 'out/c_%s%s.png' % (k, i if k == 'tuck' else '')
        S_.append({'make': 'makeSnapclaw', 'w': h, 'h': h, 'pose': {'t': 0, 'still': True, 'tucked': k == 'tuck'},
                   'cam': {'yaw': c['th'], 'pitch': c['ph'], 'dist': DIST, 'fov': FOV, 'target': [0, ty, 0]}, 'mask': True, 'out': out})
        meta.append((k, c, h, ty, out))
    job = {'js': ['/models/covefolk/snapclaw/out/test/covefolk.js'], 'tex': ['/models/covefolk/snapclaw/out/test/covefolk.tex.json'], 'w': 600, 'h': 600, 'shots': S_}
    json.dump(job, open(ME + 'out/cmp_job.json', 'w'))
    r = subprocess.run(['python3', '/home/claude/work/tools/epic/shoot.py', ME + 'out/cmp_job.json'], capture_output=True, text=True)
    errs = [l for l in r.stdout.splitlines() if l.startswith('PAGE ERRORS')] + ([r.stderr[-400:]] if r.returncode else [])
    tris = json.loads(r.stdout.splitlines()[0])['tris']
    return meta, tris, errs
def score(k, c, h, ty, out):
    """IoU of the model outline with the drawn outline, best over +-3 px shifts; returns iou, model crop, art crop"""
    if k == 'tuck':   # the tucked block rests on the ground: its target point is placed by the drawn block's centre column / ground row
        P = V.make_proj(c); u0, v0 = c['u0'], V.TUCK_G
        R_, U_, D_ = V.cam_vectors(c['th'], c['ph'])
    P = V.make_proj(c); u, v, _ = P(np.array([[0, ty, 0.]])); cu, cv = float(u[0]), float(v[0])
    im = np.asarray(Image.open(out).convert('RGB')); mm = np.asarray(Image.open(out.replace('.png', '_m.png')).convert('RGB')).astype(int)
    mod = ~((mm[..., 1] > 200) & (mm[..., 0] < 90) & (mm[..., 2] < 90))
    x0, y0 = int(round(cu - h / 2)), int(round(cv - h / 2)); reg = V.REG[k]
    ref = np.zeros((h, h), bool); art = np.zeros((h, h, 3), np.uint8); art[:] = (222, 179, 138)
    for yy in range(h):
        Y = y0 + yy
        if Y < reg[1] or Y >= reg[3]: continue
        xs = np.arange(x0, x0 + h); ok = (xs >= reg[0]) & (xs < reg[2]); ref[yy, ok] = fg[Y, xs[ok]]; art[yy, ok] = rgb[Y, xs[ok]]
    best = (0, 0, 0); R = 3
    for dx in range(-R, R + 1):
        for dy in range(-R, R + 1):
            q = np.roll(np.roll(mod, dx, 1), dy, 0); iou = (q & ref).sum() / max(1, (q | ref).sum())
            if iou > best[0]: best = (iou, dx, dy)
    im = np.roll(np.roll(im, best[1], 1), best[2], 0)
    return float(best[0]), im, art, best
def main():
    meta, tris, errs = shots(); res = {}; cols = []; tuck_best = None
    for k, c, h, ty, out in meta:
        iou, im, art, b = score(k, c, h, ty, out)
        if k == 'tuck':
            if tuck_best is None or iou > tuck_best[0]: tuck_best = (iou, im, art, c['ph'])
            continue
        res[k] = round(iou, 3); cols.append((k, iou, im, art))
    res['tuck'] = round(tuck_best[0], 3); cols.append(('tuck', tuck_best[0], tuck_best[1], tuck_best[2]))
    # crop every column to the crab's area and stack model over art
    tiles = []
    for k, iou, im, art in cols:
        h = im.shape[0]; cy = h // 2; top = max(0, cy - 230); bot = min(h, cy + 160 if k != 'tuck' else cy + 170)
        a = Image.fromarray(im[top:bot]); b = Image.fromarray(art[top:bot]); W_, H_ = a.size
        T = Image.new('RGB', (W_, H_ * 2 + 40), (255, 255, 255)); T.paste(a, (0, 28)); T.paste(b, (0, 28 + H_ + 10)); d = ImageDraw.Draw(T)
        d.text((6, 4), '%s  IoU %.3f' % (LAB[k] + (' (pitch %.2f)' % tuck_best[3] if k == 'tuck' else ''), iou), fill=(0, 0, 0))
        tiles.append(T)
    Wt = sum(t.width for t in tiles); Ht = max(t.height for t in tiles) + 30; S = Image.new('RGB', (Wt, Ht), (255, 255, 255)); x = 0
    for t in tiles: S.paste(t, (x, 30)); x += t.width
    d = ImageDraw.Draw(S); d.text((8, 8), 'Snapclaw game model (top, %d triangles, baked from a %s-triangle painted sculpt) vs the drawing (below), same camera and scale' % (tris, '{:,}'.format(json.load(open(ME + 'meta.json'))['dense'])), fill=(0, 0, 0))
    S.save(OUT); json.dump({'iou': res, 'tris': tris}, open(ME + 'out/cmp.json', 'w'))
    print('IoU', res, 'tris', tris, 'errors', errs)
if __name__ == '__main__': main()
