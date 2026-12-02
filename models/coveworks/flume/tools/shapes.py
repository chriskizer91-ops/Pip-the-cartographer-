# Faceted game shapes of the water flume section (base at y = 0, the trough running along z from -2 to +2 m, the drawn near end with
# the spill at +z, centred on x = 0; 1 unit = 1 m). Every builder returns (v, f) wound outward; parts_custom(P) returns {part: (v, f)}.
#  trough   one U-shaped timber trough (two thick side walls and the floor board, the walls' outer bottom edges chamfered), ends flush
#           at z = -2 and +2 so sections tile end to end (the end faces of two sections meet back to back and hide each other)
#  straps   iron U-straps wrapped round the trough: over each wall top (a thick cap), down both outer faces, under the bottom and a
#           short lip down the inner faces; one above each trestle and one at the near (+z) end, as drawn
#  legs     three trestles, each two square legs (front +x, back -x) splayed a little outward from the trough bottom to the footings
#  braces   an X of two boards between the two legs of each trestle, in the trestle's own plane
#  stones   a stone footing under each leg (a block a little wider at the bottom, as drawn)
#  water    the drawn water surface in the channel (a separate piece the level can hide)
#  spill    the drawn fall of water off the +z end and its foam at the bottom (a separate piece the level shows at the last section)
# The trestles stand every 4/3 m (z0, z0 - 4/3, z0 - 8/3), so a run of sections keeps the same spacing across every joint.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
LEN = 4.0; ZE = LEN / 2; NT = 3; DT = LEN / NT
P0 = dict(hw=.62, tf=.42, tb=.34, yb=1.05, yt=1.62, yf=1.32, yw=1.5, ch=.08,
          z0=.9, xt=.38, xb=.48, lw=.11, lz=.11, fh=.3, fw=.2, fb=.25, by1=.9, by2=.45, bw=.13, bt=.07,
          zse=1.78, dzs=-.05, sw=.28, st=.03, sc=.06, lip=.08, e=.5, spw=1.0, sfr=.35, sfh=.12)
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def profile(P):
    """the trough's cross-section (x, y), counter-clockwise seen from +z"""
    hw, tf, tb, yb, yt, yf, c = P['hw'], P['tf'], P['tb'], P['yb'], P['yt'], P['yf'], P['ch']
    return np.array([(hw - c, yb), (hw, yb + c), (hw, yt), (hw - tf, yt), (hw - tf, yf), (-hw + tb, yf), (-hw + tb, yt), (-hw, yt),
                     (-hw, yb + c), (-hw + c, yb)], np.float64)
def ear_clip(poly):
    """triangles of a simple polygon (counter-clockwise)"""
    idx = list(range(len(poly))); T = []
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(poly[i0], poly[i1], poly[i2]) <= 1e-12: continue
            if any(cross(poly[i0], poly[i1], poly[j]) >= 0 and cross(poly[i1], poly[i2], poly[j]) >= 0 and cross(poly[i2], poly[i0], poly[j]) >= 0
                   for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def extrude(poly, z0, z1, caps=True):
    """prism of a CCW polygon (x, y) from z0 to z1 (z1 > z0), side faces outward, end caps optional"""
    n = len(poly); V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]; F = []
    for i in range(n):
        j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)]      # outward for a CCW polygon (seen from +z)
    if caps:
        for a, b, c in ear_clip(poly): F += [(n + a, n + b, n + c), (c, b, a)]
    V = np.array(V, F32); F = np.array(F, np.int64)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return V, F
def strap(P, zc):
    """one iron U-strap at z = zc: a band following the trough's outside, offset st (sc over the wall tops), with rims on its edges"""
    hw, tf, tb, yb, yt, c, st, sc, lip, w = P['hw'], P['tf'], P['tb'], P['yb'], P['yt'], P['ch'], P['st'], P['sc'], P['lip'], P['sw'] / 2
    # path (outer line) and the trough surface under it (inner line), front inner lip -> over the front wall -> under -> back wall -> back lip
    out = [(hw - tf - st, yt - lip), (hw - tf - st, yt + sc), (hw + st, yt + sc), (hw + st, yb + c), (hw - c, yb - st), (-hw + c, yb - st),
           (-hw - st, yb + c), (-hw - st, yt + sc), (-hw + tb + st, yt + sc), (-hw + tb + st, yt - lip)]
    inn = [(hw - tf, yt - lip), (hw - tf, yt), (hw, yt), (hw, yb + c), (hw - c, yb), (-hw + c, yb), (-hw, yb + c), (-hw, yt), (-hw + tb, yt), (-hw + tb, yt - lip)]
    n = len(out); V = []
    for z in (zc - w, zc + w):
        V += [(x, y, z) for x, y in out] + [(x, y, z) for x, y in inn]
    V = np.array(V, F32); F = []
    o0, i0, o1, i1 = 0, n, 2 * n, 3 * n
    for k in range(n - 1): F += [(o0 + k, o1 + k, o1 + k + 1), (o0 + k, o1 + k + 1, o0 + k + 1)]      # the outer band
    rims = [1, 2, 3, 6, 7]                   # rims along the caps, outer faces and the front chamfer (the lips, bottom and back chamfer edges are hardly seen)
    for side, (o, i) in enumerate(((o0, i0), (o1, i1))):
        for k in rims: F += [(o + k, i + k, i + k + 1), (o + k, i + k + 1, o + k + 1)]
    F = np.array(F, np.int64); cen = V[F].mean(1); inside = np.c_[cen[:, 0], cen[:, 1], np.full(len(F), zc)]   # rims: away from mid-plane
    I2 = np.array(inn, np.float64)
    for k in range(n - 1): inside[2 * k:2 * k + 2, :2] = (I2[k] + I2[k + 1]) / 2       # band: away from the trough surface under it
    return G.orient_out(V, F, inside)
def box(x0, x1, y0, y1, z0, z1, faces=('-x', '+x', '+y', '-z', '+z')):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '+y': (2, 3, 7, 6), '-y': (0, 4, 5, 1), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    for k in faces: F += quad(*fc[k])
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def beam(a, b, hu, hz, up=(0, 0, 1.)):
    """a square-ish timber from point a to point b in the x-y plane: half width hu across (in the plane), hz along z; 4 long faces"""
    a = np.asarray(a, np.float64); b = np.asarray(b, np.float64); d = b - a; d /= np.linalg.norm(d)
    nz = np.array([0, 0, 1.]); nu = np.cross(nz, d); nu /= np.linalg.norm(nu)
    V = []
    for p in (a, b):
        for su, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(p + su * hu * nu + sz * hz * nz)
    V = np.array(V, F32); F = G.band(0, 4, 4); F = np.array(F, np.int64)
    cen = V[F].mean(1); t = ((cen - a) @ d); ins = a + t[:, None] * d
    return G.orient_out(V, F, ins)
def frustum(cx, cz, y0, y1, h0, h1):
    """footing stone: square block, half width h0 at the bottom (y0), h1 at the top (y1); 4 sides + top"""
    V = np.array([(cx + sx * h, y, cz + sz * h) for y, h in ((y0, h0), (y1, h1)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], F32)
    F = G.band(0, 4, 4) + [(4, 5, 6), (4, 6, 7)]
    return G.orient_out(V, np.array(F, np.int64), (cx, (y0 + y1) / 2, cz))
def trestle_z(P): return [P['z0'] - k * DT for k in range(NT)]
def strap_z(P): return [P['zse']] + [z + P['dzs'] for z in trestle_z(P)]
def leg_line(P, side):
    """bottom and top centre of a leg (side +1 front, -1 back)"""
    return np.array([side * P['xb'], P['fh'] * .5, 0.]), np.array([side * P['xt'], P['yb'] + .04, 0.])
def leg_x(P, side, y):
    a, b = leg_line(P, side); t = (y - a[1]) / (b[1] - a[1]); return a[0] + (b[0] - a[0]) * t
def spill(P, rows=6, toward=None):
    """the fall off the +z end: a strip from the channel's end lip, out and down to the ground, a low foam mound under it"""
    hw, tf, tb, yw = P['hw'], P['tf'], P['tb'], P['yw']; xl, xr = -hw + tb, hw - tf; xm = (xl + xr) / 2; hwid = (xr - xl) / 2
    V = []; F = []
    for i in range(rows + 1):
        s = i / rows; y = yw * (1 - s) + (P['sfh'] * .4) * s; z = ZE + P['e'] * (1 - (1 - s) ** 3)
        hwi = hwid * (1 + (P['spw'] - 1) * s); V += [(xm - hwi, y, z), (xm + hwi, y, z)]
    for i in range(rows): F += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
    V = np.array(V, F32); F = np.array(F, np.int64)
    if toward is not None: V, F = G.orient_dir(V, F, toward)
    else: V, F = G.orient_dir(V, F, (0, .3, 1.))
    # foam: a low six-sided mound at the foot of the fall
    c = np.array([xm, 0, ZE + P['e']]); K = 6; a = np.radians(30) + 2 * np.pi * np.arange(K) / K
    rv = np.array([c + (P['sfr'] * np.cos(t) * 1.1, 0.0, P['sfr'] * .8 * np.sin(t)) for t in a] + [c + (0, P['sfh'], 0)], F32)
    rf = np.array([(K, k, (k + 1) % K) for k in range(K)], np.int64); rv, rf = G.orient_out(rv, rf, c - (0, .2, 0))
    return G.merge([(V, F), (rv, rf)])
def parts_custom(P, toward=None):
    out = {}
    out['trough'] = extrude(profile(P), -ZE, ZE)
    out['straps'] = G.merge([strap(P, z) for z in strap_z(P)])
    legs, braces, stones = [], [], []
    for zt in trestle_z(P):
        for side in (1, -1):
            a, b = leg_line(P, side); a = a + (0, 0, zt); b = b + (0, 0, zt)
            legs.append(beam(a, b, P['lw'], P['lz']))
            stones.append(frustum(side * P['xb'], zt, 0, P['fh'], P['fb'], P['fw']))
        y1, y2 = P['by1'], P['by2']
        for s in (1, -1):        # two diagonals: from the back leg high to the front leg low, and the other way
            pa = np.array([leg_x(P, -s, y1), y1, zt]); pb = np.array([leg_x(P, s, y2), y2, zt])
            braces.append(beam(pa, pb, P['bw'] / 2, P['bt'] / 2))
    out['legs'] = G.merge(legs); out['braces'] = G.merge(braces); out['stones'] = G.merge(stones)
    xl, xr = -P['hw'] + P['tb'], P['hw'] - P['tf']
    out['water'] = (np.array([(xl, P['yw'], -ZE), (xr, P['yw'], -ZE), (xr, P['yw'], ZE), (xl, P['yw'], ZE)], F32), np.array([(0, 2, 1), (0, 3, 2)], np.int64))
    out['water'] = G.orient_dir(*out['water'], (0, 1, 0))
    out['spill'] = spill(P, toward=toward)
    return out
if __name__ == '__main__':
    p = parts_custom(P0)
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()))
