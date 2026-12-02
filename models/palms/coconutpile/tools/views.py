# Coconut pile reference: art/reference/epic/K1_tropical_plant_kit.png, bottom row SECOND (one three-quarter drawing of three faceted
# coconuts on a pure magenta screen; copied from models/palms/coconutpalm/tools/views.py). The drawing is treated as an orthographic camera: yaw th, pitch ph (looking down), s px per metre and the picture position
# (u0, v0) of the model origin (the trunk's foot centre on the ground):
#   u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera)
# Model frame: base at y = 0, centred on the pile's footprint, front +z, 1 unit = 1 m.
# Magenta key: "magenta-ness" = min(R, B) - G. The screen is (255, 0, 255) -> 255; the coconut browns are all well below 0.
# Edge pixels are blends of the screen and the plant; they are kept OUT of every paint source (the foreground is eroded and the
# coconut colours bled outward over the edge band), so no magenta fringe can reach a coconut edge.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/palms/coconutpile/'
SHEET = W + 'art/reference/epic/K1_tropical_plant_kit.png'
REG = (360, 755, 625, 1000)       # x0, y0, x1, y1 of the drawing on the sheet
F32 = np.float32
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def pic_point(cam, u, v, depth):
    """the 3D point seen at picture (u, v) at the given depth (p . D)"""
    R, U, D = cam_vectors(cam['th'], cam['ph']); return R * (u - cam['u0']) / cam['s'] + U * (cam['v0'] - v) / cam['s'] + D * depth
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
_c = {}
def sheet():
    """rgb (whole sheet), fg (this drawing only), mag (magenta-ness per pixel)"""
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.int32)
    mag = np.minimum(f[..., 0], f[..., 2]) - f[..., 1]
    fg = mag < 60
    out = np.zeros_like(fg); x0, y0, x1, y1 = REG; out[y0:y1, x0:x1] = fg[y0:y1, x0:x1]
    lab, n = ndi.label(out); sz = ndi.sum(out, lab, range(1, n + 1)); out = np.isin(lab, 1 + np.nonzero(sz > 30)[0])
    _c['r'] = (rgb, out, mag); return _c['r']
def clean_fg(fg, mag, erode=1):
    """foreground pixels safe to paint from: no trace of the magenta screen (mag well below 0) and away from the outline"""
    return ndi.binary_erosion(fg, iterations=erode) & (mag < -8)
# the three dark eyes of each coconut (sheet pixels, measured on dbg/grid.png): back, front-left, front-right
EYES = [[(483, 786), (506, 792), (488, 799)], [(420, 869), (443, 877), (423, 884)], [(546, 879), (569, 883), (559, 895)]]
def classes(rgb):
    H, S, V = hsv(rgb); yy, xx = np.mgrid[:rgb.shape[0], :rgb.shape[1]]; near = np.zeros(rgb.shape[:2], bool)
    for nut in EYES:
        for x, y in nut: near |= (xx - x) ** 2 + (yy - y) ** 2 < 11 ** 2
    eye = ndi.binary_dilation(near & (V < .45), iterations=2) & near          # the eye holes only (not the shadow creases)
    return {'eye': eye}, (H, S, V)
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
    rgb, fg, mag = sheet(); x0, y0, x1, y1 = REG; C, _ = classes(rgb)
    ys, xs = np.nonzero(fg); print('bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(fg.sum()))
    Z = 3
    vis = (rgb * .45).astype(np.uint8); vis[fg] = rgb[fg]
    crop = cv2.resize(vis[y0:y1, x0:x1], None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
    for gx in range(0, x1 - x0, 10):
        col = (255, 255, 255) if (x0 + gx) % 50 == 0 else (70, 70, 70)
        cv2.line(crop, (gx * Z, 0), (gx * Z, crop.shape[0]), col, 1)
        if (x0 + gx) % 50 == 0: cv2.putText(crop, str(x0 + gx), (gx * Z + 2, 12), 0, .45, (255, 255, 255), 1)
    for gy in range(0, y1 - y0, 10):
        col = (255, 255, 255) if (y0 + gy) % 50 == 0 else (70, 70, 70)
        cv2.line(crop, (0, gy * Z), (crop.shape[1], gy * Z), col, 1)
        if (y0 + gy) % 50 == 0: cv2.putText(crop, str(y0 + gy), (2, gy * Z - 2), 0, .45, (255, 255, 255), 1)
    os.makedirs(ME + 'dbg', exist_ok=True); cv2.imwrite(ME + 'dbg/grid.png', cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
    cl = (rgb * .5).astype(np.uint8); cl[C['eye'] & fg] = (40, 255, 40)
    cl[fg & ~clean_fg(fg, mag)] = (255, 0, 255)
    cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(cv2.resize(cl[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
