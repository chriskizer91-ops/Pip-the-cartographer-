# Fit the five crowns to the drawn outline (outline overlap, IoU), one crown at a time with the rest held, two passes.
# Each crown: apex picture point (u, v, each within 25 px of the hand trace), rim radius, cap drop, curtain length, flare and the
# length of every frond strip (so the saw-toothed bottom edge follows the drawn tips, short where the drawing shows the trunk).
# Depths (z) of the crowns, the trunk, boughs, bushes, flowers and rocks are measured by hand (shapes.py) and held.
# Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    CL = copy.deepcopy(S.CLUMPS0)
    for i, (k, d) in enumerate(CL.items()): d['c'] = list(S.tip_len(d['M'], i)); d['fl'] = S.FLARE
    P0 = copy.deepcopy(CL); names = list(CL)
    C, _ = V.classes(rgb); bark = (fg & C['bark'])[y0:y1, x0:x1]; bark[300 - y0:] = False      # drawn trunk: crowns must not cover it
    BW = 3.0 / ref.sum()
    def mine(k): return [k] + [i for i, (src, _) in S.INNER.items() if src == k]
    def pack(d): return np.r_[d['u'], d['v'], d['R'], d['hc'], d['L'], d['fl'], d['c']]
    def unpack(d, x):
        e = dict(d); e['u'], e['v'], e['R'], e['hc'], e['L'], e['fl'] = x[:6]; e['c'] = list(x[6:]); return e
    p = S.build(cam, CL); print('start IoU %.4f' % iou(raster(p.values(), proj), ref), flush=True)
    for ps in range(2):
        for k in names:
            p = S.build(cam, CL); mo = raster([v for n, v in p.items() if n not in mine(k)], proj); d0 = P0[k]; idx = names.index(k)
            def L(x):
                e = unpack(CL[k], x); c = np.asarray(e['c'])
                if abs(e['u'] - d0['u']) > 25 or abs(e['v'] - d0['v']) > 25 or not (.6 < e['R'] < 2.4 and .4 < e['hc'] < 2.4 and 1 < e['L'] < 5.5 and 0 <= e['fl'] < .45) \
                   or c.min() < .12 or c.max() > 1.45: return 2
                parts = [S.clump(cam, e, idx)] + [S.inner(cam, e, M, idx) for i, (src, M) in S.INNER.items() if src == k]
                mm = raster(parts, proj); return 1 - iou(mo | mm, ref) + BW * (mm & bark).sum()
            x0_ = pack(CL[k]); sc = np.r_[6. / (ps + 1), 6. / (ps + 1), .15, .15, .3, .05, np.full(len(CL[k]['c']), .2)]
            init = np.vstack([x0_] + [x0_ + np.eye(len(x0_))[i] * sc[i] for i in range(len(x0_))])
            r = minimize(L, x0_, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=1600 if ps == 0 else 900, xatol=1e-3, fatol=1e-6))
            CL[k] = unpack(CL[k], r.x); print('pass', ps, k, 'IoU %.4f' % (1 - r.fun), flush=True)
    FP = copy.deepcopy(S.FOOT0); F0 = copy.deepcopy(FP)
    def fpack(d): return np.r_[d['u'], d['v'], d['rb'], d['hb'], np.asarray(d['ups'], float).ravel()]
    def funpack(d, x):
        e = copy.deepcopy(d); e['u'], e['v'], e['rb'], e['hb'] = x[:4]; e['ups'] = x[4:].reshape(-1, 3).tolist(); return e
    for k in FP:
        p = S.build(cam, CL, fp=FP); mo = raster([v for n, v in p.items() if n != k], proj); d0 = F0[k]
        def L(x):
            e = funpack(FP[k], x); u = np.asarray(e['ups'])
            if abs(e['u'] - d0['u']) > 15 or abs(e['v'] - d0['v']) > 10 or not (.4 < e['rb'] < 1.6 and .3 < e['hb'] < 1.6) \
               or u[:, 1].min() < .3 or u[:, 1].max() > 2 or u[:, 2].min() < .06 or u[:, 2].max() > .35 or np.abs(u[:, 0] - np.asarray(d0['ups'])[:, 0]).max() > 40 or np.abs(u[:, 0]).min() < 40: return 2   # no blade in front of the flower
            b = S.bush(cam, S.ground(cam, e['u'], e['v']), e['rb'], e['hb'], int(e['K']), [tuple(q) for q in e['ups']], int(e['seed']))
            return 1 - iou(mo | raster([b], proj), ref)
        x0_ = fpack(FP[k]); sc = np.r_[4, 3, .1, .1, np.tile([10, .15, .03], len(FP[k]['ups']))]
        init = np.vstack([x0_] + [x0_ + np.eye(len(x0_))[i] * sc[i] for i in range(len(x0_))])
        r = minimize(L, x0_, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=1200, xatol=1e-3, fatol=1e-6))
        FP[k] = funpack(FP[k], r.x); print('foot', k, 'IoU %.4f' % (1 - r.fun), flush=True)
    p = S.build(cam, CL, fp=FP); m = raster(p.values(), proj); tot = iou(m, ref)
    fl = lambda a: [float(x) for x in a] if isinstance(a, (list, np.ndarray)) else float(a)
    out = dict(cam={k: float(v) for k, v in cam.items()}, clumps={k: {kk: fl(vv) for kk, vv in d.items()} for k, d in CL.items()}, foot=FP, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
