# Fit each drawing's camera and the shape parameters to the drawn outline (orthographic three-quarter cameras, see views.py).
# The camera of each drawing is worked out from that object's own edges: the starting yaw / pitch come from the drawn box edges
# (fence and sign posts: the ratio of the front face to the side face, the slope of the bottom edges; torch: its square parts drawn
# corner-on; mushroom and windmill: the ellipses of their round rims), then camera and shape are refined together by outline overlap.
# Output: out/cams.json, out/params.json, out/fit_<obj>.png (outline overlays: cyan = model, red = drawing)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
def raster(parts, proj, reg):
    x0, y0, x1, y1 = reg; m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for v, f in parts:
        u, vv, _ = proj(v); P = np.stack([u - x0, vv - y0], 1); pts = np.round(P[f] * 4).astype(np.int32)
        for t in pts: cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def shade(parts, proj, reg, bgimg, cols=None):
    x0, y0, x1, y1 = reg; img = bgimg[y0:y1, x0:x1].copy(); L = np.array([-.4, .8, .45]); L /= np.linalg.norm(L); tris = []
    for pi, (v, f) in enumerate(parts):
        col = np.array(cols[pi] if cols is not None else (230, 170, 110), np.float64)
        u, vv, d = proj(v); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        for t, ok, nn in zip(f, (n @ proj.D) > 0, n):
            if ok: tris.append((d[t].mean(), np.stack([u[t] - x0, vv[t] - y0], 1), .35 + .65 * max(0, nn @ L), col))
    tris.sort(key=lambda x: x[0])
    for _, P, l, col in tris: cv2.fillPoly(img, [np.round(P * 4).astype(np.int32)], tuple(int(x) for x in col * l), lineType=cv2.LINE_AA, shift=2)
    return img
def overlay(parts, proj, reg, refm, rgb):
    img = shade(parts, proj, reg, rgb); x0, y0, x1, y1 = reg; m = raster(parts, proj, reg); r = refm[y0:y1, x0:x1]
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(r)] = (255, 0, 0); img[er(m)] = (0, 255, 255); a = rgb[y0:y1, x0:x1]
    big = lambda im: cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    return np.hstack([big(img), big(a)])
def cam(th, ph, s, u0, v0): return V.make_proj(dict(th=float(th), ph=float(ph), s=float(s), u0=float(u0), v0=float(v0)))
def nm_fit(loss, x0, sc, rounds=3, fev=2500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'fit round', it, 'IoU %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def generic(name, P0, keys, builder, x_cam, sc_cam, checks=lambda q: True, rounds=3, fix=(), rowmax=None, extra=None):
    """fix: indices of camera values held at x_cam (e.g. 0 = yaw, read off the drawn faces)"""
    rgb, M, bg = V.masks(); reg = V.REG[name]; ref = M[name][reg[1]:reg[3], reg[0]:reg[2]]
    free = [i for i in range(5) if i not in fix]; nf = len(free)
    def unpack(x):
        c = np.array(x_cam, np.float64); c[free] = x[:nf]
        q = dict(P0); q.update({k: float(v) for k, v in zip(keys, x[nf:])}); return c, q
    def loss(x):
        c, q = unpack(x)
        if not checks(q) or not (0 <= c[1] < .9): return 2
        try: parts = builder(q, c)
        except Exception: return 2
        m = raster(parts, cam(*c), reg)
        if rowmax: m[rowmax - reg[1]:] = False
        return 1 - iou(m, ref) + (extra(c, q) if extra else 0)
    x0 = np.r_[np.asarray(x_cam)[free], [P0[k] for k in keys]]; sc = np.r_[np.asarray(sc_cam)[free], [max(abs(P0[k]) * .1, .01) for k in keys]]
    x, res = nm_fit(loss, x0, sc, rounds=rounds, name=name); c, q = unpack(x)
    cv2.imwrite(ME + 'out/fit_%s.png' % name, cv2.cvtColor(overlay(builder(q, c), cam(*c), reg, M[name], rgb), cv2.COLOR_RGB2BGR))
    return dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4]), q, res
# ---------------------------------------------------------------- per object
def fit_fence():
    # post faces: front 46 px, side 17 px -> yaw ~20 deg; the bottom edges and cap tops -> pitch ~12 deg; 1.2 units = ~200 px
    keys = ['pw', 'hp', 'cw', 'chh', 'pyr', 'span', 'rh', 'rt', 'ry1', 'ry2']
    chk = lambda q: q['cw'] > q['pw'] + .01 and q['ry1'] - q['ry2'] > q['rh'] + .02 and q['rt'] < q['pw'] and q['hp'] + q['chh'] + q['pyr'] < 1.25 and min(q.values()) > 0
    b = lambda q, c: list(S.fence_parts(q).values())
    return generic('fence', S.FENCE0, keys, b, [np.radians(20), np.radians(12), 167, 771, 663], [.05, .04, 6, 4, 4], chk, fix=(0,))
def fit_sign():
    keys = ['pw', 'hp', 'pyr', 'xl', 'xh', 'xt', 'bh', 'hh', 'by', 'tilt']
    chk = lambda q: q['xl'] < -q['pw'] and q['xt'] > q['xh'] + .1 and q['hh'] > q['bh'] + .05 and q['pw'] > .05
    b = lambda q, c: list(S.sign_parts(q).values())
    return generic('sign', S.SIGN0, keys, b, [np.radians(22), np.radians(10), 160, 1075, 688], [.05, .04, 6, 4, 4], chk, fix=(0,))
def fit_mush():
    keys = ['rt', 'rw', 'yw', 'rb', 'yb', 'rb3', 'yt', 'R1', 'y1', 'R2', 'y2', 'R3', 'y3', 'R4', 'y4', 'R5', 'y5']
    def chk(q):
        ys = [0, q['yb2'], q['yb'], q['yw'], q['yt']]; yc = [q['y1'], q['y2'], q['y3'], q['y4'], q['y5']]
        return all(np.diff(ys) > .01) and all(np.diff(yc) > .02) and q['y1'] > q['yt'] + .02 and q['R2'] > q['R3'] > q['R4'] > q['R5'] > 0 and q['R1'] > q['ru'] + .08 and q['rt'] > .12 and q['rw'] > .12 and q['ru'] > q['rt'] - .02
    b = lambda q, c: list(S.mush_parts(q).values())
    return generic('mush', S.MUSH0, keys, b, [np.radians(20), np.radians(22), 228, 210, 1138], [.05, .04, 6, 4, 4], chk)
def fit_torch():
    keys = ['st', 'sh', 'cb', 'cb0', 'cb1', 'pw', 'mb', 'mb0', 'mb1', 'uc', 'uc0', 'uc1', 'br', 'b0', 'b1', 'tr', 't0', 't1']
    def chk(q):
        ys = [q['cb0'], q['cb1'], q['mb0'], q['mb1'], q['uc0'], q['uc1'], q['b0'], q['b1'], q['t0'], q['t1']]
        return all(np.diff(ys) > .01) and q['cb'] > q['pw'] and q['mb'] > q['pw'] and q['uc'] > q['pw'] and q['tr'] > q['br'] > q['uc'] and q['sh'] > q['cb0']
    # the torch's flames are not part of the outline fit (they are their own light): fit against the drawing below the flames' bottom
    rgb, M, bg = V.masks(); reg = V.REG['torch']; m = M['torch'].copy(); yy = np.arange(m.shape[0])[:, None]
    M['torch'] = m & (yy >= 836)           # the brazier's top rim is at picture y 836-862; the flames above it are light
    b = lambda q, c: [vf for k, vf in S.torch_parts(q).items() if k != 'embers']
    return generic('torch', S.TORCH0, keys, b, [np.radians(45), np.radians(14), 235, 541, 1205], [.05, .04, 6, 4, 4], chk)
def fit_mill():
    # the tower is drawn nearly face-on (door and side windows symmetric about its middle): yaw starts at 0; the eave and band
    # ellipses give a small pitch. The sails' drawn arms are not 90 deg apart (about 66 / 114 deg): each arm angle is fitted here so
    # the sails can be painted from their own drawn arms; the game model keeps them 90 deg apart.
    keys = ['r0', 'rm', 'r1', 'ht', 'bandY', 'bandR', 'eave', 'ey', 'apex', 'fin', 'hubY', 'sailR', 'sailIn', 'sailW', 'a0', 'a1', 'a2', 'a3']
    P0 = dict(S.MILL0, a0=np.radians(-62), a1=np.radians(56), a2=np.radians(126), a3=np.radians(-124))
    rgb, M, bg = V.masks(); yy = np.arange(M['mill'].shape[0])[:, None]; M['mill'] = M['mill'] & (yy < 1185)   # the base rocks: fitted later
    def chk(q): return q['ey'] > q['ht'] - .3 and q['ht'] > q['bandY'] + .3 and q['r0'] > q['r1'] > .8 and q['eave'] > q['r1'] + .1 and q['apex'] > q['ey'] + 1 and q['apex'] + .45 > q['fin'] > q['apex'] + .2 and q['sailR'] > q['sailIn'] + .8
    def b(q, c):
        p = mill_parts_q(q); return [vf for k, vf in p.items()]
    def mill_parts_q(q):
        out = S.mill_parts(q, [q['a0'], q['a1'], q['a2'], q['a3']]); yc = 1185
        return out
    def base(c, q):   # below y 1185 the outline is hidden by the base rocks: the tower's front foot must still sit on the drawn base line (v 1238)
        u, v, _ = cam(*c)(np.array([[0, 0, q['r0'] * np.cos(np.pi / S.MILL_N)]])); return abs(float(v[0]) - 1238) / 150
    c, q, res = generic('mill', P0, keys, b, [0.0, np.radians(8), 97.6, 952, 1240], [.04, .04, 3, 4, 4], chk, rounds=3, rowmax=1185, extra=base)
    u, v, _ = cam(*[c[k] for k in ('th', 'ph', 's', 'u0', 'v0')])(np.array([[0, 0, q['r0'] * np.cos(np.pi / S.MILL_N)]])); print('mill front foot at picture v %.1f (drawn 1238)' % v[0])
    # game size: 5.5 to the roof tip (finial); the fitted shape is scaled as a whole, the camera's px per unit with it
    k = 5.5 / q['fin']
    for key in ('r0', 'rm', 'r1', 'ht', 'bandY', 'bandH', 'bandR', 'eave', 'ey', 'apex', 'fin', 'hubY', 'hubZ', 'sailR', 'sailIn', 'sailW'): q[key] *= k
    c['s'] /= k; print('mill scaled by %.3f to 5.5 tall' % k)
    return c, q, res
if __name__ == '__main__':
    what = sys.argv[1:] or ['fence', 'sign', 'mush', 'torch', 'mill']
    cams = json.load(open(ME + 'out/cams.json')) if os.path.exists(ME + 'out/cams.json') else {}
    prm = json.load(open(ME + 'out/params.json')) if os.path.exists(ME + 'out/params.json') else {}
    for w in what:
        c, q, res = globals()['fit_' + w](); cams[w] = c; prm[w] = q; prm[w + '_iou'] = res
        print(w, 'yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c['th']), np.degrees(c['ph']), c['s']), 'IoU %.4f' % res, {k: round(v, 3) for k, v in q.items()})
        json.dump(cams, open(ME + 'out/cams.json', 'w'), indent=1); json.dump(prm, open(ME + 'out/params.json', 'w'), indent=1)
