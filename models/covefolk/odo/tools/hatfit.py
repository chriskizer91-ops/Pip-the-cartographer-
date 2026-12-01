# Fit the hat (centre height / depth, tilt, brim radii, droop, crown radius / height) to the hat outlines of the front, side and back
# drawings: score = IoU over the pixels that are not drawn as some other part (the head and body may hide the hat). -> out/hat.json
import numpy as np, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
os.environ.setdefault('OD_H', '.02')
import importlib; SC = importlib.import_module('sculpt')
M = V.masks(); fg = M['fg']
VWS = [('f', 0., V.FCX, M['hat_f']), ('s', np.pi / 2, V.SCZ, M['hat_s']), ('b', np.pi, V.BCX, M['hat_b'])]
def proj(v, yaw, cx):
    c, s = np.cos(yaw), np.sin(yaw); x = v[:, 0] * c - v[:, 2] * s
    return cx + x * V.S, V.GY - v[:, 1] * V.S
def score(p, verbose=False):
    (hv, hf), _ = SC.hat_mesh(p); v, f, n = P.densify(hv, hf, .012); out = {}
    for k, yaw, cx, hm in VWS:
        u, w = proj(v, yaw, cx); m = np.zeros(fg.shape, bool); ui = np.clip(u.round().astype(int), 0, fg.shape[1] - 1); wi = np.clip(w.round().astype(int), 0, fg.shape[0] - 1)
        m[wi, ui] = True; m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3))
        care = ~(fg & ~hm); x0, x1 = V.VIEW_X[[0, 2, 4][['f', 's', 'b'].index(k)]]; sl = np.s_[:, x0:x1]
        a = m[sl] & care[sl]; b = hm[sl]; out[k] = (a & b).sum() / max(1, (a | b).sum())
    if verbose: print({k: round(float(x), 3) for k, x in out.items()})
    return float(np.mean(list(out.values())))
p = dict(cy=2.12, cz=-.12, tilt=.53, rx=.82, rz=.76, droop=.10, cr=.40, ch=.42)
best = score(p, True); steps = dict(cy=.04, cz=.04, tilt=.06, rx=.04, rz=.04, droop=.03, cr=.03, ch=.04)
for it in range(4):
    for k in p:
        for d in (-1, 1):
            for mul in (1, .5):
                q = dict(p); q[k] = p[k] + d * steps[k] * mul; sc = score(q)
                if sc > best: best, p = sc, q
    steps = {k: v * .6 for k, v in steps.items()}
    print('iter', it, round(best, 4), {k: round(v, 3) for k, v in p.items()}, flush=True)
score(p, True)
json.dump({'p': p, 'score': best}, open(V.D + 'out/hat.json', 'w'), indent=1)
