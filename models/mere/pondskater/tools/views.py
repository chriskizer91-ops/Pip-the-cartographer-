# Pondskater reference views (art/reference/epic/C5_pondskater.png, 1672 x 941): masks, colour classes, orthographic cameras.
# Model frame (metres): feet on y = 0 (the water surface), faces +z (beak), the skater's own left = +x, origin x = z = 0 between the feet.
# Each drawing = orthographic camera: yaw th (0 = front, pi/2 = camera on +x so the beak points left), pitch ph (looking down,
# pi/2 = straight down), s px per metre, picture position (u0, v0) of the model origin.
#   u = u0 + s * (p . R),  v = v0 - s * (p . U),  depth = p . D (larger = nearer the camera)
import numpy as np, cv2, os, sys, json
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg
W = '/home/claude/work/'; ME = W + 'models/mere/pondskater/'
SHEET = W + 'art/reference/epic/C5_pondskater.png'
F32 = np.float32
REG = {'front': (60, 30, 800, 420), 'q': (880, 60, 1620, 420), 'side': (130, 510, 790, 850), 'top': (960, 450, 1530, 900)}
ORDER = ['front', 'q', 'side', 'top']
def cam_vectors(th, ph):
    R = np.array([np.cos(th), 0, -np.sin(th)]); U = np.array([-np.sin(th) * np.sin(ph), np.cos(ph), -np.cos(th) * np.sin(ph)])
    D = np.array([np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]); return R, U, D
def make_proj(c):
    R, U, D = cam_vectors(c['th'], c['ph'])
    def proj(p):
        p = np.asarray(p, np.float64); return (c['u0'] + c['s'] * (p @ R)).astype(F32), (c['v0'] - c['s'] * (p @ U)).astype(F32), (p @ D).astype(F32)
    proj.D = D.astype(F32); proj.cam = c; return proj
def hsv(rgb):
    h = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2HSV_FULL).astype(np.float32); return h[..., 0] * 360 / 256, h[..., 1] / 255, h[..., 2] / 255
def region(m, reg):
    out = np.zeros_like(m); out[reg[1]:reg[3], reg[0]:reg[2]] = m[reg[1]:reg[3], reg[0]:reg[2]]; return out
_c = {}
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
# the cream belly's outline in each drawing (picture pixels), traced from 4x zooms
BELLY = {'front': [(352, 200), (358, 216), (380, 232), (410, 240), (435, 240), (465, 232), (490, 215), (496, 200)],
         'side': [(318, 638), (335, 662), (365, 680), (395, 690), (440, 680), (480, 668), (520, 655), (522, 638)],
         'q': [(1140, 205), (1150, 218), (1200, 228), (1240, 232), (1270, 224), (1300, 210), (1335, 188), (1335, 168), (1200, 178), (1150, 198)]}
def sheet():
    """rgb, fg (the four drawings, cast shadows removed), bg"""
    if 'r' in _c: return _c['r']
    rgb = seg.load(SHEET); bg = seg.fit_bg(rgb); f = rgb.astype(np.float32)
    dl = seg.lum(f) - seg.lum(bg); ds = seg.sat(f) - seg.sat(bg)
    fg = (np.abs(dl) > 16) | (np.abs(ds) > 12)
    cf = f / np.maximum(f.sum(-1, keepdims=True), 1); cb = bg / bg.sum(-1, keepdims=True)
    shadow = (dl < 0) & (dl > -120) & (np.abs(cf - cb).sum(-1) < .06)       # ground shadow: background darkened, same chroma
    fg &= ~shadow
    # the creature is green, teal, yellow, cream, dark brown: the cast shadows are dull brown (warm hue, low value)
    Hh, Ss, Vv = hsv(rgb); brownsh = (Hh < 45) & (Vv < .72) & (Ss > .25) & (Ss < .75) & (dl < -8)
    eyes = (Hh < 60) & (Ss > .75) & (Vv > .55)     # yellow eye
    pupil = (Vv < .35)
    fg &= ~(brownsh & ~pupil)
    # the cream belly is almost the background colour and its lower facets look like shadow: traced by hand from the drawings
    for pts in BELLY.values(): fg |= poly(fg.shape, pts)
    fg = ndi.binary_opening(fg, iterations=1); fg = ndi.binary_closing(fg, iterations=2)
    holes = ndi.binary_fill_holes(fg) & ~fg; lab, n = ndi.label(holes)
    if n:
        sz = ndi.sum(holes, lab, range(1, n + 1)); fg |= np.isin(lab, 1 + np.nonzero(sz < 600)[0])
    lab, n = ndi.label(fg); sz = ndi.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(sz > 600)[0])
    _c['r'] = (rgb, fg, bg); return _c['r']
def classes(rgb, fg):
    """teal = the green-teal shell, legs and pads; lime = the yellow-green stripes and pad rims; yellow = eyes; cream = belly;
    dark = pupils; white = eye glints"""
    H, S, Vv = hsv(rgb); out = {}
    out['yellow'] = fg & (H >= 35) & (H < 62) & (S > .6) & (Vv > .55)
    out['lime'] = fg & (H >= 62) & (H < 105) & (S > .45) & (Vv > .55)
    out['teal'] = fg & (H >= 105) & (H < 200) & (S > .3)
    out['cream'] = fg & (S <= .45) & (Vv > .55) & (H < 60)
    out['dark'] = fg & (Vv <= .35) & ((H < 60) | (H > 300) | (S < .3))
    out['teal'] |= fg & (Vv <= .35) & (H >= 105) & (H < 200)
    out['white'] = fg & (S < .15) & (Vv > .88)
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
    pal = {'teal': (0, 160, 160), 'lime': (180, 255, 0), 'yellow': (255, 220, 0), 'cream': (255, 255, 255), 'dark': (120, 0, 160), 'white': (255, 0, 0)}
    for k, c in pal.items(): vis[C[k]] = c
    e = fg & ~ndi.binary_erosion(fg)
    for k, r in REG.items():
        m = region(fg, r); ys, xs = np.nonzero(m); print(k, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'area', int(m.sum()))
        cv2.rectangle(vis, r[:2], r[2:], (0, 255, 0), 1)
    un = fg & ~sum(C.values()).astype(bool); vis[un] = (255, 0, 255); vis[e] = (255, 80, 80)
    print('unclassed fg px', int(un.sum()))
    cv2.imwrite(ME + 'dbg/classes.png', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
# ---- the drawn feet pads and eyes, measured once (used to paint the pads and eyes in their own local frame, so every pad and both
# eyes take the same clean drawn picture whatever the small camera differences between the drawings)
TOP_PADS = [(1031, 499), (1456, 499), (1031, 832), (1456, 832)]     # rough centres in the top-down drawing
def circle_fit(pts):
    x, y = pts[:, 0].astype(np.float64), pts[:, 1].astype(np.float64); A = np.stack([x, y, np.ones_like(x)], 1); b = x * x + y * y
    c = np.linalg.lstsq(A, b, rcond=None)[0]; cx, cy = c[0] / 2, c[1] / 2; return cx, cy, float(np.sqrt(c[2] + cx * cx + cy * cy))
def top_pads():
    """centre and radius of each drawn pad in the top-down drawing: a circle fitted to its outline, leaving out where the leg leaves it"""
    rgb, fg, _ = sheet(); e = fg & ~ndi.binary_erosion(fg); out = []
    body = np.array([1240., 663.])
    for cx, cy in TOP_PADS:
        ys, xs = np.nonzero(e[cy - 60:cy + 60, cx - 60:cx + 60]); P = np.stack([xs + cx - 60, ys + cy - 60], 1).astype(np.float64)
        d = np.linalg.norm(P - (cx, cy), axis=1); P = P[(d > 25) & (d < 52)]
        toward = (body - (cx, cy)) / np.linalg.norm(body - (cx, cy)); ang = ((P - (cx, cy)) / np.linalg.norm(P - (cx, cy), axis=1)[:, None]) @ toward
        P = P[ang < .55]                    # not the side the leg comes from
        for it in range(3):
            c = circle_fit(P); r = np.abs(np.linalg.norm(P - c[:2], axis=1) - c[2]); P = P[r < 3]
        out.append(circle_fit(P))
    return out
# eyes: (centre u, centre v, radius u, radius v) of the skater's left eye (+x) in each drawing; the right eye is the front and
# top-down drawings' other eye, and the mirrored side / three-quarter drawings
EYES = {'front': (473.5, 170.5, 40.5, 40.5), 'side': (255.5, 624.5, 34., 35.5), 'q': (1142.5, 174., 36.5, 37.),
        'top': (1086.5, 696.5, 34.5, 34.5)}
EYES_R = {'front': (367.5, 170.5, 40.5, 40.5), 'top': (1086.5, 628.5, 34.5, 34.5)}
# the side drawing's front pad (cleanest pad side band): centre column, ground row, half width in px
SIDE_PAD = (207., 822., 49.)
