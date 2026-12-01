# Fit the blades' picture traces to the drawn outline (outline overlap, IoU), one blade at a time with the rest held, two passes.
# Each blade: its traced points (base within 6 px, bend within 20 px, tip within 10 px of the hand trace) and half widths.
# Camera is held (pitch 15 deg as for the sheet's palms). Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    BL = copy.deepcopy(S.BLADES0); P0 = copy.deepcopy(S.BLADES0)
    def pack(d): return np.r_[np.asarray(d['sp'], float).ravel(), d['w']]
    def unpack(d, x):
        m = 2 * len(d['sp']); e = dict(d); e['sp'] = [tuple(p) for p in x[:m].reshape(-1, 2)]; e['w'] = list(x[m:]); return e
    p = S.build(cam, BL); print('start IoU %.4f' % iou(raster(p.values(), proj), ref))
    for ps in range(2):
        for k in BL:
            others = {n: v for n, v in S.build(cam, BL).items() if n != k}; mo = raster(others.values(), proj); sp0 = np.asarray(P0[k]['sp'], float)
            lim = np.array([6] + [20] * (len(sp0) - 2) + [10])
            def L(x):
                e = unpack(BL[k], x); sp = np.asarray(e['sp'])
                if (np.abs(sp - sp0).max(1) > lim).any() or min(e['w']) < 3 or max(e['w']) > 22: return 2
                return 1 - iou(mo | raster([S.blade(cam, e)], proj), ref)
            x0_ = pack(BL[k]); nx = len(x0_); sc = np.r_[np.full(nx - len(BL[k]['w']), 5. / (ps + 1)), np.full(len(BL[k]['w']), 2.)]
            init = np.vstack([x0_] + [x0_ + np.eye(nx)[i] * sc[i] for i in range(nx)])
            r = minimize(L, x0_, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=400, xatol=1e-3, fatol=1e-6))
            BL[k] = unpack(BL[k], r.x); print('pass', ps, k, 'IoU %.4f' % (1 - r.fun), flush=True)
    p = S.build(cam, BL); m = raster(p.values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, blades={k: dict(sp=[[float(a), float(b)] for a, b in d['sp']], w=[float(x) for x in d['w']], dz=d['dz'],
               **({'fold': True} if d.get('fold') else {}), **({'tw': d['tw']} if 'tw' in d else {})) for k, d in BL.items()}, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
