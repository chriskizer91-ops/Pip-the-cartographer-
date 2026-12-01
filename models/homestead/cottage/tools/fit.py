# Fit each drawing's camera (orthographic: yaw, pitch, px per metre, picture position) to the drawn outline, with the measured game
# shapes (shapes.py). The front / side / back drawings are drawn almost straight on: their yaw is held at 0 / 90 / 180 degrees; the
# three-quarter drawing's yaw and pitch are fitted. Output: out/cams.json, dbg/fit_<view>.png (cyan = model outline, red = drawn outline)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
ME = V.ME
import model
def centred(): return model.all_parts()
def raster(parts, proj, reg, skip=('water',)):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for n, k, pc, v, f, *_ in parts:
        if pc in skip: continue
        u, vv, _ = proj(v); Pp = np.stack([u - x0, vv - y0], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
KCOL = {'thatch': (230, 170, 50), 'brick': (200, 80, 50), 'teal': (40, 140, 140), 'paper': (240, 225, 190), 'rope': (210, 180, 120), 'interior': (120, 80, 50), 'map': (220, 210, 150), 'leaf': (60, 170, 60), 'flower': (250, 120, 140), 'plaster': (250, 235, 205), 'stone': (150, 130, 140), 'roof': (220, 80, 40), 'wood': (170, 100, 40), 'glass': (255, 240, 90), 'iron': (70, 70, 80),
        'plant': (60, 170, 60), 'water': (60, 150, 255), 'dark': (30, 20, 20), 'chimney': (220, 190, 160), 'wheelrim': (130, 90, 60), 'paddle': (170, 100, 40), 'gold': (230, 180, 40)}
def shade(parts, proj, reg, bgimg):
    x0, y0, x1, y1 = reg; img = bgimg[y0:y1, x0:x1].copy(); L = np.array([.4, .8, .45]); L /= np.linalg.norm(L); tris = []
    for n, k, pc, v, f, *_ in parts:
        col = np.array(KCOL.get(k, (200, 0, 200)), np.float64); u, vv, d = proj(v)
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        for t, ok, nn in zip(f, (nr @ proj.D) > 0, nr):
            if ok: tris.append((d[t].mean(), np.stack([u[t] - x0, vv[t] - y0], 1), .45 + .55 * max(0, nn @ L), col))
    tris.sort(key=lambda x: x[0])
    for _, Pp, l, col in tris: cv2.fillPoly(img, [np.round(Pp * 4).astype(np.int32)], tuple(int(x) for x in col * l), lineType=cv2.LINE_AA, shift=2)
    return img
def overlay(parts, proj, reg, fg, rgb, path):
    img = shade(parts, proj, reg, rgb); x0, y0, x1, y1 = reg; m = raster(parts, proj, reg); r = fg[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    a = rgb[y0:y1, x0:x1].copy(); img[er(r)] = (255, 0, 0); a[er(m)] = (0, 255, 255)
    mix = (img.astype(np.float32) * .5 + rgb[y0:y1, x0:x1] * .5).astype(np.uint8)
    cv2.imwrite(path, cv2.cvtColor(np.hstack([img, mix, a]), cv2.COLOR_RGB2BGR))
def cam(x): return V.make_proj(dict(th=float(x[0]), ph=float(x[1]), s=float(x[2]), u0=float(x[3]), v0=float(x[4])))
INIT = {'front': [0.0, .244, 57, 410, 390], 'side': [np.pi / 2, .244, 57, 1197, 390], 'back': [np.pi, .244, 57, 440, 905], 'q': [.5, .5, 57, 1150, 900]}
WIN = None     # stage 1 (--body): only the roof band (house top) is compared, the clutter around the base is left out
FIX = {'front': (0, 2), 'side': (0, 2), 'back': (0, 2), 'q': (1,)}     # the three-quarter drawing's pitch is held at 24 degrees
if '--body' in sys.argv: FIX = {'front': (0, 2), 'side': (0, 2), 'back': (0, 2), 'q': (2,)}
def fit_view(parts, k, x0=None, rounds=3):
    rgb, fg, bg = V.sheet(); reg = V.REG[k]; ref = fg[reg[1]:reg[3], reg[0]:reg[2]]
    win = np.ones_like(ref)
    if WIN: win[:] = False; wy0, wy1, wx0, wx1 = WIN[k]; win[wy0 - reg[1]:wy1 - reg[1], wx0 - reg[0]:wx1 - reg[0]] = True
    ref = ref & win
    xc = np.array(x0 if x0 is not None else INIT[k], np.float64); free = [i for i in range(5) if i not in FIX[k]]
    def loss(x):
        c = xc.copy(); c[free] = x; m = raster(parts, cam(c), reg) & win; return 1 - (m & ref).sum() / max(1, (m | ref).sum())
    x = xc[free]; sc = np.array([.04, .04, 1.5, 4, 4])[free]
    for it in range(rounds):
        init = np.vstack([x] + [x + np.eye(len(x))[i] * sc[i] for i in range(len(x))])
        r = minimize(loss, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=300, xatol=1e-4, fatol=1e-5)); x = r.x; sc = sc * .5
    c = xc.copy(); c[free] = x; return c, 1 - r.fun
if __name__ == '__main__':
    parts, off = centred(); rgb, fg, bg = V.sheet()
    if '--body' in sys.argv:
        parts = model.all_parts(False)[0]
        WIN = {'front': (0, 470, 215, 615), 'side': (0, 470, 990, 1395), 'back': (470, 960, 235, 645), 'q': (462, 1024, 940, 1345)}
    cams = json.load(open(ME + 'out/cams.json')) if os.path.exists(ME + 'out/cams.json') and '--fresh' not in sys.argv else {}
    which = [a for a in sys.argv[1:] if not a.startswith('--')] or V.ORDER
    if '--nominal' in sys.argv:      # straight-on cameras at the measured scale (46 px/m): shows where the measured shapes sit on the drawings
        NOM = {'front': [0, 0, 46, 374, 474], 'side': [np.pi / 2, 0, 46, 1151, 474], 'back': [np.pi, 0, 46, 400, 975]}
        for k, (th, ph, s, u0, v0) in NOM.items():
            R, U, D = V.cam_vectors(th, ph); c = [th, ph, s, u0 + s * float(off @ R), v0 - s * float(off @ U)]
            reg = V.REG[k]; m = raster(parts, cam(c), reg); r = fg[reg[1]:reg[3], reg[0]:reg[2]]
            print(k, 'nominal IoU %.4f' % ((m & r).sum() / (m | r).sum())); overlay(parts, cam(c), reg, fg, rgb, ME + 'dbg/nom_%s.png' % k)
        sys.exit()
    for k in which:
        x0 = None
        if k in cams: c = cams[k]; x0 = [c['th'], c['ph'], c['s'], c['u0'], c['v0']]
        elif k in INIT:   # move the initial picture position by the centring offset
            th, ph, s, u0, v0 = INIT[k]; R, U, D = V.cam_vectors(th, ph); x0 = [th, ph, s, u0 + s * (off @ R) * -1 * -1, v0 - s * (off @ U)]
            x0[3] = u0 + s * float(off @ R); x0[4] = v0 - s * float(off @ U)
        c, iou = fit_view(parts, k, x0)
        cams[k] = dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4], iou=iou)
        print(k, 'yaw %.1f pitch %.1f px/m %.2f u0 %.1f v0 %.1f  IoU %.4f' % (np.degrees(c[0]), np.degrees(c[1]), c[2], c[3], c[4], iou), flush=True)
        overlay(parts, cam(c), V.REG[k], fg, rgb, ME + 'dbg/fit_%s.png' % k)
    cams['off'] = off.tolist(); json.dump(cams, open(ME + 'out/cams.json', 'w'), indent=1)
