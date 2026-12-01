# Gear reference views: masks and pixel <-> model mappings for the Clover Blade sheet (refs/batch1/blade_a_clover_guard.png)
# and the Star Compass sheets (refs/batch4/star_compass_a.png = primary, _b = second opinion).
# Model units. Sword: origin = centre of the grip, blade along +y, flat of the blade facing +z, width along x.
# Compass: origin = centre of the case, standing upright, face (and the closed lid) toward +z, hinge on top (+y).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/gear/'
BLADE_SHEET = W + 'refs/batch1/blade_a_clover_guard.png'
COMPASS_SHEET = {'a': W + 'refs/batch4/star_compass_a.png', 'b': W + 'refs/batch4/star_compass_b.png'}
# ---- sword sheet: front, 3/4, side (edge-on). The fourth drawing ("hilt top") does not agree with the others and is not used.
# The old makeSword() runs from the pommel bottom y=-0.235 to the blade tip y=0.69 (0.925 long, grip centre at 0); the drawn sword
# (tip v=111 .. pommel bottom v=796, grip v=585..705, centre 645) is fitted to the same 0.925 length.
B_S = 740.0            # px per unit
B_V0 = 645.0           # grip centre row  (y = (B_V0 - v) / B_S)
B_FX = 191.3           # front view: x = 0 column
B_SX = 705.0           # side view: z = 0 column
B_VIEW_X = {'front': (22, 360), 'q': (360, 600), 'side': (600, 800)}
# ---- compass sheet A: open (left) and closed (right)
_c = {}
def blade_sheet():
    if 'blade' in _c: return _c['blade']
    rgb = seg.load(BLADE_SHEET); fg, bg = seg.mask(rgb); fg[800:] = False
    lab, comps = seg.components(fg, 3000); fg = np.isin(lab, [c[4] for c in comps])
    _c['blade'] = (rgb, fg, bg); return _c['blade']
def compass_sheet(n='a'):
    if n in _c: return _c[n]
    rgb = seg.load(COMPASS_SHEET[n]); fg, bg = seg.mask(rgb, shadow_y=860)
    # the cast shadow under the case: below v=850 keep only saturated (gold / leather) pixels
    s = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL)[..., 1]; low = np.zeros_like(fg); low[850:] = True
    fg &= ~(low & (s < 165)); fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c[n] = (rgb, fg, bg); return _c[n]
def view_mask(fg, x0, x1):
    m = np.zeros_like(fg); m[:, x0:x1] = fg[:, x0:x1]; return m
def bleed(rgb, fg, erode=1):
    """extend foreground colour past the silhouette so rim samples don't pick up the background"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
def hsv_n(c):
    h = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2HSV_FULL)[0].astype(np.float32); return h[:, 0] * 360 / 256, h[:, 1] / 255, h[:, 2] / 255
if __name__ == '__main__':
    for nm, (rgb, fg, _) in (('blade', blade_sheet()), ('ca', compass_sheet('a')), ('cb', compass_sheet('b'))):
        vis = rgb.copy(); e = fg & ~ndi.binary_erosion(fg); vis[e] = (255, 0, 0)
        cv2.imwrite(D + 'out/sil_%s.png' % nm, cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
        for x0, x1 in ((0, 760), (760, rgb.shape[1])) if nm != 'blade' else B_VIEW_X.values():
            r = np.nonzero(fg[:, x0:x1].any(1))[0]; c = np.nonzero(fg[:, x0:x1].any(0))[0]
            print(nm, x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
