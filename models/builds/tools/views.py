# Builds reference views: environment_kit_b.png (sheet B, primary). Every object is drawn ONCE from a three-quarter view.
# Each drawing is treated as an orthographic camera: yaw th (camera on the +x side of the object, so the picture shows the front (+z)
# and the right (+x) faces), pitch ph (looking down), px per unit s, picture position of the model origin (u0, v0).
#   u = u0 + s * (p . R),  v = v0 - s * (p . U),  depth = p . D (larger = nearer the camera)
# Cameras are estimated from each object's own geometry in fit.py and stored in out/cams.json.
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/builds/'
SHEET = W + 'art/reference/world/environment_kit_b.png'; SHEET_A = W + 'art/reference/world/environment_kit.png'
F32 = np.float32
HOLE_MIN = {'fence': 30, 'sign': 30, 'mush': 1e9, 'torch': 30, 'mill': 400}   # smallest see-through gap kept open (px)
REG = {'fence': (620, 455, 925, 680), 'sign': (995, 410, 1225, 698), 'mush': (55, 885, 365, 1155),
       'torch': (452, 728, 628, 1215), 'mill': (750, 694, 1162, 1245)}
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def pic_ray(cam, u, v):
    """picture point -> (base point on the plane through the origin facing the camera, view direction D)"""
    R, U, D = cam_vectors(cam['th'], cam['ph']); return R * (u - cam['u0']) / cam['s'] + U * (cam['v0'] - v) / cam['s'], D
def pic_on_plane(cam, u, v, n, d):
    """the point on plane n.p = d seen at picture (u, v)"""
    b, D = pic_ray(cam, u, v); n = np.asarray(n, np.float64); t = (d - n @ b) / (n @ D); return b + D * t
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    sz = ndi.sum(m, lab, range(1, n + 1)); return lab == 1 + int(np.argmax(sz))
def poly_mask(shape, pts):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
def load():
    if 'b' in _c: return _c['b']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb, drop_shadow=True); _c['b'] = (rgb, fg, bg); return _c['b']
def masks():
    """object masks (outline, with the see-through gaps between rails / sails kept open) + the background"""
    if 'm' in _c: return _c['m']
    rgb, fg, bg = load(); f = rgb.astype(np.float32); d = np.abs(f - bg).max(2)
    bglike = ndi.binary_opening(d < 14, iterations=1)
    M = {}
    for k, reg in REG.items():
        m = largest(region(fg, reg))
        if k == 'torch':                                  # the flying ember above the flames is not part of the torch outline
            m = largest(m)
        hole = m & bglike; hole = ndi.binary_opening(hole, iterations=2)
        lab, n = ndi.label(hole)
        if n:
            sz = ndi.sum(hole, lab, range(1, n + 1)); hole = np.isin(lab, 1 + np.nonzero(sz > HOLE_MIN[k])[0])
        m = m & ~hole; M[k] = m
    _c['m'] = (rgb, M, bg); return _c['m']
def bleed(rgb, m, erode=1):
    """fill everything outside mask m with the colours of m spread outward (so a part reads only its own colours)"""
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48, 96):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-6); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():          # anything still empty (far from a sparse mask): the nearest filled pixel
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, M, bg = masks(); vis = (rgb * .35).astype(np.uint8)
    for k, m in M.items():
        vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m, iterations=1); vis[e] = (0, 255, 255)
        ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
    cv2.imwrite(ME + 'out/masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR)); print('masks -> out/masks.png')
