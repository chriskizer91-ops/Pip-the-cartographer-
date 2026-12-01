# Relics reference views: masks, part colour classes and pixel <-> model mappings.
#  Glowcap Lantern (glowcap_lantern.png): front (left), side (middle, camera on +x: picture-left = model +z), glow (right: the lantern again
#    plus its teal glow circle on the ground). 890 px per unit (handle top v=43 .. feet v=666 = 0.7 units). Origin = top of the handle loop
#    (front u=361, v=43); the body axis is u=361 (front) / u=1074 (side). The lantern hangs below the origin (y from 0 to -0.7).
#  Thistle Shield (thistle_shield_b.png = primary): front (left), side (middle, camera on +x: picture-left = +z = the emblem side), back
#    (right, seen from -z: picture-left = +x). Sizes in shield_geom(). Origin = centre of the arm loop on the back.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/relics/'
L_SHEET = W + 'refs/batch3/glowcap_lantern.png'; S_SHEET = W + 'refs/batch3/thistle_shield_b.png'; SA_SHEET = W + 'refs/batch3/thistle_shield_a.png'
F32 = np.float32
# ---------------- lantern ----------------
LS = 890.0; L_CX = 361.0; L_V0 = 43.0; L_SZ = 1074.0
L_FREG = (150, 20, 640, 690); L_SREG = (880, 20, 1300, 690); L_GREG = (1400, 20, 2172, 724)
L_GDX = 1694.0 - 361.0       # the glow view's lantern sits this far right of the front view's (measured in main)
def l_front(p): return L_CX + p[..., 0] * LS, L_V0 - p[..., 1] * LS, p[..., 2]
def l_side(p): return L_SZ - p[..., 2] * LS, L_V0 - p[..., 1] * LS, p[..., 0]
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    sz = ndi.sum(m, lab, range(1, n + 1)); return lab == 1 + int(np.argmax(sz))
def holes_bg(rgb, fg, bg):
    """background-coloured pockets enclosed by the drawing (the handle loop's opening): seg.mask fills them, take them out again"""
    d = np.abs(rgb.astype(np.float32) - bg).max(2); bgl = (d < 13) & fg
    bgl = ndi.binary_opening(bgl, iterations=2); lab, n = ndi.label(bgl); out = np.zeros_like(fg)
    for i, sl in enumerate(ndi.find_objects(lab)):
        if (lab[sl] == i + 1).sum() > 300: out |= lab == i + 1
    return ndi.binary_dilation(out, iterations=1) & fg
def lantern():
    """rgb, fg, body masks per view (front, side, glow), colour classes, bg"""
    if 'l' in _c: return _c['l']
    rgb = seg.load(L_SHEET); fg, bg = seg.mask(rgb); H, S, Vv = hsv(rgb)
    yy = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]][0]
    shadow = ((yy > 600) & (S < .6) & (H > 12) & (H < 40) & (Vv > .45)) | ((yy > 645) & (S < .62))   # cast shadow (also between the feet)
    f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    body = {}
    hol = holes_bg(rgb, fg, bg)
    for k, reg in (('front', L_FREG), ('side', L_SREG)):
        m = largest(region(fg & ~shadow, reg)); m &= ~hol; body[k] = largest(ndi.binary_opening(m, iterations=1))
    # glow view: the lantern only (the glow circle on the ground is its own class)
    teal_bg = (G > R + 8) & (yy > 560)
    m = largest(region(fg & ~shadow & ~teal_bg, L_GREG)); m &= ~hol; m = largest(ndi.binary_opening(m, iterations=1))
    # below the glass the glow circle touches the lantern: keep only the columns the front drawing's base covers (shifted across)
    up = m.copy(); up[560:] = False; fu = body['front'].copy(); fu[560:] = False
    dx = int(round(np.nonzero(up)[1].mean() - np.nonzero(fu)[1].mean())); base = np.zeros_like(m); base[560:, :] = np.roll(body['front'], dx, 1)[560:, :]
    m[560:] &= ndi.binary_dilation(base, iterations=4)[560:]; body['glow'] = largest(m); _c['gdx'] = dx
    C = {}
    C['green'] = (G > R + 10) & (G > B + 10) & (H > 60) & (H < 150) & (S > .35)                     # leaves + moss
    C['teal'] = (H > 150) & (H < 200) & (S > .2)                                                     # mushroom glow + glass
    C['gold'] = (H > 25) & (H < 52) & (S > .55) & (Vv > .55)                                         # brass light faces, rivets
    C['rust'] = (H < 30) & (S > .45) & (Vv < .75) & (Vv > .2)                                        # brass dark/rusty faces, vines
    _c['l'] = (rgb, fg, body, C, bg); return _c['l']
# ---------------- shield ----------------
SS = 863.0       # px per unit: the whole front drawing (thorn tip to thorn tip, 647 px) = 0.75 units
S_FC = (451.5, 354.5)     # shield centre in the front view (u, v)
S_BC = (1718.5, 354.5)    # shield centre in the back view
S_SZ0 = 1050.0            # side view: the rim's front face plane (u); set in shield_geom()
S_FREG = (100, 20, 800, 700); S_SREG = (900, 20, 1250, 700); S_BREG = (1360, 20, 2080, 700)
def s_front(p): return S_FC[0] + p[..., 0] * SS, S_FC[1] - p[..., 1] * SS, p[..., 2]
def s_back(p): return S_BC[0] - p[..., 0] * SS, S_FC[1] - p[..., 1] * SS, -p[..., 2]
GEO = {'side_u0': 1090.0}     # side view: the rim band's middle (z = 0 in sheet coordinates)
def s_side(p): return GEO['side_u0'] - p[..., 2] * SS, S_FC[1] - p[..., 1] * SS, p[..., 0]
def shield():
    if 's' in _c: return _c['s']
    rgb = seg.load(S_SHEET); fg, bg = seg.mask(rgb); H, S, Vv = hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    body = {}
    for k, reg in (('front', S_FREG), ('side', S_SREG), ('back', S_BREG)):
        body[k] = largest(region(fg, reg))
    C = {}
    C['green'] = (G > R - 5) & (G > B + 30) & (H > 65) & (H < 150) & (S > .4)
    C['purple'] = (H > 255) & (H < 320) & (S > .3)
    C['gold'] = (H > 30) & (H < 55) & (S > .6) & (Vv > .7)
    C['wood'] = (H < 32) & (S > .45) & (Vv < .72)
    _c['s'] = (rgb, fg, body, C, bg); return _c['s']
def bleed(rgb, m, erode=1):
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48, 96):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
def runs(row):
    xs = np.nonzero(row)[0]
    if not len(xs): return []
    r = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1); return [(a[0], a[-1]) for a in r]
if __name__ == '__main__':
    rgb, fg, body, C, _ = lantern(); vis = (rgb * .4).astype(np.uint8)
    for k, m in body.items(): vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m); vis[e] = (0, 255, 255)
    cv2.imwrite(ME + 'out/l_masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    rgb, fg, body, C, _ = shield(); vis = (rgb * .4).astype(np.uint8)
    for k, m in body.items(): vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m); vis[e] = (0, 255, 255)
    cv2.imwrite(ME + 'out/s_masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    for k, m in body.items():
        ys, xs = np.nonzero(m); print('shield', k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'centre', (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2)
    rgb, fg, body, C, _ = lantern()
    for k, m in body.items():
        ys, xs = np.nonzero(m); print('lantern', k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max())
