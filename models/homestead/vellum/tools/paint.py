# Paint the dense Aunt Vellum from the C4 sheet. Every view (front, 3/4 front, side, 3/4 back, back; side and 3/4 views also mirrored for
# her right side) is projected onto the vertices it can see (depth-tested), weighted by |n.d|^4. Each part only takes pixels that lie
# inside its own outline as the model sees it in that view (a part-ID render, eroded a little) and that pass its colour guard; mirrored
# views only give a part what the un-mirrored drawing shows of its twin at that spot. The face comes from the front drawing with the
# drawn glasses retouched out (the glasses are their own gold solid); the other views' drawn eyes are retouched out too.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32; WEXP = 4
RIG = json.load(open(V.D + 'out/rig.json')); PIECES = list(RIG['pieces'])
ARTP = PIECES
# which views each piece may take (default: all). Mirrored views (…M) show Vellum's right side using the drawing of her left side; a texel
# from a mirrored view is only taken where the un-mirrored drawing shows the matching part there (so the scroll and satchel drawn over her
# left wing never land on the right wing).
MIRROR = {'wingL': 'wingR', 'wingR': 'wingL', 'legL': 'legR', 'legR': 'legL', 'rivetL': 'rivetR', 'rivetR': 'rivetL'}
ALLOW = {'glasses': {'front', 'q1', 'side'}, 'brooch': {'front', 'q1'}, 'bagstud': {'front', 'q1', 'side'}, 'strap': {'front', 'q1'},
         'scroll': {'front', 'q1', 'side', 'q3', 'back'}, 'cord': {'front', 'q1', 'side'}, 'bag': {'front', 'q1', 'side', 'q3'},
         'rivetL': {'front', 'q1', 'side'}, 'rivetR': {'front', 'sideM'}}
def pid_of(piece, sub):
    if RIG['pieces'][piece]['kind'] == 'field': return piece + ':' + sub
    return piece
ERODE = {'brooch': 1, 'strap': 1, 'glasses': 0, 'cord': 0, 'bagstud': 0, 'rivetL': 0, 'rivetR': 0, 'fringe': 1}
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
def guard(kind, c, view):
    H, S, Vv = hsv_n(c)
    teal = (H > 95) & (H < 215) & (S > .1)
    purple = ((H > 230) | (H < 5)) & (S > .08) & (Vv < .75)
    leather = (H > 8) & (H < 30) & (S > .55) & (Vv < .5)
    gold = (H > 26) & (H < 55) & (S > .45) & (Vv > .55)
    red = ((H < 20) | (H > 345)) & (S > .55) & (Vv < .75)
    cream = (S < .55) & (Vv > .72) & (H > 20) & (H < 60)
    if kind in ('shawl', 'fringe'): return teal | cream
    if kind in ('glasses', 'brooch', 'bagstud', 'rivetL', 'rivetR'): return gold | ((H > 20) & (H < 60) & (S > .3) & (Vv > .7)) | (teal & (kind == 'brooch'))
    if kind == 'cord': return red | ((H < 25) & (S > .6) & (Vv < .6))
    if kind == 'scroll': return (H > 18) & (H < 50) & (Vv > .45) & ~teal & ~purple & ~red & ~leather
    if kind in ('bag', 'strap'): return (H > 5) & (H < 35) & (Vv < .62) & (S > .4)
    if kind.endswith(':boot'): return ((H > 5) & (H < 35) & (Vv < .6)) | gold
    if kind.startswith('head'): return ~teal & ~leather
    if kind.startswith('wing'): return ~teal & ~leather & ~red & ((Vv > .5) | purple)
    if kind.startswith('torso'):
        ok = ~teal & ~purple & ~red & ~(leather & (Vv < .42)) & (Vv > .5)
        if view not in ('front', 'q1'): ok &= (H > 12) & (H < 50)          # the back / side: only the drawn cream and orange feathers
        return ok
    if kind.endswith(':leg'): return ~teal & ~purple & ~(leather & (Vv < .45))
    return np.ones(len(c), bool)
_teal = lambda H, S, V: (H > 95) & (H < 215) & (S > .1)
_cream = lambda H, S, V: (S < .55) & (V > .72) & (H > 20) & (H < 60)
_leather = lambda H, S, V: (H > 5) & (H < 35) & (V < .62) & (S > .4)
_gold = lambda H, S, V: (H > 22) & (H < 58) & (S > .35) & (V > .55)
CLEAN = {'shawl': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: _teal(H, S, V) | _cream(H, S, V)),
         'fringe': (lambda v, n: np.ones(len(v), bool), _teal),
         'bag': (lambda v, n: np.ones(len(v), bool), _leather), 'strap': (lambda v, n: np.ones(len(v), bool), _leather),
         'glasses': (lambda v, n: np.ones(len(v), bool), _gold), 'bagstud': (lambda v, n: np.ones(len(v), bool), _gold),
         'rivetL': (lambda v, n: np.ones(len(v), bool), _gold), 'rivetR': (lambda v, n: np.ones(len(v), bool), _gold),
         'wingL:wing': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (V > .5) | ((((H > 230) | (H < 5)) & (S > .08)))),
         'wingR:wing': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (V > .5) | ((((H > 230) | (H < 5)) & (S > .08)))),
         'torso:torso': (lambda v, n: (n[:, 2] < .2) | (v[:, 1] > 1.35), lambda H, S, V: (V > .5) & (H > 12) & (H < 50)),
         'torso:tail': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (V > .55) & (H > 12) & (H < 50)),
         'legL:boot': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (H > 5) & (H < 35) & (V < .62)),
         'legR:boot': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (H > 5) & (H < 35) & (V < .62))}
FALLBACK = {'glasses': (226, 160, 60), 'brooch': (226, 160, 60), 'bagstud': (226, 160, 60), 'rivetL': (226, 160, 60), 'rivetR': (226, 160, 60),
            'cord': (150, 50, 25), 'strap': (110, 56, 26), 'bag': (110, 58, 30), 'fringe': (88, 134, 118)}
# drawn eyes / brows outside the front view (they would double the face), and the drawn glasses on the front view's face (the glasses are
# their own gold wire solid in front of it)
RETOUCH = {'front': [], 'side': [[(1040, 160), (1080, 160), (1080, 218), (1040, 218)], [(1032, 140), (1082, 140), (1082, 160), (1032, 160)]],
           'q1': [[(578, 160), (612, 160), (614, 212), (578, 212)], [(644, 158), (690, 158), (692, 214), (644, 214)],
                  [(572, 138), (612, 138), (612, 160), (572, 160)], [(640, 136), (696, 136), (696, 158), (640, 158)]]}
BEAK_F = [(236, 198), (272, 198), (262, 236), (254, 242), (246, 236)]
def smooth_normals(v, f, iters):
    n = R.vnormals(v, f); N = len(v)
    ii = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); jj = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(2 * len(ii), F32), (np.r_[ii, jj], np.r_[jj, ii])), shape=(N, N)).tocsr(); A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(F32)
def load_dense():
    d = np.load(V.D + 'out/dense.npz'); G = {}
    for n in PIECES:
        v = d[n + '_v']; f = d[n + '_f']; kind = RIG['pieces'][n]['kind']
        nr = smooth_normals(v, f, 8 if n == 'head' else 4) if kind == 'field' else d[n + '_n']
        G[n] = dict(v=v, f=f, n=nr, sub=d[n + '_s'])
        G[n]['pid'] = np.array([pid_of(n, s) for s in G[n]['sub']]) if kind == 'field' else np.full(len(v), pid_of(n, str(d[n + '_s'][0])))
    return G
def rot(yaw): return R.rot_y(-yaw)
def project(p, vw):
    q = (p * np.array([vw['m'], 1, 1], F32)) @ rot(vw['yaw']).T
    return vw['cx'] + q[:, 0] * V.S, V.GY - q[:, 1] * V.S, q[:, 2]
def vdir(vw):
    d = rot(vw['yaw']).T @ np.array([0, 0, 1.], F32); return (d * np.array([vw['m'], 1, 1], F32)).astype(F32)
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def idmap(u, v, depth, ids, zb, shape, k=2):
    H, Wd = shape; out = np.full(H * Wd, -1, np.int32); zf = zb.ravel()
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            pix = vi[ok] * Wd + ui[ok]; top = depth[ok] >= zf[pix] - 1e-6; out[pix[top]] = ids[ok][top]
    return out.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def sil(allv, vw, shape):
    u, v, d = project(allv, vw); zb = zbuf(u, v, d, shape, 2); return ndi.binary_fill_holes(ndi.binary_closing(zb > -1e8, iterations=2))
def ref_mask(fg, i):
    x0, x1 = V.VIEW_X[i]; m = np.zeros_like(fg); m[:, x0:x1] = fg[:, x0:x1]; return m
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def fit_views(allv, fg):
    """front, side and back are fixed by construction; find the camera angle and centre column of the two three-quarter views"""
    sub = allv[::6]; out = {}
    def best(i, yaws, cxs):
        ref = ref_mask(fg, i); bb = None
        for yaw in yaws:
            u, v, d = project(sub, dict(yaw=yaw, cx=0, m=1))
            for cx in cxs:
                zb = zbuf(u + cx, v, d, fg.shape, 3); s = ndi.binary_fill_holes(ndi.binary_closing(zb > -1e8, iterations=2)); sc = iou(s, ref)
                if bb is None or sc > bb[0]: bb = (sc, float(yaw), float(cx))
        return bb
    for k, i, rng_ in (('q1', 1, (.35, 1.05)), ('q3', 3, (2.05, 2.8))):
        x0, x1 = V.VIEW_X[i]; c0 = (x0 + x1) / 2
        sc, yaw, cx = best(i, np.linspace(*rng_, 8), np.arange(c0 - 50, c0 + 51, 5))
        sc, yaw, cx = best(i, np.linspace(yaw - .07, yaw + .07, 8), np.arange(cx - 6, cx + 7, 1.5))
        out[k] = [yaw, cx, sc]; print('fit', k, 'yaw %.3f cx %.1f IoU %.3f' % (yaw, cx, sc), flush=True)
    return out
def make_views(fits):
    f, s, b = dict(yaw=0., cx=V.FCX), dict(yaw=np.pi / 2, cx=V.SCZ), dict(yaw=np.pi, cx=V.BCX)
    q1 = dict(yaw=fits['q1'][0], cx=fits['q1'][1]); q3 = dict(yaw=fits['q3'][0], cx=fits['q3'][1]); L = []
    for name, base, m, prio, src in (('front', f, 1, 1.0, 'front'), ('back', b, 1, 1.0, 'back'), ('side', s, 1, 1.0, 'side'), ('sideM', s, -1, .9, 'side'),
                                     ('q1', q1, 1, .5, 'q1'), ('q1M', q1, -1, .4, 'q1'), ('q3', q3, 1, .5, 'q3'), ('q3M', q3, -1, .4, 'q3')):
        L.append(dict(name=name, yaw=base['yaw'], cx=base['cx'], m=m, prio=prio, src=src))
    return L
def retouched(rgb, src):
    img = rgb.copy(); m = np.zeros(rgb.shape[:2], np.uint8)
    if src in RETOUCH:
        for pts in RETOUCH[src]: cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    if src == 'front':
        H, S, Vv = hsv_n(rgb.reshape(-1, 3).astype(F32)); g = ((H > 28) & (H < 52) & (S > .55) & (Vv > .55)).reshape(rgb.shape[:2])
        box = np.zeros_like(g); box[182:242, 140:370] = True; bk = np.zeros(rgb.shape[:2], np.uint8); cv2.fillPoly(bk, [np.array(BEAK_F, np.int32)], 1)
        g &= box & ~bk.astype(bool); m |= ndi.binary_dilation(g, iterations=1).astype(np.uint8)
    if m.any(): img = cv2.inpaint(img, m, 4, cv2.INPAINT_TELEA)
    return img
def paint(G, views):
    rgb, fg, _ = V.sheet(); okfg = ndi.binary_dilation(fg, iterations=2)
    img0 = V.bleed(rgb, fg); imgR = {s: V.bleed(retouched(rgb, s), fg) for s in RETOUCH}
    names = ARTP; allv = np.concatenate([G[n]['v'] for n in names]); allpid = np.concatenate([G[n]['pid'] for n in names])
    PIDS = sorted(set(allpid)); pidx = {p: i for i, p in enumerate(PIDS)}; allid = np.array([pidx[p] for p in allpid], np.int32)
    VW = {}
    for vw in views:
        u, v, d = project(allv, vw); zb = zbuf(u, v, d, fg.shape, 2); im = idmap(u, v, d, allid, zb, fg.shape, 2)
        inter = np.full(fg.shape, -1, np.int32)
        for p, i in pidx.items():
            mk = im == i
            if not mk.any(): continue
            e = ERODE.get(p, 2); mk = ndi.binary_erosion(mk, iterations=e) if e else mk; inter[mk] = i
        VW[vw['name']] = dict(zb=zb, inter=inter)
    stats = {}
    for n in names:
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        my = np.array([pidx[p] for p in g['pid']], np.int32); kinds = np.unique(g['pid'])
        for vw in views:
            if n in ALLOW and vw['name'] not in ALLOW[n]: continue
            pal = np.ones(N, bool)
            for p in kinds:
                if p in ALLOW and vw['name'] not in ALLOW[p]: pal[g['pid'] == p] = False
            if not pal.any(): continue
            u, vv, dep = project(v, vw); X = VW[vw['name']]
            vis = dep >= sample(X['zb'], u, vv) - .02
            w = np.clip(nr @ vdir(vw), 0, 1) ** WEXP * vw['prio'] * vis * (sample(X['inter'], u, vv) == my) * sample(okfg, u, vv)
            w = w * pal
            if vw['m'] < 0:      # mirrored: only where the un-mirrored drawing shows the matching part
                twin = np.array([pidx.get(MIRROR.get(n, n) + p[len(n):], -2) for p in g['pid']], np.int32)
                w = w * (sample(VW[vw['name'][:-1]]['inter'], u, vv) == twin)
            if n == 'torso' and vw['name'] != 'back': w = w * np.clip((nr[:, 2] + .35) / .3, 0, 1)    # the back and tail: the back drawing only
            if n != 'head':      # the straight views win on what faces them (the 3/4 views fill in between: they misregister more)
                if vw['name'] == 'front': w = w * (1 + 8 * np.clip((nr[:, 2] - .3) / .3, 0, 1))
                if vw['name'] == 'back': w = w * (1 + 8 * np.clip((-nr[:, 2] - .3) / .3, 0, 1))
            img = imgR[vw['src']] if (n == 'head' and vw['src'] in imgR) else img0
            c = sample(img, u, vv).astype(F32)
            if n == 'head':
                if vw['name'] == 'front':      # the face: the front drawing wins outright on everything that faces forward
                    a = np.clip((nr[:, 2] - .5) / .25, 0, 1); w = w * (1 + 60 * a)
                elif vw['src'] in ('q1', 'q3'): w = w * np.clip((.5 - nr[:, 2]) / .3, 0, 1)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard(p, c[sel], vw['src'])
            if n.startswith('wing'):     # purple ink only on the lower wing (the drawn tips and the spots just above them)
                Hc, Sc, Vc = hsv_n(c); pur = ((Hc > 230) | (Hc < 5)) & (Sc > .08) & (Vc < .75); w = w * ~(pur & (v[:, 1] > 1.08))
            acc += c * w[:, None]; wsum += w
        good = wsum > 1e-4
        col = np.zeros((N, 3), F32); col[good] = acc[good] / wsum[good][:, None]
        for p in kinds:
            m = g['pid'] == p; src = m & good; dst = m & ~good
            if not dst.any(): continue
            if not src.any(): col[dst] = FALLBACK.get(p, (128, 128, 128)); continue
            si = np.nonzero(src)[0]; di = np.nonzero(dst)[0]; tr = cKDTree(v[si]); kk = min(24, len(si)); _, j = tr.query(v[di], k=kk)
            if kk == 1: j = j[:, None]
            dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .5, 1); pick[~(dots > .5).any(1)] = 0
            col[di] = col[si[j[np.arange(len(di)), pick]]]
        # palette clean-up: in these regions only the colours the art gives that part are kept; any stray texel (a neighbouring part's colour
        # caught by a view that disagrees) takes the nearest vertex of an allowed colour facing the same way
        for p_, (region, allowed) in CLEAN.items():
            pk = 'torso:torso' if p_ == 'torso:back' else p_
            if not (pk == n or pk in kinds): continue
            msk = (g['pid'] == pk) if pk in kinds else np.ones(N, bool)
            Hh, Ss, Vh = hsv_n(col); okc = allowed(Hh, Ss, Vh) & good; reg = msk & region(v, nr)
            si = np.nonzero(msk & okc)[0]; di = np.nonzero(reg & ~okc)[0]
            if len(si) and len(di):
                tr = cKDTree(v[si]); _, j = tr.query(v[di], k=16); dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .6, 1)
                col[di] = col[si[j[np.arange(len(di)), pick]]]
            print('%s clean-up: %d texels' % (p_, len(di)))
        # what no drawing shows was copied from the nearest painted vertex: give it a soft light-from-above so it isn't one flat tone
        fill = ~good; Ld = np.array([.3, .62, .72], F32); Ld /= np.linalg.norm(Ld)
        a0, a1 = .86, .2
        col[fill] *= np.clip(a0 + a1 * (nr[fill] @ Ld), .7, 1.06)[:, None]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-8s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
def paint_glasses(G):
    """the gold wire takes the drawn rims' own pixels: each vertex, seen from the front, takes the nearest pixel of the drawn gold glasses"""
    rgb = V.sheet()[0]; H, S, Vv = hsv_n(rgb.reshape(-1, 3).astype(F32)); gm = ((H > 28) & (H < 52) & (S > .55) & (Vv > .55)).reshape(rgb.shape[:2])
    box = np.zeros_like(gm); box[182:242, 140:370] = True; bk = np.zeros(rgb.shape[:2], np.uint8); cv2.fillPoly(bk, [np.array(BEAK_F, np.int32)], 1)
    gm &= box & ~bk.astype(bool); _, ind = ndi.distance_transform_edt(~gm, return_indices=True)
    g = G['glasses']; u, vv, _ = project(g['v'], dict(yaw=0., cx=V.FCX, m=1)); ui = np.clip(np.round(u).astype(int), 0, rgb.shape[1] - 1); vi = np.clip(np.round(vv).astype(int), 0, rgb.shape[0] - 1)
    g['col'] = rgb[ind[0][vi, ui], ind[1][vi, ui]]; g['painted'] = np.ones(len(u), bool)
# the drawn scroll and its red tie, traced per view (sheet pixels); the scroll and cord take the colour of the nearest drawn pixel of their
# own part (so a few pixels of misregistration never pull in the wing, shawl or background)
SCROLL_D = {'front': [(345, 262), (385, 255), (422, 268), (421, 300), (398, 345), (374, 400), (366, 472), (322, 472), (316, 400), (334, 330), (339, 290)],
            'side': [(1028, 286), (1062, 277), (1101, 282), (1100, 302), (1094, 356), (1044, 362), (1034, 300)],
            'back': [(1768, 302), (1800, 284), (1840, 292), (1840, 332), (1800, 348), (1770, 332)]}
def paint_snap(G, views):
    rgb, fg, _ = V.sheet(); H, S, Vv = hsv_n(rgb.reshape(-1, 3).astype(F32)); H = H.reshape(fg.shape); S = S.reshape(fg.shape); Vv = Vv.reshape(fg.shape)
    allv = np.concatenate([G[n]['v'] for n in ARTP]); red = ((H < 22) | (H > 345)) & (S > .5) & (Vv < .8) & (Vv > .2)
    parch = (H > 15) & (H < 50) & (Vv > .5) & (S < .8)
    for n, kinds in (('scroll', ('front', 'side', 'back')), ('cord', ('front', 'side'))):
        g = G[n]; v = g['v']; nr = g['n']; acc = np.zeros((len(v), 3), F32); ws = np.zeros(len(v), F32)
        for k in kinds:
            vw = [x for x in views if x['name'] == k][0]
            poly = V.poly(fg.shape, SCROLL_D[k]) & fg
            if n == 'cord': mk = ndi.binary_dilation(poly, iterations=3) & red
            else: mk = poly & parch & ~red
            if not mk.any(): continue
            dist, ind = ndi.distance_transform_edt(~mk, return_indices=True)
            u, vv, dep = project(allv, vw); zb = zbuf(u, vv, dep, fg.shape, 2)
            u, vv, dep = project(v, vw); ui = np.clip(np.round(u).astype(int), 0, fg.shape[1] - 1); vi = np.clip(np.round(vv).astype(int), 0, fg.shape[0] - 1)
            vis = dep >= zb[vi, ui] - .03
            w = np.clip(nr @ vdir(vw), 0, 1) ** 2 * (dist[vi, ui] < (40 if n == 'cord' else 16)) * (vis | (n == 'scroll'))
            acc += rgb[ind[0][vi, ui], ind[1][vi, ui]].astype(F32) * w[:, None]; ws += w
        good = ws > 1e-4; col = np.zeros((len(v), 3), F32); col[good] = acc[good] / ws[good][:, None]
        if good.any() and (~good).any():
            si = np.nonzero(good)[0]; di = np.nonzero(~good)[0]; _, j = cKDTree(v[si]).query(v[di], k=1); col[di] = col[si[j]]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good; print('%-8s painted from its drawn pixels %.1f%%' % (n, 100 * good.mean()))
def paint_studs(G):
    """the boot studs take the drawn studs' own gold pixels (front view: nearest gold pixel inside a box round each drawn stud)"""
    rgb = V.sheet()[0]; H, S, Vv = hsv_n(rgb.reshape(-1, 3).astype(F32)); gold = ((H > 25) & (H < 58) & (S > .4) & (Vv > .45)).reshape(rgb.shape[:2])
    for n, (x0, y0, x1, y1) in (('rivetR', (138, 580, 162, 612)), ('rivetL', (332, 580, 358, 612))):
        m = np.zeros_like(gold); m[y0:y1, x0:x1] = gold[y0:y1, x0:x1]
        if not m.any(): continue
        _, ind = ndi.distance_transform_edt(~m, return_indices=True); g = G[n]; u, vv, _ = project(g['v'], dict(yaw=0., cx=V.FCX, m=1))
        ui = np.clip(np.round(u).astype(int), 0, rgb.shape[1] - 1); vi = np.clip(np.round(vv).astype(int), 0, rgb.shape[0] - 1)
        g['col'] = rgb[ind[0][vi, ui], ind[1][vi, ui]]; g['painted'] = np.ones(len(u), bool)
def turn(G, path, fits):
    allv = np.concatenate([G[n]['v'] for n in ARTP]); allc = np.concatenate([G[n]['col'] for n in ARTP])
    yaws = [0, fits['q1'][0], np.pi / 2, fits['q3'][0], np.pi]; cxs = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
    cy = 1.5; Hh, Ww = 640, 440
    ims = [R.splat(allv, allc, y, ppu=V.S, size=(Hh, Ww), center=(0, cy), k=2)[0] for y in yaws]
    rgb = np.pad(V.sheet()[0], ((300, 300), (300, 300), (0, 0)), mode='edge'); v0 = int(V.GY - cy * V.S - Hh / 2) + 300
    ref = np.hstack([rgb[v0:v0 + Hh, int(cx - Ww / 2) + 300:int(cx - Ww / 2) + 300 + Ww] for cx in cxs])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(ims), ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, round(time.time() - t, 1), flush=True)
    rgb, fg, _ = V.sheet(); allv = np.concatenate([G[n]['v'] for n in ARTP])
    fits = fit_views(allv, fg); views = make_views(fits); ious = {}
    for nm, i in (('front', 0), ('q1', 1), ('side', 2), ('q3', 3), ('back', 4)):
        vw = [x for x in views if x['name'] == nm][0]; ious[nm] = round(iou(sil(allv, vw, fg.shape), ref_mask(fg, i)), 3)
    print('silhouette IoU', ious, flush=True)
    json.dump({'q1': fits['q1'], 'q3': fits['q3'], 'iou': ious}, open(V.D + 'out/fits.json', 'w'), indent=1)
    stats = paint(G, views); paint_glasses(G); paint_snap(G, views); paint_studs(G)
    turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': fits, 'iou': ious, 'dense_tris': dense, 'painted': stats}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'f', 'col', 'n')})
    print('done', round(time.time() - t, 1))
