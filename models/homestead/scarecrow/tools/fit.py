# Check the shapes against the drawn outline: every part placed from measured sheet pixels through the drawing's camera (shapes.CAM0);
# a light per-part nudge (Nelder-Mead on a few numbers per part, within a few px) toward the drawn outline of its own region.
# Output: out/fit.json (camera + parameters + IoU), dbg/fit.png (cyan = model outline, red = drawing; parts tinted)
import numpy as np, json, sys, os, cv2, copy
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        if len(f) == 0: continue
        u, vv, _ = proj(v); Pp = np.stack([u - X0, vv - Y0], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; cam = dict(S.CAM0); proj = V.make_proj(cam); p = copy.deepcopy(S.PRM0)
    def get(q, k):
        for kk in k[:-1]: q = q[kk]
        return q[k[-1]]
    def put(q, k, x):
        for kk in k[:-1]: q = q[kk]
        if isinstance(q, tuple): raise TypeError
        q[k[-1]] = x
    for grp in ('torso', 'sleeveL', 'sleeveR', 'skirt_tip', 'skirt_val'):
        g = p[grp]
        if isinstance(g, dict):
            for kk, vv in list(g.items()):
                if isinstance(vv, tuple): g[kk] = list(vv)
        else: p[grp] = list(g)
    score = lambda: iou(raster(list(S.parts_custom(cam, p).values()), proj), ref)
    print('as measured IoU %.4f' % score())
    GROUPS = [   # (key path, max change)
        [(('hat', k), d) for k, d in (('u', 8), ('v', 8), ('roll', 6), ('pitch', 6), ('rc', 8), ('rt', 8), ('hc', 8), ('rb', 15), ('rbz', 15), ('droop', 15), ('fr', 8), ('fdrop', 15))],
        [(('head', k), 6) for k in ('u', 'v', 'rx', 'ry')],
        [(('sleeveL', 'sh', i), 8) for i in (1, 2)] + [(('sleeveL', 'wr', i), 8) for i in (0, 1, 2)],
        [(('sleeveR', 'sh', i), 8) for i in (1, 2)] + [(('sleeveR', 'wr', i), 8) for i in (0, 1, 2)],
        [(('torso', 'sh', 1), 6), (('torso', 'hem', 1), 6), (('torso', 'hem', 0), 6), (('torso', 'hem_tip'), 6), (('skirt_tip', 0), 6), (('skirt_tip', 1), 6)],
    ]
    if not os.environ.get('SC_NOFIT'):
        from scipy.optimize import minimize
        for grp in GROUPS:
            x0 = np.array([get(p, k) for k, d in grp], float); lim = np.array([d for k, d in grp], float)
            def L(x):
                if (np.abs(x - x0) > lim).any(): return 2
                for (k, d), xv in zip(grp, x): put(p, k, float(xv))
                return 1 - score()
            init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * lim[i] * .4 for i in range(len(x0))])
            r = minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=40 * len(x0)))
            for (k, d), xv in zip(grp, r.x): put(p, k, round(float(xv), 2))
            print(grp[0][0][0], 'IoU %.4f' % score(), flush=True)
    parts = S.parts_custom(cam, p); m = raster(list(parts.values()), proj); tot = iou(m, ref)
    json.dump(dict(cam={k: float(v) for k, v in cam.items()}, P=p, iou=tot), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .45).astype(np.uint8)
    rng = np.random.default_rng(3)
    for n, pv in parts.items():
        mm = raster([pv], proj); col = rng.integers(60, 255, 3); img[mm] = (img[mm] * .5 + col * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(cam['th']), np.degrees(cam['ph']), cam['s']), 'IoU all %.3f' % tot, 'tris', sum(len(f) for v, f in parts.values()))
if __name__ == '__main__': main()
