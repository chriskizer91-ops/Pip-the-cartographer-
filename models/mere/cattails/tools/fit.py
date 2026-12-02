# Fit the game shapes' picture traces to the drawn outline (outline overlap, IoU), one part at a time with the rest held, two passes.
#   leaves: traced points (base within 8 px, bend within 20 px, tip within 10 px of the hand trace) and half widths (3 .. 32 px)
#   stones: ground centre (within 12 px), sizes (0.6 .. 1.5 x the hand values) and turn
#   heads: half width (0.75 .. 1.25 x)
# Camera is held (pitch 15 deg as for the willow on this sheet). Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    BL = copy.deepcopy(S.BLADES0); CT = copy.deepcopy(S.CATS0); ST = copy.deepcopy(S.STONES0)
    P0 = copy.deepcopy(S.BLADES0); C0 = copy.deepcopy(S.CATS0); T0 = copy.deepcopy(S.STONES0)
    def allp(): return S.build(cam, BL, CT, ST)
    print('start IoU %.4f' % iou(raster(allp().values(), proj), ref))
    def leaf_job(k):
        sp0 = np.asarray(P0[k]['sp'], float); lim = np.array([8] + [20] * (len(sp0) - 2) + [10])
        def pack(): return np.r_[np.asarray(BL[k]['sp'], float).ravel(), BL[k]['w']]
        def unpack(x):
            m = 2 * len(sp0); e = dict(BL[k]); e['sp'] = [tuple(p) for p in x[:m].reshape(-1, 2)]; e['w'] = list(x[m:]); return e
        def ok(e): return not ((np.abs(np.asarray(e['sp']) - sp0).max(1) > lim).any() or min(e['w']) < 3 or max(e['w']) > 32)
        def shapes(e): return [S.blade(cam, e)]
        def put(e): BL[k] = e
        sc = np.r_[np.full(2 * len(sp0), 5.), np.full(len(sp0) - 1, 3.)]
        return [n for n in allp() if n == k], pack, unpack, ok, shapes, put, sc
    def stone_job(k):
        d0 = T0[k]; keys = ['u', 'v', 'rb', 'h', 'turn'] + (['rt'] if 'rt' in d0 else [])
        def pack(): return np.array([ST[k][q] for q in keys], float)
        def unpack(x): e = dict(ST[k]); e.update({q: float(v) for q, v in zip(keys, x)}); return e
        def ok(e): return (abs(e['u'] - d0['u']) <= 12 and abs(e['v'] - d0['v']) <= 12 and
                           all(.6 * d0[q] <= e[q] <= 1.5 * d0[q] for q in keys if q in ('rb', 'rt', 'h')))
        def shapes(e): return [S.stone(cam, e)]
        def put(e): ST[k] = e
        return [k], pack, unpack, ok, shapes, put, np.array([3, 3, 3, 3, 15] + ([3] if 'rt' in d0 else []), float)
    def head_job(k):
        w0 = C0[k]['w'][1]
        def pack(): return np.array([CT[k]['w'][1]], float)
        def unpack(x): e = copy.deepcopy(CT[k]); e['w'] = (e['w'][0], float(x[0]), e['w'][2]); return e
        def ok(e): return .75 * w0 <= e['w'][1] <= 1.25 * w0
        def shapes(e): return [x for x in S.cattail(cam, e).values()]
        def put(e): CT[k] = e
        return ['s' + k, 'h' + k, 'k' + k], pack, unpack, ok, shapes, put, np.array([2.])
    jobs = [leaf_job(k) for k in BL] + [stone_job(k) for k in ST] + [head_job(k) for k in CT]
    names = list(BL) + list(ST) + ['head ' + k for k in CT]
    for ps in range(2):
        for nm, (own, pack, unpack, ok, shapes, put, sc) in zip(names, jobs):
            others = {n: v for n, v in allp().items() if n not in own}; mo = raster(others.values(), proj)
            def L(x):
                e = unpack(x)
                if not ok(e): return 2
                return 1 - iou(mo | raster(shapes(e), proj), ref)
            xa = pack(); nx = len(xa); sc_ = sc / (ps + 1)
            init = np.vstack([xa] + [xa + np.eye(nx)[i] * sc_[i] for i in range(nx)])
            r = minimize(L, xa, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=300, xatol=1e-3, fatol=1e-6))
            if r.fun < L(xa): put(unpack(r.x))
            print('pass', ps, nm, 'IoU %.4f' % (1 - min(r.fun, L(xa))), flush=True)
    m = raster(allp().values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, blades={k: dict(sp=[[float(a), float(b)] for a, b in d['sp']], w=[float(x) for x in d['w']], dz=d['dz'],
               **({'fold': True} if d.get('fold') else {}), **({'flat': True} if d.get('flat') else {}), **({'tw': d['tw']} if 'tw' in d else {})) for k, d in BL.items()},
               cats={k: {q: (list(map(float, v)) if isinstance(v, (tuple, list)) else float(v)) for q, v in d.items()} for k, d in CT.items()},
               stones={k: {q: float(v) for q, v in d.items()} for k, d in ST.items()}, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
