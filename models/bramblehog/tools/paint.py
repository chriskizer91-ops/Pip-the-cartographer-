# Paint the dense bramblehog from sheet A: project each view onto the vertices it can see (depth-tested), blend by |n.d|^4,
# mirror the side and 3/4 views for the right flank, keep only colours that can belong to the part (colour guards), then fill what no
# view shows from the nearest painted vertex of the same part. The coat and the ball are painted from the drawing with its thorns and
# leaves painted out (inpainted from the vines round them), because those are separate solids now, each placed once.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G, render as R
WEXP = 4; F32 = np.float32
RIG = json.load(open(V.ME + 'out/rig.json')); SUB = RIG['sub']; PARTS = json.load(open(V.ME + 'out/parts.json'))
def smooth_normals(v, f, iters):
    n = R.vnormals(v, f); N = len(v)
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(2 * len(i), F32), (np.r_[i, j], np.r_[j, i])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(F32)
def load():
    d = np.load(V.ME + 'out/dense.npz'); Gd = {}
    for n in RIG['parts']:
        v = d[n + '_v']; f = d[n + '_f']; sub = SUB[d[n + '_s'][0]]
        nr = smooth_normals(v, f, 20) if sub in ('coat', 'ball') else d[n + '_n']
        Gd[n] = dict(v=v, f=f, n=nr, sub=sub, grp=RIG['parts'][n])
    return Gd
def guard(sub, c):
    """True where the art colour can belong to this kind of part"""
    R_, G_, B_ = c[:, 0], c[:, 1], c[:, 2]; mx = c.max(1); mn = c.min(1); sat = (mx - mn) / np.maximum(mx, 1)
    green = G_ >= R_ - 4
    warm = (R_ > G_ + 8) & (mx > 120)
    if sub == 'thorn': return warm & ~((R_ > 230) & (G_ < 150) & (B_ > 100))            # tan / shaded pink-brown, not snout pink
    if sub == 'leaf': return green & (G_ > 110) & (sat > .6)
    if sub == 'snout': return (R_ > G_ + 50) & (R_ > 170)
    if sub in ('fist', 'foot'): return (R_ >= G_ - 2) & (mx < 150)
    if sub == 'ball': return green | ((mx < 60))                                          # vines and the dark gaps between them
    return np.ones(len(c), bool)
def paint(Gd):
    t = time.time(); rgb, fg, bg = V.sheet()
    ok_img = ndi.binary_dilation(fg, iterations=2); img = V.bleed(rgb, fg)
    ip = np.load(V.ME + 'out/inpaint.npz')['m']
    img_coat = V.bleed(cv2.inpaint(rgb, ip.astype(np.uint8), 7, cv2.INPAINT_TELEA), fg)
    cv2.imwrite(V.ME + 'out/coat_img.png', cv2.cvtColor(img_coat, cv2.COLOR_RGB2BGR))
    names = list(Gd); cache = {}
    for vw in G.BODY_VIEWS + G.BALL_VIEWS:
        grp_ball = vw['name'].startswith('ball')
        sel = [n for n in names if (Gd[n]['grp'] == 'ball') == grp_ball]
        allv = np.concatenate([Gd[n]['v'] for n in sel]); u, v, d = G.project(allv, vw); zb = G.zbuf(u, v, d, fg.shape, 2)
        solid = np.concatenate([Gd[n]['v'] for n in sel if Gd[n]['sub'] not in ('thorn', 'leaf')]); u, v, d = G.project(solid, vw); zb2 = G.zbuf(u, v, d, fg.shape, 2)
        cache[vw['name']] = (zb, zb2)
    allcol = {}
    for n in names:
        g = Gd[n]; v = g['v']; nr = g['n']; sub = g['sub']; N = len(v)
        acc = np.zeros((N, 3), F32); ws = np.zeros(N, F32); acc2 = acc.copy(); ws2 = ws.copy()
        # the coat's colour classes (0 vine green, 1 everything warm: face, belly, brows): the drawings don't agree where the face
        # ends, so each view votes and a vertex takes only its winning class's colour (no green-tan mush)
        cacc = np.zeros((2, N, 3), F32); cws = np.zeros((2, N), F32); ix = np.arange(N)
        views = G.BALL_VIEWS if g['grp'] == 'ball' else G.BODY_VIEWS
        for vw in views:
            zb, zb2 = cache[vw['name']]
            if sub in ('coat', 'ball'): zb = zb2          # the drawn thorns are painted out: ours don't hide the coat from the drawing
            u, vv, dep = G.project(v, vw); d = G.vdir(vw)
            vis = (dep >= G.sample(zb, u, vv) - .012) & G.sample(ok_img, u, vv)
            c = G.sample(img_coat if sub in ('coat', 'ball') else img, u, vv).astype(F32)
            nd = np.clip(nr @ d, 0, 1); w0 = vis * guard(sub, c) * vw['prio']
            if sub == 'coat':
                # the drawings disagree about the face: the front view's tan face is narrower than the side view's. The eyes and
                # snout belong to the front drawing; the cheeks to the 3/4 and side drawings
                yy = (v[:, 1] > .25) * (v[:, 1] < 1.05); face = np.clip((nr[:, 2] - .42) / .2, 0, 1) * yy; core = np.clip((nr[:, 2] - .7) / .2, 0, 1) * yy
                if vw['name'] in ('side', 'sideM'): w0 = w0 * (1 - face)
                if vw['name'] in ('q1', 'q1M'): w0 = w0 * (1 - .8 * core) * (1 + .5 * face * (1 - core))
                if vw['name'] == 'front': w0 = w0 * (1 + 2 * core)
                if vw['name'] in ('q3', 'q3M', 'back'): w0 = w0 * (nr[:, 2] < .2)  # their faces/snouts are only slivers at the edge
            w = nd ** WEXP * w0; acc += c * w[:, None]; ws += w
            if sub == 'coat':
                cl = (c[:, 1] < c[:, 0] - 4).astype(int); np.add.at(cacc, (cl, ix), c * w[:, None]); np.add.at(cws, (cl, ix), w)
            w2 = nd * w0; acc2 += c * w2[:, None]; ws2 += w2
        good = ws > .02; fb = ~good & (ws2 > .05)
        col = np.zeros((N, 3), F32); col[good] = acc[good] / ws[good][:, None]; col[fb] = acc2[fb] / ws2[fb][:, None]; good |= fb
        if sub == 'coat':
            f = g['f']; i_ = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); j_ = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
            A = sp.coo_matrix((np.ones(2 * len(i_), F32), (np.r_[i_, j_], np.r_[j_, i_])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr'); deg = np.asarray(A.sum(1)).ravel()
            fw = cws[1] / np.maximum(cws.sum(0), 1e-12)
            for _ in range(4): fw = (A @ fw) / deg                     # decided by the neighbourhood, not single grain pixels
            win = (fw > .5).astype(int); wv = cws[win, ix]; okc = good & (wv > 1e-4)
            col[okc] = cacc[win, ix][okc] / wv[okc][:, None]
            g['win'] = win
        g['col'] = col; g['good'] = good
    # fill what nothing painted: from the nearest painted vertex of the same part; a part nothing painted borrows, by facing direction,
    # from the painted vertices of the other parts of its kind (a thorn's sunny upper faces and shaded lower ones stay that way)
    pool = {}
    for n in names:
        g = Gd[n]
        if g['sub'] in ('thorn', 'leaf', 'fist', 'foot') and g['good'].mean() > .3:
            pool.setdefault(g['sub'], []).append((g['n'][g['good']], g['col'][g['good']]))
    for k in pool: pool[k] = (np.concatenate([a for a, b in pool[k]]), np.concatenate([b for a, b in pool[k]]))
    for n in names:
        g = Gd[n]; good = g['good']; col = g['col']; dst = ~good; v = g['v']; nr = g['n']
        if dst.any():
            if good.mean() > .3 or g['sub'] not in pool:
                key = np.hstack([v, nr * .1]); tr = cKDTree(key[good]); _, ix = tr.query(key[dst]); col[dst] = col[good][ix]
            else:
                pn, pc = pool[g['sub']]; tr = cKDTree(pn[::7]); _, ix = tr.query(nr[dst]); col[dst] = pc[::7][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        print('%-7s %-6s painted from art %.1f%%' % (n, g['sub'], 100 * good.mean()), round(time.time() - t, 1), flush=True)
def silhouettes(Gd):
    rgb, fg, bg = V.sheet(); out = {}
    for k, i in (('front', 0), ('q1', 1), ('side', 2), ('q3', 3), ('back', 4), ('ball', 5)):
        vw = G.ALLV[k]; sel = [n for n in Gd if (Gd[n]['grp'] == 'ball') == (k == 'ball')]
        allv = np.concatenate([Gd[n]['v'] for n in sel]); u, v, d = G.project(allv, vw); m = ndi.binary_fill_holes(ndi.binary_closing(G.zbuf(u, v, d, fg.shape, 2) > -1e8, iterations=2))
        ref = V.ball_mask(fg) if k == 'ball' else V.view_mask(fg, i)
        reg = np.zeros_like(fg)
        if k == 'ball': x0, y0, x1, y1 = V.BALL_BOX; reg[y0:y1, x0:x1] = True; ref = ref & ~((np.arange(fg.shape[0])[:, None] > 792) & ~m)
        else: x0, x1 = V.VIEW_X[i]; reg[:440, x0:x1] = True
        m &= reg; out[k] = round(float((m & ref).sum() / max(1, (m | ref).sum())), 3)
    return out
if __name__ == '__main__':
    t = time.time(); Gd = load(); print('dense triangles', sum(len(g['f']) for g in Gd.values()), flush=True)
    print('dense silhouette IoU (with thorns)', silhouettes(Gd), flush=True)
    paint(Gd)
    np.savez(V.ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'n', 'col')})
    print('done', round(time.time() - t, 1))
