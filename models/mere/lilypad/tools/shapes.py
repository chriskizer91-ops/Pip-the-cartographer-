# Lily pad game shapes (low poly, 40 triangles), built in metres in the model frame (pad centre on the ground at the origin,
# front +z, the notch opening to the front-left as drawn).
#  top   : the flat pad top - a fan from the notch apex A over K = 9 rim points (the rim arc runs from the notch's left edge round
#          the back to its right edge).                                                                    8 triangles
#  side  : the pad's rim wall (thickness T), 8 quads, plus one tapering triangle down each notch edge.      16 + 2 = 18 triangles
#  outer : six broad outer petals, one triangle each: two corners on a hexagon on the pad top, the tip out and a little up
#          (the two back ones are the big upper-left / upper-right petals of the drawing).                                  6
#  inner : five upright inner petals, one triangle each: two corners on a pentagon on the pad top, the tip up and out.       5
#  cap   : the yellow stamen crown, a flat pentagon inside the cup; its corners lie ON the inner petals (nothing floats).     3
#                                                                                                     total 40 triangles
import numpy as np
F32 = np.float32
K = 9
P0 = dict(
    T=.06,                                  # pad thickness (m)
    ax=-.07, az=.12,                        # notch apex (m)
    a0=np.radians(132.), a1=np.radians(108. + 360.),   # rim arc: notch left edge -> round the back -> notch right edge (angle: x = r cos, z = r sin)
    rr=[.5] * K,                            # rim radii
    fx=.05, fz=-.05,                        # flower centre (m)
    oq=.07, oro=.3, oho=.07, oph=0.0, ow=0.0,  # outer petals: base hexagon radius, tip radius, tip height above the top, phase, tip twist
    ib=.06, it=.15, ih=.3, iph=0.0,          # inner petals: base pentagon radius, tip radius, tip height, phase
    ch=.12,                                 # stamen cap height above the top
)
def unpack(P): return {k: (np.asarray(v, float) if isinstance(v, list) else v) for k, v in P.items()}
def pad(P):
    P = unpack(P); T = P['T']; ang = np.linspace(P['a0'], P['a1'], K); rr = np.asarray(P['rr'])
    rim = np.stack([rr * np.cos(ang), np.zeros(K), rr * np.sin(ang)], 1); A = np.array([P['ax'], 0, P['az']])
    # top: A = 0, rim top 1..K
    vt = np.vstack([A + [0, T, 0], rim + [0, T, 0]]); ft = [(0, k + 2, k + 1) for k in range(K - 1)]
    # side: rim top 0..K-1, rim bottom K..2K-1, apex 2K
    vs = np.vstack([rim + [0, T, 0], rim, A + [0, T, 0]]); fs = []
    for k in range(K - 1): fs += [(k, k + 1, K + k + 1), (k, K + k + 1, K + k)]
    fs += [(2 * K, 0, K), (2 * K, 2 * K - 1, K - 1)]
    return orient(vt, ft, [0, 1, 0]), orient_out(vs, fs, A)
def orient(v, f, n):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64); nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = nn @ np.asarray(n, float) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def orient_out(v, f, c):
    """turn each triangle to face away from the vertical axis through c (rim walls face outward; notch walls face into the gap)"""
    v = np.asarray(v, F32); f = np.asarray(f, np.int64); nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    m = v[f].mean(1); d = m - np.asarray(c, float); d[:, 1] = 0
    bad = (nn * d).sum(1) < 0
    # the two notch walls: face toward the notch's middle direction
    nd = np.array([np.cos(.5 * (np.radians(132) + np.radians(108))), 0, np.sin(.5 * (np.radians(132) + np.radians(108)))])
    for i in (len(f) - 2, len(f) - 1):
        mid = m[i] - c; side = np.cross(nd, mid)[1]; want = -np.cross([0, 1, 0], nd) * np.sign(side)
        bad[i] = nn[i] @ want < 0
    f[bad] = f[bad][:, ::-1]; return v, f
def flower(P):
    P = unpack(P); T = P['T']; c = np.array([P['fx'], T, P['fz']])
    def ring(n, r, ph, y=0.): a = ph + 2 * np.pi * np.arange(n) / n; return c + np.stack([r * np.cos(a), np.full(n, y), r * np.sin(a)], 1), a
    # outer: hexagon base, tips out
    Q, a = ring(6, P['oq'], P['oph']); vo, fo = [], []
    for i in range(6):
        am = a[i] + np.pi / 6 + P['ow']; tip = c + [P['oro'] * np.cos(am), P['oho'], P['oro'] * np.sin(am)]
        if 'otip' in P: tip = np.asarray(P['otip'][i], float)
        vo += [Q[i], Q[(i + 1) % 6], tip]; fo.append((3 * i, 3 * i + 1, 3 * i + 2))
    vo, fo = orient(vo, fo, [0, 1, 0])
    # inner: pentagon base, tips up and out (faces toward the outside of the cup)
    B, b = ring(5, P['ib'], P['iph']); vi, fi = [], []; tips = []
    for i in range(5):
        am = b[i] + np.pi / 5; tip = c + [P['it'] * np.cos(am), P['ih'], P['it'] * np.sin(am)]
        if 'itip' in P: tip = np.asarray(P['itip'][i], float)
        tips.append(tip)
        vi += [B[i], B[(i + 1) % 5], tip]; fi.append((3 * i, 3 * i + 1, 3 * i + 2))
    vi = np.asarray(vi, F32); fi = np.asarray(fi, np.int64); nn = np.cross(vi[fi[:, 1]] - vi[fi[:, 0]], vi[fi[:, 2]] - vi[fi[:, 0]])
    d = vi[fi].mean(1) - c; d[:, 1] = 0; bad = (nn * d).sum(1) < 0; fi[bad] = fi[bad][:, ::-1]
    # cap: on each inner petal, the middle of its cross-section at height ch
    h = min(P['ch'], .95 * min(t[1] - T for t in tips)); cp = []
    for i in range(5):
        s = h / max(tips[i][1] - T, 1e-3); m = .5 * (B[i] + B[(i + 1) % 5]); cp.append(m + (tips[i] - m) * s)
    cp = np.asarray(cp); vc, fc = orient(np.vstack([cp]), [(0, 1, 2), (0, 2, 3), (0, 3, 4)], [0, 1, 0])
    return (vo, fo), (vi, fi), (vc, fc)
def build(P=None):
    P = P or P0; (top, side) = pad(P); outer, inner, cap = flower(P)
    return {'top': top, 'side': side, 'outer': outer, 'inner': inner, 'cap': cap}
