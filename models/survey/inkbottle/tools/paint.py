# Paint the dense ink bottle from the drawing (K0 sheet, bottom row second; copied from models/survey/rolledmap/tools/paint.py). The
# drawing is projected onto the dense vertices it can see (depth-tested against the game shapes), blended by n.d^4. Every part reads
# its own cleaned copy of the sheet: only pixels where that part is the front-most game shape in the drawing (an id buffer of the
# fitted shapes, eroded) and clear of the green screen; those colours are then bled outward. The dark glass sits on the green, so
# it reads only pixels at least 2 px inside the outline with no green tint at all (key < 10), and no brass from the rim (the neck
# below it shows a gold collar through the glass, so gold is kept there); the
# brass reads no violet; the quill reads no brass near the ring.
# What the drawing does not show (second stage, only where the drawing saw nothing): glass, brass and opening turned about the
# bottle's axis in 1/8 turns; then (last stage, no depth test) the part's own bled colours. The quill is one sheet drawn on both
# sides in the game, so its back shows its painted front. Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V
import shapes as S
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
                vis = (dep >= sample(zb, u, vv) - .012).astype(F32) if vw.get('ztest', True) else np.ones(nv, F32)
                nd = nn @ vw['proj'].D; nd = np.abs(nd) if two else np.clip(nd, 0, 1)
                nd = np.maximum(nd, .05) if not vw.get('ztest', True) else nd
                if vw.get('flat'): nd = np.maximum(np.abs(nn @ vw['proj'].D), .6)      # hidden undersides: any facing counts
                img = src[vw.get('srcpart', n)][vw.get('src', 1)]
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
def turn_axis(a, c, ax):
    """turn by angle a about the line through c along unit vector ax (Rodrigues)"""
    ax = np.asarray(ax, np.float64); ax /= np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    R = (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K).astype(F32); c = np.asarray(c, F32)
    def m(p, n): return (p - c) @ R.T + c, n @ R.T
    return m
def mirror_x(c):
    def m(p, n):
        p = p.copy(); n = n.copy(); p[:, 0] = 2 * c - p[:, 0]; n[:, 0] *= -1; return p, n
    return m
def flip_n(p, n): return p, -n
def main():
    rig = json.load(open(ME + 'out/rig.json')); proj = V.make_proj(rig['cam'])
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in names}; del d
    rgb, fg, key = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    clean = V.clean_fg(fg, key, 1)
    allv = np.concatenate([low[n][0] for n in names]); offs = np.cumsum([0] + [len(low[n][0]) for n in names])
    allf = np.concatenate([low[n][1] + offs[i] for i, n in enumerate(names)]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32)
    for i, n in enumerate(names):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best; best[b] = z[b]; ids[b] = i
    idv = np.zeros(shape + (3,), np.uint8); cols = [(255, 80, 80), (80, 255, 80), (80, 80, 255), (255, 255, 80), (80, 255, 255)]
    for i in range(len(names)): idv[ids == i] = cols[i]
    x0, y0, x1, y1 = reg; cv2.imwrite(ME + 'dbg/ids.png', cv2.cvtColor(cv2.resize((idv[y0:y1, x0:x1] * .5 + rgb[y0:y1, x0:x1] * .5).astype(np.uint8), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    src = {}; brass = C['brass']; violet = (H >= 200) & (H < 320) & (Sa > .15)
    rows = np.arange(shape[0])[:, None] * np.ones((1, shape[1]), bool)
    clean_glass = V.clean_fg(fg, key, 2) & (key < 10)                     # dark glass on green: only pixels well inside the bottle
    for i, n in enumerate(names):
        if n == 'glass': rule = ~(ndi.binary_dilation(brass, iterations=2) & (rows < 761)); cl = clean_glass; er = 1   # the neck shows gold through the glass
        elif n == 'brass': rule = ~violet; cl = clean; er = 1
        elif n == 'ink': rule = np.ones(shape, bool); cl = clean; er = 0
        else: rule = ~(ndi.binary_dilation(brass, iterations=1) & (rows > 715)); cl = clean; er = 1
        sel = (ndi.binary_erosion(ids == i, iterations=er) if er else ids == i) & cl & rule
        src[n] = {1: bleed_reg(rgb, sel, reg)}
        print('  source %-6s %5d px' % (n, int(sel.sum())))
    Dv = lambda st, prio, mir=None, parts=None, **kw: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts, **kw)
    ax_c = np.zeros(3); ax = np.array([0., 1, 0])                          # the bottle's axis
    views = [Dv(1, 1.)]
    views += [Dv(2, .9 - .02 * min(j, 8 - j), turn_axis(2 * np.pi * j / 8, ax_c, ax), {'glass', 'brass', 'ink'}) for j in range(1, 8)]
    views += [Dv(3, .5, None, {n}, ztest=False, flat=True) for n in names]
    paint(Gd, names, views, src, zb)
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
