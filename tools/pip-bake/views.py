# Reference views: sheets, masks, and pixel<->model mappings. Model units: feet y=0, ear tips 2.7, faces +z, fox's left = +x.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'
_cache = {}
def sheet(name):
    if name in _cache: return _cache[name]
    path = {'body': 'refs/batch2/body_turnaround_b.png', 'head': 'refs/batch1/head_turnaround.png', 'expr': 'refs/batch2/expressions_a.png'}[name]
    rgb = seg.load(W + path); fg, bg = seg.mask(rgb, shadow_y=690 if name == 'body' else None)
    _cache[name] = (rgb, fg, bg); return _cache[name]
def teal(rgb):
    f = rgb.astype(np.int32); return (f[..., 1] > f[..., 0] + 18) & (f[..., 2] > f[..., 0] - 5) & (f[..., 1] > 70)
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)

# ---- body sheet: 223 px per unit ----
SB = 223.0; BY0 = 752.0; B_FRONT_CX = 208.0; B_SIDE_CZ = 880.0; B_BACK_CX = 1569.0
# ---- head sheet (batch1): 309 px per unit; head-local frame: y=0 at the chin (v=480), x=0 at u=231, z=0 at side u=1078 ----
SH = 309.0; H_V0 = 480.0; H_FRONT_CX = 231.0; H_SIDE_CZ = 1078.0; H_BACK_CX = 1487.0; H_BACK_SX = 299.0; H_BACK_DV = -4.0
HEAD_Y = 1.444   # chin height in model units (head joint)
HEAD_OFF = (-.012, HEAD_Y, .022)   # where the head-local origin sits in the model (matches the body sheet's head)
H_TOP = (1720, 153, 2160, 550)  # top view bbox: x0, back v, x1, nose v

def bleed(rgb, fg, erode=3):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the anti-aliased rim doesn't streak"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3)
        out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
