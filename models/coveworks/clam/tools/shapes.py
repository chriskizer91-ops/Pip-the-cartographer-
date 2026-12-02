# Faceted game shapes of the giant clam (base at y = 0, facing +z, the hinge at the back -z, 1 unit = 1 m before scaling).
# The plan is a scalloped loop of N = 18 rim corners (uniform angle round an ellipse a x b; even corners = crests pushed out by amp,
# odd corners = valleys pulled in, corner 9 = the back valley at the hinge). Every ring of both shells is that loop scaled about the
# hinge's plan point H (so the ribs radiate from the hinge like a real shell's), at its own height:
#  lid    outside: lip L (f 1) -> outer band top C -> chamfer top D2 (2N: ridges at the rim corners, grooves between) -> dome ring D1 (2N)
#         -> umbo U (one point, high at the back); inside: lip L -> inner lip edge I -> inner ring J -> inner apex K
#  bottom outside: lip L' -> band bottom B1 -> chamfer bottom B2 -> base ring E (on the ground, no bottom face);
#         inside: lip L' -> inner lip edge I' -> bowl ring J' -> bowl bottom K'
#  pearl  an icosphere (80 facets) resting in the bowl
# parts(P) returns {'lid', 'bottom', 'pearl'}: (v, f, cls) with cls a class id per face (views.CLS: 0 pink, 1 cream, 2 dark, 3 pearl,
# 4 = inside pink: pink in the open drawing, the dark gap in the closed one). The lid is returned in its touching pose (angle 0);
# lid_pose(v, P, ang) turns it about the hinge (ang > 0 lifts the front).
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32; N = 18
P0 = dict(a=1.2, b=.75, amp=.05, hz=.8,
          yl=.42, hc=.17, fC=.99, hd2=.07, fD2=.86, hd1=.55, fD1=.5, rh=.025, yU=1.15, zU=-.45,
          fI=.88, hj=.2, fJ=.5, hk=.32, zK=-.3,
          hb1=.15, fB1=1.0, hb2=.05, fB2=.95, fE=.7, zE=-.1,
          fI2=.88, hj2=.2, fJ2=.5, hk2=.28, zK2=-.1,
          zp=-.05, rp=.33, dc=.05, do=1.6)
def rim(P):
    t = 2 * np.pi * np.arange(N) / N; s = np.where(np.arange(N) % 2 == 0, 1 + P['amp'], 1 - P['amp'])
    Hh = np.array([0, -P['b'] * P['hz']]); Q = np.stack([P['a'] * np.sin(t), P['b'] * np.cos(t)], 1)
    return Hh + (Q - Hh) * s[:, None], Hh
def ring(P, f, y, dbl=False, rh=0.0, about=None):
    R, Hh = rim(P)
    if dbl:      # 2N: rim corners (ridges, + rh up) and the midpoints between them (grooves, - rh down, pulled in a little)
        M = (R + np.roll(R, -1, 0)) / 2; Q = np.empty((2 * N, 2)); Q[0::2] = R; Q[1::2] = Hh + (M - Hh) * (1 - 1.2 * rh)
        yy = np.full(2 * N, y, np.float64); yy[0::2] += rh; yy[1::2] -= rh
    else: Q = R; yy = np.full(N, y, np.float64)
    if about is not None: Hh = np.array([0.0, about])
    Q = Hh + (Q - Hh) * f
    return np.stack([Q[:, 0], yy, Q[:, 1]], 1)
def band(a0, b0, n): return G.band(a0, b0, n)
def trans(d0, c0):
    """faces between a 2N ring (base d0) and an N ring (base c0)"""
    F = []
    for k in range(N):
        c, c1, d, dm, d1 = c0 + k, c0 + (k + 1) % N, d0 + 2 * k, d0 + 2 * k + 1, d0 + (2 * k + 2) % (2 * N)
        F += [(c, d, dm), (c, dm, c1), (c1, dm, d1)]
    return F
def hinge(P):
    R, Hh = rim(P); return np.array([0.0, P['yl'], R[N // 2, 1]])
def lid_pose(v, P, ang):
    h = hinge(P); c, s = np.cos(-ang), np.sin(-ang); v = np.asarray(v, np.float64) - h
    y = v[:, 1] * c - v[:, 2] * s; z = v[:, 1] * s + v[:, 2] * c; return np.stack([v[:, 0], y, z], 1) + h
def fan_pt(c, r0, n): return [(c, r0 + k, r0 + (k + 1) % n) for k in range(n)]
def orient(v, f, inside_fn):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    want = inside_fn(c); bad = (n * want).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def lid(P):
    yl = P['yl']; V = []; F = []; cls = []
    def add(r): o = len(V); V.extend(list(r)); return o
    L = add(ring(P, 1.0, yl)); C = add(ring(P, P['fC'], yl + P['hc'])); D2 = add(ring(P, P['fD2'], yl + P['hc'] + P['hd2'], True, P['rh']))
    D1 = add(ring(P, P['fD1'], yl + P['hd1'], True, P['rh'] * .8)); U = add([(0, P['yU'], P['zU'])])
    I = add(ring(P, P['fI'], yl)); J = add(ring(P, P['fJ'], yl + P['hj'])); K = add([(0, yl + P['hk'], P['zK'])])
    meta = []
    def put(ff, c, out, per, nst): F.extend(ff); cls.extend([c] * len(ff)); sides.extend([out] * len(ff)); b = len(set(m[0] for m in meta)) if meta else 0; meta.extend([(b, i // per, nst) for i in range(len(ff))])
    sides = []
    put(band(L, C, N), 1, 1, 2, N); put(trans(D2, C), 1, 1, 3, N); put(G.band(D2, D1, 2 * N), 0, 1, 2, 2 * N); put(fan_pt(U, D1, 2 * N), 0, 1, 1, 2 * N)
    put(band(L, I, N), 1, -1, 2, N); put(band(I, J, N), 4, -1, 2, N); put(fan_pt(K, J, N), 4, -1, 1, N)
    v = np.asarray(V, np.float64); f = np.asarray(F, np.int64); sd = np.asarray(sides)
    # outward: outside faces away from the inner surface (up / out), inside faces downward-in, toward the hollow
    Hh = rim(P)[1]; ctr = np.array([0, yl, Hh[1] * .4])
    def want(c):
        w = c - ctr; w[:, 1] = np.maximum(w[:, 1], 0) * 1.0 + .05; return w * sd[:, None]
    v, f = orient(v, f, want); lid.meta = np.asarray(meta); return v, f, np.asarray(cls)
def bottom(P):
    yl = P['yl']; V = []; F = []; cls = []; sides = []; meta = []
    def add(r): o = len(V); V.extend(list(r)); return o
    def put(ff, c, out, per, nst): F.extend(ff); cls.extend([c] * len(ff)); sides.extend([out] * len(ff)); b = len(set(m[0] for m in meta)) if meta else 0; meta.extend([(b, i // per, nst) for i in range(len(ff))])
    L = add(ring(P, 1.0, yl)); B1 = add(ring(P, P['fB1'], yl - P['hb1'])); B2 = add(ring(P, P['fB2'], yl - P['hb1'] - P['hb2'])); E = add(ring(P, P['fE'], 0.0, about=P['zE']))
    I = add(ring(P, P['fI2'], yl)); J = add(ring(P, P['fJ2'], yl - P['hj2'])); K = add([(0, yl - P['hk2'], P['zK2'])])
    put(band(L, B1, N), 1, 1, 2, N); put(band(B1, B2, N), 1, 1, 2, N); put(band(B2, E, N), 0, 1, 2, N)
    put(band(L, I, N), 1, -1, 2, N); put(band(I, J, N), 4, -1, 2, N); put(fan_pt(K, J, N), 4, -1, 1, N)
    v = np.asarray(V, np.float64); f = np.asarray(F, np.int64); sd = np.asarray(sides)
    Hh = rim(P)[1]; ctr = np.array([0, yl, Hh[1] * .4])
    def want(c):
        w = c - ctr; w[:, 1] = np.minimum(w[:, 1], 0) - .05; w = w * sd[:, None]
        top = sd < 0; w[top, 1] = np.abs(w[top, 1]) + .02          # inside / lip-top faces look up
        return w
    v, f = orient(v, f, want); bottom.meta = np.asarray(meta); return v, f, np.asarray(cls)
def icosphere(c, r):
    t = (1 + 5 ** .5) / 2
    V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], np.float64)
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = list(V / np.linalg.norm(V[0])); mid = {}; F2 = []
    def m(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: p = (V[a] + V[b]) / 2; V.append(p / np.linalg.norm(p)); mid[k] = len(V) - 1
        return mid[k]
    for a, b, cc in F:
        ab, bc, ca = m(a, b), m(b, cc), m(cc, a); F2 += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
    V = np.array(V); R = np.array([[np.cos(.3), 0, np.sin(.3)], [0, 1, 0], [-np.sin(.3), 0, np.cos(.3)]])   # turned so no pole faces the camera
    V = V @ R.T * r + np.asarray(c); return G.orient_out(V, F2, c)
def bowl_y(P, z, bot=None):
    """height of the bottom shell's inner surface on the centre line (x = 0) at depth z (the pearl rests on it)"""
    v, f, cls = bot if bot is not None else bottom(P); T = v[f[cls == 4]]; A, B, Cc = T[:, 0], T[:, 1], T[:, 2]
    d = (B[:, 2] - Cc[:, 2]) * (A[:, 0] - Cc[:, 0]) + (Cc[:, 0] - B[:, 0]) * (A[:, 2] - Cc[:, 2]); d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    l0 = ((B[:, 2] - Cc[:, 2]) * (0 - Cc[:, 0]) + (Cc[:, 0] - B[:, 0]) * (z - Cc[:, 2])) / d; l1 = ((Cc[:, 2] - A[:, 2]) * (0 - Cc[:, 0]) + (A[:, 0] - Cc[:, 0]) * (z - Cc[:, 2])) / d
    l2 = 1 - l0 - l1; inn = (np.minimum(np.minimum(l0, l1), l2) >= -1e-9)
    if not inn.any(): return P['yl'] - P['hk2']
    return float((l0 * A[:, 1] + l1 * B[:, 1] + l2 * Cc[:, 1])[inn].min())
def surf_y(v, f, x, z, low=True):
    """lowest (or highest) height of the faces f of v over the point (x, z)"""
    T = v[f]; A, B, Cc = T[:, 0], T[:, 1], T[:, 2]
    d = (B[:, 2] - Cc[:, 2]) * (A[:, 0] - Cc[:, 0]) + (Cc[:, 0] - B[:, 0]) * (A[:, 2] - Cc[:, 2]); d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    l0 = ((B[:, 2] - Cc[:, 2]) * (x - Cc[:, 0]) + (Cc[:, 0] - B[:, 0]) * (z - Cc[:, 2])) / d; l1 = ((Cc[:, 2] - A[:, 2]) * (x - Cc[:, 0]) + (A[:, 0] - Cc[:, 0]) * (z - Cc[:, 2])) / d
    l2 = 1 - l0 - l1; inn = np.minimum(np.minimum(l0, l1), l2) >= -1e-9
    if not inn.any(): return None
    y = (l0 * A[:, 1] + l1 * B[:, 1] + l2 * Cc[:, 1])[inn]; return float(y.min() if low else y.max())
def pearl_clear(P, p=None):
    """room between the pearl's top and the shut lid's inside, over the pearl (must stay > 0: the shut lid never cuts the pearl)"""
    p = p or parts(P); v, f, c = p['lid']; v = lid_pose(v, P, P['dc']); pv = p['pearl'][0]; top = pv[:, 1].max(); worst = 1e9
    for x, z in [(0, pv[:, 2].mean())] + [(pv[i, 0], pv[i, 2]) for i in np.argsort(-pv[:, 1])[:6]]:
        y = surf_y(v, f[c == 4], x, z)
        if y is not None: worst = min(worst, y - top)
    return worst
def pearl(P, bot=None):
    zp = P['zp']; r = P['rp']; yb = bowl_y(P, zp, bot)
    v, f = icosphere((0, yb + r * .97, zp), r); return v, f, np.full(len(f), 3)     # sunk 3% of its radius into the bowl: it rests, never floats
def parts(P):
    b = bottom(P); return {'lid': lid(P), 'bottom': b, 'pearl': pearl(P, b)}
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
if __name__ == '__main__':
    p = parts(P0)
    for k, (v, f, c) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f, c in p.values()), 'hinge', hinge(P0))
