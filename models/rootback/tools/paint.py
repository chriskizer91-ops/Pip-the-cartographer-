# Paint the dense rootback from the two drawings: each view (and its mirror, for the unseen right side) is projected onto the vertices
# it can see (depth-tested against every part), blended by |n.d|^4, with colour guards per kind of part; what no view shows is filled
# from the nearest painted vertex of the same part. The shell is painted from a copy of the drawing with the boulders, mushrooms and
# sprigs painted out (they are separate solids now, placed once). The tree and acorns, drawn identically in both views, are painted
# straight through along the tree plane's normal (the bisector of the two cameras) from the side drawing.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G, tree as TRm
F32 = np.float32
RIG = json.load(open(V.ME + 'out/rig.json')); SUB = RIG['sub']; M = np.load(V.ME + 'out/masks.npz')
CAMSET = {'body': G.views('body'), 'head': G.views('head')}
EYE_Q = (251, 534, 27); EYE_S = (876, 553, 27)        # drawn eye centres and radii (3/4 drawing: the near, left eye)
def smooth_normals(v, f, iters):
    n = G.vnormals(v, f); N = len(v)
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(2 * len(i), F32), (np.r_[i, j], np.r_[j, i])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(F32)
def load():
    d = np.load(V.ME + 'out/dense.npz'); Gd = {}
    for n in RIG['parts']:
        v = d[n + '_v']; f = d[n + '_f']; sub = SUB[d[n + '_s'][0]]
        nr = smooth_normals(v, f, 12) if sub in ('coat', 'head', 'tree') else d[n + '_n']
        Gd[n] = dict(v=v, f=f, n=nr, sub=sub, grp=RIG['parts'][n])
    return Gd
def guard(sub, c):
    R_, G_, B_ = c[:, 0], c[:, 1], c[:, 2]; mx = c.max(1); mn = c.min(1); sat = (mx - mn) / np.maximum(mx, 1)
    bgc = np.abs(c - np.array([230, 181, 131], F32)).max(1) < 22                     # the sheet's background colour (bled past the outline)
    if sub in ('rock', 'nail', 'shroom', 'sprig'): return guard0(sub, c, R_, G_, B_, mx, sat) & ~bgc & (mx > 70)
    return guard0(sub, c, R_, G_, B_, mx, sat)
def guard0(sub, c, R_, G_, B_, mx, sat):
    # the sheet is warm throughout: its "grey" stone is about 50% saturated, the cream nails 60%, the bark, moss and shell 80-90%
    if sub == 'nail': return (mx > 150) & (sat < .7)
    if sub == 'leg': return ~((mx > 175) & (sat < .68))
    if sub == 'rock': return (sat < .64) | (G_ > R_ - 5)
    if sub == 'shroom': return (R_ > G_ + 15) & (mx > 110)
    if sub == 'sprig': return G_ >= R_ - 12
    return np.ones(len(c), bool)
def camset(g): return CAMSET['head' if g['grp'] == 'head' else 'body']
def item_mask(Gd, vw, shape):
    """drawing pixels covered by the shell's items (boulders, mushrooms, sprigs) as placed, grown a little, plus grey stone on the shell"""
    m = np.zeros(shape, bool)
    for n, g in Gd.items():
        if g['sub'] in ('rock', 'shroom', 'sprig'):
            u, v, d = G.project(g['v'][::3], vw); ok = (u >= 0) & (u < shape[1]) & (v >= 0) & (v < shape[0]); m[v[ok].astype(int), u[ok].astype(int)] = True
    m = ndi.binary_dilation(ndi.binary_closing(m, iterations=2), iterations=5)
    return m
if __name__ == '__main__':
    t = time.time(); Gd = load(); print('dense triangles', sum(len(g['f']) for g in Gd.values()), flush=True)
    rgb, fg, bg = V.sheet(); H_, S_, Vv = V.hsv(rgb); img = V.bleed(rgb, fg); okimg = ndi.binary_dilation(fg, iterations=2)
    body = M['body_q'] | M['body_s']; headp = M['head_q'] | M['head_s']
    grey = body & ~ndi.binary_dilation(headp, iterations=4) & (S_ < .6) & (Vv > .3) & (np.arange(fg.shape[0])[:, None] < 600); grey = ndi.binary_opening(grey, iterations=2)
    ipm = grey.copy()
    for vw in CAMSET['body'][::2]: ipm |= item_mask(Gd, vw, fg.shape) & body
    ipm &= ~ndi.binary_dilation(headp, iterations=2)
    img_coat = V.bleed(cv2.inpaint(rgb, ipm.astype(np.uint8), 9, cv2.INPAINT_TELEA), fg); cv2.imwrite(V.ME + 'out/coat_img.png', cv2.cvtColor(img_coat, cv2.COLOR_RGB2BGR))
    # the head: the two drawings put the eye ~0.8 units apart on the 3D head. Both eye patches are moved (on copies of the drawing) to one
    # 3D spot: the head surface nearest the midpoint of where each drawing's eye lands; mirrored, the same spot is where the 3/4 drawing
    # draws the far eye. Each patch moves 20-45 px.
    hv = Gd['head']['v']; hq, hs = G.views('head')[0], G.views('head')[2]
    def hit(vw, u0, v0):
        u, vv, d = G.project(hv, vw); sel = np.hypot(u - u0, vv - v0) < 2.5; return hv[np.nonzero(sel)[0][np.argmax(d[sel])]]
    E = (hit(hq, *EYE_Q[:2]) + hit(hs, *EYE_S[:2])) / 2; E = hv[cKDTree(hv).query(E)[1]]
    def move_eye(src, c0, r, vw):
        u, vv, _ = G.project(E[None], vw); c1 = (int(round(float(u[0]))), int(round(float(vv[0]))))
        m0 = np.zeros(fg.shape, np.uint8); cv2.circle(m0, c0, r + 3, 1, -1); out = cv2.inpaint(src, m0, 9, cv2.INPAINT_TELEA)
        yy, xx = np.mgrid[-r - 4:r + 5, -r - 4:r + 5]; a = np.clip((r + 2 - np.hypot(xx, yy)) / 4, 0, 1)[..., None]
        patch = src[c0[1] - r - 4:c0[1] + r + 5, c0[0] - r - 4:c0[0] + r + 5].astype(F32); dst = out[c1[1] - r - 4:c1[1] + r + 5, c1[0] - r - 4:c1[0] + r + 5].astype(F32)
        out[c1[1] - r - 4:c1[1] + r + 5, c1[0] - r - 4:c1[0] + r + 5] = (patch * a + dst * (1 - a)).astype(np.uint8); return out, c1
    img_head, cq = move_eye(rgb, EYE_Q[:2], EYE_Q[2], hq); img_head, cs = move_eye(img_head, EYE_S[:2], EYE_S[2], hs)
    img_head = V.bleed(img_head, fg); print('eye at', E.round(2), '3/4 patch', EYE_Q[:2], '->', cq, ' side patch', EYE_S[:2], '->', cs, flush=True)
    # z-buffers: every part in each camera set
    names = list(Gd); ZB = {}
    allv = np.concatenate([Gd[n]['v'] for n in names])
    for cs, vws in CAMSET.items():
        for vw in vws: u, v, d = G.project(allv, vw); ZB[cs, vw['name']] = G.zbuf(u, v, d, fg.shape, 2)
    del allv
    # tree: straight through along the plane normal, from the side drawing (bled out from the tree's own pixels only)
    T = M['tree_s']; ac = np.zeros_like(T)
    for u, v, hw, hh in TRm.ACORNS: cv2.ellipse(ac.view(np.uint8), (u, v - 4), (hw + 3, hh + 9), 0, 0, 360, 1, -1)
    img_tree = V.bleed(rgb, T & ~ac, 1); img_ac = V.bleed(rgb, ac & fg, 1)
    Nn = np.array(json.load(open(V.ME + 'out/tree.json'))['N'], F32)
    for n in names:
        g = Gd[n]; v = g['v']; nr = g['n']; sub = g['sub']; N = len(v)
        if sub in ('tree', 'acorn'):
            vw = G.mk('side', 'side', pitch=0.); p = v - np.outer(v @ Nn - TRm.X0 * Nn[0], Nn)   # onto the plane
            u, vv, _ = G.project(p, vw); g['col'] = G.sample(img_tree if sub == 'tree' else img_ac, u, vv).astype(F32); g['good'] = np.ones(N, bool)
            continue
        acc = np.zeros((N, 3), F32); ws = np.zeros(N, F32); acc2 = acc.copy(); ws2 = ws.copy(); cs = 'head' if g['grp'] == 'head' else 'body'
        wexp = 8 if sub == 'head' else 4
        for vw in CAMSET[cs]:
            zb = ZB[cs, vw['name']]; u, vv, dep = G.project(v, vw); d = G.vdir(vw)
            vis = (dep >= G.sample(zb, u, vv) - .03) & G.sample(okimg, u, vv)
            c = G.sample(img_coat if sub == 'coat' else img_head if sub == 'head' else img, u, vv).astype(F32)
            nd = np.clip(nr @ d, 0, 1); w0 = vis * guard(sub, c) * vw['prio']
            if sub == 'head':
                # the 3/4 drawing hangs the shell's hood over the head's top: no orange plate colour on the head above the eyes
                hsv_ = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32)
                w0 = w0 * ~((v[:, 1] > 3.18) & (hsv_[:, 1] > 185) & (hsv_[:, 0] * 360 / 256 < 40) & (hsv_[:, 0] * 360 / 256 > 12))
            if sub == 'head' and vw['src'] == 'q':
                # the face: the 3/4 drawing's own left half (its big frontal left eye) and that half mirrored; its foreshortened right eye is not used
                sx = v[:, 0] * vw['m']; w0 = w0 * np.clip((sx + .25) / .3, 0, 1)
            w = nd ** wexp * w0; acc += c * w[:, None]; ws += w; w2 = nd * w0; acc2 += c * w2[:, None]; ws2 += w2
        good = ws > .02; fb = ~good & (ws2 > .05)
        col = np.zeros((N, 3), F32); col[good] = acc[good] / ws[good][:, None]; col[fb] = acc2[fb] / ws2[fb][:, None]; good |= fb
        g['col'] = col; g['good'] = good
    pool = {}
    for n in names:
        g = Gd[n]
        if g['good'].mean() > (.35 if g['sub'] == 'rock' else .3): pool.setdefault(g['sub'], []).append((g['n'][g['good']], g['col'][g['good']]))
    for k in pool: pool[k] = (np.concatenate([a for a, b in pool[k]]), np.concatenate([b for a, b in pool[k]]))
    for n in names:
        g = Gd[n]; good = g['good']; col = g['col']; dst = ~good; v = g['v']; nr = g['n']
        if dst.any():
            thr = .35 if g['sub'] == 'rock' else .3                       # a boulder the drawings barely show borrows from the well-painted ones
            if (good.mean() > thr or g['sub'] not in pool) and good.sum() > 20:
                key = np.hstack([v, nr * .15]); tr = cKDTree(key[good][::2]); _, ix = tr.query(key[dst]); col[dst] = col[good][::2][ix]
            else:
                pn, pc = pool.get(g['sub'], pool['leg' if g['sub'] == 'nail' else 'coat'])
                if g['sub'] == 'rock': dst = np.ones(len(v), bool)        # the whole boulder, so it reads as one stone
                tr = cKDTree(pn[::5]); _, ix = tr.query(nr[dst]); col[dst] = pc[::5][ix]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8)
        if not n[-2:-1] == 'n' or n.endswith('n0'): print('%-9s %-6s painted from art %.1f%%' % (n, g['sub'], 100 * good.mean()), flush=True)
    np.savez(V.ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in Gd.items() for k in ('v', 'f', 'n', 'col')})
    print('done', round(time.time() - t, 1))
