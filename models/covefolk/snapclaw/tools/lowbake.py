# Bake the painted dense snapclaw onto its game pieces (the exact faceted low solids the dense sculpt was split from):
# one xatlas layout for all pieces in a 512 x 512 tile, every texel takes the colour of the nearest dense vertex on the same facet.
# Leg beams: the drawing shows each leg facet as one flat red-brown with grain, and our legs never sit exactly where the drawn ones do,
# so each leg facet keeps the median of what was painted on it plus 40 % of the painted grain (same as the thornbug's legs).
# Output: out/game.npz (names, pos_/uv_/idx_ per piece, model frame, metres), out/tile.png (RGBA, alpha 255 = no glow)
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 512
import shapes as SH
RQ = json.load(open(ME + 'out/rig.json'))['q']
def seam_colour():
    """median colour of the dark joint lines on the drawn legs (back view, the leg band under the block)"""
    rgb, fg, bg = V.sheet(); H, S_, Vv = V.hsv(rgb); m = fg & (H < 25) & (S_ > .6) & (Vv > .18) & (Vv < .42); m[:300] = False; m[372:] = False; m[:, :1740] = False
    return np.median(rgb[m].astype(np.float32), 0)
SEAM = seam_colour()
DENS = {'eyeL': 2.4, 'eyeR': 2.4, 'gap': 1.4, 'body': .75, 'pinchL': 1.3, 'pinchR': 1.3}
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def main():
    t = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low.npz')
    names = [k[:-2] for k in L.files if k.endswith('_v')]; atlas = xatlas.Atlas(); order = []; low = {}
    for n in names:
        v = L[n + '_v'].astype(np.float32); f = L[n + '_f'].astype(np.uint32)
        if n == 'shell':        # the block's underside is only seen edge-on (or not at all when it rests): few texels
            down = fnormals(v, f)[:, 1] < -.85
            for nm2, sel, dn in (('shell', ~down, 1.0), ('shellbot', down, .2)):
                ff = f[sel]; used = np.unique(ff); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used))
                low[nm2] = (v[used], rm[ff].astype(np.uint32)); atlas.add_mesh(v[used] * dn, low[nm2][1]); order.append(nm2)
            continue
        low[n] = (v, f); atlas.add_mesh(v * DENS.get(n, 1.0), f); order.append(n)
    co = xatlas.ChartOptions(); co.max_iterations = 4
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = True
    atlas.generate(co, po); AW, AH = atlas.width, atlas.height
    tpu = None
    while max(AW, AH) > RES:          # shrink the texel density until everything fits the 512 tile
        if tpu is None:
            pts_ = [atlas[i][2] for i in range(len(order))]; tpu = RES / max(AW, AH)
            # texels per unit of the first pack: measure from the first piece (uv in 0..1 of AW x AH)
            v0, f0 = low[order[0]]; vm0, ind0, uv0 = atlas[0]; P0 = v0[vm0] * (1.0); e3 = np.linalg.norm(P0[ind0[:, 1]] - P0[ind0[:, 0]], axis=1)
            e2 = np.linalg.norm((uv0[ind0[:, 1]] - uv0[ind0[:, 0]]) * np.array([AW, AH]), axis=1); base = float(np.median(e2 / np.maximum(e3, 1e-9)))
            tpu = base * RES / max(AW, AH) * .985
        else: tpu *= .985
        po.texels_per_unit = tpu; po.resolution = 0; atlas.generate(co, po); AW, AH = atlas.width, atlas.height
    print('atlas', AW, AH, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    img = np.zeros((AH, AW, 3), np.float32); filled = np.zeros((AH, AW), bool); out = {}; total = 0; per = {}
    for i, n0 in enumerate(order):
        n = 'shell' if n0 == 'shellbot' else n0; v2, f2 = low[n0]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        dv = D[n + '_v']; dn = D[n + '_n']; dc = D[n + '_col']; tree = cKDTree(dv); fn = fnormals(Pp, F)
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
        dist, ix = tree.query(pts, k=6)
        score = dist - .03 * np.einsum('kij,kj->ki', dn[ix], fn[tix]); best = ix[np.arange(len(ix)), np.argmin(score, 1)]
        col = dc[best].astype(np.float32)
        if n.startswith('leg'):
            for ti in range(len(F)):
                sel = tix == ti
                if sel.any(): c = col[sel]; col[sel] = np.median(c, 0) + .4 * (c - c.mean(0))
            # the dark joint lines between the drawn leg segments, placed once at each knee and ankle, in the drawn joint colour
            sx = 1 if n[3] == 'L' else -1; _, (Hh, K, A, T) = SH.leg_pts(RQ, int(n[4]), sx)
            for J0, J1 in ((K, A), (A, T)):
                ax = (J1 - J0) / np.linalg.norm(J1 - J0); d = (pts - J0) @ ax
                col[np.abs(d - .012) < .014] = SEAM
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        key = n.lower()
        if n0 == 'shellbot':      # the underside joins the block piece
            P0, U0, I0 = out['shell']; out['shell'] = (np.vstack([P0, Pp]), np.vstack([U0, UV]), np.vstack([I0, F + len(P0)]))
        else: out[key] = (Pp, UV, F)
        total += len(F); per[n0] = len(F)
    for _ in range(6):   # dilate the painted islands so nearest filtering never shows a seam
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    if (AW, AH) != (RES, RES):
        pad = np.zeros((RES, RES, 3), np.uint8); pad[:AH, :AW] = img8[:RES, :RES]; img8 = pad
        for k, (P, U, I) in out.items(): out[k] = (P, U * np.array([AW / RES, AH / RES], np.float32), I)
    rgba = np.dstack([img8, np.full(img8.shape[:2], 255, np.uint8)])
    cv2.imwrite(ME + 'out/tile.png', cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    z = {'names': np.array(list(out))}
    for k, (P, U, I) in out.items():
        z['pos_' + k] = P.astype(np.float32); z['uv_' + k] = np.stack([U[:, 0], 1 - U[:, 1]], 1).astype(np.float32); z['idx_' + k] = I.astype(np.int32)
        assert len(P) < 65536
    np.savez(ME + 'out/game.npz', **z)
    json.dump({'tris': total, 'per_piece': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', total, 'pieces', len(out), 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
