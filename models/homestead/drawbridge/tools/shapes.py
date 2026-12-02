# Faceted game shapes of the drawbridge (base at y = 0, facing +z, x = 0 midway between the towers, 1 unit = 1 m).
# Towers (left at x = -txL, right at x = +txR): a square stone shaft (front face at z = 0), a cap a little wider on top, a raised top
# block, a low stone step in front of each tower (beside the deck), a wooden plate on the shaft's front near its inner edge with an iron
# ring (the chain's anchor), a wooden rod near the outer edge with an orange swallowtail banner hanging from it.
# Deck: a wooden tray W wide, L long, td thick, hinged on its bottom back edge (y = 0, z = zh); when down it lies on the ground with
# its tip at +z. Its underside is a recessed panel (rim wr wide, recess up to y = tr) with two parallel diagonal braces, and iron caps
# wrap the two tip corners plus one under the middle of the tip. deck_pose(v, P, a) turns it up by a radians about the hinge.
# Chains: identical flat open links (elongated hexagon rings) along the straight line from each ring to the deck's tip corner, every
# other link turned TW radians about the chain's line; chain_links(P, a) returns their placements (centre, axis frame) for angle a.
# parts(P) -> {'base': (v, f, g), 'deck': (v, f, g)} with g a group index (GR) per face; link() -> (v, f) of one link.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
F32 = np.float32
GR = ('stone', 'plate', 'ring', 'rod', 'banner', 'deck_top', 'deck_side', 'deck_under', 'brace', 'iron', 'link', 'leaf', 'flower')
P0 = dict(txL=2.5, txR=2.5, hw=1.0, hd=1.0, hs=3.0, hc=.45, ht=.3, kt=.62, co=.06,
          hst=.75, zs=1.2, a0L=.0, a1L=-.45, a0R=.0, a1R=-.45,
          W=3.4, L=4.4, td=.3, tr=.14, wr=.28, zh=.05, ar=.75,
          pin=.5, yp=2.55, pw=.32, pt=.12, rr=.22,
          bout=.6, yb=2.7, bw=.6, bl=1.5, nd=.35)
LINK = dict(n=9, ll=.58, lw=.26, wire=.07, TW=1.2)        # links per chain (lowered), link length / width / wire, turn of every other link
def box(x0, x1, y0, y1, z0, z1, omit=()):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], np.float64)
    Fq = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, (a, b, c, d) in Fq.items():
        if k in omit: continue
        F += [(a, b, c), (a, c, d)]
    return V, np.array(F, np.int64)
def obox(c, ax, half, omit=()):
    """oriented box: centre c, rows of ax = unit axes, half sizes"""
    v, f = box(-half[0], half[0], -half[1], half[1], -half[2], half[2], omit); return np.asarray(c) + v @ np.asarray(ax), f
def orient_out(v, f, ctr):
    v = np.asarray(v, np.float64); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = (n * (c - np.asarray(ctr))).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
class Acc:
    def __init__(s): s.V = []; s.F = []; s.G = []; s.n = 0
    def add(s, v, f, g):
        v = np.asarray(v, np.float64); f = np.asarray(f, np.int64); s.V.append(v); s.F.append(f + s.n); s.G += [GR.index(g) if isinstance(g, str) else g] * len(f) if not isinstance(g, (list, np.ndarray)) else list(g); s.n += len(v)
    def out(s): return np.concatenate(s.V), np.concatenate(s.F), np.asarray(s.G, np.int64)
def torus(c, R, r, nu=6, nv=3, axis_z=True):
    V = []; F = []
    for i in range(nu):
        a = 2 * np.pi * i / nu
        for j in range(nv):
            b = 2 * np.pi * j / nv + np.pi / 2
            rr = R + r * np.cos(b); V.append((rr * np.sin(a), rr * np.cos(a), r * np.sin(b)))
    for i in range(nu):
        for j in range(nv):
            a, b_, c_, d = i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
            F += [(a, b_, c_), (a, c_, d)]
    V = np.array(V); F = np.array(F)
    # orient: away from the tube centre line
    cc = V[F].mean(1); ang = np.arctan2(cc[:, 0], cc[:, 1]); core = np.stack([R * np.sin(ang), R * np.cos(ang), 0 * ang], 1)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (n * (cc - core)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V + np.asarray(c), F
def tower(A, P, side):
    """side -1 = left, +1 = right"""
    tx = P['txL'] if side < 0 else P['txR']; cx = side * tx; hw, hd = P['hw'], P['hd']; z0, z1 = -2 * hd, 0.0
    A.add(*box(cx - hw, cx + hw, 0, P['hs'], z0, z1, omit=('-y', '+y')), 'stone')
    co = P['co']; y1 = P['hs'] + P['hc']
    A.add(*box(cx - hw - co, cx + hw + co, P['hs'], y1, z0 - co, z1 + co), 'stone')
    k = P['kt']; A.add(*box(cx - hw * k, cx + hw * k, y1, y1 + P['ht'], -hd - hd * k, -hd + hd * k, omit=('-y',)), 'stone')
    a0, a1 = (P['a0L'], P['a1L']) if side < 0 else (P['a0R'], P['a1R'])
    # step: from a0 in from the shaft's outer edge to a1 past its inner edge (x in the tower's own outward sense), z from inside the shaft to zs
    xo = cx + side * (hw - a0); xi = cx - side * (hw + a1); lo, hi = min(xo, xi), max(xo, xi)
    A.add(*box(lo, hi, 0, P['hst'], -hd, P['zs'], omit=('-y',)), 'stone')
    # plate + ring near the inner edge
    px = cx - side * (hw - P['pin']); pw = P['pw']
    A.add(*box(px - pw, px + pw, P['yp'] - pw, P['yp'] + pw, -.02, P['pt'], omit=('-z',)), 'plate')
    A.add(*torus((px, P['yp'] - .02, P['pt'] + .05), P['rr'], .05), 'ring')
    # rod + banner near the outer edge
    bx = cx + side * (hw - P['bout']); bw = P['bw']; zr = .1; yb = P['yb']
    rv, rf = obox((bx, yb, zr), np.eye(3), (bw / 2 + .14, .045, .045), omit=()); A.add(rv, rf, 'rod')
    bt = .025; zb0 = zr - .02
    pts = [(-bw / 2, 0), (bw / 2, 0), (bw / 2, -P['bl']), (0, -P['bl'] + P['nd']), (-bw / 2, -P['bl'])]
    V = [(bx + x, yb + y - .03, zb0 + bt) for x, y in pts] + [(bx + x, yb + y - .03, zb0 - bt) for x, y in pts]
    F = [(0, 4, 3), (0, 3, 1), (1, 3, 2)]
    for i in range(5):
        j = (i + 1) % 5; F += [(i, 5 + i, 5 + j), (i, 5 + j, j)]
    F += [(5, 8, 9), (5, 6, 8), (6, 7, 8)]          # back face (kept: Pip can walk round the tower's front edge)
    v, f = orient_out(np.array(V), F, (bx, yb - P['bl'] / 2, zb0)); A.add(v, f, 'banner')
def deck(P):
    """deck in its lowered pose"""
    A = Acc(); W, L, td, tr, wr, zh = P['W'], P['L'], P['td'], P['tr'], P['wr'], P['zh']; x0, x1, z0, z1 = -W / 2, W / 2, zh, zh + L
    O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; I = [(x0 + wr, z0 + wr), (x1 - wr, z0 + wr), (x1 - wr, z1 - wr), (x0 + wr, z1 - wr)]
    V = [(x, td, z) for x, z in O] + [(x, 0, z) for x, z in O] + [(x, 0, z) for x, z in I] + [(x, tr, z) for x, z in I]
    F = [(0, 2, 1), (0, 3, 2)]; G = ['deck_top'] * 2
    for i in range(4):
        j = (i + 1) % 4; F += [(i, 4 + i, 4 + j), (i, 4 + j, j)]; G += ['deck_side'] * 2               # outer sides
    for i in range(4):
        j = (i + 1) % 4; F += [(4 + i, 8 + i, 8 + j), (4 + i, 8 + j, 4 + j)]; G += ['deck_under'] * 2     # bottom rim
    for i in range(4):
        j = (i + 1) % 4; F += [(8 + i, 12 + i, 12 + j), (8 + i, 12 + j, 8 + j)]; G += ['deck_under'] * 2    # recess walls
    F += [(12, 13, 14), (12, 14, 15)]; G += ['deck_under'] * 2
    V = np.array(V, np.float64); F = np.array(F, np.int64)
    # orientation by hand: top up; outer sides out; rim down; recess walls inward (toward the recess centre); recess ceiling down
    c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); mid = np.array([0, td / 2, zh + L / 2])
    want = np.zeros_like(n); want[0:2] = (0, 1, 0); want[2:10] = (c[2:10] - mid) * (1, 0, 1); want[10:18] = (0, -1, 0)
    want[18:26] = (mid - c[18:26]) * (1, 0, 1); want[26:28] = (0, -1, 0)
    bad = (n * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]; A.add(V, F, [GR.index(g) for g in G])
    # two parallel diagonal braces in the recess: hinge-left -> tip-middle and hinge-middle -> tip-right (bottom + two long sides)
    bw = .14
    for (xa, xb) in ((x0 + wr, 0.0), (0.0, x1 - wr)):
        a = np.array([xa, 0, z0 + wr]); b = np.array([xb, 0, z1 - wr]); d = b - a; ln = np.linalg.norm(d); d /= ln
        ax = np.array([np.cross([0, 1, 0], d), [0, 1, 0], d]); c_ = (a + b) / 2 + np.array([0, tr / 2, 0])
        v, f = obox(c_, ax, (bw, tr / 2, ln / 2), omit=('+y', '-z', '+z')); A.add(v, f, 'brace')
    # iron caps: the two tip corners (wrapping the full thickness) and one under the middle of the tip
    cw, e = .3, .035
    A.add(*box(x0 - e, x0 + cw, -e, td + e, z1 - cw, z1 + e), 'iron')
    A.add(*box(x1 - cw, x1 + e, -e, td + e, z1 - cw, z1 + e), 'iron')
    A.add(*box(-cw / 2, cw / 2, -e, tr, z1 - wr - .02, z1 + e, omit=('+y',)), 'iron')
    return A.out()
def hinge(P): return np.array([0.0, 0.0, P['zh']])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def deck_pose(v, P, a):
    """turn the deck up by a radians about its hinge (tip rises): a rotation about x by -a"""
    h = hinge(P); return (np.asarray(v, np.float64) - h) @ rot_x(-a).T + h
def anchors(P, a):
    """per side: (ring anchor, tip anchor at deck angle a)"""
    out = []
    for side in (-1, 1):
        tx = P['txL'] if side < 0 else P['txR']; px = side * tx - side * (P['hw'] - P['pin'])
        A = np.array([px, P['yp'] - .02 - P['rr'] * .55, P['pt'] + .05])
        B = np.array([side * (P['W'] / 2 - .17), P['td'] * .8, P['zh'] + P['L'] - .17])
        out.append((A, deck_pose(B[None], P, a)[0]))
    return out
def link():
    """one open chain link: an elongated hexagon ring, flat (plane z = 0), long axis y, centred at 0"""
    ll, lw, wi = LINK['ll'], LINK['lw'], LINK['wire']
    O = [(0, ll / 2), (lw / 2, ll / 4), (lw / 2, -ll / 4), (0, -ll / 2), (-lw / 2, -ll / 4), (-lw / 2, ll / 4)]
    k = (lw / 2 - wi) / (lw / 2); I = [(x * k, y * (ll / 2 - wi * 1.3) / (ll / 2)) for x, y in O]
    V = [(x, y, 0) for x, y in O] + [(x, y, 0) for x, y in I]; F = []
    for i in range(6):
        j = (i + 1) % 6; F += [(i, j, 6 + j), (i, 6 + j, 6 + i)]
    V = np.array(V, np.float64); F = np.array(F, np.int64); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = n[:, 2] < 0; F[bad] = F[bad][:, ::-1]
    return V, F
def chain_frames(A, B, n, ll):
    """placements of n links from B (deck tip) toward A (ring): list of (centre, 3x3 rows = e1, axis, e2); links past the ring are dropped"""
    d = A - B; dist = np.linalg.norm(d); ax = d / dist; e1 = np.cross(ax, [0, 1, 0])
    if np.linalg.norm(e1) < 1e-6: e1 = np.array([1.0, 0, 0])
    e1 /= np.linalg.norm(e1); e2 = np.cross(e1, ax); out = []
    pitch = LINK['ll'] - 2 * LINK['wire'] * 1.0
    for k in range(n):
        s = ll / 2 + k * pitch * 1.0
        if s - ll / 2 > dist: break
        t = 0 if k % 2 == 0 else LINK['TW']; c, sn = np.cos(t), np.sin(t)
        f1 = e2 * c + e1 * sn; f2 = -e2 * sn + e1 * c          # link plane = (axis, f1); normal f2. even links face the camera (normal ~ forward)
        out.append((B + ax * s, np.array([f1, ax, f2]), dist))
    return out
def chains(P, a, n=None):
    """the chain links as one mesh at deck angle a"""
    n = n or 99; lv, lf = link(); V = []; F = []; o = 0
    for A, B in anchors(P, a):
        for c, R, _ in chain_frames(A, B, n, LINK['ll']):
            V.append(c + lv @ R); F.append(lf + o); o += len(lv)
    return np.concatenate(V), np.concatenate(F)
def spike(base, tip, w, t, rot):
    """a flat leaf / grass blade: a 3-sided pyramid with a thin elongated base (w wide, t thick, turned rot about y), apex at tip"""
    c, s = np.cos(rot), np.sin(rot); e = np.array([c, 0, -s]); n = np.array([s, 0, c]); b = np.asarray(base, np.float64)
    V = np.array([b - e * w / 2, b + e * w / 2, b + n * t, np.asarray(tip, np.float64)]); F = [(0, 1, 3), (1, 2, 3), (2, 0, 3)]
    return orient_out(V, F, (V[:3].mean(0) * 2 + V[3]) / 3)
def flower(c, r, nrm):
    """a five-petal flower (star of 10 points round c in the plane facing nrm) with a shallow cone behind it"""
    nrm = np.asarray(nrm, np.float64); nrm /= np.linalg.norm(nrm); a1 = np.cross(nrm, [0, 1, 0]); a1 /= np.linalg.norm(a1); a2 = np.cross(a1, nrm)
    V = [np.asarray(c) + nrm * r * .12]
    for k in range(10):
        a = np.pi / 2 + np.pi * k / 5; rr = r if k % 2 == 0 else r * .45; V.append(np.asarray(c) + rr * (np.cos(a) * a1 + np.sin(a) * a2))
    V.append(np.asarray(c) - nrm * r * .3); V = np.array(V); F = []
    for k in range(10):
        j = 1 + (k + 1) % 10; F += [(0, 1 + k, j), (11, j, 1 + k)]
    F = np.array(F); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); want = np.where(np.arange(len(F))[:, None] % 2 == 0, nrm, -nrm)
    bad = (n * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]; return V, F
def plants(A, P):
    """the drawn greenery: a leafy bush with a pink flower at the left tower's front-left foot, a grass tuft at the right tower's right
    side, two small tufts at the steps' fronts"""
    rng = np.random.default_rng(7)
    def tuft(c, n, h, r, w, a0=0, spread=2 * np.pi, lean=.55):
        for k in range(n):
            a = a0 + spread * (k + .5) / n + rng.uniform(-.2, .2); d = np.array([np.sin(a), 0, np.cos(a)]); hh = h * rng.uniform(.75, 1.1)
            base = np.asarray(c) + d * r * .3; tip = base + d * hh * lean * rng.uniform(.8, 1.2) + np.array([0, hh, 0])
            A.add(*spike(base, tip, w, w * .35, a + np.pi / 2), 'leaf')
    bx, bz = -P['txL'] - P['hw'] - .2, P['zs'] - .35
    tuft((bx, 0, bz), 12, 1.05, .75, .62, a0=-2.3, spread=3.9, lean=.7)
    A.add(*flower((bx - .25, .6, bz + .6), .32, (.1, .45, 1)), 'flower')
    tuft((P['txR'] + P['hw'] + .05, 0, -.2), 5, 1.0, .5, .32, a0=-.4, spread=2.4)
    tuft((-P['txL'] + P['hw'] - P['a1L'] * 0 - .15, 0, P['zs'] + .05), 3, .38, .25, .14, a0=-1, spread=2)
    tuft((P['txR'] + .2, 0, P['zs'] + .05), 3, .38, .25, .14, a0=-1, spread=2)
def sway_w(v, g, P):
    """per-vertex wind weight for the base piece (vertices listed with the group of a face using them): banner tails and leaf tips move"""
    w = np.zeros(len(v))
    yb = P['yb']; b = g == GR.index('banner'); w[b] = np.clip((yb - v[b, 1]) / P['bl'], 0, 1) * .5
    l = g == GR.index('leaf'); w[l] = np.clip(v[l, 1] / .9, 0, 1)
    fl = g == GR.index('flower'); w[fl] = .5
    return w
def parts(P):
    A = Acc(); tower(A, P, -1); tower(A, P, 1); plants(A, P); return {'base': A.out(), 'deck': deck(P)}
def posed(P, a):
    """everything at deck angle a, as one list of (v, f, g)"""
    p = parts(P); dv, df, dg = p['deck']; cv, cf = chains(P, a)
    return [p['base'], (deck_pose(dv, P, a), df, dg), (cv, cf, np.full(len(cf), GR.index('link')))]
if __name__ == '__main__':
    p = parts(P0)
    for k, (v, f, g) in p.items(): print(k, len(v), len(f))
    cv, cf = chains(P0, 0.0); print('chains lowered', len(cf), 'links', len(cf) // 12, 'raised', len(chains(P0, P0['ar'])[1]) // 12)
