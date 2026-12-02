# Read the leaf places off the whole tower's two drawings (the drawn leaves' own pixels) -> vines.json for shapes.py.
# Vine 1 hangs from the ledge on the front face's left; vine 2 runs down the +x face near the front corner with the hibiscus on it,
# its leaves that the front drawing shows on the front face beside the corner are put there. Leaves are spaced like the drawn ones (~13 px).
import numpy as np, json, os, sys
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
rgb, fg, bg = V.sheet(); H, Sa, Vv = V.hsv(rgb)
leafm = fg & (H > 55) & (H < 170) & (Sa > .35) & (Vv > .28)
s = S.S_PX; UF, US, G0 = 367.0, 888.0, 1171.0
def hw_hd(y):
    if y > S.D['ledge'][2] - .05: return S.D['ledge'][0], S.D['ledge'][1]
    if y < S.D['cap'][3]: return S.D['cap'][0], S.D['cap'][1]
    return S.hd_at(y)
def centres(box, step=14):
    x0, y0, x1, y1 = box; m = leafm[y0:y1, x0:x1]; out = []
    for yy in range(0, m.shape[0] - step // 2, step):
        for xx in range(0, m.shape[1] - step // 2, step):
            c = m[yy:yy + step, xx:xx + step]
            if c.mean() > .4: ys, xs = np.nonzero(c); out.append((x0 + xx + xs.mean(), y0 + yy + ys.mean()))
    return np.array(out)
def stem_of(P, axis):
    """a stem from the top leaf down through the leaves: the mean position of the leaves in each 0.45 m height band"""
    ys = P[:, 1]; bands = np.arange(ys.max(), ys.min() - .45, -.45); C = []
    for b in bands:
        sel = (ys <= b + .25) & (ys > b - .25)
        if sel.any(): q = P[sel].mean(0); C.append(q)
    C = np.array(C)
    if axis == 'z': C[:, 2] -= .08
    else: C[:, 0] -= .08
    return C
v1 = []
for u, v in centres((236, 815, 338, 952)):
    X = (u - UF) / s; Y = (G0 - v) / s; hw, hd = hw_hd(Y); v1.append((X, Y, hd + .12) if X > -hw + .05 else (X, Y, hd - .15))
v2 = []
for u, v in centres((795, 822, 935, 1080)):
    Z = (US - u) / s; Y = (G0 - v) / s; hw, hd = hw_hd(Y); v2.append((hw + .12, Y, min(Z, hd - .05)))
v2f = []
for u, v in centres((405, 850, 515, 1045)):
    X = (u - UF) / s; Y = (G0 - v) / s; hw, hd = hw_hd(Y)
    if X < hw - .12: v2f.append((X, Y, hd + .12))
v1, v2, v2f = np.array(v1), np.array(v2), np.array(v2f)
# keep the flower's spot free of leaves
fc = np.array((S.D['shaft0'][0] + .2, 3.9, .3))
v2 = v2[np.linalg.norm(v2 - fc, axis=1) > .3]
J = {'vines': [{'leaves': v1.round(3).tolist(), 'n': [-.15, 0, 1], 'stem': stem_of(v1, 'z').round(3).tolist()},
               {'leaves': v2.round(3).tolist(), 'n': [1, 0, .1], 'stem': stem_of(v2, 'x').round(3).tolist()},
               {'leaves': v2f.round(3).tolist(), 'n': [.2, 0, 1], 'stem': []}],
     'flowers': [[fc.round(3).tolist(), [.75, 0, .66], .56]]}
json.dump(J, open(os.path.join(os.path.dirname(__file__), 'vines.json'), 'w'), indent=0)
print('leaves', len(v1), len(v2), len(v2f))
