# Paint the dense sculpt from the reference art: project each view onto the vertices it can see, blend by |n.d|^4, fill what no view shows.
import numpy as np, cv2, sys, os, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R, body_parts as BP
W = V.W
WEXP = 4   # |n.d|^4 view blend
FLUFF = BP.SUB.index('fluff')
IS_SCARF = np.array([n in ('scarf', 'scarftail') for n in BP.SUB]); IS_LIMB = np.array([n in ('arm', 'leg') for n in BP.SUB]); IS_LEATHER = np.array([n in ('boot', 'satchel', 'strap', 'mitt') for n in BP.SUB])
def smooth_normals(v, f, iters):
    """vertex normals averaged over a neighbourhood: the carved head has row-by-row terraces, and raw normals would stripe the view blend"""
    import scipy.sparse as sp
    n = R.vnormals(v, f); N = len(v)
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]])
    A = sp.coo_matrix((np.ones(len(i), np.float32), (i, j)), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=np.float32, format='csr')
    for _ in range(iters):
        n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(np.float32)
def load_dense():
    d = np.load(W + 'out2/body_dense.npz'); h = np.load(W + 'out2/head_dense.npz')
    G = {}
    for k in d.files:
        if k.endswith('_v'): n = k[:-2]; G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], sub=d[n + '_s'])
    hs = np.array([BP.SUB.index(x) for x in ('head', 'earL', 'earR', 'forelock', 'fluff')], np.uint8)[h['lab']]
    G['head'] = dict(v=h['v'] + np.array(V.HEAD_OFF, np.float32), f=h['f'], sub=hs)
    for n, g in G.items(): g['n'] = smooth_normals(g['v'], g['f'], 30 if n == 'head' else 4)
    return G
def zbuf(u, v, depth, shape, k=2):
    """front-most depth per pixel (larger = nearer the camera)"""
    H, Wd = shape; zb = np.full(H * Wd, -1e9, np.float32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; ui = np.clip(np.round(u).astype(int), 0, Wd - 1); vi = np.clip(np.round(v).astype(int), 0, H - 1); return img[vi, ui]

# view table: (sheet, direction, pixel mapping (p -> u, v, depth), priority, mirrored)
def body_views():
    S = V.SB
    return [('front', 'body', np.array([0, 0, 1.]), lambda p: (V.B_FRONT_CX + p[:, 0] * S, V.BY0 - p[:, 1] * S, p[:, 2]), 1.0, False),
            ('back', 'body', np.array([0, 0, -1.]), lambda p: (V.B_BACK_CX - p[:, 0] * S, V.BY0 - p[:, 1] * S, -p[:, 2]), 1.0, False),
            ('side', 'body', np.array([1., 0, 0]), lambda p: (V.B_SIDE_CZ - p[:, 2] * S, V.BY0 - p[:, 1] * S, p[:, 0]), 1.0, False),
            ('sideM', 'body', np.array([-1., 0, 0]), lambda p: (V.B_SIDE_CZ - p[:, 2] * S, V.BY0 - p[:, 1] * S, -p[:, 0]), .9, True)]
def head_views(top_box):
    S = V.SH; X, Y, Z = V.HEAD_OFF; x0, tv0, x1, tv1 = V.H_TOP; (hx0, hx1, hz0, hz1) = top_box
    return [('front', 'head', np.array([0, 0, 1.]), lambda p: (V.H_FRONT_CX + (p[:, 0] - X) * S, V.H_V0 - (p[:, 1] - Y) * S, p[:, 2]), 1.25, False),
            ('back', 'head', np.array([0, 0, -1.]), lambda p: (V.H_BACK_CX - (p[:, 0] - X) * V.H_BACK_SX, V.H_V0 - (p[:, 1] - Y) * S + V.H_BACK_DV, -p[:, 2]), 1.0, False),
            ('side', 'head', np.array([1., 0, 0]), lambda p: (V.H_SIDE_CZ - (p[:, 2] - Z) * S, V.H_V0 - (p[:, 1] - Y) * S, p[:, 0]), 1.0, False),
            ('sideM', 'head', np.array([-1., 0, 0]), lambda p: (V.H_SIDE_CZ - (p[:, 2] - Z) * S, V.H_V0 - (p[:, 1] - Y) * S, -p[:, 0]), 1.0, True),
            ('top', 'head', np.array([0, 1., 0]), lambda p: (x0 + (p[:, 0] - hx0) / (hx1 - hx0) * (x1 - x0), tv0 + (p[:, 2] - hz0) / (hz1 - hz0) * (tv1 - tv0), p[:, 1]), 1.0, False)]   # back of the head at the top of the drawing, nose at the bottom
LEFT_ONLY = [BP.SUB.index(s) for s in ('satchel', 'tail', 'scarftail', 'strap', 'forelock')]

def paint(G, dbg=True):
    t = time.time()
    names = list(G); allv = np.concatenate([G[n]['v'] for n in names]); alls = np.concatenate([G[n]['sub'] for n in names])
    hv = G['head']['v']; top_box = (hv[:, 0].min(), hv[:, 0].max(), hv[:, 2].min(), hv[:, 2].max())
    sheets = {}
    for nm in ('body', 'head'):
        rgb, fg, bg = V.sheet(nm); ok = ndi.binary_dilation(fg, iterations=3)
        if nm == 'head': ok &= ~ndi.binary_dilation(V.teal(rgb), iterations=3)
        sheets[nm] = (V.bleed(rgb, fg & ok if nm == 'head' else fg), ok, fg, rgb)
    stats = {}
    for n in names:
        g = G[n]; v = g['v']; nr = g['n']; acc = np.zeros((len(v), 3), np.float32); wsum = np.zeros(len(v), np.float32)
        views = head_views(top_box) if n == 'head' else body_views()
        for vn, sh, d, fn, prio, mirrored in views:
            img, ok, fg, _ = sheets[sh]
            u, vv, dep = fn(v)
            if sh == 'head':          # the head sheet shows only the head (and a scarf we mask out)
                # the cheek-fluff fins are thin blades: seen from the side they would shade stripes onto the cheek, so they don't occlude there
                hsel = (G['head']['sub'] != FLUFF) if vn in ('side', 'sideM') else slice(None)
                au, av, ad = fn(hv[hsel]); k = 3
            else: au, av, ad = fn(allv); k = 2
            zb = zbuf(au, av, ad, img.shape[:2], k)
            vis = dep >= sample(zb, u, vv) - .03
            if sh == 'head' and vn in ('side', 'sideM'): vis = vis | (g['sub'] == FLUFF)
            w = np.clip(nr @ d.astype(np.float32), 0, 1) ** WEXP * prio * vis * sample(ok, u, vv)
            if vn == 'front' and sh == 'head':   # inside the face rectangle the front drawing wins outright (the expression overlay does the same)
                import faces as FC
                r = FC.RECT; d_ = np.minimum(np.minimum(u - r[0], r[2] - u), np.minimum(vv - r[1], r[3] - vv)); a_ = np.clip(d_ / 16., 0, 1); a_ = a_ * a_ * (3 - 2 * a_)
                a_ = a_ * np.clip((nr[:, 2] - .05) / .15, 0, 1)    # anything that faces front at all (the little ledge on top of the muzzle too)
                g['aface'] = a_
                w = w * (1 + 40 * a_)
            if sh == 'head' and vn in ('side', 'sideM'):   # fluff fins are mostly top and bottom faces: let the side drawing colour them anyway, so they read as cheek fur
                fl = g['sub'] == FLUFF; w = np.where(fl, np.clip(nr @ d.astype(np.float32) + .35, 0, 1) ** 2 * sample(ok, u, vv), w)
            if vn == 'top':   # the top-down drawing is in perspective: only trust it on nearly level surfaces, never on the ears
                w = w * (1 - g.get('aface', 0))      # the face belongs to the front drawing
                w = w * np.clip((nr[:, 1] - .45) / .15, 0, 1) * ~np.isin(g['sub'], [BP.SUB.index('earL'), BP.SUB.index('earR')])
            if vn in ('side', 'sideM') and sh == 'body': w = w * np.where(g['sub'] == BP.SUB.index('scarftail'), .1, 1.)
            if mirrored and sh == 'body':
                # the mirrored side borrows the left side's picture: skip pixels that show things only the left side has
                mu, mv, md = (V.B_SIDE_CZ - allv[:, 2] * V.SB, V.BY0 - allv[:, 1] * V.SB, allv[:, 0])
                zl = zbuf(mu, mv, md, img.shape[:2], 2); front = md >= sample(zl, mu, mv) - .012
                lo = np.zeros(img.shape[:2], bool); sel = front & np.isin(alls, LEFT_ONLY)
                lo[np.clip(mv[sel].round().astype(int), 0, img.shape[0] - 1), np.clip(mu[sel].round().astype(int), 0, img.shape[1] - 1)] = True
                lo = ndi.binary_dilation(lo, iterations=4)
                w = w * ~sample(lo, u, vv)
            c = sample(img, u, vv).astype(np.float32)
            # colour guard at part borders (the sculpt and the drawing never line up to the pixel): fur is never scarf-teal, the scarf is only teal, leather is never fur-orange
            tl = (c[:, 1] > c[:, 0] + 18) & (c[:, 2] > c[:, 0] - 5)
            notfur = (c[:, 1] >= c[:, 0] - 5) & (c.max(1) < 200)      # fur, cream, eyes and leather are all red-dominant; dark scarf shadow is not
            bad = np.where(IS_SCARF[g['sub']], ~tl, tl | notfur)
            bad |= IS_LEATHER[g['sub']] & (c[:, 0] - c[:, 2] > 150) & (c[:, 1] < 150)
            bad |= IS_LIMB[g['sub']] & (c[:, 2] > 120) & (c[:, 1] > 165)        # arms and legs are never belly-cream
            bad |= (g['sub'] == BP.SUB.index('mitt')) & (c[:, 0] > 175)
            w = w * ~bad
            acc += c * w[:, None]; wsum += w
        good = wsum > .02
        col = np.zeros((len(v), 3), np.float32); col[good] = acc[good] / wsum[good][:, None]
        # fill: nearest painted vertex of the same sub-part
        for s in np.unique(g['sub']):
            m = g['sub'] == s; src = m & good; dst = m & ~good
            if dst.any():
                if not src.any(): src = good
                if BP.SUB[s] == 'torso':   # the underside nobody drew: take fur from the back and sides, not the cream belly
                    under = dst & (nr[:, 1] < -.3); alt = m & good & (nr[:, 2] < -.2)
                    if under.any() and alt.any():
                        tr = cKDTree(v[alt]); _, ix = tr.query(v[under]); col[under] = col[alt][ix]; dst = dst & ~under
                    if not dst.any(): continue
                key = np.hstack([v, nr * .1])      # nearest in place and facing, so hidden backs borrow from backs
                tr = cKDTree(key[src]); _, ix = tr.query(key[dst]); col[dst] = col[src][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = float(good.mean()); print(n, 'painted from art: %.1f%%' % (100 * good.mean()), round(time.time() - t, 1), flush=True)
    return stats
def silhouettes(G):
    """how well the sculpt's outline matches each body-sheet view: IoU of masks"""
    allv = np.concatenate([g['v'] for g in G.values()]); out = {}; rgb, fg, _ = V.sheet('body'); vis = rgb.copy()
    for vn, sh, d, fn, prio, mirrored in body_views()[:3]:
        u, v, dep = fn(allv); zb = zbuf(u, v, dep, fg.shape, 2); m = ndi.binary_closing(zb > -1e8, iterations=1)
        x0, x1 = int(u.min()) - 30, int(u.max()) + 30; ref = np.zeros_like(fg); ref[:, x0:x1] = fg[:, x0:x1]
        lab, _ = ndi.label(ref); 
        if lab.max() > 1: sizes = ndi.sum(ref, lab, range(1, lab.max() + 1)); ref = lab == (1 + int(np.argmax(sizes)))
        out[vn] = float((m & ref).sum() / (m | ref).sum())
        edge = m & ~ndi.binary_erosion(m, iterations=2); vis[edge] = (0, 255, 255)
        only_ref = ref & ~m; only_m = m & ~ref
        vis[only_ref] = (vis[only_ref] * .5 + np.array([0, 0, 255]) * .5).astype(np.uint8); vis[only_m] = (vis[only_m] * .5 + np.array([255, 0, 255]) * .5).astype(np.uint8)
    cv2.imwrite(W + 'out2/sil_body.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    return out
def turn(G, path, yaws=(0, .55, np.pi / 2, 2.5, np.pi), ppu=223, size=(640, 330), center=(0.05, 1.38)):
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g['col'] for g in G.values()])
    ims = [R.splat(allv, allc, y, ppu=ppu, size=size, center=center, k=3)[0] for y in yaws]
    ref = cv2.cvtColor(cv2.imread(W + 'refs/batch2/body_turnaround_b.png'), cv2.COLOR_BGR2RGB)
    row = np.hstack(ims); ref = cv2.resize(ref, (row.shape[1], int(ref.shape[0] * row.shape[1] / ref.shape[1])))
    cv2.imwrite(path, cv2.cvtColor(np.vstack([row, ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    G = load_dense(); print('dense triangles', sum(len(g['f']) for g in G.values()))
    print('silhouette IoU', silhouettes(G))
    paint(G); turn(G, W + 'out2/dense_turn.png')
    np.savez(W + 'out2/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'f', 'sub', 'col', 'n')})
