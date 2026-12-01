# Paint the dense Star Compass from sheet A (refs/batch4/star_compass_a.png): the OPEN drawing (left) is projected onto the model posed
# open, the CLOSED drawing (right) onto the model posed closed, each depth-tested and weighted by |n.d|^4. The cameras (scale, centre,
# how far the camera looks down) and the lid's opening angle are fitted to the two outlines first. Every part only takes pixels inside its
# own outline as the model sees it (a part-ID render) that pass its colour guard (gold parts gold, the lid's inside brown, ...).
# What neither drawing shows (the back of the case, the top of the case and lid behind the hinge) takes the colour of the nearest painted
# surface of the same part that faces the same way, with the back mirrored from the front (z -> -z).
import numpy as np, cv2, sys, os, time, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import views as V, proj as PJ
F32 = np.float32; WEXP = 4
INFO = json.load(open(V.D + 'out/compass.json')); PIDS = INFO['pids']; HINGE = np.array(INFO['hinge'], F32)
PIECES = ['case', 'lid', 'needle']
FALLBACK = {'bezel': (226, 160, 40), 'face': (246, 228, 196), 'lid_in': (150, 70, 35), 'lid_rim': (230, 165, 40), 'lid_out': (232, 160, 40), 'star': (240, 190, 70),
            'hinge_g': (232, 172, 50), 'hinge_b': (140, 72, 40), 'plate': (130, 64, 34), 'stud': (240, 180, 50), 'needle': (250, 200, 60), 'ngem': (250, 200, 70)}
ERODE = {'face': 2, 'lid_in': 2, 'bezel': 1, 'lid_out': 1}
OPEN_X = (0, 760); CLOSED_X = (760, 1536)
def load():
    d = np.load(V.D + 'out/compass.npz'); G = {}
    for n in PIECES: G[n] = dict(v=d[n + '_v'], f=d[n + '_f'], n=d[n + '_n'], pid=np.array(PIDS)[d[n + '_pid']])
    return G
def lid_rot(theta):
    """the lid swings about the hinge axis (x): rotation.x = -theta; theta = 0 closed, ~pi = flat open"""
    return PJ.rx(-theta)
def pose(G, theta):
    out = {}
    for n in PIECES:
        v, nr = G[n]['v'], G[n]['n']
        if n == 'lid' and theta:
            Rm = lid_rot(theta); h = np.array([0, HINGE[1], HINGE[2]], F32); v = (v - h) @ Rm.T + h; nr = nr @ Rm.T
        out[n] = (v.astype(F32), nr.astype(F32))
    return out
def view(fit):
    return dict(M=PJ.rx(fit['pitch']), cx=fit['cx'], cy=fit['cy'], S=fit['S'])
def fit_view(G, fg, xr, open_):
    ref = V.view_mask(fg, *xr); sub = {n: dict(v=G[n]['v'][::9], n=G[n]['n'][::9]) for n in PIECES}
    ys, xs = np.nonzero(ref); w0 = xs.max() - xs.min()
    def score(p):
        Pp = pose(sub, p['theta'] if open_ else 0.); allv = np.concatenate([Pp[n][0] for n in PIECES])
        return PJ.iou(PJ.sil(allv, view(p), fg.shape, 3), ref)
    best = dict(S=w0 / .66, cx=(xs.min() + xs.max()) / 2, cy=(ys.min() + ys.max()) / 2 + (110 if open_ else 20), pitch=.3, theta=2.6 if open_ else 0.)
    bs = score(best)
    bestc = best
    if open_:          # coarse search over the camera tilt and the lid angle (both signs of the tilt)
        # the camera looks down on the compass (the face is drawn as a 0.92 ellipse) and the lid stops at flat-open: the outline alone
        # cannot tell a lid leaning back from one leaning forward, so the search keeps to that reading
        for pitch in np.linspace(0, .6, 13):
            for th in np.linspace(1.8, 3.0, 13):
                p = dict(best, pitch=pitch, theta=th); s = score(p)
                if s > bs: bs, bestc = s, p
        best = bestc
    steps = dict(S=40., cx=12., cy=12., pitch=.08, theta=.12)
    for it in range(7):
        for k in (['S', 'cx', 'cy', 'pitch'] + (['theta'] if open_ else [])):
            for sgn in (1, -1):
                while True:
                    p = dict(best); p[k] += sgn * steps[k]
                    if open_ and not (1.8 <= p['theta'] <= 3.0 and 0 <= p['pitch'] <= .7): break
                    s = score(p)
                    if s > bs: bs, best = s, p
                    else: break
        steps = {k: v * .5 for k, v in steps.items()}
    best['iou'] = bs; print(('open' if open_ else 'closed'), 'fit', {k: round(float(v), 3) for k, v in best.items()}, flush=True)
    return {k: float(v) for k, v in best.items()}
def guard_ok(kind, c):
    H, S, Vv = V.hsv_n(c)
    gold = (H > 18) & (H < 66) & (S > .5) & (Vv > .3)
    brown = (H < 40) & (S > .42) & (Vv > .12) & (Vv < .8)
    bgish = (H > 22) & (H < 36) & (S > .3) & (S < .46) & (Vv > .8)
    if kind in ('bezel', 'lid_rim', 'hinge_g', 'stud'): return gold
    if kind in ('lid_in', 'hinge_b', 'plate'): return brown & ~(gold & (Vv > .75))
    if kind in ('needle', 'ngem'): return (H > 15) & (H < 70) & (S > .35) & (Vv > .5)
    if kind == 'face':      # not the dark brown rim ring drawn round the face, not the needle's yellow (the needle turns: no ghost of it)
        return ~bgish & ~((H < 30) & (S > .5) & (Vv < .62)) & ~((H > 34) & (H < 62) & (S > .5) & (Vv > .85))
    if kind in ('lid_out', 'star'): return ~bgish
    return np.ones(len(c), bool)
def needle_px(rgb):
    """the drawn needle on the open drawing's face: the saturated bright yellow / orange star round the centre"""
    H, S, Vv = [a.reshape(rgb.shape[:2]) for a in V.hsv_n(rgb.reshape(-1, 3).astype(F32))]
    Y, X = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]; ell = ((X - 424.5) / 205) ** 2 + ((Y - 648.5) / 195) ** 2 < 1
    m = ndi.binary_opening((S > .6) & (Vv > .8) & (H > 25) & (H < 64) & ell, iterations=1)
    lab, n = ndi.label(m); near = np.hypot(X - 424, Y - 628) < 50; ks, cnt = np.unique(lab[near & (lab > 0)], return_counts=True)
    nd = ndi.binary_fill_holes(ndi.binary_closing(np.isin(lab, ks[cnt > 30]), iterations=3))
    return ndi.binary_dilation(nd, iterations=3)
NEEDLE_PX = None
def paint(G, fits, log):
    global NEEDLE_PX
    rgb, fg, _ = V.compass_sheet('a'); NEEDLE_PX = needle_px(rgb); okfg = ndi.binary_dilation(fg, iterations=1); img = V.bleed(rgb, fg)
    pidx = {p: i for i, p in enumerate(PIDS)}
    views = []
    for name, xr, theta in (('open', OPEN_X, fits['open']['theta']), ('closed', CLOSED_X, 0.)):
        Pp = pose(G, theta); vw = view(fits[name]); vw.update(name=name, theta=theta, xr=xr, P=Pp)
        allv = np.concatenate([Pp[n][0] for n in PIECES]); allid = np.concatenate([np.array([pidx[p] for p in G[n]['pid']], np.int32) for n in PIECES])
        u, v, d = PJ.project(allv, vw); zb = PJ.zbuf(u, v, d, fg.shape, 2); im = PJ.idmap(u, v, d, allid, zb, fg.shape, 2)
        inter = np.full(fg.shape, -1, np.int32)
        for p, i in pidx.items():
            mk = im == i
            if mk.any():
                mk = ndi.binary_closing(mk, iterations=2); e = ERODE.get(p, 1); inter[ndi.binary_erosion(mk, iterations=e) if e else mk] = i
        vm = np.zeros(fg.shape, bool); vm[:, xr[0]:xr[1]] = True
        vw.update(zb=zb, inter=inter, vm=vm); views.append(vw)
    # registration: the face and the needle may sit a little off in the drawing (the needle is drawn above the face's centre); find the
    # shift that lands the most cream (face) / drawn-needle pixels inside their own projected outline (searched within +-12 px, a mild preference for no shift)
    shifts = {}; flat = rgb.reshape(-1, 3).astype(F32); Hh, Ss, Vv = V.hsv_n(flat)
    regm = {'face': ((Ss < .42) & (Vv > .8)).reshape(fg.shape), 'needle': NEEDLE_PX}
    for vw in views:
        if vw['name'] != 'open': continue
        allv = np.concatenate([vw['P'][n][0] for n in PIECES]); allid = np.concatenate([np.array([pidx[p] for p in G[n]['pid']], np.int32) for n in PIECES])
        for p, gm in regm.items():
            mk = (vw['inter'] == pidx[p]); ys, xs = np.nonzero(mk); best = (-1, 0, 0)
            for dv in range(-30, 31, 2):
                for du in range(-12, 13, 2):
                    sc = PJ.sample(gm, xs + du, ys + dv).mean() - .003 * np.hypot(du, dv)
                    if sc > best[0]: best = (sc, du, dv)
            s0 = PJ.sample(gm, xs, ys).mean(); shifts[(p, 'open')] = best[1:] if best[0] > s0 + .02 else (0, 0)
            log.append(dict(part=p, view='open', shift=list(shifts[(p, 'open')]), match0=round(float(s0), 3), match=round(float(best[0]), 3)))
    shifts[('ngem', 'open')] = shifts.get(('needle', 'open'), (0, 0))
    stats = {}
    for n in PIECES:
        g = G[n]; N = len(g['v']); acc = np.zeros((N, 3), F32); wsum = np.zeros(N, F32)
        my = np.array([pidx[p] for p in g['pid']], np.int32); kinds = np.unique(g['pid'])
        for vw in views:
            v, nr = vw['P'][n]; u, vv, dep = PJ.project(v, vw)
            vis = dep >= PJ.sample(vw['zb'], u, vv) - .0025
            nd = np.clip(nr @ PJ.vdir(vw), 0, 1)
            w = nd ** WEXP * vis * (PJ.sample(vw['inter'], u, vv) == my)
            su = u.copy(); sv = vv.copy()
            for p in kinds:
                if (p, vw['name']) in shifts: sel = g['pid'] == p; su[sel] += shifts[(p, vw['name'])][0]; sv[sel] += shifts[(p, vw['name'])][1]
            w = w * PJ.sample(okfg & vw['vm'], su, sv)
            c = PJ.sample(img, su, sv).astype(F32)
            for p in kinds:
                sel = g['pid'] == p; w[sel] = w[sel] * guard_ok(p, c[sel])
            if n == 'case':
                # the face is flat and only the open drawing shows it: project that drawing straight on (the modelled needle does not
                # hide anything), except where the drawing shows the needle and its halo - the needle turns, so that patch is filled
                # from the plain cream round it (no ghost needle printed on the face)
                fsel = g['pid'] == 'face'
                w[fsel] = (vw['name'] == 'open') * ~PJ.sample(NEEDLE_PX, su[fsel], sv[fsel]) * guard_ok('face', c[fsel])
            acc += c * w[:, None]; wsum += w
        good = wsum > 1e-4
        col = np.zeros((N, 3), F32); col[good] = acc[good] / wsum[good][:, None]
        v = g['v']; nr = g['n']
        for p in kinds:
            m = g['pid'] == p; src = m & good; dst = m & ~good
            if not dst.any(): continue
            if not src.any(): col[dst] = FALLBACK[p]; continue
            if p == 'face':          # the patch under the needle is filled from the plain cream of the face, not the needle's halo
                _, S_, _ = V.hsv_n(col); src = src & (S_ < .4)
            si = np.nonzero(src)[0]; di = np.nonzero(dst)[0]
            # look up the mirror image through the case's mid plane too (backs borrow from fronts), keep the best normal match
            q = np.concatenate([v[di], v[di] * np.array([1, 1, -1], F32)]); qn = np.concatenate([nr[di], nr[di] * np.array([1, 1, -1], F32)])
            if p in ('bezel', 'lid_out'):
                # flat backs (the case back, the lid top behind the hinge): copy the drawn bezel / rim band at the same angle, so the back
                # gets the gold facets of the front ring instead of a smear of the face drawn inside it
                L0 = len(di); r = np.hypot(v[di, 0], v[di, 1]); flat = (np.abs(nr[di, 2]) > .6) & (r < .262)
                rr = np.where(r > 1e-6, r, 1.); ring = .272 if p == 'bezel' else .287
                q[L0:][flat, 0] = v[di][flat, 0] / rr[flat] * ring; q[L0:][flat, 1] = v[di][flat, 1] / rr[flat] * ring
                q[L0:][flat, 2] = .040 if p == 'bezel' else .088; qn[L0:][flat] = (0, 0, 1)
            tr = cKDTree(v[si]); kk = min(24, len(si)); dd, j = tr.query(q, k=kk)
            if kk == 1: j = j[:, None]; dd = dd[:, None]
            dots = np.einsum('ij,ikj->ik', qn, nr[si][j]); sc = dd + .02 * (1 - dots) + .5 * (dots < .5)
            a = np.argmin(sc, 1); best = sc[np.arange(len(q)), a]; jj = j[np.arange(len(q)), a]
            L = len(di); pick = np.where(best[:L] <= best[L:], jj[:L], jj[L:])
            col[di] = col[si[pick]]
        g['col'] = np.clip(col, 0, 255).astype(np.uint8); g['painted'] = good
        stats[n] = round(float(good.mean()), 3); print('%-7s painted from art %.1f%%' % (n, 100 * good.mean()), flush=True)
    return stats
if __name__ == '__main__':
    t = time.time(); G = load(); dense = int(sum(len(g['f']) for g in G.values())); print('dense triangles', dense, flush=True)
    rgb, fg, _ = V.compass_sheet('a')
    fits = {'open': fit_view(G, fg, OPEN_X, True), 'closed': fit_view(G, fg, CLOSED_X, False)}
    # cross-check against sheet B with the same model (fresh camera fits, nothing painted from it)
    rgbb, fgb, _ = V.compass_sheet('b')
    fits_b = {'open': fit_view(G, fgb, OPEN_X, True), 'closed': fit_view(G, fgb, CLOSED_X, False)}
    json.dump(dict(a=fits, b=fits_b), open(V.D + 'out/compass_fit.json', 'w'), indent=1)
    log = []; stats = paint(G, fits, log)
    for l in log: print('shift', l)
    json.dump(dict(fit=fits, fit_b=fits_b, dense_tris=dense, painted=stats, shifts=log), open(V.D + 'out/compass_paint.json', 'w'), indent=1)
    np.savez(V.D + 'out/compass_painted.npz', **{n + '_' + k: G[n][k] for n in PIECES for k in ('v', 'col', 'n', 'pid')})
    print('done', round(time.time() - t, 1))
