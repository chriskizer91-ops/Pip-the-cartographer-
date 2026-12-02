# Stone arch footbridge reference: art/reference/epic/K2_cove_structures_kit.png, top row MIDDLE object (one three-quarter drawing on a
# pure green screen). The drawing is treated as an orthographic camera: yaw th, pitch ph (looking down), s px per metre and the picture
# position (u0, v0) of the model origin:  u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera).
# Model frame: base y = 0, the span runs along z (Pip walks along z), the drawing's LEFT end (the steps) is the +z end, the drawn arch face
# is the +x side, the deck is centred on x = 0 and the span centred on z = 0, 1 unit = 1 m. The camera sits on the +x / +z side.
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
W = '/home/claude/work/'; ME = W + 'models/coveworks/archbridge/'
SHEET = W + 'art/reference/epic/K2_cove_structures_kit.png'
REG = (440, 40, 1030, 320)        # x0, y0, x1, y1 of the drawing on the sheet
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
    """rgb (whole sheet), fg (this drawing only, see-through gaps between rails and posts kept open), keyed (green excess per pixel)"""
    if 'r' in _c: return _c['r']
    rgb = cv2.cvtColor(cv2.imread(SHEET), cv2.COLOR_BGR2RGB); f = rgb.astype(np.float32)
    g = f[..., 1] - np.maximum(f[..., 0], f[..., 2])            # green-screen key: how much greener than red / blue
    fg = g < 90; out = np.zeros_like(fg); x0, y0, x1, y1 = REG; out[y0:y1, x0:x1] = fg[y0:y1, x0:x1]
    out = ndi.binary_opening(out, iterations=1)
    lab, n = ndi.label(out); sz = ndi.sum(out, lab, range(1, n + 1)); out = np.isin(lab, 1 + np.nonzero(sz > 40)[0])
    _c['r'] = (rgb, out, g); return _c['r']
def classes(rgb, fg, g):
    """colour classes of the drawing: wood (orange-brown posts and rails), stone (pinkish-beige to grey-violet blocks, also the dark
    shadowed arch underside), grass (yellow-green tufts). Pixels on the green-screen fringe (green excess) belong to nothing but grass."""
    H, S, V = hsv(rgb); C = {}; inner = ndi.binary_erosion(fg, iterations=1)
    fringe = (g > 18)
    C['grass'] = fg & (H > 50) & (H < 150) & (S > .38) & (V > .25)
    C['wood'] = inner & ~fringe & (H >= 10) & (H < 35) & (S > .6) & (V > .25) & (V < .97) & ~C['grass']
    C['stone'] = inner & ~fringe & ~C['grass'] & ~C['wood']
    return C, (H, S, V)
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
    rgb, fg, g = sheet(); x0, y0, x1, y1 = REG; C, _ = classes(rgb, fg, g)
    ys, xs = np.nonzero(fg); print('bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(fg.sum()))
    vis = (rgb * .35).astype(np.uint8); vis[fg] = rgb[fg]; e = fg & ~ndi.binary_erosion(fg); vis[e] = (255, 0, 255)
    cl = np.zeros_like(rgb); cl[:] = (60, 60, 60); cl[~fg] = (200, 200, 200)
    for k, c in {'wood': (200, 110, 30), 'stone': (150, 140, 170), 'grass': (60, 220, 60)}.items(): cl[C[k]] = c
    out = np.vstack([vis[y0:y1, x0:x1], cl[y0:y1, x0:x1]]); out = cv2.resize(out, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(ME + 'dbg/masks.png', cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
