# Rolled map game shapes (low poly), placed through the K0 drawing's camera (bottom row FIRST; dbg/grid.png gives the sheet pixels).
# Frame of the drawing: the roll lies on the ground along x, its spiral end at -x (the end the camera sees), centred at x = 0, z = 0.
#   roll  : 8-sided tube resting on a flat face (16) + far end cap (6); end: the spiral end, a shallow cone dipping in (8)     30
#   band  : the teal ribbon wrapped round the roll, an 8-sided sleeve a little proud of the paper (16)                           16
#   knot  : faceted ball on the band's front: front apex fan (6) + middle belt (12); its open back is sunk inside the band        18
#   tails : two ribbon tails hanging down to the ground, then lying on it to their swallow-tail ends, a crease down the middle
#           (2 segments x 4, front + back: 16 each)                                                                             32
#                                                                                                                       total 96
import numpy as np
import views as V
F32 = np.float32
L = 0.70                                      # roll length (m), the card's size
K = 8; A0 = np.radians(22.5)                  # octagon with a flat face on the ground
# first guess of the drawing's camera (fit.py refines it with the roll's radius): yaw th < 0 (camera on the -x side), pitch ph
CAM0 = dict(th=np.radians(-52.), ph=np.radians(13.), s=640., u0=236., v0=800.)
R0 = 0.12
RUN = 0.24                                    # tails: length of the part lying on the ground (m)
# ribbon, measured on the sheet (dbg/grid.png): band along the axis (fraction of the length from the spiral end), knot centre and
# radius in picture pixels, tails: top (left, mid, right) just under the knot, bottom (outer corner, notch, inner corner) on the ground
RIB = dict(t0=.38, t1=.57, thick=1.07,
           knot=(276., 766., 28.),
           tailL=dict(top=[(244., 793.), (256., 797.), (268., 801.)], bot=[(201., 900.), (236., 882.), (261., 909.)]),
           tailR=dict(top=[(270., 799.), (283., 795.), (296., 789.)], bot=[(304., 890.), (320., 861.), (347., 871.)]))
def ring(x, r, yc):
    a = A0 + 2 * np.pi * np.arange(K) / K; return np.stack([np.full(K, x), yc + r * np.sin(a), r * np.cos(a)], 1)
def orient(v, f, want):
    """flip faces whose normal points against want (per face, (M, 3))"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * want).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return f
def tube_faces(o0, o1):
    F = []
    for j in range(K):
        a, b, c, d = o0 + j, o0 + (j + 1) % K, o1 + j, o1 + (j + 1) % K; F += [(a, c, b), (b, c, d)]
    return F
def roll(r):
    yc = r * np.cos(np.pi / K); a = ring(-L / 2, r, yc); b = ring(L / 2, r, yc); ctr = np.array([-L / 2 + .045, yc, 0.])
    v = np.vstack([a, b, ctr]); F = tube_faces(0, K) + [(2 * K, j, (j + 1) % K) for j in range(K)] + [(K, K + j, K + j + 1) for j in range(1, K - 1)]
    F = np.array(F); c = v[F].mean(1); want = np.stack([np.zeros(len(F)), c[:, 1] - yc, c[:, 2]], 1)
    want[2 * K:3 * K] = (-1, 0, 0); want[3 * K:] = (1, 0, 0); return v.astype(F32), orient(v, F, want)
def band(r, P=RIB):
    yc = r * np.cos(np.pi / K); rb = r * P['thick']; x0, x1 = -L / 2 + L * P['t0'], -L / 2 + L * P['t1']
    v = np.vstack([ring(x0, rb, yc), ring(x1, rb, yc)]); F = np.array(tube_faces(0, K)); c = v[F].mean(1)
    return v.astype(F32), orient(v, F, np.stack([np.zeros(len(F)), c[:, 1] - yc, c[:, 2]], 1))
def band_face(r, cam, u, v, P=RIB):
    """the band face seen at picture (u, v): (point on it, its outward normal)"""
    yc = r * np.cos(np.pi / K); rb = r * P['thick'] * np.cos(np.pi / K); best = None
    for j in range(K):
        a = A0 + 2 * np.pi * (j + .5) / K; n = np.array([0, np.sin(a), np.cos(a)]); d = n @ np.array([0, yc, 0]) + rb
        p = V.pic_on_plane(cam, u, v, n, d); _, _, dep = V.make_proj(cam)(p[None])
        if n @ V.cam_vectors(cam['th'], cam['ph'])[2] <= 0: continue
        q = p - np.array([0, yc, 0]); ang = np.arctan2(q[1], q[2]) % (2 * np.pi); lo = (A0 + 2 * np.pi * j / K) % (2 * np.pi)
        if (ang - lo) % (2 * np.pi) <= 2 * np.pi / K + 1e-6:
            if best is None or dep[0] > best[2]: best = (p, n, dep[0])
    return best[0], best[1]
def knot(r, cam, P=RIB):
    u, v, rp = P['knot']; R = rp / cam['s']; p, n = band_face(r, cam, u, v)
    # the picture point is the ball's centre: slide along the view ray to where the ball sits half out of the band face
    D = V.cam_vectors(cam['th'], cam['ph'])[2]; c = p + D * (.45 * R / max(n @ D, .3))
    e1 = np.cross(n, [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    ring_ = lambda off, rr, rot: np.array([c + n * off + rr * (np.cos(a) * e1 + np.sin(a) * e2) for a in rot + 2 * np.pi * np.arange(6) / 6])
    v_ = np.vstack([c + n * .95 * R, ring_(.3 * R, .95 * R, 0.), ring_(-.5 * R, .8 * R, np.pi / 6), c - n * .9 * R])
    F = [(0, 1 + j, 1 + (j + 1) % 6) for j in range(6)]
    for j in range(6):
        a, b, c2, d = 1 + j, 1 + (j + 1) % 6, 7 + j, 7 + (j + 1) % 6; F += [(a, c2, b), (b, c2, d)]
    F = np.array(F); cc = v_[F].mean(1)       # (its back is sunk inside the band: no back fan)
    return v_.astype(F32), orient(v_, F, cc - c), p, n
def tail(r, cam, T, kp, kn, thick=.005, crease=.005):
    """a ribbon tail: top three points just in front of the band face under the knot; it hangs down the roll's front to the ground
    (middle row, where the drawn tail line meets the ground just in front of the band) and lies on the ground to its swallow-tail end
    (bottom row: outer corner, notch, inner corner; the drawing's tips are seen past the roll's foot, so on this low camera they lie
    out on the ground). A crease runs down the middle (two facets per segment). Front faces + back faces (thick)."""
    top = [V.pic_on_plane(cam, u, v, kn, kn @ kp + thick + .002) for u, v in T['top']]
    gy = thick + .003; zf = r * RIB['thick'] + .012
    bot = [V.pic_on_plane(cam, u, v, [0, 1., 0], gy) for u, v in T['bot']]
    mid = []
    for (ut, vt), (ub, vb) in zip(T['top'], T['bot']):
        for f in np.linspace(0, 1, 201):
            p = V.pic_on_plane(cam, ut + (ub - ut) * f, vt + (vb - vt) * f, [0, 1., 0], gy)
            if p[2] >= zf: break
        mid.append(p)
    # the drawn tips lie ~0.45 m out on the ground (this low camera stretches anything below the roll's foot), which looks like long
    # streamers from every other side: the ground run is shortened to RUN metres (measured from the crease's foot), keeping its direction
    m1, b1 = np.array(mid), np.array(bot); k = min(1., RUN / np.linalg.norm(b1[1] - m1[1])); bot = list(m1[1] + (b1 - m1[1]) * k)
    v = np.array(top + mid + bot, np.float64)
    D = V.cam_vectors(cam['th'], cam['ph'])[2]
    def fn(a, b):
        n = np.cross(v[b + 1] - v[a + 1], v[a + 2] - v[a]); n /= np.linalg.norm(n); return n if n @ D > 0 else -n
    n1, n2 = fn(0, 3), fn(3, 6)
    v[1] += n1 * crease; v[4] += (n1 + n2) / 2 * crease * .8; v[7] += n2 * crease * .4      # the crease: two facets per segment
    q = [(0, 3, 1), (1, 3, 4), (1, 4, 2), (2, 4, 5)]
    F1 = orient(v, np.array(q), np.tile(n1, (4, 1))); F2 = orient(v, np.array(q) + 3, np.tile(n2, (4, 1))); F = np.vstack([F1, F2])
    off = np.vstack([np.tile(n1, (3, 1)), np.tile((n1 + n2) / np.linalg.norm(n1 + n2), (3, 1)), np.tile(n2, (3, 1))])
    vb = v - off * thick; Fb = F[:, ::-1] + 9
    return np.vstack([v, vb]).astype(F32), np.vstack([F, Fb])
def build(cam, r, P=RIB):
    rv, rf = roll(r); fan = np.zeros(len(rf), bool); fan[2 * K:3 * K] = True
    def compact(f):
        u, inv = np.unique(f, return_inverse=True); return rv[u], inv.reshape(-1, 3)
    out = {'roll': compact(rf[~fan]), 'end': compact(rf[fan]), 'band': band(r, P)}
    kv, kf, kc, kn = knot(r, cam, P); out['knot'] = (kv, kf)
    ta = [tail(r, cam, P[k], kc, kn) for k in ('tailL', 'tailR')]
    out['tails'] = (np.vstack([ta[0][0], ta[1][0]]), np.vstack([ta[0][1], ta[1][1] + len(ta[0][0])]))
    return out
NAMES = ('roll', 'end', 'band', 'knot', 'tails')
if __name__ == '__main__':
    p = build(CAM0, R0); print({n: len(x[1]) for n, x in p.items()}, sum(len(x[1]) for x in p.values()))
