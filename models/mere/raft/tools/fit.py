# Fit the raft's game shapes to the drawn outline (outline overlap, IoU), one group at a time with the rest held, two passes:
#   camera + logs (yaw, pitch, px per metre, picture position, log width, log length), cross-sticks (z, half size, end x),
#   lashings (half width and bulge; the rope radius stays the drawn 0.075 m - it hardly touches the outline), pole (foot and tip picture points within 10 px, half width).
# Output: out/fit.json, dbg/fit.png, dbg/views3d.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay, views3d
GROUPS = [('camera+logs', ['th', 'ph', 's', 'u0', 'v0', 'd', 'L']), ('sticks', ['zf', 'zb', 'cw', 'xe']),
          ('lashings', ['lw', 'rl']), ('pole', ['fb', 'ft', 'pw'])]
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; P = copy.deepcopy(S.P0); B = copy.deepcopy(S.P0)
    def score(Q):
        return iou(raster(S.build(Q).values(), V.make_proj(S.cam_of(Q))), ref)
    def ok(Q):
        if not (np.radians(15) <= Q['th'] <= np.radians(50) and np.radians(12) <= Q['ph'] <= np.radians(35)): return False
        if not (.4 <= Q['d'] <= .8 and 4 * Q['d'] <= Q['L'] <= 7 * Q['d'] and .03 <= Q['cw'] <= .1 and .035 <= Q['rr'] <= .1): return False
        if not (.06 <= Q['lw'] <= .2 and .03 <= Q['rl'] <= .12 and .025 <= Q['pw'] <= .08): return False
        if not (0 < Q['zf'] < Q['L'] / 2 - .1 and -Q['L'] / 2 + .1 < Q['zb'] < 0): return False
        xo = 2.5 * Q['d']; xe = Q['xe']
        if not all(xo - .05 <= abs(x) <= xo + .4 for x in xe): return False
        if np.abs(np.subtract(Q['fb'], B['fb'])).max() > 10 or np.abs(np.subtract(Q['ft'], B['ft'])).max() > 10: return False
        Bf, _ = S.pole_ends(Q); yg = Q['d'] * (.5 + .5 * np.tan(np.pi / 8))      # the pole's foot rests in the groove, not in the air
        if not (yg + .4 * Q['pw'] <= Bf[1] <= yg + 1.6 * Q['pw'] and Bf[2] <= Q['L'] / 2 - .5 * Q['pw']): return False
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
    print('yaw %.1f pitch %.1f s %.1f d %.3f L %.3f' % (np.degrees(P['th']), np.degrees(P['ph']), P['s'], P['d'], P['L']))
if __name__ == '__main__': main()
