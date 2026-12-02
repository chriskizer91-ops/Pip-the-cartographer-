# Odo reference views (art/reference/epic/C1_odo_the_miller.png): masks, traced part outlines, pixel <-> model mappings.
# Model units (metres): boot soles y=0, hat top 2.70, faces +z, Odo's own left = +x. Side view = camera on +x (face to the LEFT).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/covefolk/odo/'
SHEET = W + 'art/reference/epic/C1_odo_the_miller.png'
GY = 650.0          # ground line (boot soles)
S = 218.0           # px per metre: hat top v=61 .. soles v=650 = 589 px = 2.70 m
FCX = 254.0         # front view: x=0 column
SCZ = 1062.0        # side view: z=0 column (leg centre); z = (SCZ - u) / S
BCX = 1933.0        # back view: x=0 column; x = (BCX - u) / S
VIEW_X = [(40, 480), (480, 905), (905, 1310), (1310, 1725), (1725, 2150)]   # front, 3/4 front, side, 3/4 back, back
fx = lambda u: (u - FCX) / S; fy = lambda v: (GY - v) / S; sz = lambda u: (SCZ - u) / S; bx = lambda u: (BCX - u) / S
_c = {}
def sheet():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb)
    fg[int(GY) + 1:] = False
    f = rgb.astype(np.float32); d = np.abs(f - bg).max(2)
    # the contact shadow strip under the boots (v 646..650): keep only boot-dark pixels
    L = seg.lum(f); band = np.zeros_like(fg); band[644:int(GY) + 1] = True; fg &= ~(band & (L > 115))
    low = np.zeros_like(fg); low[575:] = True; fg &= ~(low & (d < 20))      # background closed in between the legs
    fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c['a'] = (rgb, fg, bg); return _c['a']
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
# ---------------- traced part outlines (sheet pixels), intersected with the drawing's foreground ----------------
HAT_F = [(255, 62), (300, 76), (324, 90), (338, 116), (340, 122), (380, 138), (412, 168), (434, 206), (420, 230), (404, 252), (390, 248), (372, 215), (348, 170),
         (316, 150), (252, 144), (180, 150), (152, 166), (126, 200), (118, 240), (106, 254), (92, 236), (76, 206), (100, 166), (128, 140), (170, 122), (180, 98), (204, 76)]
HAT_S = [(956, 98), (1000, 98), (1038, 95), (1056, 84), (1097, 66), (1125, 68), (1161, 91), (1186, 118), (1202, 155), (1206, 186), (1220, 223), (1236, 264),
         (1229, 275), (1193, 241), (1156, 200), (1093, 164), (1034, 139), (988, 123), (961, 109)]
HAT_B = [(1932, 60), (1990, 72), (2030, 100), (2060, 140), (2098, 200), (2080, 225), (2040, 250), (1990, 268), (1935, 276), (1880, 268), (1830, 250), (1790, 225),
         (1768, 200), (1805, 140), (1835, 100), (1875, 72)]
# head without ears, continued up under the hat (the hidden part is a guess: a rounded cranium)
HEAD_F = [(254, 118), (318, 126), (348, 155), (358, 190), (360, 235), (368, 255), (362, 272), (342, 288), (300, 303), (254, 307), (208, 303), (166, 288),
          (146, 272), (140, 255), (148, 235), (150, 190), (160, 155), (190, 126)]
HEAD_S = [(1000, 120), (1060, 110), (1120, 125), (1150, 170), (1158, 220), (1148, 262), (1120, 290), (1080, 305), (1030, 312), (990, 305), (965, 290),
          (952, 268), (945, 250), (936, 228), (945, 212), (960, 205), (975, 180), (985, 150)]
EAR_F = [(119, 182), (140, 178), (160, 186), (162, 236), (140, 240), (122, 228), (116, 205)]           # screen left = Odo's right (-x)
EAR_S = [(1093, 188), (1112, 180), (1135, 185), (1146, 210), (1140, 236), (1115, 241), (1097, 228)]
# torso: shirt, vest, apron (no arms, head, legs below the apron hem)
TORSO_F = [(160, 345), (185, 330), (215, 312), (295, 312), (325, 330), (350, 345), (358, 380), (362, 440), (366, 500), (362, 525), (360, 553), (147, 553),
           (146, 520), (148, 460), (150, 400), (152, 370)]
TORSO_S = [(1025, 312), (1095, 312), (1115, 330), (1122, 360), (1124, 420), (1126, 470), (1125, 520), (1122, 553), (963, 553), (962, 500), (965, 440),
           (972, 400), (985, 370), (1000, 345), (1012, 328)]
# flour sack: back view x (no arm), side view z (behind the body)
SACK_B = [(1790, 318), (1840, 298), (1882, 306), (1900, 330), (1903, 380), (1898, 420), (1880, 445), (1835, 456), (1790, 448), (1772, 425), (1767, 385), (1775, 345)]
SACK_S = [(1120, 300), (1150, 290), (1195, 298), (1235, 322), (1241, 350), (1246, 385), (1240, 420), (1225, 440), (1190, 453), (1150, 453), (1125, 440), (1118, 420)]
TAIL_S = [(1124, 500), (1150, 505), (1190, 528), (1230, 528), (1262, 515), (1280, 520), (1262, 548), (1230, 575), (1195, 593), (1160, 597), (1130, 592), (1122, 560)]
def masks():
    rgb, fg, bg = sheet(); sh = fg.shape
    P = lambda pts: poly(sh, pts) & fg
    M = dict(rgb=rgb, fg=fg)
    M['hat_f'] = P(HAT_F); M['hat_s'] = P(HAT_S); M['hat_b'] = P(HAT_B)
    M['head_f'] = P(HEAD_F) & ~M['hat_f']; M['head_s'] = P(HEAD_S) & ~M['hat_s']
    M['head_fu'] = poly(sh, HEAD_F) & (fg | poly(sh, HAT_F)); M['head_su'] = poly(sh, HEAD_S) & (fg | poly(sh, HAT_S))    # with the part under the hat
    M['ear_f'] = P(EAR_F); M['ear_s'] = P(EAR_S)
    M['torso_f'] = P(TORSO_F); M['torso_s'] = P(TORSO_S)
    M['sack_b'] = P(SACK_B); M['sack_s'] = P(SACK_S); M['tail_s'] = P(TAIL_S)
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
    cols = {'hat_f': (0, 255, 0), 'hat_s': (0, 255, 0), 'hat_b': (0, 255, 0), 'head_fu': (255, 0, 255), 'head_su': (255, 0, 255), 'ear_f': (0, 0, 255), 'ear_s': (0, 0, 255),
            'torso_f': (255, 255, 0), 'torso_s': (255, 255, 0), 'sack_b': (0, 255, 255), 'sack_s': (0, 255, 255), 'tail_s': (255, 128, 0)}
    for k, col in cols.items():
        mk = M[k]; e = mk & ~ndi.binary_erosion(mk, iterations=1); dbg[e] = col
    e = M['fg'] & ~ndi.binary_erosion(M['fg']); dbg[e] = (255, 0, 0)
    cv2.imwrite(D + 'out/parts.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
    for x0, x1 in VIEW_X:
        r = np.nonzero(M['fg'][:, x0:x1].any(1))[0]; c = np.nonzero(M['fg'][:, x0:x1].any(0))[0]; print('view', x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
