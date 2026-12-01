# Glimmerwing reference views (sheet B): masks, colour classes, pixel <-> model mappings.
# Model units: feet y=0, faces +z, the creature's left = +x. 240 px per unit in the two top views (1.70 units tall to the antenna tips).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'
ME = W + 'models/glimmerwing/'
SHEET = W + 'refs/batch4/glimmerwing_b.png'
# front view (top-left), wings folded: centre u=457.25 (eyes 412.4 / 502.1, nose 457.5), ground v=437
SF = 240.0; F_CX = 457.25; F_G = 437.0; F_REG = (200, 0, 730, 445)
# side view (top-right): the head points to the LEFT of the picture = camera on +x looking at the creature's left side. z=0 at u=1005
SS = 240.0; S_CZ = 1005.0; S_G = 434.0; S_REG = (840, 0, 1330, 442)
# spread view (bottom centre), wings wide, drawn 1.18x bigger: centre u=764 (eyes 711.2 / 816.6), model y=0 at v=949 (eye and nose heights match the front view)
SP = 283.0; P_CX = 764.0; P_G = 949.0; P_REG = (180, 462, 1356, 1000)
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def sheet():
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb)
    # cut the ground shadows: nothing below the feet
    fg[int(F_G) + 1:462, :] = False; fg[int(S_G) + 1:462, :] = False; fg[976:] = False
    # under the spread view the feet dangle to v=973; below the wings' bottom (v~963) only the feet may stay
    H, S, Vv = hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    C = {}
    purple = fg & (B > G + 18) & (R > G + 10)
    wing = ndi.binary_fill_holes(ndi.binary_closing(purple, iterations=3)) & fg
    lab, n = ndi.label(wing); sz = ndi.sum(wing, lab, range(1, n + 1)); C['wing'] = np.isin(lab, 1 + np.nonzero(sz > 4000)[0])   # (the purple irises are not wing)
    C['purple'] = purple
    C['brown'] = fg & (H < 35) & (S > .55) & (Vv < .6) & (Vv > .2) & ~C['wing']
    C['gold'] = fg & (H >= 18) & (H < 50) & (S > .5) & (Vv > .62) & ~C['wing']
    C['dark'] = fg & (f.sum(-1) < 330) & ~C['wing']
    C['fur'] = fg & ~C['wing'] & ~C['gold'] & ~C['brown']
    # ground shadows (a darker, browner tan with no grain) in the bands just above each ground line: dropped, the feet are kept
    band = np.zeros_like(fg); band[int(F_G) - 22:int(F_G) + 2] = True; band[945:976] = True
    dl = seg.lum(rgb.astype(np.float32)) - seg.lum(bg)
    shadow = band & (dl < -28) & (S < .6) & ~C['wing']
    fg &= ~shadow; fg = ndi.binary_opening(fg, iterations=1)
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 3000)[0])
    for k in C: C[k] &= fg
    _c['r'] = (rgb, fg, bg, C); return _c['r']
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
def bleed(rgb, fg, erode=2):
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
# model point -> (u, v, depth toward the camera)
def front(p): return F_CX + p[..., 0] * SF, F_G - p[..., 1] * SF, p[..., 2]
def side(p): return S_CZ - p[..., 2] * SS, S_G - p[..., 1] * SS, p[..., 0]
def sideM(p): return S_CZ - p[..., 2] * SS, S_G - p[..., 1] * SS, -p[..., 0]
def spread(p): return P_CX + p[..., 0] * SP, P_G - p[..., 1] * SP, p[..., 2]
def polar(mask, c, a0, a1, n=720, rmax=420):
    """outline radius along rays from c (angles in image coords, 0 = +u, 90 = up)"""
    th = np.linspace(a0, a1, n); r = np.zeros(n); ok = np.ones(n, bool); H, Wd = mask.shape; rs = np.arange(0, rmax, .5)
    for i, t in enumerate(th):
        u = c[0] + rs * np.cos(np.radians(t)); v = c[1] - rs * np.sin(np.radians(t))
        ui = np.clip(u.round().astype(int), 0, Wd - 1); vi = np.clip(v.round().astype(int), 0, H - 1)
        idx = np.nonzero(mask[vi, ui])[0]
        if not len(idx): ok[i] = False; continue
        r[i] = rs[idx.max()]
    return th, r, ok
if __name__ == '__main__':
    rgb, fg, bg, C = sheet()
    pal = {'fur': (255, 240, 200), 'wing': (150, 60, 220), 'brown': (110, 50, 10), 'gold': (255, 170, 0), 'dark': (40, 0, 0)}
    vis = np.zeros_like(rgb)
    for k, c in pal.items(): vis[C[k]] = c
    for reg in (F_REG, S_REG, P_REG): cv2.rectangle(vis, reg[:2], reg[2:], (0, 255, 0), 1)
    cv2.imwrite(ME + 'out/classes.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
