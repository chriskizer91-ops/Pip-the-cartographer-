# Finds reference views (findables_a.png = the clearer sheet for all four objects; findables_b.png is only looked at for comparison).
# Every drawing is one three-quarter view. Each is treated as an orthographic camera: yaw th (camera on the +x side of the object,
# so the picture shows the front (+z) and the right (+x) faces), pitch ph (looking down), px per unit s, picture position of the
# model origin (u0, v0).  u = u0 + s * (p . R),  v = v0 - s * (p . U),  depth = p . D (larger = nearer the camera).
# Cameras are estimated from each object's own geometry (box edges for the chest and pedestal, the ring's ellipse, the boulder's
# ground contact) in sculpt.py and stored in out/cams.json.
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/finds/'
SHEET = W + 'refs/batch3/findables_a.png'; SHEET_B = W + 'refs/batch3/findables_b.png'
F32 = np.float32
# picture regions (x0, y0, x1, y1) of each drawing on sheet A
REG = {'chest': (60, 140, 482, 470), 'chestMid': (560, 110, 975, 470), 'chestOpen': (1040, 30, 1480, 470),
       'ped': (75, 505, 455, 975), 'ring': (540, 640, 940, 960), 'boulder': (1010, 580, 1500, 975)}
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    """c = dict(th, ph, s, u0, v0) -> proj(p) = (u, v, depth)"""
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def cams():
    return json.load(open(ME + 'out/cams.json'))
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    sz = ndi.sum(m, lab, range(1, n + 1)); return lab == 1 + int(np.argmax(sz))
def poly_mask(shape, pts):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
# things the drawings show around the objects that are not part of them (grass tufts, pebbles, the floating acorn and its sparkles)
EXCL = {
    'ped': [[(75, 505), (455, 505), (455, 694), (75, 694)],                                          # acorn, sparkles and glow above the top
            [(75, 840), (116, 860), (116, 930), (75, 935)], [(398, 870), (455, 860), (455, 960), (410, 945), (398, 905)]],   # grass left / right
    'boulder': [[(1010, 850), (1062, 880), (1080, 925), (1040, 930), (1010, 920)],                   # grass left
                [(1395, 860), (1500, 860), (1500, 975), (1395, 975)],                                # grass right
                [(1070, 905), (1150, 900), (1158, 950), (1070, 950)], [(1150, 925), (1195, 922), (1200, 955), (1150, 955)],   # pebbles
                [(1290, 895), (1365, 885), (1385, 940), (1295, 948)]],
}
def hull_fill(m, polys):
    """where grass or a pebble stands in front of the object, the object's outline is its convex hull (the hidden edge is not drawn)"""
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); h = cv2.convexHull(np.vstack(cs))
    hm = np.zeros(m.shape, np.uint8); cv2.fillPoly(hm, [h], 1); occ = np.zeros(m.shape, bool)
    for p in polys: occ |= poly_mask(m.shape, p)
    return m | (hm.astype(bool) & occ)
def load_a():
    if 'a' in _c: return _c['a']
    rgb = seg.load(SHEET); fg, bg = seg.mask(rgb, drop_shadow=True); _c['a'] = (rgb, fg, bg); return _c['a']
def masks():
    """object masks per drawing + colour classes"""
    if 'm' in _c: return _c['m']
    rgb, fg, bg = load_a(); H, S, Vv = hsv(rgb); f = rgb.astype(np.int32); R, Gc, B = f[..., 0], f[..., 1], f[..., 2]
    d = np.abs(f - bg).max(2)
    shadow = (H > 19) & (H < 32) & (S > .4) & (S < .56) & (Vv > .5) & (Vv < .74)          # the background darkened under the objects
    M = {}
    # chest: wood (orange-brown / dark red-brown) and gold; drop the cast shadow (greyer, lighter than the wood)
    for k in ('chest', 'chestMid', 'chestOpen'):
        m = region(fg, REG[k]) & ~shadow
        if k == 'chestOpen':     # the light burst: yellow-white light outside the chest itself, and the sparkle squares
            glowy = (Vv > .85) & (S < .75) & (H > 30) & (H < 60)
            m &= ~glowy | ndi.binary_erosion(m, iterations=6)
            m[:300, :1150] = False                       # the long ray leaving the chest to the upper left
        m = ndi.binary_opening(m, iterations=2); m = largest(m); m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2)); M[k] = m
    # pedestal: stone + moss, without the acorn / glow above it and the grass beside it
    m = region(fg, REG['ped']) & ~shadow
    for p in EXCL['ped']: m &= ~poly_mask(m.shape, p)
    m = largest(ndi.binary_opening(m, iterations=2)); M['ped'] = hull_fill(ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)), EXCL['ped'][1:])
    # boulder
    m = region(fg, REG['boulder']) & ~shadow
    for p in EXCL['boulder']: m &= ~poly_mask(m.shape, p)
    m = largest(ndi.binary_opening(m, iterations=2)); M['boulder'] = hull_fill(ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)), EXCL['boulder'])
    C = {}
    C['gold'] = (H > 32) & (H < 58) & (S > .55) & (Vv > .62)
    C['wood'] = (H < 30) & (S > .45) & (Vv < .8)
    C['moss'] = (H > 48) & (H < 110) & (S > .45) & (Gc > B + 30)
    C['glow'] = (Vv > .82) & (H > 32) & (H < 62) & (S < .85)
    _c['m'] = (rgb, M, C, bg); return _c['m']
def bleed(rgb, m, erode=1):
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48, 96):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, M, C, bg = masks(); vis = (rgb * .35).astype(np.uint8)
    for k, m in M.items():
        vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m, iterations=2); vis[e] = (0, 255, 255)
        ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
    cv2.imwrite(ME + 'out/masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR)); print('masks -> out/masks.png')
