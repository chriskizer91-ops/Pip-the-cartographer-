# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the block's shape parameters (shapes.py) to the drawn
# outline (green screen) and to the four drawn top-face corners (read off dbg/grid.png): score = outline overlap (IoU) minus a small
# penalty per pixel of corner error. The starting camera comes from the drawn top face (yaw ~45 deg, pitch ~17 deg, ~160 px per metre).
# Output: out/fit.json (camera + params + IoU), dbg/fit.png (cyan = model outline, red = drawing, yellow = model top corners)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
TOP = np.array([(590, 890), (697, 856), (597, 828), (486, 862)], np.float64)    # drawn top corners: +x+z, +x-z, -x-z, -x+z
K1 = ['hB', 'hM', 'hE', 'yM', 'yE', 'cB', 'cM', 'cE', 'a']
def cam(c): return V.make_proj(dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])))
def mask(q, proj):
    v, f = S.block(q); u, vv, _ = proj(v); P = np.stack([u - X0, vv - Y0], 1); m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for t in f: cv2.fillConvexPoly(m, np.round(P[t] * 4).astype(np.int32), 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def corners_px(q, proj): u, v, _ = proj(S.top_corners(q)); return np.stack([u, v], 1)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def nm(loss, x0, sc, rounds=3, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'loss %.4f' % r.fun, flush=True)
    return x0, r.fun
def overlay(m, ref, rgb, cp):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); img = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    for (x, y) in TOP: cv2.circle(img, (int((x - X0) * 3), int((y - Y0) * 3)), 5, (255, 0, 0), 1)
    for (x, y) in cp: cv2.circle(img, (int((x - X0) * 3), int((y - Y0) * 3)), 3, (255, 255, 0), -1)
    return img
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; P = dict(S.P0)
    c0 = [np.radians(45), np.radians(17), 159., 594., 940.]
    def unpack(x): q = dict(P); q.update(zip(K1, x[5:])); return x[:5], q
    def L(x):
        c, q = unpack(x)
        if not (.3 < c[0] < 1.3 and np.radians(5) < c[1] < np.radians(35)): return 2
        if not (0 < q['yM'] < q['yE'] and .85 < q['a'] < 1.2): return 2
        if min(q[k] for k in ('cB', 'cM', 'cE')) < .005 or max(q[k] for k in ('cB', 'cM', 'cE')) > .2: return 2
        if min(q['hB'], q['hM'], q['hE']) < .3: return 2
        pr = cam(c); m = mask(q, pr); err = np.linalg.norm(corners_px(q, pr) - TOP, axis=1).mean()
        return 1 - iou(m, ref) + .006 * err
    x0 = np.r_[c0, [P[k] for k in K1]]
    sc = np.r_[[.05, .04, 6, 4, 4], [max(abs(P[k]) * .08, .01) for k in K1]]
    x, _ = nm(L, x0, sc, rounds=3, fev=2500, name='fit')
    x, _ = nm(L, x, sc * .25, rounds=2, fev=2000, name='refine')
    c, q = unpack(x); pr = cam(c); m = mask(q, pr); cp = corners_px(q, pr); a = iou(m, ref); err = float(np.linalg.norm(cp - TOP, axis=1).mean())
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: float(v) for k, v in q.items()},
               EO=[], iou=dict(outline=a, corner_px=err))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU outline %.3f top-corner error %.1f px' % (a, err),
          {k: round(v, 3) for k, v in q.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb, cp), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
