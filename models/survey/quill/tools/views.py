# Inkwell Quill reference: art/reference/epic/I1_key_items.png, row 4 = three views on a tan sheet (left = front: the feather's face,
# curving to the right; middle = edge view; right = the back, the mirror of the front) - each with a glowing drop of light under the nib.
# fg masks: colour distance from the tan background (the soft yellow halo round the nib is too close to the tan to count), minus the
# soft drop shadows, holes filled; the quill (largest piece) and the drop (the piece below the nib) are kept, each also on its own.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/survey/quill/'
SHEET = W + 'art/reference/epic/I1_key_items.png'
REG = {'f': (150, 700, 330, 977), 'e': (450, 700, 610, 977), 'b': (750, 700, 930, 977)}   # x0 y0 x1 y1
BG = np.array([229, 180, 138.])
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def sheet():
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    H, S, V = hsv(rgb); d = np.sqrt(((f - BG) ** 2).sum(-1))
    shadow = (S < .62) & (H > 12) & (H < 36) & (V < .75) & (V > .35)
    # the shaded cream feather is close to the tan: it is paler (the tan is S .39-.41) or brighter (the tan is V .88-.90); the brighter test
    # only above the collars (y < 862), where the nib's yellow halo cannot reach
    yy = np.arange(rgb.shape[0])[:, None]
    m = ((d > 45) | (S < .365) | ((V > .915) & (S < .5) & (yy < 862))) & ~shadow
    fg, drop = {}, {}
    for k, (x0, y0, x1, y1) in REG.items():
        o = np.zeros_like(m); o[y0:y1, x0:x1] = m[y0:y1, x0:x1]
        o = ndi.binary_closing(o, iterations=2); o = ndi.binary_fill_holes(o); o = ndi.binary_opening(o, iterations=1)
        lab, n = ndi.label(o); sz = ndi.sum(o, lab, range(1, n + 1)); main = lab == 1 + int(np.argmax(sz))
        ys = np.nonzero(main)[0]; bot = ys.max(); dr = np.zeros_like(o)
        for i in range(1, n + 1):
            yy, xx = np.nonzero(lab == i)
            if sz[i - 1] >= 15 and yy.min() > bot and yy.min() < bot + 25: dr |= lab == i
        fg[k] = main | dr; drop[k] = dr
    _c['r'] = (rgb, fg, drop); return _c['r']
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
    rgb, fg, drop = sheet(); H, S, Vv = hsv(rgb)
    for k, m in fg.items():
        ys, xs = np.nonzero(m); dy, dx = np.nonzero(drop[k])
        print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()), 'drop', (dx.min(), dy.min(), dx.max(), dy.max()) if len(dx) else None)
        x0, y0, x1, y1 = REG[k]; mm = m[y0:y1, x0:x1]
        img = (rgb[y0:y1, x0:x1] * .45).astype(np.uint8); img[mm] = rgb[y0:y1, x0:x1][mm]
        print('  rows (y: x-from..x-to):', ' '.join('%d:%d-%d' % (y, np.nonzero(m[y])[0].min(), np.nonzero(m[y])[0].max()) for y in range(ys.min(), ys.max() + 1, 6) if m[y].any()))
        cv2.imwrite(ME + f'dbg/mask_{k}.png', cv2.cvtColor(cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
