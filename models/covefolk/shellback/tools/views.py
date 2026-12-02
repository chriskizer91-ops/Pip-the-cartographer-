# Shellback reference views (art/reference/epic/C3_shellback.png, 1536 x 1024): masks and orthographic cameras.
# Model frame (metres): belly bottom y = 0, faces +z (head), the turtle's own left = +x, origin x = z = 0 at the deck centre.
# Each drawing = orthographic camera: yaw th (0 = front, pi/2 = camera on +x so the head points left), pitch ph (looking down,
# pi/2 = straight down), s px per metre, picture position (u0, v0) of the model origin.
#   u = u0 + s * (p . R),  v = v0 - s * (p . U),  depth = p . D (larger = nearer the camera)
# Cameras are fitted in fitcam.py -> out/cams.json.
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; D = W + 'models/covefolk/shellback/'
SHEET = W + 'art/reference/epic/C3_shellback.png'
F32 = np.float32
REG = {'front': (100, 10, 710, 470), 'q': (800, 10, 1440, 470), 'side': (100, 520, 770, 975), 'top': (845, 495, 1415, 995)}
ORDER = ['front', 'q', 'side', 'top']
CAM0 = {'front': dict(th=0., ph=.10, s=200., u0=407., v0=440.), 'q': dict(th=.75, ph=.14, s=200., u0=1120., v0=438.),
        'side': dict(th=np.pi / 2, ph=.09, s=205., u0=489., v0=947.), 'top': dict(th=np.pi / 2, ph=np.pi / 2 - 1e-4, s=153., u0=1170., v0=745.)}
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    Dd = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, Dd
def make_proj(c):
    R, U, Dd = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ Dd).astype(F32)
    proj.D = Dd.astype(F32); proj.cam = c; return proj
def cams():
    c = {k: dict(v) for k, v in CAM0.items()}
    if os.path.exists(D + 'out/cams.json'): c.update(json.load(open(D + 'out/cams.json')))
    return c
def hsv(rgb):
    h = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
_c = {}
def sheet():
    """rgb, fg (union of the four drawings; see-through gaps over 150 px kept open), bg"""
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 16) | (np.abs(ds) > 11)
    L = seg.lum(f); m5 = ndi.uniform_filter(L, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 5) - m5 * m5, 0))
    tex = ndi.binary_erosion(ndi.uniform_filter((sd > 1.3).astype(np.float32), 7) > .45, iterations=3)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
    shadow = (dl < 0) & (dl > -90) & (np.abs(cf - cb).sum(-1) < .045)
    fg &= ~(shadow & ~tex); fg |= tex
    fg = ndi.binary_opening(fg, iterations=2); fg = ndi.binary_closing(fg, iterations=3)
    holes = ndi.binary_fill_holes(fg) & ~fg; lab, n = ndi.label(holes)
    if n:
        sz = ndi.sum(holes, lab, range(1, n + 1)); fg |= np.isin(lab, 1 + np.nonzero(sz < 150)[0])
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 3000)[0])
    _c['r'] = (rgb, fg, bg); return _c['r']
def vmask(name):
    rgb, fg, _ = sheet(); x0, y0, x1, y1 = REG[name]; m = np.zeros_like(fg); m[y0:y1, x0:x1] = fg[y0:y1, x0:x1]; return m
def bleed(rgb, fg, erode=2):
    """extend foreground colour past the silhouette (normalised Gaussian pyramid), seeded from an eroded mask so the rim doesn't streak"""
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
if __name__ == '__main__':
    rgb, fg, bg = sheet(); vis = rgb.copy(); e = fg & ~ndi.binary_erosion(fg); vis[e] = (255, 0, 0)
    for k in ORDER:
        m = vmask(k); r = np.nonzero(m.any(1))[0]; c = np.nonzero(m.any(0))[0]; print(k, 'rows', r.min(), r.max(), 'cols', c.min(), c.max(), 'px', m.sum())
    cv2.imwrite(D + 'dbg/fg.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
