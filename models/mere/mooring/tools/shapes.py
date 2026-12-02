# Mooring post game shapes (low poly, K4 wetland kit, middle row, left), built in metres in the model frame
# (base y = 0, the post's foot centred at x = z = 0, its faces square to x and z, the wide drawn face = front +z).
#   post   a square timber 1.5 m tall: 4 sides + a flat top (2 each)                                   10
#   coil   two rope turns round the post: rings of 4 (buried in the timber at the top and bottom) or 8 corners
#          (the two out-most rings and the groove ring between the turns, corners chamfered so the turns read round):
#          bands 4-8, 8-8, 8-8, 8-4 = 12 + 16 + 16 + 12                                                56
#   trail  the loose end: a 3-sided rope (flat side down, so two faces show) from inside the lower turn,
#          hanging to the ground and lying along it to the knot: 7 points, 6 segments x 6                36
#   knot   a lumpy knot: one octahedron (8)                                                              8
#   fray   the frayed tip: a 3-sided rope piece flaring out past the knot, end capped with 1 triangle    7
#   Total 117 triangles.
# Trail points are picture traces: (u, v) on the drawing; the hanging ones take a depth shared out between the exit on the coil
# (depth 0, beside the post's right edge) and where the rope reaches the ground; the ground ones lie on y = rope radius.
import numpy as np
import views as V, geo as G
F32 = np.float32; H = 1.5
P0 = dict(th=np.radians(35.), ph=np.radians(18.), s=155., u0=249., v0=618., hw=.30,
          cy0=.80, ch_=.20, co=.07, cc=.10, cg=.02,                  # coil: bottom height, turn height, out past the faces, chamfer, groove
          rr=.065,                                                    # trail rope radius (m)
          tr=[(303, 508), (318, 538), (338, 575), (362, 598), (395, 608)],   # exit, two hanging, ground contact, lying
          kn=(430, 604), kr=(.10, .085, .08), fr=(452, 604), fw=.075)  # knot centre + half sizes (along, up, across), fray tip + half width
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
def at_depth(cam, u, v, d): return V.pic_point(cam, u, v, d)
def at_height(cam, u, v, y):
    """the point seen at picture (u, v) whose world height is y"""
    ph = cam['ph']; d = (y - np.cos(ph) * (cam['v0'] - v) / cam['s']) / np.sin(ph); return V.pic_point(cam, u, v, d), d
def post(P):
    hw = P['hw']; Vv = np.array([(x, y, z) for x in (-hw, hw) for y in (0, H) for z in (-hw, hw)], F32)
    fc = [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; F = []
    for a, b, c, d in fc: F += [(a, b, c), (a, c, d)]
    return G.orient_out(Vv, F, (0, H / 2, 0))
def ring(y, hw, o, ch, n):
    """rope ring at height y round the square post: n = 4 corners (o < 0: buried) or 8 (each corner chamfered by ch)"""
    R = hw + o; P = []
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        if n == 4: P.append((sx * R, y, sz * R))
        else: P += [(sx * R, y, sz * (R - ch)), (sx * (R - ch), y, sz * R)]
    P = np.array(P, np.float64); a = np.arctan2(P[:, 2], P[:, 0]); return P[np.argsort(a)]
def zipper(A, B, ia, ib):
    """band between two closed rings sorted by angle (any vertex counts): len(A) + len(B) triangles"""
    aa = np.arctan2(A[:, 2], A[:, 0]); ab = np.arctan2(B[:, 2], B[:, 0]); na, nb = len(A), len(B)
    ev = sorted([(x, 0, i) for i, x in enumerate(aa)] + [(x, 1, i) for i, x in enumerate(ab)])
    # start from A's first and B's first vertex in angle order
    i = j = 0; F = []
    while i < na or j < nb:
        an = aa[(i + 1) % na] + (2 * np.pi if i + 1 >= na else 0) if i < na else 1e9
        bn = ab[(j + 1) % nb] + (2 * np.pi if j + 1 >= nb else 0) if j < nb else 1e9
        if an <= bn: F.append((ia + i % na, ia + (i + 1) % na, ib + j % nb)); i += 1
        else: F.append((ia + i % na, ib + (j + 1) % nb, ib + j % nb)); j += 1
    return F
def coil(P):
    hw, y0, h, o, ch, g = P['hw'], P['cy0'], P['ch_'], P['co'], P['cc'], P['cg']
    lv = [(y0, -.012, 0, 4), (y0 + h / 2, o, ch, 8), (y0 + h, g, ch * .5, 8), (y0 + 1.5 * h, o, ch, 8), (y0 + 2 * h, -.012, 0, 4)]
    R = [ring(y, hw, oo, c, n) for y, oo, c, n in lv]; Vv = np.concatenate(R); off = np.cumsum([0] + [len(r) for r in R]); F = []
    for k in range(len(R) - 1): F += zipper(R[k], R[k + 1], off[k], off[k + 1])
    F = np.array(F, np.int64); cen = Vv[F].mean(1); inside = np.stack([np.zeros(len(F)), cen[:, 1], np.zeros(len(F))], 1)
    return G.orient_out(Vv, F, inside)
def frames_up(C):
    C = np.asarray(C, np.float64); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    E1 = np.cross(T, [0, 1, 0]); E1 /= np.maximum(np.linalg.norm(E1, axis=1, keepdims=True), 1e-9); E2 = np.cross(E1, T); return E1, E2
TRI = np.array([(np.cos(a), np.sin(a)) for a in np.radians([90, 210, 330])])
def trail_pts(P):
    cam = cam_of(P); rr = P['rr']; tr = P['tr']
    E = at_depth(cam, *tr[0], 0.0); Gp, dg = at_height(cam, *tr[3], rr)
    pts = [E]
    for k in (1, 2):
        t = k / 3; pts.append(at_depth(cam, *tr[k], dg * t ** 1.3))
    pts.append(Gp); pts.append(at_height(cam, *tr[4], rr)[0]); K = knot_c(P); pts.append(K)
    # buried start: inside the lower turn, against the post's back (-z) face, so the rope leaves from under the turn
    E0 = np.array([min(E[0], P['hw'] * .8), P['cy0'] + P['ch_'] * .5, -(P['hw'] + .3 * P['co'])])
    return np.array([E0] + pts)
def knot_c(P): return at_height(cam_of(P), *P['kn'], P['kr'][1] * .9)[0]
def trail(P):
    C = trail_pts(P); E1, E2 = frames_up(C); prof = TRI * P['rr']; return G.tube(C, prof, E1, E2)
def knot(P):
    K = knot_c(P); C = trail_pts(P); t = C[-1] - C[-2]; t[1] = 0; t /= np.linalg.norm(t); up = np.array([0, 1., 0]); b = np.cross(t, up)
    return G.octa(K, np.array([t, up, b]), np.array(P['kr']))
def fray(P):
    cam = cam_of(P); K = knot_c(P); Fp = at_height(cam, *P['fr'], P['fw'] * .8)[0]; t = Fp - K; t /= np.linalg.norm(t)
    b = np.cross(t, [0, 1, 0]); b /= np.linalg.norm(b); up = np.cross(b, t)
    A = [K + (np.cos(a) * b + np.sin(a) * up) * P['rr'] * .8 for a in np.radians([90, 210, 330])]
    B = [Fp + (np.cos(a) * b + np.sin(a) * up) * P['fw'] for a in np.radians([90, 210, 330])]
    Vv = np.array(A + B); F = G.band(0, 3, 3) + [(3, 4, 5)]; F = np.array(F, np.int64)
    c = Vv[F].mean(1); axis = K + np.clip(((c - K) @ t), 0, None)[:, None] * t
    v, f = G.orient_out(Vv, F[:-1], axis[:-1]); return G.merge([(v, f), G.orient_dir(Vv, F[-1:], t)])
def build(P=None):
    P = P0 if P is None else P
    return {'post': post(P), 'coil': coil(P), 'trail': trail(P), 'knot': knot(P), 'fray': fray(P)}
if __name__ == '__main__':
    p = build(); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()))
def tojson(P): return {k: (np.asarray(v, float).tolist() if isinstance(v, (tuple, list, np.ndarray)) else float(v)) for k, v in P.items()}
def unjson(d):
    P = dict(d); P['tr'] = [tuple(x) for x in d['tr']]
    for k in ('kn', 'kr', 'fr'): P[k] = tuple(d[k])
    return P
