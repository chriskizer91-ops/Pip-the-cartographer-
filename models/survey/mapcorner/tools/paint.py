# Paint the dense map corner from the drawing (K0 sheet, top row right). The drawing is face-on, so every dense vertex reads the drawing
# straight through its own (x, y). Every part reads its own cleaned copy of the sheet: only the pixels where that part is the front-most
# game shape in the drawing (an id buffer of the fitted shapes, eroded) AND that have the part's colours, with those colours bled
# outward over everything else - so the green screen never paints the paper's torn edge, the seal's red never paints the paper, and
# the paper never paints the seal (no green fringe, clean colours).
#   front:  the paper's own pixels (map, river, land, dashed route, torn rim), seal and green-fringe pixels taken out
#   seal:   the wax pixels inside the scalloped ring (the stamped star and disc on the top, the ring on the slanted sides)
#   ribbon: the red ribbon pixels
#   back:   not drawn: the paper's plain parchment pixels only (no map ink, no land or water), read through the sheet
# Output: out/dense_painted.npz (v, n, col per part), dbg/dense_views.png, dbg/sources.png
import numpy as np, cv2, sys, os, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; F32 = np.float32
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
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not m.any(): continue
        z = l0 * d[a] + l1 * d[b] + l2 * d[c]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], z[m])
    return zb
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def bleed_reg(rgb, m, reg, pad=60, erode=0):
    x0, y0, x1, y1 = reg; x0, y0 = max(0, x0 - pad), max(0, y0 - pad); x1, y1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    out = np.zeros_like(rgb); out[y0:y1, x0:x1] = V.bleed(rgb[y0:y1, x0:x1], m[y0:y1, x0:x1], erode); return out
def main():
    rig = json.load(open(ME + 'out/rig.json')); fit = json.load(open(ME + 'out/fit.json')); cam = rig['cam']; proj = V.make_proj(cam)
    d = np.load(ME + 'out/dense.npz'); L = np.load(ME + 'out/low_exact.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]
    Gd = {n: dict(v=d[n + '_v'], n=d[n + '_n']) for n in names}; low = {n: (L[n + '_v'], L[n + '_f']) for n in names}
    print('dense triangles', sum(len(d[n + '_f']) for n in names))
    rgb, fg, bgm = V.sheet(); H, Sa, Vv = V.hsv(rgb); reg = V.REG; shape = rgb.shape[:2]
    best = np.full(shape, -1e9, F32); ids = np.full(shape, -1, np.int32); vis = ['front', 'seal', 'ribbon']
    for i, n in enumerate(vis):
        z = zbuf_tris(*low[n], proj, shape, reg); b = z > best; best[b] = z[b]; ids[b] = i
    f = rgb.astype(np.float32); green = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
    near_bg = ndi.binary_dilation(bgm, iterations=3)
    fringe = near_bg & (green > 6)                                                # edge pixels mixed with the green screen
    se = fit['seal']; yy, xx = np.mgrid[0:shape[0], 0:shape[1]]; rr = np.hypot(xx - se['u'], yy - se['v'])
    wax = ((H < 24) | (H > 330)) & (Sa > .42)                                      # the red wax / ribbon (and the drawn route dashes)
    parch = (H >= 22) & (H < 50) & (Sa < .55) & (Vv > .72)                         # plain parchment (no ink, land or water)
    sel = {}
    sel['front'] = ndi.binary_erosion(ids == 0, iterations=2) & fg & ~fringe & ~(wax & (rr < se['rb'] + 8))
    sel['seal'] = ndi.binary_erosion(ids == 1, iterations=1) & fg & ~fringe & (rr < se['rb'] - 1) & ~parch
    sel['ribbon'] = ndi.binary_erosion(ids == 2, iterations=1) & fg & ~fringe & wax
    sel['back'] = sel['front'] & parch & ~ndi.binary_dilation(~parch & fg, iterations=2)
    src = {n: bleed_reg(rgb, sel[n], reg) for n in sel}
    for n in sel: print('  source %-7s %6d px' % (n, int(sel[n].sum())))
    for n in names:
        g = Gd[n]; u, v, _ = proj(g['v']); g['col'] = sample(src['seal' if n == 'sealbase' else n], u, v).astype(np.uint8)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    # debug: the sources side by side, and the painted dense model splatted from the front and from the back, beside the drawing
    x0, y0, x1, y1 = reg; row = [src[n][y0:y1, x0:x1] for n in ('front', 'seal', 'ribbon', 'back')]
    cv2.imwrite(ME + 'dbg/sources.png', cv2.cvtColor(np.hstack(row), cv2.COLOR_RGB2BGR))
    out = []
    for back in (False, True):
        can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()])
        if back: P_ = P_ * np.array([-1, 1, -1], F32)
        u, v, dep = proj(P_); o = np.argsort(dep)
        ui = (u[o] - x0).astype(int); vi = (v[o] - y0).astype(int); ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]
        out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(np.hstack(out), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
