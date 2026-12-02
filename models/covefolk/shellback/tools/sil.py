# silhouettes of the shape (organic fields on a coarse grid + exact prop meshes) in a drawing's camera; outline overlays
import numpy as np, cv2, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shape as S
F32 = np.float32
def field_points(q, h=.02, names=None):
    out = {}
    for nm, (fn, lo, hi) in S.organic(q).items():
        if names and nm not in names: continue
        lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
        g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)], indexing='ij'), -1)
        f = fn(g); m = f > 0
        # keep only the shell of the solid (fewer points)
        inner = ndi.binary_erosion(m, iterations=1); out[nm] = g[m & ~inner]
    return out
def raster_tris(mask, v, f, proj):
    u, vv, _ = proj(v); Pp = np.stack([u, vv], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
    for t in pts: cv2.fillConvexPoly(mask, t, 1, lineType=cv2.LINE_8, shift=2)
def silhouette(q, cam, shape, pts=None, props=None, h=.02, parts=None):
    proj = V.make_proj(cam); m = np.zeros(shape, np.uint8)
    pts = pts if pts is not None else field_points(q, h)
    r = max(1, int(np.ceil(cam['s'] * h * .75)))
    for nm, p in pts.items():
        if parts and nm not in parts: continue
        u, vv, _ = proj(p); ui = np.round(u).astype(int); vi = np.round(vv).astype(int); ok = (ui >= 0) & (ui < shape[1]) & (vi >= 0) & (vi < shape[0])
        m[vi[ok], ui[ok]] = 1
    m = cv2.dilate(m, np.ones((2 * r + 1, 2 * r + 1), np.uint8))
    m = cv2.erode(m, np.ones((r + 1, r + 1), np.uint8))
    props = props if props is not None else S.props(q)
    for nm, (v, f) in props.items():
        if parts and nm not in parts: continue
        raster_tris(m, v, f, proj)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def overlay(name, sil, path):
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG[name]; img = rgb[y0:y1, x0:x1].copy(); r = V.vmask(name)[y0:y1, x0:x1]; m = sil[y0:y1, x0:x1]
    er = lambda a: a & ~ndi.binary_erosion(a)
    img[m & ~r] = (img[m & ~r] * .5 + np.array((0, 120, 255)) * .5).astype(np.uint8); img[r & ~m] = (img[r & ~m] * .5 + np.array((255, 0, 0)) * .5).astype(np.uint8)
    img[er(m)] = (0, 255, 255); img[er(r)] = (255, 0, 0)
    cv2.imwrite(path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    q = S.params(); C = V.cams(); rgb, fg, _ = V.sheet(); pts = field_points(q); props = S.props(q)
    for k in V.ORDER:
        s = silhouette(q, C[k], fg.shape, pts, props); print(k, 'IoU %.3f' % iou(s, V.vmask(k))); overlay(k, s, V.D + 'dbg/ov_%s.png' % k)
