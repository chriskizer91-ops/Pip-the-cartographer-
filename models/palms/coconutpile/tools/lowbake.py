# Bake the painted coconut pile sculpt onto its game shapes (the exact faceted low coconuts from sculpt.py; copied from coconutpalm)
# with ONE 128 x 128 tile (nearest filtering in the game). Each texel takes the colour of the nearest dense vertex facing the same way.
# Game piece: 'pile' (the three coconuts, still). Writes out/game.npz, out/tile.png (alpha 255 everywhere: nothing glows), out/bake.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 128
# each coconut is baked as two charts groups: its upper half (top cap + upper band, where the drawn eyes and the lit side are) gets more
# texels than its lower half (in shadow, partly hidden on the ground), so the three eyes stay readable on a 128 tile
DENS = {n + h: d for n in ('nut0', 'nut1', 'nut2') for h, d in (('u', 1.45), ('l', .7))}
UPPER = np.r_[0, 1, 2, [3 + 4 * k for k in range(5)], [4 + 4 * k for k in range(5)]]      # face indices of the upper half (shapes.py order)
GAME = {'pile': [n + h for n in ('nut0', 'nut1', 'nut2') for h in 'ul']}
SHARE = {}
FLAT = ()
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    allnames = [n for g in GAME.values() for n in g]; names = [n for n in allnames if n not in SHARE]; low = {}
    for n in names:
        f = L[n[:-1] + '_f']; up = np.zeros(len(f), bool); up[UPPER] = True; f = f[up] if n[-1] == 'u' else f[~up]
        used = np.unique(f); remap = np.full(len(L[n[:-1] + '_v']), -1); remap[used] = np.arange(len(used))
        low[n] = (L[n[:-1] + '_v'][used].astype(np.float32), remap[f].astype(np.uint32))
    co = xatlas.ChartOptions(); co.max_iterations = 2
    area = sum(float(np.linalg.norm(np.cross(*(lambda v, f: (v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))(low[n][0] * DENS[n], low[n][1].astype(np.int64))), axis=1).sum() / 2) for n in names)
    tpu = np.sqrt(RES * RES * .75 / area)
    for _ in range(30):      # the largest texel density whose packing still fits one tile
        po = xatlas.PackOptions(); po.resolution = RES; po.texels_per_unit = float(tpu); po.padding = 2; po.bilinear = False; po.bruteForce = True
        atlas = xatlas.Atlas()
        for n in names: atlas.add_mesh(low[n][0] * DENS[n], low[n][1])
        atlas.generate(co, po)
        if atlas.atlas_count == 1 and atlas.width <= RES and atlas.height <= RES: break
        tpu *= .97
    print('texels per metre', round(float(tpu), 1), 'atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), flush=True)
    AW, AH = atlas.width, atlas.height
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); parts = {}; vmap = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = Dp[n[:-1] + '_v']; dn = Dp[n[:-1] + '_n']; dc = Dp[n[:-1] + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        dots = np.einsum('kij,kj->ki', dn[ix], fn[tix]); 
        score = dist - .03 * dots; best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n in FLAT:
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        parts[n] = (Pp, UV, F); vmap[n] = vm
    for _ in range(8):   # gutter fill: dilate the islands so nearest filtering never shows seams
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    tile = np.zeros((RES, RES, 4), np.uint8); tile[..., 3] = 255; tile[:AH, :AW, :3] = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(ME + 'out/tile.png', cv2.cvtColor(tile, cv2.COLOR_RGBA2BGRA))
    for n, sname in SHARE.items():     # turned copies: the same vertices (xatlas split order) turned 180 deg, same UVs
        Pp, UV, F = parts[sname]; vm = vmap[sname]; Lv = L[n + '_v'].astype(np.float32); parts[n] = (Lv[vm], UV, F)
    T = {n: L[n + '_t'] for n in allnames if (n + '_t') in L.files}
    out = {'names': np.array(list(GAME))}; gt = {}
    for g, mem in GAME.items():
        Ps, UVs, Fs, SW = [], [], [], []; base = 0
        for n in mem:
            Pp, UV, F = parts[n]; Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps).astype(np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs).astype(np.int32)
        uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)     # v up, image row 0 = v 1
        assert len(Pp) < 65536
        out['pos_' + g] = Pp; out['uv_' + g] = uvt; out['idx_' + g] = F; gt[g] = int(len(F))
    np.savez(ME + 'out/game.npz', **out)
    total = sum(gt.values()); 
    json.dump({'game_tris': total, 'dense_tris': rig['dense_tris'], 'pieces': gt, 'per_part': {b: int(len(parts[b + 'u'][2]) + len(parts[b + 'l'][2])) for b in ('nut0', 'nut1', 'nut2')}, 'atlas': [AW, AH]}, open(ME + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
