# Watermill reference views (art/reference/epic/H2_pip_s_map_cottage.png): four drawings on one sheet.
#   front (top-left), side with the wheel (top-right, camera on +x so the front points LEFT), back (bottom-left), three-quarter (bottom-right,
#   camera at front-right). Model frame: base y = 0, faces +z, 1 unit = 1 m, the wheel on the +x side.
# Each drawing = an orthographic camera: yaw th (0 = front, pi/2 = camera on +x, pi = back), pitch ph (looking down), s px per metre and the
# picture position (u0, v0) of the model origin:  u = u0 + s (p . R),  v = v0 - s (p . U),  depth = p . D (larger = nearer the camera)
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/homestead/cottage/'
SHEET = W + 'art/reference/epic/H2_pip_s_map_cottage.png'
F32 = np.float32
REG = {'front': (50, 0, 750, 470), 'side': (870, 0, 1440, 470), 'back': (90, 470, 740, 960), 'q': (745, 462, 1536, 1024)}
GROUND = {}
ORDER = ['front', 'side', 'back', 'q']
LAB = {'front': 'front', 'side': 'side', 'back': 'back', 'q': 'three-quarter'}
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
def hsv(rgb):
    h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
_c = {}
def sheet():
    """rgb, fg (all four drawings, ground shadows removed, see-through gaps open), bg"""
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 14) | (np.abs(ds) > 10)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True); chroma = np.abs(cf - cb).sum(-1)
    L = seg.lum(f); m5 = ndi.uniform_filter(L, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 5) - m5 * m5, 0))
    flat = ndi.uniform_filter((sd < 3.0).astype(np.float32), 5) > .8
    shadow = (dl < 0) & (dl > -110) & (chroma < .065) & flat          # cast shadow: background darkened, same chroma, no pixel grain
    fg &= ~shadow
    # the darker tan ground shadow (three-quarter drawing): same hue as the background, darker, a little more saturated, no pixel grain
    Hh, Ss, Vv_ = hsv(rgb); Hb, Sb, Vb = hsv(np.clip(bg, 0, 255).astype(np.uint8))
    flat6 = ndi.uniform_filter((sd < 7.0).astype(np.float32), 5) > .7
    shadow2 = (dl < -15) & (dl > -95) & (np.abs(Hh - Hb) < 9) & (Ss < Sb + .2) & flat6
    shadow2[:820] = False; shadow2[:, :840] = False
    shadow2 = ndi.binary_opening(shadow2, iterations=1); shadow2 = ndi.binary_dilation(shadow2, iterations=1) & (dl < -8); fg &= ~shadow2
    out = np.zeros_like(fg)
    for k, reg in REG.items():
        m = region(fg, reg)
        if k in GROUND:
            g = GROUND[k]; m[g + 1:] = False
            # the shadow strip under the base: keep only columns the object stands in (seen 8 rows higher)
            col = m[g - 9]; band = m[g - 8:g + 1]; band &= col[None]; m[g - 8:g + 1] = band
        m = ndi.binary_opening(m, iterations=1); m = ndi.binary_closing(m, iterations=2)
        lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz > 300)[0])
        filled = ndi.binary_fill_holes(m)
        # see-through gaps: background-coloured holes inside the outline
        hole = filled & ~m; lab, n = ndi.label(hole)
        if n:
            sz = ndi.sum(hole, lab, range(1, n + 1)); small = np.isin(lab, 1 + np.nonzero(sz < 1500)[0]); m |= small
        out |= m
    _c['r'] = (rgb, out, bg); return _c['r']
def classes(rgb, fg):
    """colour classes of the drawings: roof tiles, wood, plaster (cream walls), quoin (pale yellow-tan corner blocks), stone (grey-pink
    base stones), iron (grey bands, studs, lantern), glass (lit yellow panes), leaf, flower (pink), water (blue / white foam), gold (vane)"""
    H, S, Vv = hsv(rgb); r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    C = {}
    C['water'] = fg & (((H > 180) & (H < 235) & (S > .25)) | ((S < .12) & (Vv > .9) & (b > r - 8)))
    C['leaf'] = fg & (H > 70) & (H < 170) & (S > .3)
    C['flower'] = fg & ((H > 300) | (H < 8)) & (S > .25) & (Vv > .55) & (r > g + 40) & (b > g + 10)
    C['glass'] = fg & (H > 38) & (H < 62) & (S > .45) & (Vv > .85)
    C['roof'] = fg & ((H < 28) | (H > 345)) & (S > .55) & (Vv > .45) & ~C['flower']
    C['stone'] = fg & (S < .32) & (Vv > .3) & (Vv < .78) & ~C['water']
    C['iron'] = fg & (S < .3) & (Vv <= .45)
    C['plaster'] = fg & (S < .3) & (Vv >= .78) & ~C['water']
    C['quoin'] = fg & (H >= 28) & (H < 50) & (S >= .3) & (S < .62) & (Vv > .8)
    C['wood'] = fg & (H >= 14) & (H < 42) & (S >= .5) & (Vv <= .85) & (Vv > .2) & ~C['roof']
    C['dark'] = fg & (Vv <= .2)
    return C
def bleed(rgb, m, erode=1):
    """everything outside mask m takes the colours of m spread outward (so a part only ever reads its own colours)"""
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-4); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg, bg = sheet(); C = classes(rgb, fg)
    vis = (rgb * .25).astype(np.uint8); vis[fg] = rgb[fg]; e = fg & ~ndi.binary_erosion(fg); vis[e] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/masks.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    pal = {'roof': (255, 60, 20), 'wood': (140, 80, 20), 'plaster': (255, 255, 255), 'quoin': (255, 230, 0), 'stone': (130, 110, 160), 'iron': (40, 40, 60),
           'glass': (255, 255, 120), 'leaf': (0, 200, 0), 'flower': (255, 0, 200), 'water': (0, 140, 255), 'dark': (0, 0, 0)}
    cl = np.zeros_like(rgb); cl[:] = (90, 90, 90); cl[~fg] = (200, 200, 200)
    for k, c in pal.items(): cl[C[k]] = c
    cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(cl, cv2.COLOR_RGB2BGR))
    for k, reg in REG.items():
        m = region(fg, reg); ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
