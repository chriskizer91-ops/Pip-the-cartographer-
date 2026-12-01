# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the three blocks' places, turns and sizes (shapes.py)
# to the drawn outline (green screen) and to the drawn box corners (read off dbg/grid.png):
# score = 1 - outline overlap (IoU) + a small penalty per pixel of corner error. Block b is the reference (x = .5, z = 0, w = .5).
# Stage 1 fits the corners alone (least squares), stage 2 the outline + corners (Nelder-Mead).
# Output: out/fit.json (camera + params + IoU), dbg/fit.png (cyan = model outline, red = drawing, yellow = model corners)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize, least_squares
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
# drawn landmarks (sheet px): (block, sx, sz, top, u, v); v = None: only u is drawn clearly
LM = [('a', -1, 1, False, 75.7, 948.3), ('a', 1, 1, False, 188.3, 970.7), ('a', -1, 1, True, 75.0, 837.3),
      ('b', 1, 1, False, 318.3, 981.0), ('b', 1, -1, False, 406.7, 949.3), ('b', 1, -1, True, 410.0, 836.7), ('b', -1, 1, False, 220.0, None),
      ('c', -1, 1, True, 155.0, 737.3), ('c', 1, -1, True, 337.7, 738.3), ('c', 1, 1, True, 258.3, None), ('c', 1, 1, False, 258.3, 843.0)]     # the last: where c's front edge meets the caps below
K1 = ['xa', 'za', 'ra', 'wa', 'ha', 'hb', 'xc', 'zc', 'rc', 'wc', 'hc']      # rb = 0: block b faces +z exactly (the model frame)
def cam(c): return V.make_proj(dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])))
def mask(q, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for k in S.KEYS:
        v, f = S.fit_solid(q, k); u, vv, _ = proj(v); P = np.stack([u - X0, vv - Y0], 1)
        for t in f: cv2.fillConvexPoly(m, np.round(P[t] * 4).astype(np.int32), 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def lm_err(q, proj):
    e = []
    for k, sx, sz, top, u, v in LM:
        pu, pv, _ = proj(S.corner(q, k, sx, sz, top)[None]); e.append(pu[0] - u)
        if v is not None: e.append(pv[0] - v)
    return np.array(e)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def nm(loss, x0, sc, rounds=3, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'loss %.4f' % r.fun, flush=True)
    return x0, r.fun
def overlay(m, ref, rgb, q, pr):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    for k, sx, sz, top, u, v in LM:
        cv2.circle(img, (int((u - X0) * 3), int(((v if v else Y0 + 5)) - Y0) * 3), 5, (255, 0, 0), 1)
        pu, pv, _ = pr(S.corner(q, k, sx, sz, top)[None]); cv2.circle(img, (int((pu[0] - X0) * 3), int((pv[0] - Y0) * 3)), 3, (255, 255, 0), -1)
    return img
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; P = dict(S.P0)
    c0 = [np.radians(40), np.radians(18), 134., 300., 960.]
    def unpack(x): q = dict(P); q.update(zip(K1, x[5:])); return x[:5], q
    def ok(c, q):
        return (.2 < c[0] < 1.3 and np.radians(8) < c[1] < np.radians(45) and all(.3 < q['w' + k] < .75 and .6 < q['h' + k] < 1.4 for k in 'abc')
                and all(abs(q['r' + k]) < .6 for k in 'abc'))
    def R(x):
        c, q = unpack(x); return lm_err(q, cam(c))
    x0 = np.r_[c0, [P[k] for k in K1]]
    lo = np.r_[[.2, np.radians(8), 80, 200, 850], [-1, -.5, -.5, .35, .6, .6, -1, -1.2, -.5, .35, .6]]
    hi = np.r_[[1.3, np.radians(45), 200, 400, 1100], [0, 1, .5, .7, 1.3, 1.3, 1, .3, .5, .7, 1.3]]
    x = least_squares(R, np.clip(x0, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), x_scale=np.r_[[.05, .05, 5, 5, 5], [.05] * len(K1)]).x
    c, q = unpack(x); print('corners only: rms %.1f px' % np.sqrt((R(x) ** 2).mean()), 'IoU %.3f' % iou(mask(q, cam(c)), ref), flush=True)
    def L(x):
        c, q = unpack(x)
        if not ok(c, q): return 2
        pr = cam(c); return 1 - iou(mask(q, pr), ref) + .004 * np.abs(lm_err(q, pr)).mean()
    sc = np.r_[[.03, .03, 4, 3, 3], [.03] * len(K1)]
    x, _ = nm(L, x, sc, rounds=3, fev=2500, name='fit')
    c, q = unpack(x); pr = cam(c); m = mask(q, pr); a = iou(m, ref); err = float(np.abs(lm_err(q, pr)).mean())
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: float(v) for k, v in q.items()},
               iou=dict(outline=a, corner_px=err))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU outline %.3f corner error %.1f px' % (a, err),
          {k: round(v, 3) for k, v in q.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb, q, pr), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
