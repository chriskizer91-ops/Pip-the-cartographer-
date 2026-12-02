# Paint the dense cottage from the four drawings: every dense vertex is projected into each drawing that faces it (depth-tested against
# the game shapes), the drawings are blended by |n.d|^4, and each part only takes colours that can belong to it (protos.py: the wall
# takes the stone colours, the thatch the straw, moss and flower colours, the door the teal, brass and dark...): a part's own colours are
# spread outward from where the drawing shows them, so a part seen side-on never picks up the background or a neighbour's colour,
# and a drawn fern in front of the wall never paints the wall green (the wall there is filled from the stones around it).
# Surfaces no drawing shows (the wall and thatch on the -x side, undersides) are filled from the nearest painted point of the same
# part, larger areas from a clean patch of the same drawn material laid in the face's own plane. The room behind the big window and
# the map table take every colour, from the front and three-quarter drawings only (they are only seen through the window).
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, protos as PR
ME = V.ME; WEXP = 4
CAMS = json.load(open(ME + 'out/cams.json')); RIG = json.load(open(ME + 'out/rig.json'))
PRIO = {'front': 1.0, 'side': .9, 'back': .9, 'q': .7}
ALLOW = {'stone': ('stone', 'palestone', 'paper', 'rope', 'iron'), 'thatch': ('thatch', 'glass', 'leaf', 'flower', 'wood', 'gold'), 'wood': ('wood', 'iron', 'gold', 'thatch'),
         'brick': ('brick', 'wood', 'iron', 'thatch'), 'teal': ('teal', 'iron', 'gold', 'glass'), 'paper': ('paper', 'palestone', 'rope', 'brick', 'teal', 'stone', 'thatch'),
         'rope': ('rope', 'paper', 'palestone', 'thatch', 'wood', 'gold'), 'iron': ('iron', 'wood'), 'glass': ('glass', 'thatch', 'gold', 'paper'),
         'interior': tuple(PR.NAMES), 'backglass': tuple(PR.NAMES), 'map': tuple(PR.NAMES), 'leaf': ('leaf', 'iron'), 'flower': ('flower', 'gold', 'glass', 'brick')}
ONLY = {'interior': ('front',), 'backglass': ('back',), 'map': ('front',), 'teal_door': ('front', 'q')}
FIXED = {'doorway': (34, 26, 22), 'winglass': (255, 206, 110)}
WEXPK = {'stone': 8}
THIN = ('rope', 'cloth', 'pegs', 'post', 'postbase', 'lantern', 'bracket', 'crate', 'scrolls', 'rocks')
SWATCH = {'stone': (1290, 295, 1328, 365), 'thatch': (1255, 205, 1320, 240), 'wood': (690, 280, 712, 370)}
def zbuffer(L, proj, shape):
    """exact depth of the game shapes per picture pixel (max depth = nearest)"""
    H, W = shape; zb = np.full((H, W), -1e9, np.float32)
    for n in L['names']:
        if L['meta'][n]['piece'] == 'glass': continue          # the window pane is see-through
        v = L[n + '_v']; f = L[n + '_f']; u, vv, d = proj(v)
        for t in f:
            A = np.array((u[t[0]], vv[t[0]])); B = np.array((u[t[1]], vv[t[1]])); C = np.array((u[t[2]], vv[t[2]]))
            x0 = max(int(np.floor(min(A[0], B[0], C[0]))), 0); x1 = min(int(np.ceil(max(A[0], B[0], C[0]))), W - 1)
            y0 = max(int(np.floor(min(A[1], B[1], C[1]))), 0); y1 = min(int(np.ceil(max(A[1], B[1], C[1]))), H - 1)
            if x1 < x0 or y1 < y0: continue
            den = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(den) < 1e-9: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            l0 = ((B[1] - C[1]) * (xs - C[0]) + (C[0] - B[0]) * (ys - C[1])) / den; l1 = ((C[1] - A[1]) * (xs - C[0]) + (A[0] - C[0]) * (ys - C[1])) / den; l2 = 1 - l0 - l1
            m = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
            if not m.any(): continue
            dd = l0 * d[t[0]] + l1 * d[t[1]] + l2 * d[t[2]]; sub = zb[y0:y1 + 1, x0:x1 + 1]; sub[m] = np.maximum(sub[m], dd[m])
    return zb
def sample(img, u, v):
    H, W = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, W - 1)]
def load():
    d = np.load(ME + 'out/dense.npz'); l = np.load(ME + 'out/low.npz'); meta = RIG['meta']
    L = {'names': list(meta), 'meta': meta}
    for n in meta: L[n + '_v'] = l[n + '_v']; L[n + '_f'] = l[n + '_f']
    G = {n: dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], p=d[n + '_p'], kind=meta[n]['kind'], piece=meta[n]['piece']) for n in meta}
    return L, G
def swatch(rgb, kind, p, nr):
    """tile a clean drawn patch of this material over points p in their face's plane, mirrored at the patch edges"""
    x0, y0, x1, y1 = SWATCH[kind]; W = x1 - x0; H = y1 - y0; ax = np.abs(nr).argmax(1)
    a = np.where(ax == 0, p[:, 2], p[:, 0]); b = np.where(ax == 1, p[:, 2], p[:, 1])
    def mir(t, L): t = np.mod(t, 2 * L); return np.where(t < L, t, 2 * L - 1 - t)
    uu = x0 + mir(np.round(a * 57).astype(int), W); vv = y0 + mir(np.round(-b * 57).astype(int), H)
    return rgb[vv, uu].astype(np.float32)
def paint(L, G):
    t = time.time(); rgb, fg, bg = V.sheet(); idx, dist = PR.label(rgb); inner = ndi.binary_erosion(fg, iterations=2)
    regm = {k: V.region(np.ones_like(fg), r) for k, r in V.REG.items()}
    imgs = {}; okm = {}
    for kind, al in ALLOW.items():
        m = np.zeros_like(fg)
        for a in al: m |= idx == PR.NAMES.index(a)
        okm[kind] = m & inner
        if kind == 'stone':     # never the pink of the hibiscus petals or the green of a fern in front of the wall
            H_, S_, V_ = V.hsv(rgb); okm[kind] &= ~ndi.binary_dilation(((H_ > 300) | (H_ < 12)) & (S_ > .25) | (idx == PR.NAMES.index('flower')) | (idx == PR.NAMES.index('leaf')), iterations=2)
        imgs[kind] = V.bleed(rgb, okm[kind], 0)
    print('kind images', round(time.time() - t, 1), flush=True)
    # the stone's accepted pixels: not another part's colours (leaves, flowers, cloth, glass, brass, thatch, brick, wood, paper), not
    # a near-white or cream highlight
    H_, S_, V_ = V.hsv(rgb); lum = rgb.astype(np.float32) @ np.array((.299, .587, .114))
    other = np.zeros_like(fg)
    for a in ('leaf', 'flower', 'teal', 'glass', 'gold', 'thatch', 'brick', 'wood', 'paper'): other |= idx == PR.NAMES.index(a)
    other |= (H_ > 60) & (H_ < 210) & (S_ > .18)          # anything green or teal (leaf shadows, the cloth's dark folds)
    other = ndi.binary_dilation(other, iterations=1)
    light = (lum > 200) & (S_ < .36)
    stone_ok = inner & ~other & ~light
    views = {}
    for k in V.ORDER:
        P = V.make_proj(CAMS[k]); zb = zbuffer(L, P, fg.shape)
        # thin things in front of the wall (rope, cloth, pegs, post, plants, lantern, rack) are drawn a little off from where ours stand:
        # the wall never takes drawn pixels within 7 px of them
        thin = np.zeros(fg.shape, np.uint8)
        for n in L['names']:
            if n in THIN or (L['meta'][n]['piece'] == 'plants' and not n.startswith('ivy')):
                u, vv, _ = P(L[n + '_v']); pts = np.round(np.stack([u, vv], 1)[L[n + '_f']] * 4).astype(np.int32)
                for tri in pts: cv2.fillConvexPoly(thin, tri, 1, shift=2)
        thin = ndi.binary_dilation(thin > 0, iterations=4)
        acc_ = stone_ok & ~thin
        _, (iy, ix) = ndi.distance_transform_edt(~acc_, return_indices=True); simg = rgb[iy, ix]
        views[k] = (P, zb, simg); print('zbuffer', k, round(time.time() - t, 1), flush=True)
    for n, g in G.items():
        kind = g['kind']; vtx = g['v']; nr = g['n']; N = len(vtx)
        if kind == 'stone': stone(g, views, regm); continue
        if n in FIXED: g['col'] = np.tile(np.array(FIXED[n], np.float32), (N, 1)); g['good'] = np.ones(N, bool); g['src'] = np.full(N, 4, np.uint8); continue
        acc = np.zeros((N, 3), np.float32); ws = np.zeros(N, np.float32); img = imgs[kind]; ok = okm[kind]; src = np.full(N, 9, np.uint8); best = np.zeros(N, np.float32)
        only = ONLY.get(kind, ONLY.get('teal_door') if n == 'door' else None)
        for vi, k in enumerate(V.ORDER):
            if only and k not in only: continue
            P, zb, simg = views[k]; u, vv, d = P(vtx); nd = nr @ P.D
            nd = np.abs(nd) if g['piece'] == 'plants' else np.clip(nd, 0, 1)
            if kind in ('interior', 'map') and k == 'front': nd = np.ones_like(nd)     # the room is seen through the window: lay the front drawing straight in
            vis = sample(regm[k], u, vv) & (nd > .05) & (d >= sample(zb, u, vv) - .045)
            c = sample(img, u, vv).astype(np.float32); here = sample(ok, u, vv)
            w = nd ** WEXP * PRIO[k] * vis * np.where(here, 1., 0. if kind in ('stone', 'thatch') else .04)
            acc += c * w[:, None]; ws += w; src = np.where((w > .03) & (src == 9), vi, src); best = np.maximum(best, w)
        good = ws > .02; col = np.zeros((N, 3), np.float32); col[good] = acc[good] / ws[good][:, None]
        g['col'] = col; g['good'] = good; g['src'] = np.where(good, src, 9).astype(np.uint8); g['best'] = best
    print('projected', round(time.time() - t, 1), flush=True)
    scrolls(G['scrolls'], rgb, imgs['paper']); maptop(G['maptable'], rgb)
    # thatch undersides: the drawn straw in shadow (no drawing shows them truthfully)
    for n, g in G.items():
        if g['kind'] == 'thatch' and 'under' in n:
            q = g['v']; g['col'][:] = swatch(rgb, 'thatch', q, g['n']) * (.7 if n == 'thatchunder' else .9); g['good'][:] = True; g['src'][:] = 6
    # the -x side (no drawing faces it): the wall and thatch there take the colours of their mirror image on the +x side (the side drawing)
    for n in ('wall', 'thatch', 'thatchtop', 'topknot'):
        g = G[n]; q = g['v']; weak = (q[:, 0] < -.3) & (g['best'] < .06); src_ = (q[:, 0] > .3) & (g['best'] >= .06) & g['good']
        if weak.any() and src_.any():
            key = q * np.array((-1, 1, 1), np.float32); tr = cKDTree(q[src_]); dd, ix = tr.query(key[weak])
            g['col'][weak] = g['col'][src_][ix]; g['good'][weak] = True; g['src'][weak] = 5
    # the room's ceiling, floor and side walls hidden behind the wall in the drawings: the drawn room's darker wood tone
    win = rgb[220:300, 430:570].reshape(-1, 3).astype(np.float32); lum = win @ np.array((.3, .59, .11)); dark = np.median(win[lum < np.percentile(lum, 40)], 0)
    for n, g in G.items():
        if g['kind'] == 'interior':
            dst = ~g['good']; g['col'][dst] = dark * (0.85 + 0.15 * (g['n'][dst, 1:2] < -.5)); g['good'][dst] = True; g['src'][dst] = 6
    # everything else no drawing shows: small gaps from the nearest painted vertex of the same part; large hidden areas from a clean patch
    for n, g in G.items():
        dst = ~g['good']; kind = g['kind']
        if dst.any() and g['good'].any():
            key = np.hstack([g['v'], g['n'] * .4]); tr = cKDTree(key[g['good']]); dd, ix = tr.query(key[dst]); g['col'][dst] = g['col'][g['good']][ix]
            if kind in SWATCH and kind != 'stone':
                far = np.zeros(len(dst), bool); far[np.nonzero(dst)[0][dd > .35]] = True
                if far.any(): g['col'][far] = swatch(rgb, kind, g['v'][far], g['n'][far]); g['src'][far] = 6
        elif dst.any():
            g['col'][:] = swatch(rgb, kind, g['v'], g['n']) if kind in SWATCH else np.median(rgb[okm[kind]], 0)
        g['col'] = np.clip(g['col'], 0, 255).astype(np.uint8)
        print('%-15s %-8s painted from the art %5.1f%%' % (n, g['kind'], 100 * g['good'].mean()))
    print('paint done', round(time.time() - t, 1), flush=True)
def stone(g, views, regm):
    """stone: each low facet takes the ONE drawing that faces it most squarely (no averaging); a point that drawing cannot see falls back
    to the next best drawing; the drawing's own stone pixels, holes filled from the nearest accepted stone pixel"""
    vtx = g['v']; nr = g['n']; N = len(vtx); par = g['p']; npar = par.max() + 1
    score = []; cols = []; viss = []
    for k in V.ORDER:
        P, zb, simg = views[k]; u, vv, d = P(vtx); nd = np.clip(nr @ P.D, 0, 1)
        vis = sample(regm[k], u, vv) & (nd > .08) & (d >= sample(zb, u, vv) - .045)
        w = nd ** WEXP * PRIO[k] * vis
        sc = np.bincount(par, w, npar) / np.maximum(np.bincount(par, None, npar), 1)
        score.append(sc[par]); cols.append(sample(simg, u, vv).astype(np.float32)); viss.append(vis & (w > .01))
    score = np.stack(score, 1); order = np.argsort(-score, 1); col = np.zeros((N, 3), np.float32); good = np.zeros(N, bool)
    src = np.full(N, 9, np.uint8); best = np.zeros(N, np.float32)
    for r in range(len(V.ORDER)):
        vi = order[:, r]; ok = ~good & np.stack(viss, 1)[np.arange(N), vi] & (score[np.arange(N), vi] > .005)
        C = np.stack(cols, 1)[np.arange(N), vi]; col[ok] = C[ok]; good |= ok; src[ok] = vi[ok]; best[ok] = score[np.arange(N), vi][ok]
    g['col'] = col; g['good'] = good; g['src'] = src; g['best'] = np.where(good, np.maximum(best, .07), 0)
MAPQ = np.array([(446, 333), (527, 334), (544, 304), (472, 302)], np.float64)   # the drawn table top in the front drawing: front-left, front-right, back-right, back-left
def maptop(g, rgb):
    """the map table's top: the drawn table top (wooden rim and the blue-green map) laid on straight, corner to corner"""
    import shapes as S
    vtx = g['v'].astype(np.float64); top = g['n'][:, 1] > .5
    a = S.FB.lift(.42, 1.88, -.55)[0]; b = S.FB.lift(2.5, 1.88, -.55)[0]; c = S.FB.lift(.42, 2.42, -1.35)[0]
    e1 = b - a; e2 = c - a; M = np.stack([e1, e2], 1); st = np.linalg.lstsq(M, (vtx[top] - a).T, rcond=None)[0].T
    s_, t_ = np.clip(st[:, 0], 0, 1), np.clip(st[:, 1], 0, 1); Q = MAPQ
    p = (1 - s_)[:, None] * (1 - t_)[:, None] * Q[0] + s_[:, None] * (1 - t_)[:, None] * Q[1] + s_[:, None] * t_[:, None] * Q[2] + (1 - s_)[:, None] * t_[:, None] * Q[3]
    # the drawn window mullion crosses the drawn map: its wood pixels are filled from the nearest map pixel (our mullion stands in front)
    import protos as PR
    x0, y0, x1, y1 = 436, 296, 556, 342; crop = rgb[y0:y1, x0:x1]; idx, _ = PR.label(crop)
    bar = np.zeros(crop.shape[:2], bool); bar[:, 476 - x0:494 - x0] = (idx[:, 476 - x0:494 - x0] == PR.NAMES.index('wood')) | (idx[:, 476 - x0:494 - x0] == PR.NAMES.index('iron'))
    bar = ndi.binary_dilation(bar, iterations=1); _, (iy, ix) = ndi.distance_transform_edt(bar, return_indices=True); clean = rgb.copy(); clean[y0:y1, x0:x1] = crop[iy, ix]
    g['col'][top] = sample(clean, p[:, 0], p[:, 1]).astype(np.float32); g['good'][top] = True; g['src'][top] = 0
def scrolls(g, rgb, img):
    """the rolled maps are clean cylinders: every point takes the front drawing's colour at the point of the same scroll at the same
    height and the same sideways offset on its front half (so the drawn bands go all the way round); the top ends take the drawn ends"""
    import shapes as S
    P = V.make_proj(CAMS['front']); R_ = np.array((1., 0, 0)); D_ = P.D.astype(np.float64)
    nfs = 16; sid = g['p'] // nfs; vtx = g['v'].astype(np.float64); col = g['col'].copy()
    for i, (bx, bz, tx, ty, r) in enumerate(S.SCROLLS):
        sel = sid == i; a = np.array((bx, .2, bz)); b = np.array((tx, ty, bz)); ax = (b - a) / np.linalg.norm(b - a)
        q = vtx[sel] - a; t = q @ ax; rv = q - np.outer(t, ax)
        Rp = R_ - ax * (R_ @ ax); Rp /= np.linalg.norm(Rp); Dp = D_ - ax * (D_ @ ax); Dp /= np.linalg.norm(Dp)
        lat = rv @ Rp; dep = np.sqrt(np.maximum((rv ** 2).sum(1) - lat ** 2, 0))
        cap = t > np.linalg.norm(b - a) - 1e-3
        pf = a + np.outer(t, ax) + np.outer(lat, Rp) + np.outer(np.where(cap, (rv @ Dp), dep), Dp)
        u, v, _ = P(pf); col[sel] = sample(img, u, v)
    g['col'] = col; g['good'][:] = True; g['src'][:] = 0
def views_img(G, path, key='col'):
    rgb = V.sheet()[0]; canvas = np.zeros_like(rgb); canvas[:] = (225, 179, 139)
    allv = np.concatenate([g['v'] for g in G.values()]); allc = np.concatenate([g[key] for g in G.values()])
    for k in V.ORDER:
        P = V.make_proj(CAMS[k]); u, v, d = P(allv); o = np.argsort(d); x0, y0, x1, y1 = V.REG[k]
        for dx in range(2):
            for dy in range(2):
                ui = (u[o] + dx).astype(int); vi = (v[o] + dy).astype(int); ok = (ui >= x0) & (ui < x1) & (vi >= y0) & (vi < y1)
                canvas[vi[ok], ui[ok]] = allc[o][ok]
    cv2.imwrite(path, cv2.cvtColor(np.hstack([canvas, rgb]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    L, G = load(); print('dense triangles', sum(len(g['f']) for g in G.values()), flush=True)
    paint(L, G); views_img(G, ME + 'dbg/dense_views.png')
    np.savez(ME + 'out/dense_painted.npz', **{n + '_' + k: g[k] for n, g in G.items() for k in ('v', 'n', 'col', 'p')})
