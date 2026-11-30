# Puffcap sheet mask: flood the flat background in from the borders; it stops at the art's outline (grain/edges) or real colour change.
# The cream body is almost background-coloured, so colour alone fails; the background is perfectly smooth, the art never is at its rim.
# The cast shadow (darker, same hue, smooth) lets the flood through, so the gap between the feet is found; then everything under the
# soles is cut and the band just above the ground keeps only the columns the feet occupy a little higher up.
import numpy as np, cv2, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
def yellow(rgb):
    f = rgb.astype(np.int32); return (f[..., 0] > 200) & (f[..., 1] > 165) & (f[..., 2] < 90)
def flood(passable):
    lab, n = ndi.label(passable)
    border = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]); border = border[border > 0]
    return np.isin(lab, border)
def mask(rgb, ground_y, spore_y, band=6, gaps=()):
    f = rgb.astype(np.float32); bg = seg.fit_bg(rgb)
    d = np.abs(f - bg).max(2)
    L = seg.lum(f); m3 = ndi.uniform_filter(L, 3); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 3) - m3 * m3, 0))
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True); chroma = np.abs(cf - cb).sum(-1)
    dl = seg.lum(f) - seg.lum(bg); H = f.shape[0]; rows = np.arange(H)[:, None]
    shadow = (dl < 1) & (chroma < .03) & (rows > ground_y - 12) & (sd < 2.5)
    yl = ndi.binary_dilation(yellow(rgb), iterations=3); yl[spore_y:] = False   # spore dots only float above the cap
    passable = ((d < 5) & (sd < 1.0)) | shadow | yl
    for g in gaps: passable |= poly(f.shape, g)
    fg = ~flood(passable)
    fg = ndi.binary_opening(fg, iterations=2); fg = ndi.binary_fill_holes(fg)
    cols = fg[ground_y - band - 3]
    fg[ground_y - band:] &= cols[None, :]; fg[ground_y + 1:] = False
    fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    return fg, bg, comps
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
