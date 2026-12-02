# Cut the painted Fennimore sculpt down to the game model and bake its colour into ONE 512 x 512 tile (nearest filtering in the game).
# Organic pieces are decimated; the hat, rod, line, bobber, hook, basket, strap, buckle and buttons use their exact faceted low meshes.
# Writes out/game.npz (names, pos_/uv_/idx_ per game piece, in place in the model frame), out/tile.png (RGBA, alpha 255 = no glow),
# out/bake.json (triangles per piece).
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V
D = V.D; RES = 512
TARGET = {'head': int(os.environ.get('FN_HEAD', 400)), 'torso': 310, 'armL': 100, 'armR': 100, 'legL': 115, 'legR': 115}
DENS = {'head': 1.7, 'torso': 1.05, 'hat': 1.15, 'band': .9, 'bag': 1.25, 'bobber': 1.6, 'rod': 1.3, 'wraps': 1.0, 'legL': .8, 'legR': .8, 'armL': .9, 'armR': .9,
        'strap': 1.1, 'buckle': 1.2, 'buttons': 1.2, 'bagstud': 1.2, 'hook': 1.2}
GAME = {'body': ['torso', 'strap', 'buckle', 'buttons'], 'head': ['head'], 'hat': ['hat', 'band'], 'arml': ['armL'], 'armr': ['armR'],
        'legl': ['legL'], 'legr': ['legR'], 'bag': ['bag', 'bagstud'], 'rod': ['rod', 'wraps', 'rodcap'], 'line': ['line'], 'bob': ['bobber', 'hook']}
def facets(P, F):
    """group triangles into flat facets: neighbours (sharing an edge, by position) whose normals agree"""
    _, vid = np.unique(np.round(P, 5), axis=0, return_inverse=True); vid = vid.ravel(); fn = fnormals(P, F); par = np.arange(len(F))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    edges = {}
    for ti, (a, b_, c) in enumerate(vid[F]):
        for e in ((a, b_), (b_, c), (c, a)):
            k = (min(e), max(e))
            if k in edges:
                tj = edges[k]
                if fn[ti] @ fn[tj] > .999: par[root(ti)] = root(tj)
            else: edges[k] = ti
    return np.array([root(i) for i in range(len(F))])
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(D + 'out/dense_painted.npz'); L = np.load(D + 'out/low_exact.npz'); rig = json.load(open(D + 'out/rig.json'))
    names = list(rig['pieces']); low = {}; atlas = xatlas.Atlas(); dense_tot = 0
    for n in names:
        dense_tot += len(Dp[n + '_f'])
        if rig['pieces'][n]['kind'] == 'field':
            v = Dp[n + '_v']; f = Dp[n + '_f']
            tg = TARGET[n]
            for seed in range(6):      # the simplifier sometimes stalls above the target: retry with another jitter / a lower target
                vj = v + np.random.default_rng(5 + seed).normal(0, 5e-4, v.shape).astype(np.float32)
                v2, f2 = fast_simplification.simplify(vj, f, target_count=tg, agg=7)
                if len(f2) <= TARGET[n] * 1.08: break
                tg = int(tg * .9)
            m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
            v2 = np.asarray(m.vertices, np.float32); f2 = np.asarray(m.faces, np.uint32)
        else:
            v2 = L[n + '_v'].astype(np.float32); f2 = L[n + '_f'].astype(np.uint32)
        low[n] = (v2, f2)
    co = xatlas.ChartOptions(); co.max_iterations = 2
    area = sum(float(np.linalg.norm(np.cross(*(lambda v, f: (v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))(low[n][0] * DENS.get(n, 1.0), low[n][1].astype(np.int64))), axis=1).sum() / 2) for n in names)
    tpu = np.sqrt(RES * RES * .72 / area)
    for _ in range(12):      # largest texel density whose packing still fits one RES x RES tile
        po = xatlas.PackOptions(); po.resolution = RES; po.texels_per_unit = float(tpu); po.padding = 3; po.bilinear = False; po.bruteForce = True
        atlas = xatlas.Atlas()
        for n in names: atlas.add_mesh(low[n][0] * DENS.get(n, 1.0), low[n][1])
        atlas.generate(co, po)
        if atlas.atlas_count == 1 and atlas.width <= RES and atlas.height <= RES: break
        tpu *= .96
    print('texels per unit', round(float(tpu), 1)); print('atlas', atlas.width, atlas.height, 'charts', atlas.chart_count, 'atlases', atlas.atlas_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    AW, AH = atlas.width, atlas.height; assert atlas.atlas_count == 1
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); per = {}; parts = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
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
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n in ('buckle', 'buttons', 'bagstud', 'rodcap', 'wraps', 'line', 'hook', 'strap', 'rod', 'hat', 'band'):
            # small solids and the faceted hat: each flat facet (coplanar neighbouring triangles) one tone, the median painted onto it,
            # with a little of the grain
            grp = facets(Pp, F); g = .0 if n in ('rod', 'wraps', 'buckle', 'rodcap') else .25 if n in ('hat', 'band') else .3
            tg = grp[tix]
            for gi in np.unique(tg):
                sel = tg == gi; c = col[sel]; col[sel] = np.median(c, 0) + g * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        parts[n] = (Pp, UV, F); per[n] = len(F)
    for _ in range(6):   # gutter fill (dilate the islands so nearest filtering never shows seams)
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    tile = np.zeros((RES, RES, 4), np.uint8); tile[..., 3] = 255; tile[:AH, :AW, :3] = img8
    cv2.imwrite(D + 'out/tile.png', cv2.cvtColor(tile, cv2.COLOR_RGBA2BGRA))
    out = {'names': np.array(list(GAME))}; gt = {}
    for g, mem in GAME.items():
        Ps, UVs, Fs = [], [], []; base = 0
        for n in mem:
            Pp, UV, F = parts[n]; Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps).astype(np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs).astype(np.int32)
        uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)     # v up, image row 0 = v 1
        assert len(Pp) < 65536
        out['pos_' + g] = Pp; out['uv_' + g] = uvt; out['idx_' + g] = F; gt[g] = int(len(F))
    np.savez(D + 'out/game.npz', **out)
    total = sum(gt.values())
    json.dump({'game_tris': total, 'dense_tris': dense_tot, 'pieces': gt, 'per_part': per, 'atlas': [AW, AH]}, open(D + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
