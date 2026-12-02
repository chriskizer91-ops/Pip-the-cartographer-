# Paint the dense hibiscus bush from the drawing (K1 sheet, middle row, third). The drawing is projected onto the dense vertices it can see
# (depth-tested against the game shapes), blended by |n.d|^4 (|.| because petals are two-sided). Every part reads its own cleaned
# copy of the sheet: only pixels where that part is the front-most game shape in the drawing (an id buffer of the fitted shapes,
# eroded) AND that have the part's colour (leaf green / bark) AND that are clear of the magenta screen (views.clean_fg:
# eroded off the outline, no magenta tint) - those colours are then bled outward over everything else, so no magenta fringe, no bark
# on a leaf and no leaf on a petal can be painted. Petals read only pink pixels inside their own drawn flower (hue 335-22, which the
# magenta screen's blends (hue 300-330) never have, 2 px in from the outline); stamens only orange-yellow pixels along their drawn stamen.
# What the drawing does not show is filled in a second stage: the body from behind and from the sides takes the drawn leaves turned
# round (no depth test); flowers take their own bled colours where something hides them.
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC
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
        g = Gd[n]; nv = len(g['v']); acc = np.zeros((nv, 3), F32); ws = np.zeros(nv, F32); seen = np.zeros(nv, F32); two = n != 'body'
        for st in sorted(set(vw['stage'] for vw in views)):
            seen_st = np.zeros(nv, F32)
            for vw in [x for x in views if x['stage'] == st and (x.get('parts') is None or n in x['parts'])]:
                p, nn = g['v'], g['n']
                if vw.get('mir') is not None: p, nn = vw['mir'](p, nn)
                u, vv, dep = vw['proj'](p)
                vis = (dep >= sample(zb, u, vv) - .012).astype(F32) if vw.get('ztest', True) else np.ones(nv, F32)
                nd = nn @ vw['proj'].D; nd = np.abs(nd) if two else np.clip(nd, 0, 1)
                nd = np.maximum(nd, .05) if not vw.get('ztest', True) else nd
                img = src[n][vw.get('src', 1)]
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
def main():
    rig = json.load(open(ME + 'out/rig.json')); proj = V.make_proj(rig['cam'])
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    pn = [n for n in names if n + '_v' in d.files]                     # the back copies reuse the front flowers' islands: not painted
    Gd = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n']) for n in pn}; del d
    rgb, fg, mag = V.sheet(); C, (H, Sa, Vv) = V.classes(rgb); reg = V.REG; shape = rgb.shape[:2]
    clean = V.clean_fg(fg, mag, 1)                                     # leaves: off the outline, no magenta tint
    clean2 = ndi.binary_erosion(fg, iterations=2) & (mag < 60)          # petals are pink (their own "magenta-ness" is > 0): rely on the
    allv = np.concatenate([low[n][0] for n in names]); offs = np.cumsum([0] + [len(low[n][0]) for n in names])   # hue rule + 2 px erosion
    allf = np.concatenate([low[n][1] + offs[i] for i, n in enumerate(names)]); zb = zbuf_tris(allv, allf, proj, shape, reg)
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    flower_px = ndi.binary_dilation(ndi.binary_closing((C['pink'] | C['yellow']) & fg, iterations=2), iterations=3)
    src = {}
    sel = clean & (C['leaf'] | C['stem']) & ~flower_px; src['body'] = {1: bleed_reg(rgb, sel, reg)}; print('  source body  %6d px' % sel.sum())
    for k, F in SC.FLOWERS.items():
        disc = np.hypot(xx - F['c'][0], yy - F['c'][1]) < F['r'] * 1.25
        st = np.zeros(shape, bool); (ax, ay), (bx, by) = F['st']
        for q in np.linspace(0, 1, 40): st |= np.hypot(xx - (ax + (bx - ax) * q), yy - (ay + (by - ay) * q)) < 9
        st |= np.hypot(xx - bx, yy - by) < 16
        pk = clean2 & disc & C['pink'] & ~ndi.binary_dilation(C['yellow'] & st, iterations=1)
        ye = clean2 & st & C['yellow']
        src['p' + k] = {1: bleed_reg(rgb, pk, reg)}; src['a' + k] = {1: bleed_reg(rgb, ye, reg)}
        print('  source flower %s: petals %5d px, stamen %4d px' % (k, pk.sum(), ye.sum()))
    B = SC.BUD; bz = np.zeros(shape, bool)
    for q in np.linspace(0, 1, 20): bz |= np.hypot(xx - (B['a'][0] + (B['b'][0] - B['a'][0]) * q), yy - (B['a'][1] + (B['b'][1] - B['a'][1]) * q)) < B['r'] + 5
    sel = clean2 & bz & (C['pink'] | C['leaf']); src['bud'] = {1: bleed_reg(rgb, sel, reg)}; print('  source bud    %5d px' % sel.sum())
    D = lambda st, prio, mir=None, parts=None, **kw: dict(proj=proj, stage=st, prio=prio, mir=mir, parts=parts, **kw)
    fl = {n for n in pn if n != 'body'}
    views = [D(1, 1.)]
    views += [D(2, .8, turn_about(np.pi, (0, 0, 0)), {'body'}, ztest=False), D(2, .5, turn_about(np.pi / 2, (0, 0, 0)), {'body'}, ztest=False),
              D(2, .5, turn_about(-np.pi / 2, (0, 0, 0)), {'body'}, ztest=False)]
    views += [D(2, .8, None, fl, ztest=False)]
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
