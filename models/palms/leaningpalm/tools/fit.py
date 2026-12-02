# Fit the leaning palm's picture traces to the drawn outline (outline overlap, IoU), part by part with the rest held:
#  trunk : per ring a shift across the trunk (px) and its half width (the foot ring keeps its centre on the ground)
#  fronds: their 5 spine points (each within 30 px of the hand trace), upper / lower half widths and notch depths
# The camera and coconuts are measured (shapes.py) and held. Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2, copy
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def rings_from(x, R0):
    sp = np.array([(u, v) for u, v, _ in R0], float); T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([T[:, 1], -T[:, 0]], 1); out = []
    for i, (u, v, hw) in enumerate(R0):
        sh = x[2 * i] if i else 0.; c = sp[i] + N[i] * sh; out.append((float(c[0]), float(c[1]), float(x[2 * i + 1])))
    return out
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; ref = fg[y0:y1, x0:x1]; cam = S.cam_of(); proj = V.make_proj(cam)
    FR = copy.deepcopy(S.FRONDS0); P0 = copy.deepcopy(S.FRONDS0); R0 = list(S.RINGS0); RG = list(S.RINGS0)
    def parts(fr, rg): return S.build(cam, fr, rg)
    p = parts(FR, RG); print('start IoU %.4f' % iou(raster(p.values(), proj), ref))
    def pack(d): return np.r_[np.asarray(d['sp'], float).ravel(), d['wu'], d['wl'], d['qu'], d['ql']]
    def unpack(d, x):
        e = dict(d); e['sp'] = [tuple(q) for q in x[:10].reshape(5, 2)]; e['wu'], e['wl'], e['qu'], e['ql'] = x[10:14]; return e
    backs = {src: k for k, (src, _) in S.BACK.items()}
    for ps in range(2):
        # trunk
        others = {n: v for n, v in parts(FR, RG).items() if n != 'trunk'}; mo = raster(others.values(), proj)
        xr = np.array([q for (u, v, hw) in RG for q in (0., hw)]); xr0 = xr.copy()
        def LT(x):
            if np.abs(x[0::2]).max() > 15 or (x[1::2] < 6).any(): return 2
            return 1 - iou(mo | raster([S.trunk(cam, rings_from(x, RG))], proj), ref)
        init = np.vstack([xr] + [xr + np.eye(len(xr))[i] * 3 for i in range(len(xr))])
        r = minimize(LT, xr, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=1500, xatol=1e-2, fatol=1e-6))
        RG = rings_from(r.x, RG); print('pass', ps, 'trunk IoU %.4f' % (1 - r.fun), flush=True)
        for k in FR:
            bk = backs.get(k)
            others = {n: v for n, v in parts(FR, RG).items() if n != k and n != bk}
            mo = raster(others.values(), proj); sp0 = np.asarray(P0[k]['sp'], float)
            def L(x):
                e = unpack(FR[k], x); sp = np.asarray(e['sp'])
                if np.abs(sp - sp0).max() > 30 or not (4 < e['wu'] < 60 and 4 < e['wl'] < 60 and .2 < e['qu'] < .8 and .2 < e['ql'] < .8): return 2
                v, f, t = S.frond(cam, e); m = mo | raster([(v, f)], proj)
                if bk:
                    tmp = {k: (v, f, t)}; m = m | raster([S.back_copy(tmp, cam, bk)[:2]], proj)
                return 1 - iou(m, ref)
            x0_ = pack(FR[k]); sc = np.r_[np.full(10, 6. / (ps + 1)), 3, 3, .1, .1]
            init = np.vstack([x0_] + [x0_ + np.eye(14)[i] * sc[i] for i in range(14)])
            r = minimize(L, x0_, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=900, xatol=1e-3, fatol=1e-6))
            FR[k] = unpack(FR[k], r.x); print('pass', ps, k, 'IoU %.4f' % (1 - r.fun), flush=True)
    p = parts(FR, RG); m = raster(p.values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, rings=[list(q) for q in RG],
               fronds={k: dict(dz=d['dz'], sp=[[float(a), float(b)] for a, b in d['sp']], wu=float(d['wu']), wl=float(d['wl']), qu=float(d['qu']), ql=float(d['ql'])) for k, d in FR.items()}, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1); print('IoU all %.4f' % tot)
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main()
