# Ink blot game shapes (low poly) from picture measurements of the K0 drawing (bottom row, third). The drawing is a three-quarter view
# from above: camera yaw 0 (looking along -z at the puddle's front), pitch PH down. 1 unit = 1 m; s = picture px per metre so the
# puddle itself is WIDTH across; origin = the middle of the whole prop's footprint, base at y = 0.
#   puddle: the drawn outline (N picture points, fitted by fit.py) laid on the ground (y = 0) = the puddle's foot; the flat top is
#           the same outline pulled in by BEV and lifted to HT (the drawn rounded, dark-rimmed edge is the slanted band between):
#           top N - 2 triangles + band 2 N triangles
#   drops:  each droplet a low faceted dome: a 6-sided ring on the ground and one raised centre point: 6 triangles each
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
F32 = np.float32
WIDTH = 1.0; HT = 0.012; BEV = 0.04; PH = np.radians(28.0)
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
    """triangulation of a simple polygon using only its own corners, maximising the smallest angle"""
    P = np.asarray(P, np.float64); n = len(P); ok = np.zeros((n, n), bool)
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
    f = f.copy(); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (fn * n).sum(-1) < 0; f[bad] = f[bad][:, ::-1]; return f
def cam0(s, u0, v0): return dict(th=0.0, ph=float(PH), s=float(s), u0=float(u0), v0=float(v0))
def ground(cam, uv):
    """picture points -> points on the ground plane y = 0"""
    import views as V
    return np.array([V.pic_on_plane(cam, u, v, [0, 1, 0], 0.) for u, v in np.asarray(uv, np.float64)])
def inset(G, d):
    """polygon (x, z) pulled in by d (miter, clamped)"""
    G = np.asarray(G, np.float64); n = len(G); a2 = 0.5 * np.sum(G[:, 0] * np.roll(G[:, 1], -1) - np.roll(G[:, 0], -1) * G[:, 1]); sg = 1 if a2 > 0 else -1
    out = []
    for i in range(n):
        p, a, b = G[i], G[i - 1], G[(i + 1) % n]
        e1 = (p - a) / np.linalg.norm(p - a); e2 = (b - p) / np.linalg.norm(b - p)
        n1 = sg * np.array([-e1[1], e1[0]]); n2 = sg * np.array([-e2[1], e2[0]])       # inward normals
        m = n1 + n2; m /= np.linalg.norm(m); k = d / max(.5, m @ n1); out.append(p + m * k)
    return np.array(out)
def build(puddle_uv, drops, cam):
    """parts {'top', 'band', 'drops'}: (v, f) in metres, in the frame of cam (not centred)"""
    G = ground(cam, puddle_uv)[:, [0, 2]]; T = inset(G, BEV); n = len(G)
    f, _ = triangulate(T); top_v = np.c_[T[:, 0], np.full(n, HT), T[:, 1]]; ft = orient(top_v, f, np.array([0, 1., 0]))
    bv = np.vstack([np.c_[G[:, 0], np.zeros(n), G[:, 1]], top_v]); bf = []
    for i in range(n):
        j = (i + 1) % n; bf += [(i, j, n + j), (i, n + j, n + i)]
    bf = np.array(bf, np.int64); cen = np.r_[G.mean(0)]
    out_dir = bv[bf].mean(1); out_dir = np.c_[out_dir[:, 0] - cen[0], np.full(len(bf), .3), out_dir[:, 2] - cen[1]]
    # outward = away from the nearest bit of the outline's inside: use the ground edge's own outward normal instead of the centre
    a2 = 0.5 * np.sum(G[:, 0] * np.roll(G[:, 1], -1) - np.roll(G[:, 0], -1) * G[:, 1]); sg = 1 if a2 > 0 else -1
    for k in range(n):
        e = G[(k + 1) % n] - G[k]; on = -sg * np.array([-e[1], e[0]]); out_dir[2 * k] = out_dir[2 * k + 1] = [on[0], .3 * np.linalg.norm(e), on[1]]
    bf = orient(bv, bf, out_dir)
    dv, df = [], []
    for d in drops:
        # a low faceted dome: a K-sided ring on the ground and one raised centre point (K triangles)
        K = int(d['k']); a = np.radians(d.get('turn', 0.) + 360. / K * np.arange(K)); c = np.array([d['x'], 0., d['z']])
        ring = c + d['r'] * np.c_[np.cos(a), np.zeros(K), np.sin(a)]; b = sum(len(x) for x in dv)
        dv.append(np.vstack([ring, c + [0, d['h'], 0]]))
        ff = np.array([(b + i, b + (i + 1) % K, b + K) for i in range(K)], np.int64)
        V_ = np.vstack(dv); od = V_[ff].mean(1) - (c + [0, d['h'] * .2, 0]); df.append(orient(V_, ff, od))
    if not dv: return {'top': (top_v, ft), 'band': (bv, bf)}
    dv = np.vstack(dv); df = np.vstack(df)
    return {'top': (top_v, ft), 'band': (bv, bf), 'drops': (dv, df)}
def build_centred(puddle_uv, drops, cam):
    """move the origin to the middle of the whole prop's footprint (x, z), base y = 0; returns parts, the drawing's camera"""
    import views as V
    parts = build(puddle_uv, drops, cam); allv = np.vstack([v for v, f in parts.values()]); c = (allv.max(0) + allv.min(0)) / 2; c[1] = 0
    parts = {k: ((v - c).astype(F32), f) for k, (v, f) in parts.items()}
    R, U, D = V.cam_vectors(cam['th'], cam['ph'])
    cc = dict(cam); cc['u0'] = float(cam['u0'] + cam['s'] * (c @ R)); cc['v0'] = float(cam['v0'] - cam['s'] * (c @ U)); return parts, cc
