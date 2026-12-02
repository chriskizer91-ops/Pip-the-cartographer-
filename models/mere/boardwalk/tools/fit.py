# Fit the boardwalk's game shapes (deck, stilts, clamp blocks; the small bolts and stones hardly touch the outline) to the drawn outline
# (outline overlap, IoU), one group at a time with the rest held, two passes:
#   camera + deck (yaw, pitch, px per metre, picture position, deck half width, top height, thickness, front and back ends),
#   stilts (centre |x|, half size, z of the three pairs, cap above the deck). The clamp blocks' size is measured on the drawing and held.
# Output: out/fit.json, dbg/fit.png, dbg/views3d.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay, views3d
GROUPS = [('camera+deck', ['th', 'ph', 's', 'u0', 'v0', 'hw', 'h', 't', 'zf', 'zb']), ('stilts', ['xp', 'pw', 'zp', 'pt']),
          ]          # the clamp blocks' height and depth are measured on the drawing and held (the outline alone shrank them)
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; P = copy.deepcopy(S.P0); B = copy.deepcopy(S.P0)
    def score(Q):
        return iou(raster(S.build(Q, with_small=False).values(), V.make_proj(S.cam_of(Q))), ref)
    def ok(Q):
        if not (np.radians(30) <= Q['th'] <= np.radians(70) and np.radians(8) <= Q['ph'] <= np.radians(32)): return False
        if not (.1 <= Q['pw'] <= .3 and .15 <= Q['t'] <= .5 and .1 <= Q['pt'] <= .6 and .15 <= Q['bh'] <= .5 and .03 <= Q['bo'] <= .25 and .9 <= Q['bz'] <= 1.4): return False
        if not (Q['xp'] - 1.3 * Q['pw'] <= Q['hw'] <= Q['xp'] + Q['pw']): return False
        z = Q['zp']; zh = Q['pw'] * max(1., Q['bz'])
        if not (z[0] + zh <= Q['zf'] and z[2] - zh >= Q['zb'] and z[0] > z[1] + .5 > z[2] + 1.): return False
        return True
    def flat(Q, keys): return np.concatenate([np.ravel(np.asarray(Q[k], float)) for k in keys])
    def put(Q, keys, x):
        Q = dict(Q); i = 0
        for k in keys:
            a = np.asarray(B[k], float); n = a.size; v = x[i:i + n]; i += n
            Q[k] = float(v[0]) if a.ndim == 0 else tuple(v)
        return Q
    print('start IoU %.4f' % score(P))
    for ps in range(2):
        for nm, keys in GROUPS:
            xa = flat(P, keys); sc = np.where(np.abs(xa) > 50, 4., np.maximum(np.abs(xa) * .06, .02)) / (ps + 1)
            def L(x):
                Q = put(P, keys, x); return 2 if not ok(Q) else 1 - score(Q)
            init = np.vstack([xa] + [xa + np.eye(len(xa))[i] * sc[i] for i in range(len(xa))])
            r = minimize(L, xa, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=100 * len(xa), xatol=1e-4, fatol=1e-6))
            if r.fun < L(xa): P = put(P, keys, r.x)
            print('pass', ps, nm, 'IoU %.4f' % score(P), flush=True)
    tot = score(P); d = S.tojson(P); d['iou'] = tot; json.dump(d, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    p = S.build(P, with_small=False); m = raster(p.values(), V.make_proj(S.cam_of(P)))
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR)); views3d(p)
    print('yaw %.1f pitch %.1f s %.1f deck %.2f x %.2f, top %.2f' % (np.degrees(P['th']), np.degrees(P['ph']), P['s'], 2 * P['hw'], P['zf'] - P['zb'], P['h']))
if __name__ == '__main__': main()
