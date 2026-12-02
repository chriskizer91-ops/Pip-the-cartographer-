# Fit the shell block and every drawing's camera together, by outline overlap with the drawn sandstone block (six drawings).
# The eyes (in front of the block in the front views) are ignored; the tucked drawing is the same block sitting on the ground.
import numpy as np, json, sys, os, cv2
from scipy import ndimage as ndi
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
rgb, fg, bg = V.sheet(); C = V.classes(rgb, fg)
sh = ndi.binary_closing(C['shell'], iterations=3); sh = ndi.binary_opening(sh, iterations=2)
H, Ss, Vv = V.hsv(rgb)
M = {}; IGN = {}
for k, r in V.REG.items():
    m = V.region(sh, r); lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = lab == 1 + int(np.argmax(sz))
    m = ndi.binary_fill_holes(m); M[k] = m
    ys, xs = np.nonzero(m); box = np.zeros_like(m); box[ys.min():ys.max(), xs.min():xs.max()] = True
    IGN[k] = V.region(fg & ~m & box & ndi.binary_dilation(m, iterations=25), r)     # crab parts next to the block: could hide it
    if k in ('back', 'q3', 'tuck'): IGN[k][:] = False
CAM0 = {'front': [0, .12, 217, 261, 381], 'q1': [.6, .12, 217, 690, 381], 'side': [np.pi / 2, .12, 217, 1125, 381],
        'q3': [2.4, .12, 217, 1490, 381], 'back': [np.pi, .12, 210, 1925, 381], 'tuck': [0, .2, 217, 1085, 664]}
FIXTH = {'front', 'side', 'back', 'tuck'}
# warm start: the cameras as last refined together with the crab (fit_crab.py), and the last block
if os.path.exists(V.ME + 'out/crab_fit.json'):
    for k, c in json.load(open(V.ME + 'out/crab_fit.json')).get('cams', {}).items(): CAM0[k] = [c['th'], c['ph'], c['s'], c['u0'], c['v0']]
if os.path.exists(V.ME + 'out/shell_fit.json'):
    _o = json.load(open(V.ME + 'out/shell_fit.json')); S.SHELL0.update({k: v for k, v in _o['shell'].items() if k in S.SHELL0})
    if 'tuck' in _o['cams']: c = _o['cams']['tuck']; CAM0['tuck'] = [c['th'], c['ph'], c['s'], c['u0'], c['v0']]
KEYS = list(S.SHELL0)
def views_of(x):
    q = dict(zip(KEYS, x[:len(KEYS)])); o = len(KEYS); cams = {}
    for k in V.REG:
        c = list(CAM0[k])
        if k == 'front': c[1] = x[o]; o += 1; c[3] = x[o]; o += 1     # front scale fixed: 1.2 m = 260 px
        else:
            if k not in FIXTH: c[0] = x[o]; o += 1
            n = 4 if k == 'tuck' else 3; c[1:1 + n] = x[o:o + n]; o += n   # the ground (y = 0 at z = 0) is the foot-tip row in the five views
        cams[k] = c
    return q, cams
def x0():
    x = [S.SHELL0[k] for k in KEYS]
    for k in V.REG:
        c = CAM0[k]
        if k == 'front': x += [c[1], c[3]]
        else:
            if k not in FIXTH: x += [c[0]]
            x += c[1:5] if k == 'tuck' else c[1:4]
    return np.array(x, np.float64)
def proj(c): return V.make_proj(dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4]))
def raster(P, c, reg, tuck=False):
    x0_, y0, x1, y1 = reg; Q = P.copy()
    if tuck: Q[:, 1] -= Q[:, 1].min()
    u, v, _ = proj(c)(Q); pts = np.stack([u - x0_, v - y0], 1).astype(np.float32)
    hh = cv2.convexHull(pts); m = np.zeros((y1 - y0, x1 - x0_), np.uint8); cv2.fillConvexPoly(m, np.round(hh * 4).astype(np.int32), 1, shift=2)
    return m.astype(bool)
REF = {k: (M[k][r[1]:r[3], r[0]:r[2]], IGN[k][r[1]:r[3], r[0]:r[2]]) for k, r in V.REG.items()}
def ious(x):
    q, cams = views_of(x); P = S.shell_pts(q); out = {}
    for k, r in V.REG.items():
        m = raster(P, cams[k], r, k == 'tuck'); ref, ig = REF[k]; mm = m & ~ig
        out[k] = (mm & ref).sum() / max(1, (mm | ref).sum())
    return out
def valid(q):
    return (q['hwT'] > .3 and q['hwB'] > .3 and q['zfT'] > q['zbT'] + .4 and q['zfB'] > q['zbB'] + .4 and q['yT'] > max(q['ybF'], q['ybB']) + .3
            and .02 < q['c'] < .7 and q['bS'] < .06 and .5 < q['cT'] < 3 and q['c'] * q['cT'] < .9
            and min(q['ybF'], q['ybB']) + .1 < min(q['yM'], q['yN']) < q['yT'] - .15 and .25 < q['hwM'] < .8 and .25 < q['hwN'] < .8 and min(q['bF'], q['bB'], q['bS'], q['bT'], q['bD']) >= 0 and min(q['ybF'], q['ybB']) > .1)
def loss(x):
    q, cams = views_of(x)
    if not valid(q): return 2
    for k, c in cams.items():
        if not (0 <= c[1] < .6): return 2
    I = ious(x); return 1 - np.mean(list(I.values()))
if __name__ == '__main__':
    x = x0(); sc = np.abs(x) * .06 + .02
    for k in V.REG: pass
    for it in range(4):
        init = np.vstack([x] + [x + np.eye(len(x))[i] * sc[i] for i in range(len(x))])
        r = minimize(loss, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=6000, xatol=1e-5, fatol=1e-7))
        x = r.x; sc *= .5; print('round', it, 'mean IoU %.4f' % (1 - r.fun), {k: round(float(v), 3) for k, v in ious(x).items()}, flush=True)
    q, cams = views_of(x)
    json.dump({'shell': {k: float(v) for k, v in q.items()}, 'cams': {k: dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])) for k, c in cams.items()},
               'iou': {k: float(v) for k, v in ious(x).items()}}, open(V.ME + 'out/shell_fit.json', 'w'), indent=1)
    # the tucked crab rests its block flat on its bottom face (sculpt.py): fit the tucked drawing's camera to that resting block
    ang = float(np.arctan2(q['ybF'] - q['ybB'], q['zfB'] - q['zbB'])); Rx = S.rotx(ang); PR = S.shell_pts(q) @ Rx.T
    reg = V.REG['tuck']; ref, ig = REF['tuck']
    def lt(c):
        if not (-.3 < c[0] < .6): return 2
        m = raster(PR, [0, c[0], c[1], c[2], c[3]], reg, True); return 1 - (m & ref).sum() / max(1, (m | ref).sum())
    c0 = np.array(cams['tuck'][1:], np.float64); sc_ = np.array([.03, 4, 3, 3])
    for it in range(3):
        r = minimize(lt, c0, method='Nelder-Mead', options=dict(initial_simplex=np.vstack([c0] + [c0 + np.eye(4)[i] * sc_[i] for i in range(4)]), maxfev=1500)); c0 = r.x; sc_ *= .5
    print('tucked drawing vs the resting block: IoU %.3f, pitch %.3f' % (1 - r.fun, c0[0]))
    out = json.load(open(V.ME + 'out/shell_fit.json')); out['cams']['tuck_rest'] = dict(th=0., ph=float(c0[0]), s=float(c0[1]), u0=float(c0[2]), v0=float(c0[3])); out['tuck_rest_iou'] = float(1 - r.fun)
    json.dump(out, open(V.ME + 'out/shell_fit.json', 'w'), indent=1)
    # overlay
    vis = (rgb * .5).astype(np.uint8); P = S.shell_pts(q)
    for k, r in V.REG.items():
        m = np.zeros(fg.shape, bool); m[r[1]:r[3], r[0]:r[2]] = raster(P, cams[k], r, k == 'tuck')
        e = lambda a: a & ~ndi.binary_erosion(a)
        vis[e(M[k])] = (255, 0, 0); vis[e(m)] = (0, 255, 255); vis[IGN[k]] = vis[IGN[k]] // 2 + 60
    cv2.imwrite(V.ME + 'dbg/fit_shell.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
