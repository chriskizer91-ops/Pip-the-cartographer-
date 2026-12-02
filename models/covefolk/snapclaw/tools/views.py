# Snapclaw reference views (art/reference/epic/C2_snapclaw.png): masks, colour classes, orthographic cameras.
# Model frame: base y = 0, faces +z, the crab's own left = +x. Each drawing = orthographic camera, yaw th (0 = front, pi/2 = camera
# on +x so the head points left, pi = back), pitch ph (looking down), s px per metre, picture position (u0, v0) of the model origin.
#   u = u0 + s * (p . R),  v = v0 - s * (p . U),  depth = p . D (larger = nearer the camera)
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/covefolk/snapclaw/'
SHEET = W + 'art/reference/epic/C2_snapclaw.png'
K2 = W + 'art/reference/epic/K2_cove_structures_kit.png'
F32 = np.float32
# picture regions of the six drawings (x0, y0, x1, y1)
REG = {'front': (30, 40, 470, 400), 'q1': (470, 40, 900, 400), 'side': (900, 40, 1280, 400),
       'q3': (1280, 40, 1720, 400), 'back': (1720, 40, 2172, 400), 'tuck': (840, 420, 1330, 700)}
GROUND = 381; TUCK_G = 664   # picture rows of the ground (top row: foot tips; tucked block: its bottom edge)
ORDER = ['front', 'q1', 'side', 'q3', 'back']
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
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
_c = {}
def sheet():
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 14) | (np.abs(ds) > 10)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
    shadow = (dl < 0) & (dl > -110) & (np.abs(cf - cb).sum(-1) < .05)       # ground shadow: background darkened, same chroma
    fg &= ~shadow
    # the soft cast shadow under the feet is a dull brown (low saturation): near the ground only keep saturated or bright pixels
    Hh, Ss, Vv = hsv(rgb); dull = (Ss < .66) & (Vv < .75)
    yy = np.arange(fg.shape[0])[:, None]; low = ((yy >= 366) & (yy < 420)) | (yy >= 645)
    fg &= ~(dull & low); fg[GROUND + 2:420] = False; fg[TUCK_G + 2:] = False
    fg = ndi.binary_opening(fg, iterations=1); fg = ndi.binary_closing(fg, iterations=2)
    holes = ndi.binary_fill_holes(fg) & ~fg; lab, n = ndi.label(holes)
    if n:
        sz = ndi.sum(holes, lab, range(1, n + 1)); fg |= np.isin(lab, 1 + np.nonzero(sz < 120)[0])
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 800)[0])
    _c['r'] = (rgb, fg, bg); return _c['r']
def classes(rgb, fg):
    """shell = sandstone yellow-orange; red = crab shell (legs, claws, body); cream = belly, claw tips, eye whites; dark = pupils, seams"""
    H, S, Vv = hsv(rgb); out = {}
    out['shell'] = fg & (((H >= 24.5) & (Vv > .55)) | ((H >= 23.2) & (Vv > .44) & (S > .8))) & (H < 52)
    out['red'] = fg & (H < 24.5) & (S > .45)
    out['cream'] = fg & (S <= .45) & (Vv > .62) & (H < 50)
    out['dark'] = fg & (Vv <= .62) & ~out['red']
    return out
def bleed(rgb, m, erode=1):
    mm = ndi.binary_erosion(m, iterations=erode).astype(np.float32) if erode else m.astype(np.float32); f = rgb.astype(np.float32) * mm[..., None]
    out = f.copy(); w = mm.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(mm, (0, 0), s)
        fill = (w < .5) & (gw > 1e-6); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    if (w < .5).any() and (w >= .5).any():
        _, (iy, ix) = ndi.distance_transform_edt(w < .5, return_indices=True); out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    rgb, fg, bg = sheet(); C = classes(rgb, fg)
    vis = (rgb * .3).astype(np.uint8)
    pal = {'shell': (255, 220, 0), 'red': (220, 40, 20), 'cream': (255, 255, 255), 'dark': (60, 0, 120)}
    for k, c in pal.items(): vis[C[k]] = c
    for k, r in REG.items():
        m = region(fg, r); ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
        cv2.rectangle(vis, r[:2], r[2:], (0, 255, 0), 1)
    cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
