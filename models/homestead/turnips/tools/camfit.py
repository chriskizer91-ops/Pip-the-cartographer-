# First camera guess for the turnip bed from measured sheet pixels of the stone border (least squares), perspective camera, yaw 0:
# the front face's top and bottom edges, the outer front corners, the back edge and back corners (the drawn edges are a little rounded,
# so the middle and corner values are averaged). Unknowns: s, u0, v0, pitch, L, border height. The bed's width is the card's 2 m; its
# depth trades off against the pitch (2.0 m at 31 deg fits as well as 2.7 m at 22 deg, 1.2 px either way), so the card's square 2 x 2 m is kept.
import numpy as np, json, sys, os
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(__file__)); import views as V
W = 2.0
PTS = [((0, 'h', 'f'), (1315, 319)), ((0, 0, 'f'), (1315, 352)), ((-1, 'h', 'f'), (1133, 316)), ((1, 'h', 'f'), (1497, 316)),
       ((0, 'h', 'b'), (1315, 147)), ((-1, 'h', 'b'), (1160, 152)), ((1, 'h', 'b'), (1469, 152)),
       ((-1, 0, 'f'), (1134, 350)), ((1, 0, 'f'), (1496, 350))]
def pts3(dd, hb):
    out = []
    for (sx, y, zc), _ in PTS: out.append((sx * W / 2, hb if y == 'h' else 0.0, dd / 2 if zc == 'f' else -dd / 2))
    return np.array(out)
DD = 2.0
def res(q):
    s, u0, v0, ph, L, hb = q; dd = DD; cam = dict(th=0.0, ph=ph, s=s, u0=u0, v0=v0, L=L); u, v, _ = V.make_proj(cam)(pts3(dd, hb))
    tgt = np.array([p for _, p in PTS], float); return np.r_[u - tgt[:, 0], v - tgt[:, 1]]
r = least_squares(res, [170, 1315, 255, .4, 12, .2], diff_step=1e-3, bounds=([50, 1200, 100, .05, 2, .05], [500, 1400, 400, 1.4, 100, .6]))
s, u0, v0, ph, L, hb = r.x; dd = DD
print('s %.1f u0 %.1f v0 %.1f pitch %.1f deg L %.2f m depth %.2f m border %.3f m | rms %.2f px' % (s, u0, v0, np.degrees(ph), L, dd, hb, np.sqrt((r.fun ** 2).mean())))
print(np.round(r.fun.reshape(2, -1), 1))
json.dump(dict(cam=dict(th=0.0, ph=float(ph), s=float(s), u0=float(u0), v0=float(v0), L=float(L)), depth=float(dd), hb=float(hb)), open(V.ME + 'out/cam0.json', 'w'), indent=1)
