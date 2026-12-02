# Giant clam reference: art/reference/epic/K2_cove_structures_kit.png, bottom row THIRD (closed) and FOURTH (open, pearl) objects:
# two drawings of the same clam on a pure green screen. Each drawing is treated as an orthographic camera: yaw th (camera on the +x
# side when > 0), pitch ph (looking down), s px per metre and the picture position (u0, v0) of the model origin:
#   u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera)
# Model frame: base at y = 0, facing +z (the hinge at the back, -z), centred on the footprint, 1 unit = 1 m.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/coveworks/clam/'
SHEET = W + 'art/reference/epic/K2_cove_structures_kit.png'
REGS = {'closed': (755, 745, 1085, 995), 'open': (1120, 675, 1450, 1000)}     # x0, y0, x1, y1 of each drawing on the sheet
F32 = np.float32
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
_c = {}
def sheet():
    """rgb (whole sheet), fg {view: mask of that drawing only}, bgmask (pure green screen)"""
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    g = f[..., 1] - np.maximum(f[..., 0], f[..., 2]); bgm = g > 90; fgs = {}
    for k, (x0, y0, x1, y1) in REGS.items():
        out = np.zeros_like(bgm); out[y0:y1, x0:x1] = ~bgm[y0:y1, x0:x1]; out = ndi.binary_opening(out, iterations=1)
        lab, n = ndi.label(out); sz = ndi.sum(out, lab, range(1, n + 1)); out = lab == 1 + int(np.argmax(sz)); fgs[k] = out
    _c['r'] = (rgb, fgs, bgm); return _c['r']
CLS = ('pink', 'cream', 'dark', 'pearl')
def classes(rgb):
    """colour classes of the drawings: 0 pink shell (outside and inside), 1 cream rim bands, 2 dark gap, 3 white pearl"""
    H, S, V = hsv(rgb); C = np.full(rgb.shape[:2], -1, np.int8)       # -1 = none of these (green screen, its blended edge pixels)
    C[((H < 13) | (H > 300)) & (V >= .5) & (S > .12)] = 0
    C[(H >= 13) & (H < 50) & (V >= .5)] = 1
    C[V < .5] = 2
    C[(S < .16) & (V > .75)] = 3
    return C
def bleed(rgb, m, erode=1):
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
    rgb, fgs, bgm = sheet(); C = classes(rgb); cols = np.array([(240, 120, 130), (250, 220, 170), (90, 20, 40), (120, 160, 255)], np.uint8)
    ims = []
    for k, (x0, y0, x1, y1) in REGS.items():
        fg = fgs[k]; ys, xs = np.nonzero(fg); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(fg.sum()))
        cl = np.zeros_like(rgb); cl[fg] = cols[C[fg]]; ims.append(np.hstack([rgb[y0:y1, x0:x1], cl[y0:y1, x0:x1]]))
    w = max(i.shape[1] for i in ims); ims = [np.pad(i, ((0, 0), (0, w - i.shape[1]), (0, 0))) for i in ims]
    os.makedirs(ME + 'dbg', exist_ok=True); cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(np.vstack(ims), cv2.COLOR_RGB2BGR))
