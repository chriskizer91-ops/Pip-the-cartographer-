# Fit the drawing's camera (orthographic, nearly front-on, see views.py) and the map board's shape parameters (shapes.py) to the
# drawn outline (green screen) and its inner colour regions, in two stages:
#   1. camera + post spacing / size / heights, caps, stones, ropes, board extent and depth, cleat: scored by outline overlap (IoU)
#      plus the overlap of the drawn rope (teal) and stone regions with the model's front-most rope / stone pixels
#   2. each plank's two end offsets (the top planks stick out past the left post), camera and the rest held
# Output: out/fit.json (camera + params + plank end offsets + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
ORDER = ['planks', 'stones', 'posts', 'ropes', 'caps', 'map', 'studs']
def zid(parts, proj):
    """id buffer (front-most part per pixel, -1 = empty) of the parts in the drawing's frame, from a true depth buffer"""
    H, W = Y1 - Y0, X1 - X0; ids = np.full((H, W), -1, np.int8); zb = np.full((H, W), -1e9, np.float32)
    for i, n in enumerate(ORDER):
        v, f = parts[n]; u, vv, d = proj(v); u = u - X0; vv = vv - Y0; bias = .004 if n in ('map', 'studs') else 0.
        for a, b, c in f:
            A, B, Cc = (u[a], vv[a]), (u[b], vv[b]), (u[c], vv[c])
            den = (B[1] - Cc[1]) * (A[0] - Cc[0]) + (Cc[0] - B[0]) * (A[1] - Cc[1])
            if den >= -1e-9: continue                     # back-facing (or edge-on) in the picture
            x0 = max(int(np.floor(min(A[0], B[0], Cc[0]))), 0); x1 = min(int(np.ceil(max(A[0], B[0], Cc[0]))), W - 1)
            y0 = max(int(np.floor(min(A[1], B[1], Cc[1]))), 0); y1 = min(int(np.ceil(max(A[1], B[1], Cc[1]))), H - 1)
            if x1 < x0 or y1 < y0: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            l0 = ((B[1] - Cc[1]) * (xs - Cc[0]) + (Cc[0] - B[0]) * (ys - Cc[1])) / den; l1 = ((Cc[1] - A[1]) * (xs - Cc[0]) + (A[0] - Cc[0]) * (ys - Cc[1])) / den; l2 = 1 - l0 - l1
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not m.any(): continue
            z = l0 * d[a] + l1 * d[b] + l2 * d[c] + bias; sz = zb[y0:y1 + 1, x0:x1 + 1]; si = ids[y0:y1 + 1, x0:x1 + 1]
            w = m & (z > sz); sz[w] = z[w]; si[w] = i
    return ids
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def cam(c): return dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4]))
def nm(loss, x0, sc, rounds=3, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'score %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def overlay(ids, ref, rgb):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); m = ids >= 0
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    for i, c in ((ORDER.index('ropes'), (0, 255, 120)), (ORDER.index('stones'), (120, 120, 255)), (ORDER.index('caps'), (255, 220, 0))): img[er(ids == i)] = c
    return cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; C, _ = V.classes(rgb)
    rope_ref = ref & C['teal'][Y0:Y1, X0:X1]
    yy = np.mgrid[Y0:Y1, X0:X1][0]; stone_ref = ref & (yy >= 868) & ~C['wood'][Y0:Y1, X0:X1]
    P = dict(S.P0); EO = np.zeros((S.NPL, 2))
    c0 = [S.CAM0[k] for k in ('th', 'ph', 's', 'u0', 'v0')]
    k1 = ['xl', 'xr', 'pw', 'hl', 'hr', 'cw', 'ch', 'cp', 'sb', 'st', 'sh', 'r0l', 'r0r', 'rh', 'by0', 'by1', 'bz0', 'bz1', 'tr']
    iR, iS = ORDER.index('ropes'), ORDER.index('stones')
    def score(c, q, eo):
        ids = zid(S.parts_custom(cam(c), q, eo), V.make_proj(cam(c))); m = ids >= 0
        return iou(m, ref), iou(ids == iR, rope_ref), iou(ids == iS, stone_ref), ids
    def bad(c, q):
        if not (-.7 < c[0] < .2 and np.radians(8) < c[1] < np.radians(30)): return True
        if not (.07 < q['pw'] < .2 and q['pw'] * 1.05 < q['cw'] < q['pw'] * 1.6 and q['pw'] * 1.2 < q['st'] < q['sb'] and .15 < q['sh'] < .5): return True
        if not (q['bz0'] > -q['pw'] + .01 and q['bz1'] < q['pw'] - .01 and q['bz1'] > q['bz0'] + .06): return True
        if not (q['sh'] < q['by0'] < q['by1'] < min(q['hl'], q['hr']) + .05): return True
        if not (.02 < q['tr'] < .12 and .15 < q['rh'] < .45 and q['sh'] < q['r0l'] and q['sh'] < q['r0r']): return True
        return False
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(k1, x[5:]))
        if bad(c, q): return 2
        a, b, s_, _ = score(c, q, EO); return 1 - (a * .7 + b * .15 + s_ * .15)
    x0 = np.r_[c0, [P[k] for k in k1]]
    if os.path.exists(ME + 'out/fit.json') and not os.environ.get('MB_FRESH'):   # warm start from the last fit
        o = json.load(open(ME + 'out/fit.json')); x0 = np.r_[[o['cam'][k] for k in ('th', 'ph', 's', 'u0', 'v0')], [o['P'].get(k, P[k]) for k in k1]]; x0[1] = max(x0[1], np.radians(10))
    sc1 = np.r_[[.05, .04, 6, 5, 5], [max(abs(P[k]) * .08, .03) for k in k1]]
    a, b, s_, ids = score(x0[:5], dict(P, **dict(zip(k1, x0[5:]))), EO); print('start IoU %.3f rope %.3f stone %.3f' % (a, b, s_))
    cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
    x, r1 = nm(L1, x0, sc1, rounds=2, fev=1800, name='stage 1')
    x, r1 = nm(L1, x, sc1 * .25, rounds=1, fev=1200, name='stage 1 refine')
    c = x[:5]; P.update(zip(k1, x[5:]))
    def L2(y):
        eo = y.reshape(-1, 2)
        if np.abs(eo).max() > .35 or (eo[:, 0] > P['pw'] * .5).any() or (eo[:, 1] < -P['pw'] * .5).any(): return 2   # plank ends stay in or past the posts
        a, b, s_, _ = score(c, P, eo); return 1 - (a * .7 + b * .15 + s_ * .15)
    if os.environ.get('MB_EO'):     # optional: the plank ends nudged (the two top planks' left ends are placed from the drawing anyway)
        y, r2 = nm(L2, EO.ravel(), np.full(EO.size, -.03), rounds=2, fev=800, name='stage 2 plank ends'); EO = y.reshape(-1, 2)
    a, b, s_, ids = score(c, P, EO)
    out = dict(cam=cam(c), P={k: float(v) for k, v in P.items()}, EO=EO.tolist(), iou=dict(outline=a, rope=b, stone=s_))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU outline %.3f rope %.3f stone %.3f' % (a, b, s_),
          {k: round(v, 3) for k, v in P.items()}, np.round(EO, 3).tolist())
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
        ids = zid(S.parts_custom(S.CAM0, S.P0), V.make_proj(S.CAM0))
        print('init IoU %.3f' % iou(ids >= 0, ref)); cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
    else: main()
