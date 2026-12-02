# Fit the drawing's camera (orthographic three-quarter view, see views.py; the camera stands on the -x side, so yaw is negative) and
# the well's main sizes (shapes.py) to the drawn outline (green screen) and to the drawn stone wall (pale, low-saturation pixels).
# One Nelder-Mead stage over camera + sizes, scored by 0.7 outline IoU + 0.3 stone IoU. The bushes are placed from picture points
# (their foot on the ground plane) before every score.
# Output: out/fit.json (camera + sizes + IoU), dbg/fit.png (cyan = model outline, red = drawing, green = model stone outline)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; X0, Y0, X1, Y1 = V.REG
ORDER = [n for n in S.STATIC if n != 'pit'] + S.ROLLER + S.ROPE + S.BUCKET
STONE = [ORDER.index('wall')]
BUSH = [(422, 357, .47, .39), (645, 347, .40, .29)]     # picture foot (u, v), height, spread (fit units)
def cam_xz(cam, u, v, y):
    th, ph = cam['th'], cam['ph']; c, sn, sp, cp = np.cos(th), np.sin(th), np.sin(ph), np.cos(ph); s, u0, v0 = cam['s'], cam['u0'], cam['v0']
    A = np.array([[c, -sn], [sn * sp, c * sp]]); b = np.array([(u - u0) / s, (v - v0) / s + y * cp]); x, z = np.linalg.solve(A, b); return x, z
def place_bushes(cam, P):
    for k, (u, v, h, sp) in enumerate(BUSH):
        x, z = cam_xz(cam, u, v, 0.0); P['g%d' % k] = (float(x), float(z), h, sp)
def zid(parts, proj, order=ORDER):
    H, W = Y1 - Y0, X1 - X0; ids = np.full((H, W), -1, np.int16); tris = []
    for i, n in enumerate(order):
        v, f = parts[n]; u, vv, d = proj(v); P = np.stack([u - X0, vv - Y0], 1)
        nf = np.cross(np.c_[P[f[:, 1]] - P[f[:, 0]], np.zeros(len(f))], np.c_[P[f[:, 2]] - P[f[:, 0]], np.zeros(len(f))])[:, 2]
        keep = nf < 0
        for t, dd in zip(f[keep], d[f[keep]].mean(1)): tris.append((dd, i, np.round(P[t] * 4).astype(np.int32)))
    tris.sort(key=lambda a: a[0])
    for dd, i, pts in tris: cv2.fillConvexPoly(ids, pts, int(i), lineType=cv2.LINE_8, shift=2)
    return ids
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
CAMK = ['th', 'ph', 's', 'u0', 'v0']
KEYS = CAMK + ['h', 'ri', 'px', 'pz', 'pw', 'yr', 'ye', 'zd', 'xr', 'yt', 'ya', 'rd', 'dl', 'btop', 'br0']
BOUNDS = dict(th=(np.radians(-30), np.radians(-6)), ph=(np.radians(8), np.radians(22)), s=(95, 130), u0=(510, 545), v0=(330, 365),
              h=(.75, 1.0), ri=(.45, .65), px=(.6, .9), pz=(-.25, .25), pw=(.22, .38), yr=(2.6, 3.0), ye=(2.0, 2.55), zd=(.8, 1.4), xr=(.9, 1.3),
              yt=(1.85, 2.25), ya=(1.55, 1.85), rd=(.16, .26), dl=(.3, .5), btop=(1.1, 1.35), br0=(.24, .34))
def unpack(x):
    q = dict(S.P0); q.update(zip(KEYS, x)); cam = {k: float(q[k]) for k in CAMK}; return q, cam
def overlay(ids, ref, rgb):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); m = ids >= 0
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255); img[er(np.isin(ids, STONE))] = (0, 255, 120)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; H, Sa, Vv = V.hsv(rgb)
    stone_ref = ref & ((Sa < .6) & (Vv > .4) & (H < 50))[Y0:Y1, X0:X1]
    def score(x):
        q, cam = unpack(x); place_bushes(cam, q); p, _ = S.parts(q); ids = zid(p, V.make_proj(cam))
        return iou(ids >= 0, ref), iou(np.isin(ids, STONE), stone_ref), ids, q, cam
    def L(x):
        q = dict(zip(KEYS, x))
        if not all(BOUNDS[k][0] <= q[k] <= BOUNDS[k][1] for k in KEYS): return 2
        a, b, *_ = score(x); return 1 - (a * .7 + b * .3)
    x0 = np.array([np.radians(-15), np.radians(12), 113, 527, 347] + [S.P0[k] for k in KEYS[5:]], np.float64)
    sc = np.array([.06, .05, 4, 4, 4] + [.05] * (len(KEYS) - 5))
    if len(sys.argv) > 1 and sys.argv[1] == 'init': fev = 0
    else: fev = 1400
    for it in range(2 if fev else 0):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print('round', it, 'score %.4f' % (1 - r.fun), flush=True)
    a, b, ids, q, cam = score(x0)
    out = dict(cam=cam, P={k: (list(v) if isinstance(v, tuple) else float(v)) for k, v in q.items() if k not in CAMK}, iou=dict(outline=a, stone=b))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f' % (np.degrees(cam['th']), np.degrees(cam['ph'])), 'IoU outline %.3f stone %.3f' % (a, b), {k: round(float(q[k]), 3) for k in KEYS[2:]})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
