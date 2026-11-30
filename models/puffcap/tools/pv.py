# Puffcap reference views (sheet a): masks and pixel<->model mappings. Model units: feet y=0, cap top 1.6, faces +z, creature's left = +x.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg, pseg
W = '/home/claude/work/'; D = W + 'models/puffcap/'
S = 277.0          # px per unit (cap top v=180 .. soles v=623.5 is 443.5 px = 1.6 units)
GY = 623.5         # ground line
FCX = 255.5        # front view: x=0 column (arms, feet and cap rim are symmetric about it)
SCZ = 1077.0       # side view (seen from +x, facing left): z=0 column (centre of the foot)
BCX = 1939.5       # back view x=0 column (refined by fit in paint.py)
VIEW_X = [(45, 464), (491, 887), (923, 1282), (1320, 1707), (1733, 2146)]   # bboxes of the five views on sheet a
_c = {}
def sheet(n='a'):
    if n in _c: return _c[n]
    rgb = seg.load(W + pseg_path(n)); fg, bg, comps = pseg.mask(rgb, 623 if n == 'a' else 678, 215 if n == 'a' else 320)
    _c[n] = (rgb, fg, bg); return _c[n]
def pseg_path(n): return {'a': 'refs/batch4/puffcap_turnaround_a.png', 'b': 'refs/batch4/puffcap_turnaround_b.png'}[n]
poly = pseg.poly
# ---- part boundaries read off the gridded crops (sheet a pixels) ----
C_F = [(0, 440), (30, 442), (60, 449), (115, 462), (165, 463), (178, 440), (192, 415), (215, 400), (255, 394), (295, 400), (318, 415), (332, 440), (345, 463), (396, 462), (451, 449), (481, 442), (520, 440)]   # front: gills/cap above, head below
C_S = [(900, 345), (915, 352), (955, 382), (1000, 398), (1030, 402), (1060, 412), (1100, 432), (1120, 450), (1140, 465), (1158, 482), (1166, 496), (1310, 498)]   # side: same line
# side: the body's back and top run on under the gills (hidden there); a round dome, so the back doesn't show a cut where the cap ends
BODY_S = [(975, 440), (985, 410), (1000, 396), (1030, 390), (1070, 390), (1100, 398), (1125, 415), (1145, 440), (1158, 470), (1163, 500), (1300, 500), (1300, 600), (975, 600)]
ARM_F = [(185, 470), (170, 458), (150, 465), (125, 478), (100, 496), (90, 512), (89, 530), (97, 545), (115, 552), (140, 551), (152, 540), (160, 525), (172, 512), (185, 505)]   # screen-left arm (creature's right, -x)
ARM_S = [(1068, 457), (1095, 455), (1118, 463), (1123, 490), (1115, 522), (1098, 551), (1068, 554), (1050, 532), (1051, 505), (1060, 478)]
def above(shape, line):
    pts = [(line[0][0], -10)] + line + [(line[-1][0], -10)]; return poly(shape, pts)
def mirror_x(pts): return [(2 * FCX - x, y) for x, y in pts]
def bleed(rgb, fg, erode=3):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the rim doesn't streak"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3)
        out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
