# Fit the crab under the block (body, claws, legs, eye stalks) to the whole drawn outline in the five standing drawings,
# with the cameras and the block from fit_shell.py held fixed. Output out/crab_fit.json and dbg/fit_crab.png.
import numpy as np, json, sys, os, cv2
from scipy import ndimage as ndi
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
rgb, fg, bg = V.sheet(); FS = json.load(open(V.ME + 'out/shell_fit.json')); CAMS = FS['cams']; SQ = FS['shell']
SP = S.shell_pts(SQ)
VIEWS = V.ORDER
REF = {k: fg[V.REG[k][1]:V.REG[k][3], V.REG[k][0]:V.REG[k][2]] for k in VIEWS}
PROJ = {k: V.make_proj(CAMS[k]) for k in VIEWS}
def raster(hulls, k):
    x0, y0, x1, y1 = V.REG[k]; m = np.zeros((y1 - y0, x1 - x0), np.uint8); pr = PROJ[k]
    for P in hulls:
        u, v, _ = pr(P); pts = np.stack([u - x0, v - y0], 1).astype(np.float32); hh = cv2.convexHull(pts)
        cv2.fillConvexPoly(m, np.round(hh * 4).astype(np.int32), 1, shift=2)
    return m.astype(bool)
def ious(q):
    H = [SP] + S.crab_hulls(q); out = {}
    for k in VIEWS:
        m = raster(H, k); r = REF[k]; out[k] = (m & r).sum() / max(1, (m | r).sum())
    return out
FREE = [k for k in S.CRAB0 if k not in ('ex', 'ey', 'ez', 'er', 'sr', 'lw1', 'lw2', 'lw3', 'la', 'fl', 'fr', 'fd', 'fdn')]   # leg thickness and the fingers: read off the drawings
# the cameras are refined too (pitch, scale, position; the yaw of the two three-quarter drawings): the feet must all stand on the drawn ground
CF = [(k, a) for k in VIEWS for a in (['th'] if k in ('q1', 'q3') else []) + ['ph'] + (['s'] if k != 'front' else []) + ['u0']]
def unpack(x):
    q = dict(S.CRAB0); q.update(dict(zip(FREE, x[:len(FREE)])))
    for (k, a), val in zip(CF, x[len(FREE):]): CAMS[k][a] = float(val)
    for k in VIEWS: PROJ[k] = V.make_proj(CAMS[k])
    return q
def loss(x):
    q = unpack(x)
    if any(not (0 <= CAMS[k]['ph'] < .4) for k in VIEWS): return 2
    if min(q[k] for k in ('brx', 'bry', 'brz', 'crx', 'cry', 'crz', 'lw1', 'lw2', 'lw3', 'fl', 'fr', 'ar')) < .02 or not (.2 < q['la'] < .85): return 2
    if any(q['k%dy' % i] < q['by'] - .1 for i in range(4)): return 2
    # keep it a crab: the body stays under the block, the pincer fingers stay horn-shaped (as drawn)
    if q['brx'] > .5 or q['crz'] < .2: return 2
    I = ious(q); return 1 - np.mean(list(I.values())) + .3 * (1 - I['front'])
SHM = {}
def shell_ious():
    import fit_shell as FSH
    out = {}
    for k in VIEWS:
        c = CAMS[k]; m = FSH.raster(SP, [c['th'], c['ph'], c['s'], c['u0'], c['v0']], V.REG[k]); ref, ig = FSH.REF[k]; mm = m & ~ig
        out[k] = float((mm & ref).sum() / max(1, (mm | ref).sum()))
    return out
def overlay(q, path):
    vis = (rgb * .55).astype(np.uint8); H = [SP] + S.crab_hulls(q)
    e = lambda a: a & ~ndi.binary_erosion(a)
    for k in VIEWS:
        x0, y0, x1, y1 = V.REG[k]; m = np.zeros(fg.shape, bool); m[y0:y1, x0:x1] = raster(H, k)
        vis[e(V.region(fg, V.REG[k]))] = (255, 0, 0); vis[e(m)] = (0, 255, 255)
    cv2.imwrite(path, cv2.cvtColor(vis[40:400], cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    q0 = dict(S.CRAB0)
    if os.path.exists(V.ME + 'out/crab_fit.json') and '--fresh' not in sys.argv: q0.update(json.load(open(V.ME + 'out/crab_fit.json'))['crab'])
    q0['brx'] = min(q0['brx'], .48)
    for k in ('lw1', 'lw2', 'lw3', 'la'): q0[k] = S.CRAB0[k]
    print('start', {k: round(float(v), 3) for k, v in ious(q0).items()}); overlay(q0, V.ME + 'dbg/fit_crab0.png')
    if '--show' in sys.argv: sys.exit()
    if os.path.exists(V.ME + 'out/crab_fit.json') and '--fresh' not in sys.argv:
        for k, c in json.load(open(V.ME + 'out/crab_fit.json')).get('cams', {}).items(): CAMS[k].update(c)
    x = np.array([q0[k] for k in FREE] + [CAMS[k][a] for k, a in CF]); sc = np.r_[np.abs(x[:len(FREE)]) * .08 + .015, [{'th': .03, 'ph': .02, 's': 3, 'u0': 3}[a] for k, a in CF]]
    for it in range(int(os.environ.get('ROUNDS', 3))):
        init = np.vstack([x] + [x + np.eye(len(x))[i] * sc[i] for i in range(len(x))])
        r = minimize(loss, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=int(os.environ.get('FEV', 5000)), xatol=1e-5, fatol=1e-7))
        x = r.x; sc *= .5; print('round', it, {k: round(float(v), 3) for k, v in ious(unpack(x)).items()}, flush=True)
    # then a pattern search (one value at a time, shrinking steps): Nelder-Mead stalls with this many values
    best = loss(x); step = sc * 2
    for lvl in range(int(os.environ.get('LEVELS', 4))):
        for sweep in range(6):
            imp = False
            for i in np.random.default_rng(lvl * 10 + sweep).permutation(len(x)):
                for sgn in (1, -1):
                    y = x.copy(); y[i] += sgn * step[i]; l = loss(y)
                    if l < best - 1e-7: x, best, imp = y, l, True; break
            if not imp: break
        step *= .5; print('pattern level', lvl, {k: round(float(v), 3) for k, v in ious(unpack(x)).items()}, flush=True)
    q = unpack(x)
    json.dump({'crab': {k: float(v) for k, v in q.items()}, 'cams': {k: CAMS[k] for k in VIEWS}, 'shell_iou': shell_ious(), 'iou': {k: float(v) for k, v in ious(q).items()}}, open(V.ME + 'out/crab_fit.json', 'w'), indent=1)
    overlay(q, V.ME + 'dbg/fit_crab.png')
