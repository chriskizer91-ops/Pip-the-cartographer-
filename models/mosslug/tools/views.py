# Mosslug reference views (sheet a = refs/batch4/mosslug_turnaround.png): masks, part outlines, pixel<->model mappings.
# Model units: foot sole y=0, shell top (flowers) 2.4, faces +z, creature's left = +x. Side view = camera on +x (head to the left).
import numpy as np, cv2, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import seg, classes as CL
W = '/home/claude/work/'; D = W + 'models/mosslug/'
SHEET = {'a': W + 'refs/batch4/mosslug_turnaround.png', 'b': W + 'refs/batch5/mosslug_turnaround_b.png'}
GY = 569.0          # ground line (soles)
S = 175.0           # px per unit: top flower v=149 .. soles v=569 = 420 px = 2.4 units
FCX = 212.5         # front view x=0 column
SCZ = 1085.0        # side view z=0 column (z = (SCZ - u) / S, head at small u)
VIEW_X = [(28, 398), (428, 839), (859, 1313), (1347, 1743), (1779, 2148)]
_c = {}
def sheet(n='a'):
    if n in _c: return _c[n]
    rgb = seg.load(SHEET[n]); fg, bg = seg.mask(rgb)
    fg[int(GY) + 2:] = False
    lab, comps = seg.components(fg, 20000); fg = np.isin(lab, [c[4] for c in comps])
    _c[n] = (rgb, fg, bg); return _c[n]
def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
def mirror_x(pts): return [(2 * FCX - x, y) for x, y in pts]
# ---- part outlines read off the gridded crops (sheet a pixels) ----
# front: body (head + belly + foot skirt); the shell shows round it, the eyestalks above it
_BF = [(212.5, 322), (180, 330), (155, 345), (147, 365), (145, 390), (130, 435), (105, 480), (80, 510), (60, 530), (45, 550), (36, 575)]
BODY_F = _BF + mirror_x(_BF[::-1])
# front eyestalks (screen-left = creature's right, -x): faceted head ball + stalk running down-inward into the head top
EYE_F = [(150, 216), (181, 216), (198, 236), (199, 262), (192, 282), (180, 293), (155, 293), (138, 284), (127, 263), (126, 238), (136, 222)]
STALK_F = [(158, 286), (181, 286), (188, 310), (203, 345), (180, 345), (167, 312)]
# side: eye head, stalk, and the body (neck/head in front of the shell, the foot below it; its back runs on hidden under the shell)
EYE_S = [(900, 213), (931, 213), (950, 228), (957, 248), (950, 272), (935, 286), (905, 291), (888, 281), (878, 262), (877, 240), (885, 224)]
STALK_S = [(899, 284), (927, 284), (929, 345), (901, 345)]
BODY_S = [(850, 360), (868, 350), (880, 338), (900, 331), (930, 331), (950, 334), (962, 340), (985, 378), (1010, 418), (1047, 443), (1090, 460), (1173, 468), (1233, 483), (1262, 505), (1295, 552), (1300, 580), (850, 580)]
# side: the spiral groove on the shell, traced as a log spiral round the coil centre (side-view pixels)
SPIRAL_C = (1125.0, 416.0)
def spiral_pts(n=400):
    """groove centre line, outermost end at the shell's front-bottom lip; r grows x2.7 per turn"""
    b = np.log(2.7) / (2 * np.pi); phi = np.linspace(0, 1.95 * 2 * np.pi, n)
    r = 104 * np.exp(-b * phi); th = np.radians(215) - phi          # image angle (y up), winding clockwise inwards
    return np.stack([SPIRAL_C[0] + r * np.cos(th), SPIRAL_C[1] - r * np.sin(th)], 1)
def masks():
    rgb, fg, bg = sheet('a'); sh = fg.shape; uu = np.arange(sh[1])[None, :]
    F = fg & (uu < 410); Sd = fg & (uu > 850) & (uu < 1320)
    eye_f = F & poly(sh, EYE_F); stalk_f = F & poly(sh, STALK_F)
    eyeL_f = F & poly(sh, mirror_x(EYE_F)); stalkL_f = F & poly(sh, mirror_x(STALK_F))
    body_f = F & poly(sh, BODY_F)
    shell_f = F & ~ndi.binary_dilation(body_f | eye_f | eyeL_f | stalk_f | stalkL_f, iterations=1)
    eye_s = Sd & poly(sh, EYE_S); stalk_s = Sd & poly(sh, STALK_S); body_s = Sd & poly(sh, BODY_S)
    shell_s = Sd & ~ndi.binary_dilation(body_s | eye_s | stalk_s, iterations=1) & (uu > 960)
    return dict(rgb=rgb, fg=fg, eyeR_f=eye_f | stalk_f, eyeL_f=eyeL_f | stalkL_f, eye_s=eye_s | stalk_s, body_f=body_f, body_s=body_s, shell_f=shell_f, shell_s=shell_s,
                head_f=eye_f, head_s=eye_s)
def bleed(rgb, fg, erode=2):
    m = ndi.binary_erosion(fg, iterations=erode).astype(np.float32); f = rgb.astype(np.float32) * m[..., None]
    out = f.copy(); w = m.copy()
    for s in (1.5, 3, 6, 12, 24, 48):
        gf = cv2.GaussianBlur(f, (0, 0), s); gw = cv2.GaussianBlur(m, (0, 0), s)
        fill = (w < .5) & (gw > 1e-3); out[fill] = gf[fill] / gw[fill][:, None]; w[fill] = 1
    return np.clip(out, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    M = masks(); dbg = M['rgb'].copy()
    for k, col in [('shell_f', (255, 0, 0)), ('shell_s', (255, 0, 0)), ('body_f', (0, 255, 0)), ('body_s', (0, 255, 0)), ('eyeR_f', (255, 0, 255)), ('eyeL_f', (0, 0, 255)), ('eye_s', (255, 0, 255))]:
        mk = M[k]; e = mk & ~ndi.binary_erosion(mk, iterations=2); dbg[e] = col
    sp = spiral_pts(); cv2.polylines(dbg, [sp.round().astype(np.int32)], False, (255, 255, 0), 2)
    cv2.imwrite(D + 'out/parts.png', cv2.cvtColor(dbg[130:590, 0:1330], cv2.COLOR_RGB2BGR))
    fg = M['fg']; rows = np.nonzero(fg.any(1))[0]; print('fg rows', rows.min(), rows.max())
    for x0, x1 in VIEW_X:
        r = np.nonzero(fg[:, x0:x1].any(1))[0]; c = np.nonzero(fg[:, x0:x1].any(0))[0]; print('view', x0, 'rows', r.min(), r.max(), 'cols', x0 + c.min(), x0 + c.max())
