# Bake the painted well sculpt onto its game shapes (the exact faceted low shapes from sculpt.py, no cutting needed) with ONE
# 256 x 256 tile (nearest filtering in the game). Each texel takes the mean colour of the dense vertices facing the same way inside it.
# The bush leaves get one flat tone per facet (the median painted onto it, a little grain kept).
# Game pieces (stored in place, not re-centred): 'body' (stone ring, shaft + dark pit, posts, tie beams, knee braces, roof, bushes,
# the rope end hanging off the windlass - still; the leaf tips and the rope end carry a wind-sway weight), 'roller' (the rope drum and
# its axle with the thick left stub - turns about its axle; the code puts it on a pivot on the axle), 'rope' (from the drum down to the
# bail - scales in length from its top; on a pivot at its top) and 'bucket' (pail, hoops, bail - moves down and up).
# Writes out/game.npz, out/tile.png (alpha 255 everywhere: nothing glows), out/bake.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 256
DENS = {'wall': 1.0, 'shaft': .8, 'pit': .25, 'posts': 1.0, 'beams': 1.0, 'braces': 1.0, 'roof': 1.0, 'grass': .9, 'tassel': 1.3,
        'drum': 1.3, 'axle': 1.1, 'rope': 1.5, 'pail': 1.3, 'hoops': 1.4, 'bail': 1.5}
sys.path.insert(0, os.path.dirname(__file__)); import shapes as S
GAME = {'body': S.STATIC, 'roller': S.ROLLER, 'rope': S.ROPE, 'bucket': S.BUCKET}
SRC = {}
FLAT = ('grass', 'pit')
HID_DENS = .55
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    names0 = [n for g in GAME.values() for n in g]; low = {n: (L[n + '_v'].astype(np.float32), L[n + '_f'].astype(np.uint32)) for n in names0}
    # faces the drawing never saw (backs, the hidden left sides) take fewer texels, so the drawn faces get more: each part is split into
    # its drawn faces (n) and the rest (n + '_h', baked from the same painted part at HID_DENS of the density)
    Dc = np.array(V.cam_vectors(rig['cam']['th'], rig['cam']['ph'])[2], np.float32); names = []
    for n in names0:
        v, f = low[n]; seen = fnormals(v, f.astype(np.int64)) @ Dc > .12
        low[n] = (v, f[seen]); names.append(n)
        if (~seen).any() and n not in FLAT: low[n + '_h'] = (v, f[~seen]); names.append(n + '_h'); SRC[n + '_h'] = n; DENS[n + '_h'] = DENS[n] * HID_DENS
        elif (~seen).any(): low[n] = (v, f)
    for g in GAME: GAME[g] = [m for n in GAME[g] for m in (n, n + '_h') if m in low]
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
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); parts = {}
    for i, n in enumerate(names):
        v2, f2 = low[n]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        sn = SRC.get(n, n); dv = Dp[sn + '_v']; dn = Dp[sn + '_n']; dc = Dp[sn + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        # each texel: the mean colour of the dense vertices facing the same way within about half a texel (a box filter, so the
        # drawing's single pixels do not alias into speckle); the nearest one when none is that close
        dist, ix = tree.query(pts, k=24)
        agree = np.einsum('kij,kj->ki', dn[ix], fn[tix]) > .8; rad = .6 / float(tpu)
        w = (agree & (dist < rad)).astype(np.float32)
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32); ok = w.sum(1) > 0
        col[ok] = (dc[ix[ok]].astype(np.float32) * w[ok, :, None]).sum(1) / w[ok].sum(1, keepdims=True)
        if n in FLAT:
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        parts[n] = (Pp, UV, F)
    for _ in range(8):   # gutter fill: dilate the islands so nearest filtering never shows seams
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    tile = np.zeros((RES, RES, 4), np.uint8); tile[..., 3] = 255; tile[:AH, :AW, :3] = np.clip(img, 0, 255).astype(np.uint8)
    cv2.imwrite(ME + 'out/tile.png', cv2.cvtColor(tile, cv2.COLOR_RGBA2BGRA))
    out = {'names': np.array(list(GAME))}; gt = {}
    for g, mem in GAME.items():
        Ps, UVs, Fs, SW = [], [], [], []; base = 0
        for n in mem:
            Pp, UV, F = parts[n]; Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
            if n.startswith('grass'):        # sway weight: 0 at each tuft's foot, 255 at its tips (tufts told apart by their x)
                o = np.argsort(Pp[:, 0]); cut = np.nonzero(np.diff(Pp[o, 0]) > .15)[0] + 1; w = np.zeros(len(Pp))
                for grp in np.split(o, cut): y = Pp[grp, 1]; w[grp] = np.clip((y - y.min()) / max(1e-3, np.ptp(y)), 0, 1) * 255
                SW.append(w)
            elif n.startswith('tassel'):     # the hanging rope end: still at its top, swinging most at its tip
                y = Pp[:, 1]; SW.append(np.clip((y.max() - y) / max(1e-3, np.ptp(y)), 0, 1) * 200)
            else: SW.append(np.zeros(len(Pp)))
        Pp = np.concatenate(Ps).astype(np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs).astype(np.int32)
        uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)     # v up, image row 0 = v 1
        assert len(Pp) < 65536
        out['pos_' + g] = Pp; out['uv_' + g] = uvt; out['idx_' + g] = F; gt[g] = int(len(F))
        if g == 'body': out['sw_' + g] = np.round(np.concatenate(SW)).astype(np.uint8)
    np.savez(ME + 'out/game.npz', **out)
    total = sum(gt.values()); 
    json.dump({'game_tris': total, 'dense_tris': rig['dense_tris'], 'pieces': gt, 'per_part': {n: int(len(parts[n][2]) + (len(parts[n + '_h'][2]) if n + '_h' in parts else 0)) for n in names0}, 'atlas': [AW, AH]}, open(ME + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
