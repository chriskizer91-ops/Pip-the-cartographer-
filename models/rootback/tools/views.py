# Rootback reference views (sheet old_rootback_b): mask, scale, cameras. Model units: feet y=0, faces +z, creature's left = +x.
# Two views only: 3/4 front facing left (left half, 'q') and side facing left (right half, 'side', camera on +x).
# Cameras fitted to the four feet (see measure notes in run_all.sh): S px/unit, yaw, small downward pitch.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg, pseg
W = '/home/claude/work/'; ME = W + 'models/rootback/'
SHEET = W + 'refs/batch6/old_rootback_b.png'; SHEET_A = W + 'refs/batch5/old_rootback.png'
S = 98.0                                   # px per unit (ground 815 .. tree top 27 = 8 units)
SPLIT = 775                                # q view u < SPLIT, side view u >= SPLIT
TREE_SHIFT = 907                           # the tree is drawn identically in both views, 907 px apart
CAM = {'q': dict(yaw=.404, cx=380., cv=814., pitch=.055), 'side': dict(yaw=np.pi / 2, cx=1264., cv=815.5, pitch=.045)}
_c = {}
def sheet():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET); f = rgb.astype(np.float32); bg = seg.fit_bg(rgb)
    d = np.abs(f - bg).max(2); L = seg.lum(f); dl = L - seg.lum(bg)
    m3 = ndi.uniform_filter(L, 3); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 3) - m3 * m3, 0))
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True); chroma = np.abs(cf - cb).sum(-1)
    rows = np.arange(f.shape[0])[:, None]
    # background: smooth and background-coloured; the cast shadow under the body: smooth, background hue, darker (only near the ground)
    bgl = ((d < 6) & (sd < 1.2)) | ((rows > 700) & (dl < 2) & (dl > -80) & (chroma < .045) & (sd < 3.0))
    # the cast shadow's core is a smooth, more saturated warm brown: grow the background into it from below (rows > 790 only)
    _h, _s, _v = hsv(rgb)
    shc = (rows > 795) & (dl < 3) & (dl > -85) & (L > 100) & ~((_s < .4) & (L > 150)) & (_h > 15) & (_h < 40)
    grow = bgl.copy()
    for _ in range(60): grow = grow | (ndi.binary_dilation(grow) & shc)
    bgl |= grow
    fg = ~bgl
    fg = ndi.binary_opening(fg, iterations=2); fg = ndi.binary_closing(fg, iterations=2)
    # fill only small holes (grain inside the art), never the big gaps under the belly
    holes = ndi.binary_fill_holes(fg) & ~fg; lab, n = ndi.label(holes); sz = ndi.sum(holes, lab, range(1, n + 1))
    fg |= np.isin(lab, 1 + np.nonzero(sz < 150)[0])
    # below the feet's upper edge only the columns the feet stand in (shadow scraps between the feet go)
    cols = ndi.binary_erosion(fg[798], iterations=3); cols = ndi.binary_dilation(cols, iterations=4); fg[806:] &= cols[None, :]
    fg = ndi.binary_opening(fg, iterations=1)
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 300)[0])
    _c['a'] = (rgb, fg, bg); return _c['a']
def region(name, shape=(887, 1774)):
    m = np.zeros(shape, bool)
    if name == 'q': m[:, :SPLIT] = True
    else: m[:, SPLIT:] = True
    return m
def bleed(rgb, fg, erode=2):
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
poly = pseg.poly
if __name__ == '__main__':
    rgb, fg, bg = sheet(); vis = rgb.copy(); vis[~fg] = (vis[~fg] * .3).astype(np.uint8)
    e = fg & ~ndi.binary_erosion(fg); vis[e] = (255, 0, 255)
    cv2.imwrite(ME + 'out/seg.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
