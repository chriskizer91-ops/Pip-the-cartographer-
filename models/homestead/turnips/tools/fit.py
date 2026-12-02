# Check the shapes against the drawn outline through the drawing's camera (camfit.py -> out/cam0.json). The camera came from the
# border's corners; the turnips and leaves are placed from measured pixels. Writes out/fit.json (camera + IoU) and dbg/fit.png
# (cyan = model outline, red = drawing; parts tinted).
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
ME = V.ME; X0, Y0, X1, Y1 = V.REG
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); Pp = np.stack([u - X0, vv - Y0], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def main():
    cam, hb = S.load_cam(); rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; proj = V.make_proj(cam)
    parts = S.parts(cam); parts.pop('_centres'); m = raster(list(parts.values()), proj); sc = G.iou(m, ref)
    json.dump(dict(cam=cam, hb=hb, iou=sc), open(ME + 'out/fit.json', 'w'), indent=1)
    img = (rgb[Y0:Y1, X0:X1] * .45).astype(np.uint8); cols = {'border': (200, 160, 120), 'soil': (120, 60, 20), 'turnip': (240, 80, 220), 'leaves': (60, 230, 60)}
    for n in ('soil', 'border', 'turnip', 'leaves'):
        mm = raster([parts[n]], proj); img[mm] = (img[mm] * .5 + np.array(cols[n]) * .5).astype(np.uint8)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    print('pitch %.1f px/m %.1f L %.1f' % (np.degrees(cam['ph']), cam['s'], cam['L']), 'IoU all %.3f' % sc, 'tris', sum(len(f) for v, f in parts.values()))
if __name__ == '__main__': main()
