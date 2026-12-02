# Paint the dense frog stone from the drawing (K4 sheet, bottom row, middle). The drawing is projected onto the dense vertices it can
# see (depth-tested against the game shapes), blended by |n.d|^4. Every part reads its own cleaned copy of the sheet: only pixels where
# that part is the front-most game shape in the drawing (an id buffer of the fitted shapes, eroded), clear of the magenta screen and of
# the other parts' colours: stone parts never take leaf or petal pixels (the drawn leaves are found by the fitted leaf cards, which sit
# on them), the leaves take only their green, the flower only its pink and yellow. Those colours are bled outward over everything else,
# so no magenta fringe or neighbouring colour can be painted. The moss is whatever the drawing shows on each facet.
# What the drawing does not show is filled from what it does: the frog's right side (-x) is its drawn left side mirrored
# (the body's sides, which the drawing shows only as slivers half hidden by leaves, take the drawn front of the body turned round), the back of
# the head takes its drawn front reflected front-to-back (mouth line and nostrils left out), the back of the body the drawn chest and
# front legs reflected front-to-back, the boulders' hidden facets their drawn facets turned round,
# then anything left over is projected straight through (no depth test). Leaves and the flower are cards seen face-on: no depth test.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; F32 = np.float32; WEXP = 4
SKIP = ()
def zbuf_tris(v, f, proj, shape, reg):
    H, Wd = shape; zb = np.full((H, Wd), -1e9, F32); u, vv, d = proj(np.asarray(v, F32))
    for a, b, c in f:
        A, B, Cc = (u[a], vv[a]), (u[b], vv[b]), (u[c], vv[c])
        x0 = max(int(np.floor(min(A[0], B[0], Cc[0]))) - 1, reg[0]); x1 = min(int(np.ceil(max(A[0], B[0], Cc[0]))) + 1, reg[2] - 1)
        y0 = max(int(np.floor(min(A[1], B[1], Cc[1]))) - 1, reg[1]); y1 = min(int(np.ceil(max(A[1], B[1], Cc[1]))) + 1, reg[3] - 1)
        if x1 < x0 or y1 < y0: continue
        den = (B[1] - Cc[1]) * (A[0] - Cc[0]) + (Cc[0] - B[0]) * (A[1] - Cc[1])
        if abs(den) < 1e-9: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        l0 = ((B[1] - Cc[1]) * (xs - Cc[0]) + (Cc[0] - B[0]) * (ys - Cc[1])) / den; l1 = ((Cc[1] - A[1]) * (xs - Cc[0]) + (A[0] - Cc[0]) * (ys - Cc[1])) / den; l2 = 1 - l0 - l1
        e = -1.0 / max(1., np.sqrt(abs(den))); m = (l0 >= e) & (l1 >= e) & (l2 >= e)
        if not m.any(): continue
        z = l0 * d[a] + l1 * d[b] + l2 * d[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], z[m])
    return zb
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def bleed_reg(rgb, m, reg, pad=150):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1]); return out
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def turn_about(a, c):
    R = rot_y(a); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def paint(Gd, names, views, src, zb):
    t = time.time()
    for n in names:
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32); two = False
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                if vw.get('uvf') is not None: u, vv = vw['uvf'](p)          # swatch view: a fixed map onto a clean drawn patch
                vis = (dep >= sample(zb, u, vv) - .012).astype(F32) if vw.get('ztest', True) else np.ones(nv, F32)
                nd = nn @ vw['proj'].D; nd = np.abs(nd) if (two or not vw.get('ztest', True)) else np.clip(nd, 0, 1)
                nd = np.maximum(nd, .05) if not vw.get('ztest', True) else nd
                img = src[n][vw.get('src', 1)]
                if vw.get('mindot'): nd = np.where(nd >= vw['mindot'], nd, 0)     # grazing facets read a stretched sliver of the drawing: leave them to later stages
                w = nd ** WEXP * vw['prio'] * vis * (1 - seen)
                seen_st = np.maximum(seen_st, np.clip((vis * nd) / .25, 0, 1))
                c = sample(img, u, vv).astype(F32); acc += c * w[:, None]; ws += w
            seen = np.maximum(seen, seen_st)
        good = ws > 1e-4; col = np.zeros((nv, 3), F32); col[good] = acc[good] / ws[good][:, None]
        dst = ~good
        if dst.any() and good.any():
            key = np.hstack([g['v'], g['n'] * .08]); _, ix = cKDTree(key[good]).query(key[dst]); col[dst] = col[good][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-6s painted from the art %.1f%%' % (n, 100 * good.mean()), round(time.time() - t, 1), flush=True)
def mirror_x(p, n): return p * np.array([-1, 1, 1], F32), n * np.array([-1, 1, 1], F32)
def main():
    rig = json.load(open(ME + 'out/rig.json')); proj = V.make_proj(rig['cam'])
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    pn = [n for n in names if n not in SKIP]
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in pn}; del d
    rgb, fg, mag = V.sheet(); H, Sa, Vv = V.hsv(rgb); reg = V.REG; shape = rgb.shape[:2]
    clean = V.clean_fg(fg, mag, 1); src = {}
    allv = np.concatenate([low[n][0] for n in names]); offs = np.cumsum([0] + [len(low[n][0]) for n in names])
    allf = np.concatenate([low[n][1] + offs[i] for i, n in enumerate(names)]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    stone_names = [n for n in names if n not in ('leaf', 'flower')]
    sv = np.concatenate([low[n][0] for n in stone_names]); so = np.cumsum([0] + [len(low[n][0]) for n in stone_names])
    sf = np.concatenate([low[n][1] + so[i] for i, n in enumerate(stone_names)])
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        if n in ('leaf', 'flower'): continue
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best; best[b] = z[b]; ids[b] = i
    lz = zbuf_tris(*low['leaf'], proj, shape, reg) > -1e8; fz = zbuf_tris(*low['flower'], proj, shape, reg) > -1e8
    pink = ((H > 320) | (H < 12)) & (Sa > .25) & (Vv > .45); yel = (H > 38) & (H < 62) & (Sa > .7) & (Vv > .7)
    green = (H > 50) & (H < 170) & (Sa > .3)
    petal = ndi.binary_dilation(fz, iterations=5) & (pink | yel)
    leafpx = ndi.binary_dilation(lz, iterations=7) & green & ~petal          # drawn leaves: green where a fitted leaf card sits
    for i, n in enumerate(names):
        if n in SKIP: continue
        if n == 'leaf': sel = ndi.binary_erosion(lz, iterations=1) & green & clean & ~petal
        elif n == 'flower': sel = ndi.binary_erosion(fz, iterations=1) & (pink | yel) & ndi.binary_erosion(fg, iterations=2)     # pink is close to the magenta key: outline erosion only
        else: sel = ndi.binary_erosion(ids == i, iterations=1 if n in ('eye', 'foot') else 2) & clean & ~leafpx & ~petal & ~(fz | lz)
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        src[n][2] = bleed_reg(rgb, sel & ~ndi.binary_dilation(Vv < .45, iterations=2), reg) if n == 'head' else src[n][1]     # back fill: no mouth line or nostrils
        print('  source %-7s %5d px' % (n, int(sel.sum())))
    D = lambda st, prio, mir=None, parts=None, **kw: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts, **kw)
    body = {'torso', 'head', 'eye', 'leg', 'foot'}
    views = [D(1, 1., None, set(stone_names) - {'torso'}), D(1, 1., None, {'torso'}, mindot=.55), D(1, 1., None, {'leaf', 'flower'}, ztest=False)]
    views += [D(2, 1., mirror_x, body - {'torso'}), D(2, 1., mirror_x, {'torso'}, mindot=.55)]                                                   # the frog's right side: its drawn left side mirrored
    def zmir(c):
        def m(p, n): return p * np.array([1, 1, -1], F32) + np.array([0, 0, 2 * c], F32), n * np.array([1, 1, -1], F32)
        return m
    ctr = {nm: float(np.mean(low[nm][0][:, 2])) for nm in ('torso', 'head')}
    views += [D(3, 1., zmir(ctr['head']), {'head'}, src=2, ztest=False)]   # the back of the head: its drawn front reflected front-to-back, mouth line and nostrils left out
    # the back of the body: the drawn front of the body (chest, front legs and jaw: stone and moss, no feet, mouth line or leaves) reflected front-to-back
    selb = np.zeros(shape, bool)
    for nm in ('torso', 'leg', 'head'): selb |= ndi.binary_erosion(ids == names.index(nm), iterations=2) & clean & ~leafpx & ~petal & ~(fz | lz)
    selb &= ~ndi.binary_dilation(Vv < .45, iterations=2) | (ids != names.index('head'))
    selb &= ~ndi.binary_dilation(fz, iterations=12)                                       # nothing pink from round the flower
    src['torso'][3] = bleed_reg(rgb, selb, reg)
    views += [D(3, 1., zmir(ctr['torso']), {'torso'}, src=3, ztest=False)]
    views += [D(3, 1., turn_about(a, (0., 0., ctr['torso'])), {'torso'}, src=3, ztest=False) for a in (np.pi / 2, -np.pi / 2)]   # the body's sides: its drawn front turned round
    R = json.load(open(ME + 'out/fit.json'))['rocks']; k = rig['scale']
    for (x, z, r, h, sp) in R:
        views += [D(3, 1., turn_about(np.radians(60 * j), (k * x, 0., k * z)), {'rock'}) for j in range(1, 6)]
    views += [D(4, .8, None, set(pn), ztest=False, src=2)]                                       # anything still unseen: straight through
    paint(Gd, pn, views, src, zb)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    views_img(Gd, proj, rgb)
def views_img(Gd, proj, rgb):
    """the painted dense model splatted at the drawing's camera, from the back, beside the drawing"""
    x0, y0, x1, y1 = V.REG; out = []
    P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
    for back in (False, True):
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140); P = P_
        if back: P = P_ @ rot_y(np.pi).T
        u, v, dep = proj(P); o = np.argsort(dep)
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx - x0).astype(int); vi = (v[o] + dy - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(cv2.resize(np.hstack(out), None, fx=1.5, fy=1.5, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
