# Shape primitives for the Bramble sculpt.
# Fields (inside-positive distance, model units) for the organic parts; exact faceted low meshes (+ densify for painting) for hard props.
import numpy as np
F32 = np.float32
def length(q): return np.sqrt(np.einsum('...i,...i->...', q, q))
def polyn(a, b, n, rot=0.):
    """polygon 'radius' of (a, b): 1 on a regular n-gon with circumradius 1 and a corner at angle rot"""
    out = None
    for k in range(n):
        th = rot + np.pi / n + 2 * np.pi * k / n; d = a * np.cos(th) + b * np.sin(th); out = d if out is None else np.maximum(out, d)
    return out / np.cos(np.pi / n)
def frame(axis, hint=(0, 0, 1.)):
    u = np.asarray(axis, F32); u = u / np.linalg.norm(u); h = np.asarray(hint, F32)
    if abs(u @ h) > .95: h = np.array((1., 0, 0), F32) if abs(u[0]) < .9 else np.array((0, 1., 0), F32)
    e1 = np.cross(u, h); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); return u, e1.astype(F32), e2.astype(F32)
def interp(t, pts):
    pts = np.asarray(pts, F32); return np.interp(t, pts[:, 0], pts[:, 1])
def eprism(p, a, b, r1, r2, n=8, cap=0., rot=np.pi / 8, hint=(0, 0, 1.)):
    """faceted elliptic prism from a to b; r1, r2 = (r_e1, r_e2) at each end; flat ends"""
    a = np.asarray(a, F32); b = np.asarray(b, F32); ba = b - a; L = np.linalg.norm(ba); u, e1, e2 = frame(ba, hint)
    pa = p - a; t = pa @ u / L; tc = np.clip(t, 0, 1)
    ra = r1[0] + (r2[0] - r1[0]) * tc; rb = r1[1] + (r2[1] - r1[1]) * tc
    e = polyn((pa @ e1) / ra, (pa @ e2) / rb, n, rot)
    return np.minimum((1 - e) * np.minimum(ra, rb), np.minimum(t * L + cap, (1 - t) * L + cap))
def pcone(p, a, b, r1, r2, n=8, cap=0., rot=np.pi / 8): return eprism(p, a, b, (r1, r1), (r2, r2), n, cap, rot)
def obox(p, c, h, r=0., R=None):
    q = p - np.asarray(c, F32)
    if R is not None: q = q @ np.asarray(R, F32)       # R columns = box axes in world
    q = np.abs(q) - (np.asarray(h, F32) - r)
    return -(length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r)
def chambox(p, c, h, k=2.1, r=.02):
    """box with its corners cut off (an octahedral chamfer): faceted mitts and sacks"""
    q = np.abs(p - np.asarray(c, F32)); h = np.asarray(h, F32)
    return np.minimum(obox(p, c, h, r), (k - (q / h).sum(-1)) * h.min() * .6)
def ellip(p, c, r):
    q = (p - np.asarray(c, F32)) / np.asarray(r, F32); return (1 - length(q)) * min(r)
def rect2(x, y, x0, x1, y0, y1): return np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
def rowhull(p, R, kind='super', pe=2.4):
    """per-row visual hull: R = dict(y, x0, x1, z0, z1) (ascending y). kind 'super' (superellipse pe) or 'head' (octagon + front wedge)"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a0, a1, c0, c1 = (np.interp(y, R['y'], R[k]) for k in ('x0', 'x1', 'z0', 'z1'))
    cx = (a0 + a1) / 2; rx = np.maximum((a1 - a0) / 2, 1e-3); cz = (c0 + c1) / 2; rz = np.maximum((c1 - c0) / 2, 1e-3)
    A = np.abs(x - cx) / rx; B = np.abs(z - cz) / rz
    if kind == 'super': e = (A ** pe + B ** pe) ** (1 / pe)
    elif kind == 'diamond': e = A + B
    else:
        C8, S8 = np.cos(np.pi / 8), np.sin(np.pi / 8)
        e = np.maximum(A * C8 + B * S8, A * S8 + B * C8) / C8
        e = np.where(z > cz, np.maximum(e, np.maximum(.55 * A + B, A + .75 * B) * pe), e)
    f = (1 - e) * np.minimum(rx, rz)
    return np.minimum(f, np.minimum(y - R['y'][0], R['y'][-1] - y))
# ---------------- exact faceted meshes ----------------
def orient(v, f, inside):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1)
    bad = (n * (cen - inside)).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return v, f
def lathe(c, axis, prof, n=8, spin=np.pi / 8, sx=1., sy=1., cap0=True, cap1=True, hint=(0, 0, 1.)):
    """surface of revolution: prof = [(t along axis, radius)] walked from the bottom to the top over the OUTSIDE, n-sided; sx / sy scale
    the two cross axes. Each face is oriented by its profile segment (outward = (-dr) along the axis + dt radially)."""
    c = np.asarray(c, F32); u, e1, e2 = frame(axis, hint); V = []; F = []; OUT = []
    for t, r in prof:
        for k in range(n):
            a = spin + 2 * np.pi * k / n; V.append(c + u * t + (e1 * np.cos(a) * sx + e2 * np.sin(a) * sy) * r)
    m = len(prof); V = np.array(V, F32)
    for i in range(m - 1):
        dt = prof[i + 1][0] - prof[i][0]; dr = prof[i + 1][1] - prof[i][1]
        if abs(dt) < 1e-9 and abs(dr) < 1e-9: continue
        for k in range(n):
            j = (k + 1) % n; A, B, C, Dd = i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k
            am = spin + 2 * np.pi * (k + .5) / n; rad = e1 * np.cos(am) * sx + e2 * np.sin(am) * sy
            o = -dr * u + dt * rad
            if prof[i][1] > 1e-6: F.append((A, B, C)); OUT.append(o)
            if prof[i + 1][1] > 1e-6: F.append((A, C, Dd)); OUT.append(o)
    if cap0 and prof[0][1] > 1e-6:
        for k in range(1, n - 1): F.append((0, k, k + 1)); OUT.append(-u)
    if cap1 and prof[-1][1] > 1e-6:
        b0 = (m - 1) * n
        for k in range(1, n - 1): F.append((b0, b0 + k, b0 + k + 1)); OUT.append(u)
    F = np.array(F, np.int32); OUT = np.array(OUT, F32)
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nrm * OUT).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    keep = np.linalg.norm(nrm, axis=1) > 1e-12
    return V, F[keep]
def box(lo, hi, shrink=(0, 0), bottom=True, R=None, c=None):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); sx, sz = shrink
    v = np.array([(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), (lo[0], lo[1], hi[2]),
                  (lo[0] + sx, hi[1], lo[2] + sz), (hi[0] - sx, hi[1], lo[2] + sz), (hi[0] - sx, hi[1], hi[2] - sz), (lo[0] + sx, hi[1], hi[2] - sz)], F32)
    f = [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7)]
    if bottom: f += [(0, 2, 1), (0, 3, 2)]
    v, f = orient(v, np.array(f, np.int32), (lo + hi) / 2)
    if R is not None: v = (v - c) @ np.asarray(R, F32).T + c
    return v, f
def obox_mesh(c, h, R, bottom=True):
    """oriented box: centre c, half sizes h along the columns of R (bottom = the face along -R[:,1]... kept unless asked)"""
    c = np.asarray(c, F32); h = np.asarray(h, F32)
    # build in local frame with the local z axis as 'up' when bottom=False so the face against the surface (local -z) is dropped
    if bottom: v, f = box(-h, h)
    else:
        v, f = box((-h[0], -h[2], -h[1]), (h[0], h[2], h[1]), bottom=False); v = v[:, [0, 2, 1]] * np.array((1, 1, 1), F32); v[:, 1] = v[:, 1]; f = f[:, ::-1]
    return (v @ np.asarray(R, F32).T + c).astype(F32), f
def merge(*ms):
    V = []; Fs = []; b = 0
    for v, f in ms: V.append(v); Fs.append(f + b); b += len(v)
    return np.concatenate(V).astype(F32), np.concatenate(Fs).astype(np.int32)
def torus(c, normal, R, r, n=8, m=4, hint=(0, 1., 0)):
    c = np.asarray(c, F32); u, e1, e2 = frame(normal, hint); V = []; F = []
    for i in range(n):
        a = 2 * np.pi * i / n; d = e1 * np.cos(a) + e2 * np.sin(a)
        for j in range(m):
            b = 2 * np.pi * j / m + np.pi / m; V.append(c + d * (R + r * np.cos(b)) + u * r * np.sin(b))
    for i in range(n):
        for j in range(m):
            A = i * m + j; B = i * m + (j + 1) % m; C = ((i + 1) % n) * m + (j + 1) % m; Dd = ((i + 1) % n) * m + j; F += [(A, B, C), (A, C, Dd)]
    V = np.array(V, F32); F = np.array(F, np.int32)
    cen = V[F].mean(1); rel = cen - c; ring = rel - np.outer(rel @ u, u); ring = c + ring / np.maximum(np.linalg.norm(ring, axis=1, keepdims=True), 1e-9) * R
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nrm * (cen - ring)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V, F
def frame_mesh(c, nrm, up, w, h, bar, t):
    """square buckle frame: 4 bars (w x h outer, bar width, thickness t) lying on a surface with normal nrm"""
    n_ = np.asarray(nrm, F32); n_ /= np.linalg.norm(n_); up = np.asarray(up, F32); up = up - n_ * (up @ n_); up /= np.linalg.norm(up); s = np.cross(up, n_)
    R = np.stack([s, up, n_], 1); c = np.asarray(c, F32); ms = []
    for cc, hh in [((0, (h - bar) / 2, 0), (w / 2, bar / 2, t / 2)), ((0, -(h - bar) / 2, 0), (w / 2, bar / 2, t / 2)),
                   (((w - bar) / 2, 0, 0), (bar / 2, h / 2 - bar, t / 2)), ((-(w - bar) / 2, 0, 0), (bar / 2, h / 2 - bar, t / 2)),
                   ]:
        ms.append(obox_mesh(c + R @ np.asarray(cc, F32), hh, R, bottom=False))
    return merge(*ms)
_GC = {}
def _grid(n):
    if n in _GC: return _GC[n]
    ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); m = ii + jj <= n; ii = ii[m]; jj = jj[m]
    idx = -np.ones((n + 1, n + 1), np.int64); idx[ii, jj] = np.arange(len(ii))
    I, J = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); a = I + J <= n - 1; b = I + J <= n - 2
    t1 = np.stack([idx[I[a], J[a]], idx[I[a] + 1, J[a]], idx[I[a], J[a] + 1]], 1); t2 = np.stack([idx[I[b] + 1, J[b]], idx[I[b] + 1, J[b] + 1], idx[I[b], J[b] + 1]], 1)
    _GC[n] = (ii, jj, np.concatenate([t1, t2])); return _GC[n]
def densify(v, f, edge=.006):
    """split every triangle into an n x n grid of small ones (each face keeps its own vertices, so normals stay exactly flat)"""
    V_, F_, N_ = [], [], []; base = 0
    for a, b, c in f:
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n); pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= max(np.linalg.norm(nn), 1e-12)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32)
def densify_src(v, f, edge=.002):
    """densify() plus, per dense vertex, the index of the low face it came from"""
    V_, F_, N_, S_ = [], [], [], []; base = 0
    for i, (a, b, c) in enumerate(f):
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n); pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= max(np.linalg.norm(nn), 1e-12)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); S_.append(np.full(len(pts), i, np.int32)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32), np.concatenate(S_)
def fnormals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def densify_bisect(v, f, edge=.002):
    """split every triangle along its longest edge until no edge is longer than `edge` (thin triangles stay well shaped);
    vertices are shared only inside one low face, so every dense triangle keeps that face's flat normal"""
    T = v[f].astype(np.float64); S = np.arange(len(f))
    done_T = []; done_S = []
    while len(T):
        e = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1), np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], 1)
        big = e.max(1) > edge
        done_T.append(T[~big]); done_S.append(S[~big]); T = T[big]; S = S[big]; e = e[big]
        if not len(T): break
        k = np.argmax(e, 1)                       # longest edge k: (k, k+1); opposite vertex k+2
        a = T[np.arange(len(T)), k]; b = T[np.arange(len(T)), (k + 1) % 3]; c = T[np.arange(len(T)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); S = np.concatenate([S, S])
    T = np.concatenate(done_T); S = np.concatenate(done_S)
    P_ = T.reshape(-1, 3); key = np.concatenate([np.repeat(S, 3)[:, None].astype(np.float64), np.round(P_ / (edge * 1e-3))], 1)
    uq, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    Vd = np.zeros((len(uq), 3)); Vd[inv] = P_; src = np.zeros(len(uq), np.int32); src[inv] = np.repeat(S, 3)
    Fd = inv.reshape(-1, 3).astype(np.int32)
    fn = fnormals(v.astype(np.float64), f)
    # keep the winding of the source face
    nn = np.cross(Vd[Fd[:, 1]] - Vd[Fd[:, 0]], Vd[Fd[:, 2]] - Vd[Fd[:, 0]]); bad = (nn * fn[S]).sum(1) < 0; Fd[bad] = Fd[bad][:, ::-1]
    return Vd.astype(F32), Fd, fn[src].astype(F32), src
