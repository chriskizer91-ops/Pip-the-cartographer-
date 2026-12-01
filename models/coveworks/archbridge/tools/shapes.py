# Stone arch footbridge game shapes, measured from the one three-quarter drawing (K2 sheet, top row middle) through its fitted camera.
# Model frame (see views.py): span along z (the drawing's left end, with the steps, is +z), the drawn arch face is +x, base y = 0,
# arch crown at z = 0, deck centred on x = 0. Every part: (name, kind, piece, v, f) with faces wound outward.
# kind = which drawn colours may paint it (paint.py), piece = the game piece it is baked into (body, grass).
# The posts are placed once in 3D from the drawing: the centre of each drawn post top is carried back through the camera onto its
# railing line (x = +-(W/2 - inset)), which gives the post's z and top height; it stands on the deck below. Rails join the posts.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G, views as V
F32 = np.float32
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, skip=()):
    Vv = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32)
    FC = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, q in FC.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(Vv, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def rbox(cx, cz, hx, hz, y0, y1, rot, skip=('-y',), top_tilt=(0., 0.)):
    """box standing on y0, centre (cx, cz), half sizes hx (along its own x) and hz, turned by rot (radians, about y, +x toward -z);
    top_tilt: (dy per metre along its own x, along its own z) for a slightly sloping top"""
    c, s = np.cos(rot), np.sin(rot); V_ = []
    for sx in (-1, 1):
        for yy in (0, 1):
            for sz in (-1, 1):
                lx, lz = sx * hx, sz * hz; y = y0 if yy == 0 else y1 + top_tilt[0] * lx + top_tilt[1] * lz
                V_.append((cx + lx * c + lz * s, y, cz - lx * s + lz * c))
    Vv = np.array(V_, F32)
    FC = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, q in FC.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(Vv, F, Vv.mean(0))
def earclip(P):
    P = np.asarray(P, np.float64); idx = list(range(len(P))); T = []
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sg = 1 if area > 0 else -1
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 4000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(P[i0], P[i1], P[i2]) * sg <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                if (cross(P[i0], P[i1], P[j]) * sg >= 0 and cross(P[i1], P[i2], P[j]) * sg >= 0 and cross(P[i2], P[i0], P[j]) * sg >= 0): ok = False; break
            if ok: T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def prism_x(poly, x0, x1, caps=True):
    """extrude a simple polygon given in (z, y) across x from x0 to x1"""
    P = np.asarray(poly, np.float64); n = len(P)
    Vv = [(x0, p[1], p[0]) for p in P] + [(x1, p[1], p[0]) for p in P]; F = []; want = []
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sg = 1 if area > 0 else -1
    for i in range(n):
        j = (i + 1) % n; F += quad(i, j, n + j, n + i); e = P[j] - P[i]; nn = np.array([e[1], -e[0]]) * sg
        w3 = np.array((0, nn[1], nn[0])); want += [w3, w3]
    Vv = np.array(Vv, F32); F = np.array(F, np.int64); want = np.array(want)
    nf = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]]); bad = (nf * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    if caps:
        T = np.array(earclip(P), np.int64)
        _, Fa = G.orient_dir(Vv, T, (-1, 0, 0)); _, Fb = G.orient_dir(Vv, T + n, (1, 0, 0)); F = np.vstack([F, Fa, Fb])
    return Vv, F
def beam(a, b, w, t, up=(0, 1., 0), ends=True):
    """box from a to b: width w across (perpendicular to up), thickness t along up"""
    a, b, up = (np.asarray(x, np.float64) for x in (a, b, up)); d = b - a; L = np.linalg.norm(d); d /= L
    s = np.cross(up, d); s /= np.linalg.norm(s); u = np.cross(d, s); c = (a + b) / 2; ex, ey, ez = d * L / 2, s * w / 2, u * t / 2
    Vv = np.array([c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], F32)
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    if not ends: Q = Q[2:]
    F = []
    for q in Q: F += quad(*q)
    return G.orient_out(Vv, F, c)

# ------------------------------------------------------------------ the drawing's post tops (sheet pixels, centre of the top face)
POSTS_BACK = [(512, 124), (611, 76), (703.5, 59), (797.5, 64), (901, 96)]
POSTS_FRONT = [(574, 166), (653, 126), (743.6, 103), (833.6, 108)]
STUB = (915, 139)
# the drawn foot of each post (sheet row where the post meets the deck): pins the deck curve and the camera's pitch
FOOT_BACK = [196, 130.7, 108, 113.6, 139]
FOOT_FRONT = [236, 180.5, 150.7, 156]                      # the front rail's short curled end post at the right end
# ------------------------------------------------------------------ shape parameters (metres; fitted in fit.py)
Q0 = dict(W=1.55, b=2.1, h=1.55, ys=0.0, yc=2.0, k=.085, kR=.085, zd=0.0, zL=3.3, zR=-3.4, ring=.4,
          sd=.8, sdrop=.15, sef=.1, seb=.1,                                  # the landing at the deck's left end (depth, drop below the deck end, overhang front / back)
          fx=1.25, fz=2.95, fhx=.42, fhz=.5, fy=.45, frot=.25,                          # the low loose block in front of the left foot
          rx=.95, rz=-3.6, rhx=.6, rhz=.55, ry=1.25, rrot=.5,                 # right end: the tall block at the front corner
          r2x=1.25, r2z=-2.95, r2hx=.55, r2hz=.5, r2y=.55,                    # right end: the low front block
          r3x=.3, r3z=-4.2, r3hx=.7, r3hz=.6, r3y=.85,                        # right end: the block behind the grass
          pw=.34, pin=.2, rail=.24, rw=.14, rh=.16, bow=.06)
def cam_of(c): return V.make_proj(c)
def post_from_pic(c, u, v, x):
    """picture point (centre of a post top) + its x -> (z, y) of the post top"""
    th, ph, s, u0, v0 = c['th'], c['ph'], c['s'], c['u0'], c['v0']
    z = (x * np.cos(th) - (u - u0) / s) / np.sin(th)
    y = ((v0 - v) / s + x * np.sin(th) * np.sin(ph) + z * np.cos(th) * np.sin(ph)) / np.cos(ph)
    return z, y
def deck_y(q, z):
    """deck top height along the span (a gentle curve, highest at the crown z = 0)"""
    z = np.asarray(z, np.float64) - q['zd']; return q['yc'] - np.where(z > 0, q['k'], q['kR']) * z ** 2
def intrados(q, n=12):
    """arch underside (z, y) from the right foot to the left foot (half-ellipse on vertical feet of height ys)"""
    a = np.linspace(np.pi, 0, n + 1); return np.stack([q['b'] * np.cos(a), q['ys'] + q['h'] * np.sin(a)], 1)
# voussoir joints of the drawn front ring: angle round the arch (0 = left foot, pi = right foot), measured from the dark mortar lines
JOINTS = [0.0, .23, .416, .634, .805, .968, 1.147, 1.334, 1.52, 1.722, 1.886, 2.08, 2.29, 2.476, 2.624, 2.77, 2.904, np.pi]
def ring_stones(q, joints):
    """the ring: per stone a polygon in (z, y) (inner arc, outer arc clipped under the deck) and which polygon edges are the underside
    and the deck top; plus the outer boundary points on the left / right (from the foot up to where the ring meets the deck)"""
    b, h, T = q['b'], q['h'], q['ring']
    def inner(t): return np.array((b * np.cos(t), h * np.sin(t)))
    def outer(t):
        p0 = inner(t); p1 = np.array(((b + T) * np.cos(t), (h + T) * np.sin(t)))
        if p1[1] <= deck_y(q, p1[0]) - .03: return p1, False
        lo, hi = 0.0, 1.0
        for _ in range(30):
            m = (lo + hi) / 2; p = p0 + (p1 - p0) * m
            if p[1] < deck_y(q, p[0]) - .0: lo = m
            else: hi = m
        return p0 + (p1 - p0) * lo, True
    stones = []; outs = []
    for i in range(len(joints) - 1):
        t0, t1 = joints[i], joints[i + 1]; tm = (t0 + t1) / 2
        o0, c0 = outer(t0); om, cm = outer(tm); o1, c1 = outer(t1)
        poly = [inner(t0), inner(tm), inner(t1), o1, om, o0]
        if i == 0: poly[0] = np.array((poly[0][0], 0.0)); poly[5] = np.array((poly[5][0], 0.0))
        if i == len(joints) - 2: poly[2] = np.array((poly[2][0], 0.0)); poly[3] = np.array((poly[3][0], 0.0))
        under = {0, 1}; top = set()
        if c1 and cm: top.add(3)
        if cm and c0: top.add(4)
        stones.append(([tuple(p) for p in poly], dict(under=under, top=top))); outs.append([(o0, c0), (om, cm), (o1, c1)])
    # left boundary: from the left foot up to the first point on the deck; right: from the right foot up
    seq = []
    for trip in outs:
        for k, (p, c) in enumerate(trip):
            if k == 0 and seq: continue
            seq.append((p, c))
    left = []
    for p, c in seq:
        left.append(p)
        if c: break
    right = []
    for p, c in seq[::-1]:
        right.append(p)
        if c: break
    left[0] = np.array((left[0][0], 0.0)); right[0] = np.array((right[0][0], 0.0))
    return dict(stones=stones, left=left, right=right)
def build(q, c, detail=True):
    """all parts: list of (name, kind, piece, v, f)"""
    out = []
    def add(name, kind, piece, vf):
        if isinstance(vf, list): vf = G.merge(vf)
        out.append((name, kind, piece, np.asarray(vf[0], F32), np.asarray(vf[1], np.int64)))
    W = q['W']; hw = W / 2
    # ---------------- the arch: a ring of whole voussoir stones (joints where the drawing has them) under the deck, and the two
    # spandrel / abutment masses either side (deck top curve, solid down to the ground beyond the ring)
    T = q['ring']; pr = 0.0
    ring = ring_stones(q, JOINTS if detail else JOINTS[::2] + [JOINTS[-1]])
    for side, pts in (('L', ring['left']), ('R', ring['right'])):
        if side == 'L':
            zc = pts[-1][0]; zs = np.linspace(zc, q['zL'], 9 if detail else 5)[1:]
            poly = [(q['b'] + T, 0.0)] + [tuple(p) for p in pts[1:]] + [(z, float(deck_y(q, z))) for z in zs] + [(q['zL'], 0.0)]
        else:
            zc = pts[-1][0]; zs = np.linspace(q['zR'], zc, 9 if detail else 5)[:-1]
            poly = [(-q['b'] - T, 0.0), (q['zR'], 0.0)] + [(z, float(deck_y(q, z))) for z in zs] + [tuple(p) for p in pts[::-1][:-1]]
        add('span' + side, 'stone', 'body', prism_x(poly, -hw, hw))
    vs = []
    for poly, top in ring['stones']:
        vv, ff = prism_x(poly, -hw - pr, hw + pr)
        # keep the front, back, underside and deck-top faces; the joints and the faces against the spandrels are inside
        n = len(poly); keep = []
        for fi, (a, b_, c_) in enumerate(ff):
            if fi >= 2 * n: keep.append(fi); continue
            e = fi // 2
            if e in top['under'] or e in top['top']: keep.append(fi)
        vs.append((vv, ff[keep]))
    add('voussoirs', 'stone', 'body', vs)
    # ---------------- left end: the step under the deck end and the wide landing (its end face turned toward the camera)
    yl = float(deck_y(q, q['zL'])) - q['sdrop']
    xa, xb = -hw - q['seb'], hw + q['sef']; cuts = [xa, xa + (xb - xa) * .29, xa + (xb - xa) * .71, xb]     # the three drawn end blocks
    add('landing', 'stone', 'body', [box(cuts[i], cuts[i + 1], 0, yl, q['zL'] - .05, q['zL'] + q['sd'], skip=('-y',)) for i in range(3)])
    add('frontblock', 'stone', 'body', rbox(q['fx'], q['fz'], q['fhx'], q['fhz'], 0, q['fy'], q['frot']))
    # ---------------- right end
    add('rblock', 'stone', 'body', rbox(q['rx'], q['rz'], q['rhx'], q['rhz'], 0, q['ry'], q['rrot']))
    add('rlow', 'stone', 'body', rbox(q['r2x'], q['r2z'], q['r2hx'], q['r2hz'], 0, q['r2y'], q['rrot']))
    add('rback', 'stone', 'body', rbox(q['r3x'], q['r3z'], q['r3hx'], q['r3hz'], 0, q['r3y'], q['rrot']))
    # ---------------- posts (placed from the drawing) and rails
    pw = q['pw']; xi = hw - q['pin']; posts = {}
    for side, lst, x in (('b', POSTS_BACK, -xi), ('f', POSTS_FRONT + [STUB], xi)):
        pl = []
        for i, (u, v) in enumerate(lst):
            z, yt = post_from_pic(c, u, v, x); yb = deck_y(q, np.clip(z, q['zR'], q['zL'])) - .05
            pl.append((x, z, yb, yt))
        posts[side] = pl
    pv = []
    for side in 'bf':
        for i, (x, z, yb, yt) in enumerate(posts[side]):
            stub = side == 'f' and i == len(posts[side]) - 1
            w2 = pw / 2 * (.8 if stub else 1)
            pv.append(box(x - w2, x + w2, yb, yt, z - w2, z + w2, skip=('-y',)))
    add('posts', 'wood', 'body', pv)
    rv = []
    for side in 'bf':
        pl = posts[side]
        for i in range(len(pl) - 1):
            x, za, _, ya = pl[i]; _, zb, _, yb = pl[i + 1]
            A = np.array((x, ya - q['rail'], za)); B = np.array((x, yb - q['rail'], zb))
            if side == 'f' and i == len(pl) - 2: B[1] = yb - .1           # the rail runs down into the curled end post
            M = (A + B) / 2 + np.array((0, q['bow'], 0))
            rv.append(beam(A, M, q['rw'], q['rh'], up=(0, 1, 0), ends=False)); rv.append(beam(M, B, q['rw'], q['rh'], up=(0, 1, 0), ends=False))
    add('rails', 'wood', 'body', rv)
    return out, posts
def foot_err(q, c):
    """picture rows (px) between each drawn post foot and the model's deck under that post"""
    pr = V.make_proj(c); xi = q['W'] / 2 - q['pin']; e = []
    for lst, feet, x in ((POSTS_BACK, FOOT_BACK, -xi), (POSTS_FRONT, FOOT_FRONT, xi)):
        for (u, v), vf in zip(lst, feet):
            z, yt = post_from_pic(c, u, v, x); yb = deck_y(q, z)
            # the lowest drawn point of the foot is the post's nearest bottom corner
            cr = np.array([[x + q['pw'] / 2, yb, z + q['pw'] / 2]]); _, vv, _ = pr(cr); e.append(float(vv[0]) - vf)
    return np.array(e)
