# Inkwell Quill game shapes (I1 key items, row 4: front, edge, back), measured in front-view pixels and scaled to metres.
# Frame (like the Clover Blade): origin = the grip (centre of the teal band on the collar, where Pip's paw closes), the quill along +y
# (feather up, nib and drop down at -y), the feather's drawn face toward +z, it curves toward +x at the top.
# Parts (paint sources):
#   'feather' - the cream-and-white vanes: ONE faceted solid cut from the front view's outline (Delaunay facets fanning from the
#               shaft to the vane edges), a ridge along the shaft (front +T, back -T); the vane edges sweep back by CURL_L / CURL_R
#               (px of depth per px from the shaft) and the whole feather bends in depth by BEND (px at the tip) - picked by the edge view.
#   'collar'  - 8-sided gold top ring, teal band (with the gem, painted), gold bottom ring.
#   'nib'     - the gold pen nib: 8-sided, widening to the shoulders then to a point (its lower half glows).
#   'drop'    - the small drop of light hanging under the nib (glows).
# Game pieces: body = feather + collar + nib, drop = drop.
import numpy as np, os, cv2
F32 = np.float32
CX, CY = 201.5, 887.0                 # the grip (front-view sheet px): middle of the teal band
TIP_Y, NIB_Y = 712.0, 950.0           # feather tip and nib tip rows (front view)
LENGTH = 0.40                         # card: about 0.4 m long (nib tip to feather tip)
K = LENGTH / (NIB_Y - TIP_Y)          # metres per front-view px
T = float(os.environ.get('QL_T', 4.0))            # half thickness of the feather along the shaft (px)
BEND = float(os.environ.get('QL_BEND', 0.0))      # feather bend in depth at the tip (px, + = toward +z)
CURL_L = float(os.environ.get('QL_CL', 0.0))      # left vane (-x side) edge sweep (px of z per px from the shaft)
CURL_R = float(os.environ.get('QL_CR', 0.0))      # right vane (+x side)
NIB_DX = -6.0                         # the nib tip and drop sit a little to -x (front view: the nib leans left)
# shaft (rachis) in the front view: quadratic curve from the collar top to the feather tip
P0, P1, P2 = np.array([201., 868.]), np.array([193., 810.5]), np.array([282., 713.])
def spine(t): t = np.asarray(t)[:, None]; return (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t ** 2 * P2
# 8-sided rings (y px, half width x, half depth z), measured from the front (x) and edge (z) views
COLLAR = [(867.0, 19.5, 17.0), (880.0, 19.5, 17.0), (880.0, 15.5, 13.0), (893.0, 15.5, 13.0), (893.0, 18.0, 16.0), (902.0, 18.0, 16.0),
          (902.0, 13.5, 10.0)]
NIB = [(902.0, 13.5, 10.0), (920.0, 19.0, 13.0)]
DROP = [(966.0, 7.0, 7.0), (973.0, 6.5, 6.5)]
DROP_TOP, DROP_BOT = 955.5, 977.5
_fm = {}
def feather_mask():
    if 'm' in _fm: return _fm['m']
    import views as V
    rgb, fg, _ = V.sheet(); m = fg['f'].copy(); m[867:] = False
    m[860:872, 196:207] = True                                          # the shaft stub runs on into the collar
    lab, n = __import__('scipy.ndimage', fromlist=['label']).label(m); sz = np.bincount(lab.ravel())[1:]; m = lab == 1 + int(np.argmax(sz))
    _fm['m'] = m; return m
def ring(y, hx, hz, n=8, dx=0.0):
    a = np.pi / n + 2 * np.pi * np.arange(n) / n; k = 1 / np.cos(np.pi / n)
    return np.stack([CX + dx + hx * k * np.sin(a), np.full(n, y), hz * k * np.cos(a)], 1)
def sweep(rings, n=8, top=None, bot=None, dxs=None):
    """rings (y, hx, hz) -> quads between them; optional top / bottom apex points (y, dx)"""
    V = []; F = []
    for i, (y, hx, hz) in enumerate(rings): V.append(ring(y, hx, hz, n, 0.0 if dxs is None else dxs[i]))
    for i in range(len(rings) - 1):
        a0, b0 = i * n, (i + 1) * n
        for k in range(n):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % n, b0 + k, b0 + (k + 1) % n; F += [(a, a1, b1), (a, b1, b)]
    V = np.concatenate(V)
    if top is not None:
        V = np.vstack([V, [[CX + top[1], top[0], 0]]]); c = len(V) - 1; F += [(c, k, (k + 1) % n) for k in range(n)]
    if bot is not None:
        V = np.vstack([V, [[CX + bot[1], bot[0], 0]]]); c = len(V) - 1; b0 = (len(rings) - 1) * n; F += [(c, b0 + k, b0 + (k + 1) % n) for k in range(n)]
    return V, np.array(F, np.int64)
def orient_axis(v, f, axis_pt):
    """flip faces to point away from the nearest point on the item's axis (axis_pt(y) -> x of the axis)"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1)
    inner = np.c_[axis_pt(c[:, 1]), c[:, 1], np.zeros(len(c))]; out = c - inner
    flat = np.abs(n[:, 1]) > .97 * np.linalg.norm(n, axis=1)            # flat steps square to the axis: decided by the ring radii
    bad = (n * out).sum(1) < 0; f = f.copy(); f[bad & ~flat] = f[bad & ~flat][:, ::-1]; return f
def orient_steps(v, f, rings):
    """flat steps between rings at the same y: face toward the side of the smaller ring (up if the ring below is wider... )"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1); f = f.copy()
    for i in range(len(rings) - 1):
        (y0, hx0, _), (y1, hx1, _) = rings[i], rings[i + 1]
        if abs(y0 - y1) > 1e-6: continue
        want = 1.0 if hx1 > hx0 else -1.0       # in px y (down +): step out going down faces down (-y game = +y px) ... in px space +y is down
        sel = (np.abs(c[:, 1] - y0) < 1e-6) & (np.abs(n[:, 1]) > 1e-9)
        # surface facing direction in px-y: a step that widens going down faces up (px -y), one that narrows faces down (px +y)
        d = -1.0 if hx1 > hx0 else 1.0
        bad = sel & (n[:, 1] * d < 0); f[bad] = f[bad][:, ::-1]
    return f
def feather():
    from scipy.spatial import Delaunay
    m = feather_mask().astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)
    poly = cv2.approxPolyDP(c, 1.6, True)[:, 0].astype(np.float64)
    ts = np.linspace(.06, .9, 7); sp = spine(ts)
    pts = np.vstack([poly, sp]); no = len(poly)
    tri = Delaunay(pts).simplices
    H, W = m.shape
    def inside(p): return m[np.clip(p[:, 1].round().astype(int), 0, H - 1), np.clip(p[:, 0].round().astype(int), 0, W - 1)].astype(bool)
    ws = [(1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]
    cnt = sum(inside(np.einsum('k,tkd->td', np.array(w), pts[tri])).astype(int) for w in ws)
    tri = tri[(cnt >= 5) & inside(pts[tri].mean(1))]
    # depth: bend along the height, vane edges swept by their distance from the shaft, ridge along the shaft
    dense_sp = spine(np.linspace(0, 1, 200))
    def zof(p, ridge):
        h = np.clip((P0[1] - p[:, 1]) / (P0[1] - P2[1]), 0, 1); d = np.sqrt(((p[:, None] - dense_sp[None]) ** 2).sum(-1)); j = d.argmin(1)
        side = np.sign(p[:, 0] - dense_sp[j, 0]); dist = d[np.arange(len(p)), j]
        return BEND * h ** 2 + np.where(side < 0, CURL_L, CURL_R) * dist + ridge * (1 - .5 * h)
    zo = zof(poly, 0.0); zs = zof(sp, T); zb = zof(sp, -T)
    Vf = np.c_[pts, np.r_[zo, zs]]; Vb = np.c_[pts, np.r_[zo, zb]]
    nb = len(pts); V = np.vstack([Vf, Vb])
    Ff = tri.copy(); Fb = tri[:, ::-1] + nb
    # unused back outline duplicates are fine (the packer keeps only used vertices? keep it tidy: remap)
    F = np.vstack([Ff, Fb])
    used = np.unique(F); rm = -np.ones(len(V), int); rm[used] = np.arange(len(used)); V = V[used]; F = rm[F]
    # front faces toward +z, back toward -z (by which copy they came from)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    front = np.arange(len(F)) < len(Ff); want = np.where(front, 1.0, -1.0)
    bad = n[:, 2] * want < 0; F[bad] = F[bad][:, ::-1]
    # weld the outline vertices shared by front and back (same position) so the solid is closed
    key = np.round(V, 4); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    first = {}
    for i, k in enumerate(inv): first.setdefault(k, i)
    mp = np.array([first[k] for k in inv]); F = mp[F]
    used = np.unique(F); rm = -np.ones(len(V), int); rm[used] = np.arange(len(used)); V = V[used]; F = rm[F]
    return V, F
def build():
    out = {}
    v, f = sweep(COLLAR, top=(COLLAR[0][0], 0.0)); f = orient_axis(v, f, lambda y: np.full_like(y, CX)); f = orient_steps(v, f, COLLAR)
    # the top cap faces up (px -y)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1); cap = (np.abs(c[:, 1] - COLLAR[0][0]) < 1e-6) & (n[:, 1] > 0); f[cap] = f[cap][:, ::-1]
    out['collar'] = (v, f)
    v, f = sweep(NIB, bot=(NIB_Y, NIB_DX), dxs=[0.0, NIB_DX * (NIB[1][0] - NIB[0][0]) / (NIB_Y - NIB[0][0])])
    out['nib'] = (v, orient_axis(v, f, lambda y: CX + NIB_DX * np.clip((y - NIB[0][0]) / (NIB_Y - NIB[0][0]), 0, 1)))
    v, f = sweep(DROP, n=6, top=(DROP_TOP, NIB_DX), bot=(DROP_BOT, NIB_DX), dxs=[NIB_DX, NIB_DX])
    out['drop'] = (v, orient_axis(v, f, lambda y: np.full_like(y, CX + NIB_DX)))
    out['feather'] = feather()
    return out
NAMES = ['feather', 'collar', 'nib', 'drop']
GAME = {'body': ['feather', 'collar', 'nib'], 'drop': ['drop']}
def to_game(v):
    v = np.asarray(v, np.float64); return np.stack([(v[:, 0] - CX) * K, (CY - v[:, 1]) * K, v[:, 2] * K], 1).astype(F32)
def parts():
    out = {}
    for n, (v, f) in build().items():
        f = np.asarray(f, np.int64).copy(); f = f[:, ::-1]          # px y points down: mirroring y flips the winding back
        out[n] = (to_game(v), f)
    return out
if __name__ == '__main__':
    import sys; sys.path.insert(0, os.path.dirname(__file__))
    p = parts(); tot = 0
    for n, (v, f) in p.items():
        nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1)
        print(n, len(v), len(f), np.round(v.min(0), 3), np.round(v.max(0), 3)); tot += len(f)
    print('total', tot, 'K', K)
