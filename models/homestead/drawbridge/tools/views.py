# Drawbridge reference: art/reference/epic/K3_farm_kit.png, bottom row: LEFT = deck raised, RIGHT = deck lowered (two drawings of the
# same bridge on a pure green screen). Each drawing is treated as an orthographic camera: yaw th (camera on the +x side when > 0),
# pitch ph (looking down), s px per metre and the picture position (u0, v0) of the model origin:
#   u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera)
# Model frame: base at y = 0, facing +z (the deck hinges at the towers' front and its tip points to +z when down), centred between
# the towers, 1 unit = 1 m.
import numpy as np, cv2, os
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/homestead/drawbridge/'
SHEET = W + 'art/reference/epic/K3_farm_kit.png'
REGS = {'raised': (40, 650, 730, 1000), 'lowered': (770, 650, 1475, 1000)}     # x0, y0, x1, y1 of each drawing on the sheet
VIEWS = ('raised', 'lowered')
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
        lab, n = ndi.label(out); sz = ndi.sum(out, lab, range(1, n + 1)); out = np.isin(lab, 1 + np.nonzero(sz > 60)[0]); fgs[k] = out
    _c['r'] = (rgb, fgs, bgm); return _c['r']
CLS = ('stone', 'wood', 'banner', 'iron', 'plant', 'flower')
def classes(rgb):
    """colour classes: 0 stone (dull tan / grey), 1 wood (saturated brown-orange), 2 banner (bright red-orange / its yellow hem),
    3 iron (neutral grey chain, caps, rings), 4 plant (green), 5 flower (pink); -1 none"""
    H, S, V = hsv(rgb); C = np.full(rgb.shape[:2], -1, np.int8)
    C[(S < .42)] = 0
    C[(H >= 12) & (H < 48) & (S >= .42)] = 1
    C[((H < 22) | (H > 345)) & (S > .72) & (V > .72)] = 2
    C[(S < .13) & (V > .25)] = 3
    C[(H >= 60) & (H < 170) & (S > .3)] = 4
    C[((H > 300) | (H < 8)) & (S > .2) & (S < .75) & (V > .7)] = 5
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
    rgb, fgs, bgm = sheet(); C = classes(rgb)
    cols = np.array([(150, 140, 120), (160, 90, 30), (255, 60, 20), (60, 120, 255), (40, 200, 40), (255, 120, 220)], np.uint8); ims = []
    for k, (x0, y0, x1, y1) in REGS.items():
        fg = fgs[k]; ys, xs = np.nonzero(fg); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(fg.sum()))
        cl = np.zeros_like(rgb); m = fg & (C >= 0); cl[m] = cols[C[m]]
        vis = (rgb * .35).astype(np.uint8); vis[fg] = rgb[fg]
        a = vis[y0:y1, x0:x1].copy()
        for gx in range(0, x1 - x0):
            if (x0 + gx) % 50 == 0: a[:, gx] = (255, 255, 255)
        for gy in range(0, y1 - y0):
            if (y0 + gy) % 50 == 0: a[gy, :] = (255, 255, 255)
        ims.append(np.hstack([a, cl[y0:y1, x0:x1]]))
    w = max(i.shape[1] for i in ims); ims = [np.pad(i, ((0, 0), (0, w - i.shape[1]), (0, 0))) for i in ims]
    os.makedirs(ME + 'dbg', exist_ok=True); cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(np.vstack(ims), cv2.COLOR_RGB2BGR))
