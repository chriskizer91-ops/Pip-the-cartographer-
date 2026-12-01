# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the sluice's depths and wheel (shapes.py) to the drawn
# outline (green screen) and to its timber regions. The front faces come from picture measurements (shapes.M), so they land where
# drawn whatever the camera; what is fitted is what the drawing shows only indirectly: yaw and pitch (how much of the top and right
# faces show), how far forward each pier step stands, the depths of the beam, caps and posts, and the crank wheel (axle direction,
# radius, grip), in two stages:
#   1. camera + depths, scored by outline overlap (IoU) plus the overlap of the drawn timber with the model's front-most timber
#   2. the wheel (axle turn and tilt, radius, rim, grip length / offset), scored on the box round the wheel
# Output: out/fit.json (camera + depths + IoU), dbg/fit.png (cyan = model outline, red = drawing; green = model timber outline)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
ORDER = S.STATIC + S.GATE + S.WHEEL
WOOD = [ORDER.index(n) for n in ('planks', 'beam', 'caps', 'grip')]
def zid(parts, proj, order=ORDER):
    """id buffer (front-most part per pixel, -1 = empty) of the parts in the drawing's frame, painter's order by face depth"""
    H, W = Y1 - Y0, X1 - X0; ids = np.full((H, W), -1, np.int16); tris = []
    for i, n in enumerate(order):
        v, f = parts[n]; u, vv, d = proj(v); P = np.stack([u - X0, vv - Y0], 1)
        nf = np.cross(np.c_[P[f[:, 1]] - P[f[:, 0]], np.zeros(len(f))], np.c_[P[f[:, 2]] - P[f[:, 0]], np.zeros(len(f))])[:, 2]
        keep = nf < 0
        for t, dd in zip(f[keep], d[f[keep]].mean(1)): tris.append((dd, i, np.round(P[t] * 4).astype(np.int32)))
    tris.sort(key=lambda a: a[0])
    for dd, i, pts in tris: cv2.fillConvexPoly(ids, pts, int(i), lineType=cv2.LINE_8, shift=2)
    return ids
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def cam(th, ph): return dict(th=float(th), ph=float(ph), s=S.S_PX, u0=S.U0, v0=S.V0)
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
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); img[er(np.isin(ids, WOOD))] = (0, 255, 120)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
BOUNDS = dict(th=(np.radians(10), np.radians(24)), ph=(np.radians(12), np.radians(28)), zA=(.3, .6), zB=(.3, .6), zC=(.26, .45), zD=(.26, .45),
              zG=(.3, .6), zH=(.26, .5), zJ=(.26, .45), beam_dz=(.1, .3), cap_dz=(.15, .4), up_zf=(.18, .3),
              wal=(.3, .9), wbe=(0, .3), wR=(.36, .48), rimw=(.045, .085), griplen=(.7, 1.1), gripoff=(.16, .26), gripr=(.07, .12), wd0=(.04, .12))
def ok(q):
    return all(lo <= q[k] <= hi for k, (lo, hi) in BOUNDS.items() if k in q)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; C, _ = V.classes(rgb); wood_ref = ref & C['wood'][Y0:Y1, X0:X1]
    yy, xx = np.mgrid[Y0:Y1, X0:X1]; wbox = (xx >= 355) & (yy <= 520)
    Z = dict(S.Z0); c0 = [np.radians(14), np.radians(20)]
    def score(c, q, box=None):
        p, _, _ = S.parts(cam(*c), q); ids = zid(p, V.make_proj(cam(*c))); m = ids >= 0
        if box is not None: return iou(m & box, ref & box), iou(np.isin(ids, WOOD) & box, wood_ref & box), ids
        return iou(m, ref), iou(np.isin(ids, WOOD), wood_ref), ids
    k1 = ['zA', 'zB', 'zC', 'zD', 'zG', 'zH', 'zJ', 'beam_dz', 'cap_dz', 'up_zf']
    def L1(x):
        q = dict(Z); q.update(zip(k1, x[2:])); q['th'], q['ph'] = x[0], x[1]
        if not ok(q): return 2
        a, b, _ = score(x[:2], q); return 1 - (a * .75 + b * .25)
    x, r1 = nm(L1, np.r_[c0, [Z[k] for k in k1]], np.r_[[.05, .05], [.04] * len(k1)], rounds=2, fev=900, name='stage 1 camera + depths')
    c = x[:2]; Z.update(zip(k1, x[2:]))
    k2 = ['wal', 'wbe', 'wR', 'rimw', 'griplen', 'gripoff', 'gripr', 'wd0']
    def L2(y):
        q = dict(Z); q.update(zip(k2, y))
        if not ok(q): return 2
        a, b, _ = score(c, q, wbox); return 1 - (a * .8 + b * .2)
    y, r2 = nm(L2, [Z[k] for k in k2], [.08, .05, .02, .01, .05, .02, .01, .02], rounds=2, fev=700, name='stage 2 wheel')
    Z.update(zip(k2, y))
    a, b, ids = score(c, Z)
    out = dict(cam=cam(*c), Z={k: float(v) for k, v in Z.items()}, iou=dict(outline=a, wood=b, wheel=r2))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f' % (np.degrees(c[0]), np.degrees(c[1])), 'IoU outline %.3f wood %.3f' % (a, b), {k: round(v, 3) for k, v in Z.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; c = cam(np.radians(14), np.radians(20))
        p, _, _ = S.parts(c, S.Z0); ids = zid(p, V.make_proj(c))
        print('init IoU %.3f' % iou(ids >= 0, ref)); cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
    else: main()
