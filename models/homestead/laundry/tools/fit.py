# Check the shapes against the drawn outline: every part is placed from measured sheet pixels through the drawing's camera
# (shapes.CAM0); only the camera's yaw and pitch are tried on a small grid (the shapes are re-placed for each), best outline overlap kept.
# Output: out/fit.json (camera + IoU), dbg/fit.png (cyan = model outline, red = drawing; parts tinted)
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        if len(f) == 0: continue
        u, vv, _ = proj(v); Pp = np.stack([u - X0, vv - Y0], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def shapes(cam): p = S.parts_custom(cam); p.pop('_lean'); return p
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; best = (-1, None)
    for yaw in (-4, -2, 0, 2, 4):
        for pit in (9, 11, 13, 15, 17):
            cam = dict(S.CAM0); cam['th'] = np.radians(yaw); cam['ph'] = np.radians(pit)
            sc = iou(raster(list(shapes(cam).values()), V.make_proj(cam)), ref)
            if sc > best[0]: best = (sc, cam)
    tot, cam = best; proj = V.make_proj(cam); parts = shapes(cam); m = raster(list(parts.values()), proj)
    json.dump(dict(cam={k: float(v) for k, v in cam.items()}, iou=tot), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .45).astype(np.uint8); rng = np.random.default_rng(3)
    for n, pv in parts.items():
        mm = raster([pv], proj); col = rng.integers(60, 255, 3); img[mm] = (img[mm] * .5 + col * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(cam['th']), np.degrees(cam['ph']), cam['s']), 'IoU all %.3f' % tot,
          'tris', sum(len(f) for v, f in parts.values()), {n: len(f) for n, (v, f) in parts.items()})
if __name__ == '__main__': main()
