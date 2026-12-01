# Game mesh for the clover guard: a 2.5-D relief cut from the sculpt's own height field. The drawn front outline (simplified, kept
# mirror-symmetric) is the silhouette edge; a ring 5 px inside it carries the rounded rim; the front and back faces are triangulated
# inside that ring (ear clipping, then the points where the coarse surface misses the sculpt the most are added in mirrored pairs,
# with Delaunay edge flips), and every point takes the sculpt's height there. So the cut-down guard keeps the drawn outline exactly
# and the big forms of the sculpt (curls, heart lobes, the middle point) within a couple of pixels.
import numpy as np, cv2
from scipy import ndimage as ndi
def area2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def in_tri(p, a, b, c):
    d1, d2, d3 = area2(a, b, p), area2(b, c, p), area2(c, a, p); return (d1 >= 0) and (d2 >= 0) and (d3 >= 0)
def ear_clip(P):
    """P: (n,2) CCW polygon -> triangles (index triples, CCW)"""
    idx = list(range(len(P))); T = []
    while len(idx) > 3:
        n = len(idx); found = False
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            if area2(P[i0], P[i1], P[i2]) <= 1e-9: continue
            if any(in_tri(P[j], P[i0], P[i1], P[i2]) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); found = True; break
        if not found: raise RuntimeError('ear clipping failed')
    T.append(tuple(idx)); return T
def incircle(a, b, c, d):
    m = np.array([[a[0] - d[0], a[1] - d[1], (a[0] - d[0]) ** 2 + (a[1] - d[1]) ** 2], [b[0] - d[0], b[1] - d[1], (b[0] - d[0]) ** 2 + (b[1] - d[1]) ** 2],
                  [c[0] - d[0], c[1] - d[1], (c[0] - d[0]) ** 2 + (c[1] - d[1]) ** 2]]); return np.linalg.det(m) > 1e-9
def insert(P, T, bnd, p):
    P.append(p); ip = len(P) - 1
    for t, (a, b, c) in enumerate(T):
        if in_tri(p, P[a], P[b], P[c]): break
    else: P.pop(); return False
    T.pop(t); T += [(a, b, ip), (b, c, ip), (c, a, ip)]
    stack = [(a, b), (b, c), (c, a)]
    while stack:
        u, v = stack.pop()
        if (min(u, v), max(u, v)) in bnd: continue
        # the triangle on the other side of edge (u, v): it contains (v, u) in order
        tj = [j for j, tr in enumerate(T) if (v, u) in ((tr[0], tr[1]), (tr[1], tr[2]), (tr[2], tr[0]))]
        ti = [j for j, tr in enumerate(T) if (u, v) in ((tr[0], tr[1]), (tr[1], tr[2]), (tr[2], tr[0])) and ip in tr]
        if not tj or not ti: continue
        tr = T[tj[0]]; d = [x for x in tr if x not in (u, v)][0]
        if incircle(P[u], P[v], P[ip], P[d]):
            # flip (u, v) -> (ip, d); both new triangles must stay CCW (always true for a legal Delaunay flip of a convex quad)
            if area2(P[ip], P[u], P[d]) <= 0 or area2(P[ip], P[d], P[v]) <= 0: continue
            for j in sorted([ti[0], tj[0]], reverse=True): T.pop(j)
            T += [(u, d, ip), (d, v, ip)]; stack += [(u, d), (d, v)]
    return True
def interp(P, Z, T, q):
    out = np.full(len(q), np.nan)
    for a, b, c in T:
        A, B, C = np.array(P[a]), np.array(P[b]), np.array(P[c]); den = area2(A, B, C)
        if abs(den) < 1e-12: continue
        l0 = ((B[0] - q[:, 0]) * (C[1] - q[:, 1]) - (B[1] - q[:, 1]) * (C[0] - q[:, 0])) / den
        l1 = ((C[0] - q[:, 0]) * (A[1] - q[:, 1]) - (C[1] - q[:, 1]) * (A[0] - q[:, 0])) / den; l2 = 1 - l0 - l1
        m = (l0 >= -1e-9) & (l1 >= -1e-9) & (l2 >= -1e-9) & np.isnan(out); out[m] = l0[m] * Z[a] + l1[m] * Z[b] + l2[m] * Z[c]
    return out
def build(xs, ys, Hh, h, eps=3.0, inset=5.0, n_int=20):
    M = ndi.binary_opening(Hh > 0, iterations=4); M = ndi.binary_fill_holes(M)
    lab, n = ndi.label(M); M = lab == 1 + int(np.argmax(ndi.sum(M, lab, range(1, n + 1))))
    cs, _ = cv2.findContours(M.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len)[:, 0, :].astype(np.float32)
    pts = np.stack([xs[0] + c[:, 0] * h, ys[0] + c[:, 1] * h], 1)
    a = cv2.approxPolyDP(pts[:, None, :], eps, True)[:, 0, :].astype(np.float64)
    # left half, from the top crossing of the centre line round to the bottom crossing, then mirrored
    L = [p for p in a if p[0] < -1.]
    # order the left points along the contour starting from the topmost-near-centre point
    ang = np.arctan2(np.array([p[1] for p in L]) - 530., np.array([p[0] for p in L]) + 0.)
    top_c = min(p[1] for p in a if abs(p[0]) <= 8.) if any(abs(p[0]) <= 8. for p in a) else None
    Lc = np.array(L); order = np.argsort(-np.arctan2(-(Lc[:, 1] - 530.), -(Lc[:, 0] + 90.)))
    # simpler: walk the contour itself
    ia = [int(np.argmin(np.hypot(pts[:, 0] - p[0], pts[:, 1] - p[1]))) for p in a]
    xc = pts[:, 0]; cross = [i for i in range(len(pts)) if (xc[i] <= 0 < xc[(i + 1) % len(pts)]) or (xc[i] > 0 >= xc[(i + 1) % len(pts)])]
    ytop = min(cross, key=lambda i: pts[i, 1]); ybot = max(cross, key=lambda i: pts[i, 1])
    # contour index range of the left side (x < 0) between the two crossings
    def walk(i0, i1):
        out = []; i = i0
        while True:
            out.append(i); i = (i + 1) % len(pts)
            if i == i1: out.append(i); return out
    w1 = walk(ytop, ybot); w2 = walk(ybot, ytop); left = w1 if np.mean(xc[w1]) < 0 else w2
    sel = sorted(set(left) & set(ia), key=left.index)
    chain = [(0., float(pts[left[0], 1]))] + [(float(pts[i, 0]), float(pts[i, 1])) for i in sel if pts[i, 0] < -1.] + [(0., float(pts[left[-1], 1]))]
    if chain[0][1] > chain[-1][1]: chain = chain[::-1]                                   # top centre -> bottom centre down the left side
    poly = chain + [(-x, y) for x, y in chain[-2:0:-1]]                                  # then up the right side
    poly = np.array(poly)
    if sum(area2(poly[i - 1], poly[i], [0, 0]) for i in range(len(poly))) < 0: pass
    sa = 0.5 * sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    if sa < 0: poly = poly[::-1]
    N = len(poly)
    # inset ring: move each vertex along its inward bisector
    R = []
    for i in range(N):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % N]
        e1 = (p1 - p0) / np.linalg.norm(p1 - p0); e2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        n1 = np.array([-e1[1], e1[0]]); n2 = np.array([-e2[1], e2[0]])                     # CCW polygon: left normal points inside
        b = n1 + n2; b /= max(np.linalg.norm(b), 1e-9); s = 1 / max(.35, b @ n1); R.append(p1 + b * inset * min(s, 2.2))
    R = np.array(R)
    Hs = lambda q: ndi.map_coordinates(Hh, [(np.asarray(q)[:, 1] - ys[0]) / h, (np.asarray(q)[:, 0] - xs[0]) / h], order=1)
    Pl = [tuple(p) for p in R]; T = ear_clip(R); bnd = set((min(i, (i + 1) % N), max(i, (i + 1) % N)) for i in range(N))
    Z = list(Hs(R))
    # greedy insertion of mirrored point pairs where the coarse surface misses the sculpt most
    inner = ndi.binary_erosion(M, iterations=int(9 / h))
    gy, gx = np.mgrid[0:M.shape[0]:int(3 / h), 0:M.shape[1]:int(3 / h)]; ok = inner[gy, gx]
    cand = np.stack([xs[0] + gx[ok] * h, ys[0] + gy[ok] * h], 1); ch = Hs(cand); cand = cand[cand[:, 0] <= 0]; ch = Hs(cand)
    added = 0
    while added < n_int:
        zi = interp(Pl, np.array(Z), T, cand); err = np.abs(np.nan_to_num(zi, nan=0) - ch); err[np.isnan(zi)] = 0
        k = int(np.argmax(err))
        if err[k] < 1.5: break
        p = tuple(cand[k]); ok1 = insert(Pl, T, bnd, p)
        if ok1: Z.append(float(ch[k])); added += 1
        if abs(p[0]) > 3 and ok1:
            if insert(Pl, T, bnd, (-p[0], p[1])): Z.append(float(ch[k])); added += 1
        cand = np.delete(cand, k, 0); ch = np.delete(ch, k)
    Pl = np.array(Pl); Z = np.maximum(np.array(Z), 4.)
    return poly, Pl, Z, T, N
def mesh(xs, ys, Hh, h, **kw):
    poly, Pl, Z, T, N = build(xs, ys, Hh, h, **kw)
    nP = len(Pl); V = []
    for p in poly: V.append((p[0], p[1], 0.))                         # 0..N-1 silhouette edge
    for s in (1, -1):
        for p, z in zip(Pl, Z): V.append((p[0], p[1], s * z))          # front block N.., back block N+nP..
    V = np.array(V); F = []
    fo, bo = N, N + nP
    for a, b, c in T: F.append((fo + a, fo + b, fo + c)); F.append((bo + a, bo + c, bo + b))
    for i in range(N):
        j = (i + 1) % N
        F += [(i, j, fo + j), (i, fo + j, fo + i)]                     # front chamfer
        F += [(i, bo + j, j), (i, bo + i, bo + j)]                     # back chamfer
    F = np.array(F, np.int32)
    return V, F
