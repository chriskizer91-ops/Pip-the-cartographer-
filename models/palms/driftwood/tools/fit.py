# Fit the driftwood limbs' picture points (u, v) and radii to the drawn outline (outline overlap, IoU), camera held at the K1
# sheet's 15 deg pitch. Output: out/fit.json, dbg/fit.png (cyan = model outline, red = drawing outline)
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
def raster(parts, proj, reg=V.REG):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for p in parts:
        v, f = p[0], p[1]; u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1)
        for t in np.round(P[f] * 4).astype(np.int32): cv2.fillConvexPoly(m, t, 1, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def overlay(m, ref, rgb, Z=3):
    x0, y0, x1, y1 = V.REG; img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); return cv2.resize(img, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    L0 = copy.deepcopy(S.LIMBS); keys = [(n, i) for n in L0 for i in range(len(L0[n][1]))]
    base = np.array([[L0[n][1][i][0], L0[n][1][i][1], L0[n][1][i][2]] for n, i in keys])
    def unpack(x):
        d = x.reshape(-1, 3); L = {n: (k, list(nodes)) for n, (k, nodes) in L0.items()}
        for j, (n, i) in enumerate(keys): u, v, r, h = L[n][1][i]; L[n][1][i] = (float(d[j, 0]), float(d[j, 1]), float(d[j, 2]), h)
        return L
    def L(x):
        d = x.reshape(-1, 3)
        if np.abs(d[:, :2] - base[:, :2]).max() > 10 or (d[:, 2] < .5 * base[:, 2]).any() or (d[:, 2] > 1.5 * base[:, 2]).any(): return 2
        return 1 - iou(raster(S.build(cam, unpack(x)).values(), proj), ref)
    x = base.ravel().copy(); print('start IoU %.4f' % (1 - L(x)))
    sc = np.tile([3, 3, 3], len(keys)); nP = len(x)
    for ps in range(2):
        init = np.vstack([x] + [x + np.eye(nP)[i] * sc[i] / (ps + 1) for i in range(nP)])
        r = minimize(L, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=2500, xatol=1e-2, fatol=1e-6)); x = r.x
        print('pass', ps, 'IoU %.4f' % (1 - r.fun), flush=True)
    Lf = unpack(x); m = raster(S.build(cam, Lf).values(), proj); tot = iou(m, ref)
    json.dump(dict(cam=cam, limbs=Lf, iou=tot), open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb, 2), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
