# Fit the game shapes to the drawn outline (outline overlap, IoU), one group at a time with the rest held, two passes:
#   camera + post (yaw, pitch, px per metre, picture position, half width; the post stays 1.5 m tall),
#   coil (height, turn height, out, chamfer, groove), trail (picture trace points within 12 px, rope radius), knot + fray.
# Output: out/fit.json, dbg/fit.png, dbg/views3d.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay, views3d
GROUPS = [('camera+post', ['th', 'ph', 's', 'u0', 'v0', 'hw']), ('coil', ['cy0', 'ch_', 'co', 'cc', 'cg']),
          ('trail', ['tr', 'rr']), ('knot+fray', ['kn', 'kr', 'fr', 'fw'])]
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; P = copy.deepcopy(S.P0); B = copy.deepcopy(S.P0)
    def score(Q):
        return iou(raster(S.build(Q).values(), V.make_proj(S.cam_of(Q))), ref)
    def ok(Q):
        if not (np.radians(15) <= Q['th'] <= np.radians(60) and np.radians(10) <= Q['ph'] <= np.radians(30)): return False
        if not (.15 <= Q['hw'] <= .45 and .02 <= Q['co'] <= .16 and 0 <= Q['cc'] <= Q['hw'] * .6 and -.01 <= Q['cg'] <= Q['co'] * .7): return False
        if not (.4 <= Q['cy0'] and Q['cy0'] + 2 * Q['ch_'] <= 1.35 and .08 <= Q['ch_'] <= .3 and .035 <= Q['rr'] <= .1 and .03 <= Q['fw'] <= .12): return False
        if any(np.abs(np.subtract(a, b)).max() > 12 for a, b in zip(Q['tr'], B['tr'])) or np.abs(np.subtract(Q['kn'], B['kn'])).max() > 10: return False
        if np.abs(np.subtract(Q['fr'], B['fr'])).max() > 10 or min(Q['kr']) < .04 or max(Q['kr']) > .16: return False
        return True
    def flat(Q, keys): return np.concatenate([np.ravel(np.asarray(Q[k], float)) for k in keys])
    def put(Q, keys, x):
        Q = dict(Q); i = 0
        for k in keys:
            a = np.asarray(B[k], float); n = a.size; v = x[i:i + n]; i += n
            Q[k] = float(v[0]) if a.ndim == 0 else ([tuple(r) for r in v.reshape(a.shape)] if a.ndim == 2 else tuple(v))
        return Q
    print('start IoU %.4f' % score(P))
    for ps in range(2):
        for nm, keys in GROUPS:
            xa = flat(P, keys); sc = np.where(np.abs(xa) > 50, 4., np.maximum(np.abs(xa) * .08, .01)) / (ps + 1)
            def L(x):
                Q = put(P, keys, x); return 2 if not ok(Q) else 1 - score(Q)
            init = np.vstack([xa] + [xa + np.eye(len(xa))[i] * sc[i] for i in range(len(xa))])
            r = minimize(L, xa, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=120 * len(xa), xatol=1e-4, fatol=1e-6))
            if r.fun < L(xa): P = put(P, keys, r.x)
            print('pass', ps, nm, 'IoU %.4f' % score(P), flush=True)
    tot = score(P); d = S.tojson(P); d['iou'] = tot; json.dump(d, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    p = S.build(P); m = raster(p.values(), V.make_proj(S.cam_of(P)))
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR)); views3d(p)
    print('yaw %.1f pitch %.1f s %.1f hw %.3f' % (np.degrees(P['th']), np.degrees(P['ph']), P['s'], P['hw']))
if __name__ == '__main__': main()
