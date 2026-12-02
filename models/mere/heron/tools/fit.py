# Heron statue camera + plinth fit. The plinth is two stacked stone boxes; their drawn corners (read off dbg/plinth.png, sheet pixels)
# give the drawing's camera (yaw th, pitch ph, px per metre s, picture position u0, v0 of the model origin = centre of the lower box's
# footprint on the ground) and the box sizes, by least squares. The overall size is then set by the bird (scale in sculpt.py).
# Output: out/cam.json (camera in drawing pixels and box sizes in "drawing metres" where s is fixed at 100 px per unit)
import numpy as np, json, sys, os
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(__file__))
import views as V
S0 = 100.0
# (box, corner) -> picture point.  box 0 = lower (W0, D0, height h0), box 1 = upper (W1, D1, H1, offset ox, oz, sitting on h0)
# corner: (sx, top?, sz) with sx = -1 left / +1 right (x), sz = +1 front (+z) / -1 back
PTS = [(1, (-1, 1, 1), (199.5, 898.0)), (1, (1, 1, 1), (277.0, 909.5)), (1, (1, 1, -1), (328.8, 898.0)),
       (1, (1, 0, 1), (277.0, 946.0)), (1, (-1, 0, 1), (199.5, 937.5)),
       (0, (-1, 1, 1), (173.8, 941.0)), (0, (1, 1, 1), (280.0, 948.8)), (0, (1, 0, 1), (280.0, 997.5)),
       (0, (1, 1, -1), (335.0, 936.0)), (0, (-1, 0, 1), (173.8, 982.5))]
def corner(q, box, c):
    th, ph, u0, v0, W0, D0, h0, W1, D1, H1, ox, oz = q; sx, top, sz = c
    if box == 0: return np.array([sx * W0 / 2, h0 * top, sz * D0 / 2])
    return np.array([ox + sx * W1 / 2, h0 + H1 * top, oz + sz * D1 / 2])
def res(q):
    cam = dict(th=q[0], ph=q[1], s=S0, u0=q[2], v0=q[3]); proj = V.make_proj(cam); r = []
    for box, c, (u, v) in PTS:
        pu, pv, _ = proj(corner(q, box, c)[None]); r += [pu[0] - u, pv[0] - v]
    return np.array(r)
def oz_of(q): return -abs(q[5] - q[8]) / 2 * np.tanh(q[11])     # the upper box stays on the lower one (set back at most to its back edge)
def res2(q):
    q = np.array(q); q[11] = oz_of(q); return res(q)
def main():
    q0 = np.array([np.radians(39), np.radians(12), 255, 997, 1.4, 1.0, .5, 1.0, .8, .38, 0, 1.])
    r = least_squares(res2, q0); q = r.x.copy(); q[11] = oz_of(q)
    print('rms px %.2f' % np.sqrt(np.mean(r.fun ** 2)), 'yaw %.1f pitch %.1f' % (np.degrees(q[0]), np.degrees(q[1])))
    keys = ['th', 'ph', 'u0', 'v0', 'W0', 'D0', 'h0', 'W1', 'D1', 'H1', 'ox', 'oz']
    d = {k: float(v) for k, v in zip(keys, q)}; d['s'] = S0; print({k: round(v, 3) for k, v in d.items()})
    os.makedirs(V.ME + 'out', exist_ok=True); json.dump(d, open(V.ME + 'out/cam.json', 'w'), indent=1)
if __name__ == '__main__': main()
