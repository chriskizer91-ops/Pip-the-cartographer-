# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the jetty's shape parameters (shapes.py) to the drawn
# outline (green screen) and to its inner colour regions, in two stages:
#   1. camera + post spacing / size / heights, stones, deck height / thickness / extent, rope band: scored by outline overlap (IoU)
#      plus the overlap of the drawn rope (teal) and stone regions with the model's front-most rope / stone pixels
#   2. each plank's two end offsets (the drawn ends are staggered a little), camera and the rest held
# The starting camera comes from the post spacing on the sheet (yaw ~41 deg, pitch ~20 deg, ~55 px per unit).
# Output: out/fit.json (camera + params + plank end offsets + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
ORDER = ['planks', 'stones', 'posts', 'ropes']
def zid(parts, proj):
    """id buffer (front-most part per pixel, -1 = empty) of the parts in the drawing's frame, painter's order by face depth"""
    H, W = Y1 - Y0, X1 - X0; ids = np.full((H, W), -1, np.int8); tris = []
    for i, n in enumerate(ORDER):
        v, f = parts[n]; u, vv, d = proj(v); P = np.stack([u - X0, vv - Y0], 1)
        nf = np.cross(np.c_[P[f[:, 1]] - P[f[:, 0]], np.zeros(len(f))], np.c_[P[f[:, 2]] - P[f[:, 0]], np.zeros(len(f))])[:, 2]
        keep = nf < 0          # faces toward the camera only (screen y down -> front faces wind clockwise)
        for t, dd in zip(f[keep], d[f[keep]].mean(1)): tris.append((dd, i, np.round(P[t] * 4).astype(np.int32)))
    tris.sort(key=lambda a: a[0])
    for dd, i, pts in tris: cv2.fillConvexPoly(ids, pts, int(i), lineType=cv2.LINE_8, shift=2)
    return ids
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def cam(c): return V.make_proj(dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])))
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
    for i, c in ((3, (0, 255, 120)), (1, (120, 120, 255))): img[er(ids == i)] = c
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; C, _ = V.classes(rgb)
    rope_ref = ref & C['teal'][Y0:Y1, X0:X1]; stone_ref = ref & (C['stone'] & ~C['teal'])[Y0:Y1, X0:X1]
    P = dict(S.P0); EO = np.zeros((len(S.PW), 2))
    c0 = [np.radians(40.7), np.radians(20.4), 55., 1271., 258.]
    k1 = ['xl', 'xr', 'zf', 'zb', 'pw', 'sw', 'sh', 'h0', 'h1', 'h2', 'h3', 'dy', 'tp', 'zd0', 'zd1', 'xd0', 'xd1', 'rd', 'rh']
    def score(c, q, eo):
        ids = zid(S.parts_custom(q, eo), cam(c)); m = ids >= 0
        return iou(m, ref), iou(ids == 3, rope_ref), iou(ids == 1, stone_ref), ids
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(k1, x[5:]))
        if not (.1 < c[0] < 1.4 and np.radians(8) < c[1] < np.radians(40)): return 2
        if not (.15 < q['pw'] < .5 and q['pw'] * 1.1 < q['sw'] < q['pw'] * 1.25 and .3 < q['sh'] < 1. and .15 < q['tp'] < .5 and .3 < q['rh'] < .75 and .2 < q['rd'] < 1.):
            return 2
        if q['xl'] > -.5 or q['xr'] < .5 or q['zf'] < 1 or q['zb'] > -1 or q['zd0'] < q['zd1'] + 2 or q['xd1'] < q['xd0'] + 1: return 2
        if min(q['h0'], q['h1'], q['h2'], q['h3']) < q['dy'] + .1: return 2
        a, b, s_, _ = score(c, q, EO); return 1 - (a * .7 + b * .15 + s_ * .15)
    x0 = np.r_[c0, [P[k] for k in k1]]
    sc1 = np.r_[[.05, .04, 3, 4, 4], [max(abs(P[k]) * .08, .04) for k in k1]]
    x, r1 = nm(L1, x0, sc1, rounds=3, fev=2500, name='stage 1')
    x, r1 = nm(L1, x, sc1 * .25, rounds=2, fev=2000, name='stage 1 refine')
    c = x[:5]; P.update(zip(k1, x[5:]))
    # ---- stage 1b: each post nudged off the rectangle (the drawn back-left post stands further back and right than a rectangle
    # allows); a post may bite into the plank ends (they butt against it) but never stand inside the deck
    kb = ['ox0', 'oz0', 'ox1', 'oz1', 'ox2', 'oz2', 'ox3', 'oz3', 'h0', 'h1', 'h2', 'h3']
    def Lb(y):
        q = dict(P); q.update(zip(kb, y))
        if max(abs(q[k]) for k in kb[:8]) > .8: return 2
        for (x_, z_) in S.post_xz(q).values():     # a post may touch the deck's sides or ends, never stand inside it
            if (q['xd0'] + .5 * q['pw'] < x_ < q['xd1'] - .5 * q['pw']) and (q['zd1'] + .5 * q['pw'] < z_ < q['zd0'] - .5 * q['pw']): return 2
        a, b, s_, _ = score(c, q, EO); return 1 - (a * .7 + b * .15 + s_ * .15)
    y, rb = nm(Lb, [P[k] for k in kb], [.08] * 8 + [.05] * 4, rounds=3, fev=1500, name='stage 1b posts')
    P.update(zip(kb, y))
    # ---- stage 2: plank end offsets (each end within 25 cm)
    def L2(y):
        eo = y.reshape(-1, 2)
        if np.abs(eo).max() > .25: return 2
        a, b, s_, _ = score(c, P, eo); return 1 - (a * .7 + b * .15 + s_ * .15)
    y, r2 = nm(L2, EO.ravel(), np.full(EO.size, .05), rounds=2, fev=1500, name='stage 2 plank ends')
    EO = y.reshape(-1, 2)
    a, b, s_, ids = score(c, P, EO)
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: float(v) for k, v in P.items()},
               EO=EO.tolist(), iou=dict(outline=a, rope=b, stone=s_))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU outline %.3f rope %.3f stone %.3f' % (a, b, s_),
          {k: round(v, 3) for k, v in P.items()}, np.round(EO, 3).tolist())
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
        ids = zid(S.parts_custom(S.P0), cam([np.radians(40.7), np.radians(20.4), 55., 1271., 258.]))
        print('init IoU %.3f' % iou(ids >= 0, ref)); cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
    else: main()
