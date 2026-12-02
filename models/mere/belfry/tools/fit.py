# Fit each drawing's camera (orthographic: yaw, pitch, px per metre, picture position) to the drawn outline with the measured game
# shapes. The whole drawings: yaw near 0 (front) / 90 degrees (side), all five numbers fitted. The sunk drawings: both cameras and the
# tower's lean (sideways toward +x, backward toward -z, about the base centre) are fitted together, only above the drawn water.
# Output: out/cams.json, out/lean.json, dbg/fit_<view>.png (cyan = model outline, red = drawn outline)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, model
ME = V.ME
def raster(parts, proj, reg, cut=None):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for n, k, pc, v, f, *_ in parts:
        u, vv, _ = proj(v); Pp = np.stack([u - x0, vv - y0], 1); pts = np.round(Pp[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    m = m.astype(bool)
    if cut is not None: m[cut - y0:] = False
    return m
KCOL = {'stone': (215, 175, 140), 'ruin': (200, 160, 130), 'wood': (150, 80, 40), 'iron': (60, 60, 70), 'gold': (230, 180, 40), 'bronze': (190, 130, 40), 'glass': (255, 220, 80),
        'darkglass': (40, 60, 100), 'slate': (90, 90, 130), 'leaf': (90, 170, 50), 'flower': (240, 110, 150), 'rock': (160, 150, 150), 'grass': (150, 200, 40)}
def shade(parts, proj, reg, bgimg):
    x0, y0, x1, y1 = reg; img = bgimg[y0:y1, x0:x1].copy(); L = np.array([.4, .8, .45]); L /= np.linalg.norm(L); tris = []
    for n, k, pc, v, f, *_ in parts:
        col = np.array(KCOL.get(k, (200, 0, 200)), np.float64); u, vv, d = proj(v)
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        for t, ok, nn in zip(f, (nr @ proj.D) > 0, nr):
            if ok or pc.endswith('plant'): tris.append((d[t].mean(), np.stack([u[t] - x0, vv[t] - y0], 1), .45 + .55 * abs(nn @ L), col))
    tris.sort(key=lambda x: x[0])
    for _, Pp, l, col in tris: cv2.fillPoly(img, [np.round(Pp * 4).astype(np.int32)], tuple(int(x) for x in col * l), lineType=cv2.LINE_AA, shift=2)
    return img
def overlay(parts, proj, k, fg, rgb, path):
    reg = V.REG[k]; img = shade(parts, proj, reg, rgb); x0, y0, x1, y1 = reg; m = raster(parts, proj, reg, V.WATER.get(k)); r = fg[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    a = rgb[y0:y1, x0:x1].copy(); img[er(r)] = (255, 0, 0); a[er(m)] = (0, 255, 255)
    mix = (img.astype(np.float32) * .5 + rgb[y0:y1, x0:x1] * .5).astype(np.uint8)
    cv2.imwrite(path, cv2.cvtColor(np.hstack([img, mix, a]), cv2.COLOR_RGB2BGR))
def cam(x): return V.make_proj(dict(th=float(x[0]), ph=float(x[1]), s=float(x[2]), u0=float(x[3]), v0=float(x[4])))
INIT = {'wf': [0.0, .15, 54.6, 367, 1171], 'ws': [np.pi / 2, .15, 54.6, 888, 1171], 'sf': [0.0, .03, 51, 360, 500], 'ss': [np.pi / 2, .03, 51, 860, 500]}
def iou_of(parts, k, c):
    rgb, fg, bg = V.sheet(); reg = V.REG[k]; ref = fg[reg[1]:reg[3], reg[0]:reg[2]]; m = raster(parts, cam(c), reg, V.WATER.get(k))
    return (m & ref).sum() / max(1, (m | ref).sum())
def nm(loss, x, sc, rounds=3, fev=300):
    x = np.array(x, np.float64); sc = np.array(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x] + [x + np.eye(len(x))[i] * sc[i] for i in range(len(x))])
        r = minimize(loss, x, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-4, fatol=1e-5)); x = r.x; sc = sc * .5
    return x, r.fun
# landmarks (tower frame, upright) and where the sunk drawings show them: door leaf top, window centre, the hibiscus
_fl = S.json.load(open(os.path.join(S.HERE, 'vines.json')))['flowers'][0][0]
LMK = {'sf': [((0, S.D['door'][2], S.D['plinth'][1]), (367, 339)), ((0, S.D['win'][0], S.hd_at(S.D['win'][0])[1]), (390, 247)), (_fl, (477, 307))],
       'ss': [(_fl, (863, 300))]}
def tilt(base, az, ax, tw):
    """sunk parts from the upright ones: turn and lean the tower, lift its lowest corner to y = 0 (rocks stay)"""
    M = S.lean_matrix(az, ax, tw); out = []; low = 1e9
    for n, k, pc, v, f, sw in base:
        if n == 's_rocks': continue
        vv = v.astype(np.float64) @ M.T; low = min(low, vv[:, 1].min()); out.append([n, k, pc, vv, f, sw])
    for o in out: o[3] = (o[3] + np.array((0, -low, 0))).astype(np.float32)
    return [tuple(o) for o in out] + [p for p in base if p[0] == 's_rocks']
if __name__ == '__main__':
    rgb, fg, bg = V.sheet()
    cams = json.load(open(ME + 'out/cams.json')) if os.path.exists(ME + 'out/cams.json') and '--fresh' not in sys.argv else {}
    which = [a for a in sys.argv[1:] if not a.startswith('--')] or ['whole', 'sunk']
    if 'whole' in which:
        parts = model.all_parts('whole')
        for k in ('wf', 'ws'):
            x0 = [cams[k][q] for q in ('th', 'ph', 's', 'u0', 'v0')] if k in cams else INIT[k]
            x, f = nm(lambda x: 1 - iou_of(parts, k, x), x0, [.03, .03, 1.5, 4, 4])
            cams[k] = dict(th=x[0], ph=x[1], s=x[2], u0=x[3], v0=x[4], iou=1 - f)
            print(k, 'yaw %.1f pitch %.1f px/m %.2f u0 %.1f v0 %.1f  IoU %.4f' % (np.degrees(x[0]), np.degrees(x[1]), x[2], x[3], x[4], 1 - f), flush=True)
            overlay(parts, cam(x), k, fg, rgb, ME + 'dbg/fit_%s.png' % k)
    if 'sunk' in which:
        S.LEAN = dict(az=0.0, ax=0.0, tw=0.0); base = model.all_parts('sunk'); S.LEAN = None
        # parameters: lean az, ax, twist tw, waterline W (model y), shared pitch and scale, picture positions of both drawings
        L0 = S.lean_cfg(); xs = [L0['az'], L0['ax'], L0.get('tw', 0.0), L0.get('W', 1.0)]
        cf = cams.get('sf', dict(ph=.1, s=48, u0=350, v0=510)); cs = cams.get('ss', dict(u0=860, v0=480))
        xs += [cf['ph'], cf['s'], cf['u0'], cf['v0'], cs['u0'], cs['v0']]
        def cams_of(x): return [np.array([0.0, x[4], x[5], x[6], x[7]]), np.array([np.pi / 2, x[4], x[5], x[8], x[9]])]
        def lifted(x):
            M = S.lean_matrix(x[0], x[1], x[2]); return M, -min(float((b[3].astype(np.float64) @ M.T)[:, 1].min()) for b in base if b[0] != 's_rocks')
        def lm_err(x):
            M, lift = lifted(x); e = []; cc = cams_of(x)
            for i, k in enumerate(('sf', 'ss')):
                pr = cam(cc[i])
                for p3, uv in LMK[k]:
                    q = np.array(p3) @ M.T + np.array((0, lift, 0)); u, v, _ = pr(q[None]); e.append((u[0] - uv[0]) ** 2 + (v[0] - uv[1]) ** 2)
                # the waterline: where the face toward this drawing's camera meets y = W, the drawing shows the water's top row
                face = np.array((0, 0, S.D['plinth'][1])) if k == 'sf' else np.array((S.D['plinth'][0], 0, 0))
                ax_ = np.array((0, 1., 0)) @ M.T; p0 = face @ M.T + np.array((0, lift, 0)); t = (x[3] - p0[1]) / ax_[1]; q = p0 + t * ax_
                u, v, _ = pr(q[None]); e.append(4 * (v[0] - V.WATER[k]) ** 2)
            return np.array(e)
        def loss(x):
            P = tilt(base, x[0], x[1], x[2]); a, b = cams_of(x)
            return 2 - iou_of(P, 'sf', a) - iou_of(P, 'ss', b) + .1 * lm_err(x).mean() / 25 ** 2
        x, f = nm(loss, xs, [.03, .03, .05, .2, .03, 1.5, 4, 4, 4, 4], rounds=4, fev=1200)
        json.dump(dict(az=float(x[0]), ax=float(x[1]), tw=float(x[2]), W=float(x[3])), open(ME + 'out/lean.json', 'w'))
        P = tilt(base, x[0], x[1], x[2])
        for i, k in enumerate(('sf', 'ss')):
            c = cams_of(x)[i]; io = iou_of(P, k, c); cams[k] = dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4], iou=io)
            print(k, 'yaw %.1f pitch %.1f px/m %.2f u0 %.1f v0 %.1f  IoU %.4f' % (np.degrees(c[0]), np.degrees(c[1]), c[2], c[3], c[4], io), flush=True)
            overlay(P, cam(c), k, fg, rgb, ME + 'dbg/fit_%s.png' % k)
        print('twist %.1f deg, waterline y %.2f m, lift %.2f' % (np.degrees(x[2]), x[3], lifted(x)[1]), 'landmark misses (px)', np.sqrt(lm_err(x)).round(1))
        print('lean: sideways (toward +x) %.1f deg, backward (toward -z) %.1f deg' % (np.degrees(x[0]), np.degrees(x[1])))
    json.dump(cams, open(ME + 'out/cams.json', 'w'), indent=1)
