# Fit the torn outline (and nudge the seal and ribbon tails) to the drawn outline of the K0 map corner.
#  1. the paper's own outline: the drawing's outline with the seal and ribbons taken out and the paper's bottom edge carried straight
#     on under the seal; simplified to N corners (Douglas-Peucker, tolerance searched until N corners)
#  2. every corner nudged (a few px, one at a time, a few rounds) to raise the outline overlap of the whole prop (paper + seal octagon
#     + ribbon quads) with the drawing; the ribbon corners likewise; the seal's octagon turn tried in steps
# Output: out/fit.json (paper outline, seal, ribbons, camera, IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG; N = int(os.environ.get('MC_N', 16))
def poly_mask(pts):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8); p = np.round((np.asarray(pts, np.float64) - [X0, Y0]) * 4).astype(np.int32)
    cv2.fillPoly(m, [p], 1, lineType=cv2.LINE_8, shift=2); return m.astype(bool)
def oct_pts(se, r):
    a = np.radians(se['turn'] + 45 * np.arange(8)); return np.stack([se['u'] + r * np.cos(a), se['v'] - r * np.sin(a)], 1)
def model_mask(paper, se, ribs):
    m = poly_mask(paper) | poly_mask(oct_pts(se, se['rb']))
    for r in ribs: m |= poly_mask(r)
    return m
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; se = dict(S.SEAL0); ribs = [np.array(r, np.float64) for r in S.RIB0]
    # 1. the paper alone: drop the seal disc and the ribbon tails; the bottom edge runs straight under the seal
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    disc = (xx - se['u']) ** 2 + (yy - se['v']) ** 2 <= (se['rb'] + 2) ** 2
    ribm = np.zeros_like(ref)
    for r in ribs: ribm |= poly_mask(r)
    A, B = np.array([1250., 373.]), np.array([1369., 329.])          # the paper's bottom edge on both sides of the seal (picture)
    above = (B[0] - A[0]) * (yy - A[1]) - (B[1] - A[1]) * (xx - A[0]) < 0
    paper = (ref & ~disc & ~ribm & ~((xx > 1280) & (yy > 380))) | (disc & above)
    paper = cv2.morphologyEx(paper.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    cs, _ = cv2.findContours(paper.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    lo, hi = .5, 40.
    for _ in range(40):
        eps = (lo + hi) / 2; ap = cv2.approxPolyDP(c, eps, True)
        if len(ap) > N: lo = eps
        else: hi = eps
    ap = cv2.approxPolyDP(c, hi, True)[:, 0].astype(np.float64) + [X0, Y0]; print('outline corners', len(ap), 'tolerance %.1f px' % hi)
    P = ap.copy(); score = lambda: iou(model_mask(P, se, ribs), ref)
    r0 = score(); print('overlap as simplified %.4f' % r0)
    # 2. nudge corners, ribbon corners and the seal's turn
    for rnd in range(4):
        for i in range(len(P)):
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
                old = P[i].copy(); b0 = score(); P[i] = old + d
                if score() <= b0: P[i] = old
        for r in ribs:
            for i in range(4):
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    old = r[i].copy(); b0 = score(); r[i] = old + d
                    if score() <= b0: r[i] = old
        print('round', rnd, 'overlap %.4f' % score(), flush=True)
    best = (score(), se['turn'])
    for t in np.arange(0, 45, 2.5):
        se['turn'] = float(t); s_ = score()
        if s_ > best[0]: best = (s_, float(t))
    se['turn'] = best[1]
    tri, minang = S.triangulate(P); print('triangulation smallest angle %.1f deg' % minang)
    parts, cam = S.build_centred(P, se, [r.tolist() for r in ribs])
    m = model_mask(P, se, ribs); tot = iou(m, ref)
    json.dump(dict(paper=P.tolist(), seal=se, ribs=[r.tolist() for r in ribs], cam=cam, iou=tot, min_angle=float(minang)), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    for a, b, c_ in tri:
        pts = np.round((P[[a, b, c_]] - [X0, Y0])).astype(np.int32); cv2.polylines(img, [pts], True, (255, 255, 0), 1)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('px/m %.1f' % cam['s'], 'IoU all %.3f' % tot, 'triangles', sum(len(f) for v, f in parts.values()), {k: len(f) for k, (v, f) in parts.items()})
if __name__ == '__main__': main()
