# Bake the painted drawbridge sculpt onto its game shapes (the exact faceted low shapes from sculpt.py) with ONE 512 x 512 tile
# (nearest filtering in the game). Each texel takes the colour of the nearest dense vertex facing the same way.
# Game pieces: 'base' (towers, steps, plates, rings, rods, banners, plants; still - banner tails and leaf tips carry a wind-sway
# weight), 'deck' (stored lowered; the code turns it on a pivot at the hinge) and 'link' (ONE chain link at 0, long axis y; the code
# places copies of it along both chains).
# Writes out/game.npz, out/tile.png (alpha 255 everywhere: nothing glows), out/bake.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 512
DENS = {'base': 1.0, 'deck': 1.0, 'link': 4.0}       # the link is tiny but copied ~28 times: give it more texels
NAMES = ['base', 'deck', 'link']
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    low0 = {n: (L[n + '_v'].astype(np.float32), L[n + '_f'].astype(np.int64)) for n in NAMES}; sw0 = L['base_sw']
    # atlas entries: each piece split by how much the drawings see its faces; faces no drawing sees (tower backs and right sides,
    # the deck's hinge end) and the many small leaf faces get fewer texels, so the drawn fronts get more
    G_ = {n: L[n + '_g'] for n in NAMES}; ENT = []
    for n in NAMES:
        v, f = low0[n]; fn = fnormals(v.astype(np.float64), f)
        if n == 'base':
            leaf = np.isin(G_[n], [11, 12]); back = (fn[:, 2] < -.5) | ((fn[:, 0] > .5) & (G_[n] == 0)); back &= ~leaf
            for m, dn in ((~leaf & ~back, 1.0), (back, .45), (leaf, .6)): ENT.append((n, np.nonzero(m)[0], dn))
        elif n == 'deck':
            back = fn[:, 2] < -.5
            for m, dn in ((~back, 1.0), (back, .45)): ENT.append((n, np.nonzero(m)[0], dn))
        else: ENT.append((n, np.arange(len(f)), DENS[n]))
    low = {}
    for k, (n, fi, dn) in enumerate(ENT):
        v, f = low0[n]; used, inv = np.unique(f[fi], return_inverse=True); low[k] = (v[used], inv.reshape(-1, 3).astype(np.uint32), used, n, dn)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    area = sum(float(np.linalg.norm(np.cross(*(lambda v, f: (v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))(low[n][0] * low[n][4], low[n][1].astype(np.int64))), axis=1).sum() / 2) for n in low)
    tpu = np.sqrt(RES * RES * .75 / area)
    for _ in range(30):
        po = xatlas.PackOptions(); po.resolution = RES; po.texels_per_unit = float(tpu); po.padding = 2; po.bilinear = False; po.bruteForce = True
        atlas = xatlas.Atlas()
        for n in low: atlas.add_mesh(low[n][0] * low[n][4], low[n][1])
        atlas.generate(co, po)
        if atlas.atlas_count == 1 and atlas.width <= RES and atlas.height <= RES: break
        tpu *= .97
    print('texels per metre', round(float(tpu), 1), 'atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); parts = {}
    for i in low:
        v2, f2, used, n, _ = low[i]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = Dp[n + '_v']; dn = Dp[n + '_n']; dc = Dp[n + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
        px = UV * np.array([AW, AH], np.float32); pts = []; tix = []; tex = []
        for ti, (a, b, c) in enumerate(F):
            A, B, C = px[a], px[b], px[c]
            x0 = max(int(np.floor(min(A[0], B[0], C[0]) - 1)), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]) + 1)), AW - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]) - 1)), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]) + 1)), AH - 1)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            l0 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            e = -.6 / max(1., np.sqrt(abs(den))); m = (l0 >= e) & (l1 >= e) & (l2 >= e)
            if not m.any(): continue
            w = np.clip(np.stack([l0[m], l1[m], l2[m]], 1), 0, 1); w /= w.sum(1, keepdims=True)
            pts.append(w @ np.stack([Pp[a], Pp[b], Pp[c]])); tix.append(np.full(m.sum(), ti)); tex.append(np.stack([ys[m], xs[m]], 1).astype(int))
        pts = np.concatenate(pts).astype(np.float32); tix = np.concatenate(tix); tex = np.concatenate(tex)
        dist, ix = tree.query(pts, k=8)
        sc = dist - .03 * np.abs(np.einsum('kij,kj->ki', dn[ix], fn[tix])) if n == 'link' else dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix])
        best = ix[np.arange(len(ix)), np.argmin(sc, 1)]
        img[tex[:, 0], tex[:, 1]] = dc[best].astype(np.float32); filled[tex[:, 0], tex[:, 1]] = True
        parts[i] = (Pp, UV, F, used[vm])
    for _ in range(8):   # gutter fill: dilate the islands so nearest filtering never shows seams
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    tile = np.zeros((RES, RES, 4), np.uint8); tile[..., 3] = 255; tile[:AH, :AW, :3] = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(ME + 'out/tile.png', cv2.cvtColor(tile, cv2.COLOR_RGBA2BGRA))
    out = {'names': np.array(NAMES)}; gt = {}
    for n in NAMES:
        ks = [i for i in low if low[i][3] == n]; o = np.cumsum([0] + [len(parts[i][0]) for i in ks])
        Pp = np.concatenate([parts[i][0] for i in ks]); UV = np.concatenate([parts[i][1] for i in ks]); F = np.concatenate([parts[i][2] + o[j] for j, i in enumerate(ks)]); vm = np.concatenate([parts[i][3] for i in ks]); uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)
        assert len(Pp) < 65536
        out['pos_' + n] = Pp.astype(np.float32); out['uv_' + n] = uvt; out['idx_' + n] = F.astype(np.int32); gt[n] = int(len(F))
        if n == 'base': out['sw_base'] = np.round(np.clip(sw0[vm], 0, 1) * 255).astype(np.uint8)
    np.savez(ME + 'out/game.npz', **out)
    total = gt['base'] + gt['deck'] + gt['link'] * 2 * rig['nlinks']
    json.dump({'game_tris': total, 'dense_tris': rig['dense_tris'], 'pieces': gt, 'links': 2 * rig['nlinks'], 'atlas': [AW, AH], 'tpu': float(tpu)}, open(ME + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| links', 2 * rig['nlinks'], '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
