# Paint the dense mosslug from sheet a: project every view onto the vertices it can see (depth-tested), weight by |n.d|^4, mirror the
# side and three-quarter views for the other side, keep each part to its own pixels, and vote colour classes per vertex (stone/moss,
# skin/marks/blush, eye teal/white/dark) so marks drawn in different places in different views can't blend into ghosts.
# Flowers: the drawings put them in different places in each view, so each one is placed ONCE on the shell: every view's flower blobs
# are found, a blob is kept only where that view sees the surface most square-on (no doubles), and its own pixels are stamped flat
# onto the surface round that point, at the drawn size.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R, classes as CL
WEXP = 4
PARTS = ['shell', 'body', 'eyeR', 'eyeL']
def smooth_normals(v, f, iters):
    n = R.vnormals(v, f); N = len(v); A = adj(f, N)
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(np.float32)
def adj(f, N):
    ii = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); jj = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(2 * len(ii), np.float32), (np.r_[ii, jj], np.r_[jj, ii])), shape=(N, N)).tocsr(); A.data[:] = 1
    return A + sp.identity(N, dtype=np.float32, format='csr')
def load_dense():
    d = np.load(V.D + 'out/dense.npz'); G = {}
    for n in PARTS:
        v = d[n + '_v']; f = d[n + '_f']; G[n] = dict(v=v, f=f, n=smooth_normals(v, f, 12 if n in ('shell', 'body') else 6))
    return G
def rot(yaw): return R.rot_y(-yaw)
def project(p, view):
    q = (p * np.array([view['m'], 1, 1], np.float32)) @ rot(view['yaw']).T
    return view['cx'] + q[:, 0] * V.S, V.GY - q[:, 1] * V.S, q[:, 2]
def vdir(view):
    d = rot(view['yaw']).T @ np.array([0, 0, 1.], np.float32); return (d * np.array([view['m'], 1, 1], np.float32)).astype(np.float32)
def vright(view):
    d = rot(view['yaw']).T @ np.array([1., 0, 0], np.float32); return (d * np.array([view['m'], 1, 1], np.float32)).astype(np.float32)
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
    """front and side are fixed by construction; find yaw + centre column of the two three-quarter views and the back view.
    The three-quarter back drawing shows the creature's right side (head to the right), i.e. a camera behind and to its right."""
    sub = allv[::3]; out = {}
    def best(i, yaws):
        ref = ref_mask(fg, i); x0, x1 = V.VIEW_X[i]; bb = None
        for yaw in yaws:
            u, v, d = project(sub, dict(yaw=yaw, cx=0, m=1))
            for cx in np.arange((x0 + x1) / 2 - 36, (x0 + x1) / 2 + 37, 3):
                zb = zbuf(u + cx, v, d, fg.shape, 2); s = ndi.binary_fill_holes(ndi.binary_closing(zb > -1e8, iterations=2))
                sc = iou(s, ref)
                if bb is None or sc > bb[0]: bb = (sc, yaw, cx)
        return bb
    for i, rng_ in ((1, (.35, 1.25)), (3, (-2.95, -1.95)), (4, (2.95, 3.33))):
        sc, yaw, cx = best(i, np.linspace(*rng_, 10))
        sc, yaw, cx = best(i, np.linspace(yaw - .06, yaw + .06, 7))
        out[i] = (float(yaw), float(cx), float(sc)); print('view', i, 'yaw %.3f cx %.1f IoU %.3f' % (yaw, cx, sc), flush=True)
    return out
# ---- colour classes of sampled pixels (RGB float, N x 3) ----
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(np.float32)
    return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
def flowerish(c):
    H, S, Vv = hsv_n(c)
    pink = ((H > 315) | (H < 15)) & (S > .2) & (Vv > .5); purple = (H > 235) & (H < 315) & (S > .15) & (Vv > .3)
    yellow = (H > 15) & (H < 52) & (S > .6) & (Vv > .75); white = (S < .2) & (Vv > .78)
    return pink | purple | yellow | white
def cls_shell(c):
    H, S, Vv = hsv_n(c); return np.where((H > 48) & (H < 115) & (S > .35), 1, 0)        # 1 moss, 0 stone
def cls_body(c):
    H, S, Vv = hsv_n(c)
    blush = ((H > 330) | (H < 14)) & (S > .3) & (Vv > .5)
    dark = (Vv < .26) | ((H > 115) & (H < 210) & (Vv < .48) & (S > .3))                  # spots, smile, eye dots
    return np.where(blush, 2, np.where(dark, 1, 0))
def cls_eye(c):
    H, S, Vv = hsv_n(c)
    white = (S < .22) & (Vv > .7); dark = (Vv < .45) & ~((H > 115) & (H < 210) & (Vv > .3))   # iris brown, pupils, lid line
    return np.where(white, 1, np.where(dark, 2, 0))
NCLS = {'shell': 2, 'body': 3, 'eyeR': 3, 'eyeL': 3}
CLS = {'shell': cls_shell, 'body': cls_body, 'eyeR': cls_eye, 'eyeL': cls_eye}
def part_masks(M):
    """per art view index -> per part: pixels that may colour that part (front and side views have traced outlines)"""
    er = lambda m: ndi.binary_erosion(m, iterations=1)
    eyes_f = M['eyeR_f'] | M['eyeL_f']
    return {0: {'shell': er(M['shell_f']), 'body': er(M['body_f']), 'eyeR': er(eyes_f), 'eyeL': er(eyes_f)},
            2: {'shell': er(M['shell_s']), 'body': er(M['body_s']), 'eyeR': er(M['eye_s']), 'eyeL': er(M['eye_s'])}}
def paint(G, views, M, flog):
    rgb = M['rgb']; fg = M['fg']; ok = ndi.binary_dilation(fg, iterations=2); img = V.bleed(rgb, fg)
    Hh, Ss, Vv = CL.hsv(rgb)
    Hb, Sb, Vb = CL.hsv(img)     # the bleed past the outline mixes neighbours: test it as well as the raw pixels
    teal_px = ndi.binary_dilation(fg & (Hh > 115) & (Hh < 210) & (Ss > .28), iterations=3) | ((Hb > 115) & (Hb < 210) & (Sb > .2))
    fl_px, fl_loose = flower_mask(rgb, fg, both=True)
    fl_near = ndi.binary_dilation(fl_px | fl_loose, iterations=2) | (flowerish(img.reshape(-1, 3).astype(np.float32)).reshape(fg.shape) & ~fg)
    PM = part_masks(M)
    allv = np.concatenate([G[n]['v'] for n in PARTS])
    cache = {}
    for vw in views:
        u, v, d = project(allv, vw); cache[vw['name']] = zbuf(u, v, d, fg.shape, 2)
    for n in PARTS:
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); ix = np.arange(N); K = NCLS[n]
        acc = np.zeros((K, N, 3), np.float32); wsum = np.zeros((K, N), np.float32)
        for vw in views:
            u, vv, dep = project(v, vw); dvec = vdir(vw)
            vis = dep >= sample(cache[vw['name']], u, vv) - .022
            nd = nr @ dvec; inside = sample(ok, u, vv)
            w = np.clip(nd, 0, 1) ** WEXP * vw['prio'] * vis * inside
            src = vw['src']
            if src in PM: w = w * sample(PM[src][n], u, vv)
            if n.startswith('eye'):
                c0 = sample(img, u, vv).astype(np.float32); H_, S_, V_ = hsv_n(c0)
                w = w * ~(((H_ > 40) & (H_ < 115) & (S_ > .35)) | ((H_ > 300) | (H_ < 15)) & (S_ > .25))
            elif n == 'shell': w = w * ~sample(teal_px, u, vv)
            else:
                c0 = sample(rgb, u, vv).astype(np.float32); H_, S_, V_ = hsv_n(c0)
                moss = (H_ > 48) & (H_ < 115) & (S_ > .35)
                w = w * ~moss
            if n == 'shell': w = w * ~sample(fl_near, u, vv)                # flowers are stamped separately
            c = sample(img, u, vv).astype(np.float32); cl = CLS[n](c)
            np.add.at(acc, (cl, ix), c * w[:, None]); np.add.at(wsum, (cl, ix), w)
        A = adj(g['f'], N); deg = np.asarray(A.sum(1)).ravel()
        ws = wsum.copy()
        for _ in range(0 if n == 'body' else 3): ws = (A @ ws.T).T / deg     # (not on the body: the smile is a thin line)                           # class decided by the neighbourhood, not single grain pixels
        win = np.argmax(ws, 0); good = wsum[win, ix] > 1e-3
        bestnd = np.zeros(N, np.float32)
        for vw in views:
            u, vv, dep = project(v, vw); vis = (dep >= sample(cache[vw['name']], u, vv) - .022) & sample(ok, u, vv)
            bestnd = np.maximum(bestnd, (nr @ vdir(vw)) * vis)
        g['bestnd'] = bestnd
        if n.startswith('eye'): good &= ~((bestnd < .35) & (nr[:, 1] > .3))
        if n == 'shell':
            # the top of the shell is seen edge-on by every drawing (pale, streaky): grow the moss round it in from the sides instead,
            # with the grain of a square-on moss patch of the side view laid over it
            top = (bestnd < .4) & (v[:, 1] > 1.5); good &= ~top; win = np.where(top, 1, win)
        col = np.zeros((N, 3), np.float32); col[good] = acc[win, ix][good] / wsum[win, ix][good][:, None]
        key = np.hstack([v, nr * .1])
        if n == 'shell' and top.any():
            # moss pixels of the back view's sunlit top (a clean patch, 112 x 24 px) laid over the top in brick-offset mirrored tiles
            patch = M['rgb'][276:300, 1878:1990].astype(np.float32); PH, PW = patch.shape[:2]
            px_ = v[:, 0] * V.S; pz_ = v[:, 2] * V.S; row = np.floor(pz_ / PH).astype(int)
            pu = np.abs(((px_ + (row % 2) * PW / 2) % (2 * PW)) - PW).astype(int).clip(0, PW - 1); pv = np.abs((pz_ % (2 * PH)) - PH).astype(int).clip(0, PH - 1)
            col[top] = patch[pv, pu][top]; good = good | top
        if (~good).any():
            tr = cKDTree(key[good]); _, j = tr.query(key[~good]); col[~good] = col[good][j]
        g['col'] = col; g['cls'] = win.astype(np.uint8); g['painted'] = good
        print(n, 'painted from art: %.1f%%' % (100 * good.mean()), 'classes', np.bincount(win, minlength=K), flush=True)
    stamp_flowers(G['shell'], views, rgb, fl_px, cache, ok, flog)
    for n in PARTS: G[n]['col'] = np.clip(G[n]['col'], 0, 255).astype(np.uint8)
def flower_mask(rgb, fg, both=False):
    c = rgb.reshape(-1, 3).astype(np.float32); loose = flowerish(c).reshape(fg.shape) & fg
    m = ndi.binary_opening(loose, iterations=1); m = ndi.binary_closing(m, iterations=2); m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz >= 40)[0])   # tiny bits are moss glints
    # grow each flower over the paler / darker petal pixels round it (shaded petals miss the strict test)
    near = ndi.binary_dilation(m, iterations=6); grow = ndi.binary_closing(m | (loose & near), iterations=1)
    m = ndi.binary_propagation(m, mask=grow | m); m = ndi.binary_fill_holes(m)
    return (m, loose) if both else m
def stamp_flowers(g, views, rgb, fl_px, cache, ok, flog):
    v = g['v']; nr = g['n']; tree = cKDTree(v)
    M = V.masks(); keep_out = ndi.binary_dilation(M['eyeR_f'] | M['eyeL_f'] | M['body_f'] | M['body_s'] | M['eye_s'], iterations=2)
    Hh, Ss, _ = CL.hsv(rgb); teal = (Hh > 115) & (Hh < 210) & (Ss > .28)
    lab, nb = ndi.label(fl_px & ~keep_out)
    for li, sl in enumerate(ndi.find_objects(lab)):        # eye whites and blush next to teal skin are not flowers
        b = lab == li + 1; ring = ndi.binary_dilation(b, iterations=3) & ~b
        if teal[ring].mean() > .2: lab[b] = 0
    # a bunch of touching flowers (the crown on top) is split into single flowers, so each can be placed on its own
    from skimage.segmentation import watershed
    nxt = lab.max() + 1
    for li, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        b = lab[sl] == li + 1
        if b.sum() < 300: continue
        dt = ndi.distance_transform_edt(np.pad(b, 1))[1:-1, 1:-1]
        pk = (dt == ndi.maximum_filter(dt, size=15)) & (dt > 4); mk, nm = ndi.label(pk)
        if nm < 2: continue
        ws = watershed(-dt, mk, mask=b); sub = lab[sl]
        for k in range(2, nm + 1): sub[ws == k] = nxt; nxt += 1
    labd = ndi.grey_dilation(lab, size=3)                                   # each blob plus a one-pixel rim (its anti-aliased edge)
    objs = ndi.find_objects(lab)
    vis_all = {}; nd_all = {}
    for vw in views:
        u, vv, dep = project(v, vw); vis_all[vw['name']] = (dep >= sample(cache[vw['name']], u, vv) - .012) & sample(ok, u, vv)
        nd_all[vw['name']] = nr @ vdir(vw)
    cands = []
    for vw in views:
        x0, x1 = V.VIEW_X[vw['src']]; u, vv, dep = project(v, vw); vis = vis_all[vw['name']]
        sel = np.nonzero(vis)[0]; pt = cKDTree(np.stack([u[sel], vv[sel]], 1))
        for li, sl in enumerate(objs):
            if sl is None: continue
            ys, xs = np.nonzero(lab[sl] == li + 1); ys = ys + sl[0].start; xs = xs + sl[1].start
            if len(xs) < 10 or xs.mean() < x0 - 4 or xs.mean() > x1 + 4: continue
            cu, cv = xs.mean(), ys.mean(); rpx = max(4., np.sqrt(((xs - cu) ** 2 + (ys - cv) ** 2).max()))
            dist, j = pt.query([cu, cv])
            if dist > rpx + 6: continue
            ci = sel[j]; ndv = nd_all[vw['name']][ci]
            own = max((nd_all[w['name']][ci] * w['prio'] * vis_all[w['name']][ci], w['name']) for w in views)
            if ndv * vw['prio'] < own[0] - .08: continue
            cands.append(dict(view=vw, lab=li + 1, cu=cu, cv=cv, r=rpx / V.S, ci=ci, q=float(ndv), npx=len(xs)))
    # the same flower drawn by two views lands in two nearby places: keep the squarer-on one (blobs of one view are all distinct)
    cands.sort(key=lambda c: -c['q']); kept = []
    ident = lambda c: (c['view']['src'], c['view']['m'])
    for c in cands:
        if any(ident(k) != ident(c) and np.linalg.norm(v[c['ci']] - v[k['ci']]) < c['r'] + k['r'] + .15 for k in kept): continue
        kept.append(c)
    best_q = np.full(len(v), -1.); col = g['col']; up = np.array([0, 1, 0], np.float32)
    for c in kept:
        vw = c['view']; ce = v[c['ci']]; d = vdir(vw); rt = vright(vw)
        nb_ = tree.query_ball_point(ce, max(c['r'], .05)); nc = nr[nb_].mean(0); nc /= np.linalg.norm(nc)   # the surface's lie under the whole flower
        proj = lambda a: a - nc * (a @ nc)
        t = proj(up) + proj(d * -1); t /= max(np.linalg.norm(t), 1e-6)
        s_ = np.cross(t, nc); s_ = s_ if s_ @ rt >= 0 else -s_
        ids = np.array(tree.query_ball_point(ce, c['r'] * 1.15 + .01))
        if not len(ids): continue
        ids = ids[nr[ids] @ nc > .6]
        off = v[ids] - ce; su = c['cu'] + (off @ s_) * V.S; sv = c['cv'] - (off @ t) * V.S
        inb = (sample(labd, su, sv) == c['lab']) & ~sample(teal, su, sv)
        ids = ids[inb]; su = su[inb]; sv = sv[inb]
        better = c['q'] > best_q[ids]; ids = ids[better]
        col[ids] = sample(rgb, su[better], sv[better]).astype(np.float32); best_q[ids] = c['q']
        flog.append(dict(view=vw['name'], at=[round(float(x), 3) for x in ce], r=round(c['r'], 3), q=round(c['q'], 2), px=c['npx']))
    g['flower'] = best_q >= 0
    print('flower blobs considered', len(cands), 'placed', len(kept), 'vertices stamped', int((best_q >= 0).sum()), flush=True)
def turn(G, path, fits):
    allv = np.concatenate([G[n]['v'] for n in PARTS]); allc = np.concatenate([G[n]['col'] for n in PARTS])
    yaws = [0, fits[1][0], np.pi / 2, fits[3][0], fits[4][0]]
    ims = [R.splat(allv, allc, y, ppu=V.S, size=(460, 440), center=(0, 1.2), k=3)[0] for y in yaws]
    rgb = np.pad(V.sheet('a')[0], ((0, 0), (300, 300), (0, 0)), mode='edge'); cy = int(V.GY - 1.2 * V.S)
    ref = np.hstack([rgb[cy - 230:cy + 230, int(cx) + 80:int(cx) + 520] for cx in [V.FCX, fits[1][1], V.SCZ, fits[3][1], fits[4][1]]])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(ims), ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); print('dense triangles', sum(len(g['f']) for g in G.values()), flush=True)
    M = V.masks(); fg = M['fg']; allv = np.concatenate([G[n]['v'] for n in PARTS])
    fits = fit_views(allv, fg)
    vfront = dict(name='front', yaw=0., cx=V.FCX, m=1, prio=1.0, src=0); vside = dict(name='side', yaw=np.pi / 2, cx=V.SCZ, m=1, prio=1.0, src=2)
    ious = {'front': iou(sil(allv, vfront, fg.shape), ref_mask(fg, 0)), 'side': iou(sil(allv, vside, fg.shape), ref_mask(fg, 2)),
            '3/4 front': fits[1][2], '3/4 back': fits[3][2], 'back': fits[4][2]}
    print('silhouette IoU', {k: round(x, 3) for k, x in ious.items()}, flush=True)
    views = [vfront, vside, dict(name='sideM', yaw=np.pi / 2, cx=V.SCZ, m=-1, prio=.9, src=2),
             dict(name='back', yaw=fits[4][0], cx=fits[4][1], m=1, prio=1.0, src=4),
             dict(name='q1', yaw=fits[1][0], cx=fits[1][1], m=1, prio=.8, src=1), dict(name='q1M', yaw=fits[1][0], cx=fits[1][1], m=-1, prio=.7, src=1),
             dict(name='q3', yaw=fits[3][0], cx=fits[3][1], m=1, prio=.8, src=3), dict(name='q3M', yaw=fits[3][0], cx=fits[3][1], m=-1, prio=.7, src=3)]
    flog = []; paint(G, views, M, flog); turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': {str(k): list(vv) for k, vv in fits.items()}, 'iou': ious, 'dense_tris': int(sum(len(g['f']) for g in G.values())), 'flowers': flog},
              open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PARTS for k in ('v', 'f', 'col', 'n', 'cls', 'bestnd', 'painted')}, shell_flower=G['shell']['flower'])
    print('done', round(time.time() - t, 1))
