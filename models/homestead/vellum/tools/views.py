# Aunt Vellum reference views (art/reference/epic/C4_aunt_vellum.png): masks, traced part outlines, pixel <-> model mappings.
# Model units (metres): boot soles y=0, head top 3.0, faces +z, Vellum's own left = +x. Side view = camera on +x (face to the LEFT).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/homestead/vellum/'
SHEET = W + 'art/reference/epic/C4_aunt_vellum.png'
GY = 653.0          # ground line (boot soles)
S = 196.7           # px per metre: head top v=63 .. soles v=653 = 590 px = 3.0 m
FCX = 254.0         # front view: x=0 column (beak / boots centre)
SCZ = 1114.0        # side view: z=0 column (boot shaft centre); z = (SCZ - u) / S
BCX = 1938.0        # back view: x=0 column; x = (BCX - u) / S
VIEW_X = [(20, 485), (485, 925), (925, 1300), (1300, 1712), (1712, 2160)]   # front, 3/4 front, side, 3/4 back, back
fx = lambda u: (u - FCX) / S; fy = lambda v: (GY - v) / S; sz = lambda u: (SCZ - u) / S; bx = lambda u: (BCX - u) / S
px = lambda x: FCX + x * S; py = lambda y: GY - y * S; pz = lambda z: SCZ - z * S
_c = {}
def sheet():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb)
    fg[int(GY) + 1:] = False
    f = rgb.astype(np.float32); d = np.abs(f - bg).max(2)
    L = seg.lum(f); band = np.zeros_like(fg); band[648:int(GY) + 1] = True; fg &= ~(band & (L > 115))      # contact shadow under the soles
    low = np.zeros_like(fg); low[540:] = True; fg &= ~(low & (d < 20))      # background closed in between the legs
    fg = ndi.binary_opening(fg, iterations=1)
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c['a'] = (rgb, fg, bg); return _c['a']
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
# ---------------- traced part outlines (sheet pixels) ----------------
HEAD_F = [(80, 55), (430, 55), (430, 262), (385, 272), (330, 286), (254, 294), (178, 286), (125, 272), (80, 262)]
HEAD_S = [(1003, 55), (1275, 55), (1275, 268), (1235, 280), (1160, 290), (1060, 296), (1010, 292), (1003, 240)]
# body under the shawl and wings (the hidden flanks and back are a guess: a round owl body)
TORSO_F = [(170, 282), (338, 282), (356, 320), (364, 380), (366, 440), (362, 490), (350, 525), (325, 545), (254, 552), (183, 545), (158, 525),
           (146, 490), (142, 440), (144, 380), (152, 320)]
TORSO_S = [(1010, 282), (1196, 282), (1208, 330), (1212, 400), (1207, 460), (1192, 505), (1165, 535), (1110, 552), (1062, 546), (1032, 525),
           (1012, 490), (1002, 440), (1000, 390), (1004, 330)]
def masks():
    rgb, fg, bg = sheet(); sh = fg.shape
    P = lambda pts: poly(sh, pts) & fg
    M = dict(rgb=rgb, fg=fg)
    hs = P(HEAD_S); hs[:, :1003] = False
    M['head_f'] = P(HEAD_F); M['head_s'] = hs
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
    cols = {'head_f': (255, 0, 255), 'head_s': (255, 0, 255), 'torso_f': (255, 255, 0), 'torso_s': (255, 255, 0)}
    for k, col in cols.items():
        mk = M[k]; e = mk & ~ndi.binary_erosion(mk, iterations=1); dbg[e] = col
    e = M['fg'] & ~ndi.binary_erosion(M['fg']); dbg[e] = (255, 0, 0)
    cv2.imwrite(D + 'out/parts.png', cv2.cvtColor(dbg, cv2.COLOR_RGB2BGR))
    for x0, x1 in VIEW_X:
        r = np.nonzero(M['fg'][:, x0:x1].any(1))[0]; c = np.nonzero(M['fg'][:, x0:x1].any(0))[0]; print('view', x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
