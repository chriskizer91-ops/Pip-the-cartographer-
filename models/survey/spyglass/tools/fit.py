# Fit each drawn view's camera (orthographic) to the game shapes by outline overlap (IoU): side view (row 1 middle), three-quarter
# (row 1 left, lens toward the viewer) and end view (row 1 right, the star end). Camera: alpha = turn about the model's x axis away
# from the side view (+ = toward the objective end), beta = pitch (camera above: sees +x), gamma = roll, s = px per metre, (u0, v0) =
# where the grip lands on the sheet. The shapes come straight from the side view's measured profile (shapes.py).
# Output: out/fit.json, dbg/fit_<view>.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
def cam_vectors(a, b, g):
    D1 = np.array([0, np.sin(a), np.cos(a)]); R1 = np.array([0, -np.cos(a), np.sin(a)]); U1 = np.array([1., 0, 0])
    D = np.cos(b) * D1 + np.sin(b) * U1; U = np.cos(b) * U1 - np.sin(b) * D1; R = R1
    R, U = np.cos(g) * R + np.sin(g) * U, np.cos(g) * U - np.sin(g) * R
    return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['a'], c['b'], c['g'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def raster(parts, proj, reg):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
KEYS = ['a', 'b', 'g', 's', 'u0', 'v0']
START = {'s': [0.0, 0.0, 0.0, 1 / S.K, 600., 140.5], 'q': [0.9, 0.05, 0.0, 1 / S.K, 240., 140.], 'e': [-np.pi / 2, 0.08, 0.0, 1 / S.K, 898., 140.]}
def fit_view(k, parts, ref):
    reg = V.REG[k]; r = ref[reg[1]:reg[3], reg[0]:reg[2]]
    def L(x):
        c = dict(zip(KEYS, x)); return 1 - iou(raster(parts, make_proj(c), reg), r)
    best = None
    starts = [START[k]] if k != 'q' else [[a, .05, 0, 1 / S.K, 240., 140.] for a in (.6, .9, 1.15)]
    for x0 in starts:
        x0 = np.array(x0, np.float64); sc = np.array([.12, .06, .03, 15, 4, 3])
        for it in range(2):
            init = np.vstack([x0] + [x0 + np.eye(6)[i] * sc[i] for i in range(6)])
            res = minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=500, xatol=1e-4, fatol=1e-5)); x0 = res.x; sc = sc * .4
        if best is None or res.fun < best[1]: best = (x0, res.fun)
    c = dict(zip(KEYS, map(float, best[0]))); return c, 1 - best[1]
def overlay(parts, proj, ref, rgb, reg):
    x0, y0, x1, y1 = reg; img = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); m = raster(parts, proj, reg); rr = ref[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(rr)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
def closed(p):
    return [p[n] for n in ('brass', 'wrap', 'lens', 'd1', 'd2', 'face', 'star')]
def main():
    rgb, fg = V.sheet(); p = S.parts(); parts = closed(p); out = {}
    for k in ('s', 'q', 'e'):
        c, sc = fit_view(k, parts, fg[k]); out[k] = dict(cam=c, iou=sc)
        print(k, 'IoU %.3f' % sc, {kk: round(v, 3) for kk, v in c.items()}, 'alpha %.1f deg pitch %.1f roll %.1f' % tuple(np.degrees([c['a'], c['b'], c['g']])), flush=True)
        cv2.imwrite(ME + f'dbg/fit_{k}.png', cv2.cvtColor(overlay(parts, make_proj(c), fg[k], rgb, V.REG[k]), cv2.COLOR_RGB2BGR))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
if __name__ == '__main__': main()
