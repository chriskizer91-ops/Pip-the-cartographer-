# Fit the ink blot's game shapes to the K0 drawing (bottom row, third; green screen keyed by views.py).
#  1. the puddle: the biggest drawn blob's outline, simplified to N corners (Douglas-Peucker, tolerance searched until N corners),
#     laid on the ground through the drawing's camera; every corner then nudged (a few px, a few rounds) to raise the outline overlap
#  2. the droplets: every other blob; a 6-sided low faceted dome (6 triangles) on the ground, its centre, radius, height and turn searched for the best overlap
# Scale: the puddle (without the droplets) is shapes.WIDTH across in the picture's horizontal.
# Output: out/fit.json (puddle outline in picture px, droplets in metres, camera, IoU), dbg/fit.png (cyan = model, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG; N = int(os.environ.get('IB_N', 14)); KS = [6, 6, 6]
def tri_mask(parts, cam):
    proj = V.make_proj(cam); m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts.values():
        u, vv, _ = proj(v); p = np.round((np.stack([u, vv], 1) - [X0, Y0]) * 4).astype(np.int32)
        for t in f: cv2.fillPoly(m, [p[t]], 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
    lab, n = ndi.label(ref); sz = ndi.sum(ref, lab, range(1, n + 1)); order = np.argsort(-sz)
    pud = lab == order[0] + 1; blobs = [lab == k + 1 for k in order[1:] if sz[k] > 40]
    print('puddle px', int(pud.sum()), 'droplets', [int(b.sum()) for b in blobs])
    cs, _ = cv2.findContours(pud.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    xs = c[:, 0, 0]; s = (xs.max() - xs.min() + 1) / S.WIDTH
    cam = S.cam0(s, X0 + (xs.min() + xs.max()) / 2, Y0 + (c[:, 0, 1].min() + c[:, 0, 1].max()) / 2)
    lo, hi = .5, 40.
    for _ in range(40):
        eps = (lo + hi) / 2; ap = cv2.approxPolyDP(c, eps, True)
        if len(ap) > N: lo = eps
        else: hi = eps
    P = cv2.approxPolyDP(c, lo, True)[:, 0].astype(np.float64) + [X0, Y0]     # just over N corners, then drop the least useful ones
    while len(P) > N:
        A = [abs((lambda a, b: a[0] * b[1] - a[1] * b[0])(P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i - 1])) for i in range(len(P))]; P = np.delete(P, int(np.argmin(A)), 0)
    print('outline corners', len(P), 'tolerance %.1f px' % lo)
    pmask = lambda: tri_mask(S.build(P, [], cam), cam)
    sc = lambda: iou(pmask(), pud); print('puddle overlap as simplified %.4f' % sc())
    for rnd in range(3):
        for i in range(len(P)):
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
                old = P[i].copy(); b0 = sc(); P[i] = old + d
                if sc() <= b0: P[i] = old
        print('round', rnd, 'puddle overlap %.4f' % sc(), flush=True)
    drops = []
    for b, K in zip(blobs, KS):
        ys, xs_ = np.nonzero(b); u, v = X0 + xs_.mean(), Y0 + ys.max() - (ys.max() - ys.min()) * .45
        g = S.ground(cam, [[u, v]])[0]; r0 = (xs_.max() - xs_.min() + 1) / 2 / s
        best = (-1, None)
        def score(d): return iou(tri_mask({'d': S.build(P, [d], cam)['drops']}, cam), b)
        for turn in np.arange(0, 60, 10.):            # coarse: turn, size, height at the blob's centre
            for r in np.linspace(.85, 1.25, 9) * r0:
                for h in np.linspace(.3, .8, 6) * r:
                    for dz in np.linspace(-.3, .3, 5) * r0:
                        d = dict(k=K, x=float(g[0]), z=float(g[2] + dz), r=float(r), h=float(h), turn=float(turn)); q = score(d)
                        if q > best[0]: best = (q, d)
        for rnd in range(3):                           # fine: nudge every number in turn
            for key, st in (('x', .08 * r0), ('z', .08 * r0), ('r', .04 * r0), ('h', .04 * r0), ('turn', 4.)):
                for sg in (1, -1):
                    d = dict(best[1]); d[key] = float(d[key] + sg * st); q = score(d)
                    if q > best[0]: best = (q, d)
        print('droplet', len(drops), 'overlap %.3f' % best[0], {k: round(x, 4) for k, x in best[1].items()}); drops.append(best[1])
    parts = S.build(P, drops, cam); m = tri_mask(parts, cam); tot = iou(m, ref)
    tri, minang = S.triangulate(S.inset(S.ground(cam, P)[:, [0, 2]], S.BEV))
    json.dump(dict(puddle=P.tolist(), drops=drops, cam=cam, iou=tot, min_angle=float(minang)), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    proj = V.make_proj(cam)
    for k in ('top', 'drops'):
        v, f = parts[k]; u, vv, _ = proj(v); pp = np.stack([u - X0, vv - Y0], 1)
        for t in f: cv2.polylines(img, [np.round(pp[t]).astype(np.int32)], True, (255, 255, 0), 1)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('px/m %.1f' % s, 'IoU all %.3f' % tot, 'min angle %.1f' % minang, 'triangles', sum(len(f) for v, f in parts.values()), {k: len(f) for k, (v, f) in parts.items()})
if __name__ == '__main__': main()
