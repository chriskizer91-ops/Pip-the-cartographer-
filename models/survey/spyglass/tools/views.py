# Spyglass reference: art/reference/epic/I1_key_items.png, row 1 = three views on a tan sheet (left three-quarter with the blue lens,
# middle side view, right end view with the star); top-right picture = Pip holding it to his eye.
# fg masks: colour distance from the tan background, minus the soft drop shadows (same hue as the tan, darker), holes filled.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/survey/spyglass/'
SHEET = W + 'art/reference/epic/I1_key_items.png'
REG = {'q': (70, 45, 400, 212), 's': (430, 45, 760, 212), 'e': (815, 45, 975, 212), 'pip': (1040, 60, 1300, 260)}   # x0 y0 x1 y1
BG = np.array([229, 180, 138.])
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def sheet():
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    H, S, V = hsv(rgb); d = np.sqrt(((f - BG) ** 2).sum(-1))
    shadow = (S < .62) & (H > 12) & (H < 36) & (V < .75) & (V > .35)
    m = (d > 45) & ~shadow
    fg = {}
    for k, (x0, y0, x1, y1) in REG.items():
        if k == 'pip': continue
        o = np.zeros_like(m); o[y0:y1, x0:x1] = m[y0:y1, x0:x1]
        o = ndi.binary_closing(o, iterations=2); o = ndi.binary_fill_holes(o); o = ndi.binary_opening(o, iterations=1)
        lab, n = ndi.label(o); sz = ndi.sum(o, lab, range(1, n + 1)); o = lab == 1 + int(np.argmax(sz)); fg[k] = o
    _c['r'] = (rgb, fg); return _c['r']
def classes(rgb):
    H, S, V = hsv(rgb); C = {}
    C['blue'] = (H > 170) & (H < 230) & (S > .15) & (V > .45)
    C['teal'] = (H >= 150) & (H < 200) & (S > .3) & (V < .7) & ~((V > .6) & (S < .5))
    C['brass'] = (H >= 20) & (H < 60) & (S > .45)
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
    rgb, fg = sheet(); C, _ = classes(rgb)
    for k, m in fg.items():
        ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
    s = fg['s']; x0, y0, x1, y1 = REG['s']
    print('side view: column -> top, bottom, height')
    for x in range(x0, x1, 4):
        ys = np.nonzero(s[:, x])[0]
        if len(ys): print(x, ys.min(), ys.max(), ys.max() - ys.min() + 1)
    for k in ('q', 's', 'e'):
        x0, y0, x1, y1 = REG[k]; cl = np.zeros_like(rgb[y0:y1, x0:x1]); mm = fg[k][y0:y1, x0:x1]
        for c, col in (('brass', (255, 200, 0)), ('teal', (0, 140, 120)), ('blue', (60, 160, 255))): cl[C[c][y0:y1, x0:x1] & mm] = col
        cl[mm & (cl.sum(2) == 0)] = (255, 0, 255)
        cv2.imwrite(ME + f'dbg/cls_{k}.png', cv2.cvtColor(cv2.resize(cl, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
