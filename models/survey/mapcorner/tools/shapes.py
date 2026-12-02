# Torn map corner game shapes (low poly), from picture measurements of the K0 drawing (top row, right). The drawing shows the sheet
# face-on (the wax seal is a true circle), so the drawing's camera here is straight on: yaw 0, pitch 0, looking along -z at the
# sheet's front (+z). 1 unit = 1 m; s = picture px per metre so the whole prop is 0.6 m across; origin = the centre of the prop.
#   paper:  one torn outline (N picture points, fitted to the drawn outline by fit.py), curled: the two long points (bottom-left and
#           top-right) bend toward the viewer, z = CURL * q^2 along the long diagonal; front face and back face (thin, 3 mm apart),
#           each triangulated from the outline alone (best smallest-angle triangulation): 2 (N - 2) triangles
#   seal:   a raised faceted wax seal: an eight-sided frustum (wide base = the scalloped ring, narrow top = the stamped disc) standing
#           on the paper along its local normal: top 6 + sides 16 + base 6 (it hangs past the paper's edge, so its base shows from
#           behind) = 28 triangles
#   ribbon: two flat ribbon tails coming out from under the seal (2 triangles each; drawn double sided in the game) = 4 triangles
import numpy as np
F32 = np.float32
WIDTH = 0.60; THICK = 0.003; CURL = 0.42; SEAL_H = 0.026
# seal: picture centre, base radius and top radius (px) of the drawn scalloped ring and stamped disc, and the octagon's turn (deg)
SEAL0 = dict(u=1302.0, v=333.0, rb=67.0, rt=45.0, turn=22.5)
# ribbon tails: four picture points each (root under the seal, then out to the forked tip)
RIB0 = [[(1338, 378), (1356, 352), (1378, 411), (1346, 406)],
        [(1300, 385), (1338, 394), (1335, 411), (1320, 436)]]
def tri_angle_min(P, a, b, c):
    A, B, C = P[a], P[b], P[c]; out = []
    for p, q, r in ((A, B, C), (B, C, A), (C, A, B)):
        u, v = q - p, r - p; cs = u @ v / max(1e-12, np.linalg.norm(u) * np.linalg.norm(v)); out.append(np.degrees(np.arccos(np.clip(cs, -1, 1))))
    return min(out)
def seg_x(p1, p2, q1, q2):
    d = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (d(p1, p2, q1) * d(p1, p2, q2) < 0) and (d(q1, q2, p1) * d(q1, q2, p2) < 0)
def inside(P, pt):
    x, y = pt; n = len(P); c = False
    for i in range(n):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
def triangulate(P):
    """triangulation of a simple polygon (picture points, any winding) using only its own corners, maximising the smallest angle"""
    P = np.asarray(P, np.float64); n = len(P)
    ok = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1): ok[i, j] = ok[j, i] = True; continue
            good = inside(P, (P[i] + P[j]) / 2)
            if good:
                for k in range(n):
                    a, b = k, (k + 1) % n
                    if len({a, b, i, j}) < 4: continue
                    if seg_x(P[i], P[j], P[a], P[b]): good = False; break
            ok[i, j] = ok[j, i] = good
    best = np.full((n, n), -1.0); arg = np.full((n, n), -1, int)
    for gap in range(2, n):
        for i in range(n - gap):
            j = i + gap
            if not ok[i, j]: continue
            for k in range(i + 1, j):
                if not (ok[i, k] and ok[k, j]): continue
                l = best[i, k] if k - i > 1 else 1e9; r = best[k, j] if j - k > 1 else 1e9
                if l < 0 or r < 0: continue
                s = min(l, r, tri_angle_min(P, i, k, j))
                if s > best[i, j]: best[i, j] = s; arg[i, j] = k
    out = []
    def rec(i, j):
        if j - i < 2: return
        k = arg[i, j]; assert k >= 0, 'no triangulation'; out.append((i, k, j)); rec(i, k); rec(k, j)
    rec(0, n - 1); return np.array(out, np.int64), best[0, n - 1]
def orient(v, f, n):
    """turn every triangle so it faces along n (per triangle n, or one n)"""
    f = f.copy(); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (fn * n).sum(-1) < 0; f[bad] = f[bad][:, ::-1]; return f
class Frame:
    """picture <-> model (before centring): x = (u - U0) / s, y = (V0 - v) / s"""
    def __init__(self, s, U0, V0): self.s, self.U0, self.V0 = s, U0, V0
    def xy(self, uv): uv = np.asarray(uv, np.float64); return np.stack([(uv[..., 0] - self.U0) / self.s, (self.V0 - uv[..., 1]) / self.s], -1)
def build(paper_uv, seal=SEAL0, ribs=RIB0, s=None, centre=None):
    """{'front','back','seal','ribbon': (v, f)} in metres; returns parts, frame. Before centring the frame's origin is the picture
    point (U0, V0) = the middle of the paper outline's box; build_centred() moves the origin to the prop's centre."""
    paper_uv = np.asarray(paper_uv, np.float64)
    if s is None: s = 648.0
    U0, V0 = (paper_uv[:, 0].min() + paper_uv[:, 0].max()) / 2, (paper_uv[:, 1].min() + paper_uv[:, 1].max()) / 2
    fr = Frame(s, U0, V0); P = fr.xy(paper_uv)
    # the long diagonal: from the bottom-left point to the top-right point of the outline
    bl = P[np.argmin(P[:, 0] + P[:, 1])]; tr = P[np.argmax(P[:, 0] + P[:, 1])]; ax = (tr - bl) / np.linalg.norm(tr - bl); mid = (tr + bl) / 2
    curl = lambda xy: CURL * (((np.asarray(xy) - mid) @ ax) ** 2)
    f, _ = triangulate(paper_uv); zc = curl(P)
    front_v = np.c_[P, zc + THICK / 2]; back_v = np.c_[P, zc - THICK / 2]
    ff = orient(front_v, f, np.array([0, 0, 1.])); fb = orient(back_v, f, np.array([0, 0, -1.]))
    # the paper's front surface z at a point (linear inside the triangle under it; the curl outside the outline)
    def paper_z(xy):
        xy = np.asarray(xy, np.float64)
        for a, b, c in f:
            A, B, C = P[a], P[b], P[c]; T = np.array([B - A, C - A]).T
            try: l1, l2 = np.linalg.solve(T, xy - A)
            except np.linalg.LinAlgError: continue
            if l1 >= -1e-9 and l2 >= -1e-9 and l1 + l2 <= 1 + 1e-9:
                n = np.cross(front_v[b] - front_v[a], front_v[c] - front_v[a]); n /= np.linalg.norm(n); n *= np.sign(n[2])
                return front_v[a, 2] + l1 * (front_v[b, 2] - front_v[a, 2]) + l2 * (front_v[c, 2] - front_v[a, 2]), n
        g = 2 * CURL * ((xy - mid) @ ax) * ax; n = np.array([-g[0], -g[1], 1.]); return curl(xy) + THICK / 2, n / np.linalg.norm(n)
    # seal: an eight-sided frustum on the paper, along the paper's normal there
    c2 = fr.xy([seal['u'], seal['v']]); z0, nrm = paper_z(c2); c3 = np.array([c2[0], c2[1], z0 - THICK / 2])     # the base sits inside the paper (hidden from behind)
    e1 = np.cross([0, 1., 0], nrm); e1 /= np.linalg.norm(e1); e2 = np.cross(nrm, e1)
    a = np.radians(seal['turn'] + 45 * np.arange(8))
    ring = lambda r, h: c3 + h * nrm + (r / s) * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)
    sv = np.vstack([ring(seal['rb'], 0.), ring(seal['rt'], SEAL_H + THICK / 2)]); sf = []
    for k in range(8):
        k1 = (k + 1) % 8; sf += [(k, k1, 8 + k1), (k, 8 + k1, 8 + k)]
    sf += [(8, 8 + k, 8 + k + 1) for k in range(1, 7)] + [(0, k, k + 1) for k in range(1, 7)]
    sf = np.array(sf, np.int64); cen = sv.mean(0); fn = np.cross(sv[sf[:, 1]] - sv[sf[:, 0]], sv[sf[:, 2]] - sv[sf[:, 0]])
    out_dir = sv[sf].mean(1) - cen; out_dir[-6:] = -nrm; out_dir[-12:-6] = nrm; sf = orient(sv, sf, out_dir)
    # ribbon tails: flat, 2 mm in front of the paper, tucked under the seal (normals to +z; double sided in the game)
    rv, rf = [], []
    for t in ribs:
        xy = fr.xy(t); z = np.array([paper_z(p)[0] + .002 for p in xy]); b = len(rv) * 4 if False else sum(len(x) for x in rv)
        rv.append(np.c_[xy, z]); rf += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    rv = np.vstack(rv); rf = orient(rv, np.array(rf, np.int64), np.array([0, 0, 1.]))
    parts = {'front': (front_v, ff), 'back': (back_v, fb), 'seal': (sv, sf[:-6]), 'sealbase': (sv, sf[-6:]), 'ribbon': (rv, rf)}
    return parts, fr
def build_centred(paper_uv, seal=SEAL0, ribs=RIB0):
    """scale so the prop is WIDTH across, then move the origin to the centre of its box; returns parts, cam (the drawing's camera)"""
    allu = np.vstack([np.asarray(paper_uv, np.float64)] + [np.asarray(r, np.float64) for r in ribs])
    span = max(allu[:, 0].max(), seal['u'] + seal['rb']) - min(allu[:, 0].min(), seal['u'] - seal['rb']); s = span / WIDTH
    parts, fr = build(paper_uv, seal, ribs, s)
    allv = np.vstack([v for v, f in parts.values()]); c = (allv.max(0) + allv.min(0)) / 2
    parts = {k: ((v - c).astype(F32), f) for k, (v, f) in parts.items()}
    cam = dict(th=0.0, ph=0.0, s=float(s), u0=float(fr.U0 + c[0] * s), v0=float(fr.V0 - c[1] * s))
    return parts, cam
