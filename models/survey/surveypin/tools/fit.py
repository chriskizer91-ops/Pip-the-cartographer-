# Check (and lightly tune) the shapes against the drawn outline. The camera is read off the drawing (views.py / shapes.CAM0: the
# flange's top ellipse gives the pitch, the pin's axis u0, the ground under the front stones v0, the knob-to-ground height the scale)
# and every shape is placed from measured sheet pixels through it, so the fit only nudges each stone (centre and half sizes in
# picture pixels, within 6 px) to the drawn outline of the cairn, one stone at a time.
# Output: out/fit.json (camera + pin profile + stones + grass + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        if len(f) == 0: continue
        u, vv, _ = proj(v); P = np.stack([u - X0, vv - Y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; cam = dict(S.CAM0); proj = V.make_proj(cam)
    ST = [list(s) for s in S.STONES0]; P = dict(S.PIN0)
    yy = np.mgrid[Y0:Y1, X0:X1][0]; base = yy >= 262
    def score(st):
        p = S.parts_custom(cam, P, st, S.GRASS0); m = raster(list(p.values()), proj); return iou(m & base, ref & base)
    r0 = score(ST); print('cairn IoU as measured %.4f' % r0)
    if not os.environ.get('SP_NOFIT'):
        for i in range(len(ST) - 1):                    # the last (back) stone is not drawn
            s0 = list(ST[i])
            def L(x):
                if np.abs(x - s0[:4]).max() > 6: return 2
                st = [list(s) for s in ST]; st[i][:4] = list(x); return 1 - score(st)
            init = np.vstack([s0[:4]] + [np.array(s0[:4]) + np.eye(4)[k] * 3 for k in range(4)])
            r = minimize(L, s0[:4], method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=60))
            ST[i][:4] = [float(a) for a in r.x]; print('stone', i, 'IoU %.4f' % (1 - r.fun), flush=True)
    p = S.parts_custom(cam, P, ST, S.GRASS0); m = raster(list(p.values()), proj); tot = iou(m, ref); rb = iou(m & base, ref & base)
    sup = S.supports(cam, ST); print('supports', sup); assert 'FLOATING' not in sup
    json.dump(dict(cam={k: float(v) for k, v in cam.items()}, P=P, stones=ST, grass=S.GRASS0, iou=dict(cairn=rb, all=tot), supports=sup), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(cam['th']), np.degrees(cam['ph']), cam['s']), 'IoU all %.3f cairn %.3f' % (tot, rb))
if __name__ == '__main__': main()
