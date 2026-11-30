# Fit each spike (position on the shell, lean, size) so its outline matches the orange spikes drawn in the front, side and top views.
# Spikes come in mirrored pairs; the seam spikes sit on the centre line. Result: out/spikes.json (read by sculpt.py).
import numpy as np, cv2, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, sculpt as SC, paint as PT
rgb, fg, bg, C = V.sheet(); Hh, Ss, Vv = V.CL.hsv(rgb)
art = fg & (Hh >= 10) & (Hh < 42) & (Ss > .86) & (Vv > .5)
art = ndi.binary_fill_holes(ndi.binary_closing(art, iterations=2))
lim = np.zeros_like(art); lim[:309, 60:760] = True; lim[480:814, 60:760] = True; lim[470:1024, 780:1536] = True; art &= lim
d = np.load(V.ME + 'out/dense.npz'); sv = np.concatenate([d['shell_v'], d['belly_v'], d['head_v']])
VW = {k: (dd, fn) for k, dd, fn, pr, rg in PT.VIEWS if k != 'sideM'}
WT = {'front': 1.0, 'side': 1.0, 'top': .7}
shz = {}
for k, (dd, fn) in VW.items():
    u, v, dep = fn(sv); shz[k] = PT.zbuf(u, v, dep, art.shape, 2)
spike_mesh = SC.spike_mesh
def raster(v, f, view):
    dd, fn = VW[view]; u, vv, dep = fn(v); m = np.zeros(art.shape, np.uint8)
    for tri in f:
        cv2.fillPoly(m, [np.stack([u[tri], vv[tri]], 1).round().astype(np.int32)], 1)
    m = m.astype(bool); ys, xs = np.nonzero(m)
    if not len(ys): return m
    # visible where the spike is nearer than the shell: compare against the spike's apex/base depth range (small parts)
    dmax = dep.max(); occl = shz[view][ys, xs] > dmax + .005; m[ys[occl], xs[occl]] = False
    return m
def score(masks):
    s = 0.
    for view, m in masks.items():
        a = art[m].sum(); b = m.sum() - a; s += WT[view] * (a - .55 * b)
    return s
def evaluate(prm, pair):
    (v, f), p = spike_mesh(prm)
    if p[1] < SC.lip(p[0], p[2]) + .12: return -1e9
    masks = {k: raster(v, f, k) for k in VW}
    if pair:
        (v2, f2), _ = spike_mesh(prm, True); masks['front'] |= raster(v2, f2, 'front'); masks['top'] |= raster(v2, f2, 'top')
    return score(masks)
# where the views disagree: R1 follows the top view's back corners, R6 the front and side views' upper outline
START = {'R1': (148, 31), 'R6': (48, 56)}; LIMITS = {'R1': (6, 6), 'R6': (5, 5)}
def fit(prm, pair, claimed, name=''):
    p0 = list(prm); prm = list(prm); best = evaluate(prm, pair); steps = [6., 4., .15, .15, .06]
    for it in range(80):
        imp = False
        for i in range(5):
            if i in (0, 2) and not pair: continue        # seam spikes stay on the seam and lean only fore/aft
            for sg in (1, -1):
                q = list(prm); q[i] += sg * steps[i]; q[4] = float(np.clip(q[4], .85, 1.2)); q[2] = float(np.clip(q[2], -.6, .6)); q[3] = float(np.clip(q[3], -.6, .6))
                lim = LIMITS.get(name, (25, 14))
                if abs(q[0] - p0[0]) > lim[0] or abs(q[1] - p0[1]) > lim[1]: continue
                sc = evaluate(q, pair)
                if sc > best + 1e-6: best, prm, imp = sc, q, True
        if not imp:
            steps = [s * .6 for s in steps]
            if steps[0] < .5: break
    return prm, best
if __name__ == '__main__':
    out = []; claimed = np.zeros_like(art)
    for nm, az, el, sc in SC.SPIKES:
        if nm.startswith('L'): continue
        pair = nm.startswith('R'); az, el = START.get(nm, (az, el)); p0 = [az, el, 0., 0., sc]
        s0 = evaluate(p0, pair); prm, s1 = fit(p0, pair, claimed, nm)
        print('%-3s start az %6.1f el %5.1f score %7.0f  ->  az %6.1f el %5.1f lean %5.2f %5.2f size %.2f score %7.0f' % (nm, az, el, s0, prm[0], prm[1], prm[2], prm[3], prm[4], s1), flush=True)
        out.append([nm] + [round(float(x), 3) for x in prm])
        # this spike's art pixels are now taken: the next spikes are not rewarded for covering them
        (v, f), _ = spike_mesh(prm); taken = raster(v, f, 'front') | raster(v, f, 'side') | raster(v, f, 'top')
        if pair: (v2, f2), _ = spike_mesh(prm, True); taken |= raster(v2, f2, 'front') | raster(v2, f2, 'top')
        art &= ~ndi.binary_dilation(taken, iterations=2)
    json.dump(out, open(V.ME + 'out/spikes.json', 'w'))
