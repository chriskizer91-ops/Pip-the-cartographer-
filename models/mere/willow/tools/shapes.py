# Weeping willow game shapes (low poly, built from picture traces of the K4 wetland kit drawing, top row left).
#  clumps cA..cE : the five drooping crowns of the drawing. Each is an umbrella: a low dome cap (apex -> half ring -> rim) and a
#                  hanging curtain of M faceted frond strips round the rim (rim -> mid ring -> notch ring -> one pointed tip per
#                  strip, tips of varied length, so the bottom edge is saw-toothed like the drawn frond tips).  8 M triangles.
#  inner  iA..   : a second, shorter curtain inside the front crowns (the darker fronds seen between the outer tips).  3 M triangles.
#  trunk         : a 7-sided twisted, leaning tube on 7 rings with a lobed root flare at the foot, open at both ends.
#  limbs l1..l5  : 4-sided boughs from the trunk top up into the underside of each crown (the drawing shows the two side stubs).
#  foot          : two leafy bushes (a star of leaf points + a few upright blades), two pink five-petal flowers (placed once, as
#                  drawn) and two faceted rocks.
# Every part is (v, f, t): t = wind-sway weight 0..1 (crown apex 0, rim .2, frond tips 1; trunk, limbs and foot 0).
import numpy as np
import views as V
F32 = np.float32
NS = 7
# camera of the drawing (orthographic, yaw 0 = looking at the front +z). Pitch: the kit's usual ~15 deg (no ground ellipse to measure;
# the coconut palm on the K1 kit measured 15). u0 / v0 = picture position of the trunk foot centre, s = px per metre.
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=46.0, u0=290.0, v0=322.0)
# trunk rings: picture row of the ring centre, half width (px), centre column (px)
RINGS0 = [(322, 46, 290), (300, 40, 288), (268, 33, 287), (236, 29, 293), (206, 28, 300), (172, 25, 305), (125, 20, 306)]
ROOTS = np.array([1.18, .9, 1.12, .88, 1.15, .92, 1.0])     # root lobes on the foot ring
TWIST = .55                                                    # radians the trunk facets turn from foot to top
# crowns: apex picture point (u, v), depth z (m, + toward viewer), rim radius R, cap drop hc, curtain length L (m), M strips, phase
CLUMPS0 = {
    'cA': dict(u=195., v=70., z=-.3, R=1.2, hc=1.0, L=3.5, M=12, ph=0.),
    'cB': dict(u=295., v=24., z=-1.6, R=1.2, hc=1.0, L=2.6, M=10, ph=0.),
    'cC': dict(u=235., v=92., z=1.3, R=1.15, hc=1.1, L=2.4, M=12, ph=0.),
    'cD': dict(u=358., v=42., z=.5, R=1.45, hc=1.3, L=3.0, M=14, ph=0.),
    'cE': dict(u=436., v=95., z=-.8, R=1.0, hc=1.0, L=3.3, M=12, ph=0.),
}
INNER = {'iA': ('cA', 8), 'iC': ('cC', 8), 'iD': ('cD', 9), 'iE': ('cE', 8)}
FLARE = .10
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_axis(cam, u, v, z=0.0):
    """point at picture (u, v) on the plane z = const"""
    ph, s, u0, v0 = cam['ph'], cam['s'], cam['u0'], cam['v0']
    x = (u - u0) / s; y = ((v0 - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def orient(v, f, inside_fn):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ins = np.array([inside_fn(x) for x in c]); bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def tube(rings_c, rings_r, n, twist=0., lobes=None):
    P = []
    for i, (c, r) in enumerate(zip(rings_c, rings_r)):
        th = 2 * np.pi * np.arange(n) / n + twist * i / max(1, len(rings_c) - 1)
        rr = r * (lobes if (lobes is not None and i == 0) else 1)
        P += list(np.asarray(c) + np.stack([rr * np.sin(th), np.zeros(n), rr * np.cos(th)], 1))
    F = []
    for i in range(len(rings_c) - 1):
        a0, b0 = i * n, (i + 1) * n
        for k in range(n):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % n, b0 + k, b0 + (k + 1) % n; F += [(a, b1, a1), (a, b, b1)]
    return np.array(P), np.array(F)
def trunk(cam, rings=RINGS0):
    C = [lift_axis(cam, uc, v) for v, hw, uc in rings]; R = [hw / cam['s'] / np.cos(np.pi / NS) ** 0 for v, hw, uc in rings]
    P, F = tube(C, R, NS, TWIST, ROOTS)
    Cn = np.array(C)
    def inside(x):
        i = np.argmin(np.abs(Cn[:, 1] - x[1])); return np.r_[Cn[i, 0], x[1], Cn[i, 2]]
    v, f = orient(P, F, inside); return v, f, np.zeros(len(v), F32)
def tip_len(M, seed):
    rng = np.random.RandomState(seed); return .74 + .3 * rng.rand(M)
def col_len(d, seed):
    """per-strip length factors (fitted to the drawn tips; the default is a fixed varied pattern)"""
    if d.get('c') is not None: return np.asarray(d['c'], float)
    return tip_len(int(d['M']), seed)
def clump(cam, d, seed=0):
    A = lift_axis(cam, d['u'], d['v'], d['z']); M = int(d['M']); R, hc, L = d['R'], d['hc'], d['L']; fl = d.get('fl', FLARE)
    c = col_len(d, seed); b = .5 * (c + np.roll(c, 1))          # strip k lies between boundaries k and k+1; boundary k joins strips k-1, k
    th = 2 * np.pi * np.arange(M) / M + d['ph']; tc = th + np.pi / M
    ring = lambda rho, y, a: A + np.stack([rho * np.sin(a), y, rho * np.cos(a)], 1)
    V_ = [A[None], ring(.55 * R, np.full(M, -.28 * hc), th), ring(R, np.full(M, -hc), th),
          ring(R * (1 + fl), -hc - .42 * L * b, th), ring(R * (1 + .8 * fl), -hc - .68 * L * b, th),
          ring(R * (1 + .55 * fl), -hc - L * c, tc)]
    t = [0.] + [.05] * M + [.2] * M + [.55] * M + [.78] * M + [1.] * M
    V_ = np.concatenate(V_); F = []
    r1, rm, mi, no, tp = 1, 1 + M, 1 + 2 * M, 1 + 3 * M, 1 + 4 * M
    for k in range(M):
        k1 = (k + 1) % M
        F.append((0, r1 + k, r1 + k1))
        for a0, b0 in ((r1, rm), (rm, mi), (mi, no)):
            F += [(a0 + k, b0 + k, b0 + k1), (a0 + k, b0 + k1, a0 + k1)]
        F.append((no + k, tp + k, no + k1))
    v, f = orient(V_, F, lambda x: np.r_[A[0], x[1], A[2]]); return v, f, np.array(t, F32)
def inner(cam, d, M, seed=0):
    """a shorter curtain hanging from under the cap at 0.7 R (strips: top ring -> notch ring -> tip)"""
    A = lift_axis(cam, d['u'], d['v'], d['z']); R, hc, L = d['R'], d['hc'], d['L']; tl = tip_len(M, seed + 50)
    th = 2 * np.pi * np.arange(M) / M + d['ph'] + np.pi / (2 * M); tc = th + np.pi / M
    ring = lambda rho, y, a: A + np.stack([rho * np.sin(a), np.full(len(a), y), rho * np.cos(a)], 1)
    V_ = np.concatenate([ring(.75 * R, -.6 * hc, th), ring(.82 * R, -hc - .55 * L, th), ring(.8 * R, -hc - .55 * L - .4 * L * tl, tc)])
    t = np.r_[np.full(M, .12), np.full(M, .7), np.full(M, 1.)]; F = []
    for k in range(M):
        k1 = (k + 1) % M; F += [(k, M + k, M + k1), (k, M + k1, k1), (M + k, 2 * M + k, M + k1)]
    v, f = orient(V_, F, lambda x: np.r_[A[0], x[1], A[2]]); return v, f, t.astype(F32)
def limb(pts, r0, r1, n=4):
    pts = [np.asarray(p, float) for p in pts]; P = []; nseg = len(pts) - 1
    for i, c in enumerate(pts):
        d = pts[min(i + 1, nseg)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d)
        a = np.cross(d, [0, 0, 1.]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1., 0, 0]); b = np.cross(d, a)
        r = r0 + (r1 - r0) * i / nseg; th = 2 * np.pi * np.arange(n) / n + np.pi / 4
        P += list(c + r * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b))
    F = []
    for i in range(nseg):
        for k in range(n):
            a, a1, b, b1 = i * n + k, i * n + (k + 1) % n, (i + 1) * n + k, (i + 1) * n + (k + 1) % n; F += [(a, b1, a1), (a, b, b1)]
    P = np.array(P); seg = np.array(pts)
    def inside(x):
        j = np.argmin(np.linalg.norm(seg - x, axis=1)); return seg[j]
    v, f = orient(P, F, inside); return v, f, np.zeros(len(v), F32)
def under(cam, d, k=.75):
    """the point under a crown's apex where its bough enters"""
    return lift_axis(cam, d['u'], d['v'], d['z']) - np.array([0, k * d['hc'], 0])
def limbs(cam, clumps):
    top = lift_axis(cam, 306, 140); out = {}
    out['l1'] = limb([lift_axis(cam, 296, 196), lift_axis(cam, 266, 184, .1), under(cam, clumps['cC'])], .3, .12)       # left stub -> front-left crown
    out['l2'] = limb([top, under(cam, clumps['cA'])], .16, .09)
    out['l3'] = limb([top, under(cam, clumps['cB'])], .16, .09)
    out['l4'] = limb([lift_axis(cam, 314, 200), lift_axis(cam, 348, 190, .05), under(cam, clumps['cE'])], .3, .12)      # right stub -> right crown
    out['l5'] = limb([top, under(cam, clumps['cD'])], .16, .09)
    return out
def bush(cam, base, rb, hb, K, ups, seed):
    """leaf star: apex, K notches, K leaf tips spread out and down to the ground; plus upright leaf blades (u, v pic, len m)"""
    c = np.asarray(base, float); rng = np.random.RandomState(seed); th = 2 * np.pi * (np.arange(K) + .3 * rng.rand(K)) / K
    apex = c + [0, hb, 0]; notch = c + np.stack([.45 * rb * np.sin(th), np.full(K, .62 * hb), .45 * rb * np.cos(th)], 1)
    tc = th + np.pi / K; tip = c + np.stack([rb * (.9 + .2 * rng.rand(K)) * np.sin(tc), (.22 + .15 * rng.rand(K)) * hb, .6 * rb * np.cos(tc)], 1)
    V_ = [apex[None], notch, tip]; F = []
    for k in range(K):
        k1 = (k + 1) % K; F += [(0, 1 + k, 1 + K + k), (0, 1 + K + k, 1 + k1)]
    v0, f0 = orient(np.concatenate(V_), F, lambda x: c - [0, .5, 0])
    V_ = [v0]; F_ = [f0]; off = len(v0)
    for (a, ln, w) in ups:     # upright blades: azimuth, length, width -> diamond base / left / tip / right (2 triangles)
        a = np.radians(a); out = np.array([np.sin(a), 0, np.cos(a)]); side = np.array([np.cos(a), 0, -np.sin(a)])
        b0 = c + out * .25 * rb + [0, .3 * hb, 0]; tp = b0 + out * .45 * ln + [0, ln, 0]; md = b0 + (tp - b0) * .45
        q = np.array([b0, md + side * w, tp, md - side * w]); V_.append(q); F_.append(np.array([(0, 1, 2), (0, 2, 3)]) + off); off += 4
    v = np.concatenate(V_).astype(F32); return v, np.concatenate(F_), np.zeros(len(v), F32)
def flower(c, r, nrm):
    """five rounded petals: a fifteen-point ring (notch, shoulder, shoulder per petal) round a raised centre, facing nrm (15 triangles)"""
    c = np.asarray(c, float); n = np.asarray(nrm, float); n /= np.linalg.norm(n); a = np.cross(n, [0, 1., 0]); a /= np.linalg.norm(a); b = np.cross(a, n)
    k = np.arange(15); th = 2 * np.pi * (k // 3) / 5 + np.pi / 2 + np.array([-.5, -.2, .2])[k % 3] * 2 * np.pi / 5
    rr = np.where(k % 3 == 0, .42 * r, r)
    P = [c + n * .08 * r] + list(c + rr[:, None] * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) - n[None] * .12 * r * (rr[:, None] / r))
    F = [(0, 1 + i, 1 + (i + 1) % 15) for i in range(15)]; v, f = orient(P, F, lambda x: c - n); return v, f, np.zeros(len(v), F32)
def rock(c, rx, ry, rz, rot, seed):
    """faceted boulder: 6-sided base ring on the ground, 6-sided upper ring turned 30 deg, top point (18 triangles)"""
    c = np.asarray(c, float); rng = np.random.RandomState(seed); th = 2 * np.pi * np.arange(6) / 6 + rot
    j = 1 + .15 * (rng.rand(6) - .5)
    r0 = c + np.stack([rx * j * np.sin(th), np.zeros(6), rz * j * np.cos(th)], 1)
    r1 = c + np.stack([.8 * rx * np.sin(th + np.pi / 6), np.full(6, .62 * ry), .8 * rz * np.cos(th + np.pi / 6)], 1)
    P = np.concatenate([r0, r1, (c + [.1 * rx, ry, 0])[None]]); F = []
    for k in range(6):
        k1 = (k + 1) % 6; F += [(k, 6 + k, k1), (k1, 6 + k, 6 + k1), (12, 6 + k1, 6 + k)]
    v, f = orient(P, F, lambda x: c + [0, .3 * ry, 0]); return v, f, np.zeros(len(v), F32)
def ground(cam, u, v_, h=0.):
    """the point on the ground y = h seen at picture (u, v)"""
    ph, s = cam['ph'], cam['s']; z = (v_ - cam['v0'] + s * h * np.cos(ph)) / (s * np.sin(ph)); return np.array([(u - cam['u0']) / s, h, z])
# foot items: bushes (base picture point on the ground, star radius rb, height hb, upright blades (azimuth deg, length, width)),
# flowers (picture centre, radius px, depth in front of the bush base), rocks (ground picture point, radii, depth back)
FOOT0 = {
    'bushL': dict(u=242., v=334., rb=.8, hb=.7, ups=[(-60, 1.0, .14), (-45, .75, .12), (50, .7, .12), (80, .6, .12), (110, .6, .12), (-100, .6, .12)], K=8, seed=3),
    'bushR': dict(u=360., v=332., rb=.95, hb=.9, ups=[(-45, 1.25, .15), (45, 1.4, .16), (60, 1.1, .14), (95, .9, .13), (-80, .8, .13), (-110, .7, .13), (125, .7, .13)], K=9, seed=4),
}
def foot(cam, fp=FOOT0):
    out = {}; s = cam['s']; B = {}
    for k, d in fp.items():
        B[k] = ground(cam, d['u'], d['v']); out[k] = bush(cam, B[k], d['rb'], d['hb'], int(d['K']), [tuple(x) for x in d['ups']], int(d['seed']))
    out['flowL'] = flower(lift_axis(cam, 237.5, 312.5, B['bushL'][2] + .4), 16. / s, [0, .45, 1])
    out['flowR'] = flower(lift_axis(cam, 356., 290., B['bushR'][2] + .45), 21. / s, [-.1, .35, 1])
    rl = ground(cam, 204, 333); rr = ground(cam, 388, 330)
    out['rockL'] = rock(rl - [0, 0, .25], .45, .55, .4, .3, 5)
    out['rockR'] = rock(rr - [0, 0, .35], .35, .5, .35, .1, 6)
    return out
def build(cam=None, clumps=CLUMPS0, rings=RINGS0, with_foot=True, fp=None):
    cam = cam_of(cam); out = {'trunk': trunk(cam, rings)}
    for i, (k, d) in enumerate(clumps.items()): out[k] = clump(cam, d, i)
    for k, (src, M) in INNER.items(): out[k] = inner(cam, clumps[src], M, list(clumps).index(src))
    out.update(limbs(cam, clumps))
    if with_foot: out.update(foot(cam, fp or FOOT0))
    return out
def mirror_pairs(M):
    """crown strips: strip k's mirror partner (front <-> back through the crown's axis) and the vertex mirror map"""
    M = int(M); part = (M // 2 - 1 - np.arange(M)) % M
    vb = (M // 2 - np.arange(M)) % M
    mv = np.r_[0, *[1 + i * M + vb for i in range(4)], 1 + 4 * M + part]
    return part, mv
TWO = lambda n: n[0] in 'cibf'          # two-sided parts (crowns, inner curtains, bushes, flowers)
