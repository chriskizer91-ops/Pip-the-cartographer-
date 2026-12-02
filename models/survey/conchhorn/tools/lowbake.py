# Bake the painted conch sculpt onto its game shapes (the exact faceted low shapes from sculpt.py) with ONE 256 x 256 tile (nearest
# filtering in the game). Each texel takes the colour of the nearest dense vertex facing the same way (adapted from models/survey/spyglass).
# Game pieces (shapes.GAME): horn (mouthpiece, shell, bell lip and inside, spire, brass beads) and rope (the teal loop, swings on a
# pivot), both stored in place in the mouthpiece frame.
# Writes out/game.npz, out/tile.png (alpha 255 everywhere: nothing glows), out/bake.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; RES = 256
DENS = {'brass': 1.4, 'hole': .5, 'shell': 1.0, 'lip': 1.0, 'inside': .8, 'spire': 1.2, 'beads': 1.6, 'rope': 1.3}
GAME = S.GAME
FLAT = ()
# The bell's inside (lead's fix round): the art's clean gradient, deep pink-red at the throat (three-quarter view, measured round the
# dark centre) to light pink at the lip, with a soft per-facet shade. Everything else keeps the colours projected from the art.

INSIDE = [(0, (118, 32, 28)), (.3, (196, 70, 60)), (.65, (236, 116, 96)), (1, (247, 152, 130))]
LIGHT = np.array([.35, .75, .55]); LIGHT /= np.linalg.norm(LIGHT)
CLEAN = ()
def shade(fn): return .84 + .2 * np.clip(fn @ LIGHT, -.2, 1)
def inside_col(p):
    a = S.BELL_A; c0 = np.array([0, 5, 128.]) * S.K; c1 = S.BELL_C * S.K - a * 3 * S.K     # throat cap -> lip ring centre
    t = np.clip(((p - c0) @ (c1 - c0)) / ((c1 - c0) @ (c1 - c0)), 0, 1); xs = [k for k, _ in INSIDE]
    return np.stack([np.interp(t, xs, [c[i] for _, c in INSIDE]) for i in range(3)], 1)
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); Dp = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low_exact.npz'); rig = json.load(open(ME + 'out/rig.json'))
    names = [n for g in GAME.values() for n in g]; low = {n: (L[n + '_v'].astype(np.float32), L[n + '_f'].astype(np.uint32)) for n in names}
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
        if n in FLAT:
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .3 * (c - c.mean(0))
        if False: pass
        elif n == 'inside':
            col = inside_col(pts) * shade(fn[tix])[:, None] ** .5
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
        Ps, UVs, Fs = [], [], []; base = 0
        for n in mem:
            Pp, UV, F = parts[n]; Ps.append(Pp); UVs.append(UV); Fs.append(F + base); base += len(Pp)
        Pp = np.concatenate(Ps).astype(np.float32); UV = np.concatenate(UVs); F = np.concatenate(Fs).astype(np.int32)
        uvt = np.stack([UV[:, 0] * AW / RES, 1 - UV[:, 1] * AH / RES], 1).astype(np.float32)     # v up, image row 0 = v 1
        assert len(Pp) < 65536
        out['pos_' + g] = Pp; out['uv_' + g] = uvt; out['idx_' + g] = F; gt[g] = int(len(F))
    np.savez(ME + 'out/game.npz', **out)
    total = sum(gt.values()); dense = sum(len(Dp[n + '_v']) for n in names)
    json.dump({'game_tris': total, 'dense_tris': rig['dense_tris'], 'pieces': gt, 'per_part': {n: int(len(parts[n][2])) for n in names}, 'atlas': [AW, AH]}, open(ME + 'out/bake.json', 'w'), indent=1)
    print('game triangles', total, gt, '| atlas', AW, AH, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1))
if __name__ == '__main__': main()
