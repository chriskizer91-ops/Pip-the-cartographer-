# Fennimore reference views (art/reference/epic/C6_fennimore.png): masks, traced part outlines, pixel <-> model mappings.
# Model units (metres): foot soles y=0, hat top 2.70 (Pip's height), faces +z, Fennimore's own left = +x. Side view = camera on +x (face to the LEFT).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/mere/fennimore/'
SHEET = W + 'art/reference/epic/C6_fennimore.png'
GY = 606.0          # ground line (foot soles)
S = 181.5           # px per metre: hat top v=116 .. soles v=606 = 490 px = 2.70 m
FCX = 252.0         # front view: x=0 column
SCZ = 1085.0        # side view: z=0 column (body / leg centre); z = (SCZ - u) / S
BCX = 1933.0        # back view: x=0 column; x = (BCX - u) / S
VIEW_X = [(40, 490), (490, 905), (905, 1300), (1300, 1715), (1715, 2160)]   # front, 3/4 front, side, 3/4 back, back
fx = lambda u: (u - FCX) / S; fy = lambda v: (GY - v) / S; sz = lambda u: (SCZ - u) / S; bx = lambda u: (BCX - u) / S
px = lambda x: FCX + x * S; py = lambda y: GY - y * S; pz = lambda z: SCZ - z * S
_c = {}
def sheet():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb)
    fg[int(GY) + 1:] = False
    f = rgb.astype(np.float32)
    # the contact shadow strip under the feet: keep only green (foot) pixels there
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); H = hsv[..., 0] * 360 / 256; Sa = hsv[..., 2] * 0 + hsv[..., 1] / 255
    band = np.zeros_like(fg); band[598:int(GY) + 1] = True; green = (H > 55) & (H < 150) & (Sa > .3); fg &= ~(band & ~green)
    fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c['a'] = (rgb, fg, bg); return _c['a']
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
def mirror(half, c):
    """left half (from the top centre round the screen-left side to the bottom centre) -> full symmetric outline about column c"""
    return list(half) + [(2 * c - u, v) for u, v in half[::-1][1:-1]]
# ---------------- traced part outlines (sheet pixels) ----------------
HAT_F = mirror([(252, 117), (210, 127), (165, 164), (128, 200), (96, 245), (92, 282), (101, 300), (119, 314), (133, 291), (128, 250), (137, 218),
                (169, 182), (252, 178)], FCX)
HAT_S = [(968, 159), (1034, 145), (1077, 119), (1147, 125), (1181, 155), (1197, 186), (1196, 236), (1196, 300), (1175, 299), (1134, 273), (1093, 245),
         (1052, 223), (1025, 195), (997, 184), (979, 186), (970, 168)]
HAT_B = [(1929, 117), (2007, 150), (2045, 185), (2073, 228), (2084, 250), (2057, 289), (2001, 317), (1929, 322), (1851, 317), (1790, 278), (1782, 244),
         (1801, 211), (1834, 172), (1868, 133)]
# head (no hat), continued up under the hat (the hidden crown is a guess: a rounded dome)
HEAD_F = mirror([(252, 135), (205, 142), (170, 165), (150, 200), (140, 236), (133, 282), (137, 305), (158, 327), (196, 348), (252, 355)], FCX)
HEAD_S = [(1010, 150), (1060, 138), (1120, 148), (1160, 190), (1178, 250), (1178, 305), (1150, 335), (1090, 345), (1038, 350), (1006, 337), (979, 318),
          (963, 291), (960, 268), (965, 250), (979, 236), (995, 215), (1004, 190)]
# torso with the vest (no arms, head, bag; legs below)
TORSO_F = mirror([(252, 345), (200, 347), (165, 350), (148, 365), (140, 395), (132, 430), (128, 454), (124, 476), (126, 492), (138, 500), (142, 522),
                  (160, 540), (196, 554), (252, 558)], FCX)
TORSO_S = [(1011, 340), (1134, 338), (1156, 349), (1179, 376), (1193, 417), (1202, 458), (1204, 490), (1188, 522), (1156, 545), (1100, 556), (1056, 556),
           (1011, 547), (979, 531), (965, 513), (963, 467), (965, 431), (970, 395), (979, 367)]
def masks():
    rgb, fg, bg = sheet(); sh = fg.shape
    P = lambda pts: poly(sh, pts) & fg
    M = dict(rgb=rgb, fg=fg)
    M['hat_f'] = P(HAT_F); M['hat_s'] = P(HAT_S); M['hat_b'] = P(HAT_B)
    M['head_f'] = poly(sh, HEAD_F) & (fg | poly(sh, HAT_F)); M['head_s'] = poly(sh, HEAD_S) & (fg | poly(sh, HAT_S))
    M['torso_f'] = poly(sh, TORSO_F); M['torso_s'] = poly(sh, TORSO_S)
    return M
def bleed(rgb, fg, erode=2):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the rim doesn't streak"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    M = masks(); dbg = M['rgb'].copy()
    cols = {'hat_f': (0, 0, 255), 'hat_s': (0, 0, 255), 'hat_b': (0, 0, 255), 'head_f': (255, 0, 255), 'head_s': (255, 0, 255),
            'torso_f': (0, 255, 255), 'torso_s': (0, 255, 255)}
    for k, col in cols.items():
        mk = M[k]; e = mk & ~ndi.binary_erosion(mk, iterations=1); dbg[e] = col
    e = M['fg'] & ~ndi.binary_erosion(M['fg']); dbg[e] = (255, 0, 0)
    cv2.imwrite(D + 'out/parts.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
    for x0, x1 in VIEW_X:
        r = np.nonzero(M['fg'][:, x0:x1].any(1))[0]; c = np.nonzero(M['fg'][:, x0:x1].any(0))[0]; print('view', x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
