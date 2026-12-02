# Cut the painted Shellback sculpt down to the game model and bake its colour into ONE 512 x 512 tile (nearest filtering in the game).
# Organic pieces (shell, body, head, flippers, tail) are decimated; the deck, rail, mast, lantern, pennant, crate, blanket roll,
# straps and buckles use their exact faceted low meshes. The lantern glass texels get the glow mask (alpha 55); the pennant gets
# per-vertex sway weights (0 at the mast, 255 at its tip).
# Writes out/game.npz (names, pos_/uv_/idx_ per game piece, in place in the model frame), out/tile.png (RGBA, alpha 255 = no glow),
# out/bake.json (triangles per piece).
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
import fast_simplification, xatlas, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shape as S, sculpt as SC
ORG = S.organic(S.params())
D = V.D; RES = 512
TARGET = {'shell': int(os.environ.get('SB_SHELL', 420)), 'body': 150, 'head': int(os.environ.get('SB_HEAD', 540)), 'tail': 18, 'fflL': 76, 'fflR': 76, 'rflL': 60, 'rflR': 60}
DENS = {'head': 1.6, 'body': .6, 'shell': 1.0, 'deck': .95, 'buckles': 1.4, 'glass': 2.6, 'lamp': 2.2, 'pennant': 1.6, 'blanket': 1.5, 'crate': 1.3, 'straps': .9, 'rail': .8, 'tail': .7}
RIG = json.load(open(D + 'out/rig.json')); GAME = {}
for _n, _p in RIG['pieces'].items(): GAME.setdefault(_p['group'], []).append(_n)
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(D + 'out/dense_painted.npz'); L = np.load(D + 'out/low_exact.npz'); rig = json.load(open(D + 'out/rig.json'))
    names = list(rig['pieces']); low = {}; atlas = xatlas.Atlas(); dense_tot = 0
    for n in names:
        dense_tot += len(Dp[n + '_f'])
        if rig['pieces'][n]['kind'] == 'field':
            # re-mesh the same fitted field at a coarse voxel first (the 7.5 mm sculpt's flat underside and rim crease stall the
            # simplifier at ~3,000 triangles), then cut down to the target
            fn, lo, hi = ORG[n]; v, f = SC.mesh_field(fn, lo, hi, .02 if n == 'head' else .028, sigma=.6)
            v2, f2 = fast_simplification.simplify(v, f, target_count=TARGET[n], agg=7)
            m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
            v2 = np.asarray(m.vertices, np.float32); f2 = np.asarray(m.faces, np.uint32)
        else:
            v2 = L[n + '_v'].astype(np.float32); f2 = L[n + '_f'].astype(np.uint32)
        low[n] = (v2, f2)
    # texel budget: drop faces that can never be seen (buried in the shell / body, the crate's bottom on the deck) and give the faces
    # that point down (shell and deck undersides, belly, flipper undersides: hidden while it swims) their own low-density charts
    q = S.params(); fsh = S.shell(q); fbd = S.body(q); src = {n: n for n in names}
    for n in list(names):
        v2, f2 = low[n]; cen = v2[f2].mean(1); fnn = fnormals(v2, f2.astype(np.int64)); keep = np.ones(len(f2), bool)
        if n in ('body', 'head', 'tail', 'fflL', 'fflR', 'rflL', 'rflR'): keep &= fsh(cen) < .015
        if n in ('head', 'tail', 'fflL', 'fflR', 'rflL', 'rflR'): keep &= fbd(cen) < .015
        if n == 'crate': keep &= fnn[:, 1] > -.9
        under = keep & (fnn[:, 1] < -.35) if n in ('shell', 'body', 'deck', 'fflL', 'fflR', 'rflL', 'rflR', 'tail', 'head') else np.zeros(len(f2), bool)
        def sub(m):
            ff = f2[m]; used = np.unique(ff); rm = -np.ones(len(v2), np.int64); rm[used] = np.arange(len(used)); return v2[used], rm[ff].astype(np.uint32)
        low[n] = sub(keep & ~under)
        if under.any():
            low[n + '_u'] = sub(under); src[n + '_u'] = n; names.append(n + '_u'); DENS[n + '_u'] = .3
            GAME[RIG['pieces'][n]['group']].append(n + '_u')
        print('%-8s kept %d of %d faces (%d facing down)' % (n, int(keep.sum()), len(f2), int(under.sum())))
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
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); glow = np.zeros((AH, AW), np.float32); per = {}; parts = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        s_ = src[n]; dv = Dp[s_ + '_v']; dn = Dp[s_ + '_n']; dc = Dp[s_ + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        if n in ('buckles',):
            # tiny solids: each facet one flat tone (the median painted onto it) with a little of the grain
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        if n == 'glass':     # the lit panes glow (bright warm texels full, the dark frame bars not)
            hh = cv2.cvtColor(np.clip(col, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(np.float32)
            warm = (hh[:, 0] * 360 / 256 > 20) & (hh[:, 0] * 360 / 256 < 62) & (hh[:, 1] > 100)
            glow[tex[:, 0], tex[:, 1]] = np.clip((hh[:, 2] - 150) / 70, 0, 1) * warm
        parts[n] = (Pp, UV, F); per[n] = len(F)
    for _ in range(6):   # gutter fill (dilate the islands so nearest filtering never shows seams)
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    tile = np.zeros((RES, RES, 4), np.uint8); tile[..., 3] = 255; tile[:AH, :AW, :3] = img8
    gl = cv2.dilate(glow, np.ones((3, 3), np.uint8)); tile[:AH, :AW, 3] = np.round(255 - 200 * gl).astype(np.uint8)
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
        if g == 'pennant':
            z0 = Pp[:, 2].max(); z1 = Pp[:, 2].min(); out['sw_' + g] = np.round(255 * np.clip((z0 - Pp[:, 2]) / max(z0 - z1, 1e-6), 0, 1) ** 1.3).astype(np.uint8)
    np.savez(D + 'out/game.npz', **out)
    total = sum(gt.values())
    json.dump({'game_tris': total, 'dense_tris': dense_tot, 'pieces': gt, 'per_part': per, 'atlas': [AW, AH]}, open(D + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
