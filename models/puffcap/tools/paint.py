# Paint the dense puffcap from sheet a: project each view onto the vertices it can see (depth-tested), blend by |n.d|^4,
# mirror the side and three-quarter views for the right-hand side, guard colours at part borders, fill what no view shows.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import pv as V, render as R
WEXP = 4
SUB = ['cap', 'gills', 'body', 'arm', 'foot']
PART_SUB = {'cap': 0, 'body': 2, 'armL': 3, 'armR': 3, 'footL': 4, 'footR': 4}
def smooth_normals(v, f, iters):
    n = R.vnormals(v, f); N = len(v)
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]])
    A = sp.coo_matrix((np.ones(len(i), np.float32), (i, j)), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=np.float32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(np.float32)
def load_dense():
    d = np.load(V.D + 'out/dense.npz'); G = {}
    for k in d.files:
        if k.endswith('_v'):
            n = k[:-2]; v = d[n + '_v']; f = d[n + '_f']; nr = smooth_normals(v, f, 25 if n in ('cap', 'body') else 8)
            sub = np.full(len(v), PART_SUB[n], np.uint8)
            if n == 'cap': sub[(nr[:, 1] < -.3) & (v[:, 1] < 1.1)] = 1     # the underside, facing down: gills
            G[n] = dict(v=v, f=f, n=nr, sub=sub)
    return G
def seg_lum(c): return c[:, 0] * .299 + c[:, 1] * .587 + c[:, 2] * .114
def rot(yaw): return R.rot_y(-yaw)
def project(p, view):
    """view: dict(yaw, cx, dv, m). returns u, v, depth (larger = nearer the camera)"""
    q = (p * np.array([view['m'], 1, 1], np.float32)) @ rot(view['yaw']).T
    return view['cx'] + q[:, 0] * V.S, V.GY - q[:, 1] * V.S + view.get('dv', 0), q[:, 2]
def vdir(view):
    d = rot(view['yaw']).T @ np.array([0, 0, 1.], np.float32); return d * np.array([view['m'], 1, 1], np.float32)
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, np.float32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def sil(allv, view, shape):
    u, v, d = project(allv, view); zb = zbuf(u, v, d, shape, 2); return ndi.binary_fill_holes(ndi.binary_closing(zb > -1e8, iterations=2))
def ref_mask(fg, i):
    x0, x1 = V.VIEW_X[i]; m = np.zeros_like(fg); m[:, x0 - 6:x1 + 6] = fg[:, x0 - 6:x1 + 6]; return m
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def fit_views(allv, fg):
    """front and side are fixed by construction; find the back centre column and the yaw + centre of the two three-quarter views"""
    sub = allv[::3]; out = {}
    def best(i, yaws, m=1):
        ref = ref_mask(fg, i); x0, x1 = V.VIEW_X[i]; bb = None
        for yaw in yaws:
            base = sil(sub, dict(yaw=yaw, cx=0, m=m), fg.shape) if False else None
            u, v, d = project(sub, dict(yaw=yaw, cx=0, m=m))
            for cx in np.arange((x0 + x1) / 2 - 30, (x0 + x1) / 2 + 31, 3):
                zb = zbuf(u + cx, v, d, fg.shape, 2); s = ndi.binary_closing(zb > -1e8, iterations=2); s = ndi.binary_fill_holes(s)
                sc = iou(s, ref)
                if bb is None or sc > bb[0]: bb = (sc, yaw, cx)
        return bb
    # coarse then fine
    for i, rng_ in ((1, (.35, 1.2)), (3, (2.0, 2.9)), (4, (3.04, 3.24))):
        sc, yaw, cx = best(i, np.linspace(*rng_, 10))
        sc, yaw, cx = best(i, np.linspace(yaw - .06, yaw + .06, 7))
        out[i] = (yaw, cx, sc); print('view', i, 'yaw %.3f cx %.1f IoU %.3f' % (yaw, cx, sc), flush=True)
    return out
def paint(G, views, sheet):
    rgb, fg, bg = sheet; ok = ndi.binary_dilation(fg, iterations=2); img = V.bleed(rgb, fg)
    fi = img.astype(np.float32); gri = fi[..., 1] / np.maximum(fi[..., 0], 1); bri = fi[..., 2] / np.maximum(fi[..., 0], 1)
    near_spot = ndi.binary_dilation((gri >= .62) & (bri > .6), iterations=4) & (gri < .62)   # red pixels on a spot's anti-aliased rim
    names = list(G); allv = np.concatenate([G[n]['v'] for n in names])
    cache = {}
    for vw in views:
        u, v, d = project(allv, vw); cache[vw['name']] = zbuf(u, v, d, fg.shape, 2)
    for n in names:
        g = G[n]; v = g['v']; nr = g['n']; sub = g['sub']; N = len(v); ix = np.arange(N)
        # cap colour classes: 0 red, 1 spot cream, 2 gill tan. Each view votes; a vertex takes only its winning class's colour, so the
        # drawings' spots, which don't sit in the same place from view to view, can't blend into pink. Other parts only use class 0.
        acc = np.zeros((3, N, 3), np.float32); wsum = np.zeros((3, N), np.float32); obs = []; bestnd = np.zeros(N, np.float32)
        for vw in views:
            u, vv, dep = project(v, vw); dvec = vdir(vw)
            vis = dep >= sample(cache[vw['name']], u, vv) - .012
            nd = nr @ dvec.astype(np.float32); inside = sample(ok, u, vv); bestnd = np.maximum(bestnd, nd * vis * inside)
            w = np.clip(nd, 0, 1) ** (WEXP + 2 * (sub == 0)) * vw['prio'] * vis * inside
            if vw['name'] == 'front':   # the gills face mostly down: only the front view shows them, let it colour them
                w = np.where(sub == 1, np.clip(nd + .45, 0, 1) ** 2 * vis * inside, w)
            c = sample(img, u, vv).astype(np.float32); lum = seg_lum(c)
            gr = c[:, 1] / np.maximum(c[:, 0], 1); br = c[:, 2] / np.maximum(c[:, 0], 1)
            capred = gr < .62; spot = ~capred & (br > .6); tan = ~capred & ~spot
            dark = c.max(1) < 70                                                            # eye black
            brown = (c[:, 0] - c[:, 2] > 75) & (c[:, 0] < 190) & (c[:, 0] - c[:, 1] < 95)   # arm tips
            hot = (c[:, 0] > 150) & (c[:, 0] - c[:, 1] > 95) & (c[:, 0] - c[:, 2] > 110)     # cap red as seen on other parts
            bad = np.zeros(N, bool)
            bad |= (sub <= 1) & dark                                              # eyes are on the body
            bad |= (sub >= 2) & hot                                               # only the cap is red
            bad |= np.isin(sub, (2, 4)) & (lum < 125) & (v[:, 1] < .45)          # the shadow under the body is not paint
            bad |= np.isin(sub, (2, 4)) & (lum < 175) & (np.abs(v[:, 0]) < .12) & (v[:, 1] < .3)   # ...nor is the dark gap between the feet
            bad |= (sub == 4) & (brown | dark)                                    # feet are plain cream (sheet a)
            bad |= (sub == 2) & brown & (np.abs(v[:, 0]) > .3)                    # body edges near the hands: hand brown belongs to the arm
            w = w * ~bad
            if n == 'cap':
                w = w * ~(capred & sample(near_spot, u, vv) & (sub == 0))     # spot rims would leave pale rings in the red
                w = w * ~(capred & (br > .3) & (sub == 0))                       # pink: a blend of red and spot cream, never a colour of its own
                cls = np.where(capred, 0, np.where(spot & (sub == 0), 1, 2))
                obs.append((vw['name'], vis & (nd > .3) & inside & (sub == 0), spot & ~bad, np.clip(nd, 0, 1)))
            else: cls = np.zeros(N, int)
            np.add.at(acc, (cls, ix), c * w[:, None]); np.add.at(wsum, (cls, ix), w)
        ws = wsum.sum(0)
        f = g['f']; ii = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); jj = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
        A = sp.coo_matrix((np.ones(2 * len(ii), np.float32), (np.r_[ii, jj], np.r_[jj, ii])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=np.float32, format='csr')
        deg = np.asarray(A.sum(1)).ravel()
        win = np.zeros(N, int)
        if n == 'cap':
            disc = spot_discs(g, obs, A, deg); g['discs'] = disc
            ind = np.zeros(N, bool)
            for c_, r_, q_ in disc:
                if q_ < 2: ind |= np.linalg.norm(v - c_, axis=1) < r_
            # the top spot: in every view of the sheet it reaches 33-47 px down from the top, i.e. to about the same height all round
            ind |= v[:, 1] > (V.GY - 224) / V.S
            ft = wsum[2] / np.maximum(wsum[0] + wsum[2], 1e-12)
            for _ in range(6): ft = (A @ ft) / deg          # red/gill border decided by the neighbourhood, not single grain pixels
            tan_ok = (sub == 1) | ((nr[:, 1] < .15) & (v[:, 1] < 1.15))   # gill tan only underneath or on the rim's lower edge
            win = np.where((sub == 0) & ind, 1, np.where((ft > .5) & tan_ok, 2, 0))
        good = ws > (1e-4 if n == 'cap' else .01)
        col = np.zeros((N, 3), np.float32); wv = wsum[win, ix]
        good &= wv > 0; col[good] = acc[win, ix][good] / wv[good][:, None]
        if n == 'cap': good &= ~((win == 0) & (bestnd < .4))    # red seen only edge-on (round the top spot) is pale and streaky: take it from below
        key = np.hstack([v, nr * .1])
        for k in (0, 1, 2):     # fill: nearest painted vertex of the same colour class
            src = good & (win == k); dst = ~good & (win == k)
            if dst.any() and src.any(): tr = cKDTree(key[src]); _, j = tr.query(key[dst]); col[dst] = col[src][j]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good; g['cls'] = win.astype(np.uint8)
        print(n, 'painted from art: %.1f%%' % (100 * good.mean()), flush=True)
def spot_discs(g, obs, A, deg):
    """the drawings' spots don't sit in the same 3D place from view to view, so each spot is rebuilt once in 3D: every view's cream blobs
    that it sees whole and fairly square-on become discs (centre on the surface, radius from area); discs from different views that
    overlap are the same spot and are averaged"""
    from scipy.sparse.csgraph import connected_components
    v = g['v']; f = g['f']
    fa = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    va = np.zeros(len(v), np.float32)
    for i in range(3): np.add.at(va, f[:, i], fa / 3)
    blobs = []
    for name, ob, cr, nd in obs:
        fr = (A @ (cr & ob).astype(np.float32)) / deg; m = ob & (fr > .5)
        sel = np.nonzero(m)[0]
        if not len(sel): continue
        sub = A[sel][:, sel]; k, lab = connected_components(sub, directed=False)
        obs_ = ob.astype(np.float32)
        for _ in range(3): obs_ = np.maximum(obs_, ((A @ obs_) / deg > .35).astype(np.float32))   # close pin-holes in what the view sees
        nb_out = (A @ (1 - obs_)) > 0     # vertices next to the edge of what this view sees
        for c in range(k):
            ids = sel[lab == c]; area = va[ids].sum()
            if area < .004: continue
            cut = nb_out[ids].mean() * len(ids) / max(1., np.sqrt(len(ids)) * 4)
            w = nd[ids] ** 2; cen = (v[ids] * w[:, None]).sum(0) / w.sum(); cen = v[ids][np.argmin(np.linalg.norm(v[ids] - cen, axis=1))]
            blobs.append(dict(view=name, c=cen, r=float(np.sqrt(area / np.pi)) * 1.04, q=float(nd[ids].mean()), cut=float(cut), area=float(area)))
    for b in blobs:
        if b['q'] > .6: print('   blob', b['view'], b['c'].round(2), 'r %.3f q %.2f cut %.3f' % (b['r'], b['q'], b['cut']))
    whole = [b for b in blobs if b['cut'] < .15 and b['q'] > .6]
    whole.sort(key=lambda b: -b['q']); spots = []
    for b in whole:
        for s_ in spots:
            if np.linalg.norm(s_['c'] - b['c']) < .75 * (s_['r'] + b['r']): s_['m'].append(b); break
        else: spots.append(dict(c=b['c'], r=b['r'], m=[b]))
    out = []
    for s_ in spots:
        b0 = max(s_['m'], key=lambda b: b['q']); c = b0['c']; r = b0['r']     # the view that sees the spot most square-on wins
        out.append([c.astype(np.float32), r, b0['q']]); print('  spot at', c.round(3), 'r %.3f' % r, 'from', [b['view'] for b in s_['m']])
    # the top spot: every view sees it only edge-on. The side view puts its middle at u=1090 (z=-.045) and spans u 1030..1150; the front
    # view spans x 205..300. Centre = the cap surface above that point; radius = the mean half-width, a little more for the slope
    sel = (np.abs(v[:, 0]) < .015) & (np.abs(v[:, 2] - (V.SCZ - 1090) / V.S) < .015); top = v[sel][np.argmax(v[sel][:, 1])]
    r_top = ((1150 - 1030) / 2 + (300 - 205) / 2) / 2 / V.S * 1.3     # the back views show it reaching further down than the front does
    out.append([top, float(r_top), 2.0]); print('  top spot', top.round(3), 'r %.3f' % r_top)
    # spots from different views can crowd each other: push the less certain one away along the surface until there's a gap
    for _ in range(20):
        moved = False
        for i in range(len(out)):
            for j in range(len(out)):
                if i == j or out[i][2] < out[j][2]: continue
                d = out[j][0] - out[i][0]; dist = np.linalg.norm(d); need = out[i][1] + out[j][1] + .035
                if dist < need:
                    p = out[j][0] + d / dist * min(need - dist, .03); out[j][0] = v[np.argmin(np.linalg.norm(v - p, axis=1))]; moved = True
        if not moved: break
    for c, r, q in out: print('  final spot', c.round(3), 'r %.3f' % r)
    print('  blobs', len(blobs), 'whole', len(whole), 'spots', len(out))
    return out
def turn(G, path, fits):
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g['col'] for g in G.values()])
    yaws = [0, fits[1][0], np.pi / 2, fits[3][0], fits[4][0]]
    ims = [R.splat(allv, allc, y, ppu=V.S, size=(470, 430), center=(0, .8), k=3)[0] for y in yaws]
    row = np.hstack(ims); rgb = V.sheet('a')[0]
    ref = np.hstack([rgb[170:640, int(cx) - 215:int(cx) + 215] for cx in [V.FCX, fits[1][1], V.SCZ, fits[3][1], fits[4][1]]])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([row, ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    sheet = V.sheet('a'); allv = np.concatenate([g['v'] for g in G.values()])
    fits = fit_views(allv, sheet[1])
    vfront = dict(name='front', yaw=0, cx=V.FCX, m=1, prio=1.0); vside = dict(name='side', yaw=np.pi / 2, cx=V.SCZ, m=1, prio=1.0)
    ious = {'front': iou(sil(allv, vfront, sheet[1].shape), ref_mask(sheet[1], 0)), 'side': iou(sil(allv, vside, sheet[1].shape), ref_mask(sheet[1], 2)),
            '3/4 front': fits[1][2], '3/4 back': fits[3][2], 'back': fits[4][2]}
    print('silhouette IoU', {k: round(x, 3) for k, x in ious.items()})
    views = [vfront, vside, dict(name='sideM', yaw=np.pi / 2, cx=V.SCZ, m=-1, prio=.9),
             dict(name='back', yaw=fits[4][0], cx=fits[4][1], m=1, prio=1.0),
             dict(name='q1', yaw=fits[1][0], cx=fits[1][1], m=1, prio=.8), dict(name='q1M', yaw=fits[1][0], cx=fits[1][1], m=-1, prio=.7),
             dict(name='q3', yaw=fits[3][0], cx=fits[3][1], m=1, prio=.8), dict(name='q3M', yaw=fits[3][0], cx=fits[3][1], m=-1, prio=.7)]
    paint(G, views, sheet); turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': {str(k): [float(x) for x in vv] for k, vv in fits.items()}, 'iou': ious, 'dense_tris': int(sum(len(g['f']) for g in G.values()))}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'f', 'sub', 'col', 'n')})
    print('done', round(time.time() - t, 1))
