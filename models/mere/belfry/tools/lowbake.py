# Bake the painted dense belfry (both states) onto its game parts: one xatlas layout in a 1024 x 1024 tile (undersides and the sunk
# tower's faces under the water get fewer texels), every texel takes the colours of the nearest dense vertices on the same facet.
# Alpha = glow mask: the whole tower's lit round window glows (55), everything else 255. The parts are merged into the game pieces:
# whole / sunk (each state's still body), bell (the whole tower's bell, clapper and hanger: swings on its pivot), wplant / splant
# (vines, the hibiscus, grass: double-sided, with per-vertex wind-sway weights sw_<piece>).
# Output: out/game.npz, out/tile.png, out/low_stats.json
import numpy as np, cv2, sys, os, time, json
from scipy.spatial import cKDTree
import xatlas
sys.path.insert(0, os.path.dirname(__file__))
import views as V
ME = V.ME; RES = 1024
RIG = json.load(open(ME + 'out/rig.json')); META = RIG['meta']; CAMS = json.load(open(ME + 'out/cams.json'))
DENS = {'glass': 1.3, 'darkglass': 1.3, 'leaf': 1.0, 'flower': 1.6, 'gold': 1.3, 'bronze': 1.25, 'wood': 1.1, 'grass': .8}
WATER = RIG['water']
SW = dict(np.load(ME + 'out/sway.npz'))
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def seen(fn):
    s = np.zeros(len(fn))
    for k in V.ORDER: s = np.maximum(s, fn @ V.cam_vectors(CAMS[k]['th'], CAMS[k]['ph'])[2])
    return s
def main():
    t = time.time(); D = np.load(ME + 'out/dense_painted.npz'); L = np.load(ME + 'out/low.npz')
    atlas = xatlas.Atlas(); order = []; sub = {}
    for n in META:
        v = L[n + '_v'].astype(np.float32); f = L[n + '_f'].astype(np.int64); fn = fnormals(v, f); kind = META[n]['kind']
        sc = DENS.get(kind, DENS.get(META[n]['piece'], 1.0))
        # every side can be seen in the game except undersides: those get few texels
        under = fn[:, 1] < -.3
        if META[n]['state'] == 'sunk': under |= v[f].max(1)[:, 1] < WATER - .15        # below the lake: hardly seen
        groups = [(~under, sc), (under, sc * .3)]
        for gi, (sel, dn) in enumerate(groups):
            if not sel.any(): continue
            ff = f[sel]; used = np.unique(ff); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used))
            sub[(n, gi)] = (v[used], rm[ff].astype(np.uint32), np.nonzero(sel)[0], used); atlas.add_mesh(v[used] * dn, sub[(n, gi)][1]); order.append((n, gi))
    co = xatlas.ChartOptions(); co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = RES; po.padding = 2; po.bilinear = False; po.bruteForce = False
    atlas.generate(co, po); AW, AH = atlas.width, atlas.height; tpu = None
    while max(AW, AH) > RES:
        if tpu is None:
            v0, f0, _, _u = sub[order[0]]; vm0, ind0, uv0 = atlas[0]; P0 = v0[vm0]; e3 = np.linalg.norm(P0[ind0[:, 1]] - P0[ind0[:, 0]], axis=1)
            e2 = np.linalg.norm((uv0[ind0[:, 1]] - uv0[ind0[:, 0]]) * np.array([AW, AH]), axis=1); dn0 = 1.0
            base = float(np.median(e2 / np.maximum(e3, 1e-9))); tpu = base * RES / max(AW, AH) * .97
        else: tpu *= .97
        po.texels_per_unit = tpu; po.resolution = 0; atlas.generate(co, po); AW, AH = atlas.width, atlas.height
    print('atlas', AW, AH, 'charts', atlas.chart_count, 'util', np.round(atlas.utilization, 3), round(time.time() - t, 1), flush=True)
    img = np.zeros((AH, AW, 3), np.float32); alpha = np.full((AH, AW), 255, np.uint8); filled = np.zeros((AH, AW), bool)
    trees = {}; lowp = {}
    for i, (n, gi) in enumerate(order):
        v2, f2, fidx, used = sub[(n, gi)]; vm, ind, uv = atlas[i]; Pp = v2[vm]; F = ind.astype(np.int64); UV = uv.astype(np.float32)
        if n not in trees:
            dv = D[n + '_v']; trees[n] = (cKDTree(dv), D[n + '_p'], D[n + '_col'].astype(np.float32))
        tree, dpar, dcol = trees[n]; px = UV * np.array([AW, AH], np.float32); pts = []; tix = []; tex = []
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
        swv = SW[n][used[vm]] if n in SW else np.zeros(len(vm), np.float32)
        if not pts: lowp.setdefault(n, []).append((Pp, UV, F, swv)); continue
        pts = np.concatenate(pts).astype(np.float32); tix = np.concatenate(tix); tex = np.concatenate(tex)
        # the low face each texel lies on -> its index in the part's own face list (the dense vertices remember their parent face)
        # xatlas keeps the face order of the mesh we gave it, so F[ti] is face fidx[ti] of the part
        lowface = fidx[tix]
        dist, ix = tree.query(pts, k=8); same = dpar[ix] == lowface[:, None]
        wgt = np.where(same, 1 / (dist + .01), 0); none = wgt.sum(1) == 0; wgt[none, 0] = 1
        thr = -np.sort(-wgt, 1)[:, 3:4]; wgt = np.where(wgt >= thr, wgt, 0); wgt /= wgt.sum(1, keepdims=True)
        col = np.einsum('kj,kjc->kc', wgt, dcol[ix])
        img[tex[:, 0], tex[:, 1]] = col; filled[tex[:, 0], tex[:, 1]] = True
        if META[n]['kind'] == 'glass' and META[n]['state'] == 'whole':
            hsv = cv2.cvtColor(np.clip(col, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(np.float32)
            H, S_, Vv = hsv[:, 0] * 360 / 256, hsv[:, 1] / 255, hsv[:, 2] / 255
            lit = (H > 30) & (H < 68) & (S_ > .3) & (Vv > .72); alpha[tex[lit, 0], tex[lit, 1]] = 55
        lowp.setdefault(n, []).append((Pp, UV, F, swv))
    for _ in range(4):
        acc = np.zeros_like(img); cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            s = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(filled, dy, 0), dx, 1); acc += s * sm[..., None]; cnt += sm
        new = ~filled & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; filled |= new
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    if (AW, AH) != (RES, RES):
        pad = np.zeros((RES, RES, 3), np.uint8); pad[:AH, :AW] = img8[:RES, :RES]; img8 = pad
        pa = np.full((RES, RES), 255, np.uint8); pa[:AH, :AW] = alpha[:RES, :RES]; alpha = pa
    sx, sy = AW / RES, AH / RES
    rgba = np.dstack([img8, alpha]); cv2.imwrite(ME + 'out/tile.png', cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    pieces = {}
    for n, lst in lowp.items():
        pc = META[n]['piece']
        for Pp, UV, F, swv in lst: pieces.setdefault(pc, []).append((Pp, UV * np.array([sx, sy], np.float32), F, swv))
    z = {'names': np.array(list(pieces))}; per = {}
    for pc, lst in pieces.items():
        Ps, Us, Fs, Ws, o = [], [], [], [], 0
        for Pp, UV, F, swv in lst: Ps.append(Pp); Us.append(UV); Fs.append(F + o); Ws.append(swv); o += len(Pp)
        P_ = np.concatenate(Ps); U_ = np.concatenate(Us); F_ = np.concatenate(Fs); W_ = np.concatenate(Ws)
        if W_.max() > 0: z['sw_' + pc] = np.clip(np.round(W_ * 255), 0, 255).astype(np.uint8)
        z['pos_' + pc] = P_.astype(np.float32); z['uv_' + pc] = np.stack([U_[:, 0], 1 - U_[:, 1]], 1).astype(np.float32); z['idx_' + pc] = F_.astype(np.int32)
        assert len(P_) < 65536, pc; per[pc] = len(F_)
    np.savez(ME + 'out/game.npz', **z)
    json.dump({'tris': int(sum(per.values())), 'per_piece': per}, open(ME + 'out/low_stats.json', 'w'), indent=1)
    print('game triangles', sum(per.values()), per, 'coverage', round(float(filled.mean()), 3), round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
