# Ink bottle reference: art/reference/epic/K0_cartographer_s_kit.png, bottom row SECOND object (one three-quarter drawing on a pure
# green screen; copied from models/survey/surveypin/tools/views.py). The drawing is treated as an orthographic camera: yaw th, pitch ph
# (looking down), s px per metre and the picture position (u0, v0) of the model origin:
#   u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera)
# Model frame: bottle axis = y, base centre at the origin; the quill leans toward the camera's right.
# Only the biggest piece of foreground in the box is kept (the ink puddle's edge pokes into it).
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/survey/inkbottle/'
SHEET = W + 'art/reference/epic/K0_cartographer_s_kit.png'
REG = (430, 500, 740, 940)        # x0, y0, x1, y1 of the drawing on the sheet
F32 = np.float32
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def pic_ray(cam, u, v):
    R, U, D = cam_vectors(cam['th'], cam['ph']); return R * (u - cam['u0']) / cam['s'] + U * (cam['v0'] - v) / cam['s'], D
def pic_on_plane(cam, u, v, n, d):
    """the point on plane n.p = d seen at picture (u, v)"""
    b, D = pic_ray(cam, u, v); n = np.asarray(n, np.float64); t = (d - n @ b) / (n @ D); return b + D * t
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
_c = {}
def sheet():
    """rgb (whole sheet), fg (this drawing only), key (how much greener than red / blue: the green screen is ~255, the art < 50)"""
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    key = f[..., 1] - np.maximum(f[..., 0], f[..., 2])
    fg = key <= 90; out = np.zeros_like(fg); x0, y0, x1, y1 = REG; out[y0:y1, x0:x1] = fg[y0:y1, x0:x1]
    out = ndi.binary_opening(out, iterations=1)
    lab, n = ndi.label(out); sz = ndi.sum(out, lab, range(1, n + 1)); out = lab == 1 + int(np.argmax(sz))
    _c['r'] = (rgb, out, key); return _c['r']
def clean_fg(fg, key, erode=1):
    """foreground pixels safe to paint from: away from the outline and with no green-screen tint"""
    return ndi.binary_erosion(fg, iterations=erode) & (key < 50)
def classes(rgb):
    H, S, V = hsv(rgb)
    brass = (H >= 22) & (H < 62) & (S > .45) & (V > .45)       # the neck ring (gold / orange-yellow)
    glass = ((H >= 200) & (H < 320)) | (V < .2) | (S < .12)  # violet / blue glass, its near-black ink and white glints
    return {'brass': brass, 'glass': glass}, (H, S, V)
def bleed(rgb, m, erode=0):
    """fill everything outside mask m with the colours of m spread outward (so a part reads only its own colours)"""
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-6); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg, key = sheet(); x0, y0, x1, y1 = REG; C, _ = classes(rgb)
    ys, xs = np.nonzero(fg); print('bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(fg.sum()))
    vis = (rgb * .35).astype(np.uint8); vis[fg] = rgb[fg]; e = fg & ~ndi.binary_erosion(fg); vis[e] = (255, 0, 255)
    crop = vis[y0:y1, x0:x1]; crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    for gx in range(0, x1 - x0, 10):
        if (x0 + gx) % 50 == 0:
            cv2.line(crop, (gx * 2, 0), (gx * 2, crop.shape[0]), (255, 255, 255), 1); cv2.putText(crop, str(x0 + gx), (gx * 2 + 2, 12), 0, .4, (255, 255, 255), 1)
    for gy in range(0, y1 - y0, 10):
        if (y0 + gy) % 50 == 0:
            cv2.line(crop, (0, gy * 2), (crop.shape[1], gy * 2), (255, 255, 255), 1); cv2.putText(crop, str(y0 + gy), (2, gy * 2 - 2), 0, .4, (255, 255, 255), 1)
    os.makedirs(ME + 'dbg', exist_ok=True); cv2.imwrite(ME + 'dbg/grid.png', cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
    cl = np.zeros_like(rgb); cl[fg] = (230, 200, 150); cl[C['brass'] & fg] = (230, 170, 20); cl[C['glass'] & fg] = (90, 60, 150); cl[fg & ~clean_fg(fg, key)] = (255, 0, 255)
    cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(cv2.resize(cl[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
