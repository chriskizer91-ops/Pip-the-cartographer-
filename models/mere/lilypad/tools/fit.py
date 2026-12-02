# Fit the lily pad's game shapes to the drawing (outline overlap, IoU), two steps:
#  1. the pad + the camera (pitch, scale, picture position; yaw held at 0 like the sheet's other drawings). The pad is taken as
#     round (1 m across): the drawn ellipse (353 x ~180 px) then says the camera looks about 30 deg down for this drawing.
#     Scored against the whole drawn outline with the flower's own area left out of the score (the pad there is hidden).
#  2. the flower: centre and petal tips start from hand traces on dbg/grid.png (each tip lifted at a guessed height), then the
#     tips (each within 8 cm of its trace), base rings and stamen crown (kept at least 10 cm up, where the drawn yellow stamen tops are) are fitted against the drawn flower alone (petals + stamens).
# Output: out/fit.json, dbg/fit.png
import numpy as np, json, sys, os, cv2
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
from fit_view import raster, iou, overlay
def nm(L, x0, sc, fev):
    init = np.vstack([x0] + [x0 + np.eye(len(x0))[i] * sc[i] for i in range(len(x0))])
    return minimize(L, x0, method='Nelder-Mead', options=dict(initial_simplex=init, maxfev=fev, xatol=1e-4, fatol=1e-6))
def main():
    rgb, fg, _ = V.sheet(); x0, y0, x1, y1 = V.REG; C, _ = V.classes(rgb); ref = fg[y0:y1, x0:x1]
    flw = (C['flower'] & fg)[y0:y1, x0:x1]; keep = ~ndi_dil(flw, 3)
    P = dict(S.P0); cam = dict(th=0., ph=np.radians(30.), s=353., u0=1238.5, v0=199.5 + 353 * .06 * np.cos(np.radians(30.)))
    def pc(x):
        c = dict(cam, ph=x[0], s=x[1], u0=x[2], v0=x[3]); q = dict(P, T=x[4], ax=x[5], az=x[6], a0=x[7], a1=x[8], rr=list(x[9:9 + S.K])); return c, q
    def L1(x):
        c, q = pc(x)
        if x[4] < .02 or np.any(x[9:] < .4) or np.any(x[9:] > .56): return 2
        top, side = S.pad(q); m = raster([top, side], V.make_proj(c)); return 1 - iou(m & keep, ref & keep)
    x = np.r_[cam['ph'], cam['s'], cam['u0'], cam['v0'], P['T'], P['ax'], P['az'], P['a0'], P['a1'], P['rr']]
    sc = np.r_[.05, 8, 3, 3, .01, .02, .02, .05, .05, np.full(S.K, .015)]
    cache = V.ME + 'out/fit_pad.json'
    if os.environ.get('PAD_CACHE') and os.path.exists(cache): x = np.array(json.load(open(cache)))
    else:
        for ps in range(3):
            r = nm(L1, x, sc / (ps + 1), 3000); x = r.x; print('pad pass', ps, 'IoU (flower area left out) %.4f' % (1 - r.fun), flush=True)
        json.dump(x.tolist(), open(cache, 'w'))
    cam, P = pc(x); proj = V.make_proj(cam); T = P['T']; cp, sp = np.cos(cam['ph']), np.sin(cam['ph'])
    def lift(u, v, y): return [(u - cam['u0']) / cam['s'], y, ((v - cam['v0']) / cam['s'] + y * cp) / sp]
    # hand traces on dbg/grid.png (sheet px) with a guessed height above the pad top: the stamen crown's middle, then the petal tips
    c = lift(1262, 152, T + .12); P.update(fx=c[0], fz=c[2], ch=.13, oq=.15, ib=.11, oph=np.radians(-30.), iph=np.radians(234.))
    OT = [(1366, 150, .05), (1335, 207, .03), (1220, 212, .03), (1162, 153, .05), (1192, 100, .12), (1325, 95, .12)]   # outer: 0, 60 .. 300 deg
    IT = [(1253, 80, .32), (1305, 112, .25), (1318, 165, .15), (1210, 168, .15), (1205, 115, .25)]                      # inner: 270, 342, 54, 126, 198 deg
    P['otip'] = [lift(u, v, T + h) for u, v, h in OT]; P['itip'] = [lift(u, v, T + h) for u, v, h in IT]
    t0 = np.r_[np.ravel(P['otip']), np.ravel(P['itip'])]
    keys = ['fx', 'fz', 'oq', 'ib', 'ch', 'oph', 'iph']
    def up(x): return dict(P, **dict(zip(keys, x[:7])), otip=x[7:25].reshape(6, 3).tolist(), itip=x[25:40].reshape(5, 3).tolist())
    def L2(x):
        q = up(x)
        if not (.05 < q['oq'] < .22 and .05 < q['ib'] < .18 and q['ch'] > .10) or np.abs(x[7:] - t0).max() > .08: return 2
        if min(t[1] for t in q['otip']) < T + .005 or min(t[1] for t in q['itip']) < T + q['ch'] + .02: return 2
        m = raster(S.flower(q), proj); return 1 - iou(m, flw)
    xs = np.r_[[P[k] for k in keys], t0]; scf = np.r_[.01, .01, .01, .01, .01, .1, .1, np.full(33, .015)]
    print('flower start IoU %.4f' % (1 - L2(xs)), flush=True)
    for ps in range(3):
        r = nm(L2, xs, scf / (ps + 1), 4000); xs = r.x; print('flower pass', ps, 'IoU (vs drawn flower) %.4f' % (1 - r.fun), flush=True)
    P = up(xs); p = S.build(P); m = raster(p.values(), proj); tot = iou(m, ref)
    out = dict(cam=cam, P={k: (np.asarray(v).tolist() if isinstance(v, (list, np.ndarray)) else float(v)) for k, v in P.items()}, iou=tot)
    json.dump(out, open(V.ME + 'out/fit.json', 'w'), indent=1)
    print('pitch %.1f deg, s %.1f px/m, thickness %.3f m; IoU all %.4f' % (np.degrees(cam['ph']), cam['s'], P['T'], tot))
    cv2.imwrite(V.ME + 'dbg/fit.png', cv2.cvtColor(overlay(m, ref, rgb), cv2.COLOR_RGB2BGR))
def ndi_dil(m, n):
    from scipy import ndimage as ndi; return ndi.binary_dilation(m, iterations=n)
if __name__ == '__main__': main()
