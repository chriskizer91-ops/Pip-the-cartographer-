# Sunken belfry reference views (art/reference/epic/H3_the_sunken_belfry.png): four drawings on one sheet.
#   sf = sunk tower, front (top-left)      ss = sunk tower, side (top-right, camera on +x so the front points LEFT)
#   wf = whole tower, front (bottom-left)  ws = whole tower, side (bottom-right)
# The sunk drawings stand in drawn water: everything below the water's top row (WATER) is not part of the model and is cut from the
# outline. Each drawing = an orthographic camera: yaw th (0 = front, pi/2 = camera on +x), pitch ph (looking down), s px per metre and
# the picture position (u0, v0) of the model origin:  u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer)
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/mere/belfry/'
SHEET = W + 'art/reference/epic/H3_the_sunken_belfry.png'
F32 = np.float32
REG = {'sf': (100, 0, 640, 450), 'ss': (670, 0, 1110, 450), 'wf': (110, 495, 660, 1172), 'ws': (690, 495, 1100, 1172)}
WATER = {'sf': 450, 'ss': 450}          # first row of the drawn water (the model is cut there for the outline scores)
ORDER = ['sf', 'ss', 'wf', 'ws']
STATE = {'sf': 'sunk', 'ss': 'sunk', 'wf': 'whole', 'ws': 'whole'}
LAB = {'sf': 'sunk, front', 'ss': 'sunk, side', 'wf': 'whole, front', 'ws': 'whole, side'}
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
_c = {}
def sheet():
    """rgb, fg (all four drawings; ground shadows and the drawn water removed, see-through gaps open), bg"""
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 14) | (np.abs(ds) > 10)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True); chroma = np.abs(cf - cb).sum(-1)
    L = seg.lum(f); m5 = ndi.uniform_filter(L, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 5) - m5 * m5, 0))
    flat = ndi.uniform_filter((sd < 3.0).astype(np.float32), 5) > .8
    shadow = (dl < 0) & (dl > -110) & (chroma < .065) & flat          # cast shadow: background darkened, same chroma, no pixel grain
    fg &= ~shadow
    out = np.zeros_like(fg)
    for k, reg in REG.items():
        m = region(fg, reg)
        if k in WATER: m[WATER[k]:] = False
        m = ndi.binary_opening(m, iterations=1); m = ndi.binary_closing(m, iterations=2)
        if k in WATER: m[WATER[k]:] = False
        lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz > 300)[0])
        filled = ndi.binary_fill_holes(m); hole = filled & ~m; lab, n = ndi.label(hole)
        if n:
            sz = ndi.sum(hole, lab, range(1, n + 1)); small = np.isin(lab, 1 + np.nonzero(sz < 120)[0]); m |= small
        out |= m
    _c['r'] = (rgb, out, bg); return _c['r']
def bleed(rgb, m, erode=1):
    """everything outside mask m takes the colours of m spread outward (so a part only ever reads its own colours)"""
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-4); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg, bg = sheet()
    vis = (rgb * .25).astype(np.uint8); vis[fg] = rgb[fg]; e = fg & ~ndi.binary_erosion(fg); vis[e] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    for k, reg in REG.items():
        m = region(fg, reg); ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
