# Fit the picture traces to the drawn outline (outline overlap, IoU), two passes: the five petals together (scored against the
# drawn petals and stamen alone, leaves keyed out by colour) (the 5 notch
# points and 3 rim corners per petal, each within 10 px of its hand trace), then each leaf (its 4 picture points, within
# 30 px of the hand trace), then the stamen head. Camera is held. Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def nm(L, x0, sc, fev):
    init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
    return minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-3, fatol=1e-6))
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    P = S.default_petals(); LV = copy.deepcopy(S.LEAVES0); HD = dict(S.HEAD0)
    def allp(P, LV, HD): return S.build(cam, P, LV, S.STEM0, HD)
    print('start IoU %.4f' % iou(raster(allp(P, LV, HD).values(), proj), ref))
    P0 = copy.deepcopy(P)
    from scipy import ndimage as ndi
    C, _ = V.classes(rgb); refp = ndi.binary_closing((fg & ~C['leaf'])[y0:y1, x0:x1], iterations=2)   # petals + stamen only
    pk = lambda P: np.r_[np.ravel(P['notch']), np.ravel(P['rim'])]
    def up(x): return dict(notch=x[:10].reshape(5, 2).tolist(), rim=x[10:40].reshape(5, 3, 2).tolist())
    x00 = pk(P0)
    for ps in range(2):
        mo = raster([allp(P, LV, HD)['stamen']], proj)
        def L(x):     # petals are scored against the drawn petals only (never grown over the leaves)
            d = x - x00
            if np.abs(d).max() > 10: return 2
            return 1 - iou(mo | raster(S.petals(cam, up(x)).values(), proj), refp)
        r = nm(L, pk(P), np.full(40, 3. / (ps + 1)), 5000); P = up(r.x); print('pass', ps, 'petals (vs drawn petals) IoU %.4f' % (1 - r.fun), flush=True)
        for k in LV:
            rest = {n: v for n, v in allp(P, LV, HD).items() if n != k}; mo = raster(rest.values(), proj); q0 = np.asarray(S.LEAVES0[k], float)
            def Ll(x):
                q = x.reshape(4, 2)
                if np.abs(q - q0).max() > 30: return 2
                v, f, _ = S.leaf(cam, q); return 1 - iou(mo | raster([(v, f)], proj), ref)
            r = nm(Ll, np.asarray(LV[k], float).ravel(), np.full(8, 5. / (ps + 1)), 800); LV[k] = [tuple(p) for p in r.x.reshape(4, 2)]
            print('pass', ps, k, 'IoU %.4f' % (1 - r.fun), flush=True)
        rest = {n: v for n, v in allp(P, LV, HD).items() if n != 'stamen'}; mo = raster(rest.values(), proj); h0 = np.r_[S.HEAD0['a'], S.HEAD0['b'], S.HEAD0['w']]
        def Lh(x):
            if np.abs(x - h0).max() > 10 or x[4] < 6: return 2
            h = dict(HD, a=tuple(x[:2]), b=tuple(x[2:4]), w=x[4]); return 1 - iou(mo | raster([S.stamen(cam, S.STEM0, h)], proj), ref)
        r = nm(Lh, np.r_[HD['a'], HD['b'], HD['w']], np.full(5, 2.), 400); HD = dict(HD, a=[float(r.x[0]), float(r.x[1])], b=[float(r.x[2]), float(r.x[3])], w=float(r.x[4]))
        print('pass', ps, 'stamen IoU %.4f' % (1 - r.fun), flush=True)
    p = allp(P, LV, HD); m = raster(p.values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, petals={k: np.asarray(v, float).tolist() for k, v in P.items()},
               leaves={k: [[float(a), float(b)] for a, b in v] for k, v in LV.items()}, head=HD, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
