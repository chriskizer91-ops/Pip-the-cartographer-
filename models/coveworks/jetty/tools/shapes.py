# Faceted game shapes of the wooden jetty (base at y = 0, centred on the four posts' footprint, the deck running along z with its
# near end at +z, the planks lying across x; 1 unit = 1 m after sculpt.py scales it). Every builder returns (v, f) wound outward;
# parts_custom(P, EO) returns {part: (v, f)} from one parameter dict P and the per-plank end offsets EO (fitted in fit.py).
#  posts   four square timbers (FL = -x +z, FR = +x +z, BL = -x -z, BR = +x -z), each from inside its stone up to its own top
#  stones  four blue-grey footing blocks, one under each post, a little wider than the post
#  ropes   two rope turns round each post just under the deck (in - out - in profile, so each turn is a closed ridge)
#  planks  six thick planks lying across x side by side (the fifth is narrow, as drawn), small gaps between them, their ends
#          staggered a little (EO), the deck top flat at y = dy
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
POSTS = ['FL', 'FR', 'BL', 'BR']
PW = [42, 43, 42, 43, 24, 43]           # drawn plank widths along the deck (sheet px, front to back), measured from the grooves
P0 = dict(xl=-1.52, xr=1.52, zf=2.7, zb=-2.7, pw=.32, sw=.37, sh=.62, h0=2.3, h1=2.3, h2=2.5, h3=2.5,
          dy=1.75, tp=.3, zd0=2.9, zd1=-2.6, xd0=-1.2, xd1=1.2, rd=.5, rh=.5, tr=.07, gap=.035,
          ox0=0., oz0=0., ox1=0., oz1=0., ox2=0., oz2=0., ox3=0., oz3=0.)   # per-post nudges off the rectangle (the drawing's posts are not quite one)
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def post_xz(P):
    base = {'FL': (P['xl'], P['zf']), 'FR': (P['xr'], P['zf']), 'BL': (P['xl'], P['zb']), 'BR': (P['xr'], P['zb'])}
    return {k: (base[k][0] + P.get('ox%d' % i, 0.), base[k][1] + P.get('oz%d' % i, 0.)) for i, k in enumerate(POSTS)}
def post_h(P): return {'FL': P['h0'], 'FR': P['h1'], 'BL': P['h2'], 'BR': P['h3']}
def box(x0, x1, y0, y1, z0, z1, bottom=False):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    if bottom: fc['-y'] = (0, 4, 5, 1)
    for q in fc.values(): F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def ring_wrap(levels, hx, hz, c):
    """rope turns round a square post: levels = [(height, out)], out = how far past the post's faces (negative = buried a little).
    4 corners per level; faces between levels (no caps: the first and last level are buried in the post)"""
    V = []
    for a, o in levels:
        oc = o * .72 if o > 0 else o
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append((c[0] + sx * (hx + oc), a, c[2] + sz * (hz + oc)))
    F = []
    for i in range(len(levels) - 1): F += G.band(4 * i, 4 * (i + 1), 4)
    V = np.array(V, F32); F = np.array(F, np.int64); cen = V[F].mean(1)
    inside = np.stack([np.full(len(F), c[0]), cen[:, 1], np.full(len(F), c[2])], 1)
    return G.orient_out(V, F, inside)
def turns(a0, h, k, out, sink=.012, gap=.008):
    """levels of k rope turns from height a0 upward: buried at both ends, just proud of the timber between turns"""
    lv = [(a0, -sink)]
    for i in range(k): lv += [(a0 + h * (i + .5), out), (a0 + h * (i + 1), -sink if i == k - 1 else gap)]
    return lv
def plank_z(P):
    """front / back z of each plank (front = +z), the drawn widths shared out over the deck's length, gaps between them"""
    w = np.array(PW, np.float64); edges = P['zd0'] - (P['zd0'] - P['zd1']) * np.r_[0, np.cumsum(w)] / w.sum(); g = P['gap'] / 2
    return [(edges[i] - (g if i > 0 else 0), edges[i + 1] + (g if i < len(w) - 1 else 0)) for i in range(len(w))]
def parts_custom(P, EO=None):
    if EO is None: EO = np.zeros((len(PW), 2))
    xz = post_xz(P); hh = post_h(P); out = {}
    posts, stones, ropes = [], [], []
    for k in POSTS:
        x, z = xz[k]; pw, sw = P['pw'], P['sw']
        posts.append(box(x - pw, x + pw, P['sh'] * .6, hh[k], z - pw, z + pw))
        stones.append(box(x - sw, x + sw, 0, P['sh'], z - sw, z + sw))
        top = hh[k] - P['rd']; ropes.append(ring_wrap(turns(top - P['rh'], P['rh'] / 2, 2, P['tr']), pw, pw, (x, 0, z)))
    out['posts'] = G.merge(posts); out['stones'] = G.merge(stones); out['ropes'] = G.merge(ropes)
    pl = []
    for i, (z0, z1) in enumerate(plank_z(P)):
        pl.append(box(P['xd0'] + EO[i][0], P['xd1'] + EO[i][1], P['dy'] - P['tp'], P['dy'], z1, z0, bottom=True))
    out['planks'] = G.merge(pl)
    return out
def drop_buried(v, f, solids):
    """drop faces whose centre lies inside one of the solids (axis boxes given as (lo, hi))"""
    c = np.asarray(v, np.float64)[f].mean(1); bur = np.zeros(len(f), bool)
    for lo, hi in solids: bur |= np.all((c > np.asarray(lo) + 1e-4) & (c < np.asarray(hi) - 1e-4), 1)
    return f[~bur]
def post_boxes(P):
    xz = post_xz(P); hh = post_h(P); return [((x - P['pw'], P['sh'] * .6, z - P['pw']), (x + P['pw'], hh[k], z + P['pw'])) for k, (x, z) in xz.items()]
if __name__ == '__main__':
    p = parts_custom(P0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()))
