# Paint the dense Fennimore from the C6 sheet. Every view (front, 3/4 front, side, 3/4 back, back; side and 3/4 views also mirrored for
# his right side) is projected onto the vertices it can see (depth-tested), weighted by |n.d|^4. Each part only takes pixels that lie
# inside its own outline as the model sees it in that view (a part-ID render, eroded a little) and that pass its colour guard; mirrored
# views only give a part what the un-mirrored drawing shows of its twin at that spot. Thin props (rod, cord wraps, line, bobber, hook,
# brass bits) take the nearest drawn pixel of their own colour next to where they project. A palette clean-up then replaces any stray
# texel (a neighbouring part's colour) with the nearest accepted texel of the same part facing the same way.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32; WEXP = 4
RIG = json.load(open(V.D + 'out/rig.json')); PIECES = list(RIG['pieces'])
ARTP = PIECES
MIRROR = {'armL': 'armR', 'armR': 'armL', 'legL': 'legR', 'legR': 'legL'}
SNAP = ('rod', 'wraps', 'rodcap', 'line', 'bobber', 'hook', 'buckle', 'buttons', 'bagstud')
ALLOW = {'strap': {'front', 'q1', 'q3', 'back'}, 'bag': {'front', 'q1', 'side', 'q3', 'back'}}
SNAPV = {'buckle': ('front', 'q1'), 'buttons': ('front', 'q1'), 'bagstud': ('front', 'q1', 'side'), 'line': ('front', 'side', 'back'),
         'rodcap': ('back', 'q3'), 'hook': ('front', 'side', 'back'), 'bobber': ('front', 'side', 'back', 'q1', 'q3')}
def pid_of(piece, sub):
    if RIG['pieces'][piece]['kind'] == 'field': return piece + ':' + sub
    return piece
ERODE = {'strap': 0, 'band': 1}
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(F32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
# colour families of the drawing
_green = lambda H, S, V: (H > 55) & (H < 150) & (S > .25)
_yellow = lambda H, S, V: (H > 28) & (H < 60) & (S > .5) & (V > .55)
_hatdark = lambda H, S, V: (H > 18) & (H < 49) & (S > .45) & (V > .3)
_leather = lambda H, S, V: (H < 32) & (S > .35) & (V < .62)
_cream = lambda H, S, V: (H > 18) & (H < 62) & (S < .5) & (V > .6)
_weave = lambda H, S, V: (H > 15) & (H < 50) & (S > .4) & (V > .35)
_brass = lambda H, S, V: (H > 25) & (H < 58) & (S > .35) & (V > .45)
_wood = lambda H, S, V: (H > 5) & (H < 38) & (S > .35) & (V < .62) & (V > .12)
_cord = lambda H, S, V: (H > 25) & (H < 48) & (S > .22) & (S < .62) & (V > .5) & (V < .93)
_red = lambda H, S, V: ((H < 18) | (H > 340)) & (S > .45) & (V > .35)
_white = lambda H, S, V: (S < .3) & (V > .62)
_grey = lambda H, S, V: (S < .28) & (V < .72) & (V > .12)
_blue = lambda H, S, V: (H > 180) & (H < 260) & (S > .15)
def guard(kind, c, view):
    H, S, Vv = hsv_n(c)
    if kind == 'head:head': return ~_yellow(H, S, Vv) & ~(_hatdark(H, S, Vv) & (Vv > .45) & (S > .6))
    if kind == 'head:eye': return ~_yellow(H, S, Vv)
    if kind == 'torso:vest': return ~_green(H, S, Vv) & ~(_weave(H, S, Vv) & (Vv > .6) & (S > .5)) & ~_yellow(H, S, Vv)
    if kind == 'torso:body': return ~(_leather(H, S, Vv) & (Vv < .5)) & ~(_weave(H, S, Vv) & (S > .55)) & ~_blue(H, S, Vv)
    if kind.endswith(':arm') or kind.endswith(':hand') or kind.endswith(':leg') or kind.endswith(':foot'): return _green(H, S, Vv) | ((Vv < .35) & (H > 50) & (H < 160))
    if kind == 'hat': return _hatdark(H, S, Vv) & ~(_wood(H, S, Vv) & (Vv < .45) & (H < 30)) & ~_green(H, S, Vv)
    if kind == 'band': return _hatdark(H, S, Vv) & ~_green(H, S, Vv)
    if kind == 'bag': return _weave(H, S, Vv) | (_leather(H, S, Vv) & (Vv > .2))
    if kind == 'strap': return _leather(H, S, Vv) | (_cord(H, S, Vv) & (Vv < .85))
    return np.ones(len(c), bool)
# palette clean-up (region, allowed colours): any texel outside its part's clean palette (dark smudges, shadow specks, a neighbour's colour)
# takes the nearest accepted texel of the same part facing the same way. Allowed tests get (H, S, V, vertex, normal).
_all = lambda v, n: np.ones(len(v), bool)
_hatok = lambda H, S, V, v, n: (H > 24) & (H < 50) & (S > .5) & (V > np.where(n[:, 1] < -.2, .58, .72))      # clean yellow; the underside a little darker
_skin = lambda H, S, V, v, n: _green(H, S, V) & (V > .42)
_vestok = lambda H, S, V, v, n: ((H < 30) | (H > 340)) & (S > .35) & (V > .28) & (V < .7)
CLEAN = {'hat': (_all, _hatok), 'band': (_all, lambda H, S, V, v, n: (H > 20) & (H < 48) & (S > .45) & (V > .45)),
         'head:head': (lambda v, n: v[:, 1] > 2.2, lambda H, S, V, v, n: _green(H, S, V) & (V > .3)),
         'armL:arm': (_all, _skin), 'armR:arm': (_all, _skin), 'armL:hand': (_all, _skin), 'armR:hand': (_all, _skin),
         'legL:leg': (_all, _skin), 'legR:leg': (_all, _skin), 'legL:foot': (_all, _skin), 'legR:foot': (_all, _skin),
         'torso:vest': (_all, None),        # special: reddish-brown, plus the blue patch and its tan stitches (only right next to blue)
         'bag': (_all, lambda H, S, V, v, n: _weave(H, S, V) | (_leather(H, S, V) & (V > .25))),
         'strap': (_all, lambda H, S, V, v, n: _leather(H, S, V) & (V > .2))}
SNAPG = {'rod': lambda H, S, V: _wood(H, S, V) & (H < 32) & (V < .52), 'wraps': _cord, 'rodcap': lambda H, S, V: _brass(H, S, V) | _cord(H, S, V),
         'line': _cord, 'bobber': lambda H, S, V: _red(H, S, V) | _white(H, S, V), 'hook': _grey,
         'buckle': _brass, 'buttons': _brass, 'bagstud': _brass}
SNAPCLEAN = {'rod': lambda H, S, V: (H > 5) & (H < 32) & (S > .4) & (V < .5) & (V > .15), 'wraps': _cord,
             'buckle': _brass, 'buttons': _brass, 'bagstud': _brass}
SNAPR = {'rod': 9, 'wraps': 6, 'rodcap': 8, 'line': 10, 'bobber': 6, 'hook': 6, 'buckle': 6, 'buttons': 5, 'bagstud': 6}
FALLBACK = {'rod': (110, 62, 30), 'wraps': (205, 170, 110), 'rodcap': (200, 150, 60), 'line': (200, 170, 110), 'bobber': (220, 40, 40),
            'hook': (95, 98, 100), 'buckle': (215, 160, 50), 'buttons': (215, 160, 50), 'bagstud': (215, 160, 50)}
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
        nr = smooth_normals(v, f, 6 if n == 'head' else 3) if kind == 'field' else d[n + '_n']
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
    for k, i, rng_ in (('q1', 1, (.3, 1.1)), ('q3', 3, (2.0, 2.85))):
        x0, x1 = V.VIEW_X[i]; c0 = (x0 + x1) / 2
        sc, yaw, cx = best(i, np.linspace(*rng_, 9), np.arange(c0 - 60, c0 + 61, 6))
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
def paint(G, views):
    rgb, fg, _ = V.sheet(); okfg = ndi.binary_dilation(fg, iterations=2)
    img0 = V.bleed(rgb, fg)
    # rejected source pixels per part: the vest takes cream only on the patch's stitches; the side drawing's patch sits further back
    # on his flank than the front drawing's, so the side view never paints the patch (the front and 3/4 front views place it)
    Hs, Ss, Vs = (a.reshape(fg.shape) for a in hsv_n(rgb.reshape(-1, 3).astype(F32)))
    blue = _blue(Hs, Ss, Vs) & fg; nearblue = ndi.binary_dilation(blue, iterations=7)
    sidepatch = nearblue.copy(); sidepatch[:, :V.VIEW_X[2][0]] = False; sidepatch[:, V.VIEW_X[2][1]:] = False
    REJ = {'torso:vest': (_cream(Hs, Ss, Vs) & ~nearblue) | _green(Hs, Ss, Vs) | sidepatch, 'torso:body': sidepatch | blue}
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
        VW[vw['name']] = dict(zb=zb, inter=inter, im=im)
    stats = {}
    for n in names:
        if n in SNAP: continue
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        my = np.array([pidx[p] for p in g['pid']], np.int32); kinds = np.unique(g['pid'])
        for vw in views:
            if n in ALLOW and vw['src'] not in ALLOW[n]: continue
            u, vv, dep = project(v, vw); X = VW[vw['name']]
            vis = dep >= sample(X['zb'], u, vv) - .02
            w = np.clip(nr @ vdir(vw), 0, 1) ** WEXP * vw['prio'] * vis * (sample(X['inter'], u, vv) == my) * sample(okfg, u, vv)
            if vw['m'] < 0:      # mirrored: only where the un-mirrored drawing shows the matching part
                if n in ('bag', 'strap', 'rod', 'hat', 'band'): continue
                if n == 'torso': w = w * ((v[:, 2] < .05) | (v[:, 1] < V.fy(494)))     # the patch, pocket and buttons are one-sided
                twin = np.array([pidx.get(MIRROR.get(n, n) + p[len(n):], -2) for p in g['pid']], np.int32)
                w = w * (sample(VW[vw['name'][:-1]]['inter'], u, vv) == twin)
            if vw['name'] == 'front': w = w * (1 + 8 * np.clip((nr[:, 2] - .3) / .3, 0, 1))
            if vw['name'] == 'back': w = w * (1 + 8 * np.clip((-nr[:, 2] - .3) / .3, 0, 1))
            if n == 'head':
                if vw['name'] == 'front':      # the face: the front drawing wins outright on everything that faces forward
                    a = np.clip((nr[:, 2] - .45) / .25, 0, 1); w = w * (1 + 60 * a)
                elif vw['src'] in ('q1', 'q3'): w = w * np.clip((.5 - nr[:, 2]) / .3, 0, 1)
            if n in ('torso', 'bag') and vw['src'] in ('q1', 'q3'): w = w * np.clip((.75 - np.abs(nr[:, 2])) / .25, 0, 1)     # the 3/4 drawings misregister
            c = sample(img0, u, vv).astype(F32)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard(p, c[sel], vw['src'])
                if p in REJ: w[sel] = w[sel] * ~sample(REJ[p], u[sel], vv[sel])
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
        for p_, (region, allowed) in CLEAN.items():
            if not (p_ == n or p_ in kinds): continue
            msk = (g['pid'] == p_) if p_ in kinds else np.ones(N, bool)
            Hh, Ss, Vh = hsv_n(col)
            if allowed is None:      # the vest: brown, blue patch, and tan stitches within 5 cm of the patch
                bl = _blue(Hh, Ss, Vh) & msk & good; okc = _vestok(Hh, Ss, Vh, v, nr) | bl
                if bl.any():
                    dd, _ = cKDTree(v[bl]).query(v, k=1, distance_upper_bound=.05); okc |= np.isfinite(dd) & _cream(Hh, Ss, Vh)
                okc &= good
            else: okc = allowed(Hh, Ss, Vh, v, nr) & good
            reg = msk & region(v, nr)
            si = np.nonzero(msk & okc)[0]; di = np.nonzero(reg & ~okc)[0]
            if len(si) and len(di):
                tr = cKDTree(v[si]); _, j = tr.query(v[di], k=16); dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .6, 1)
                col[di] = col[si[j[np.arange(len(di)), pick]]]
            print('%s clean-up: %d texels' % (p_, len(di)))
        fill = ~good; Ld = np.array([.3, .62, .72], F32); Ld /= np.linalg.norm(Ld)
        col[fill] *= np.clip(.86 + .2 * (nr[fill] @ Ld), .7, 1.06)[:, None]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-8s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats, VW, pidx
def paint_snap(G, views, VW, pidx):
    """thin props: in each view, a vertex that faces the camera and is on top takes the nearest drawn pixel of its own colour lying
    where the piece projects (its id-render, dilated a few pixels)"""
    rgb, fg, _ = V.sheet(); H, S, Vv = (a.reshape(fg.shape) for a in hsv_n(rgb.reshape(-1, 3).astype(F32))); stats = {}
    byname = {x['name']: x for x in views}
    for n in SNAP:
        if n not in G: continue
        g = G[n]; v = g['v']; nr = g['n']; acc = np.zeros((len(v), 3), F32); ws = np.zeros(len(v), F32)
        for k in SNAPV.get(n, ('front', 'q1', 'side', 'q3', 'back')):
            vw = byname[k]; X = VW[k]; own = X['im'] == pidx[n]
            if not own.any(): continue
            zone = ndi.binary_dilation(own, iterations=SNAPR[n]) & fg & SNAPG[n](H, S, Vv)
            if not zone.any(): continue
            dist, ind = ndi.distance_transform_edt(~zone, return_indices=True)
            u, vv, dep = project(v, vw); ui = np.clip(np.round(u).astype(int), 0, fg.shape[1] - 1); vi = np.clip(np.round(vv).astype(int), 0, fg.shape[0] - 1)
            vis = dep >= X['zb'][vi, ui] - .02
            w = (np.clip(nr @ vdir(vw), 0, 1) ** 2 + .02) * (dist[vi, ui] < SNAPR[n] + 3) * vis
            acc += rgb[ind[0][vi, ui], ind[1][vi, ui]].astype(F32) * w[:, None]; ws += w
        good = ws > 1e-4; col = np.zeros((len(v), 3), F32); col[good] = acc[good] / ws[good][:, None]
        if good.any() and (~good).any():
            si = np.nonzero(good)[0]; di = np.nonzero(~good)[0]; dots = None
            _, j = cKDTree(v[si]).query(v[di], k=min(12, len(si)))
            j = j.reshape(len(di), -1); dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .5, 1)
            col[di] = col[si[j[np.arange(len(di)), pick]]]
        if not good.any(): col[:] = FALLBACK[n]
        if n in SNAPCLEAN and good.any():      # clean palette: e.g. plain wood on the rod (no tan cord or highlight streaks)
            Hh, Ss, Vh = hsv_n(col); ok = SNAPCLEAN[n](Hh, Ss, Vh) & good; di = np.nonzero(~ok)[0]; si = np.nonzero(ok)[0]
            if len(si) and len(di): _, j = cKDTree(v[si]).query(v[di], k=1); col[di] = col[si[j]]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good; stats[n] = round(float(good.mean()), 3)
        print('%-8s painted from its drawn pixels %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
def soften(G, n, pid, k=40, keep=None):
    """average each texel with its k nearest neighbours on the same part (about 3 cm): the drawing's own colours, minus the
    single-pixel shading specks that turn into blotches at game resolution; `keep` texels (the patch, its stitches) are left as they are"""
    g = G[n]; m = g['pid'] == pid
    if keep is not None: m &= ~keep(g)
    idx = np.nonzero(g['pid'] == pid)[0]; tr = cKDTree(g['v'][idx]); col = g['col'].astype(F32); out = col.copy()
    tgt = np.nonzero(m)[0]
    for s in range(0, len(tgt), 200000):
        sl = tgt[s:s + 200000]; _, j = tr.query(g['v'][sl], k=k); out[sl] = col[idx[j]].mean(1)
    g['col'] = np.clip(out, 0, 255).astype(np.uint8); print('softened', pid, len(tgt))
def near_patch(g):
    H, S, Vv = hsv_n(g['col'].astype(F32)); bl = _blue(H, S, Vv) & (g['pid'] == 'torso:vest')
    if not bl.any(): return np.zeros(len(H), bool)
    dd, _ = cKDTree(g['v'][bl]).query(g['v'], k=1, distance_upper_bound=.05); return np.isfinite(dd)
def turn(G, path, fits):
    allv = np.concatenate([G[n]['v'] for n in ARTP]); allc = np.concatenate([G[n]['col'] for n in ARTP])
    yaws = [0, fits['q1'][0], np.pi / 2, fits['q3'][0], np.pi]; cxs = [V.FCX, fits['q1'][1], V.SCZ, fits['q3'][1], V.BCX]
    cy = 1.4; Hh, Ww = 540, 440
    ims = [R.splat(allv, allc, y, ppu=V.S, size=(Hh, Ww), center=(0, cy), k=2)[0] for y in yaws]
    rgb = np.pad(V.sheet()[0], ((300, 300), (300, 300), (0, 0)), mode='edge'); v0 = int(V.GY - cy * V.S - Hh / 2) + 300
    ref = np.hstack([rgb[v0:v0 + Hh, int(cx - Ww / 2) + 300:int(cx - Ww / 2) + 300 + Ww] for cx in cxs])
    cv2.imwrite(path, cv2.cvtColor(np.vstack([np.hstack(ims), ref]), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t = time.time(); G = load_dense(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, round(time.time() - t, 1), flush=True)
    rgb, fg, _ = V.sheet(); allv = np.concatenate([G[n]['v'] for n in ARTP])
    if os.environ.get('FN_REFIT') or not os.path.exists(V.D + 'out/fits.json'): fits = fit_views(allv, fg)
    else: fits = json.load(open(V.D + 'out/fits.json')); fits = {'q1': fits['q1'], 'q3': fits['q3']}
    views = make_views(fits); ious = {}
    for nm, i in (('front', 0), ('q1', 1), ('side', 2), ('q3', 3), ('back', 4)):
        vw = [x for x in views if x['name'] == nm][0]; ious[nm] = round(iou(sil(allv, vw, fg.shape), ref_mask(fg, i)), 3)
    print('silhouette IoU', ious, flush=True)
    json.dump({'q1': fits['q1'], 'q3': fits['q3'], 'iou': ious}, open(V.D + 'out/fits.json', 'w'), indent=1)
    stats, VW, pidx = paint(G, views); stats.update(paint_snap(G, views, VW, pidx))
    soften(G, 'torso', 'torso:vest', 40, near_patch)
    for n in ('armL', 'armR', 'legL', 'legR'):
        for s_ in ('arm', 'hand', 'leg', 'foot'):
            if (G[n]['pid'] == n + ':' + s_).any(): soften(G, n, n + ':' + s_, 30)
    turn(G, V.D + 'out/dense_turn.png', fits)
    json.dump({'fits': fits, 'iou': ious, 'dense_tris': dense, 'painted': stats}, open(V.D + 'out/paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/dense_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'f', 'col', 'n')})
    print('done', round(time.time() - t, 1))
