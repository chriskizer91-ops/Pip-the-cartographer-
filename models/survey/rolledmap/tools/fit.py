# Fit the drawing's camera (yaw, pitch, px per metre, picture position) and the roll's radius to the drawn outline (outline overlap,
# IoU); the roll is 0.70 m long (the card) and the ribbon is placed from sheet pixels through the camera, so it follows.
# Output: out/fit.json, dbg/fit.png (cyan = model outline, red = drawing outline)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
def raster(parts, proj, reg=V.REG):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1)
        for t in np.round(P[f] * 4).astype(np.int32): cv2.fillConvexPoly(m, t, 1, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def unpack(x):
    th, ph, s, u0, v0, r = x; return dict(th=float(np.radians(th)), ph=float(np.radians(ph)), s=float(s), u0=float(u0), v0=float(v0)), float(r)
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]
    def Lf(x):
        if not (5 < x[1] < 35) or not (-80 < x[0] < -20): return 2
        cam, r = unpack(x)
        try: return 1 - iou(raster(S.build(cam, r).values(), V.make_proj(cam)), ref)
        except Exception: return 2
    c = S.CAM0; x = np.array([np.degrees(c['th']), np.degrees(c['ph']), c['s'], c['u0'], c['v0'], S.R0]); print('start IoU %.4f' % (1 - Lf(x)))
    sc = np.array([4, 3, 30, 8, 8, .01])
    for ps in range(2):
        init = np.vstack([x] + [x + np.eye(6)[i] * sc[i] / (ps + 1) for i in range(6)])
        r = minimize(Lf, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=600, xatol=1e-3, fatol=1e-6)); x = r.x
        print('pass', ps, 'IoU %.4f' % (1 - r.fun), flush=True)
    cam, rr = unpack(x); m = raster(S.build(cam, rr).values(), V.make_proj(cam)); tot = iou(m, ref)
    json.dump(dict(cam=cam, r=rr, iou=tot), open(V.ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('yaw %.1f pitch %.1f px/m %.1f r %.3f' % (np.degrees(cam['th']), np.degrees(cam['ph']), cam['s'], rr), 'IoU all %.3f' % tot)
if __name__ == '__main__': main()
