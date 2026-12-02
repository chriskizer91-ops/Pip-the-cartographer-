# Paint the dense Odo from the C1 sheet. Every view (front, 3/4 front, side, 3/4 back, back; side and 3/4 views also mirrored for
# Odo's right side) is projected onto the vertices it can see (depth-tested), weighted by |n.d|^4. Each part only takes pixels that lie
# inside its own outline as the model sees it in that view (a part-ID render, eroded a little) and that pass its colour guard. Parts
# the views disagree on only take the views that draw them the way they are modelled (the raised left arm: the front views; the
# hanging right arm: the front, back and the mirrored side / 3/4 back views). The face comes from the front drawing (the other views'
# drawn eyes are retouched out first). The little flag is painted from the red pennant on the survey pin in K0_cartographer_s_kit.png.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32; WEXP = 4
RIG = json.load(open(V.D + 'out/rig.json')); PIECES = list(RIG['pieces'])
FLAGP = ['stick', 'cloth']
ARTP = [n for n in PIECES if n not in FLAGP]
# which views each piece may take (default: all). Mirrored views (…M) show Odo's right side using the drawing of his left side.
ALLOW = {'armL:paw': {'front', 'q1'}, 'armL:sleeve': {'front', 'q1', 'side', 'q3'}, 'armR:paw': {'front', 'back', 'sideM', 'q3M'},
         'armR:sleeve': {'front', 'back', 'sideM', 'q3M'}, 'button': {'front', 'q1'},
         'sack': {'front', 'side', 'q3', 'back'}, 'rope': {'front', 'q1', 'side', 'back'}, 'tail': {'front', 'q1', 'side', 'q3'}}
def pid_of(piece, sub):
    if piece == 'torso': return 'torso:' + sub
    if piece == 'head': return 'head:' + sub
    if piece in ('armL', 'armR'): return piece + ':' + sub
    return piece
ERODE = {'button': 0, 'rope': 0, 'band': 1, 'bow': 1}
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
def guard(kind, c, view):
    H, S, Vv = hsv_n(c)
    blue = (H > 150) & (H < 260) & (S > .15)
    green = (H > 55) & (H < 150) & (S > .2)
    hat = (H > 25.5) & (H < 58) & (S > .6) & (Vv > .5)
    sacky = (H > 30) & (H < 50) & (S > .3) & (S < .7) & (Vv > .55)
    cream = (S < .35) & (Vv > .62)
    fur = (H > 5) & (H < 30) & (S > .45) & (Vv < .75)
    gold = (H > 30) & (H < 55) & (S > .6) & (Vv > .55)
    if kind == 'hat': return (H > 25.5) & (H < 58) & (S > .5) & (Vv > .5)
    if kind == 'band': return (H < 30) & (S > .42) & (Vv < .56) & (Vv > .2)
    if kind.startswith('head'): return ~hat & ~blue & ~green & ~(sacky & (Vv > .7) & (S > .35))
    if kind.startswith('torso'):
        ok = ~hat & ~(sacky & (S > .38)) & ~(fur & (Vv < .45) & (S > .7))
        if view in ('back', 'q3', 'side'): ok &= ~fur & ~((H > 5) & (H < 32) & (S > .45) & (Vv < .8))     # the drawn tail hangs over the lower vest there
        return ok
    if kind.endswith(':sleeve'): return (S < .36) & (Vv > .58) & ~blue
    if kind.endswith(':paw'): return fur | ((H > 5) & (H < 32) & (S > .4) & (Vv < .8))
    if kind in ('legL', 'legR'): return ~(cream & (Vv > .78)) & ~blue
    if kind == 'tail': return fur | ((H > 5) & (H < 32) & (S > .4) & (Vv < .8))
    if kind == 'sack': return ((H > 26) & (H < 52) & (S > .22) & (S < .75) & (Vv > .48)) | ((S < .25) & (Vv > .72))
    if kind == 'rope': return (H > 5) & (H < 38) & (S > .35) & (Vv > .2) & (Vv < .8)
    if kind == 'bow': return (S < .4) & (Vv > .45) & ~blue
    if kind == 'button': return gold
    return np.ones(len(c), bool)
_teal = lambda H, S, V: (H > 150) & (H < 260) & (S > .1) & (V > .2)
_cream = lambda H, S, V: (S < .38) & (V > .56)
_sleeve = lambda H, S, V: (S < .36) & (V > .68)
_green = lambda H, S, V: (H > 50) & (H < 150) & (S > .12)
CLEAN = {'torso:torso': (lambda v, n: (n[:, 2] < -.15) | ((v[:, 1] > 1.2) & (np.abs(v[:, 0]) > .22)),          # the back (vest) and the shoulders
                         lambda H, S, V: _teal(H, S, V) | _cream(H, S, V) | ((H > 5) & (H < 35) & (S > .35) & (V > .3) & (V < .75))),
         'torso:back': (lambda v, n: (n[:, 2] < -.3) & (np.abs(v[:, 0]) < .38) & (v[:, 1] < 1.12), _teal),   # vest behind the bow
         'torso:hips': (lambda v, n: n[:, 2] < -.15, lambda H, S, V: _green(H, S, V) | _teal(H, S, V)),
         'armL:sleeve': (lambda v, n: np.ones(len(v), bool), _sleeve), 'armR:sleeve': (lambda v, n: np.ones(len(v), bool), _sleeve),
         'bow': (lambda v, n: np.ones(len(v), bool), lambda H, S, V: (S < .4) & (V > .5))}
FALLBACK = {'button': (214, 150, 40), 'rope': (150, 84, 40), 'bow': (236, 226, 206), 'band': (110, 58, 36)}
# drawn eyes / brows outside the front view (they would double the face)
RETOUCH = {'side': [[(996, 176), (1036, 178), (1038, 236), (998, 238)], [(1002, 150), (1040, 152), (1040, 172), (1002, 172)]],
           'q1': [[(568, 178), (604, 178), (606, 228), (568, 228)], [(644, 174), (700, 174), (702, 232), (644, 232)],
                  [(576, 152), (604, 152), (604, 174), (576, 174)], [(656, 150), (696, 150), (696, 174), (656, 174)]]}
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
    img = rgb.copy()
    if src in RETOUCH:
        m = np.zeros(rgb.shape[:2], np.uint8)
        for pts in RETOUCH[src]: cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
        img = cv2.inpaint(img, m, 6, cv2.INPAINT_TELEA)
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
            if n == 'hat': w = w * (nr[:, 1] > -.25)        # the brim's underside: no drawing shows it plainly (straw fill below)
            if n != 'head':      # the straight views win on what faces them (the 3/4 views fill in between: they misregister more)
                if vw['name'] == 'front': w = w * (1 + 8 * np.clip((nr[:, 2] - .3) / .3, 0, 1))
                if vw['name'] == 'back': w = w * (1 + 8 * np.clip((-nr[:, 2] - .3) / .3, 0, 1))
            img = imgR[vw['src']] if (n == 'head' and vw['src'] in imgR) else img0
            c = sample(img, u, vv).astype(F32)
            if n == 'head':
                if vw['name'] == 'front':      # the face: the front drawing wins outright on everything that faces forward
                    a = np.clip((nr[:, 2] - .15) / .3, 0, 1); w = w * (1 + 60 * a)
                elif vw['src'] in ('q1', 'q3'): w = w * np.clip((.5 - nr[:, 2]) / .3, 0, 1)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard(p, c[sel], vw['src'])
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
        if n in ('hat', 'band'):
            # the straw hat is straw all round (the band is its own piece): anything painted that is not straw (fur, shadow, ear) takes the
            # nearest straw-coloured vertex that faces the same way
            Hh, Ss, Vh = hsv_n(col)
            straw = ((Hh > 26) & (Hh < 56) & (Ss > .5) & (Vh > .56)) if n == 'hat' else ((Hh < 30) & (Ss > .42) & (Vh < .56) & (Vh > .2))
            straw &= good
            si = np.nonzero(straw)[0]; di = np.nonzero(~straw)[0]
            if len(si) and len(di):
                tr = cKDTree(v[si]); _, j = tr.query(v[di], k=24); dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .6, 1)
                col[di] = col[si[j[np.arange(len(di)), pick]]]
            print('%s: %d off-colour vertices recoloured' % (n, len(di)))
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
        a0, a1 = (.94, .08) if n == 'hat' else (.86, .2)
        col[fill] *= np.clip(a0 + a1 * (nr[fill] @ Ld), .7, 1.06)[:, None]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-8s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
def paint_flag(G):
    """stick and pennant from the survey pin (K0 kit sheet, top-left object): pole u 276-298, knob v 55-95, pennant u 300-470, v 105-215"""
    k0 = cv2.cvtColor(cv2.imread(V.W + 'art/reference/epic/K0_cartographer_s_kit.png'), cv2.COLOR_BGR2RGB)
    f = k0.astype(np.float32); green = (f[..., 1] > 180) & (f[..., 0] < 120) & (f[..., 2] < 120)
    k0b = V.bleed(k0, ~green, 1)
    import sculpt as SC
    A = SC.FLAG_AT
    g = G['cloth']; v = g['v']; y1 = A[1] - .12 + SC.FLAG_SL - .12; L = SC.FLAG_CL
    dx = (A[0] - v[:, 0]) / L; dy = (y1 - v[:, 1]) / SC.FLAG_CH
    g['col'] = sample(k0b, 302 + dx * 168, 108 + dy * 104); g['painted'] = np.ones(len(v), bool)
    g = G['stick']; v = g['v']; t = (v[:, 1] - (A[1] - .12)) / SC.FLAG_SL          # 0 = foot .. 1 = knob top
    vv = 248 - t * (248 - 58); side = np.clip((v[:, 0] - A[0]) / .04, -1, 1)
    g['col'] = sample(k0b, 287 + side * 9, vv); g['painted'] = np.ones(len(v), bool)
def turn(G, path, fits):
    allv = np.concatenate([G[n]['v'] for n in ARTP]); allc = np.concatenate([G[n]['col'] for n in ARTP])
    yaws = [0, fits['q1'][0], np.pi / 2, fits['q3'][0], np.pi]; cxs = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
    cy = 1.4; Hh, Ww = 640, 420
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
    stats = paint(G, views); paint_flag(G)
    turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': fits, 'iou': ious, 'dense_tris': dense, 'painted': stats}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'f', 'col', 'n')})
    print('done', round(time.time() - t, 1))
