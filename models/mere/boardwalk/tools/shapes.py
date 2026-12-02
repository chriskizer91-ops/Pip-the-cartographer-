# Boardwalk-on-stilts game shapes (low poly, K4 wetland kit, bottom row, right), built in drawing metres in the model frame
# (base y = 0 = the stilt feet, centred on x = 0, the walk along z, the drawn near end at +z). sculpt.py scales the result so the deck is
# exactly 4 m long (ends flush at z = -2 / +2).
#   deck     one flat plank deck: a box, top (the floor) + 2 long sides + 2 ends + bottom                                12
#            (the plank boards, their gaps and nail heads are painted from the drawing, not cut)
#   posts    six square stilts in three pairs (one each side of the deck, standing up through its edge to a
#            cap above it): 4 sides + top each (feet in the water, open)                                         6 x 10 = 60
#   blocks   a bolted clamp block on the outer face of every stilt at the deck's edge: 5 faces (not the one         6 x 10 = 60
#            against the stilt)
#   bolts    the big rivet / bolt head on each clamp block: 4-sided pyramid                                       6 x 4 = 24
#   stones   two pale stones stuck to the mossy foot of each stilt (placed where the drawing shows the two
#            biggest of each stilt): 3-sided pyramid each, base buried in the stilt                              12 x 3 = 36
#   Total 192 triangles.
import numpy as np
import views as V, geo as G
F32 = np.float32
P0 = dict(th=np.radians(53.), ph=np.radians(17.), s=100., u0=1231., v0=912.,
          hw=.86, h=1.55, t=.33, zf=2.25, zb=-2.2,                 # deck: half width, top height, thickness, front (+z) and back z
          xp=.95, pw=.17, zp=(2.0, 0., -2.0), pt=.33,              # stilts: centre |x|, half size, z of the three pairs, cap above the deck
          bh=.30, bo=.08, bz=1.2, bd=.13)                          # clamp blocks (measured on the drawing, held): height, how far out from the stilt face,
                                                                   # z half size / pw, top below the deck top (they straddle the deck's edge)
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
def box(lo, hi, skip=()):
    """axis box lo..hi; skip faces by name: '-x', '+x', '-y', '+y', '-z', '+z'"""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); c = (lo + hi) / 2
    Vv = np.array([[(hi if (i >> k) & 1 else lo)[k] for k in range(3)] for i in range(8)])
    faces = {'-x': (0, 2, 6, 4), '+x': (1, 5, 7, 3), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 1, 3, 2), '+z': (4, 6, 7, 5)}
    F = []
    for nm, (a, b, cc, d) in faces.items():
        if nm in skip: continue
        F += [(a, b, cc), (a, cc, d)]
    return G.orient_out(Vv, F, c)
def deck(P):
    return box((-P['hw'], P['h'] - P['t'], P['zb']), (P['hw'], P['h'], P['zf']))
def post_xz(P):
    return [(sx * P['xp'], z) for z in P['zp'] for sx in (-1, 1)]
def posts(P):
    pw = P['pw']; return G.merge([box((x - pw, 0, z - pw), (x + pw, P['h'] + P['pt'], z + pw), skip=('-y',)) for x, z in post_xz(P)])
def block_box(P, x, z):
    pw, sx = P['pw'], np.sign(x); yb = P['h'] - P['bd']; zh = pw * P['bz']
    xa, xb = x + sx * pw, x + sx * (pw + P['bo'])
    return (min(xa, xb), yb - P['bh'], z - zh), (max(xa, xb), yb, z + zh), ('-x' if sx > 0 else '+x')
def blocks(P):
    out = []
    for x, z in post_xz(P):
        lo, hi, sk = block_box(P, x, z); out.append(box(lo, hi, skip=(sk,)))
    return G.merge(out)
def bolts(P, r=None, hgt=None):
    out = []
    for x, z in post_xz(P):
        lo, hi, _ = block_box(P, x, z); sx = np.sign(x); r_ = r or P['bh'] * .26; hg = hgt or r_ * .8
        c = np.array([hi[0] if sx > 0 else lo[0], (lo[1] + hi[1]) / 2, z])
        out.append(G.pyramid(c, (sx, 0, 0), (0, 1, 0), r_, hg, K=4, rot=np.pi / 4))
    return G.merge(out)
STONES = None          # [(post index, face normal (3,), point on the face (3,), radius)] filled in by sculpt.py from the drawing
def stones(P, S=None):
    S = STONES if S is None else S
    if not S: return np.zeros((0, 3), F32), np.zeros((0, 3), np.int64)
    out = []
    for i, n, c, r in S:
        t = np.cross(n, (0, 1., 0)) if abs(n[1]) < .9 else np.array([1., 0, 0])
        out.append(G.pyramid(np.asarray(c), n, t, r, r * .9, K=3, rot=.4 + i))
    return G.merge(out)
def build(P=None, with_small=True):
    P = P0 if P is None else P
    p = {'deck': deck(P), 'posts': posts(P), 'blocks': blocks(P)}
    if with_small: p['bolts'] = bolts(P); p['stones'] = stones(P)
    return p
def tojson(P): return {k: (np.asarray(v, float).tolist() if isinstance(v, (tuple, list, np.ndarray)) else float(v)) for k, v in P.items()}
def unjson(d):
    P = dict(d); P['zp'] = tuple(d['zp']); return P
if __name__ == '__main__':
    p = build(); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()))
