# Fit the three coconuts' picture centres, radii, spins and tilts to the drawn outline (outline overlap, IoU), camera held at the K1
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
KEYS = ('u', 'v', 'r', 'spin', 'tilt')
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    N = copy.deepcopy(S.NUTS0)
    def unpack(x): return [{k: float(x[i * 5 + j]) for j, k in enumerate(KEYS)} for i in range(3)]
    x0_ = np.array([d[k] for d in N for k in KEYS])
    def L(x):
        n = unpack(x)
        if any(abs(d['tilt']) > 50 or abs(d['u'] - e['u']) > 15 or abs(d['v'] - e['v']) > 15 for d, e in zip(n, N)): return 2
        return 1 - iou(raster(S.build(cam, n).values(), proj), ref)
    print('start IoU %.4f' % (1 - L(x0_)))
    sc = np.tile([3, 3, 2, 15, 8], 3); x = x0_
    for ps in range(2):
        init = np.vstack([x] + [x + np.eye(15)[i] * sc[i] / (ps + 1) for i in range(15)])
        r = minimize(L, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=1500, xatol=1e-3, fatol=1e-6)); x = r.x
        print('pass', ps, 'IoU %.4f' % (1 - r.fun), flush=True)
    n = unpack(x); m = raster(S.build(cam, n).values(), proj); tot = iou(m, ref)
    json.dump(dict(cam=cam, nuts=n, iou=tot), open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
