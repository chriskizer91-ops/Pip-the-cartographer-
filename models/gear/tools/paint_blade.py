# Paint the dense Clover Blade from its sheet (refs/batch1/blade_a_clover_guard.png): the front, 3/4 and side drawings are projected
# onto every dense vertex they can see (depth-tested), weighted by |n.d|^4. The sword is mirror-symmetric (left/right and front/back),
# so each drawing also paints the matching surfaces on the other side (the front drawing paints the back of the blade, the side
# drawing both edges, the 3/4 drawing all four diagonal quarters). Every part only takes pixels inside its own outline as the model
# sees it in that view (a part-ID render) and that pass its colour guard (guard = gold, grip = leather, gem = green ...); small parts
# get a registration shift (searched within +-14 px) so a drawing that places them a little differently still lands on them.
# The 3/4 camera (turn, centre column, a small lean) is fitted to that drawing's outline.
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, proj as PJ
F32 = np.float32; WEXP = 4
PIECES = ['blade', 'guard', 'grip', 'ring', 'gem']
TINT = {'blade': (215, 215, 210), 'guard': (232, 172, 40), 'grip': (140, 70, 40), 'ring': (225, 165, 35), 'gem': (40, 170, 80)}
FALLBACK = {'edge': (176, 206, 120), 'face': (205, 202, 196), 'guard': (228, 170, 42), 'grip': (128, 62, 36), 'ring': (226, 166, 38), 'gem': (38, 160, 74)}
ERODE = {'edge': 1, 'face': 2, 'guard': 1, 'grip': 1, 'ring': 1, 'gem': 1}
PRIO = {'front': 1., 'back': 1., 'side': .9, 'sideM': .9, 'q': .7, 'qM': .7, 'qB': .7, 'qMB': .7}
def load():
    d = np.load(V.D + 'out/blade.npz'); G = {}
    for n in PIECES:
        g = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'])
        g['pid'] = np.where(d['blade_glow'] > 0, 'edge', 'face') if n == 'blade' else np.full(len(g['v']), n)
        G[n] = g
    return G
def base_views(fit=None):
    S = V.B_S; I = np.eye(3, dtype=F32)
    vs = {'front': dict(M=I, cx=V.B_FX, cy=V.B_V0, S=S), 'back': dict(M=np.diag([1, 1, -1]).astype(F32), cx=V.B_FX, cy=V.B_V0, S=S),
          'side': dict(M=np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], F32), cx=V.B_SX, cy=V.B_V0, S=S),
          'sideM': dict(M=np.array([[0, 0, -1], [0, 1, 0], [-1, 0, 0]], F32), cx=V.B_SX, cy=V.B_V0, S=S)}
    fit = fit or dict(yaw=.6, cx=474., roll=0.)
    Mq = PJ.rz(fit['roll']) @ PJ.ry(fit['yaw'])
    for k, D in (('q', (1, 1, 1)), ('qM', (-1, 1, 1)), ('qB', (1, 1, -1)), ('qMB', (-1, 1, -1))):
        vs[k] = dict(M=(Mq @ np.diag(D)).astype(F32), cx=fit['cx'], cy=V.B_V0, S=S)
    for k, vw in vs.items(): vw['name'] = k; vw['src'] = 'front' if k in ('front', 'back') else ('side' if k.startswith('side') else 'q'); vw['prio'] = PRIO[k]
    return vs
def fit_q(P, fg):
    sub = P[::5]; x0, x1 = V.B_VIEW_X['q']; ref = V.view_mask(fg, x0, x1); best = None
    def score(yaw, cx, roll):
        vw = dict(M=PJ.rz(roll) @ PJ.ry(yaw), cx=cx, cy=V.B_V0, S=V.B_S); return PJ.iou(PJ.sil(sub, vw, fg.shape, 3), ref)
    for yaw in np.linspace(-1.3, 1.3, 27):
        if abs(yaw) < .2: continue
        for cx in np.arange(455, 495, 5):
            s = score(yaw, cx, 0.)
            if best is None or s > best[0]: best = (s, yaw, cx, 0.)
    for _ in range(2):
        s0, y0, c0, r0 = best
        for yaw in np.linspace(y0 - .08, y0 + .08, 9):
            for cx in np.arange(c0 - 4, c0 + 4.1, 1.):
                for roll in np.linspace(r0 - .04, r0 + .04, 5):
                    s = score(yaw, cx, roll)
                    if s > best[0]: best = (s, yaw, cx, roll)
    print('3/4 fit: yaw %.3f cx %.1f roll %.3f IoU %.3f' % (best[1], best[2], best[3], best[0]), flush=True)
    return dict(yaw=float(best[1]), cx=float(best[2]), roll=float(best[3]), iou=float(best[0]))
def guard_ok(kind, c):
    H, S, Vv = V.hsv_n(c)
    gold = (H > 22) & (H < 64) & (S > .5) & (Vv > .3)
    green = (H > 50) & (H < 175) & (S > .1) & ~((H < 64) & (S > .5))
    silver = (S < .33) & (Vv > .35) & ~((H > 45) & (H < 100) & (S > .2))
    leather = (H < 36) & (S > .4) & (Vv > .12) & (Vv < .8)
    if kind == 'edge': return green | silver
    if kind == 'face': return silver & ~gold
    if kind in ('guard', 'ring'): return gold
    if kind == 'grip': return leather & ~gold
    if kind == 'gem': return ((H > 80) & (H < 175) & (S > .3)) | (gold & (kind == 'gem') & False)
    return np.ones(len(c), bool)
REG = ['guard', 'grip', 'ring', 'gem']
def paint(G, views, log):
    rgb, fg, _ = V.blade_sheet(); okfg = ndi.binary_dilation(fg, iterations=1); img = V.bleed(rgb, fg)
    allv = np.concatenate([G[n]['v'] for n in PIECES]); allpid = np.concatenate([G[n]['pid'] for n in PIECES])
    PIDS = sorted(set(allpid)); pidx = {p: i for i, p in enumerate(PIDS)}; allid = np.array([pidx[p] for p in allpid], np.int32)
    VW = {}
    for k, vw in views.items():
        u, v, d = PJ.project(allv, vw); zb = PJ.zbuf(u, v, d, fg.shape, 2); im = PJ.idmap(u, v, d, allid, zb, fg.shape, 2)
        inter = np.full(fg.shape, -1, np.int32)
        for p, i in pidx.items():
            mk = im == i
            if mk.any():
                mk = ndi.binary_closing(mk, iterations=2)          # the dense splats leave pinholes; close them before eroding
                e = ERODE.get(p, 1); inter[ndi.binary_erosion(mk, iterations=e) if e else mk] = i
        VW[k] = dict(zb=zb, inter=inter, im=im)
    # registration shifts for the small parts (per drawing; the mirrored copies of a view reuse it, mirrored)
    shifts = {}
    flat = rgb.reshape(-1, 3).astype(F32)
    for k in ('front', 'side', 'q'):
        im = VW[k]['im']
        for p in REG:
            mk = im == pidx[p]
            if mk.sum() < 30: continue
            gm = guard_ok(p, flat).reshape(fg.shape) & fg; ys, xs = np.nonzero(mk); best = (-1, 0, 0)
            for dv in range(-14, 15, 2):
                for du in range(-14, 15, 2):
                    sc = PJ.sample(gm, xs + du, ys + dv).mean() - .003 * np.hypot(du, dv)
                    if sc > best[0]: best = (sc, du, dv)
            s0 = PJ.sample(gm, xs, ys).mean()
            if best[0] < s0 + .03: best = (s0, 0, 0)
            shifts[(p, k)] = best[1:]; log.append(dict(part=p, view=k, shift=list(best[1:]), match0=round(float(s0), 3), match=round(float(best[0]), 3)))
    def shift_of(p, k):
        src = views[k]['src']; s = shifts.get((p, src), (0, 0))
        if k in ('sideM', 'qM', 'qMB'): return (-s[0], s[1]) if src == 'q' else s
        return s
    stats = {}
    for n in PIECES:
        g = G[n]; v = g['v']; nr = g['n']; N = len(v); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        my = np.array([pidx[p] for p in g['pid']], np.int32); kinds = np.unique(g['pid'])
        # how squarely a straight-on drawing (front / back / side) sees each vertex: the 3/4 drawing stays off those surfaces
        nd_st = np.max(np.stack([np.clip(nr @ PJ.vdir(views[k]), 0, 1) for k in ('front', 'back', 'side', 'sideM')]), 0)
        q_ok = np.clip((.8 - nd_st) / .25, 0, 1)
        for k, vw in views.items():
            u, vv, dep = PJ.project(v, vw); X = VW[k]
            vis = dep >= PJ.sample(X['zb'], u, vv) - .004
            nd = np.clip(nr @ PJ.vdir(vw), 0, 1)
            w = nd ** WEXP * vw['prio'] * vis * (PJ.sample(X['inter'], u, vv) == my)
            # the straight-on drawings win outright on the surfaces that face them (the 3/4 drawing only fills the turned surfaces)
            if vw['src'] != 'q': w = w * (1 + 40 * np.clip((nd - .55) / .3, 0, 1))
            else: w = w * q_ok
            su = u.copy(); sv = vv.copy()
            for p in kinds:
                du, dv = shift_of(p, k); sel = g['pid'] == p; su[sel] += du; sv[sel] += dv
            w = w * PJ.sample(okfg, su, sv)
            c = PJ.sample(img, su, sv).astype(F32)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard_ok(p, c[sel])
            acc += c * w[:, None]; wsum += w
        good = wsum > 1e-4; col = np.zeros((N, 3), F32); col[good] = acc[good] / wsum[good][:, None]
        for p in kinds:
            m = g['pid'] == p; src = m & good; dst = m & ~good
            if not dst.any(): continue
            if not src.any(): col[dst] = FALLBACK[p]; continue
            si = np.nonzero(src)[0]; di = np.nonzero(dst)[0]; tr = cKDTree(v[si]); kk = min(24, len(si)); _, j = tr.query(v[di], k=kk)
            if kk == 1: j = j[:, None]
            dots = np.einsum('ij,ikj->ik', nr[di], nr[si][j]); pick = np.argmax(dots > .5, 1)
            col[di] = col[si[j[np.arange(len(di)), pick]]]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-6s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
if __name__ == '__main__':
    t = time.time(); G = load(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, flush=True)
    rgb, fg, _ = V.blade_sheet(); allv = np.concatenate([G[n]['v'] for n in PIECES])
    fit = fit_q(allv, fg); json.dump(fit, open(V.D + 'out/blade_fit.json', 'w'))
    views = base_views(fit); ious = {}
    for nm in ('front', 'q', 'side'):
        x0, x1 = V.B_VIEW_X[nm]; ious[nm] = round(PJ.iou(PJ.sil(allv, views[nm], fg.shape), V.view_mask(fg, x0, x1)), 3)
    print('silhouette IoU', ious, flush=True)
    log = []; stats = paint(G, views, log)
    for l in log: print('shift', l)
    json.dump(dict(fit=fit, iou=ious, dense_tris=dense, painted=stats, shifts=log), open(V.D + 'out/blade_paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/blade_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'col', 'n')}, **{n + '_pid': G[n]['pid'] for n in PIECES})
    print('done', round(time.time() - t, 1))
