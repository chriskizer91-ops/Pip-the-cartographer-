# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the tripod's sizes (shapes.py) to the drawn outline.
# Starting values are measured on the drawing (dbg/grid.png): the head's cap is 109 px wide with a 20 px deep top face (pitch ~11 deg),
# the front feet stand 140 px left and right of the head's axis (u = 784), the back foot 35 px higher than the front feet.
#   stage 1: camera + stand sizes refined together by outline overlap (IoU) below the cap's top (the spyglass left out)
#   stage 2: the spyglass from the drawing: its axis line, the widths measured across it (profile below, px), the lens ellipse
#            (38 x 74 px -> the tube points about half toward the viewer) and the knob's centre; then a small refine of its tilt
#            toward the viewer, its height and length, scored above the cap
# Output: out/fit.json (camera + params + tube profile + IoU), dbg/fit.png (cyan = model outline, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
# drawn tube profile: (kind, t start, t end, half-width start, half-width end, sides) in px along the drawn axis from the eyepiece end
PROF_PX = [('B', 0, 26, 19, 21.5, 6), ('B', 24, 60, 16.5, 16.5, 6), ('B', 57, 66, 24, 24, 6), ('W', 64, 92, 22, 23, 8), ('B', 90, 115, 30.5, 30.5, 8),
           ('W', 92, 165, 27.5, 30, 8), ('B', 163, 186, 35, 36, 8), ('W', 165, 205, 40, 42, 8), ('B', 203, 252, 43, 51, 8)]
AX_A = np.array([645., 130.5]); AX_D = np.array([0.98161539, -0.19086966])     # the drawn axis: eyepiece end and direction (px)
LENS_R = 37.0; KNOB = (767., 133.)
def raster(parts, proj):
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    for v, f in parts:
        if len(f) == 0: continue
        u, vv, _ = proj(v); P = np.stack([u - X0, vv - Y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def camd(c): return dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4]))
def cam(c): return V.make_proj(camd(c))
def nm(loss, x0, sc, rounds=2, fev=900, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def place_glass(P, c, k):
    """direction from the drawn axis and the toward-viewer part k; pivot height and knob length from the knob's centre; the axis
    offset above the pivot so the axis projects onto the drawn line; lam0 = where the eyepiece end sits along the axis"""
    cd = camd(c); R, U, D = V.cam_vectors(cd['th'], cd['ph']); s = cd['s']
    d = np.sqrt(1 - k * k) * (AX_D[0] * R - AX_D[1] * U) + k * D; d /= np.linalg.norm(d); P['gx'], P['gy'], P['gz'] = map(float, d)
    q = dict(P); dd, cc, up, piv, _ = S.glass_axis(q)
    # knob front centre at (KNOB): piv = (0, yp, 0), front = piv + cc * kl
    # u: u0 + s * (kl * cc.R) = KNOB_u ; v: v0 - s * (yp U_y + kl cc.U) = KNOB_v
    kl = (KNOB[0] - cd['u0']) / (s * (cc @ R)); P['kl'] = float(np.clip(kl, .15, .25))      # far enough out that the knob stands in front of the tube, as drawn
    P['yp'] = float(((cd['v0'] - KNOB[1]) / s - P['kl'] * (cc @ U)) / U[1])
    # axis offset: q = piv + up * go must project onto the drawn axis line (perpendicular distance 0)
    pr = V.make_proj(cd); n = np.array([-AX_D[1], AX_D[0]])
    def off(go):
        u, v, _ = pr(np.array([[0, P['yp'], 0]]) + up * go); return float((np.array([u[0], v[0]]) - AX_A) @ n)
    a, b = off(0.0), off(.3); P['go'] = float(-a * .3 / (b - a))
    # lam0: the eyepiece end projects to AX_A
    qq = np.array([0, P['yp'], 0]) + up * P['go']; u, v, _ = pr(qq[None]); tq = float((np.array([u[0], v[0]]) - AX_A) @ AX_D)
    ip = np.sqrt(1 - k * k) * s       # px per metre along the axis (in-plane part)
    P['lam0'] = float(-tq / ip)
    prof = [(t0 / ip, t1 / ip, r0 / s, r1 / s, N, kd) for kd, t0, t1, r0, r1, N in PROF_PX]
    P['lr'] = LENS_R / s; P['ld'] = .015
    return prof
def overlay(parts, proj, ref, rgb):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); m = raster(parts, proj)
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
    yy, xx = np.mgrid[Y0:Y1, X0:X1]; low = yy >= 160; high = yy < 160
    P = dict(S.P0); P['lt'] = float(P['lt']); P.update(ct=.10, fo=.022, co=.024)
    c0 = [0.0, np.radians(10.6), 250., 784., 448.]
    k0 = .51; prof = place_glass(P, c0, k0)
    k1 = ['yh', 'rc', 'tc', 'rh', 'hh', 'rt', 'yt', 'r', 'rb', 'wl', 'ca', 'ct', 'cr', 'cf', 'cb', 'cl', 'co', 'fh', 'fo', 'wb']
    STAND = ['legs', 'braces', 'hub', 'brass', 'rivets']
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(k1, x[5:]))
        if not (.09 <= q['ct'] <= .13 and .015 <= q['fo'] <= .04 and .018 <= q['co'] <= .04 and q['cr'] >= .06): return 2
        if abs(c[0]) > np.radians(12) or not (np.radians(4) < c[1] < np.radians(25)) or min(x[5:]) <= .005 or q['cf'] > .85 or q['cb'] > .85 or q['rc'] < q['rh']: return 2
        p = S.parts(q, prof); m = raster([p[k] for k in STAND], cam(c))
        return 1 - iou(m & low, ref & low)
    x0 = np.r_[c0, [P[k] for k in k1]]; sc = np.r_[[.04, .03, 6, 3, 3], [max(abs(P[k]) * .1, .01) for k in k1]]
    x, r1 = nm(L1, x0, sc, rounds=3, fev=1500, name='stand')
    c = x[:5]; P.update(zip(k1, map(float, x[5:])))
    # ---- stage 2: the spyglass
    k2 = ['k', 'gsc']
    def build_glass(y):
        q = dict(P); pf = place_glass(q, c, float(y[0])); pf = [(a * y[1], b * y[1], r0, r1, N, kd) for a, b, r0, r1, N, kd in pf]
        q['lam0'] = q['lam0'] * y[1]; return q, pf
    def L2(y):
        if not (.5 <= y[0] <= .65 and .85 < y[1] < 1.15): return 2   # toward-viewer part held near the lens ellipse (.51) and the hood rim (.62)
        q, pf = build_glass(y); p = S.parts(q, pf); m = raster([p[k] for k in ('yoke', 'tubeW', 'tubeB', 'lens')], cam(c))
        return 1 - iou(m & high, ref & high)
    y, r2 = nm(L2, [.57, 1.0], [.08, .04], rounds=2, fev=200, name='glass')
    P, prof = build_glass(y)
    p = S.parts(P, prof); m = raster(list(p.values()), cam(c)); tot = iou(m, ref)
    out = dict(cam=camd(c), P={k: float(v) for k, v in P.items()}, prof=[list(map(float, a[:4])) + [int(a[4]), a[5]] for a in prof], iou=dict(stand=r1, glass=r2, all=tot))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/m %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU all %.3f stand %.3f glass %.3f' % (tot, r1, r2), 'k %.2f scale %.3f' % tuple(y))
    print({k: round(v, 3) for k, v in P.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(list(p.values()), cam(c), ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
