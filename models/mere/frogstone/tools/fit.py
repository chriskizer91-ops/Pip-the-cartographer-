# Frog stone fit: the shapes were placed by hand from pixel measurements of the drawing (shapes.P0), then the outline overlap (IoU)
# is raised by Nelder-Mead, one group at a time with the rest held: camera (yaw, pitch, px per metre, picture position), torso rings,
# head rings, boulders. Parts inside the outline (legs, feet, eyes) cannot be fitted by the outline: they stay hand-placed from the
# drawn facets. The leaves and the flower are placed straight from their drawn picture points, so they follow any camera.
# Output: out/fit.json, dbg/fit.png, dbg/views3d.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay, views3d
GROUPS = [('camera', ['th', 'ph', 's', 'u0', 'v0']), ('torso', ['tor']), ('head', ['hed']), ('rocks', ['rocks'])]
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; P = copy.deepcopy(S.P0); B = copy.deepcopy(S.P0)
    def score(Q): return iou(raster(S.build(Q).values(), V.make_proj(S.cam_of(Q))), ref)
    def ok(Q):
        if not (np.radians(10) <= Q['th'] <= np.radians(35) and np.radians(14) <= Q['ph'] <= np.radians(21)): return False
        for a, b in zip(np.ravel(Q['tor']), np.ravel(B['tor'])):
            if abs(a - b) > .3: return False
        if any(r[3] + r[2] > Q['lz'] for r in Q['tor']): return False          # the chest stays behind the front legs' fronts
        for a, b in zip(np.ravel(Q['hed']), np.ravel(B['hed'])):
            if abs(a - b) > .15: return False
        for a, b in zip(np.ravel(Q['rocks']), np.ravel(B['rocks'])):
            if abs(a - b) > .2: return False
        return True
    def flat(Q, keys): return np.concatenate([np.ravel(np.asarray(Q[k], float)) for k in keys])
    def put(Q, keys, x):
        Q = dict(Q); i = 0
        for k in keys:
            a = np.asarray(B[k], float); n = a.size; v = x[i:i + n]; i += n
            Q[k] = float(v[0]) if a.ndim == 0 else tuple(map(tuple, v.reshape(a.shape)))
        return Q
    print('start IoU %.4f' % score(P))
    for ps in range(1):
        for nm, keys in GROUPS:
            xa = flat(P, keys); sc = np.where(np.abs(xa) > 50, 3., np.maximum(np.abs(xa) * .06, .02))
            def L(x):
                Q = put(P, keys, x); return 2 if not ok(Q) else 1 - score(Q)
            init = np.vstack([xa] + [xa + np.eye(len(xa))[i] * sc[i] for i in range(len(xa))])
            r = minimize(L, xa, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=60 * len(xa), xatol=1e-4, fatol=1e-6))
            if r.fun < L(xa): P = put(P, keys, r.x)
            print('pass', ps, nm, 'IoU %.4f' % score(P), flush=True)
    tot = score(P); d = S.tojson(P); d['iou'] = tot; os.makedirs(V.ME + 'out', exist_ok=True); json.dump(d, open(V.ME + 'out/fit.json', 'w'), indent=1)
    p = S.build(P); m = raster(p.values(), V.make_proj(S.cam_of(P)))
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR)); views3d(p)
    print('IoU all %.4f' % tot, 'yaw %.1f pitch %.1f s %.1f' % (np.degrees(P['th']), np.degrees(P['ph']), P['s']))
if __name__ == '__main__': main()
