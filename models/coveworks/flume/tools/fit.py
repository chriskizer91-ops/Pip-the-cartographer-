# Fit the drawing's camera (orthographic three-quarter view, see views.py) and the flume's shape parameters (shapes.py) to the drawn
# outline (green screen) and to its inner colour regions: outline overlap (IoU) plus the overlap of the drawn water (blue / white) with
# the model's front-most water + spill pixels, and of the drawn grey (iron straps, footing stones) with the model's straps + stones.
# The trough is held at 4 m long (z from -2 to +2), so the camera's scale comes out in pixels per metre; the trestles stay 4/3 m apart
# (so sections tile). The starting camera comes from the trough's edges on the sheet (yaw ~40 deg, pitch ~14.5 deg, ~130 px per metre).
# Output: out/fit.json (camera + params + IoU), dbg/fit.png (cyan = model outline, red = drawing, green = water, blue = grey parts)
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME
X0, Y0, X1, Y1 = V.REG
ORDER = ['trough', 'straps', 'legs', 'braces', 'stones', 'water', 'spill']
WATER = (5, 6); GREY = (1, 4)
EDGE = .3
def split(v, f):
    """long faces cut into flat pieces at most EDGE long, so the painter's sort by face depth stays right"""
    e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m = np.clip(np.ceil(e / EDGE), 1, 20).astype(int); Vs, Fs, o = [], [], 0
    for k in np.unique(m):
        P_, F_, _, _ = G.subdivide(np.asarray(v, F32), f[m == k], int(k)); Vs.append(P_); Fs.append(F_ + o); o += len(P_)
    return np.concatenate(Vs), np.concatenate(Fs).astype(np.int64)
def zid(parts, proj):
    """id buffer (front-most part per pixel, -1 = empty) of the parts in the drawing's frame, painter's order by face depth"""
    H, W = Y1 - Y0, X1 - X0; ids = np.full((H, W), -1, np.int8); tris = []
    for i, n in enumerate(ORDER):
        v, f = split(*parts[n]); u, vv, d = proj(v); P = np.stack([u - X0, vv - Y0], 1)
        nf = np.cross(np.c_[P[f[:, 1]] - P[f[:, 0]], np.zeros(len(f))], np.c_[P[f[:, 2]] - P[f[:, 0]], np.zeros(len(f))])[:, 2]
        keep = nf < 0          # faces toward the camera only (screen y down -> front faces wind clockwise)
        for t, dd in zip(f[keep], d[f[keep]].mean(1) + {'water': .02, 'straps': .05}.get(n, 0)): tris.append((dd, i, np.round(P[t] * 4).astype(np.int32)))
    tris.sort(key=lambda a: a[0])
    for dd, i, pts in tris: cv2.fillConvexPoly(ids, pts, int(i), lineType=cv2.LINE_8, shift=2)
    return ids
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def cam(c): return V.make_proj(dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])))
def nm(loss, x0, sc, rounds=3, fev=1500, name=''):
    x0 = np.asarray(x0, np.float64); sc = np.asarray(sc, np.float64)
    for it in range(rounds):
        init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
        r = minimize(loss, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-5, fatol=1e-6))
        x0 = r.x; sc = sc * .5; print(name, 'round', it, 'score %.4f' % (1 - r.fun), flush=True)
    return x0, 1 - r.fun
def overlay(ids, ref, rgb):
    img = (rgb[Y0:Y1, X0:X1] * .5).astype(np.uint8); m = ids >= 0
    er = lambda a: a & ~cv2.erode(a.astype(np.uint8), np.ones((3, 3))).astype(bool)
    img[er(ref)] = (255, 0, 0); img[er(m)] = (0, 255, 255)
    img[er(np.isin(ids, WATER))] = (0, 255, 120); img[er(np.isin(ids, GREY))] = (120, 120, 255)
    return cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
CHD = .3        # channel depth (wall top to the inside floor), measured on the drawn near end (the water hides the floor elsewhere)
C0 = [np.radians(40.), np.radians(14.5), 129.5, 817., 647.]
K1 = ['hw', 'tf', 'tb', 'yb', 'yt', 'yw', 'ch', 'z0', 'xt', 'xb', 'lw', 'lz', 'fh', 'fw', 'fb', 'by1', 'by2', 'bw',
      'zse', 'dzs', 'sw', 'sc', 'e', 'spw', 'sfr', 'sfh']
def ok(q):
    if not (.3 < q['hw'] < 1.2 and .1 < q['tf'] < q['hw'] * .8 and .1 < q['tb'] < q['hw'] * .8 and q['tf'] + q['tb'] < 2 * q['hw'] - .2): return False
    if not (.3 < q['yb'] < q['yf'] - .05 and q['yf'] + .08 < q['yw'] < q['yt'] - .02 and q['yt'] - q['yb'] < 1.2 and 0 < q['ch'] < .2): return False
    if not (.04 < q['lw'] < .2 and .04 < q['lz'] < .2 and q['fw'] > q['lw'] + .03 and q['fw'] < q['fb'] < q['fw'] + .2 and .1 < q['fh'] < .6): return False
    if not (abs(q['xt']) + q['lw'] < q['hw'] and .1 < q['xt'] and q['xt'] < q['xb'] < q['xt'] + .5): return False
    if not (q['fh'] + .1 < q['by2'] < q['by1'] - .15 and q['by1'] < q['yb'] - .12 and .08 < q['bw'] < .16): return False
    if not (q['z0'] < S.ZE - q['fb'] and q['z0'] - 2 * S.DT > -S.ZE + q['lz']): return False      # every trestle inside the section
    if min(S.strap_z(q)) - q['sw'] / 2 < -S.ZE or q['zse'] + q['sw'] / 2 > S.ZE - .01: return False   # straps never hang past the ends
    if not (.1 < q['sw'] < .5 and S.ZE - 1. < q['zse'] and abs(q['dzs']) < .4 and .01 < q['sc'] < .15): return False
    if not (.05 < q['e'] < 1.2 and .7 < q['spw'] < 1.8 and .1 < q['sfr'] < .8 and 0 < q['sfh'] < .4): return False
    return True
def main():
    rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]; C, _ = V.classes(rgb)
    water_ref = ref & C['water'][Y0:Y1, X0:X1]; grey_ref = ref & C['grey'][Y0:Y1, X0:X1]
    P = dict(S.P0)
    def score(c, q):
        D = V.cam_vectors(c[0], c[1])[2]; ids = zid(S.parts_custom(q, toward=D), cam(c)); m = ids >= 0
        return iou(m, ref), iou(np.isin(ids, WATER), water_ref), iou(np.isin(ids, GREY), grey_ref), ids
    def L1(x):
        c = x[:5]; q = dict(P); q.update(zip(K1, x[5:])); q['yf'] = q['yt'] - CHD
        if not (.2 < c[0] < 1.3 and np.radians(5) < c[1] < np.radians(40)) or not ok(q): return 2
        a, b, g, _ = score(c, q); return 1 - (a * .65 + b * .2 + g * .15)
    x0 = np.r_[C0, [P[k] for k in K1]]
    sc1 = np.r_[[.04, .03, 4, 4, 4], [max(abs(P[k]) * .08, .03) for k in K1]]
    x, r1 = nm(L1, x0, sc1, rounds=3, fev=3000, name='stage 1')
    x, r1 = nm(L1, x, sc1 * .25, rounds=2, fev=2000, name='stage 1 refine')
    c = x[:5]; P.update(zip(K1, x[5:])); P['yf'] = P['yt'] - CHD
    a, b, g, ids = score(c, P)
    out = dict(cam=dict(th=float(c[0]), ph=float(c[1]), s=float(c[2]), u0=float(c[3]), v0=float(c[4])), P={k: float(v) for k, v in P.items()},
               iou=dict(outline=a, water=b, grey=g))
    json.dump(out, open(ME + 'out/fit.json', 'w'), indent=1)
    print('yaw %.1f pitch %.1f px/unit %.1f' % (np.degrees(c[0]), np.degrees(c[1]), c[2]), 'IoU outline %.3f water %.3f grey %.3f' % (a, b, g),
          {k: round(v, 3) for k, v in P.items()})
    cv2.imwrite(ME + 'dbg/fit.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init':
        rgb, fg, _ = V.sheet(); ref = fg[Y0:Y1, X0:X1]
        D = V.cam_vectors(C0[0], C0[1])[2]; ids = zid(S.parts_custom(S.P0, toward=D), cam(C0))
        print('init IoU %.3f' % iou(ids >= 0, ref), ok(S.P0)); cv2.imwrite(ME + 'dbg/fit_init.png', cv2.cvtColor(overlay(ids, ref, rgb), cv2.COLOR_RGB2BGR))
    else: main()
