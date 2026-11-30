# Bramblehog reference views (sheet A): masks, scale, pixel<->model mappings. Model units: feet y=0, faces +z, creature's left = +x.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg, pseg
W = '/home/claude/work/'; ME = W + 'models/bramblehog/'
SHEET = W + 'refs/batch5/bramblehog_turnaround_a.png'
S = 224.0          # px per unit: ground v=410.5 .. top spike tip v=73 is 337 px = 1.5 units
GY = 410.5         # ground line of the top row
FCX = 211.5        # front view: x=0 column (snout and belly centre)
SCZ = 905.0        # side view (camera on +x, snout to the LEFT): z=0 column (between the feet)
VIEW_X = [(30, 385), (390, 732), (740, 1075), (1082, 1410), (1410, 1750)]   # top row: front, 3/4 front, side, 3/4 back, back
BALL_BOX = (700, 470, 1070, 805); BGY = 800.5   # the curled ball (bottom centre) and its ground line
_c = {}
def sheet():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET)
    fg, bg, comps = pseg.mask(rgb, 410, 0)
    fb, _, _ = pseg.mask(rgb, 800, 0)
    fg[440:] = fb[440:]
    # under the body: the contact shadow and the background between the feet were swallowed by the hole fill; below the belly keep
    # only the dark-brown feet (and stray green coat pixels)
    f = rgb.astype(np.int32); L = seg.lum(f.astype(np.float32))
    keep = (L < 92) | (f[..., 1] > f[..., 0] + 5)
    band = np.zeros_like(fg); band[396:412] = True
    fg[band] &= keep[band]
    fg[396:412] = ndi.binary_closing(fg[390:418], iterations=2)[6:22] & fg[396:412] | (fg[396:412] & keep[396:412])
    fg = ndi.binary_opening(fg, iterations=1)
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 400)[0])
    _c['a'] = (rgb, fg, bg); return _c['a']
def view_mask(fg, i):
    x0, x1 = VIEW_X[i]; m = np.zeros_like(fg); m[:440, x0:x1] = fg[:440, x0:x1]; return m
def ball_mask(fg):
    x0, y0, x1, y1 = BALL_BOX; m = np.zeros_like(fg); m[y0:y1, x0:x1] = fg[y0:y1, x0:x1]; return m
def bleed(rgb, fg, erode=2):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the rim doesn't streak"""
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
    for y in range(384, 413, 3): print(y, ''.join('#' if fg[y, x] else '.' for x in range(100, 330, 2)))
