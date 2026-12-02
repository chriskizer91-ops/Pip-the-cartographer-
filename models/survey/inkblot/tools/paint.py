# Paint the dense ink blot from the drawing (K0 sheet, bottom row third). Every dense vertex reads the drawing through the drawing's
# fitted camera (out/rig.json: yaw 0, pitch 28 deg). The puddle and the droplets are separate blobs in the drawing, so each part reads
# its own cleaned copy of the sheet: only its own blob's pixels, minus the green-screen fringe (edge pixels next to the screen that
# are greener than they are red or blue), with those colours bled outward over everything else - so no green ever reaches the tile.
#   top, band: the puddle blob (the glossy top with its drawn violet / white highlights; the dark rounded rim on the band)
#   drops:     the three droplet blobs (each with its drawn highlight)
# Every face of this prop is seen in the drawing (the band's back slope faces the camera too), so nothing is invented.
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
    rig = json.load(open(ME + 'out/rig.json')); cam = rig['cam']; proj = V.make_proj(cam)
    d = np.load(ME + 'out/dense.npz'); names = [k[:-2] for k in d.files if k.endswith('_f')]
    Gd = {n: dict(v=d[n + '_v'], n=d[n + '_n']) for n in names}
    print('dense triangles', sum(len(d[n + '_f']) for n in names))
    rgb, fg, bgm = V.sheet(); reg = V.REG
    lab, nl = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, nl + 1)); big = int(np.argmax(sz)) + 1
    pud = lab == big; drp = fg & ~pud
    f = rgb.astype(np.float32); green = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
    fringe = ndi.binary_dilation(bgm, iterations=3) & (green > -4)                  # edge pixels mixed with the green screen
    sel = {'ink': pud & ~fringe & ndi.binary_erosion(fg, iterations=1), 'drop': drp & ~fringe & ndi.binary_erosion(fg, iterations=1)}
    src = {n: bleed_reg(rgb, sel[n], reg) for n in sel}
    for n in sel: print('  source %-5s %6d px' % (n, int(sel[n].sum())))
    for n in names:
        g = Gd[n]; u, v, _ = proj(g['v']); g['col'] = sample(src['drop' if n == 'drops' else 'ink'], u, v).astype(np.uint8)
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + kk: g[kk] for n, g in Gd.items() for kk in ('v', 'n', 'col')})
    x0, y0, x1, y1 = reg; cv2.imwrite(ME + 'dbg/sources.png', cv2.cvtColor(np.hstack([src[n][y0:y1, x0:x1] for n in ('ink', 'drop')]), cv2.COLOR_RGB2BGR))
    # debug: the painted dense model splatted at the drawing's camera, from the back (yaw 180) and from above, beside the drawing
    P_ = np.concatenate([g['v'] for g in Gd.values()]); C_ = np.concatenate([g['col'] for g in Gd.values()]); out = []
    for th, ph in ((cam['th'], cam['ph']), (np.pi, cam['ph']), (0., np.radians(80))):
        c2 = dict(cam, th=float(th), ph=float(ph)); c2['u0'], c2['v0'] = (x0 + x1) / 2, (y0 + y1) / 2 + 10
        pj = V.make_proj(c2); can = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); can[:] = (227, 184, 140)
        u, v, dep = pj(P_); o = np.argsort(dep); ui = (u[o] - x0).astype(int); vi = (v[o] - y0).astype(int)
        ok = (ui >= 0) & (ui < can.shape[1]) & (vi >= 0) & (vi < can.shape[0]); can[vi[ok], ui[ok]] = C_[o][ok]; out.append(can)
    out.append(rgb[y0:y1, x0:x1])
    cv2.imwrite(ME + 'dbg/dense_views.png', cv2.cvtColor(np.hstack(out), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
