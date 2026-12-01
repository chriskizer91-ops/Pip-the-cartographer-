# Watermill game shapes, measured from the four drawings of H1_watermill.png (front, side, back, three-quarter).
# Built in a "build frame" (x = 0 on the ridge, z = 0 in the middle of the house, base y = 0, 1 unit = 1 m at 46 px per metre on the
# sheet); parts() then moves everything so the whole footprint is centred on the origin (OFF).
# Every part: (name, kind, piece, v, f) with faces wound outward. kind = which drawn colours may paint it (paint.py), piece = the game piece
# it is baked into (body = everything that stays still, wheel, door, vane, water).
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
S_PX = 46.0                                   # px per metre on the sheet (ridge 8 m above the ground line)
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, skip=()):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32)
    FC = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, q in FC.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def frame_box(c, ex, ey, ez, skip_ends=False):
    c, ex, ey, ez = (np.asarray(a, np.float64) for a in (c, ex, ey, ez))
    V = np.array([c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], F32)
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    if skip_ends: Q = Q[2:]
    F = []
    for q in Q: F += quad(*q)
    return G.orient_out(V, F, c)
def beam(a, b, w, t, up=(0, 1., 0), ends=True):
    """box from a to b: width w across (perpendicular to up), thickness t along up"""
    a, b, up = (np.asarray(x, np.float64) for x in (a, b, up)); d = b - a; L = np.linalg.norm(d); d /= L
    s = np.cross(up, d); s /= np.linalg.norm(s); u = np.cross(d, s)
    return frame_box((a + b) / 2, d * L / 2, s * w / 2, u * t / 2, skip_ends=not ends)
def prism(poly, axis, a0, a1, caps=True):
    """extrude a 2D polygon (convex or simple; triangulated by ear clipping) along a world axis ('x' or 'z') from a0 to a1.
    poly coordinates: for axis 'z' they are (x, y); for axis 'x' they are (z, y)."""
    P = np.asarray(poly, np.float64); n = len(P)
    def to3(p, a): return (p[0], p[1], a) if axis == 'z' else (a, p[1], p[0])
    V = [to3(p, a0) for p in P] + [to3(p, a1) for p in P]; F = []
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sg = 1 if area > 0 else -1
    want = []
    for i in range(n):
        j = (i + 1) % n; F += quad(i, j, n + j, n + i); e = P[j] - P[i]; nn = np.array([e[1], -e[0]]) * sg
        w3 = np.array(to3(nn, 0.0)); want += [w3, w3]
    V = np.array(V, F32); F = np.array(F, np.int64); want = np.array(want)
    nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    if caps:
        T = earclip(P); ax = np.array((0, 0, 1.)) if axis == 'z' else np.array((1., 0, 0))
        _, Fb = G.orient_dir(V, T, -ax * np.sign(a1 - a0)); _, Ft = G.orient_dir(V, np.asarray(T) + n, ax * np.sign(a1 - a0))
        F = np.vstack([F, Fb, Ft])
    return V, F
def earclip(P):
    P = np.asarray(P, np.float64); idx = list(range(len(P))); T = []
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sg = 1 if area > 0 else -1
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 1000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(P[i0], P[i1], P[i2]) * sg <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                if (cross(P[i0], P[i1], P[j]) * sg > 0 and cross(P[i1], P[i2], P[j]) * sg > 0 and cross(P[i2], P[i0], P[j]) * sg > 0): ok = False; break
            if ok: T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def ngon_prism(c, axis, r, a0, a1, N=8, phase=None, caps=(True, True)):
    """N-sided prism along world axis 'x' (cross-section in z-y) from a0 to a1 around centre c (2 coords of the cross plane: (z, y))"""
    ph = np.pi / N if phase is None else phase; ang = ph + 2 * np.pi * np.arange(N) / N
    poly = [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in ang]
    V, F = prism(poly, axis, a0, a1, caps=True)
    if not all(caps):
        nside = 2 * N; keep = list(range(nside)); nc = N - 2
        if caps[0]: keep += list(range(nside, nside + nc))
        if caps[1]: keep += list(range(nside + nc, nside + 2 * nc))
        F = F[keep]
    return V, F
def ring(cx, cy, cz, Ro, Ri, x0, x1, N=16, phase=0.0):
    """flat annulus (N-gon) in the z-y plane, thickness from x0 to x1: outer, inner and both flat faces"""
    a = phase + 2 * np.pi * np.arange(N) / N; V = []
    for x in (x0, x1):
        for R in (Ro, Ri): V += [(x, cy + R * np.sin(t), cz + R * np.cos(t)) for t in a]
    V = np.array(V, F32); F = []; o0, i0, o1, i1 = 0, N, 2 * N, 3 * N; W = []
    for k in range(N):
        j = (k + 1) % N; am = phase + 2 * np.pi * (k + .5) / N; rad = np.array([0, np.sin(am), np.cos(am)])
        F += quad(o0 + k, o0 + j, o1 + j, o1 + k); W += [rad, rad]
        F += quad(i0 + k, i0 + j, i1 + j, i1 + k); W += [-rad, -rad]
        F += quad(o0 + k, o0 + j, i0 + j, i0 + k); W += [np.array((-1., 0, 0))] * 2
        F += quad(o1 + k, o1 + j, i1 + j, i1 + k); W += [np.array((1., 0, 0))] * 2
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V, F
def quad_panel(c, a, b, normal):
    """flat rectangle centre c spanned by half vectors a, b, facing normal (2 triangles)"""
    c, a, b = (np.asarray(x, np.float64) for x in (c, a, b)); V = np.array([c - a - b, c + a - b, c + a + b, c - a + b], F32)
    return G.orient_dir(V, [(0, 1, 2), (0, 2, 3)], normal)
def leaf(c, n, d, L, w, fold=.3):
    c, n, d = (np.asarray(x, np.float64) for x in (c, n, d)); n /= np.linalg.norm(n); d = d - n * np.dot(d, n); d /= np.linalg.norm(d); s = np.cross(n, d)
    V = [c - d * L * .45, c + d * L * .55, c + s * w / 2 + n * w * fold * .3, c - s * w / 2 + n * w * fold * .3, c + n * w * fold]
    return G.orient_dir(np.array(V, F32), [(0, 4, 2), (4, 1, 2), (0, 3, 4), (4, 3, 1)], n)

# ------------------------------------------------------------------ measurements (build frame, metres)
P = dict(
    wx0=-3.05, wx1=2.9, wz=3.68, plinth=.95,
    ridge=8.15, rxL=-3.4, ryL=5.75, rxR=4.4, ryR=6.1, rt=.42, rz0=-3.98, rz1=3.95,
    deckY=1.4, deckZ=6.45, deckX0=-5.35, deckX1=3.35,
    wheelX0=3.35, wheelX1=5.7, wheelY=2.35, wheelZ=-1.28, wheelR=2.6, wheelRi=2.1,
)
def roof_y(x):
    """top surface of the main roof at x (build frame)"""
    if x < 0: return P['ridge'] + (P['ridge'] - P['ryL']) / (0 - P['rxL']) * x
    return P['ridge'] - (P['ridge'] - P['ryR']) / P['rxR'] * x
def roof_under(x):
    yt = P['ridge'] - P['rt'] * 1.15
    if x < 0: return yt + (yt - (P['ryL'] - P['rt'])) / (0 - P['rxL']) * x
    return yt - (yt - (P['ryR'] - P['rt'])) / P['rxR'] * x
WINDOWS = {   # name: (wall, centre-line coords, glass (a0, a1, y0, y1), shutters ((a0,a1),(a0,a1)) or None, flower box (a0, a1, y0, y1) or None)
    'wfu': ('front', (-.35, .52, 5.74, 6.7), ((-.87, -.35), (.52, 1.0)), (-.61, .74, 5.04, 5.48)),
    'wfl': ('front', (.17, 1.28, 2.65, 3.74), ((-.46, .17), (1.28, 1.93)), (.0, 1.63, 1.86, 2.28)),
    'wsd': ('side', (1.46, 2.33, 4.52, 5.39), ((1.11, 1.46), (2.33, 2.74)), (1.39, 2.48, 3.92, 4.42)),
    'wbl': ('back', (.83, 1.65, 2.74, 3.67), ((.35, .83), (1.65, 2.13)), (.65, 2.15, 1.98, 2.4)),
    'wbr': ('back', (-1.61, -.87, 2.74, 3.67), ((-2.13, -1.61), (-.87, -.39)), (-1.96, -.4, 1.98, 2.4)),
    'wbu': ('back', (-.59, .35, 5.04, 6.07), None, None),
}
def wall_pt(wall, a, y, off):
    """point on a wall face: front (z = wz, a = x), back (z = -wz, a = x), side (+x wall, a = z); off = out from the face"""
    if wall == 'front': return np.array((a, y, P['wz'] + off))
    if wall == 'back': return np.array((a, y, -P['wz'] - off))
    return np.array((P['wx1'] + off, y, a))
def wall_box(wall, a0, a1, y0, y1, o0, o1, skip_back=True):
    p0 = wall_pt(wall, a0, y0, o0); p1 = wall_pt(wall, a1, y1, o1); lo = np.minimum(p0, p1); hi = np.maximum(p0, p1)
    sk = ()
    if skip_back: sk = {'front': ('-z',), 'back': ('+z',), 'side': ('-x',)}[wall]
    return box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], skip=sk)
def wall_normal(wall): return {'front': (0, 0, 1.), 'back': (0, 0, -1.), 'side': (1., 0, 0)}[wall]

def build(ivy=None):
    """all parts in the build frame: list of (name, kind, piece, v, f)"""
    out = []
    def add(name, kind, piece, vf):
        if isinstance(vf, list): vf = G.merge(vf)
        out.append((name, kind, piece, np.asarray(vf[0], F32), np.asarray(vf[1], np.int64)))
    x0, x1, wz = P['wx0'], P['wx1'], P['wz']
    # ---------------- house walls (plaster): a pentagon through the gable, under the roof
    tL = roof_under(x0) - .04; tR = roof_under(x1) - .04
    add('walls', 'plaster', 'body', prism([(x0, P['plinth'] - .02), (x1, P['plinth'] - .02), (x1, tR), (0, roof_under(0) - .04), (x0, tL)], 'z', -wz, wz))
    # the porch's back wall (the house front carried on to the porch's left end) and its left end wall, both plastered
    px0 = -5.1; pr = lambda z: 5.3 + (4.15 - 5.3) * (z - wz) / (6.15 - wz) - .35        # porch roof underside at z
    add('porchwall', 'plaster', 'body', [box(px0, x0 + .01, P['deckY'], 5.0, wz - .14, wz, skip=('-z',)),
                                         prism([(wz, P['deckY']), (5.25, P['deckY']), (5.25, pr(5.25)), (wz, pr(wz) - .05)], 'x', px0 - .14, px0)])
    # ---------------- stone: the plinth under the walls, the dark skirt under the porch, footings, steps, piers, chimney
    add('plinth', 'stone', 'body', box(x0 - .1, x1 + .1, 0, P['plinth'], -wz - .1, wz + .1, skip=('-y',)))
    add('skirt', 'stone', 'body', box(-5.2, x0 - .1, 0, P['deckY'] - .4, wz - .14, wz - .02, skip=('-y',)))
    ft = []
    for xc in (-5.0, -3.72, -.65, 1.43, 2.95):
        ft.append(box(xc - .42, xc + .42, 0, .55, 6.15 - .38, 6.15 + .38, skip=('-y',)))
    add('footings', 'stone', 'body', ft)
    st = []
    for k, (xa, xb, ya, yb, zb) in enumerate(((-3.43, -1.13, 0, .42, 7.15), (-3.36, -1.2, .42, .83, 6.9), (-3.28, -1.28, .83, 1.22, 6.65))):
        st.append(box(xa, xb, ya, yb, P['deckZ'] - .3, zb, skip=('-y',) if k == 0 else ()))
    add('steps', 'stone', 'body', st)
    add('porchfloor', 'stone', 'body', box(P['deckX0'], -.6, P['deckY'] - .06, P['deckY'] + .02, wz, P['deckZ'], skip=('-y',)))
    pier = [box(3.15, 4.15, 0, 1.3, .6, 2.0, skip=('-y',)), box(5.15, 6.25, 0, 1.3, .6, 2.0, skip=('-y',)),
            box(4.9, 6.25, 0, 1.25, -5.5, -3.8, skip=('-y',)), box(5.0, 6.1, 1.25, 1.85, -5.35, -3.95, skip=('-y',))]
    add('piers', 'stone', 'body', pier)
    cx0, cx1, cz0, cz1 = 2.25, 3.45, -1.45, -.15; cy0 = roof_y(cx1) - .25
    ch = [box(cx0, cx1, cy0, 8.75, cz0, cz1, skip=('-y', '+y'))]
    e = .1; yt = 9.1; yi = 8.88; i_ = .3
    ch.append(box(cx0 - e, cx1 + e, 8.75, yt, cz0 - e, cz1 + e, skip=('+y',)))
    ring_top = np.array([(cx0 - e, yt, cz0 - e), (cx1 + e, yt, cz0 - e), (cx1 + e, yt, cz1 + e), (cx0 - e, yt, cz1 + e),
                         (cx0 + i_, yt, cz0 + i_), (cx1 - i_, yt, cz0 + i_), (cx1 - i_, yt, cz1 - i_), (cx0 + i_, yt, cz1 - i_)], F32)
    Ft = []
    for k in range(4): j = (k + 1) % 4; Ft += quad(k, j, 4 + j, 4 + k)
    ch.append(G.orient_dir(ring_top, Ft, (0, 1, 0)))
    add('chimney', 'chimney', 'body', ch)
    inner = box(cx0 + i_, cx1 - i_, yi, yt, cz0 + i_, cz1 - i_, skip=('+y',)); iv, if_ = inner; if_ = if_[:, ::-1]     # inside walls + floor, facing in
    add('chimneyhole', 'dark', 'body', (iv, if_))
    # ---------------- roofs (tiles)
    rt = P['rt']; ry = P['ridge']
    poly = [(P['rxL'], P['ryL']), (0, ry), (P['rxR'], P['ryR']), (P['rxR'], P['ryR'] - rt), (0, ry - rt * 1.15), (P['rxL'], P['ryL'] - rt)]
    add('roof', 'roof', 'body', prism(poly, 'z', P['rz0'], P['rz1']))
    add('ridgecap', 'roof', 'body', [prism([(-.22, ry - .05), (.22, ry - .05), (0, ry + .17)], 'z', P['rz0'] - .03, .35), prism([(-.22, ry - .05), (.22, ry - .05), (0, ry + .17)], 'z', 2.93, P['rz1'] + .03)])
    add('porchroof', 'roof', 'body', prism([(wz - .05, 5.32), (6.15, 4.15), (6.15, 3.8), (wz - .05, 4.97)], 'x', -5.4, -.5))
    # ---------------- balcony on the ridge (wood) and the weathervane
    bz0, bz1, by = .35, 2.93, 8.2
    bal = [box(-1.43, 1.43, by - .26, by, bz0, bz1)]
    # under the platform: a saddle on the ridge following both roof slopes, tiled like the roof
    add('saddle', 'roof', 'body', prism([(-1.38, roof_y(-1.38) - .1), (1.38, roof_y(1.38) - .1), (1.38, by - .25), (-1.38, by - .25)], 'z', bz0 + .05, bz1 - .05))
    posts = [(-1.05, .63), (0, .63), (1.05, .63), (-1.05, 2.67), (0, 2.67), (1.05, 2.67), (-1.05, 1.65), (1.05, 1.65)]
    for (x, z) in posts: bal.append(box(x - .13, x + .13, by, 8.85, z - .13, z + .13, skip=('-y',)))
    rail_y0, rail_y1 = 8.55, 8.72
    for z in (.63, 2.67): bal.append(box(-1.2, 1.2, rail_y0, rail_y1, z - .08, z + .08, skip=('-x', '+x')))
    for x in (-1.05, 1.05): bal.append(box(x - .08, x + .08, rail_y0, rail_y1, .48, 2.82, skip=('-z', '+z')))
    xb = []
    for z in (.63, 2.67):
        for (a, b) in ((-1.05, 0), (0, 1.05)):
            a_, b_ = a + .15 * np.sign(b - a), b - .15 * np.sign(b - a)
            xb.append(beam((a_, by, z), (b_, rail_y0, z), .08, .08, up=(0, 0, 1), ends=False)); xb.append(beam((b_, by, z), (a_, rail_y0, z), .08, .08, up=(0, 0, 1), ends=False))
    for x in (-1.05, 1.05):
        for (a, b) in ((.63, 1.65), (1.65, 2.67)):
            a_, b_ = a + .15, b - .15
            xb.append(beam((x, by, a_), (x, rail_y0, b_), .08, .08, up=(1, 0, 0), ends=False)); xb.append(beam((x, by, b_), (x, rail_y0, a_), .08, .08, up=(1, 0, 0), ends=False))
    add('balcony', 'wood', 'body', bal); add('xbraces', 'wood', 'body', xb)
    add('vanepost', 'iron', 'body', box(-.06, .06, 8.85, 9.3, 1.59, 1.71, skip=('-y',)))
    # ---------------- porch (wood): posts, beams, knee braces, the hanging lantern
    pz = 5.56; po = []
    for xc in (-4.51, -1.14): po.append(box(xc - .25, xc + .25, P['deckY'], 3.8, pz - .25, pz + .25, skip=('-y', '+y')))
    po.append(box(-5.2, -.6, 3.78, 4.1, pz - .2, pz + .2))
    for xc in (-4.51, -1.14): po.append(box(xc - .18, xc + .18, 3.8, 4.08, wz, pz - .2, skip=('-z',)))
    for xc, sx in ((-4.51, 1), (-1.14, -1)):
        po.append(beam((xc + sx * .25, 3.25, pz), (xc + sx * .75, 3.8, pz), .16, .16, up=(0, 0, 1), ends=False))
        po.append(beam((xc, 3.25, pz - .25), (xc, 3.8, pz - .8), .16, .16, up=(1, 0, 0), ends=False))
    add('porch', 'wood', 'body', po)
    lx, lz = -3.68, 4.35
    lan = [box(lx - .025, lx + .025, 3.78, pr(lz) + .05, lz - .025, lz + .025, skip=('-y', '+y')),
           box(lx - .27, lx + .27, 2.86, 3.0, lz - .27, lz + .27)]
    cap = np.array([(lx - .3, 3.58, lz - .3), (lx + .3, 3.58, lz - .3), (lx + .3, 3.58, lz + .3), (lx - .3, 3.58, lz + .3), (lx, 3.8, lz)], F32)
    lan.append(G.orient_out(cap, [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0), (0, 2, 1), (0, 3, 2)], (lx, 3.65, lz)))
    add('lantern', 'iron', 'body', lan)
    add('lanternglass', 'glass', 'body', box(lx - .22, lx + .22, 3.0, 3.58, lz - .22, lz + .22, skip=('-y', '+y')))
    # ---------------- deck (wood): the slab with its heavy front beam, posts down to the footings, boards on the open part
    add('deck', 'wood', 'body', box(P['deckX0'], P['deckX1'], .95, P['deckY'] - .06, wz, P['deckZ']))
    add('deckboards', 'wood', 'body', box(-.6, P['deckX1'], P['deckY'] - .06, P['deckY'], wz, P['deckZ'], skip=('-y', '-z')))
    dp = [box(xc - .2, xc + .2, .5, .95, 6.15 - .2, 6.15 + .2, skip=('-y', '+y')) for xc in (-5.0, -3.72, -.65, 1.43, 2.95)]
    add('deckposts', 'wood', 'body', dp)
    # railings
    rl = []
    zr = 6.2; dy = P['deckY']
    for xa, xb_ in ((-5.45, -4.95), (-3.85, -3.3)): rl.append(box(xa, xb_, dy, 2.3, zr - .25, zr + .25, skip=('-y',)))
    rl.append(box(-5.4, -3.35, 1.9, 2.12, zr - .12, zr + .12, skip=('-x', '+x')))
    for xa, xb_ in ((-.89, -.41), (1.2, 1.66), (2.75, 3.25)): rl.append(box(xa, xb_, dy, 2.2, zr - .24, zr + .24, skip=('-y',)))
    rl.append(box(-.45, 2.8, 1.68, 1.88, zr - .1, zr + .1, skip=('-x', '+x')))
    for xc in (.38, 2.15): rl.append(box(xc - .1, xc + .1, dy, 1.68, zr - .08, zr + .08, skip=('-y', '+y')))
    rl.append(box(2.75, 3.25, dy, 2.2, 3.63, 4.17, skip=('-y',)))
    rl.append(box(2.92, 3.08, 1.8, 2.02, 4.15, 5.98, skip=('-z', '+z')))
    for zc in (4.75, 5.35): rl.append(box(2.92, 3.08, dy, 1.8, zc - .1, zc + .1, skip=('-y', '+y')))
    add('railings', 'wood', 'body', rl)
    # ---------------- front door (own piece, hinged on its right edge), frame, dark doorway behind it
    add('door', 'wood', 'door', box(-2.8, -1.57, dy, 3.63, wz + .03, wz + .15))
    add('doorframe', 'wood', 'body', [box(-2.98, -2.8, dy, 3.8, wz, wz + .18, skip=('-z',)), box(-1.57, -1.39, dy, 3.8, wz, wz + .18, skip=('-z',)),
                                      box(-2.98, -1.39, 3.63, 3.85, wz, wz + .2, skip=('-z',))])
    add('doorway', 'dark', 'body', quad_panel((-2.185, (dy + 3.63) / 2, wz + .015), (.615, 0, 0), (0, (3.63 - dy) / 2, 0), (0, 0, 1)))
    # ---------------- windows: glass (glows), frame, shutters, flower box and its plants
    for nm, (wall, gl, sh, fb) in WINDOWS.items():
        a0, a1, y0, y1 = gl; n = wall_normal(wall); fr = .1
        c = wall_pt(wall, (a0 + a1) / 2, (y0 + y1) / 2, .04); ha = (wall_pt(wall, a1, 0, 0) - wall_pt(wall, a0, 0, 0)) / 2
        add(nm + '_glass', 'glass', 'body', quad_panel(c, ha, (0, (y1 - y0) / 2, 0), n))
        frm = [wall_box(wall, a0 - fr, a1 + fr, y1, y1 + fr, 0, .1), wall_box(wall, a0 - fr, a1 + fr, y0 - fr, y0, 0, .14),
               wall_box(wall, a0 - fr, a0, y0, y1, 0, .1), wall_box(wall, a1, a1 + fr, y0, y1, 0, .1),
               wall_box(wall, (a0 + a1) / 2 - .035, (a0 + a1) / 2 + .035, y0, y1, 0, .06), wall_box(wall, a0, a1, (y0 + y1) / 2 - .035, (y0 + y1) / 2 + .035, 0, .06)]
        add(nm + '_frame', 'wood', 'body', frm)
        if sh:
            add(nm + '_shut', 'wood', 'body', [wall_box(wall, sa, sb, y0 - .05, y1 + .05, 0, .09) for sa, sb in sh])
        if fb:
            fa0, fa1, fy0, fy1 = fb
            add(nm + '_box', 'wood', 'body', wall_box(wall, fa0, fa1, fy0, fy1, 0, .4))
            # the plants: a low faceted mound on the box (front leans out), painted with the drawn leaves and pink flowers
            ph = .5 if nm != 'wfu' else .45
            pts = []
            for (a, o) in ((fa0 - .05, .02), (fa1 + .05, .02), (fa1 + .05, .45), (fa0 - .05, .45)): pts.append(wall_pt(wall, a, fy1 - .02, o))
            for (a, o) in ((fa0 + .15, .08), (fa1 - .15, .08), (fa1 - .2, .42), (fa0 + .2, .42)): pts.append(wall_pt(wall, a, fy1 + ph * (.75 if o > .3 else 1.0), o))
            pts.append(wall_pt(wall, (fa0 + fa1) / 2, fy1 + ph * 1.08, .24))
            pv = np.array(pts, F32)
            pf = [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)]
            add(nm + '_plant', 'plant', 'body', G.orient_out(pv, pf, pv[:4].mean(0)))
    # ---------------- ivy (leaves placed where the drawings show them)
    if ivy is not None:
        lv = [leaf(c, n, d, L, w) for c, n, d, L, w in ivy]
        if lv: add('ivy', 'plant', 'body', lv)
    # ---------------- waterwheel (own piece, turns about its axle along x)
    WX0, WX1, WY, WZ, WR, WRi = P['wheelX0'], P['wheelX1'], P['wheelY'], P['wheelZ'], P['wheelR'], P['wheelRi']
    ph16 = np.pi / 16
    add('rims', 'wheelrim', 'wheel', [ring(0, WY, WZ, WR, WRi, WX0, WX0 + .38, 16, ph16), ring(0, WY, WZ, WR, WRi, WX1 - .38, WX1, 16, ph16)])
    pad = []
    for k in range(16):
        a = 2 * np.pi * k / 16; d = np.array((0, np.sin(a), np.cos(a))); t = np.array((0, np.cos(a), -np.sin(a)))
        c = np.array((0, WY, WZ)) + d * (WRi + WR) / 2 * .99
        c[0] = (WX0 + WX1) / 2; pad.append(frame_box(c, (1, 0, 0) * np.array((WX1 - WX0 - .76) / 2 + .02), d * (WR - WRi) / 2 * .98, t * .07, skip_ends=True))
    add('paddles', 'paddle', 'wheel', pad)
    # the sole: the boarded ring the paddles stand on (closes the wheel's edge between the rims, as drawn), open inside the spokes
    a16 = np.pi / 16 + 2 * np.pi * np.arange(16) / 16; rs = WRi * 1.0; xa, xb = WX0 + .36, WX1 - .36
    Vs = np.array([(x, WY + rs * np.sin(a), WZ + rs * np.cos(a)) for x in (xa, xb) for a in a16], np.float32); Fs = []
    for k in range(16): j = (k + 1) % 16; Fs += quad(k, j, 16 + j, 16 + k)
    add('sole', 'paddle', 'wheel', G.orient_out(Vs, Fs, np.repeat(np.array([[ (xa + xb) / 2, WY, WZ]], np.float32), len(Fs), 0)))
    sp = []
    for xs in (WX0 + .12, WX1 - .12):
        for k in range(8):
            a = 2 * np.pi * k / 8; d = np.array((0, np.sin(a), np.cos(a)))
            A = np.array((xs, WY, WZ)) + d * .5; B = np.array((xs, WY, WZ)) + d * (WRi + .05)
            sp.append(beam(A, B, .44, .2, up=(1, 0, 0), ends=False))
    add('spokes', 'wood', 'wheel', sp)
    hub = [ngon_prism((WZ, WY), 'x', .66, WX1 - .3, WX1 + .02, N=8, phase=np.pi / 8), ngon_prism((WZ, WY), 'x', .34, WX1 + .02, WX1 + .2, N=8, phase=np.pi / 8, caps=(False, True)),
           ngon_prism((WZ, WY), 'x', .66, WX0 - .02, WX0 + .3, N=8, phase=np.pi / 8)]
    add('hub', 'iron', 'wheel', hub)
    add('axle', 'iron', 'wheel', ngon_prism((WZ, WY), 'x', .2, x1, WX1 - .3, N=6, caps=(False, False)))
    # ---------------- the frame over the wheel (wood): the flume (open trough), its cross beams, the post and brace
    fz0, fz1 = -5.1, -.45; fl = [box(4.3, 4.45, 5.3, 5.9, fz0, fz1), box(5.2, 5.35, 5.3, 5.9, fz0, fz1), box(4.45, 5.2, 5.3, 5.45, fz0, fz1, skip=('+y',))]
    add('flume', 'wood', 'body', fl)
    cb = [box(x1 - .02, 5.5, 5.28, 5.82, zc - .18, zc + .18) for zc in (-.65, -1.67, -4.6)]
    add('crossbeams', 'wood', 'body', cb)
    add('framepost', 'wood', 'body', [box(5.1, 5.5, 1.85, 5.28, -4.8, -4.38, skip=('-y', '+y')), beam((5.3, 4.0, -4.38), (5.3, 5.29, -3.1), .22, .22, up=(1, 0, 0))])
    # ---------------- water (additive light piece): the fall from the flume mouth over the wheel top, the fall at the bottom, the foam
    wv = []
    pts = [(-1.6, 5.47), (-1.0, 5.4), (-.55, 5.12), (-.32, 4.7), (-.24, 4.2)]
    for i in range(len(pts) - 1):
        (za, ya), (zb, yb) = pts[i], pts[i + 1]
        V = np.array([(4.48, ya, za), (5.17, ya, za), (5.17, yb, zb), (4.48, yb, zb)], F32); n = np.array((0, za - zb, yb - ya)); wv.append(G.orient_dir(V, [(0, 1, 2), (0, 2, 3)], n))
    wv.append(quad_panel((4.65, .78, .9), (.45, 0, 0), (0, .74, 0), (0, 0, 1)))          # out of the wheel's foot, between the front piers
    wv.append(quad_panel((5.8, 1.0, -1.6), (0, 0, .5), (0, .95, 0), (1, 0, 0)))          # down the wheel's outer face, as the side drawing has it
    foam = np.array([(4.25, 0.02, -3.3), (5.45, 0.02, -3.3), (5.45, .02, .7), (4.25, .02, .7), (4.85, .62, -3.0), (4.85, .62, .4)], F32)
    wv.append(G.orient_out(foam, [(0, 4, 5), (0, 5, 3), (1, 2, 5), (1, 5, 4), (0, 1, 4), (3, 5, 2)], (4.85, -.5, -1.3)))
    wv.append(quad_panel((4.65, .14, 1.55), (.45, 0, 0), (0, 0, .9), (0, 1, 0)))
    wv.append(quad_panel((4.85, 5.75, -2.8), (.38, 0, 0), (0, 0, 2.3), (0, 1, 0)))       # the water in the flume
    add('water', 'water', 'water', wv)
    return out
# the rooster vane: a flat cut-out (from the front drawing's rooster and arrow outline), built in vane.py and added in sculpt.py
def footprint(parts):
    lo = np.full(3, 1e9); hi = np.full(3, -1e9)
    for nm, k, pc, v, f in parts:
        if pc == 'water' or nm in ('roof', 'ridgecap', 'porchroof'): pass
        if v[:, 1].min() > 1.0 and nm not in ('roof', 'porchroof'): continue      # only what stands on the ground (+ the roofs' overhang)
        lo = np.minimum(lo, v.min(0)); hi = np.maximum(hi, v.max(0))
    return lo, hi
