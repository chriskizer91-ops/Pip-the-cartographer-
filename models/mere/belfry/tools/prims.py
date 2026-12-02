# Primitive solids shared by the cottage shapes (copied from the watermill kit): box, beam, prism, ngon prism, ring, panel, leaf.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
S_PX = 57.0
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

