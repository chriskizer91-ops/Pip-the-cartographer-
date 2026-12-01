# Fit each drawn view's camera (orthographic) to the game shapes by outline overlap (IoU): side view (row 2 middle), three-quarter
# (row 2 left, the open bell toward the viewer) and end view (row 2 right). Camera: yaw = turn about y from the side view (camera at +x;
# + = toward the bell end, 90 deg = straight at the bell), pitch (+ = camera above), roll, s = px per metre, (u0, v0) = where the
# mouthpiece's lip lands on the sheet. Output: out/fit.json, dbg/fit_<view>.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
def cam_vectors(a, b, g):
    D = np.array([np.cos(a) * np.cos(b), np.sin(b), np.sin(a) * np.cos(b)])          # toward the camera
    R = np.cross([0, 1., 0], D); R /= np.linalg.norm(R); U = np.cross(D, R)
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
START = {'s': [0.0, 0.0, 0.0, 1 / S.K, 720., 351.], 'q': [0.7, 0.0, 0.0, 1 / S.K, 336., 336.], 'e': [np.pi / 2 - .05, 0.08, 0.0, 1 / S.K, 888., 351.]}
def fit_view(k, parts, ref, ign=None):
    reg = V.REG[k]; r = ref[reg[1]:reg[3], reg[0]:reg[2]]; keep = None if ign is None else ~ign[reg[1]:reg[3], reg[0]:reg[2]]
    def L(x):
        c = dict(zip(KEYS, x)); pen = 0 if k not in ('q', 'p') else max(0, .4 - c['a']) * 3      # three-quarter / Pip: we look into the bell
        if k == 'p':      # the mouthpiece's lip is in Pip's mouth (~1262, 642, hidden); the horn points left, not at us
            pen += .0004 * ((c['u0'] - 1262) ** 2 + (c['v0'] - 642) ** 2) + max(0, c['a'] - 1.25) * 3
        m = raster(parts, make_proj(c), reg)
        if keep is not None: m = m & keep                               # Pip, his paw and the rope in front: not scored
        return 1 - iou(m, r) + pen
    best = None
    starts = [START[k]] if k not in ('q', 'p') else [[a, b, 0, 1 / S.K, 336., 336.] for a in (.5, .8, 1.1) for b in (-.25, .1)]
    if k == 'p': starts = [[a, 0, g, 235., 1272., 642.] for a in (.8, 1.1, 1.4) for g in (-.35, 0, .35)]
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
    return [p[n] for n in S.NAMES]
def main():
    rgb, fg = V.sheet(); p = S.parts(); parts = closed(p); out = {}
    for k in ('s', 'q', 'e'):
        c, sc = fit_view(k, parts, fg[k]); out[k] = dict(cam=c, iou=sc)
        print(k, 'IoU %.3f' % sc, {kk: round(v, 3) for kk, v in c.items()}, 'alpha %.1f deg pitch %.1f roll %.1f' % tuple(np.degrees([c['a'], c['b'], c['g']])), flush=True)
        cv2.imwrite(ME + f'dbg/fit_{k}.png', cv2.cvtColor(overlay(parts, make_proj(c), fg[k], rgb, V.REG[k]), cv2.COLOR_RGB2BGR))
    # the horn in the Pip picture: scored on the shell only (bell, lip, cone; the brass is mostly behind the paw) (the rope there hangs differently, Pip covers the rest)
    hp = [p[n] for n in ('shell', 'lip', 'inside')]; ign = V.ignore_p()
    c, sc = fit_view('p', hp, fg['p'], ign); out['p'] = dict(cam=c, iou=sc)
    print('p IoU %.3f' % sc, {kk: round(v, 3) for kk, v in c.items()}, 'alpha %.1f deg pitch %.1f roll %.1f' % tuple(np.degrees([c['a'], c['b'], c['g']])), flush=True)
    cv2.imwrite(ME + 'dbg/fit_p.png', cv2.cvtColor(overlay(hp, make_proj(c), fg['p'], rgb, V.REG['p']), cv2.COLOR_RGB2BGR))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
if __name__ == '__main__': main()
