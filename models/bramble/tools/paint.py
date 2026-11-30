# Paint the dense Bramble from sheet A. Every view (front, 3/4 front, side, 3/4 back, back; the side and 3/4 views also mirrored for the
# badger's right side) is projected onto the vertices it can see (depth-tested), weighted by |n.d|^4. Each part only takes pixels
# that lie inside its own outline as the model sees it in that view (a part-ID render, eroded a little), that pass its colour guard
# (pots are only pot colours, gold parts only gold, ...), and - for small props the drawings place a little differently in each view -
# after a small shift that registers the drawn prop onto the modelled one. Mirrored views skip what only the left side has.
# The face comes from the front drawing (it wins outright on the front of the head); other views' drawn eyes are retouched out first.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32; WEXP = 4
RIG = json.load(open(V.D + 'out/rig.json')); PIECES = list(RIG['pieces'])
LEFT_ONLY = ['lantern', 'lglass', 'jar', 'jstrap', 'bkl3', 'bkl4', 'peg', 'scrollA', 'scrollB', 'pouch', 'pen', 'pocketB', 'btnL', 'armL', 'legL']
RIGHT_ONLY = ['book', 'pocketA', 'btnR', 'armR', 'legR', 'lbox', 'leaves', 'stems', 'sack']        # (+ the herbs inside the pack piece)
# ---- paint ids: piece (+ sub-label) -> id used for the part-ID render
def pid_of(piece, sub):
    if piece in ('armL', 'armR', 'legL', 'legR', 'torso'): return piece + ':' + sub
    if piece == 'pack': return 'pack'
    if piece in ('leaves', 'stems', 'sack'): return 'herbs'
    if piece == 'jstrap' or piece == 'peg': return 'pack'
    if piece.startswith('bkl') or piece == 'bpk': return 'gold'
    if piece.startswith('btn'): return 'gold'
    return piece
ERODE = {'gold': 0, 'specs': 0, 'pen': 0, 'lglass': 1, 'lantern': 1, 'book': 1, 'pocketB': 1}
# ---- colour guards on sampled colours (N x 3 RGB) -> accept mask
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
def guard(kind, c, view):
    H, S, Vv = hsv_n(c); ok = np.ones(len(c), bool)
    green = (H > 50) & (H < 170) & (S > .3); blue = (H > 150) & (H < 260) & (S > .1)
    gold = (H > 28) & (H < 58) & (S > .55) & (Vv > .62)
    cream = (S < .45) & (Vv > .72) & (H > 15) & (H < 55)
    leather = (H > 8) & (H < 40) & (S > .55) & (Vv > .22) & (Vv < .82)
    dark = (Vv < .42) & (S < .72)
    glow = (H > 25) & (H < 68) & (Vv > .8) & (S > .25) & (S < .85)
    if kind in ('gold', 'specs'): return gold
    if kind == 'lglass': return (H < 70) & (Vv > .35) & ~blue
    if kind == 'lantern': return ~glow & ~green & ~blue & ~(cream & (Vv > .9))
    if kind == 'potO': return (H > 5) & (H < 38) & (S > .7) & (Vv > .3)
    if kind == 'potB': return blue | ((S < .3) & (Vv < .62) & (Vv > .15))
    if kind in ('scrollA', 'scrollB'): return ~blue & ~green & ~((S > .85) & (Vv > .85) & (H > 18) & (H < 34)) & ~dark
    if kind == 'jar': return ~green & ~gold
    if kind == 'herbs': return (green | ((H > 15) & (H < 50) & (Vv < .75) & (S > .3))) & ~blue
    if kind == 'lbox': return (leather | dark) & ~green & ~blue
    if kind == 'pack': return ~green & ~blue & ~glow & ~cream & ~gold
    if kind == 'head':
        ok = ~gold & ~green & ~blue
        if view != 'front': ok &= ~(leather & (S > .72))           # side views: no pot/pack leather bleeding in
        return ok
    if kind == 'torso:torso': return ~green & ~blue & ~glow
    if kind == 'torso:tail': return cream | dark
    if kind in ('armL:sleeve', 'armR:sleeve'): return cream & ~gold
    if kind in ('armL:paw', 'armR:paw'): return dark | ((Vv < .5) & (S < .65))
    if kind in ('legL:leg', 'legR:leg'): return dark
    if kind in ('legL:boot', 'legR:boot'): return (leather | dark) & ~gold
    if kind in ('pocketA', 'pocketB'): return ~green & ~blue & ~cream & ~((H < 16) & (S > .6))
    if kind == 'pouch': return ~green & ~blue & ~cream
    if kind == 'book': return ~green & ~blue & ~((H > 34) & (H < 50) & (S > .85))
    if kind == 'pen': return ~((H > 33) & (H < 52) & (S > .8) & (Vv > .7))
    return ok
def reg_guard(p, c):
    H, S, Vv = hsv_n(c)
    if p == 'potO': return (H > 8) & (H < 36) & (S > .75) & (Vv > .55)
    if p == 'potB': return (H > 165) & (H < 245) & (S > .15)
    if p in ('scrollA', 'scrollB'): return (H > 22) & (H < 52) & (S > .18) & (S < .55) & (Vv > .75)
    if p == 'jar': return ((H > 150) & (H < 260) & (S > .08) & (S < .45)) | (((H > 250) | (H < 10)) & (S > .08) & (S < .35) & (Vv > .3)) | ((H > 18) & (H < 40) & (S > .45) & (Vv > .5))
    if p in ('lantern', 'lglass'): return (H > 30) & (H < 66) & (Vv > .85) & (S > .3)
    if p == 'herbs': return (H > 50) & (H < 170) & (S > .3)
    if p == 'pouch': return (H > 14) & (H < 34) & (S > .7) & (Vv > .4) & (Vv < .8)
    if p == 'book': return ((H < 20) | (H > 340)) & (S > .5) & (Vv > .35)
    if p == 'pen': return (H > 170) & (H < 260) & (S > .1)
    if p in ('pocketA', 'pocketB'): return (H > 30) & (H < 50) & (S > .8) & (Vv > .7)
    return guard(p, c, 'front')
FALLBACK = {'gold': (236, 170, 38), 'specs': (226, 158, 30), 'pen': (70, 110, 140), 'lglass': (255, 214, 90)}
# ---- registration shifts (pixels) searched for small props, per view
DROP = {'jar': .45, 'potO': .45, 'potB': .45, 'scrollA': .45, 'scrollB': .45}
REG = ['potO', 'potB', 'scrollA', 'scrollB', 'jar', 'lantern', 'lglass', 'herbs', 'pouch', 'book', 'pen', 'pocketA', 'pocketB']
REG_LINK = {'lantern': 'lglass'}       # the glass moves with the lantern frame
# ---- retouch: drawn eyes / brows / spectacles in the views that are not the front (they would double the face)
RETOUCH = {'side': [[(800, 333), (836, 333), (840, 352), (836, 410), (812, 412), (800, 392)], [(812, 314), (848, 316), (850, 332), (812, 332)],
                    [(768, 348), (800, 348), (800, 394), (768, 394)]],
           'q1': [[(430, 338), (475, 338), (478, 392), (430, 392)], [(505, 338), (560, 338), (562, 400), (505, 400)], [(470, 360), (510, 360), (510, 382), (470, 382)],
                  [(435, 318), (470, 318), (470, 334), (435, 334)], [(512, 312), (552, 318), (552, 336), (512, 334)]],
           'q3': [[(1086, 355), (1110, 355), (1112, 395), (1086, 395)]]}
PRETOUCH = {('pack', 'back'): [[(1496, 455), (1570, 455), (1570, 562), (1496, 562)]], ('pack', 'side'): [[(964, 452), (1040, 452), (1040, 558), (964, 558)]], ('pack', 'q3'): [[(1250, 455), (1325, 455), (1325, 560), (1250, 560)]]}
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
        nr = smooth_normals(v, f, 10 if n == 'head' else 4) if kind == 'field' else d[n + '_n']
        G[n] = dict(v=v, f=f, n=nr, sub=d[n + '_s'])
        G[n]['pid'] = np.array([pid_of(n, s) for s in G[n]['sub']]) if kind == 'field' else np.full(len(v), pid_of(n, str(d[n + '_s'][0])))
    return G
def rot(yaw): return R.rot_y(-yaw)
def project(p, vw):
    q = (p * np.array([vw['m'], 1, 1], F32)) @ rot(vw['yaw']).T
    return vw['cx'] + q[:, 0] * V.S * vw.get('sx', 1.), V.GY - q[:, 1] * V.S, q[:, 2]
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
    for k, i, rng_ in (('q1', 1, (.35, 1.05)), ('q3', 3, (1.9, 2.75))):
        x0, x1 = V.VIEW_X[i]; c0 = (x0 + x1) / 2
        sc, yaw, cx = best(i, np.linspace(*rng_, 8), np.arange(c0 - 50, c0 + 51, 5))
        sc, yaw, cx = best(i, np.linspace(yaw - .07, yaw + .07, 8), np.arange(cx - 6, cx + 7, 1.5))
        out[k] = [yaw, cx, sc]; print('fit', k, 'yaw %.3f cx %.1f IoU %.3f' % (yaw, cx, sc), flush=True)
    return out
def make_views(fits):
    f, s, b = dict(yaw=0., cx=V.FCX), dict(yaw=np.pi / 2, cx=V.SCZ), dict(yaw=np.pi, cx=V.BCX)
    q1 = dict(yaw=fits['q1'][0], cx=fits['q1'][1]); q3 = dict(yaw=fits['q3'][0], cx=fits['q3'][1])
    L = []
    for name, base, m, prio, src in (('front', f, 1, 1.0, 'front'), ('back', b, 1, 1.0, 'back'), ('side', s, 1, 1.0, 'side'), ('sideM', s, -1, .9, 'side'),
                                     ('q1', q1, 1, .75, 'q1'), ('q1M', q1, -1, .65, 'q1'), ('q3', q3, 1, .75, 'q3'), ('q3M', q3, -1, .65, 'q3')):
        L.append(dict(name=name, yaw=base['yaw'], cx=base['cx'], m=m, prio=prio, src=src))
    return L
def retouched(rgb, src):
    img = rgb.copy()
    if src in RETOUCH:
        m = np.zeros(rgb.shape[:2], np.uint8)
        for pts in RETOUCH[src]: cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
        img = cv2.inpaint(img, m, 6, cv2.INPAINT_TELEA)
    return img
def paint(G, views, log):
    rgb, fg, _ = V.sheet('a'); okfg = ndi.binary_dilation(fg, iterations=2)
    img0 = V.bleed(rgb, fg); imgR = {s: V.bleed(retouched(rgb, s), fg) for s in RETOUCH}
    imgP = {}
    for (pn, src), polys in PRETOUCH.items():
        mk = np.zeros(fg.shape, np.uint8)
        for pts in polys: cv2.fillPoly(mk, [np.array(pts, np.int32)], 1)
        imgP[(pn, src)] = V.bleed(cv2.inpaint(rgb, mk, 8, cv2.INPAINT_TELEA), fg)
    names = PIECES; allv = np.concatenate([G[n]['v'] for n in names]); allpid = np.concatenate([G[n]['pid'] for n in names])
    PIDS = sorted(set(allpid)); pidx = {p: i for i, p in enumerate(PIDS)}; allid = np.array([pidx[p] for p in allpid], np.int32)
    allpiece = np.concatenate([np.full(len(G[n]['v']), i) for i, n in enumerate(names)])
    lo_ids = set(i for i, n in enumerate(names) if n in LEFT_ONLY)
    # per view: depth buffer, part-ID render, eroded interiors
    VW = {}
    for vw in views:
        u, v, d = project(allv, vw); zb = zbuf(u, v, d, fg.shape, 2); im = idmap(u, v, d, allid, zb, fg.shape, 2)
        inter = np.full(fg.shape, -1, np.int32)
        for p, i in pidx.items():
            mk = im == i
            if not mk.any(): continue
            e = ERODE.get(p, 2); mk = ndi.binary_erosion(mk, iterations=e) if e else mk; inter[mk] = i
        lo_px = None
        if vw['m'] == -1:
            # pixels that, in the un-mirrored view, show something only the left side has: the mirrored view must not copy them
            un = dict(vw, m=1); uu, vv, dd = project(allv, un); zb1 = zbuf(uu, vv, dd, fg.shape, 2)
            front = dd >= sample(zb1, uu, vv) - .012; sel = front & np.isin(allpiece, list(lo_ids))
            lo_px = np.zeros(fg.shape, bool); lo_px[np.clip(vv[sel].round().astype(int), 0, fg.shape[0] - 1), np.clip(uu[sel].round().astype(int), 0, fg.shape[1] - 1)] = True
            lo_px = ndi.binary_dilation(lo_px, iterations=4)
        VW[vw['name']] = dict(zb=zb, inter=inter, lo=lo_px, im=im)
    # registration of small props: for each (prop, view) the shift (du, dv) that puts the most guard-passing drawn pixels inside the
    # prop's own projected outline (searched within +-36 px, a mild preference for small shifts)
    shifts = {}; drop = set()
    for vw in views:
        if vw['m'] == -1: continue
        im = VW[vw['name']]['im']; flat = rgb.reshape(-1, 3).astype(F32)
        for p in REG:
            if p not in pidx or p in REG_LINK: continue
            mk = im == pidx[p]
            if mk.sum() < 30: continue
            gm = reg_guard(p, flat).reshape(fg.shape)
            gm = gm & fg; ys, xs = np.nonzero(mk); best = (-1, 0, 0)
            for dv in range(-16, 17, 2):
                for du in range(-34, 35, 2):
                    sc = sample(gm, xs + du, ys + dv).mean() - .0025 * np.hypot(du, dv)
                    if sc > best[0]: best = (sc, du, dv)
            s0 = sample(gm, xs, ys).mean()
            if best[0] < s0 + .04: best = (s0, 0, 0)
            if best[0] < DROP.get(p, .3): drop.add((p, vw['name']))
            shifts[(p, vw['name'])] = (best[1], best[2]); log.append(dict(prop=p, view=vw['name'], shift=[best[1], best[2]], match0=round(float(s0), 3), match=round(float(best[0]), 3)))
    for (p, vn), sft in list(shifts.items()):
        for a, b in REG_LINK.items():
            if p == b: shifts[(a, vn)] = sft
    for vw in views:                       # mirrored views reuse the un-mirrored shift, mirrored in u
        if vw['m'] == -1:
            for p in REG:
                base = vw['name'][:-1]
                if (p, base) in shifts: shifts[(p, vw['name'])] = (-shifts[(p, base)][0], shifts[(p, base)][1])
    stats = {}
    for n in names:
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        my = np.array([pidx[p] for p in g['pid']], np.int32); kinds = np.unique(g['pid'])
        for vw in views:
            if vw['m'] == -1 and (n in LEFT_ONLY or n in RIGHT_ONLY): continue
            u, vv, dep = project(v, vw); X = VW[vw['name']]
            vis = dep >= sample(X['zb'], u, vv) - .02
            w = np.clip(nr @ vdir(vw), 0, 1) ** WEXP * vw['prio'] * vis * (sample(X['inter'], u, vv) == my)
            if X['lo'] is not None: w = w * ~sample(X['lo'], u, vv)
            for p in kinds:
                if (p, vw['name'].rstrip('M')) in drop: w = w * (g['pid'] != p)
            # shift the sampling point of registered props
            su = u.copy(); svv = vv.copy()
            for p in kinds:
                if (p, vw['name']) in shifts:
                    sel = g['pid'] == p; du, dv = shifts[(p, vw['name'])]; su[sel] += du; svv[sel] += dv
            w = w * sample(okfg, su, svv)
            img = imgR[vw['src']] if (n == 'head' and vw['src'] in imgR) else imgP[(n, vw['src'])] if (n, vw['src']) in imgP else img0
            c = sample(img, su, svv).astype(F32)
            if n == 'head':
                if vw['name'] == 'front':      # the face: the front drawing wins outright on everything that faces forward
                    a = np.clip((nr[:, 2] - .15) / .3, 0, 1); w = w * (1 + 60 * a)
                elif vw['src'] in ('q1', 'q3'): w = w * np.clip((.5 - nr[:, 2]) / .3, 0, 1)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard(p, c[sel], vw['src'])
            acc += c * w[:, None]; wsum += w
        good = wsum > 1e-4
        col = np.zeros((N, 3), F32); col[good] = acc[good] / wsum[good][:, None]
        # fill: nearest painted vertex of the same paint id (place + facing), else a fallback colour
        if n in ('potO', 'potB', 'jar'):
            # pots and the jar are round: what no drawing shows (the backs) takes the colour painted at the same height and angle on the
            # other side of the axis (front <-> back), so the backs look like the fronts instead of one flat smear
            ax = np.array([np.median(v[:, 0]), 0, np.median(v[:, 2])], F32); si = np.nonzero(good)[0]; di = np.nonzero(~good)[0]
            if len(si) and len(di):
                fold = lambda q, nn: np.hstack([q[:, :1] - ax[0], q[:, 1:2], np.abs(q[:, 2:3] - ax[2]), nn[:, :2] * .1, np.abs(nn[:, 2:3]) * .1])
                tr = cKDTree(fold(v[si], nr[si])); dd, j = tr.query(fold(v[di], nr[di]))
                okf = dd < .06; col[di[okf]] = col[si[j[okf]]]; good = good.copy(); good[di[okf]] = True
        for p in kinds:
            m = g['pid'] == p; src = m & good; dst = m & ~good
            if not dst.any(): continue
            if not src.any():
                col[dst] = FALLBACK.get(p, (128, 128, 128)); continue
            # nearest painted vertex that faces roughly the same way (so hidden backs borrow from backs and sides, not from rims)
            si = np.nonzero(src)[0]; di = np.nonzero(dst)[0]; tr = cKDTree(v[si]); kk = min(24, len(si)); _, j = tr.query(v[di], k=kk)
            if kk == 1: j = j[:, None]
            dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .5, 1); pick[~(dots > .5).any(1)] = 0
            col[di] = col[si[j[np.arange(len(di)), pick]]]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-9s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats, shifts
def turn(G, path, fits):
    allv = np.concatenate([G[n]['v'] for n in PIECES]); allc = np.concatenate([G[n]['col'] for n in PIECES])
    yaws = [0, fits['q1'][0], np.pi / 2, fits['q3'][0], np.pi]; cxs = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
    cy = 1.8; Hh, Ww = 600, 360
    ims = [R.splat(allv, allc, y, ppu=V.S, size=(Hh, Ww), center=(0, cy), k=2)[0] for y in yaws]
    rgb = np.pad(V.sheet('a')[0], ((300, 300), (300, 300), (0, 0)), mode='edge'); v0 = int(V.GY - cy * V.S - Hh / 2) + 300
    ref = np.hstack([rgb[v0:v0 + Hh, int(cx - Ww / 2) + 300:int(cx - Ww / 2) + 300 + Ww] for cx in cxs])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(ims), ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, round(time.time() - t, 1), flush=True)
    rgb, fg, _ = V.sheet('a'); allv = np.concatenate([G[n]['v'] for n in PIECES])
    fits = fit_views(allv, fg)
    views = make_views(fits)
    ious = {}
    for nm, i in (('front', 0), ('q1', 1), ('side', 2), ('q3', 3), ('back', 4)):
        vw = [x for x in views if x['name'] == nm][0]; ious[nm] = round(iou(sil(allv, vw, fg.shape), ref_mask(fg, i)), 3)
    print('silhouette IoU', ious, flush=True)
    json.dump({'q1': fits['q1'], 'q3': fits['q3'], 'iou': ious}, open(V.D + 'out/fits.json', 'w'), indent=1)
    log = []; stats, shifts = paint(G, views, log)
    for l in log: print('shift', l)
    turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': fits, 'iou': ious, 'dense_tris': dense, 'painted': stats, 'shifts': log}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'f', 'col', 'n')})
    print('done', round(time.time() - t, 1))
