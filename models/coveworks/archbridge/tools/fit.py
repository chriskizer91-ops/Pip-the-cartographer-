# Fit the drawing's camera (orthographic: yaw, pitch, picture position; the scale is held so the bridge comes out about 8 m long)
# together with the shape measurements (shapes.Q0) to the drawn outline. The grass tufts are left out of the score (they are placed
# afterwards). The posts follow the camera (each drawn post top is carried back through it). Output: out/cams.json, out/params.json,
# dbg/fit.png (cyan = model outline, red = drawn outline, left: shaded model over the drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, grass as GR, geo as G
ME = V.ME
def raster(parts, proj, reg, skip=('grass',)):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for n, k, pc, v, f in parts:
        if pc in skip: continue
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
KCOL = {'stone': (170, 150, 160), 'wood': (200, 120, 50), 'grass': (90, 200, 60), 'deck': (220, 190, 150)}
def shade(parts, proj, reg, bgimg):
    x0, y0, x1, y1 = reg; img = bgimg[y0:y1, x0:x1].copy(); L = np.array([.5, .8, .3]); L /= np.linalg.norm(L); tris = []
    for n, k, pc, v, f in parts:
        col = np.array(KCOL.get(k, (200, 0, 200)), np.float64); u, vv, d = proj(v)
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        for t, ok, nn in zip(f, (nr @ proj.D) > 0, nr):
            if ok: tris.append((d[t].mean(), np.stack([u[t] - x0, vv[t] - y0], 1), .4 + .6 * max(0, nn @ L), col))
    tris.sort(key=lambda x: x[0])
    for _, P, l, col in tris: cv2.fillPoly(img, [np.round(P * 4).astype(np.int32)], tuple(int(x) for x in col * l), lineType=cv2.LINE_AA, shift=2)
    return img
def overlay(parts, proj, path):
    rgb, fg, g = V.sheet(); reg = V.REG; x0, y0, x1, y1 = reg
    img = shade(parts, proj, reg, rgb); m = raster(parts, proj, reg, skip=()); r = fg[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    mix = (img.astype(np.float32) * .55 + rgb[y0:y1, x0:x1] * .45).astype(np.uint8); mix[er(r)] = (255, 0, 0); mix[er(m)] = (0, 255, 255)
    a = rgb[y0:y1, x0:x1].copy(); a[er(m)] = (0, 255, 255)
    big = lambda im: cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    gray = np.full_like(rgb, 235); sh = shade(parts, proj, reg, gray); sh[er(r)] = (255, 0, 0)
    cv2.imwrite(path, cv2.cvtColor(np.vstack([big(sh), big(a)]), cv2.COLOR_RGB2BGR))
def ref_masks():
    rgb, fg, g = V.sheet(); C, _ = V.classes(rgb, fg, g); x0, y0, x1, y1 = V.REG
    care = ~ndi.binary_dilation(C['grass'], iterations=2)
    return fg[y0:y1, x0:x1], care[y0:y1, x0:x1]
def iou(m, ref, care): return float((m & ref & care).sum() / max(1, ((m | ref) & care).sum()))
def cam(x): return dict(th=float(x[0]), ph=float(x[1]), s=float(x[2]), u0=float(x[3]), v0=float(x[4]))
FULL = '--full' in sys.argv     # score with the grass blades in (and the drawn grass counted)
FW = .004      # loss per pixel of mean post-foot error
CAM0 = [np.radians(66), np.radians(22), 72.0, 737, 264]
def fit(keys, q0, c0, fix_cam=(2,), rounds=3, fev=1500):
    ref, care = ref_masks(); freec = [i for i in range(5) if i not in fix_cam]; nc = len(freec)
    def unpack(x):
        c = np.array(c0, np.float64); c[freec] = x[:nc]; q = dict(q0); q.update({k: float(v) for k, v in zip(keys, x[nc:])}); return c, q
    def loss(x):
        c, q = unpack(x)
        yst = float(S.deck_y(q, q['zL'])) - q['sdrop']
        if q['r3x'] < q['rx'] + .3 or q['r3y'] > q['ry'] - .5 or q['r2x'] < q['W'] / 2: return 2
        if not (q['sdrop'] > .06 and q['sd'] > .3 and q['zL'] > 2.5 and min(q['sef'], q['seb']) > -.05 and min(q['fhx'], q['fhz'], q['rhx'], q['rhz'], q['r2hx'], q['r2hz'], q['r3hx'], q['r3hz']) > .25): return 2
        if not (q['zL'] > q['b'] + .2 and q['zR'] < -q['b'] - .2 and q['h'] > .3 and q['W'] > .6 and q['yc'] > q['ys'] + q['h'] + .15): return 2
        try:
            parts, _ = S.build(q, cam(c), detail=False)
            if FULL: v_, f_ = G.merge(GR.build(q, cam(c))); parts.append(('grass', 'grass', 'grassfit', v_, f_))
        except Exception as e: return 2
        return 1 - iou(raster(parts, V.make_proj(cam(c)), V.REG), ref, care if not FULL else np.ones_like(care)) + FW * np.mean(np.abs(S.foot_err(q, cam(c))))
    x0 = np.r_[np.asarray(c0, np.float64)[freec], [q0[k] for k in keys]]
    sc = np.r_[np.array([.04, .03, 3, 4, 4])[freec], [max(abs(q0[k]) * .1, .05) for k in keys]]
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print('fit round', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    c, q = unpack(x0); return list(c), q, 1 - r.fun
if __name__ == '__main__':
    st = json.load(open(ME + 'out/params.json')) if os.path.exists(ME + 'out/params.json') and '--fresh' not in sys.argv else None
    c0 = st['cam'] if st else CAM0; q0 = dict(S.Q0); q0.update(st['q'] if st else {})
    if st and 'kR' not in st['q']: q0['kR'] = q0['k']
    groups = {'cam': [], 'arch': ['W', 'b', 'h', 'yc', 'k', 'kR', 'zd', 'zL', 'zR'],
              'left': ['zL', 'k', 'sd', 'sdrop', 'sef', 'seb', 'frot', 'fx', 'fz', 'fhx', 'fhz', 'fy'],
              'right': ['rx', 'rz', 'rhx', 'rhz', 'ry', 'rrot', 'r2x', 'r2z', 'r2hx', 'r2hz', 'r2y', 'r3x', 'r3z', 'r3hx', 'r3hz', 'r3y'],
              'post': ['pw', 'pin', 'rail', 'rw', 'rh']}
    which = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--scale8' in sys.argv:      # scale the model (and the camera's px per metre the other way) so the bridge is 8 m end to end
        parts, _ = S.build(q0, cam(c0)); allv = np.concatenate([p[3] for p in parts]); L = allv[:, 2].max() - allv[:, 2].min(); kk = 8.0 / L
        for key in q0:
            if key in ('frot', 'rrot'): continue
            q0[key] = float(q0[key] / kk if key in ('k', 'kR') else q0[key] * kk)
        c0 = [float(x) for x in c0]; c0[2] = float(c0[2] / kk); kk = float(kk); print('length was %.2f m, scaled by %.3f' % (L, kk))
    if '--show' in sys.argv: which = []
    for gname in which:
        keys = groups[gname]; fixc = (2,) if gname in ('cam', 'arch') else (0, 1, 2, 3, 4)
        c0, q0, res = fit(keys, q0, c0, fix_cam=fixc); print(gname, 'IoU %.4f' % res, flush=True)
        json.dump({'cam': c0, 'q': q0}, open(ME + 'out/params.json', 'w'), indent=1)
    parts, posts = S.build(q0, cam(c0)); ref, care = ref_masks()
    print('IoU (grass left out) %.4f' % iou(raster(parts, V.make_proj(cam(c0)), V.REG), ref, care), 'cam yaw %.1f pitch %.1f s %.1f u0 %.1f v0 %.1f' % (np.degrees(c0[0]), np.degrees(c0[1]), c0[2], c0[3], c0[4]))
    print('post foot errors (px)', S.foot_err(q0, cam(c0)).round(1))
    overlay(parts, V.make_proj(cam(c0)), ME + 'dbg/fit.png')
    json.dump({'cam': c0, 'q': q0}, open(ME + 'out/params.json', 'w'), indent=1)
