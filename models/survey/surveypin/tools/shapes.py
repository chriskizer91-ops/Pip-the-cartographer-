# Faceted game shapes of the survey pin (K0 cartographer's kit, top row left): a brass survey pin standing in a cairn of grey stones,
# a red swallow-tail pennant flying from the pin, two grass tufts. Model frame: base at y = 0, the pin's axis at x = z = 0, facing +z,
# the pennant flying out along +x. Every builder returns (v, f) with faces wound outward.
# Everything is placed from the drawing (sheet pixels) through the drawing's camera (views.py): u = u0 + s a, v = v0 - s (y cos ph - d sin ph)
# where a = along the picture's right (Rh), d = toward the camera (Dh), both horizontal.
#  pin      one lathe of 8- and 6-sided rings: knob (cone, band, lower cone), neck, upper collar, stem, lower collar, flange
#  pennant  a swallow-tail sheet in the x-y plane (two faces 7 mm apart, front and back), a gentle fold across it
#  stones   faceted boulders: the convex hull of a jittered ring set inside an ellipsoid fitted to each drawn stone (ground stones
#           flattened onto y = 0; upper stones sink into the ones below, so nothing floats)
#  grass    two tufts of three-sided blades, blade tips where the drawing shows them
import numpy as np, os, sys
from scipy.spatial import ConvexHull
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
CAM0 = dict(th=np.radians(30), ph=np.radians(13), s=250., u0=290.5, v0=430.)
def axes(cam):
    th = cam['th']; return np.array([np.cos(th), 0, -np.sin(th)]), np.array([np.sin(th), 0, np.cos(th)])
def y_at(cam, v, d=0.0):
    """height of a point at picture row v, depth d (toward the camera)"""
    return ((cam['v0'] - v) / cam['s'] + d * np.sin(cam['ph'])) / np.cos(cam['ph'])
def pic3(cam, u, v, d):
    Rh, Dh = axes(cam); a = (u - cam['u0']) / cam['s']; return a * Rh + y_at(cam, v, d) * np.array([0, 1., 0]) + d * Dh
# ---------------- pin: lathe profile (picture row of the ring's sides, half-width px, sides)
PIN = [  # (v, r px, sides, tag)
    (57, 0, 8, 'tip'), (71, 31, 8, 'k1'), (81, 31, 8, 'k2'), (96, 12.5, 8, 'k3'),          # knob: cone, band, lower cone to the neck
]
def ring(y, r, n, ph=0.0):
    a = ph + 2 * np.pi * np.arange(n) / n; return np.stack([r * np.sin(a), np.full(n, y), r * np.cos(a)], 1)
def lathe(prof, close_top=True, close_bot=False):
    """prof: [(y, r, n)] top to bottom, all rings with the same n; a point (r = 0) at the top closes it"""
    V = []; F = []; idx = []
    for y, r, n in prof:
        if r == 0: idx.append(len(V)); V.append([0, y, 0])
        else: idx.append(len(V)); V += list(ring(y, r, n, np.pi / n))
    n = prof[-1][2]
    for i in range(len(prof) - 1):
        a, b = idx[i], idx[i + 1]
        if prof[i][1] == 0: F += [(a, b + (k + 1) % n, b + k) for k in range(n)]
        else: F += G.band(a, b, n)
    if close_top and prof[0][1] > 0: F += [(idx[0], idx[0] + k, idx[0] + k + 1) for k in range(1, n - 1)]
    if close_bot: F += [(idx[-1], idx[-1] + k, idx[-1] + k + 1) for k in range(1, n - 1)]
    V = np.array(V, np.float64); F = np.array(F, np.int64)
    # orient away from the axis (caps: up / down)
    c = V[F].mean(1); out = c.copy(); out[:, 1] = 0
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); cap = np.abs(n_[:, 1]) > .98 * np.linalg.norm(n_, axis=1)
    out[cap] = 0; out[cap, 1] = np.sign(c[cap, 1] - V[:, 1].mean()) if False else 0
    for j in np.nonzero(cap)[0]:
        out[j] = (0, 1 if np.isclose(c[j, 1], V[:, 1].max()) or (close_top and np.isclose(c[j, 1], prof[0][0])) else -1, 0)
    bad = (n_ * out).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V.astype(F32), F
def pin(cam, P):
    k = 1 / cam['s']; Y = lambda v: y_at(cam, v)
    r = lambda px: px * k
    out = []
    # knob: tip, cone to the widest ring, the band, the lower cone down to the neck
    out.append(lathe([(Y(P['tip']), 0, 8), (Y(P['k1']), r(P['rk']), 8), (Y(P['k2']), r(P['rk']), 8), (Y(P['k3']), r(P['rn']) * 1.05, 8)], close_bot=True))
    out.append(lathe([(Y(P['c1']), r(P['rc1']), 6), (Y(P['c2']), r(P['rc1']), 6)], close_bot=True))                             # upper collar
    out.append(lathe([(Y(P['k3']) + .01, r(P['rs']) * P['rn'] / P['rs'], 6), (Y(P['c3']) - .01, r(P['rs']), 6)], close_top=False))   # neck + stem, one tube through the upper collar
    out.append(lathe([(Y(P['c3']), r(P['rc2']), 6), (Y(P['fl']) - .02, r(P['rc2']), 6)]))                                       # lower collar
    out.append(lathe([(Y(P['fl']), r(P['rf']), 8), (Y(P['fb']) - .03, r(P['rf']), 8)]))     # flange (its foot sinks into the top stone)
    return G.merge(out)
PIN0 = dict(tip=57, k1=71, k2=81, k3=96, rk=31, rn=12, c1=111, c2=135, rc1=19.5, rs=13.5, c3=219, rc2=17.5, fl=245, fb=262, rf=45)
# ---------------- pennant (sheet px of its outline, the pole edge at x = 0)
FLAG = dict(A=(305, 108), B=(305, 157), C=(305, 205), D=(388, 123), E=(372, 162), Fb=(385, 196), Gt=(471, 143), H=(421, 176), I=(458, 208))
FTRI = [('A', 'D', 'E'), ('A', 'E', 'B'), ('B', 'E', 'Fb'), ('B', 'Fb', 'C'), ('D', 'Gt', 'H'), ('D', 'H', 'E'), ('E', 'H', 'Fb'), ('Fb', 'H', 'I')]
FOLD = dict(A=0, B=0, C=0, D=.05, E=.03, Fb=.05, Gt=-.03, H=-.04, I=-.03)          # z (m): a gentle fold
def pennant(cam, P=None, thick=.007):
    th, ph, s = cam['th'], cam['ph'], cam['s']; keys = list(FLAG); V = []
    for kk in keys:
        u, v = FLAG[kk]; x = (u - cam['u0'] - 14) / (s * np.cos(th)) if kk in 'ABC' else (u - cam['u0']) / (s * np.cos(th))
        if kk in 'ABC': x = 0.0
        z = FOLD[kk]; x = x + z * np.tan(th) if kk not in 'ABC' else x       # keep the picture position with the fold
        # v = v0 - s (y cos ph - x sin th sin ph - z cos th sin ph)
        y = ((cam['v0'] - v) / s + x * np.sin(th) * np.sin(ph) + z * np.cos(th) * np.sin(ph)) / np.cos(ph)
        V.append([x, y, z])
    V = np.array(V); n = len(V); idx = {k: i for i, k in enumerate(keys)}
    Ff = [(idx[a], idx[b], idx[c]) for a, b, c in FTRI]
    Vb = V.copy(); Vb[:, 2] -= thick
    V2 = np.vstack([V + [0, 0, thick / 2], Vb + [0, 0, thick / 2]]); F2 = []
    for a, b, c in Ff: F2 += [(a, b, c), (c + n, b + n, a + n)]
    V2 = V2.astype(F32); F2 = np.array(F2, np.int64)
    G_ = G.orient_dir(V2, F2[0::2], (0, 0, 1)); B_ = G.orient_dir(V2, F2[1::2], (0, 0, -1))
    return V2, np.vstack([G_[1], B_[1]])
# ---------------- stones: (u centre, v centre, half u, half v px, depth d m, depth half c m, ground?, seed)
STONES0 = [   # ground: 'vis' = its drawn bottom is where it meets the ground (depth and height follow from the drawn top and bottom),
              # 'foot' = its bottom is hidden behind the front stones (it reaches down to the ground there), 'rest' = sits on others
    (290, 299, 83, 40, .02, .30, 'rest', 1),     # top stone under the flange
    (231, 367, 46, 45, .16, .22, 'foot', 2),     # middle left
    (341, 349, 64, 39, .10, .26, 'foot', 3),     # middle right
    (290, 423, 68, 38, 0, .20, 'vis', 4),        # bottom front, big
    (194, 431, 29, 21, 0, .14, 'vis', 5),        # bottom left
    (150, 427, 22, 14, 0, .10, 'vis', 6),        # far left pebble
    (403, 440, 29, 17, 0, .12, 'vis', 7),        # right front pebble
    (445, 433, 13, 12, 0, .07, 'vis', 8),        # far right pebble
    (290, 368, 85, 46, -.22, .30, 'foot', 9),    # back stone (not drawn: holds the top stone up from behind, closes the back)
]
def stone(cam, st, P=None):
    uc, vc, hu, hv, d, c, ground, seed = st; rng = np.random.default_rng(seed); Rh, Dh = axes(cam); s = cam['s']; ph = cam['ph']
    a = hu / s; b = np.sqrt(max((hv / s) ** 2 - (c * np.sin(ph)) ** 2, (hv / s * .4) ** 2)) / np.cos(ph)
    cen = pic3(cam, uc, vc, d)
    if ground == 'vis':
        d = (vc + hv - cam['v0']) / (s * np.sin(ph)) - c; b = ((cam['v0'] - (vc - hv)) / s + d * np.sin(ph)) / (2 * np.cos(ph))
        cen = (uc - cam['u0']) / s * Rh + d * Dh + np.array([0, b * .92, 0])
    # points: a top, an upper ring, the equator ring and a lower ring (on the ground for ground stones); fewer points on small stones
    pts = []
    big = hu > 55; peb = hu < 30
    rings = [(.97, .3, 1, .0), (.6, .8, 5 if big else 4 if not peb else 3, .12), (.0, 1.0, 6 if big else 5 if not peb else 4, .1),
             (-.6, .85, 4 if not peb else 3, .1)]
    for yy, rr, n, j in rings:
        ang = rng.uniform(0, 2 * np.pi) + 2 * np.pi * np.arange(n) / n + rng.uniform(-.25, .25, n)
        for t in ang:
            rr_ = rr * (1 + rng.uniform(-j, j)); p = cen + Rh * a * rr_ * np.cos(t) + Dh * c * rr_ * np.sin(t) + np.array([0, b * (yy + rng.uniform(-.08, .08)), 0])
            if yy < 0 and ground != 'rest': p = cen * [1, 0, 1] + Rh * a * rr_ * np.cos(t) + Dh * c * rr_ * np.sin(t) - [0, .01, 0]   # on the ground
            pts.append(p)
    pts = np.array(pts)
    h = ConvexHull(pts); f = h.simplices.copy(); v = pts
    n_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n_ * (v[f].mean(1) - pts.mean(0))).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    n_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n_ /= np.linalg.norm(n_, axis=1, keepdims=True)
    if ground in ('vis', 'foot'): f = f[~((n_[:, 1] < -.95) & (v[f][:, :, 1].max(1) < .005))]      # the flat bottom on the ground
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used))
    return v[used].astype(F32), rm[f]
# ---------------- grass: tuft ground centre (u, v px at depth d), blade tips (u, v px), depth d
GRASS0 = [
    dict(c=(170, 418), d=.18, tips=[(143, 341), (127, 373), (172, 365)], sp=.11),
    dict(c=(408, 430), d=.30, tips=[(443, 345), (467, 387), (365, 392), (386, 375)], sp=.12),
]
def tuft(cam, g):
    """blades: an outer face from two ground points (the valleys between blades) up to the tip, two inner faces to the low centre"""
    c = pic3(cam, g['c'][0], g['c'][1], g['d']); c[1] = 0.0; Rh, Dh = axes(cam); s = cam['s']
    tips = []
    for u, v in g['tips']:
        a = (u - cam['u0']) / s; base = c.copy(); dd = float(base @ Dh)
        tips.append(a * Rh + dd * Dh + np.array([0, y_at(cam, v, dd), 0]))
    tips = np.array(tips); K = len(tips)
    ang = np.arctan2((tips - c) @ Dh, (tips - c) @ Rh) + 0 * np.arange(K)
    # give each blade its own direction round the tuft (alternate front / back so it reads as a clump)
    dirs = np.array([np.cos(t) for t in ang]); order = np.argsort(dirs); tips = tips[order]; K = len(tips)
    for i in range(K): tips[i] += Dh * (.05 if i % 2 else -.05)
    az = np.array([np.arctan2((t - c) @ Dh, (t - c) @ Rh) for t in tips]); o = np.argsort(az); tips = tips[o]; az = az[o]
    V = list(tips)
    for k in range(K):
        a0 = az[k]; a1 = az[(k + 1) % K] + (2 * np.pi if k == K - 1 else 0); am = (a0 + a1) / 2
        V.append(c + (Rh * np.cos(am) + Dh * np.sin(am)) * g['sp'] - [0, .02, 0])
    V.append(c + [0, .08, 0]); ctr = 2 * K; F = []
    for k in range(K):
        vl, vr = K + (k - 1) % K, K + k; F += [(vl, k, vr), (vr, k, ctr), (ctr, k, vl)]
    return G.orient_out(np.array(V, F32), np.array(F, np.int64), c + [0, .03, 0])
def drop_buried(parts, solids):
    """drop faces lying wholly inside the other convex solids (centre and all three corners buried)"""
    from scipy.spatial import Delaunay
    hulls = [Delaunay(np.asarray(v, np.float64)) for v, f in solids]; out = []
    for i, (v, f) in enumerate(parts):
        A = np.asarray(v, np.float64)[f]; pts = [A.mean(1)] + [A[:, k] * .9 + A.mean(1) * .1 for k in range(3)]; bur = np.ones(len(f), bool)
        for p in pts:
            inn = np.zeros(len(f), bool)
            for j, h in enumerate(hulls):
                if solids[j][0] is v: continue
                inn |= h.find_simplex(p) >= 0
            bur &= inn
        out.append((v, f[~bur]))
    return out
def parts_custom(cam, P, ST, GR):
    out = {}
    out['pin'] = pin(cam, P)
    out['pennant'] = pennant(cam)
    st = [stone(cam, s) for s in ST]
    st = drop_buried(st, st)
    out['stones'] = G.merge(st)
    out['grass'] = G.merge([tuft(cam, g) for g in GR])
    return out
def supports(cam, ST):
    """each stone: touching the ground, or some of its points inside another stone (nothing floats)"""
    from scipy.spatial import Delaunay
    st = [stone(cam, s) for s in ST]; res = []
    for i, (v, f) in enumerate(st):
        if v[:, 1].min() < .005: res.append('ground'); continue
        hit = [j for j, (w, g) in enumerate(st) if j != i and (Delaunay(np.asarray(w, np.float64)).find_simplex(np.asarray(v, np.float64)) >= 0).any()]
        res.append('rests on %s' % hit if hit else 'FLOATING')
    return res
if __name__ == '__main__':
    p = parts_custom(CAM0, PIN0, STONES0, GRASS0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values())); print(supports(CAM0, STONES0))
