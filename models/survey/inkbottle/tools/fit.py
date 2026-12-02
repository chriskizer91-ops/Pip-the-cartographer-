# Fit the drawing's camera to the drawn outline (outline overlap, IoU): the yaw is held at the kit's -50 deg (an 8-sided bottle
# looks the same every 45 deg, so the octagon's own turn a0 is fitted instead), pitch, the base centre's picture position (u0, v0);
# px per metre is held (sculpt.py rescales the whole model to the card's 0.5 m height). Rings and the quill come from sheet pixels.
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
    a0, ph, u0, v0 = x; return dict(th=float(S.TH), ph=float(np.radians(ph)), s=float(S.CAM0['s']), u0=float(u0), v0=float(v0)), float(np.radians(a0))
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]
    def Lf(x):
        if not (4 < x[1] < 30): return 2
        cam, r = unpack(x)
        try: return 1 - iou(raster(S.build(cam, r).values(), V.make_proj(cam)), ref)
        except Exception: return 2
    c = S.CAM0; x = np.array([np.degrees(S.A00), np.degrees(c['ph']), c['u0'], c['v0']]); print('start IoU %.4f' % (1 - Lf(x)))
    sc = np.array([15, 3, 3, 4])
    for ps in range(2):
        init = np.vstack([x] + [x + np.eye(4)[i] * sc[i] / (ps + 1) for i in range(4)])
        r = minimize(Lf, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=300, xatol=1e-3, fatol=1e-6)); x = r.x
        print('pass', ps, 'IoU %.4f' % (1 - r.fun), flush=True)
    cam, rr = unpack(x); m = raster(S.build(cam, rr).values(), V.make_proj(cam)); tot = iou(m, ref)
    json.dump(dict(cam=cam, a0=rr, iou=tot), open(V.ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('yaw %.1f pitch %.1f px/m %.1f octagon turn %.1f' % (np.degrees(cam['th']), np.degrees(cam['ph']), cam['s'], np.degrees(rr)), 'IoU all %.3f' % tot)
if __name__ == '__main__': main()
