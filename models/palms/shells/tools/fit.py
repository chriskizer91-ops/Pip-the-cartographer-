# Fit the four shells' measured picture outlines (small shifts and scales per shell, the conch's ring radii) to the drawn outline
# (outline overlap, IoU), camera held at the K1 sheet's 15 deg pitch. Output: out/fit.json, dbg/fit.png (cyan = model outline, red = drawing outline)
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
# per shell: picture shift (du, dv) and scale about its own picture centre (k); the conch also its two ring radii
def apply(base, x):
    out = copy.deepcopy(base); j = 0
    for n in ('big', 'pink', 'cream', 'conch'):
        du, dv, k = x[j:j + 3]; j += 3; d = out[n]
        pts = [p for p in ('H', 'T', 'C1', 'C2', 'S') if p in d]; lists = [p for p in ('R', 'ears') if p in d]
        allp = np.array([d[p] for p in pts] + [q for p in lists for q in d[p]]); c = allp.mean(0)
        t = lambda q: tuple(float(z) for z in (c + k * (np.array(q) - c) + (du, dv)))
        for p in pts: d[p] = t(d[p])
        for p in lists: d[p] = [t(q) for q in d[p]]
        if n == 'conch': d['r1'] *= k * x[j]; d['r2'] *= k * x[j + 1]; j += 2
    return out
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    x0_ = np.array([0, 0, 1.] * 4 + [1, 1.])
    def L(x):
        if np.any(np.abs(x[[0, 1, 3, 4, 6, 7, 9, 10]]) > 6) or np.any(np.abs(x[[2, 5, 8, 11, 12, 13]] - 1) > .15): return 2
        return 1 - iou(raster(S.build(cam, apply(S.SHELLS0, x)).values(), proj), ref)
    print('start IoU %.4f' % (1 - L(x0_)), flush=True)
    sc = np.array([2, 2, .04] * 4 + [.06, .06]); x = x0_; nx = len(x)
    if os.environ.get('NOFIT') is None:
        for ps in range(2):
            init = np.vstack([x] + [x + np.eye(nx)[i] * sc[i] / (ps + 1) for i in range(nx)])
            r = minimize(L, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=1200, xatol=1e-3, fatol=1e-6)); x = r.x
            print('pass', ps, 'IoU %.4f' % (1 - r.fun), flush=True)
    sh = apply(S.SHELLS0, x); m = raster(S.build(cam, sh).values(), proj); tot = iou(m, ref)
    json.dump(dict(cam=cam, shells=sh, x=[float(z) for z in x], iou=tot), open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
