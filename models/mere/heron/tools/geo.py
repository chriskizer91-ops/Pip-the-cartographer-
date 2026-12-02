# Small geometry helpers (copied from the mooring post): rings, bands, fans, tubes, solids, orientation, subdivision, raster.
import numpy as np, cv2
F32 = np.float32
C225 = np.cos(np.radians(22.5))
def oct_ring(y, hx, hz, N=8, phase=None, jit=0.0, rng=None):
    """N-gon ring at height y whose silhouette half-widths are hx (front, x) and hz (side, z); faces toward +z and +x when N=8"""
    if phase is None: phase = 180.0 / N
    th = np.radians(phase + 360.0 / N * np.arange(N))
    k = 1 / np.cos(np.pi / N)
    r = np.ones(N)
    if jit and rng is not None: r = 1 + rng.uniform(-jit, jit, N)
    return np.stack([hx * k * np.sin(th) * r, np.full(N, y), hz * k * np.cos(th) * r], 1)
def band(a0, b0, N, stag=False):
    """quads between ring a (base index a0) and ring b (b0), both N vertices. stag: ring b sits half a step further round"""
    F = []
    for k in range(N):
        a, a1, b, b1 = a0 + k, a0 + (k + 1) % N, b0 + k, b0 + (k + 1) % N
        if stag: F += [(a, a1, b), (a1, b1, b)]
        else: F += [(a, a1, b1), (a, b1, b)]
    return F
def fan(c, r0, N): return [(c, r0 + k, r0 + (k + 1) % N) for k in range(N)]
def orient_out(v, f, inside):
    """flip faces so they face away from inside (a point, or an array of points per face)"""
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy()
    c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ins = np.broadcast_to(np.asarray(inside, F32), c.shape)
    bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def orient_dir(v, f, d):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy()
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = n @ np.asarray(d, F32) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def frames(C, up_hint=(0, 0, 1.)):
    """parallel-transport frames along a polyline: tangent, e1, e2"""
    C = np.asarray(C, np.float64); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    e1 = np.cross(T[0], up_hint)
    if np.linalg.norm(e1) < 1e-6: e1 = np.cross(T[0], (1, 0, 0))
    e1 /= np.linalg.norm(e1); E1 = [e1]
    for i in range(1, len(C)):
        e = E1[-1] - T[i] * np.dot(E1[-1], T[i]); e /= np.linalg.norm(e); E1.append(e)
    E1 = np.array(E1); E2 = np.cross(T, E1); return T, E1, E2
def tube(C, prof, E1=None, E2=None, caps=(False, False), twist=0.0):
    """sweep a closed 2D profile along centre line C. prof: (n, K, 2) per-point profile coords in (e1, e2) or (K, 2) shared."""
    C = np.asarray(C, np.float64); n = len(C)
    if E1 is None: _, E1, E2 = frames(C)
    prof = np.asarray(prof, np.float64)
    if prof.ndim == 2: prof = np.repeat(prof[None], n, 0)
    K = prof.shape[1]; V = []
    for i in range(n): V += list(C[i] + prof[i, :, :1] * E1[i] + prof[i, :, 1:] * E2[i])
    F = []
    for i in range(n - 1): F += band(i * K, (i + 1) * K, K)
    V = np.array(V)
    ctr = np.repeat(C, K, 0)
    if caps[0]: V = np.vstack([V, C[0]]); F += fan(len(V) - 1, 0, K)
    if caps[1]: V = np.vstack([V, C[-1]]); F += fan(len(V) - 1, (n - 1) * K, K)
    V = np.asarray(V, F32); F = np.asarray(F, np.int64)
    # orient: away from the nearest centre-line point
    c = V[F].mean(1); d2 = ((c[:, None] - C[None]) ** 2).sum(-1); near = C[np.argmin(d2, 1)]
    cap = np.zeros(len(F), bool); nb = (n - 1) * K * 2; cap[nb:] = True
    v_, f_ = orient_out(V, F[~cap], near[~cap])
    if cap.any():
        fc = F[cap].copy(); nn = np.cross(V[fc[:, 1]] - V[fc[:, 0]], V[fc[:, 2]] - V[fc[:, 0]]); cc = V[fc].mean(1)
        out = np.where(((cc - C[0]) ** 2).sum(1, keepdims=True) < ((cc - C[-1]) ** 2).sum(1, keepdims=True), C[0] - C[1], C[-1] - C[-2])
        bad = (nn * out).sum(1) < 0; fc[bad] = fc[bad][:, ::-1]; f_ = np.vstack([f_, fc])
    return V, f_
def octa(c, ax, half):
    """octahedron: centre c, axes ax (3x3 rows), half-lengths half (3)"""
    c = np.asarray(c, np.float64); V = []
    for i in range(3):
        V += [c + ax[i] * half[i], c - ax[i] * half[i]]
    F = []
    for a in (0, 1):
        for b in (2, 3):
            for d in (4, 5): F.append((a, b, d))
    return orient_out(np.array(V), F, c)
def pyramid(c, n, t, r, h, K=4, rot=0.0):
    """K-sided pyramid standing on a surface: base centre c, surface normal n, tangent t, base radius r, height h (base face omitted)"""
    n = np.asarray(n, np.float64); n /= np.linalg.norm(n); t = np.asarray(t, np.float64); t = t - n * np.dot(t, n); t /= np.linalg.norm(t); b = np.cross(n, t)
    a = rot + 2 * np.pi * np.arange(K) / K
    V = [np.asarray(c) + r * (np.cos(x) * t + np.sin(x) * b) - n * r * .25 for x in a] + [np.asarray(c) + n * h]
    F = [(K, k, (k + 1) % K) for k in range(K)]
    return orient_out(np.array(V), F, np.asarray(c) - n * r)
def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(np.asarray(v, F32)); F.append(np.asarray(f, np.int64) + o); o += len(v)
    return np.concatenate(V).astype(F32), np.concatenate(F).astype(np.int64)
def subdivide(v, f, n):
    """each triangle -> n*n flat sub-triangles (vertices not shared between parents). returns v, f, per-vertex face normal, parent id"""
    ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]; idx = {p: k for k, p in enumerate(ij)}
    B = np.array([(1 - (i + j) / n, i / n, j / n) for i, j in ij], F32)
    sub = []
    for i in range(n):
        for j in range(n - i):
            sub.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
            if i + j < n - 1: sub.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
    sub = np.array(sub, np.int64); nb = len(B)
    P = np.einsum('kb,tbd->tkd', B, v[f]).reshape(-1, 3).astype(F32)
    F = (sub[None] + (np.arange(len(f)) * nb)[:, None, None]).reshape(-1, 3)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    N = np.repeat(fn, nb, 0).astype(F32); par = np.repeat(np.arange(len(f)), nb)
    return P, F.astype(np.int32), N, par
def raster(v, f, proj, shape):
    u, vv, _ = proj(np.asarray(v, F32)); m = np.zeros(shape, np.uint8); P = np.stack([u, vv], 1)
    for t in f: cv2.fillPoly(m, [np.round(P[t] * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool)
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def sheet(outline_px, inner_px, inside_mask):
    """Delaunay-triangulate an outline polygon (+ interior points) in picture pixels; keep triangles inside the mask"""
    from scipy.spatial import Delaunay
    pts = np.vstack([outline_px, inner_px]) if len(inner_px) else np.asarray(outline_px, np.float64)
    T = Delaunay(pts).simplices; H, W = inside_mask.shape
    def inside(p): return inside_mask[np.clip(p[:, 1].round().astype(int), 0, H - 1), np.clip(p[:, 0].round().astype(int), 0, W - 1)]
    cnt = np.zeros(len(T))
    ws = [(1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]
    for w in ws: cnt += inside(np.einsum('k,tkd->td', np.array(w), pts[T]))
    T = T[(cnt / len(ws) >= .6) & inside(pts[T].mean(1))]
    used = np.unique(T); rm = -np.ones(len(pts), int); rm[used] = np.arange(len(used)); return pts[used], rm[T]
def outline(mask, eps=1.5, step=14):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)
    poly = cv2.approxPolyDP(c, eps, True)[:, 0].astype(np.float64); dp = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; k = max(1, int(np.linalg.norm(b - a) // step)); dp += [a + (b - a) * j / k for j in range(k)]
    return np.array(dp)
