# Charms reference views: masks, measured outlines and pixel <-> model mappings for the two sheets (B = primary).
#  Ember Acorn (ember_acorn_b.png): front (left), side (middle, camera on +x: picture-left = model +z), throw (right, tilted, fire trail).
#    1064 px per unit (stem top v=80 .. tip v=612 = 0.5 units). Origin = centre of the acorn body (cap top v=186 .. tip v=612) -> v=399.
#  Gale Feather (gale_feather_b.png): front (left), side edge-on (middle, camera on +x), gust (right; feather drawn as in the front view).
#    643 px per unit (tip v=61 .. quill end v=640 = 0.9 units). Origin = middle of the quill (arc-length midpoint of the shaft curve).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/charms/'
A_SHEET = W + 'refs/batch3/ember_acorn_b.png'; F_SHEET = W + 'refs/batch3/gale_feather_b.png'
F32 = np.float32
# ---------------- acorn ----------------
AS = 1064.0; A_CX = 378.5; A_V0 = 399.0; A_SZ = 1001.0
A_FREG = (150, 60, 650, 618); A_SREG = (780, 60, 1220, 618); A_TREG = (1360, 90, 2020, 520)
def a_front(p): return A_CX + p[..., 0] * AS, A_V0 - p[..., 1] * AS, p[..., 2]
def a_side(p): return A_SZ - p[..., 2] * AS, A_V0 - p[..., 1] * AS, p[..., 0]
# ---------------- feather ----------------
FS = 643.0
# shaft centre line, front view pixels (base -> tip): visible quill traced from the sheet, then the hidden part under the vane up to the tip
F_SHAFT_PX = np.array([(186, 636), (204, 594), (236, 541), (276, 489), (325, 440), (385, 393), (447, 353), (503, 314), (543, 268),
                       (566, 214), (566, 160), (540, 112), (492, 80), (440, 66)], np.float64)
F_QSIDE_U = 996.0      # the quill's line in the side view (z = 0)
F_FREG = (90, 40, 680, 690); F_SREG = (860, 40, 1160, 690); F_GREG = (1300, 40, 2150, 690)
def _arc_mid(P):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; h = d[-1] / 2; i = np.searchsorted(d, h) - 1
    t = (h - d[i]) / (d[i + 1] - d[i]); return P[i] + t * (P[i + 1] - P[i])
F_MID = _arc_mid(F_SHAFT_PX)           # (u, v) of the origin in the front view
F_CX, F_V0 = float(F_MID[0]), float(F_MID[1])
F_GDX = None                           # gust view offset (set by gust_offset)
def f_front(p): return F_CX + p[..., 0] * FS, F_V0 - p[..., 1] * FS, p[..., 2]
def f_side(p): return F_QSIDE_U - p[..., 2] * FS, F_V0 - p[..., 1] * FS, p[..., 0]
def f_px2model(u, v): return np.stack([(np.asarray(u) - F_CX) / FS, (F_V0 - np.asarray(v)) / FS], -1)
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    sz = ndi.sum(m, lab, range(1, n + 1)); return lab == 1 + int(np.argmax(sz))
def acorn():
    """rgb, fg (whole drawing incl. flame wisps), body masks per view (flame wisps outside the shell removed), classes"""
    if 'a' in _c: return _c['a']
    rgb = seg.load(A_SHEET); fg, bg = seg.mask(rgb); fg[614:] = False
    body = {}
    for k, reg in (('front', A_FREG), ('side', A_SREG), ('throw', A_TREG)):
        m = largest(region(fg, reg)); body[k] = m
    # flame wisps that stick out of the shell outline: cut by straight-line interpolation of the shell's edge across the flame rows
    cuts = {'front': [('L', 352, 432), ('R', 362, 434)], 'side': [('L', 302, 416), ('L', 474, 530)]}
    for k, cl in cuts.items():
        m = body[k]
        for side, y0, y1 in cl:
            def edge(y):
                xs = np.nonzero(m[y])[0]; return xs.min() if side == 'L' else xs.max()
            e0, e1 = edge(y0), edge(y1)
            for y in range(y0 + 1, y1):
                e = e0 + (e1 - e0) * (y - y0) / (y1 - y0)
                if side == 'L': m[y, :int(round(e))] = False
                else: m[y, int(round(e)) + 1:] = False
        body[k] = largest(m)
    H, S, V = hsv(rgb); f = rgb.astype(np.int32)
    # glowing crack / flame colour: bright yellow-orange (the shell is a deep red-orange, G ~ 40-80)
    crack = (f[..., 0] > 225) & (f[..., 1] > 100) & (V > .9)
    _c['a'] = (rgb, fg, body, crack, bg); return _c['a']
def feather():
    if 'f' in _c: return _c['f']
    rgb = seg.load(F_SHEET); fg, bg = seg.mask(rgb)
    H, S, V = hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    blue = (S > .3) & (H > 175) & (H < 250)
    white0 = (S < .2) & (V > .8) & (R >= G - 4)
    # the warm-white tip and the cream quill look like the glow halo between the lower barbs: below the tip, warm whites only count on the quill
    Hh, Ww = rgb.shape[:2]; yy = np.mgrid[0:Hh, 0:Ww][0]
    def near_shaft(du, dv):
        q = np.zeros((Hh, Ww), np.uint8); cv2.polylines(q, [np.round(F_SHAFT_PX[:9] + (du, dv)).astype(np.int32)], False, 1, 30); return q.astype(bool)
    blue0 = (S > .3) & (H > 175) & (H < 250)
    cf = np.array(np.nonzero(region(blue0, F_FREG))).mean(1); cg = np.array(np.nonzero(region(blue0, F_GREG))).mean(1); gsh = (cg - cf)[::-1]
    white = white0 & ((B >= G - 9) | (yy < 310) | near_shaft(0, 0) | near_shaft(*gsh))
    lav = (S < .45) & (V > .62) & ((H > 200) | (H < 25)) & (B >= G - 8)
    rib = (G > R + 12) & (S < .35) & (V > .8) & ~blue
    fe = ndi.binary_opening(blue | white | lav, structure=np.ones((5, 5)))
    masks = {}
    m = largest(region(fe, F_FREG)); m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)); masks['front'] = ndi.binary_erosion(m, iterations=1)
    m = largest(region(fe, F_GREG)); m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)); masks['gust'] = ndi.binary_erosion(m, iterations=1)
    # side view: the ribbons wrap around the feather here; keep the feather's own colours inside its traced outline
    poly = np.array([(1001, 60), (1016, 75), (1036, 105), (1050, 150), (1056, 188), (1068, 192), (1061, 245), (1056, 295), (1052, 340), (1054, 363),
                     (1045, 413), (1040, 438), (1025, 447), (1022, 499), (1006, 531), (1000, 560), (1006, 567), (1006, 630), (997, 642), (987, 622),
                     (988, 567), (986, 531), (984, 513), (972, 445), (975, 422), (968, 385), (965, 358), (972, 335), (977, 295), (984, 245), (990, 154),
                     (995, 131)], np.int32)
    pm = np.zeros(fg.shape, np.uint8); cv2.fillPoly(pm, [poly], 1); pm = pm.astype(bool)
    m = (blue | white0 | lav | rib) & pm; m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2)) & pm
    masks['side'] = largest(m)
    _c['f'] = (rgb, fg, masks, dict(blue=blue, white=white, lav=lav, rib=rib), bg); return _c['f']
def bleed(rgb, m, erode=1):
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg, body, crack, _ = acorn(); vis = (rgb * .4).astype(np.uint8)
    for k, m in body.items(): vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m); vis[e] = (0, 255, 255)
    vis[crack & body['front']] = (255, 0, 255)
    cv2.imwrite(ME + 'out/a_masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    rgb, fg, M, C, _ = feather(); vis = (rgb * .4).astype(np.uint8)
    for k, m in M.items(): vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m); vis[e] = (255, 0, 0)
    for u, v in F_SHAFT_PX.astype(int): cv2.circle(vis, (u, v), 3, (255, 255, 0), -1)
    cv2.circle(vis, (int(F_CX), int(F_V0)), 6, (255, 0, 255), -1)
    cv2.imwrite(ME + 'out/f_masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    print('feather origin px', F_MID.round(1), {k: int(m.sum()) for k, m in M.items()})
