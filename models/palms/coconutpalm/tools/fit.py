# Fit the fronds' picture traces to the drawn outline (outline overlap, IoU), one frond at a time with the rest held, three passes.
# Each frond: its 5 spine points (each within 30 px of the hand trace), upper / lower half widths and notch depths.
# Trunk, coconuts and camera are measured (views / shapes) and held. Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    FR = copy.deepcopy(S.FRONDS0); P0 = copy.deepcopy(S.FRONDS0)
    def parts_for(fr):
        return S.build(cam, fr)
    def pack(d): return np.r_[np.asarray(d['sp'], float).ravel(), d['wu'], d['wl'], d['qu'], d['ql']]
    def unpack(d, x):
        e = dict(d); e['sp'] = [tuple(p) for p in x[:10].reshape(5, 2)]; e['wu'], e['wl'], e['qu'], e['ql'] = x[10:14]; return e
    p = parts_for(FR); print('start IoU %.4f' % iou(raster(p.values(), proj), ref))
    for ps in range(3):
        for k in FR:
            others = {n: v for n, v in parts_for(FR).items() if n != k and not (k in ('f5', 'f6') and n == {'f5': 'f8', 'f6': 'f9'}[k])}
            mo = raster(others.values(), proj); sp0 = np.asarray(P0[k]['sp'], float)
            def L(x):
                e = unpack(FR[k], x); sp = np.asarray(e['sp'])
                if np.abs(sp - sp0).max() > 30 or not (4 < e['wu'] < 40 and 4 < e['wl'] < 40 and .2 < e['qu'] < .8 and .2 < e['ql'] < .8): return 2
                d = {k: e}; v, f, _ = S.frond(cam, e)
                m = mo | raster([(v, f)], proj)
                if k in ('f5', 'f6'):
                    ax = S.lift_axis(cam, *S.CROWN0); vb = S.turn_y(v, np.radians(S.BACK[{'f5': 'f8', 'f6': 'f9'}[k]][1]), (ax[0], 0, 0)); m = m | raster([(vb, f)], proj)
                return 1 - iou(m, ref)
            x0_ = pack(FR[k]); sc = np.r_[np.full(10, 6. / (ps + 1)), 3, 3, .1, .1]
            init = np.vstack([x0_] + [x0_ + np.eye(14)[i] * sc[i] for i in range(14)])
            r = minimize(L, x0_, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=900, xatol=1e-3, fatol=1e-6))
            FR[k] = unpack(FR[k], r.x); print('pass', ps, k, 'IoU %.4f' % (1 - r.fun), flush=True)
    p = parts_for(FR); m = raster(p.values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, fronds={k: dict(az=d['az'], sp=[[float(a), float(b)] for a, b in d['sp']], wu=float(d['wu']), wl=float(d['wl']), qu=float(d['qu']), ql=float(d['ql']),
               **({'rmax': d['rmax']} if 'rmax' in d else {})) for k, d in FR.items()}, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
