# Pip's map cottage: game shapes measured from the four drawings of H2_pip_s_map_cottage.png (front, side, back, three-quarter).
# Model frame: the round house's centre at x = z = 0, base y = 0, front (door + big map window) facing +z, 1 unit = 1 m (57 px per metre
# on the sheet: the drawn wall is 400 px = 7 m across). Angles th go round from +z (th = 0, the front) towards +x (th = 90 deg, the
# side with the laundry post): a point on the wall is (R sin th, y, R cos th).
# Every part: (name, kind, piece, v, f) with faces wound outward. kind = which drawn colours may paint it (paint.py), piece = the game
# piece it is baked into (body = everything that stays still, door = the hinged round door).
import numpy as np, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
from prims import quad, box, beam, prism, earclip, ngon_prism, quad_panel, leaf, frame_box
F32 = np.float32
S_PX = 57.0
R = 3.5                                   # wall radius
TH_L, TH_R = np.radians(-62), np.radians(73)      # the flat front: door facet from TH_L to 0, window facet from 0 to TH_R (chords)
def wall_xz(th, r=R): return np.array((r * np.sin(th), r * np.cos(th)))
def eave_h(th):
    """height of the thatch eave's bottom at angle th: raised over the door and window at the front, a little at the back"""
    c = np.cos(th); return 3.32 + P['efront'] * np.clip(c, 0, 1) ** 1.2 + P['eback'] * np.clip(-c, 0, 1) ** 2.5
P = dict(efront=.93, eback=.7, er=4.15)
def plan():
    """the wall's plan polygon (x, z), counter-clockwise seen from above, starting at the front crease"""
    pts = [wall_xz(0.0), wall_xz(TH_R)]
    a0, a1 = TH_R, 2 * np.pi + TH_L; n = 15
    for k in range(1, n): pts.append(wall_xz(a0 + (a1 - a0) * k / n))
    pts.append(wall_xz(TH_L)); return np.array(pts)
def ring_pts(r, y, N, phase=0.0, yfun=None):
    th = phase + 2 * np.pi * np.arange(N) / N
    ys = np.full(N, y) if yfun is None else yfun(th)
    return np.stack([r * np.sin(th), ys, r * np.cos(th)], 1), th
def lathe(rings, closed_top=False, closed_bot=False):
    """rings = list of (N, 3) arrays with equal N (or N and 2N mixed: a zigzag ring of 2N next to a ring of N)"""
    V = np.concatenate(rings).astype(F32); F = []; o = [0]
    for r in rings: o.append(o[-1] + len(r))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]; na, nb = len(a), len(b); A, B = o[i], o[i + 1]
        if na == nb: F += G.band(A, B, na)
        elif na == 2 * nb:      # zigzag a (tips at even, notches at odd) below plain b
            for k in range(nb):
                F += [(A + 2 * k, A + 2 * k + 1, B + k), (A + 2 * k + 1, A + (2 * k + 2) % na, B + (k + 1) % nb), (A + 2 * k + 1, B + (k + 1) % nb, B + k)]
        elif nb == 2 * na:
            for k in range(na):
                F += [(B + 2 * k, B + 2 * k + 1, A + k), (B + 2 * k + 1, B + (2 * k + 2) % nb, A + (k + 1) % na), (B + 2 * k + 1, A + (k + 1) % na, A + k)]
    F = np.array(F, np.int64)
    if closed_top:
        c = len(V); V = np.vstack([V, rings[-1].mean(0, keepdims=True)]); F = np.vstack([F, [(c, o[-2] + k, o[-2] + (k + 1) % len(rings[-1])) for k in range(len(rings[-1]))]])
    # orient: away from the axis (or up for the cap)
    cen = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    out = cen.copy(); out[:, 1] = 0; out[:, 0] *= 1; out[:, 2] *= 1
    ref = np.where(np.linalg.norm(out, axis=1, keepdims=True) < 1e-3, np.array([[0, 1., 0]]), out)
    return V, F, n, ref
def roof_skirt(r0, y0fun, r1, y1fun, rings, N, tuft=.28, lip=.42, phase=0.0, under=True, under_r=None):
    """a thatch tier: zigzag fringe (tips at r0, notches higher) -> lip top -> the rings above; plus its underside back to under_r"""
    th2 = phase + np.pi * np.arange(2 * N) / N
    tip = np.stack([r0 * np.sin(th2), y0fun(th2) + np.where(np.arange(2 * N) % 2, tuft, 0), r0 * np.cos(th2)], 1)
    tip[1::2, [0, 2]] *= .97
    th = phase + 2 * np.pi * np.arange(N) / N + np.pi / N
    lipr = np.stack([(r0 - .12) * np.sin(th), y0fun(th) + lip, (r0 - .12) * np.cos(th)], 1)
    up = [lipr] + [np.stack([r * np.sin(th), yf(th), r * np.cos(th)], 1) for r, yf in rings]
    allr = [tip] + up
    V = np.concatenate(allr).astype(np.float64); F = []; o = np.cumsum([0] + [len(a) for a in allr])
    for k in range(N):      # fringe: tips 2k, 2k+1 (notch), 2k+2 under lip k (lip ring is offset half a step: lip k sits over notch 2k+1)
        A = o[0]; B = o[1]
        F += [(A + 2 * k, A + 2 * k + 1, B + k), (A + 2 * k + 1, A + (2 * k + 2) % (2 * N), B + k)]
        F += [(A + (2 * k + 2) % (2 * N), B + (k + 1) % N, B + k)]
    for i in range(1, len(allr) - 1): F += G.band(o[i], o[i + 1], N)
    F = np.array(F, np.int64)
    if under:
        ur = under_r if under_r is not None else r0 - .9
        und = np.stack([ur * np.sin(th), y0fun(th) + .32, ur * np.cos(th)], 1); b0 = len(V); V = np.vstack([V, und]); Fu = []
        for k in range(N):
            A = o[0]; Fu += [(A + 2 * k + 1, A + 2 * k, b0 + k), (A + (2 * k + 2) % (2 * N), A + 2 * k + 1, b0 + k), (b0 + (k + 1) % N, A + (2 * k + 2) % (2 * N), b0 + k)]
        Fu = np.array(Fu, np.int64)
    V = V.astype(F32)
    cen = V[F].mean(1); out = cen.copy(); out[:, 1] = (cen[:, 1] - 0) * .0 + 1.0; out[:, [0, 2]] = cen[:, [0, 2]]
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nrm * out).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    if under:
        cen = V[Fu].mean(1); nrm = np.cross(V[Fu[:, 1]] - V[Fu[:, 0]], V[Fu[:, 2]] - V[Fu[:, 0]]); bad = nrm[:, 1] > 0; Fu[bad] = Fu[bad][:, ::-1]
        return (V, F), (V, Fu)
    return (V, F), None
# ---------------------------------------------------------------- the flat front: two facets (chords of the round wall)
class Facet:
    """a vertical flat wall face between plan points pa (left in the front drawing) and pb (right). Shapes on it are given in the
    FRONT DRAWING's coordinates: xf = front-view x in metres, y = height, off = metres out from the face along its normal."""
    def __init__(s, pa, pb):
        s.pa, s.pb = np.asarray(pa, np.float64), np.asarray(pb, np.float64); d = s.pb - s.pa; s.t2 = d / np.linalg.norm(d)
        s.n2 = np.array((-s.t2[1], s.t2[0]))
        if s.n2 @ ((s.pa + s.pb) / 2) < 0: s.n2 = -s.n2
        s.n = np.array((s.n2[0], 0, s.n2[1])); s.t = np.array((s.t2[0], 0, s.t2[1]))
    def lift(s, xf, y, off=0.0):
        xf = np.asarray(xf, np.float64); y = np.asarray(y, np.float64); k = (xf - s.pa[0]) / (s.pb[0] - s.pa[0])
        p = s.pa[None] + np.atleast_1d(k)[:, None] * (s.pb - s.pa)[None] + np.atleast_1d(off)[:, None] * s.n2[None]
        return np.stack([p[:, 0], np.broadcast_to(y, p[:, 0].shape), p[:, 1]], 1)
    def box(s, x0, x1, y0, y1, o0, o1, skip_back=True):
        C = []
        for xx in (x0, x1):
            for yy in (y0, y1):
                for oo in (o0, o1): C.append(s.lift(xx, yy, oo)[0])
        V = np.array(C, F32); FC = {'x0': (0, 1, 3, 2), 'x1': (4, 6, 7, 5), 'y0': (0, 4, 5, 1), 'y1': (2, 3, 7, 6), 'o0': (0, 2, 6, 4), 'o1': (1, 5, 7, 3)}
        F = []
        for k, q in FC.items():
            if skip_back and k == 'o0': continue
            F += quad(*q)
        return G.orient_out(V, F, V.mean(0))
    def band(s, inner, outer, o0, o1, ends=True):
        """a stone/wood band along an open 2D curve: inner and outer edge (same count, (xf, y)), from off o0 to o1: front face,
        both edges' sides, and the end caps"""
        inner = np.asarray(inner); outer = np.asarray(outer); n = len(inner)
        V = np.concatenate([s.lift(inner[:, 0], inner[:, 1], o1), s.lift(outer[:, 0], outer[:, 1], o1),
                            s.lift(inner[:, 0], inner[:, 1], o0), s.lift(outer[:, 0], outer[:, 1], o0)]).astype(F32)
        F = []; W = []
        mid = (inner + outer) / 2; mid3 = s.lift(mid[:, 0], mid[:, 1], (o0 + o1) / 2)
        for k in range(n - 1):
            F += quad(k, k + 1, n + k + 1, n + k); W += [s.n, s.n]                       # front
            ci = (s.lift(*((inner[k] + inner[k + 1]) / 2), (o0 + o1) / 2)[0]); cm = (mid3[k] + mid3[k + 1]) / 2
            F += quad(k, k + 1, 2 * n + k + 1, 2 * n + k); W += [ci - cm] * 2             # inner side (facing the opening)
            co = (s.lift(*((outer[k] + outer[k + 1]) / 2), (o0 + o1) / 2)[0])
            F += quad(n + k, n + k + 1, 3 * n + k + 1, 3 * n + k); W += [co - cm] * 2     # outer side
        if ends:
            for k, nb in ((0, 1), (n - 1, n - 2)):
                F += quad(k, n + k, 3 * n + k, 2 * n + k); W += [mid3[k] - mid3[nb]] * 2
        F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]; return V, F
    def panel(s, outline, off, flip=False):
        """a flat polygon (front-drawing coords) on the face at off, facing out (or in)"""
        T = earclip(outline); V = s.lift(np.asarray(outline)[:, 0], np.asarray(outline)[:, 1], off).astype(F32)
        return G.orient_dir(V, T, -s.n if flip else s.n)
FA = Facet(wall_xz(TH_L), wall_xz(0.0))       # door facet (left in the front drawing)
FB = Facet(wall_xz(0.0), wall_xz(TH_R))       # big map window facet (right)
def arch_curve(cx, hw, yc, hy, ybot, nb=9, hwb=None):
    """open outline of a round-topped opening (front-drawing coords): up the left side from ybot, over the half-ellipse top, down"""
    hwb = hw if hwb is None else hwb
    L = [(cx - hwb, ybot)] + [(cx - hw, yc)]
    for k in range(1, nb): a = np.pi - np.pi * k / nb; L.append((cx + hw * np.cos(a), yc + hy * np.sin(a)))
    L += [(cx + hw, yc), (cx + hwb, ybot)]
    return np.array(L)
# window (front drawing): wooden frame outer edge 422..577 px, top 212 px, sill 350 px; stone arch 403..593 px, top 198 px
WIN = dict(cx=1.49, hw=1.36, yc=2.59, hy=1.36, ys=1.53, ohw=1.66, ohy=1.6, depth=2.2)
DOOR = dict(cx=-1.59, hw=.98, hwb=.9, yc=1.9, hy=1.18, yb=.62, ohw=1.49, ohy=1.79, oyb=.3)
def wall_parts():
    """the stone wall: door facet, window facet (with the opening cut), the round rest; its top follows the eave inside the thatch"""
    top = lambda th: eave_h(th) + .45
    parts = []
    pl = plan(); n = len(pl); th_of = np.arctan2(pl[:, 0], pl[:, 1]); tp = top(th_of)
    # round part: from the window facet's right end (index 1) round the back to the door facet's left end (index n-1)
    V = []; F = []
    idx = list(range(1, n))
    for i in idx: V += [(pl[i][0], 0.0, pl[i][1]), (pl[i][0], tp[i], pl[i][1])]
    for k in range(len(idx) - 1): F += quad(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)
    parts.append(G.orient_out(np.array(V, F32), F, np.zeros(3)))
    # door facet: plain (the door sits on it)
    xa, xb = FA.pa[0], FA.pb[0]; ya, yb = top(TH_L), top(0.0)
    parts.append(FA.panel([(xa, 0), (xb, 0), (xb, yb), (xa, ya)], 0.0))
    # window facet: four pieces round the opening
    xa, xb = FB.pa[0], FB.pb[0]; ya, yb = top(0.0), top(TH_R); W = WIN
    tf = lambda x: ya + (yb - ya) * (x - xa) / (xb - xa)
    w0, w1 = W['cx'] - W['hw'], W['cx'] + W['hw']
    parts.append(FB.panel([(xa, 0), (xb, 0), (xb, W['ys']), (xa, W['ys'])], 0.0))
    parts.append(FB.panel([(xa, W['ys']), (w0, W['ys']), (w0, tf(w0)), (xa, ya)], 0.0))
    parts.append(FB.panel([(w1, W['ys']), (xb, W['ys']), (xb, yb), (w1, tf(w1))], 0.0))
    arc = arch_curve(W['cx'], W['hw'], W['yc'], W['hy'], W['ys'])[1:-1]       # springline left .. over .. springline right
    parts.append(FB.panel(list(arc) + [(w1, tf(w1)), (w0, tf(w0))], 0.0))
    return G.merge(parts)
def facet_tube_pts(F, pts2):
    return F.lift(pts2[:, 0], pts2[:, 1], 0.0)
def cyl(a, b, r, N=6, caps=(False, True)):
    """N-sided tube from a to b, radius r"""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64); d = b - a; d /= np.linalg.norm(d)
    e1 = np.cross(d, (0, 0, 1.)) if abs(d[2]) < .9 else np.cross(d, (1., 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
    th = 2 * np.pi * np.arange(N) / N; ring = [r * (np.cos(t) * e1 + np.sin(t) * e2) for t in th]
    V = [a + q for q in ring] + [b + q for q in ring]; F = []
    for k in range(N): j = (k + 1) % N; F += quad(k, j, N + j, N + k)
    V = np.array(V); cen = np.repeat(np.stack([a, b]).mean(0)[None], len(F), 0)
    v_, f_ = G.orient_out(V, F, (a + b) / 2)
    caps_f = []
    if caps[1]: caps_f.append(G.orient_dir(V, [(N, N + k, N + k + 1) for k in range(1, N - 1)], d))
    if caps[0]: caps_f.append(G.orient_dir(V, [(0, k, k + 1) for k in range(1, N - 1)], -d))
    return G.merge([(v_, f_)] + caps_f)
def frustum(c, r0, r1, y0, y1, N=4, phase=np.pi / 4, top=True):
    th = phase + 2 * np.pi * np.arange(N) / N
    V = [(c[0] + r0 * np.sin(t), y0, c[1] + r0 * np.cos(t)) for t in th] + [(c[0] + r1 * np.sin(t), y1, c[1] + r1 * np.cos(t)) for t in th]
    F = []
    for k in range(N): j = (k + 1) % N; F += quad(k, j, N + j, N + k)
    V = np.array(V, F32); v_, f_ = G.orient_out(V, F, (c[0], (y0 + y1) / 2, c[1]))
    if top and r1 > 0:
        return G.merge([(v_, f_), G.orient_dir(V, [(N, N + k, N + k + 1) for k in range(1, N - 1)], (0, 1, 0))])
    return v_, f_
def rock(c, w, d, h, rng, rot=0.0):
    """a faceted boulder: two rings (base, shoulder) and a top"""
    N = 6; th = rot + 2 * np.pi * np.arange(N) / N; j = rng.uniform(.85, 1.1, N)
    base = [(c[0] + w * np.cos(t) * q, 0.0, c[1] + d * np.sin(t) * q) for t, q in zip(th, j)]
    sh = [(c[0] + w * .8 * np.cos(t + .3) * q, h * .62, c[1] + d * .8 * np.sin(t + .3) * q) for t, q in zip(th, j)]
    tp = [(c[0] + w * .35 * np.cos(t) , h, c[1] + d * .35 * np.sin(t)) for t in th[::2]]
    V = np.array(base + sh + tp, F32); F = []
    for k in range(N): F += [(k, (k + 1) % N, N + k), ((k + 1) % N, N + (k + 1) % N, N + k)]
    for k in range(3):
        a, b = 2 * k, (2 * k + 1); c2 = (2 * k + 2) % N
        F += [(N + a, N + b, 2 * N + k), (N + b, N + c2, 2 * N + (k + 1) % 3), (N + b, 2 * N + (k + 1) % 3, 2 * N + k)]
    F += [(2 * N, 2 * N + 1, 2 * N + 2)]
    return G.orient_out(V, F, (c[0], h * .3, c[1]))
def frond(base, d, L, h, w, rng, droop=.5):
    """one fern frond: base -> arching mid -> drooping tip, a folded blade (6 triangles); sway grows to the tip"""
    base = np.asarray(base, np.float64); d = np.asarray(d, np.float64); d /= np.linalg.norm(d); up = np.array((0, 1., 0)); s = np.cross(up, d)
    m = base + d * L * .5 + up * h; t = base + d * L + up * h * (1 - droop)
    q1 = base + d * L * .22 + up * h * .55; q3 = base + d * L * .78 + up * h * (1 - droop * .4)
    V = [base, q1 + s * w * .7, q1 - s * w * .7, m + s * w + up * w * .2, m - s * w + up * w * .2, m + up * w * .35, q3 + s * w * .6, q3 - s * w * .6, t]
    F = [(0, 1, 5), (0, 5, 2), (1, 3, 5), (2, 5, 4), (3, 6, 5), (4, 5, 7), (5, 6, 8), (5, 8, 7)]
    V = np.array(V, F32); sw = np.array([0, .3, .3, .6, .6, .6, .85, .85, 1.0], F32)
    return G.orient_dir(V, F, (0, 1, 0)) + (sw,)
def fern(c, n, L, h, w, seed, y=0.0, bias=None, spread=np.pi):
    rng = np.random.default_rng(seed); out = []
    for k in range(n):
        a = (bias if bias is not None else 0.0) + (k / n - .5) * 2 * spread * (1 if bias is not None else 1) + rng.uniform(-.2, .2)
        if bias is None: a = 2 * np.pi * k / n + rng.uniform(-.3, .3)
        d = (np.sin(a), 0, np.cos(a)); out.append(frond((c[0], y, c[1]), d, L * rng.uniform(.8, 1.1), h * rng.uniform(.75, 1.1), w, rng))
    V, F = G.merge([(v, f) for v, f, s in out]); SW = np.concatenate([s for v, f, s in out]); return V, F, SW
def mound(c, r, h, seed):
    """the leafy heart of a clump: a low faceted dome (8 sides, a shoulder ring and a top)"""
    rng = np.random.default_rng(seed + 50); N = 8; th = 2 * np.pi * np.arange(N) / N + rng.uniform(0, 1)
    j = rng.uniform(.85, 1.1, N)
    V = [(c[0] + r * q * np.sin(t), 0.0, c[1] + r * q * np.cos(t)) for t, q in zip(th, j)] + [(c[0] + r * .6 * q * np.sin(t + .3), h * .75, c[1] + r * .6 * q * np.cos(t + .3)) for t, q in zip(th, j)] + [(c[0], h, c[1])]
    V = np.array(V, F32); F = []
    for k in range(N): F += [(k, (k + 1) % N, N + k), ((k + 1) % N, N + (k + 1) % N, N + k), (N + k, N + (k + 1) % N, 2 * N)]
    v_, f_ = G.orient_out(V, F, (c[0], h * .2, c[1])); sw = np.r_[np.zeros(N), np.full(N, .3), .4].astype(F32); return v_, f_, sw
def flower(c, n, r, seed=0):
    """a pink hibiscus: five petals round a centre, flat, facing n"""
    c = np.asarray(c, np.float64); n = np.asarray(n, np.float64); n /= np.linalg.norm(n)
    e1 = np.cross(n, (0, 1., 0)) if abs(n[1]) < .9 else np.cross(n, (1., 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    V = [c + n * .05]; F = []
    for k in range(5):
        a = 2 * np.pi * k / 5 + seed; b0, b1 = a - .5, a + .5
        V += [c + r * .45 * (np.cos(b0) * e1 + np.sin(b0) * e2), c + r * (np.cos(a) * e1 + np.sin(a) * e2) + n * .06, c + r * .45 * (np.cos(b1) * e1 + np.sin(b1) * e2)]
        i = 1 + 3 * k; F += [(0, i, i + 1), (0, i + 1, i + 2)]
    V = np.array(V, F32); sw = np.r_[0, np.tile([.5, 1, .5], 5)].astype(F32)
    return G.orient_dir(V, F, n) + (sw,)
def roof_y(r, th=0.0):
    """height of the lower thatch's top surface at radius r (for placing plants on it)"""
    e = eave_h(th); pts = [(P['er'] - .12, e + .45), (3.35, e * .25 + 4.0), (2.3, 5.55), (1.9, 5.95), (1.1, 6.3)]
    rs = [p[0] for p in pts][::-1]; ys = [p[1] for p in pts][::-1]; return float(np.interp(r, rs, ys))
def on_roof(th_deg, r, lift=.06):
    th = np.radians(th_deg); y = roof_y(r, th); p = np.array((r * np.sin(th), y + lift, r * np.cos(th)))
    # surface normal from the slope
    dy = (roof_y(r - .05, th) - roof_y(r + .05, th)) / .1; nrm = np.array((np.sin(th) * dy, 1.0, np.cos(th) * dy)); return p, nrm / np.linalg.norm(nrm)
def rope_curve(a, b, sag, n=10):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64); t = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * t - np.array((0, 1., 0)) * sag * 4 * t * (1 - t)
SCROLLS = ((-4.3, 2.75, -4.62, 2.35, .26), (-4.2, 3.1, -4.2, 2.8, .28), (-3.8, 2.75, -3.52, 2.45, .25), (-3.88, 3.25, -3.86, 1.82, .26), (-3.75, 2.55, -3.72, 2.95, .2))
ROPE_A = (3.3, 3.2, 1.08); ROPE_B = (5.18, 3.42, -1.62)
def build(details=True):
    out = []
    def add(name, kind, piece, vf, sway=None):
        if isinstance(vf, list): vf = G.merge(vf)
        v = np.asarray(vf[0], F32); f = np.asarray(vf[1], np.int64)
        used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; f = rm[f]
        sw = None if sway is None else np.asarray(sway, F32)[used]
        out.append((name, kind, piece, v, f, sw))
    add('wall', 'stone', 'body', wall_parts())
    # ---------------- thatch: lower skirt, upper tier, topknot; the fringe tips sway a little
    sk, sku = roof_skirt(P['er'], eave_h, None, None, [(3.35, lambda th: eave_h(th) * .25 + 4.0), (2.3, lambda th: 5.55 + 0 * th)], 24, tuft=.3, lip=.45, under_r=2.6)
    tipsw = lambda v: np.clip((np.hypot(v[:, 0], v[:, 2]) - 3.9) / .25, 0, 1) * .35
    add('thatch', 'thatch', 'body', sk, tipsw(sk[0])); add('thatchunder', 'thatch', 'body', sku, tipsw(sku[0]))
    up, upu = roof_skirt(2.75, lambda th: 5.3 + 0 * th, None, None, [(1.9, lambda th: 5.95 + 0 * th), (1.1, lambda th: 6.3 + 0 * th)], 16, tuft=.22, lip=.35, under_r=2.2)
    add('thatchtop', 'thatch', 'body', up); add('thatchtopunder', 'thatch', 'body', upu)
    kn, knu = roof_skirt(1.12, lambda th: 6.15 + 0 * th, None, None, [(.95, lambda th: 6.7 + 0 * th), (.55, lambda th: 6.95 + 0 * th)], 8, tuft=.12, lip=.25, under_r=.7, phase=np.pi / 8)
    kv, kf = kn; ci = len(kv); top8 = np.arange(len(kv) - 8, len(kv)); kv = np.vstack([kv, [[0, 6.98, 0]]]).astype(F32)
    capf = np.array([(ci, top8[k], top8[(k + 1) % 8]) for k in range(8)]); _, capf = G.orient_dir(kv, capf, (0, 1, 0))
    add('topknot', 'thatch', 'body', (kv, np.vstack([kf, capf]))); add('topknotunder', 'thatch', 'body', knu)
    # ---------------- chimney: square stone stack out of the thatch, its upper part leaning in, the brick pot on top
    a = np.array((2.75, 5.9, -.55)); b = np.array((2.47, 6.78, -.55))
    ch = [box(2.75 - .38, 2.75 + .38, 4.6, 6.0, -.55 - .5, -.55 + .5, skip=('-y', '+y')), beam(a, b, 1.0, .76, up=(0, 0, 1.))]
    add('chimney', 'stone', 'body', ch)
    ax = (b - a) / np.linalg.norm(b - a); add('pot', 'brick', 'body', pot(b + ax * .2, ax, .72, .44, .5))
    if not details: return out
    # ---------------- rafter ends under the eave
    rf = []
    for d in (0, 64, 108, 145, 220, 256, 298):
        t = np.radians(d); e = eave_h(t); rd = np.array((np.sin(t), 0, np.cos(t))); sd = np.array((np.cos(t), 0, -np.sin(t)))
        c = rd * 3.62 + np.array((0, e - .25, 0)); rf.append(frame_box(c, rd * .36, (0, .3, 0), sd * .22))
    add('rafters', 'wood', 'body', rf)
    # ---------------- door: stone arch, steps, the dark doorway, the round teal door (its own piece)
    D = DOOR; inner = arch_curve(D['cx'], D['hw'] + .06, D['yc'], D['hy'] + .06, D['oyb'], 10, D['hwb'] + .06)
    outer = arch_curve(D['cx'], D['ohw'], D['yc'], D['ohy'], D['oyb'], 10, D['ohw'] - .05)
    add('doorarch', 'stone', 'body', FA.band(inner, outer, 0.0, .2))
    dl = arch_curve(D['cx'], D['hw'], D['yc'], D['hy'], D['yb'], 10, D['hwb'])
    add('doorway', 'dark', 'body', FA.panel(dl[::-1] if 0 else dl, .02))
    dv_f = FA.panel(dl, .17); dv_b = FA.panel(dl, .05, flip=True)
    n0 = len(dl); Vd = np.vstack([dv_f[0], dv_b[0]]); Fd = [dv_f[1], dv_b[1] + n0]; side = []
    for k in range(n0):
        j = (k + 1) % n0; side += quad(k, j, n0 + j, n0 + k)
    side = np.array(side); cen = Vd[side].mean(1); ctr = FA.lift(D['cx'], D['yc'], .11)[0]
    _, side = G.orient_out(Vd, side, np.repeat(ctr[None], len(side), 0)); Fd.append(side)
    add('door', 'teal', 'door', (Vd, np.vstack(Fd)))
    add('steps', 'stone', 'body', [FA.box(-2.57, -.61, .3, .62, 0, .78, skip_back=True), FA.box(-2.97, -.25, 0, .32, 0, 1.4, skip_back=True)])
    # ---------------- window: stone arch, sill, wooden frame + cross, the room behind it with the map table and a lantern
    W = WIN; inner = arch_curve(W['cx'], W['hw'], W['yc'], W['hy'], W['ys'] + .02, 9); outer = arch_curve(W['cx'], W['ohw'], W['yc'], W['ohy'], W['ys'] + .02, 9)
    add('winarch', 'stone', 'body', FB.band(inner, outer, 0.0, .18))
    add('sill', 'stone', 'body', FB.box(W['cx'] - 1.45, W['cx'] + 1.5, 1.09, W['ys'] + .02, -.05, .32, skip_back=False))
    fi = arch_curve(W['cx'], W['hw'] - .13, W['yc'], W['hy'] - .13, W['ys'] + .02, 9)
    fr = [FB.band(fi, inner, -.12, .1)]
    vx = 1.24; fr.append(FB.box(vx - .07, vx + .07, W['ys'], W['yc'] + W['hy'] - .08, -.05, .08, skip_back=False))
    hy_ = 3.1; hh = np.sqrt(max(W['hw'] ** 2 - ((hy_ - W['yc']) / W['hy'] * W['hw']) ** 2, 0)) - .08
    fr.append(FB.box(W['cx'] - hh, W['cx'] + hh, hy_ - .07, hy_ + .07, -.05, .08, skip_back=False))
    fr.append(FB.box(W['cx'] - W['hw'] + .1, W['cx'] + W['hw'] - .1, W['ys'], W['ys'] + .14, -.12, .1, skip_back=False))
    add('winframe', 'wood', 'body', fr)
    gl = arch_curve(W['cx'], W['hw'] - .1, W['yc'], W['hy'] - .1, W['ys'] + .1, 9)
    add('winglass', 'glasspane', 'glass', FB.panel(gl, -.01))
    # the room: an open box behind the opening (faces inward), seen only through the window
    x0, x1, y0, y1, dep = W['cx'] - W['hw'] - .05, W['cx'] + W['hw'] + .15, .3, W['yc'] + W['hy'] + .3, W['depth']
    rv, rfc = FB.box(x0, x1, y0, y1, -dep, -.01, skip_back=False); keep = []
    nf = np.cross(rv[rfc[:, 1]] - rv[rfc[:, 0]], rv[rfc[:, 2]] - rv[rfc[:, 0]]); nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    front = (nf @ FB.n) > .9; rfc = rfc[~front][:, ::-1]           # drop the face at the window, turn the rest inward
    add('room', 'interior', 'body', (rv, rfc))
    # map table: slanted top (the map), its front board, two legs
    tb = []
    tl, tr_ = .42, 2.5; yf, yb_, of, ob = 1.88, 2.42, -.55, -1.35
    Vt = np.array([FB.lift(tl, yf, of)[0], FB.lift(tr_, yf, of)[0], FB.lift(tr_, yb_, ob)[0], FB.lift(tl, yb_, ob)[0]], F32)
    Vt = np.vstack([Vt, Vt - np.array((0, .12, 0), F32)]); Ft = quad(0, 1, 2, 3) + quad(4, 0, 3, 7) + quad(1, 5, 6, 2) + quad(4, 5, 1, 0) + quad(3, 2, 6, 7)
    add('maptable', 'map', 'body', G.orient_out(Vt, Ft, Vt.mean(0) - np.array((0, .05, 0))))
    for xx in (tl + .2, tr_ - .2):
        tb.append(FB.box(xx - .08, xx + .08, .3, yf - .1, of - .25, of - .09, skip_back=False))
    tb.append(FB.box(tl, tr_, 1.1, yf - .05, of - .2, of - .12, skip_back=False))
    add('tablelegs', 'wood', 'body', tb)
    # the lantern hanging inside (glows)
    lc = FB.lift(2.14, 2.82, -1.0)[0]
    add('inlantern', 'glass', 'body', box(lc[0] - .14, lc[0] + .14, 2.6, 3.04, lc[2] - .14, lc[2] + .14))
    add('inlantcap', 'iron', 'body', [frustum((lc[0], lc[2]), .22, .05, 3.04, 3.25), box(lc[0] - .025, lc[0] + .025, 3.25, y1, lc[2] - .025, lc[2] + .025, skip=('-y', '+y'))])
    # ---------------- the lantern on its bracket (left of the door, under the eave)
    A = np.array((-2.95, 4.85, 1.8)); B = np.array((-4.15, 4.85, 1.0))
    br = [beam(A + (A - B) * .1, B + (B - A) / np.linalg.norm(B - A) * .3, .26, .26), beam(np.array((-3.05, 3.95, 1.75)), B + np.array((.25, -.05, .2)), .18, .18)]
    br.append(box(B[0] - .28, B[0] + .28, 4.62, 5.1, B[2] - .26, B[2] + .26))
    add('bracket', 'wood', 'body', br)
    lx, lz = B[0], B[2]
    la = [box(lx - .3, lx + .3, 3.32, 3.5, lz - .3, lz + .3), frustum((lx, lz), .36, .08, 4.04, 4.3), box(lx - .03, lx + .03, 4.3, 4.64, lz - .03, lz + .03, skip=('-y', '+y'))]
    for sx in (-1, 1):
        for sz in (-1, 1): la.append(box(lx + sx * .24 - .04, lx + sx * .24 + .04, 3.5, 4.04, lz + sz * .24 - .04, lz + sz * .24 + .04, skip=('-y', '+y')))
    add('lantern', 'iron', 'body', la)
    add('lanternglass', 'glass', 'body', box(lx - .22, lx + .22, 3.5, 4.04, lz - .22, lz + .22, skip=('-y', '+y')))
    # ---------------- scroll rack (front left): a wooden crate, rolled maps standing in it
    cx, cz, hw, hd = -4.1, 3.0, .75, .45
    cr = []
    for sx in (-1, 1):
        for sz in (-1, 1): cr.append(box(cx + sx * hw - .11, cx + sx * hw + .11, 0, 1.65, cz + sz * hd - .11, cz + sz * hd + .11, skip=('-y',)))
    for (ya, yb) in ((.25, .48), (.95, 1.3)):
        for sz in (-1, 1): cr.append(box(cx - hw + .11, cx + hw - .11, ya, yb, cz + sz * hd - .07, cz + sz * hd + .07, skip=('-x', '+x')))
        for sx in (-1, 1): cr.append(box(cx + sx * hw - .07, cx + sx * hw + .07, ya, yb, cz - hd + .11, cz + hd - .11, skip=('-z', '+z')))
    cr.append(box(cx - hw + .1, cx + hw - .1, .1, .2, cz - hd + .1, cz + hd - .1, skip=('-y',)))
    add('crate', 'wood', 'body', cr)
    sc = []
    for (bx, bz, tx, ty, r) in SCROLLS: sc.append(cyl((bx, .2, bz), (tx, ty, bz), r, 6))
    add('scrolls', 'paper', 'body', sc)
    # ---------------- laundry post (right side), the rope from the wall to the post, the teal cloth on two pegs
    add('postbase', 'stone', 'body', frustum((4.97, -1.55), .62, .4, 0, 1.0, N=4))
    pa_, pb_ = np.array((5.0, .9, -1.6)), np.array((5.28, 3.95, -1.66))
    add('post', 'wood', 'body', [beam(pa_, pb_, .42, .42, up=(0, 0, 1.)), frustum((5.29, -1.66), .3, 0.0, 3.95, 4.2, N=4)])
    rc = rope_curve(ROPE_A, ROPE_B, .45, 10); prof = np.array([(.07 * np.cos(t), .07 * np.sin(t)) for t in 2 * np.pi * np.arange(5) / 5])
    rv_, rf_ = G.tube(rc, prof); rsw = np.repeat(np.sin(np.pi * np.linspace(0, 1, 10)) * .25, 5)
    knot = [ngon_prism_y((5.2, -1.65), .32, 3.28, 3.44), ngon_prism_y((5.21, -1.65), .32, 3.46, 3.62)]
    kv_, kf_ = G.merge(knot)
    add('rope', 'rope', 'body', G.merge([(rv_, rf_), (kv_, kf_)]), np.r_[rsw, np.zeros(len(kv_))])
    # cloth: hangs from the rope between t = .38 and .66, double-sided sheet in the plants piece (sways), fringe strips at the bottom
    def rp(t): i = t * 9; k = int(min(8, np.floor(i))); f = i - k; return rc[k] * (1 - f) + rc[k + 1] * f
    c0, c1 = rp(.37) - (0, .05, 0), rp(.66) - (0, .05, 0); ybot = 1.95; cols = 3; rows = 3
    Vc = []; SWc = []
    for r in range(rows + 1):
        fy = r / rows
        for c in range(cols + 1):
            fx = c / cols; top = c0 * (1 - fx) + c1 * fx; p = top.copy(); p[1] = top[1] + (ybot - top[1]) * fy; Vc.append(p); SWc.append(fy)
    Fc = []
    for r in range(rows):
        for c in range(cols): a0 = r * (cols + 1) + c; Fc += quad(a0, a0 + 1, a0 + cols + 2, a0 + cols + 1)
    nrm = np.cross(c1 - c0, (0, 1., 0)); cv, cf = G.orient_dir(np.array(Vc, F32), Fc, nrm)
    fr_ = []; fsw = []
    for k in range(5):
        fx = (k + .5) / 5; p = c0 * (1 - fx) + c1 * fx; p[1] = ybot; dd = (c1 - c0) / np.linalg.norm(c1 - c0) * .06
        q = np.array([p - dd, p + dd, p + dd - (0, .32, 0), p - dd - (0, .32, 0)], F32); fr_.append(G.orient_dir(q, [(0, 1, 2), (0, 2, 3)], nrm)); fsw += [1, 1, 1.2, 1.2]
    V_, F_ = G.merge([(cv, cf)] + fr_)
    add('cloth', 'teal', 'plants', (V_, F_), np.r_[SWc, fsw] * .9)
    pg = []
    for t in (.4, .63):
        p = rp(t); pg.append(box(p[0] - .07, p[0] + .07, p[1] - .4, p[1] + .22, p[2] - .07, p[2] + .07))
    add('pegs', 'wood', 'body', pg)
    # ---------------- rocks round the base
    rng = np.random.default_rng(5); rk = []
    for (x, z, w, d, h) in ((3.6, 1.25, .42, .4, .62), (1.15, 3.45, .45, .34, .38), (2.45, -3.05, .45, .4, .7), (-2.05, -3.25, .5, .42, .62),
                            (.65, -3.6, .45, .35, .62)):
        rk.append(rock((x, z), w, d, h, rng, rng.uniform(0, 1)))
    add('rocks', 'stone', 'body', rk)
    # ---------------- ferns and flowers on the ground (plants piece: double-sided, they sway)
    pv = []
    for (c, n, L, h, w, seed, bias, spr) in (((-5.0, 2.7), 6, 1.2, .8, .2, 1, None, 0), ((.35, 3.75), 6, 1.0, .55, .18, 2, None, 0),
                                              ((3.75, .75), 8, 1.5, 1.15, .24, 3, None, 0), ((2.7, -2.95), 8, 1.6, .95, .25, 4, None, 0),
                                              ((-3.35, -2.1), 8, 1.5, .95, .25, 5, None, 0), ((3.3, -2.0), 5, 1.2, .7, .2, 6, None, 0),
                                              ((-.9, -3.65), 4, .8, .3, .2, 7, None, 0), ((-2.6, 3.2), 4, .8, .45, .16, 8, None, 0)):
        pv.append(fern(c, n, L, h, w * 1.5, seed)); pv.append(mound(c, L * .45, h * .55, seed))
    # ferns on the thatch
    for (thd, r, n, L, h, seed) in ((-75, 3.0, 6, 1.3, .55, 11), (68, 3.05, 5, 1.1, .45, 12), (160, 3.0, 5, 1.2, .5, 13), (-140, 2.9, 4, 1.1, .45, 14)):
        p, nr = on_roof(thd, r, 0.0); fv, ff, fs = fern((p[0], p[2]), n, L, h, .2, seed, y=p[1]); pv.append((fv, ff, fs))
    fl = []
    for (c, n_, r) in (((3.15, .75, 1.95), (.5, .2, .85), .42), ((-2.75, .5, -2.6), (-.6, .3, -.75), .36)):
        fl.append(flower(c, n_, r))
    for (thd, rr, r) in ((-55, 3.25, .4), (160, 3.45, .36), (-150, 2.95, .36), (45, 3.55, .33), (115, 3.55, .34)):
        p, nr = on_roof(thd, rr, .06); fl.append(flower(p, nr, r, seed=thd))
    V_, F_ = G.merge([(v, f) for v, f, s in pv]); S_ = np.concatenate([s for v, f, s in pv])
    add('ferns', 'leaf', 'plants', (V_, F_), S_)
    V_, F_ = G.merge([(v, f) for v, f, s in fl]); S_ = np.concatenate([s for v, f, s in fl])
    add('flowers', 'flower', 'plants', (V_, F_), S_ * .6)
    # ---------------- back: the small round window (stone ring, wooden cross) and the two ivy vines beside it
    bw = []; yb0 = 2.62; N = 12
    ang = 2 * np.pi * np.arange(N + 1) / N
    th0 = np.pi   # the back
    bF = Facet(wall_xz(np.pi + .3), wall_xz(np.pi - .3))
    ring_in = np.array([(0 - .62 * np.cos(a), yb0 + .62 * np.sin(a)) for a in ang]); ring_out = np.array([(0 - .97 * np.cos(a), yb0 + .97 * np.sin(a)) for a in ang])
    BF = Facet(wall_xz(np.pi + .3, 3.7), wall_xz(np.pi - .3, 3.7))
    add('backwin', 'stone', 'body', backface(BF, ring_in, ring_out))
    add('backglass', 'backglass', 'body', backpanel(BF, ring_in, .05))
    add('backcross', 'wood', 'body', [backbox(BF, -.06, .06, yb0 - .62, yb0 + .62, .05, .14), backbox(BF, -.62, .62, yb0 - .06, yb0 + .06, .05, .14)])
    lv, st = ivy()
    if lv: add('ivy', 'leaf', 'plants', G.merge([l[:2] for l in lv]), np.concatenate([l[2] for l in lv]))
    if st: add('ivystem', 'leaf', 'plants', G.merge([l[:2] for l in st]), np.concatenate([l[2] for l in st]))
    return out
BACKCAM = dict(u0=433.4, v0=930.1, s=57.0, ph=np.radians(2.1))      # the back drawing's fitted camera (design copy)
def ivy():
    """one leaf on the back wall wherever the back drawing's two ivy vines show leaves (12 px cells, at least 40 % leaf pixels)"""
    import views as Vw
    rgb, fg, bg = Vw.sheet(); C = Vw.classes(rgb, fg); m = C['leaf'].astype(np.float32); rng = np.random.default_rng(9); out = []; cell = 12
    c = BACKCAM
    def wall_at(u, v):
        x = -(u - c['u0']) / c['s']; z = -np.sqrt(max(R * R - x * x, 0)) - .06
        y = ((c['v0'] - v) / c['s'] - z * np.sin(c['ph'])) / np.cos(c['ph']); return np.array((x, y, z))
    stems = []
    for (ua, ub) in ((305, 380), (495, 575)):
        # the strand: the middle of the drawn leaves row by row, from under the eave down to its lowest leaf, as a thin faceted strip
        pts = []
        for v in range(722, 880, 10):
            cols = np.nonzero(m[v:v + 10, ua:ub].mean(0) > .3)[0]
            if len(cols) >= 3: pts.append(wall_at(ua + np.median(cols), v + 5))
        if len(pts) < 3: continue
        P_ = np.array(pts); P_[:, 0] = ndimage_smooth(P_[:, 0]); n_ = len(P_); Vv = []; sw = []
        for i, p in enumerate(P_):
            nr = np.array((p[0], 0, p[2])); nr /= np.linalg.norm(nr); sd = np.cross((0, 1., 0), nr)
            Vv += [p - sd * .05 + nr * .02, p + sd * .05 + nr * .02, p + nr * .08]; sw += [i / (n_ - 1) * .5] * 3
        Fv = []
        for i in range(n_ - 1):
            a = 3 * i; b = a + 3; Fv += [(a, b, a + 2), (b, b + 2, a + 2), (a + 2, b + 2, a + 1), (b + 2, b + 1, a + 1)]
        Vv = np.array(Vv, F32); cen = np.repeat(P_, 3, 0)[np.array(Fv)[:, 0]] * 0 + np.array((0, 0, 0), F32)
        v_, f_ = G.orient_out(Vv, Fv, np.zeros(3)); stems.append((v_, f_, np.array(sw, F32)))
    for (ua, ub) in ((305, 380), (495, 575)):
        for v in range(725, 870, cell):
            for u in range(ua, ub, cell):
                if m[v:v + cell, u:u + cell].mean() < .4: continue
                x = -(u + cell / 2 - c['u0']) / c['s']; z = -np.sqrt(max(R * R - x * x, 0)) - .06
                y = ((c['v0'] - v - cell / 2) / c['s'] - z * np.sin(c['ph'])) / np.cos(c['ph'])
                n = np.array((x, 0, z)); n /= np.linalg.norm(n); d = np.array((rng.uniform(-.5, .5), -1, 0))
                v_, f_ = leaf((x, y, z), n, d, rng.uniform(.38, .46), rng.uniform(.3, .36)); out.append((v_, f_, np.full(len(v_), float(np.clip((3.4 - y) / 3, .1, .5)), F32)))
    return out, stems
def ndimage_smooth(a):
    from scipy import ndimage as ndi
    return ndi.uniform_filter1d(a, 3, mode='nearest')
def ngon_prism_y(c, r, y0, y1, N=6):
    th = 2 * np.pi * np.arange(N) / N; V = [(c[0] + r * np.sin(t), y, c[1] + r * np.cos(t)) for y in (y0, y1) for t in th]; F = []
    for k in range(N): j = (k + 1) % N; F += quad(k, j, N + j, N + k)
    V = np.array(V, F32); v_, f_ = G.orient_out(V, F, (c[0], (y0 + y1) / 2, c[1]))
    caps = [G.orient_dir(V, [(N, N + k, N + k + 1) for k in range(1, N - 1)], (0, 1, 0)), G.orient_dir(V, [(0, k, k + 1) for k in range(1, N - 1)], (0, -1, 0))]
    return G.merge([(v_, f_)] + caps)
# the back facet is seen from behind: its "front drawing x" runs the other way, so these helpers mirror x (back-drawing x = -x)
def backface(F, inner, outer): return F.band(np.c_[-inner[:, 0], inner[:, 1]] * [1, 1], np.c_[-outer[:, 0], outer[:, 1]], 0.0, .16, ends=False)
def backpanel(F, ring, off):
    pts = np.c_[-ring[:-1, 0], ring[:-1, 1]]; return F.panel(pts, off)
def backbox(F, x0, x1, y0, y1, o0, o1): return F.box(-x1, -x0, y0, y1, o0, o1, skip_back=False)
def pot(c, ax, ro, ri, h, N=8):
    """the brick chimney pot: an N-sided collar (outer radius ro, hole radius ri, height h) along axis ax, dark hole inside"""
    ax = np.asarray(ax, np.float64); ax /= np.linalg.norm(ax); e1 = np.cross(ax, (0, 0, 1.)); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    th = np.pi / N + 2 * np.pi * np.arange(N) / N
    def rg(r, t): return [np.asarray(c) + ax * t + r * (np.cos(a) * e1 + np.sin(a) * e2) for a in th]
    V = np.array(rg(ro, -h / 2) + rg(ro, h / 2) + rg(ri, h / 2) + rg(ri, h / 2 - .3), F32); Fs, Ft, Fi = [], [], []
    for k in range(N):
        j = (k + 1) % N
        Fs += quad(k, j, N + j, N + k); Ft += quad(N + k, N + j, 2 * N + j, 2 * N + k); Fi += quad(2 * N + k, 2 * N + j, 3 * N + j, 3 * N + k)
    Fb = [(0, (k + 1) % N, k) for k in range(1, N - 1)]
    def ori(F, want):
        F = np.array(F, np.int64); cen = V[F].mean(1); nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        rad = cen - (np.asarray(c) + np.outer((cen - c) @ ax, ax)); w = want(rad); bad = (nrm * w).sum(1) < 0; F[bad] = F[bad][:, ::-1]; return F
    F = np.vstack([ori(Fs, lambda r: r), ori(Ft, lambda r: np.broadcast_to(ax, r.shape)), ori(Fi, lambda r: -r), ori(Fb, lambda r: np.broadcast_to(-ax, r.shape))])
    return V, F
