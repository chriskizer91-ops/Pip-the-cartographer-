# Conch horn reference: art/reference/epic/I1_key_items.png, row 2 = three views on a tan sheet (left three-quarter with the open bell,
# middle side view, right end view with the spiral); lower-right picture = Pip blowing it.
# fg masks: colour distance from the tan background (low threshold: the pale shell stripes are close to the tan), minus the soft drop
# shadows; small holes filled, but the big tan gap between the rope loop and the shell stays background.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/survey/conchhorn/'
SHEET = W + 'art/reference/epic/I1_key_items.png'
REG = {'q': (80, 245, 360, 452), 's': (425, 245, 740, 452), 'e': (790, 245, 990, 452), 'p': (1088, 550, 1295, 735), 'pip': (1040, 470, 1500, 930)}   # x0 y0 x1 y1
# 'p' = the horn in the lower-right Pip picture (a second paint source): fg['p'] = the shell and brass that show, ign['p'] = Pip, his
# paw, scarf, the rope and the yellow 'toot' marks (neither horn nor background: left out of the outline score)
BG = np.array([229, 180, 138.])
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def sheet():
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    H, S, V = hsv(rgb); d = np.sqrt(((f - BG) ** 2).sum(-1))
    shadow = (S < .62) & (H > 12) & (H < 36) & (V < .75) & (V > .35)
    m = (d > 20) & ~shadow
    fg = {}
    for k, (x0, y0, x1, y1) in REG.items():
        if k in ('pip', 'p'): continue
        o = np.zeros_like(m); o[y0:y1, x0:x1] = m[y0:y1, x0:x1]
        tl = (H >= 140) & (H < 215) & (S > .25)
        sh = ndi.binary_fill_holes(ndi.binary_closing(o & ~tl, iterations=6))       # the shell + brass alone, its dents closed
        o = ndi.binary_closing(o, iterations=3) | ndi.binary_opening(sh, iterations=3)
        holes = ndi.binary_fill_holes(o) & ~o; lab, n = ndi.label(holes)
        for i in range(1, n + 1):           # fill a hole unless it is a big patch of tan (the gap inside the rope loop)
            hm = lab == i
            if hm.sum() < 400 or np.median(d[hm]) > 22: o |= hm
        o = ndi.binary_opening(o, iterations=2)
        lab, n = ndi.label(o); sz = ndi.sum(o, lab, range(1, n + 1)); o = lab == 1 + int(np.argmax(sz)); fg[k] = o
    x0, y0, x1, y1 = REG['p']; box = np.zeros_like(m); box[y0:y1, x0:x1] = True
    fur = (S > .62) & (H > 15) & (H < 36)                              # Pip's orange fur
    dark = V < .45                                                     # paw, outlines, the bell's throat handled below
    teal = (H >= 140) & (H < 215) & (S > .25)
    brassp = (H >= 30) & (H < 62) & (S > .5) & (V > .5)
    yel = brassp & (np.arange(rgb.shape[1])[None] < 1200)              # the yellow 'toot' marks left of the bell (the brass is right of x 1200)
    horn = box & (d > 20) & ~fur & ~teal & ~yel & ~shadow & ~(dark & (np.arange(rgb.shape[1])[None] > 1200))
    horn &= np.arange(rgb.shape[1])[None] < 1228                      # the shell only: the brass beyond x ~1225 is mostly hidden by the paw, then Pip
    horn = ndi.binary_opening(horn, iterations=1); lab, n = ndi.label(horn); sz = ndi.sum(horn, lab, range(1, n + 1))
    horn = np.isin(lab, 1 + np.nonzero(sz > 100)[0])                    # the bell and cone, and the brass (cut off by its dark outline)
    horn = ndi.binary_fill_holes(ndi.binary_closing(horn, iterations=2)) & ~(fur | teal | yel) | horn
    fg['p'] = horn; _c['ign_p'] = box & (d > 20) & ~horn & ~shadow
    _c['r'] = (rgb, fg); return _c['r']
def ignore_p(): sheet(); return _c['ign_p']
def classes(rgb):
    H, S, V = hsv(rgb); C = {}
    C['teal'] = (H >= 140) & (H < 215) & (S > .25)
    C['brass'] = (H >= 25) & (H < 62) & (S > .5) & ~C['teal']
    C['pink'] = ~C['teal'] & ~C['brass']
    return C, (H, S, V)
def bleed(rgb, m, erode=1):
    """fill everything outside mask m with the colours of m spread outward"""
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-6); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg = sheet(); C, _ = classes(rgb); vis = []
    for k, m in fg.items():
        ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
        x0, y0, x1, y1 = REG[k]; c = (rgb[y0:y1, x0:x1] * .5).astype(np.uint8); mm = m[y0:y1, x0:x1]
        c[mm & ~ndi.binary_erosion(mm)] = (0, 255, 255); vis.append(c)
    h = max(v.shape[0] for v in vis); vis = [np.pad(v, ((0, h - v.shape[0]), (0, 2), (0, 0))) for v in vis]
    cv2.imwrite(ME + 'dbg/fg.png', cv2.cvtColor(cv2.resize(np.hstack(vis), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
