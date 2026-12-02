# Bake the painted weeping willow sculpt onto its game shapes (the exact faceted low shapes from sculpt.py, no cutting needed) with ONE
# 256 x 256 tile (nearest filtering in the game). Each texel takes the colour of the nearest dense vertex facing the same way
# (fronds are two-sided: either facing counts). The two back fronds f8 / f9 are turned copies of f5 / f6 and reuse their texture
# islands (same vertex order), so the tile spends nothing on them.
# Game pieces: 'palm' (trunk + nine fronds; each frond vertex carries a wind-sway weight sw = 0 at the crown .. 255 at the tip,
# the trunk 0) and 'nuts' (the three coconuts, stored in place; the code puts them on a pivot at the crown).
# Writes out/game.npz, out/tile.png (alpha 255 everywhere: nothing glows), out/bake.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 256
import shapes as S
CROWNS = ['cA', 'cB', 'cC', 'cD', 'cE']; INNERS = list(S.INNER); LIMBS = ['l1', 'l2', 'l3', 'l4', 'l5']
DENS = {'trunk': 1.0, **{n: 1.0 for n in CROWNS}, 'cB': .75, **{n: .4 for n in INNERS}, **{n: .4 for n in LIMBS},
        'bushL': 1.4, 'bushR': 1.4, 'flowL': 2.6, 'flowR': 2.6, 'rockL': 1.1, 'rockR': .9}
GAME = {'tree': ['trunk'] + LIMBS + CROWNS + INNERS, 'foot': ['bushL', 'bushR', 'flowL', 'flowR', 'rockL', 'rockR']}
SHARE = {}
FLAT = ()
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    allnames = [n for g in GAME.values() for n in g]; names = [n for n in allnames if n not in SHARE]; low = {n: (L[n + '_v'].astype(np.float32), L[n + '_f'].astype(np.uint32)) for n in names}
    fit = json.load(open(ME + 'out/fit.json')); MIR = {}
    for n in CROWNS:     # crown strips facing away from the drawing reuse the texture of their mirror partner facing it
        M = int(fit['clumps'][n]['M']); part, mv = S.mirror_pairs(M); tc = 2 * np.pi * np.arange(M) / M + np.pi / M
        own_col = (np.cos(tc) > 1e-6) | (part == np.arange(M)); v, f = low[n]
        own = np.repeat(own_col, 8); MIR[n] = dict(full=(v, f.astype(np.int64)), own=own, part=part, mv=mv)
        low[n] = (v, f[own])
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
        dots = np.einsum('kij,kj->ki', dn[ix], fn[tix]); dots = np.abs(dots) if S.TWO(n) else dots
        score = dist - .03 * dots; best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n in FLAT:
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        if n in MIR:      # add the back strips: new corners at their own positions, UVs from the partner's matching corners
            m_ = MIR[n]; v, f = m_['full']; oi = np.nonzero(m_['own'])[0]; where = {fi: j for j, fi in enumerate(oi)}; M = len(m_['part'])
            P2, U2, F2, VM2 = [Pp], [UV], [F], [vm]; base = len(Pp)
            ofc = low[n][1].astype(np.int64)
            for fi in np.nonzero(~m_['own'])[0]:
                k, j = divmod(fi, 8); pf = where[m_['part'][k] * 8 + j]
                for c_ in (2, 1, 0):      # the partner's triangle with each corner swapped for its mirror (same diagonal), winding reversed
                    a = int(m_['mv'][ofc[pf][c_]]); P2.append(v[a][None]); U2.append(UV[F[pf, c_]][None]); VM2.append(np.array([a]))
                F2.append(np.arange(3)[None] + base); base += 3
            Pp = np.concatenate(P2); UV = np.concatenate(U2); F = np.concatenate(F2); vm = np.concatenate(VM2)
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
            SW.append(255 * T[n][vmap[SHARE.get(n, n)]] if n in T else np.zeros(len(Pp)))
        Pp = np.concatenate(Ps).astype(np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs).astype(np.int32)
        uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)     # v up, image row 0 = v 1
        assert len(Pp) < 65536
        out['pos_' + g] = Pp; out['uv_' + g] = uvt; out['idx_' + g] = F; gt[g] = int(len(F))
        if g == 'tree': out['sw_' + g] = np.round(np.concatenate(SW)).astype(np.uint8)
    np.savez(ME + 'out/game.npz', **out)
    total = sum(gt.values()); 
    json.dump({'game_tris': total, 'dense_tris': rig['dense_tris'], 'pieces': gt, 'per_part': {n: int(len(parts[n][2])) for n in allnames}, 'atlas': [AW, AH]}, open(ME + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
