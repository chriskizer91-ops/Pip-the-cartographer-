# Flora reference: environment_kit_b.png (primary), a 3x4 grid of props, each drawn ONCE from a three-quarter view.
# Our six: oak, birch, pine, mossy boulder (top row), small rock, flower bush (middle row).
# Camera (one for the whole sheet, estimated from the drawings' own geometry): near-orthographic, looking slightly down by PITCH.
#  - the pine trunk's bottom edge: 71 px wide, its front corner dips 6 px below the side corners -> sin(pitch) ~ .17
#  - the fence post (same sheet): cap / foot edges dip 3-6 px over 25-52 px -> sin(pitch) ~ .1-.12
#  - the oak's front root tips (16 px below the side tips, roots about as long as the side ones) -> sin(pitch) ~ .23-.26
#  -> pitch 12 degrees. Yaw: the drawing IS the model's front view (camera on +z), so the art view = orbit yaw 0, pitch 12 deg.
# Model -> picture: u = CU + S x,  v = V0 - S (y cos p - z sin p),  depth toward the camera = y sin p + z cos p.
# Per object: S (px per unit, from the height asked for), CU (axis), V0 (picture row of the ground point under the axis).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/flora/'
SHEET = W + 'refs/batch6/environment_kit_b.png'; SHEET2 = W + 'refs/batch5/environment_kit.png'
F32 = np.float32
PITCH = np.radians(12.0); CP, SP = np.cos(PITCH), np.sin(PITCH)
DIR = np.array([0, SP, CP], F32)          # toward the camera
# bbox (x0, y0, x1, y1) in the sheet, axis u, ground row v0, px per unit
OBJ = {'oak': dict(box=(12, 20, 332, 375)), 'birch': dict(box=(350, 12, 615, 375)), 'pine': dict(box=(636, 10, 912, 375)),
       'boulder': dict(box=(932, 104, 1242, 358)), 'rock': dict(box=(66, 500, 256, 662)), 'bush': dict(box=(298, 445, 590, 686))}
# S from the height asked for: (bottom row - top row) = S (H cos p + zf sin p), zf = depth of the lowest drawn front point (root tips,
# trunk front, the rock's believable half depth); V0 = bottom row - S zf sin p.
GEO = {'oak': (176.0, 352.5, 73.3), 'birch': (476.0, 360.0, 77.0), 'pine': (773.5, 360.0, 69.9),
       'boulder': (1085.0, 326.8, 136.0), 'rock': (161.0, 637.3, 186.0), 'bush': (443.0, 652.3, 169.8)}
HEIGHT = {'oak': 4.5, 'birch': 4.5, 'pine': 5.0, 'boulder': 1.6, 'rock': .7, 'bush': 1.2}
def proj(name):
    cu, v0, s = GEO[name]
    def f(p):
        p = np.asarray(p, F32); return cu + s * p[..., 0], v0 - s * (p[..., 1] * CP - p[..., 2] * SP), p[..., 1] * SP + p[..., 2] * CP
    return f
def unproj(name, u, v, z):
    """picture point + depth coordinate z (model z) -> model point"""
    cu, v0, s = GEO[name]; x = (u - cu) / s; y = ((v0 - v) / s + z * SP) / CP; return np.array([x, y, z], F32)
def flipz(pr):
    def f(p): u, v, d = pr(p); return u, v, -d
    return f
_c = {}
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    sz = ndi.sum(m, lab, range(1, n + 1)); return lab == 1 + int(np.argmax(sz))
def sheet(path=SHEET):
    if path in _c: return _c[path]
    rgb = seg.load(path); fg, bg = seg.mask(rgb); _c[path] = (rgb, fg, bg); return _c[path]
def obj(name):
    """rgb, outline mask of this object (whole sheet size), colour classes"""
    k = 'o_' + name
    if k in _c: return _c[k]
    rgb, fg, bg = sheet(); x0, y0, x1, y1 = OBJ[name]['box']; m = np.zeros_like(fg); m[y0:y1, x0:x1] = fg[y0:y1, x0:x1]
    m = largest(m) if name not in ('boulder', 'rock') else m
    H, S, Vv = hsv(rgb); f = rgb.astype(np.int32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    C = {}
    C['green'] = m & (H > 55) & (H < 175) & (S > .25)
    C['bark'] = m & (H < 40) & (S > .35) & ~C['green']
    C['white'] = m & (S < .3) & (Vv > .62) & ~C['green']              # birch bark light / white petals
    C['black'] = m & (Vv < .38) & (S < .55) & ~C['green']             # birch marks
    C['pink'] = m & ((H > 330) | (H < 12)) & (S > .25) & (Vv > .6)
    C['orange'] = m & (H > 25) & (H < 52) & (S > .6) & (Vv > .7)
    C['grey'] = m & ~C['green'] & (S < .35)
    _c[k] = (rgb, m, C); return _c[k]
def bleed(rgb, m, erode=1):
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48, 96):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
NAMES = ['oak', 'birch', 'pine', 'boulder', 'rock', 'bush']
if __name__ == '__main__':
    rgb, fg, bg = sheet(); vis = (rgb * .35).astype(np.uint8)
    for n in NAMES:
        _, m, C = obj(n); vis[m] = rgb[m]; e = m & ~ndi.binary_erosion(m); vis[e] = (0, 255, 255)
        ys, xs = np.nonzero(m); print(n, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'h px', ys.max() - ys.min() + 1, {k: int(v.sum()) for k, v in C.items()})
        cu, v0, s = GEO[n]; cv2.line(vis, (int(cu), int(v0) - 5), (int(cu), int(v0) + 5), (255, 0, 0), 1)
    cv2.imwrite(ME + 'out/masks.png', cv2.cvtColor(vis[:700], cv2.COLOR_RGB2BGR))
