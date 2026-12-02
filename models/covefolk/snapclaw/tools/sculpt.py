# Snapclaw: build the game pieces (exact faceted solids from the fitted shapes) and the dense sculpt (every facet split into a fine
# grid of small triangles, so the art can be painted on at high resolution and baked back exactly).
# Output: out/low.npz (per piece v, f), out/dense.npz (per piece v, f, n, src = low face each dense triangle came from), out/rig.json
import numpy as np, json, sys, os, time, cv2
from scipy.spatial import ConvexHull
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
FS = json.load(open(ME + 'out/shell_fit.json')); CF = json.load(open(ME + 'out/crab_fit.json'))
SQ = FS['shell']; Q = CF['crab']; CAMS = CF['cams']; CAMS['tuck'] = FS['cams']['tuck']
EDGE = float(os.environ.get('SC_EDGE', .0072))
def ray_hull(P, o, d):
    """first hit of ray o + t d on the convex hull of P (t of entry), or None"""
    eq = ConvexHull(P).equations; n, off = eq[:, :3], eq[:, 3]; nd = n @ d; no = n @ o + off
    tin = np.where(nd < 0, -no / np.where(nd < 0, nd, 1), -np.inf).max(); tout = np.where(nd > 0, -no / np.where(nd > 0, nd, 1), np.inf).min()
    return tin if tin <= tout else None
def hull_mesh(P): return S.hull(np.asarray(P, np.float64))
def merge(ms):
    V_, F_ = [], []; b = 0
    for v, f in ms: V_.append(v); F_.append(f + b); b += len(v)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32)
SUB = {}     # piece -> per low face label (1 = a cream pincer finger), for the painter
_GC = {}
def _grid(n):
    if n in _GC: return _GC[n]
    ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); m = ii + jj <= n; ii = ii[m]; jj = jj[m]
    idx = -np.ones((n + 1, n + 1), np.int64); idx[ii, jj] = np.arange(len(ii))
    I, J = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); a = I + J <= n - 1; b = I + J <= n - 2
    t1 = np.stack([idx[I[a], J[a]], idx[I[a] + 1, J[a]], idx[I[a], J[a] + 1]], 1)
    t2 = np.stack([idx[I[b] + 1, J[b]], idx[I[b] + 1, J[b] + 1], idx[I[b], J[b] + 1]], 1)
    _GC[n] = (ii, jj, np.concatenate([t1, t2])); return _GC[n]
def densify(v, f, edge):
    """split every facet by longest-edge bisection until no edge is longer than edge (each facet keeps its own vertices, so it stays
    exactly flat); returns vertices, faces, normals and, per dense triangle, the low facet it lies on"""
    T = v[f].astype(np.float64); src = np.arange(len(f))
    nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12); N0 = nn.copy()
    while True:
        L = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1), np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], 1)
        big = L.max(1) > edge
        if not big.any(): break
        B = T[big]; k = L[big].argmax(1); sb = src[big]
        a = B[np.arange(len(B)), k]; b = B[np.arange(len(B)), (k + 1) % 3]; c = B[np.arange(len(B)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([T[~big], np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); src = np.concatenate([src[~big], sb, sb])
    Vd = T.reshape(-1, 3).astype(F32); Fd = np.arange(len(Vd), dtype=np.int32).reshape(-1, 3)
    # merge the repeated corners of each facet (same facet, same point) so the dense mesh is not a triangle soup
    key = np.round(Vd / (edge * 1e-3)).astype(np.int64); key = np.concatenate([key, np.repeat(src, 3)[:, None]], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    Vd = Vd[first]; Fd = inv.reshape(-1).astype(np.int32)[Fd]
    Nv = np.zeros((len(Vd), 3), F32); Nv[Fd.reshape(-1)] = np.repeat(N0[src], 3, 0)
    return Vd, Fd, Nv, src.astype(np.int32)
def densify_grid(v, f, edge):
    """(old) split every triangle into an n x n grid"""
    V_, F_, N_, S_ = [], [], [], []; base = 0
    for fi, (a, b, c) in enumerate(f):
        A, B, Cc = v[a].astype(np.float64), v[b].astype(np.float64), v[c].astype(np.float64)
        L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n); pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= max(np.linalg.norm(nn), 1e-12)
        V_.append(pts); F_.append(tris + base); N_.append(np.repeat(nn[None], len(pts), 0)); S_.append(np.full(len(tris), fi)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32), np.concatenate(S_).astype(np.int32)
def ear_clip(poly):
    """triangulate a simple 2D polygon (counter-clockwise list of points)"""
    idx = list(range(len(poly))); P = np.asarray(poly, np.float64); out = []
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: idx = idx[::-1]
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = P[i0], P[i1], P[i2]
            if cr(a, b, c) <= 1e-9: continue
            if any(cr(a, b, P[j]) >= 0 and cr(b, c, P[j]) >= 0 and cr(c, a, P[j]) >= 0 for j in idx if j not in (i0, i1, i2)): continue
            out.append((i0, i1, i2)); idx.pop(k); break
        else: break
    if len(idx) == 3: out.append(tuple(idx))
    return np.array(out, np.int32)
def main():
    t = time.time(); SP = S.shell_pts(SQ); low = {}; rig = {}
    low['shell'] = hull_mesh(SP)
    # eyes sit just proud of the block's front face, under its lip (as drawn in the front and side views)
    q = dict(Q); q['ey'] = .74; q['er'] = .08
    # pincer fingers read off the drawings (front: inward and down; side: forward and down), and eye stalks standing in front of the
    # dark opening (the drawn stalks are seen in front of it)
    q['sz'] = .52; q['sr'] = .046     # short thick eye stalks in front of the dark opening, as drawn
    zf = 2 - ray_hull(SP, np.array([q['ex'], q['ey'], 2.]), np.array([0, 0, -1.])); q['ez'] = zf + q['er'] * .25
    for sx, sd in ((1, 'L'), (-1, 'R')):
        E = S.eye_pts(q, sx); low['eye' + sd] = merge([hull_mesh(E['ball']), hull_mesh(E['stalk'])])
        Cl, hinge = S.claw_pts(q, sx); ms = [hull_mesh(Cl['arm']), hull_mesh(Cl['palm'])]; fs = [hull_mesh(p) for p in Cl['lower']]
        low['claw' + sd] = merge(ms + fs); SUB['claw' + sd] = np.r_[np.zeros(sum(len(m[1]) for m in ms), np.uint8), np.ones(sum(len(m[1]) for m in fs), np.uint8)]
        low['pinch' + sd] = merge([hull_mesh(p) for p in Cl['upper']]); SUB['pinch' + sd] = np.ones(len(low['pinch' + sd][1]), np.uint8)
        rig['claw' + sd] = [sx * q['sx_'], q['sy_'], q['sz_']]; rig['pinch' + sd] = [float(a) for a in hinge]
        rig['eye' + sd] = [sx * q['ex'] * .95, q['sy'], q['sz']]
        for k in range(4):
            segs, (Hh, K, A, T) = S.leg_pts(q, k, sx); low['leg%s%d' % (sd, k)] = merge([hull_mesh(s) for s in segs])
            rig['leg%s%d' % (sd, k)] = [float(a) for a in Hh]; rig['foot%s%d' % (sd, k)] = [float(a) for a in T]
    low['body'] = hull_mesh(S.body_pts(q)); rig['body'] = [0, q['by'], q['bz']]
    # the dark opening under the block's front lip, behind the eyes: the drawn non-sandstone area on the block's front in the front view,
    # laid on the block's face (a separate piece, hidden when the crab is tucked in)
    rgb, fg, bg = V.sheet(); C = V.classes(rgb, fg); cam = CAMS['front']; pr = V.make_proj(cam)
    u, v, _ = pr(SP); hh = cv2.convexHull(np.stack([u, v], 1).astype(np.float32)); sm = np.zeros(fg.shape, np.uint8); cv2.fillConvexPoly(sm, np.round(hh).astype(np.int32), 1)
    from scipy import ndimage as ndi
    shellc = ndi.binary_closing(C['shell'], iterations=2)
    Rv, Uv, Dv = V.cam_vectors(cam['th'], cam['ph']); eq = ConvexHull(SP).equations; front = np.zeros(fg.shape, bool)
    for vv_ in range(180, 300):
        for uu_ in range(170, 360):
            o = Rv * (uu_ - cam['u0']) / cam['s'] + Uv * (cam['v0'] - vv_) / cam['s'] + Dv * 3; nd = eq[:, :3] @ -Dv; no = eq[:, :3] @ o + eq[:, 3]
            tin = np.where(nd < 0, -no / np.where(nd < 0, nd, 1), -np.inf); j = int(tin.argmax())
            tout = np.where(nd > 0, -no / np.where(nd > 0, nd, 1), np.inf).min()
            front[vv_, uu_] = tin[j] <= tout and eq[j, 2] > .05       # the ray meets the block on a front-facing facet
    sm = cv2.erode(sm, np.ones((5, 5), np.uint8)); gap = (sm > 0) & front & ~shellc & fg; gap[:, :175] = False; gap[:, 350:] = False; gap[:190] = False
    gap = ndi.binary_opening(ndi.binary_closing(gap, iterations=4), iterations=2); lab, n = ndi.label(gap); sz = ndi.sum(gap, lab, range(1, n + 1)); gap = lab == 1 + int(np.argmax(sz))
    gap = ndi.binary_fill_holes(gap)
    cs, _ = cv2.findContours(gap.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cnt = max(cs, key=cv2.contourArea)
    poly = cv2.approxPolyDP(cnt, 2.5, True)[:, 0].astype(np.float64)
    Rv, Uv, Dv = V.cam_vectors(cam['th'], cam['ph']); pts = []
    # split each triangle of the opening once (midpoints), so it can follow the block's facets instead of cutting through them
    tri0 = ear_clip(poly); P2 = [tuple(x) for x in poly]; idx = {pt: i for i, pt in enumerate(P2)}; tri_s = []
    def mid(a, b):
        m = tuple((np.array(P2[a]) + np.array(P2[b])) / 2)
        if m not in idx: idx[m] = len(P2); P2.append(m)
        return idx[m]
    for a, b, c in tri0:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a); tri_s += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    poly = np.array(P2); tri_sub = np.array(tri_s, np.int32)
    for uu, vv in poly:
        b = Rv * (uu - cam['u0']) / cam['s'] + Uv * (cam['v0'] - vv) / cam['s']; o = b + Dv * 3; tt = ray_hull(SP, o, -Dv)
        zlip = SQ['zfB'] - .07
        if tt is None or (o - Dv * tt)[2] < zlip:      # under the lip the opening hangs just behind the block's front edge
            tt = (o[2] - zlip) / Dv[2]; pts.append(o - Dv * tt)
        else: pts.append(o - Dv * (tt - .015))
    tri = tri_sub; gv = np.array(pts, F32)
    nrm = np.cross(gv[tri[:, 1]] - gv[tri[:, 0]], gv[tri[:, 2]] - gv[tri[:, 0]]); tri[(nrm @ Dv) < 0] = tri[(nrm @ Dv) < 0][:, ::-1]
    low['gap'] = (gv, tri)
    dv_ = np.where(gap[..., None], rgb, rgb // 3); dv_[front & ~gap] = (0, 90, 160); e_ = (sm > 0) & ~cv2.erode(sm, np.ones((3, 3), np.uint8)).astype(bool); dv_[e_] = (0, 255, 255)
    cv2.imwrite(ME + 'dbg/gap.png', cv2.cvtColor(cv2.resize(dv_[150:300, 150:380], None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), cv2.COLOR_RGB2BGR))
    # ---- shell resting flat on its bottom face (the tucked pose): rotate about x so the bottom is level, then drop it to the ground
    bot = np.array([[0, SQ['ybB'], SQ['zbB']], [0, SQ['ybF'], SQ['zfB']]]); ang = float(np.arctan2(bot[1, 1] - bot[0, 1], bot[1, 2] - bot[0, 2]))
    Rx = S.rotx(ang); vv = low['shell'][0] @ Rx.T; drop = float(vv[:, 1].min())
    rig['tuck'] = {'rx': ang, 'dy': -drop, 'pivot': [0, 0, 0]}
    rig['shellTop'] = float(SQ['yT']); rig['lipY'] = [float(SQ['ybF']), float(SQ['ybB'])]
    # ---- dense: every piece's facets split finely
    out = {}; tot = 0
    for n_, (v, f) in low.items():
        e = EDGE * (.7 if n_.startswith('eye') else 1.)
        dv, df, dn, ds = densify(v, f, e); out[n_ + '_v'] = dv; out[n_ + '_f'] = df; out[n_ + '_n'] = dn; out[n_ + '_s'] = ds; tot += len(df)
        sub = np.zeros(len(dv), np.uint8)
        if n_ in SUB: sub[df.reshape(-1)] = np.repeat(SUB[n_][ds], 3)
        out[n_ + '_sub'] = sub
        print('%-7s low %4d tris  dense %8d' % (n_, len(f), len(df)), flush=True)
    np.savez(ME + 'out/dense.npz', **out)
    np.savez(ME + 'out/low.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    rig['q'] = {k: float(x) for k, x in q.items()}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('LOW TOTAL', sum(len(f) for v, f in low.values()), 'DENSE TOTAL', tot, round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
