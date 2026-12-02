# Fit the cameras of the four drawings and the skater's shape to the drawn outlines (outline overlap, IoU), alternating:
# cameras (shape held) -> shape (cameras held) -> ... The top-down drawing's scale is fixed so the feet are 1.5 m across (left to
# right, outer pad edges: 411 px in that drawing); everything else is measured in that unit. Output out/fit.json, dbg/fit.png.
import numpy as np, json, sys, os, cv2, time
from scipy import ndimage as ndi
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
rgb, fg, bg = V.sheet()
REF = {k: fg[V.REG[k][1]:V.REG[k][3], V.REG[k][0]:V.REG[k][2]] for k in V.ORDER}
CAM0 = {'front': dict(th=0., ph=.08, s=420., u0=421., v0=380.), 'q': dict(th=1.15, ph=.1, s=300., u0=1230., v0=375.),
        'side': dict(th=np.pi / 2, ph=.06, s=295., u0=420., v0=818.), 'top': dict(th=np.pi / 2, ph=np.pi / 2 - 1e-4, s=274., u0=1241., v0=663.)}
CAMK = {'front': ['ph', 's', 'u0', 'v0'], 'q': ['th', 'ph', 's', 'u0', 'v0'], 'side': ['ph', 's', 'u0', 'v0'], 'top': ['u0', 'v0']}
CSC = {'th': .03, 'ph': .02, 's': 5, 'u0': 3, 'v0': 3}
def raster(hulls, cam, k):
    x0, y0, x1, y1 = V.REG[k]; m = np.zeros((y1 - y0, x1 - x0), np.uint8); pr = V.make_proj(cam)
    for P in hulls:
        u, v, _ = pr(P); pts = np.stack([u - x0, v - y0], 1).astype(np.float32); hh = cv2.convexHull(pts)
        cv2.fillConvexPoly(m, np.round(hh * 4).astype(np.int32), 1, shift=2)
    return m.astype(bool)
def ious(q, C):
    H = S.all_hulls(q); out = {}
    for k in V.ORDER:
        m = raster(H, C[k], k); r = REF[k]; out[k] = float((m & r).sum() / max(1, (m | r).sum()))
    return out
WV = {'front': 1., 'q': .7, 'side': 1., 'top': 1.}
def score(I): return sum(I[k] * WV[k] for k in I) / sum(WV.values())
def valid(q):
    if min(q['aw0'], q['aw1'], q['bex'], q['bery'], q['berz'], q['hw'], q['nw'], q['er'], q['rl'], q['pr'], q['pdh'], q['cw']) < .015: return False
    if q['rl'] < .022 or q['pdh'] < .05: return False
    if not (q['at1'] > q['as1'] > q['ab1'] and q['at0'] > q['ab0'] and q['ht'] > q['hm'] > q['hb'] and q['nt'] > q['nb']): return False
    if q['fky'] < .2 or q['rky'] < .2: return False
    if q['ab0'] < .48 or q['nt'] > q['at1']: return False
    # keep the head, collar, neck and abdomen in order, with a real notch at the neck (as in the top-down drawing)
    if not (q['af'] + .05 < q['hcz'] < q['hz'] - .06 < q['hz0'] - .2) or q['hcw'] < q['nw'] + .05 or q['aw1'] < q['aw0'] + .06 or q['nw'] < .07: return False
    if q['hcw'] > .24 or q['aw0'] > .18 or q['nw'] > .15: return False      # measured in the top-down drawing (the fit would widen them over the legs)
    if q['hct'] < q['ht'] - .02 or q['hcb'] < q['hb'] - .05: return False
    return True
FREE = [k for k in S.Q0 if k not in ('nz', 'c1z', 'c1y', 'c2z', 'c2y', 'cw', 'ex', 'er')]
def fit_shape(q, C, fev, keys=None):
    keys = keys or FREE
    def loss(x):
        qq = dict(q); qq.update(dict(zip(keys, x)))
        if not valid(qq): return 1
        return 1 - score(ious(qq, C))
    x = np.array([q[k] for k in keys]); sc = np.abs(x) * .06 + .01
    best = loss(x); step = sc.copy()
    for lvl in range(fev):
        for sweep in range(4):
            imp = False
            for i in np.random.default_rng(lvl * 10 + sweep).permutation(len(x)):
                for sgn in (1, -1):
                    y = x.copy(); y[i] += sgn * step[i]; l = loss(y)
                    if l < best - 1e-7:
                        x, best, imp = y, l, True
                        y2 = x.copy(); y2[i] += sgn * step[i]; l2 = loss(y2)      # keep going while it helps
                        while l2 < best - 1e-7: x, best = y2, l2; y2 = x.copy(); y2[i] += sgn * step[i]; l2 = loss(y2)
                        break
            if not imp: break
        step *= .5
    q.update(dict(zip(keys, map(float, x)))); return q
def fit_cams(q, C):
    H = S.all_hulls(q)
    for k in V.ORDER:
        keys = CAMK[k]; c0 = dict(C[k])
        def loss(x):
            c = dict(c0); c.update(dict(zip(keys, x)))
            if k == 'q' and not (.7 < c['th'] < 1.5): return 0
            if k in ('front', 'q') and not (.06 < c['ph'] < .35): return 0      # these sheets look a little down (the pad tops show)
            if k == 'side' and not (0 <= c['ph'] < .2): return 0
            m = raster(H, c, k); r = REF[k]; return -(m & r).sum() / max(1, (m | r).sum())
        x = np.array([c0[kk] for kk in keys], float); sc = np.array([CSC[kk] for kk in keys])
        for it in range(2):
            init = np.vstack([x] + [x + np.eye(len(x))[i] * sc[i] for i in range(len(x))])
            r = minimize(loss, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=300, xatol=1e-4, fatol=1e-6)); x = r.x; sc = sc * .5
        C[k].update(dict(zip(keys, map(float, x))))
    return C
def overlay(q, C, path):
    vis = (rgb * .55).astype(np.uint8); H = S.all_hulls(q); e = lambda a: a & ~ndi.binary_erosion(a)
    for k in V.ORDER:
        x0, y0, x1, y1 = V.REG[k]; m = np.zeros(fg.shape, bool); m[y0:y1, x0:x1] = raster(H, C[k], k)
        vis[e(V.region(fg, V.REG[k]))] = (255, 0, 0); vis[e(m)] = (0, 255, 255)
    cv2.imwrite(path, cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    t0 = time.time(); q = dict(S.Q0); C = {k: dict(v) for k, v in CAM0.items()}
    if os.path.exists(V.ME + 'out/fit.json') and '--fresh' not in sys.argv:
        J = json.load(open(V.ME + 'out/fit.json')); q.update(J['q']); C = J['cams']
    elif os.path.exists(V.ME + 'out/landmarks.json'):        # start from the landmark solve (lmfit.py)
        L = json.load(open(V.ME + 'out/landmarks.json')); C = L['cams']; p = L['pts']
        q.update(hy0=p['beak'][1], hz0=p['beak'][2], aty=p['tail'][1], atz=p['tail'][2], ex=p['eye'][0], ey=p['eye'][1], ez=p['eye'][2],
                 ffx=p['ff'][0], ffz=p['ff'][2], rfx=p['rf'][0], rfz=p['rf'][2], fkx=p['fk'][0], fky=p['fk'][1], fkz=p['fk'][2],
                 rkx=p['rk'][0], rky=p['rk'][1], rkz=p['rk'][2])
        print('from landmarks', {k: round(v, 3) for k, v in ious(q, C).items()}, flush=True)
    print('start', {k: round(v, 3) for k, v in ious(q, C).items()}, flush=True)
    if '--show' in sys.argv: overlay(q, C, V.ME + 'dbg/fit0.png'); sys.exit()
    if '--neck' in sys.argv:      # one-time start of the collar / neck shape from the measured top-down outline
        q.update(hcz=.43, hcw=.21, hct=q['ht'], hcb=q['hb'], nw=.13, af=.33, aw0=.15, hz=.62, hw=.15)
        print('neck start', {k: round(v, 3) for k, v in ious(q, C).items()}, flush=True)
    for rnd in range(int(os.environ.get('ROUNDS', 3))):
        if not os.environ.get('NOCAM'): C = fit_cams(q, C)
        print( {k: round(v, 3) for k, v in ious(q, C).items()}, round(time.time() - t0), 's', flush=True)
        q = fit_shape(q, C, int(os.environ.get('LEVELS', 4))); I = ious(q, C)
        print('shape', rnd, {k: round(v, 3) for k, v in I.items()}, 'mean %.4f' % score(I), round(time.time() - t0), 's', flush=True)
        json.dump({'q': q, 'cams': C, 'iou': I}, open(V.ME + 'out/fit.json', 'w'), indent=1)
    overlay(q, C, V.ME + 'dbg/fit.png')
