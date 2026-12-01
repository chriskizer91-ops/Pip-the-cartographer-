# Thornbug reference views: sheet, masks, pixel<->model mappings, outlines. Model units: feet y=0, faces +z, creature's left = +x.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg, classes as CL
W = '/home/claude/work/'
ME = W + 'models/thornbug/'
SHEET = W + 'refs/batch4/thornbug_turnaround_b.png'
# front view (top-left): 212 px per unit, centre seam u=406, ground v=436
SF = 212.0; F_CX = 406.0; F_G = 436.0
# side view (bottom-left, head to the LEFT = camera on +x): 217 px per unit, z=0 at u=398, ground v=944
SS = 217.0; S_CZ = 398.0; S_G = 944.0
# top view (bottom-right, head at the bottom): centre seam u=1118; shell spans v 516 (back) .. 916 (front); x scale from the shell's half width
T_CX = 1118.0; T_HW = 205.0; T_V0 = 516.0; T_V1 = 916.0
# three-quarter front view (top-right): used only for comparison
Q_CX = 1113.0; Q_G = 440.0
_c = {}
def sheet():
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 16) | (np.abs(ds) > 11)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
    shadow = (dl < 0) & (dl > -90) & (np.abs(cf - cb).sum(-1) < .045)       # ground shadow: background darkened, same chroma
    fg &= ~shadow
    fg = ndi.binary_opening(fg, iterations=1); fg = ndi.binary_closing(fg, iterations=2)
    # fill only small holes (the gaps between the legs must stay background)
    holes = ndi.binary_fill_holes(fg) & ~fg; lab, n = ndi.label(holes)
    if n:
        sz = ndi.sum(holes, lab, range(1, n + 1)); small = np.isin(lab, 1 + np.nonzero(sz < 250)[0]); fg |= small
    fg[int(F_G) + 3:520] = False; fg[int(S_G) + 3:] = False
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 3000)[0])
    C = CL.classes(rgb, fg)
    _c['r'] = (rgb, fg, bg, C); return _c['r']
def bleed(rgb, fg, erode=2):
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
def polar(mask, bad, c, a0, a1, n=720, rmax=400):
    """outline radius along rays from c (angles in image coords, 0 = +u, 90 = up). bad = pixels whose presence just past the outline marks the ray unreliable"""
    th = np.linspace(a0, a1, n); r = np.zeros(n); ok = np.ones(n, bool); H, Wd = mask.shape
    rs = np.arange(0, rmax, .5)
    for i, t in enumerate(th):
        u = c[0] + rs * np.cos(np.radians(t)); v = c[1] - rs * np.sin(np.radians(t))
        ui = np.clip(u.round().astype(int), 0, Wd - 1); vi = np.clip(v.round().astype(int), 0, H - 1)
        m = mask[vi, ui]; idx = np.nonzero(m)[0]
        if not len(idx): ok[i] = False; continue
        j = idx.max(); r[i] = rs[j]
        k = slice(j + 1, min(j + 12, len(rs)))
        if bad[vi[k], ui[k]].any(): ok[i] = False
    # interpolate the unreliable rays, then smooth lightly
    r[~ok] = np.interp(th[~ok], th[ok], r[ok])
    r = ndi.median_filter(r, 9, mode='nearest'); r = ndi.gaussian_filter1d(r, 2, mode='nearest')
    return th, r, ok
def outline_pts(c, th, r): return np.stack([c[0] + r * np.cos(np.radians(th)), c[1] - r * np.sin(np.radians(th))], 1)
