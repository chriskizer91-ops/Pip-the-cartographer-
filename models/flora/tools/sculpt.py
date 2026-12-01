# Flora sculpt: game shapes fitted to the ONE three-quarter drawing of each prop (environment_kit_b.png), plus a dense sculpt to paint.
#  Canopies (oak, birch) and the bush body: a union of leaf-clump spheres laid over an ellipsoid (or several, for the airy birch) with a
#    believable depth about equal to the width; the clumps at the rim are pushed or pulled so the outline touches the drawn outline.
#    Dense = marching cubes of that union (fine grid); game shape = the same surface decimated (quadric) to the budget.
#  Trunks, roots, branches: faceted lofted tubes whose radii are read from the drawn trunk rows; the oak trunk is twisted.
#  Pine: 4 star-rimmed tiers (blade tips + notches) measured from the outline's tips and notches, plus a hexagonal trunk.
#  Rocks: carved volume (inside the outline AND inside an elliptical depth bound of the row's half-width) -> convex hull ->
#    farthest-point subset -> hull again (big flat facets like the art). Small side rocks and pebbles are their own hulls.
#  Bush flowers: 5-petal faceted flowers placed ONCE in 3D at the 4 drawn flowers (their centres on the bush surface, facing out
#    and toward the viewer) + the same 4 turned 180 degrees round the bush for its unseen back.
# Output: out/dense.npz (per part v, f, n), out/low_exact.npz (per part v, f, w = sway weight per vertex), out/rig.json, out/fit.png
import numpy as np, json, sys, os, cv2, time
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull, cKDTree
from skimage.measure import marching_cubes
import fast_simplification as FS
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
F32 = np.float32; SP, CP = V.SP, V.CP
def fib(n, rng):
    i = np.arange(n) + .5; phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i
    d = np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)
    a = rng.uniform(0, 2 * np.pi); c, s = np.cos(a), np.sin(a); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); return d @ R.T
def ray_out(mask, U, Vv, e, maxd=600):
    """distance from (U, V) along screen direction e to the last pixel inside mask"""
    t = np.arange(0, maxd, .5); xs = np.round(U + e[0] * t).astype(int); ys = np.round(Vv + e[1] * t).astype(int)
    H, W = mask.shape; ok = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H); ins = np.zeros(len(t), bool); ins[ok] = mask[ys[ok], xs[ok]]
    if not ins.any(): return 0.
    # first exit after which we stay outside for 6 px
    out = ~ins; run = np.convolve(out.astype(int), np.ones(12, int), 'full')[11:]
    k = np.nonzero(run >= 12)[0]; k = k[0] if len(k) else len(t) - 1; return float(t[max(k - 1, 0)])
def clump_spheres(name, mask, clusters, rng, iters=3, rim_k=.5):
    """clusters: list of dict(c=(x,y,z), r=(rx,ry,rz), n, rb). Returns spheres (N,4), core ellipsoids, cluster id per sphere."""
    pr = V.proj(name); S = V.GEO[name][2]
    sph = []; cid = []; dirs = []
    for k, cl in enumerate(clusters):
        c = np.array(cl['c'], float); r = np.array(cl['r'], float); d = fib(cl['n'], rng)
        if cl.get("flat"): d = d[d[:, 1] > -.5]                     # bush: no clumps under the ground
        rad = cl['rb'] * (1 + rng.uniform(-.15, .15, len(d)))
        cen = c + d * np.maximum(r - rad[:, None] * .55, .05)
        for p, q, dd in zip(cen, rad, d): sph.append([*p, q]); cid.append(k); dirs.append(dd)
    sph = np.array(sph); cid = np.array(cid); dirs = np.array(dirs)
    # per-cluster outline: each outline pixel belongs to the cluster whose drawn circle it is nearest to (normalised)
    ys, xs = np.nonzero(mask); own = np.zeros(mask.shape, int) - 1
    cu = [];
    for cl in clusters:
        u, v, _ = pr(np.array(cl['c'], F32)); cu.append((float(u), float(v), cl['r'][0] * S))
    dn = np.stack([np.hypot(xs - u, ys - v) / rr for u, v, rr in cu], 1); own[ys, xs] = np.argmin(dn, 1)
    for it in range(iters):
        u, v, _ = pr(sph[:, :3].astype(F32))
        for i in range(len(sph)):
            k = cid[i]; U, Vc, _ = cu[k]; o = np.array([u[i] - U, v[i] - Vc]); d = np.linalg.norm(o)
            if d < 1e-3: continue
            e = o / d; Rout = ray_out(own == k, U, Vc, e); rs = sph[i, 3] * S
            # how much this clump faces the viewer: rim clumps (seen side-on) must touch the outline, front ones must stay inside it
            kk = abs(dirs[i] @ V.DIR); tgt = Rout if kk < rim_k else min(d + rs, Rout)
            nd = max(tgt - rs, 0.); c = np.array(clusters[k]['c'], float); off = sph[i, :3] - c
            # scale the in-picture part of the offset (x, and y/z along the picture's up), keep the depth
            sph[i, :3] = c + off * (nd / d)
    return sph, cid
def blob(spheres, cores, h, ground=None, pad=.06, carve=None):
    """union of spheres and core ellipsoids -> marching cubes. carve = (name, remove mask, zmin): in front of depth zmin, nothing may
    cover a picture pixel where the drawing shows no leaves (trunk / branches seen under or between the leaves): the volume there is cut
    back by its picture-plane distance to that region"""
    lo = (spheres[:, :3] - spheres[:, 3:]).min(0) - pad; hi = (spheres[:, :3] + spheres[:, 3:]).max(0) + pad
    for c, r in cores: lo = np.minimum(lo, np.array(c) - r - pad); hi = np.maximum(hi, np.array(c) + r + pad)
    if ground is not None: lo[1] = ground - 2 * h
    nx, ny, nz = np.ceil((hi - lo) / h).astype(int) + 1
    X = lo[0] + h * np.arange(nx); Y = lo[1] + h * np.arange(ny); Z = lo[2] + h * np.arange(nz)
    sdf = np.full((nx, ny, nz), 1e3, F32)
    for x, y, z, r in spheres:
        i0 = max(int((x - r - lo[0]) / h) - 1, 0); i1 = min(int((x + r - lo[0]) / h) + 2, nx)
        j0 = max(int((y - r - lo[1]) / h) - 1, 0); j1 = min(int((y + r - lo[1]) / h) + 2, ny)
        k0 = max(int((z - r - lo[2]) / h) - 1, 0); k1 = min(int((z + r - lo[2]) / h) + 2, nz)
        dx = (X[i0:i1] - x)[:, None, None]; dy = (Y[j0:j1] - y)[None, :, None]; dz = (Z[k0:k1] - z)[None, None, :]
        d = np.sqrt(dx * dx + dy * dy + dz * dz) - r; sub = sdf[i0:i1, j0:j1, k0:k1]; np.minimum(sub, d, out=sub)
    for c, r in cores:
        c = np.array(c); r = np.array(r)
        q = np.sqrt(((X[:, None, None] - c[0]) / r[0]) ** 2 + ((Y[None, :, None] - c[1]) / r[1]) ** 2 + ((Z[None, None, :] - c[2]) / r[2]) ** 2)
        np.minimum(sdf, ((q - 1) * r.min()).astype(F32), out=sdf)
    if ground is not None: np.maximum(sdf, (ground - Y)[None, :, None].astype(F32), out=sdf)
    if carve is not None:
        cname, rm, zmin = carve; cu, v0, S = V.GEO[cname]
        dt_in = ndi.distance_transform_edt(rm) / S; dt_out = ndi.distance_transform_edt(~rm) / S; sd = np.where(rm, dt_in, -dt_out).astype(F32)
        for k in range(nz):
            if Z[k] < zmin: continue
            u = cu + S * X[:, None]; v = v0 - S * (Y[None, :] * CP - Z[k] * SP)
            ui = np.clip(np.round(u).astype(int), 0, rm.shape[1] - 1); vi = np.clip(np.round(v).astype(int), 0, rm.shape[0] - 1)
            w = np.clip((Z[k] - zmin) / .3, 0, 1)
            np.maximum(sdf[:, :, k], (sd[vi, ui] * w - (1 - w) * 1.).astype(F32), out=sdf[:, :, k])
    sdf[0] = sdf[-1] = 1; sdf[:, 0] = np.maximum(sdf[:, 0], 1); sdf[:, -1] = 1; sdf[:, :, 0] = 1; sdf[:, :, -1] = 1
    v, f, n, _ = marching_cubes(sdf, 0., spacing=(h, h, h)); v = v + lo; del sdf
    # outward winding: a closed surface wound outward has positive signed volume
    vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
    if vol < 0: f = f[:, ::-1].copy()
    n = vnormals(v.astype(F32), f)
    return v.astype(F32), f.astype(np.int32), n.astype(F32)
def clean(v, f, n, minf=800):
    import trimesh
    tm = trimesh.Trimesh(v, f, vertex_normals=n, process=True); v, f = np.asarray(tm.vertices, F32), np.asarray(tm.faces); n = np.asarray(tm.vertex_normals, F32)
    lab = trimesh.graph.connected_component_labels(tm.face_adjacency, node_count=len(f))
    cnt = np.bincount(lab); keep = cnt[lab] >= minf; f = f[keep]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used))
    v = v[used]; f = rm[f].astype(np.int32); return v, f, vnormals(v, f)
def decimate(v, f, target, agg=7):
    vv, ff = FS.simplify(v.astype(np.float64), f.astype(np.int32), target_count=int(target), agg=agg)
    return vv.astype(F32), ff.astype(np.int64)
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3): np.add.at(n, f[:, k], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
def ring_prof(K, r, phase=0.):
    a = phase + 2 * np.pi * np.arange(K) / K; return np.stack([r * np.cos(a), r * np.sin(a)], 1)
def loft(C, radii, K, twist=0., phase=0., caps=(False, False), E1=None, E2=None, squash=1.):
    C = np.asarray(C, float); n = len(C)
    if E1 is None: _, E1, E2 = G.frames(C, up_hint=(1, 0, 0) if abs(C[-1][1] - C[0][1]) > .5 * np.linalg.norm(C[-1] - C[0]) else (0, 1, 0))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    prof = np.stack([ring_prof(K, radii[i], phase + twist * L[i]) * np.array([1, squash]) for i in range(n)])
    return G.tube(C, prof, E1, E2, caps=caps)
def curve(pts, n):
    """Catmull-Rom through pts, n points"""
    P = np.asarray(pts, float); out = []
    Pp = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    ts = np.linspace(0, len(P) - 1, n)
    for t in ts:
        i = min(int(t), len(P) - 2); u = t - i; p0, p1, p2, p3 = Pp[i], Pp[i + 1], Pp[i + 2], Pp[i + 3]
        out.append(.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)
def rows_half(mask, v, cu, k=2):
    vals = []
    for w in range(v - k, v + k + 1):
        xs = np.nonzero(mask[w])[0]
        if len(xs): vals.append((xs.max() - xs.min()) / 2)
    return float(np.median(vals)) if vals else 0.
# ======================================================================= trees
def canopy_cluster_from_mask(name, gm, zr=1.0, cy_shift=0.):
    pr = V.proj(name); cu, v0, S = V.GEO[name]; ys, xs = np.nonzero(gm)
    u0, u1, va, vb = xs.min(), xs.max(), ys.min(), ys.max()
    c = V.unproj(name, (u0 + u1) / 2, (va + vb) / 2 + cy_shift, 0.); rx = (u1 - u0) / 2 / S; ry = (vb - va) / 2 / S / CP
    return c, np.array([rx, ry, rx * zr])
def oak(rng):
    n = 'oak'; rgb, m, C = V.obj(n); cu, v0, S = V.GEO[n]
    gm = ndi.binary_fill_holes(ndi.binary_closing(C['green'], iterations=3)) & m; gm = V.largest(gm)
    c, r = canopy_cluster_from_mask(n, gm, zr=.95)
    cl = [dict(c=c, r=r, n=34, rb=.72)]
    sph, cid = clump_spheres(n, gm, cl, rng)
    yy = np.mgrid[0:m.shape[0], 0:m.shape[1]][0]; notch = ~gm & (yy > 190) & (yy < 300)
    can_d = blob(sph, [(c + [0, .12, 0], r * [.8, .7, .8])], .02, carve=('oak', notch, -.1))
    # trunk: twisted 7-gon, radii from the drawn trunk rows (v 284..314), flaring into the roots, tapering up into the canopy
    y = lambda vv: (v0 - vv) / S / CP
    tr_y = [0, .3, .55, .75, 1.0, 1.4, 1.9, 2.5, 3.1]
    rr = {y(300): rows_half(m, 300, cu) / S, y(290): rows_half(m, 290, cu) / S}
    rad = [.66, .56, .5, rr[y(300)] * 1.02, rr[y(290)] * 1.0, .45, .41, .35, .26]
    xs_ = [0, .0, -.01, -.01, -.03, -.04, -.02, .02, .03]
    Ct = np.stack([xs_, tr_y, np.zeros(len(tr_y))], 1)
    trunk = loft(Ct, rad, 7, twist=.45, phase=.2, E1=np.tile([1., 0, 0], (len(Ct), 1)), E2=np.tile([0, 0, -1.], (len(Ct), 1)))
    # roots: from the trunk's foot out to the drawn root tips (left, right, front-left, front-right) + one at the back
    tips = {'L': V.unproj(n, 99, 350, 0)[[0, 2]], 'R': V.unproj(n, 250, 348, 0)[[0, 2]]}
    def gtip(u, vv):   # a root tip on the ground drawn at (u, v): ground y = 0 -> z from the row
        x = (u - cu) / S; z = (vv - v0) / (S * SP); return np.array([x, z])
    T = [gtip(99, 351), gtip(251, 349), gtip(144, 367), gtip(217, 366), np.array([.15, -1.05])]
    roots = []
    for k, (tx, tz) in enumerate(T):
        a = np.arctan2(tz, tx); L = np.hypot(tx, tz); e = np.array([np.cos(a), 0, np.sin(a)])
        P = [e * .18 + [0, .62, 0], e * .45 + [0, .38, 0], e * (L * .72) + [0, .13, 0], e * L + [0, .0, 0]]
        Cr = np.array(P); Tn = np.gradient(Cr, axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True)
        E1 = np.cross(Tn, [0, 1, 0]); E1 /= np.linalg.norm(E1, axis=1, keepdims=True); E2 = np.cross(Tn, E1)
        roots.append(loft(Cr, [.27, .24, .13, .04], 4, phase=np.pi / 4, caps=(False, True), E1=E1, E2=E2, squash=.8))
    # branches seen under the canopy: left (with the cut stub), right, and one to the back
    br = []
    for pts, r0, r1 in (([(-.08, 1.22, .05), (-.55, 1.38, .2), (-1.08, 1.6, .3)], .2, .1), ([(.1, 1.26, 0), (.55, 1.45, .18), (.98, 1.68, .25)], .19, .09),
                        ([(0, 1.8, -.05), (-.15, 2.25, -.5), (-.25, 2.6, -.95)], .18, .08), ([(.05, 2.2, .05), (.35, 2.65, .45), (.5, 3.0, .7)], .15, .07)):
        Cb = curve(pts, 3); br.append(loft(Cb, np.linspace(r0, r1, 3), 5, phase=.3, caps=(False, True)))
    trunk_low = G.merge([trunk] + roots + br)
    return dict(canopy=dict(dense=can_d, target=540, sway=True), trunk=dict(low=trunk_low, nsub=None, sway=False)), \
        dict(canopy=dict(c=c.tolist(), r=r.tolist(), spheres=len(sph)), mask=gm)
def birch(rng):
    n = 'birch'; rgb, m, C = V.obj(n); cu, v0, S = V.GEO[n]
    gm = ndi.binary_fill_holes(ndi.binary_closing(C['green'], iterations=2)) & m
    # leaf clusters read from the drawing: picture centre (u, v), drawn radius (px), depth z (units; + toward the viewer)
    CL = [(452, 62, 54, -.15), (518, 78, 48, .35), (406, 124, 50, .4), (566, 180, 50, .15), (398, 205, 44, .3),
          (408, 90, 30, .05), (425, 236, 28, .35), (532, 226, 30, .3),
          (470, 128, 50, -.75), (520, 150, 46, -1.05), (415, 175, 42, -.9)]
    cl = []
    for u, vv, rp, z in CL:
        c = V.unproj(n, u, vv, z); r = rp / S; cl.append(dict(c=c, r=np.array([r, r * .8, r * .95]), n=14, rb=r * .44))
    sph, cid = clump_spheres(n, gm, cl, rng)
    cores = [(c['c'], c['r'] * .74) for c in cl]
    yy = np.mgrid[0:m.shape[0], 0:m.shape[1]][0]; gap = ~gm & (yy < 262)
    can_d = blob(sph, cores, .018, carve=('birch', gap, .05))
    y = lambda vv, z=0: ((v0 - vv) / S + z * SP) / CP
    # trunk: white 6-gon, radii from the drawn rows
    ty = [0, .4, .9, 1.4, 1.9, 2.3, 2.6]
    rad = [rows_half(m, 362, cu) / S * 1.1, rows_half(m, 335, cu) / S, rows_half(m, 300, cu) / S, rows_half(m, 268, cu) / S * .98, .27, .23, .19]
    Ct = np.stack([[0, -.01, -.02, -.03, -.03, -.04, -.05], ty, np.zeros(len(ty))], 1)
    trunk = loft(Ct, rad, 6, twist=.12, phase=.1, E1=np.tile([1., 0, 0], (len(Ct), 1)), E2=np.tile([0, 0, -1.], (len(Ct), 1)))
    # branches (as drawn): each a polyline of picture points with depths, ending in a leaf cluster
    BR = [([(468, 205, 0), (452, 172, .15), (420, 140, .35)], .17, .07),       # left leader -> left-mid cluster
          ([(478, 205, 0), (495, 160, .1), (505, 118, .2)], .17, .07),        # right leader -> top-right cluster
          ([(475, 175, 0), (462, 120, -.2), (452, 80, -.15)], .13, .06),      # up -> top cluster
          ([(485, 222, 0), (520, 205, .1), (548, 190, .15)], .11, .05),       # right-lower -> right cluster
          ([(466, 230, 0), (432, 222, .15), (405, 215, .25)], .11, .05),      # left-lower
          ([(474, 190, -.05), (490, 160, -.6), (515, 150, -.95)], .12, .05),  # back right
          ([(470, 195, -.05), (440, 182, -.5), (418, 178, -.85)], .11, .05)]  # back left
    br = []
    for pts, r0, r1 in BR:
        P = np.array([V.unproj(n, u, vv, z) for u, vv, z in pts]); br.append(loft(curve(P, 3), np.linspace(r0, r1, 3), 4, phase=.4, caps=(False, True)))
    return dict(canopy=dict(dense=can_d, target=560, sway=True), trunk=dict(low=G.merge([trunk] + br), sway=False)), \
        dict(canopy=dict(clusters=[dict(c=list(map(float, c['c'])), r=c['r'].tolist()) for c in cl]), mask=gm)
def pine(rng):
    n = 'pine'; rgb, m, C = V.obj(n); cu, v0, S = V.GEO[n]
    yv = lambda vv: (v0 - vv) / S / CP
    # outline tips (blade ends) and notches, left / right averaged (u relative to the axis)
    L = []; R = []; vs = np.arange(18, 368)
    for vv in vs: xs = np.nonzero(m[vv])[0]; L.append(xs.min()); R.append(xs.max())
    L = np.array(L, float); R = np.array(R, float)
    from scipy.signal import argrelextrema
    def ext(a, cmp, lo, hi):
        idx = argrelextrema(a, cmp, order=8)[0]; idx = [i for i in idx if lo <= vs[i] <= hi]
        # merge plateaus
        out = []
        for i in idx:
            if out and vs[i] - out[-1][-1] < 10: out[-1].append(vs[i])
            else: out.append([vs[i]])
        return [(np.mean(g), a[np.searchsorted(vs, int(np.mean(g)))]) for g in out]
    lt = ext(L, np.less_equal, 60, 310); rt = ext(R, np.greater_equal, 60, 310); ln = ext(L, np.greater_equal, 60, 300); rn = ext(R, np.less_equal, 60, 300)
    tips = [((a[0] + b[0]) / 2, ((cu - a[1]) + (b[1] - cu)) / 2) for a, b in zip(lt, rt)]
    tilt = [(yv(b[0]) - yv(a[0])) / 2 for a, b in zip(lt, rt)]           # the drawn right tips sit higher than the left ones
    notch = [((a[0] + b[0]) / 2, ((cu - a[1]) + (b[1] - cu)) / 2) for a, b in zip(ln, rn)]
    tiers = []; apex = yv(18)
    for i, (tv, tr) in enumerate(tips):
        Ry, Rr = yv(tv), tr / S
        if i == 0: top = apex
        else:
            nv, nr = notch[i - 1]; ny, nrr = yv(nv), nr / S; sl = (Ry - ny) / (Rr - nrr); top = ny - nrr * sl
        tiers.append((top, Ry, Rr))
    parts = []; meta = []
    for i, (top, ry, rr) in enumerate(tiers):
        N = 8 if i == 0 else 10; ph = 0.          # even blade counts with a tip pointing at +x and at -x (the drawn outline's tips)
        Vt = [[0, top, 0]]; ring = []
        for k in range(N):
            a = ph + 2 * np.pi * k / N; a2 = a + np.pi / N
            jt = 1 + rng.uniform(-.05, .05)
            if k in (0, N // 2): jt = 1.
            # blades pointing toward / away from the viewer hang a little lower than the side ones (the drawn front tips dip further)
            ring.append([rr * jt * np.cos(a), ry + tilt[i] * np.cos(a) - .1 * rr * abs(np.sin(a)) + rng.uniform(-.03, .03) * (k not in (0, N // 2)), rr * jt * np.sin(a)])
            ring.append([rr * .78 * np.cos(a2), ry + .16 * rr + (top - ry) * .08, rr * .78 * np.sin(a2)])
        Vt += ring; M = 2 * N; ctr = len(Vt); Vt.append([0, ry + .3 * (top - ry) * .5 + .12, 0])
        F = [(0, 1 + (k + 1) % M, 1 + k) for k in range(M)] + [(ctr, 1 + k, 1 + (k + 1) % M) for k in range(M)]
        Vt = np.array(Vt, F32); F = np.array(F, np.int64)
        # orient: top fan outward-up, under fan down
        fn = np.cross(Vt[F[:, 1]] - Vt[F[:, 0]], Vt[F[:, 2]] - Vt[F[:, 0]]); cc = Vt[F].mean(1)
        want = np.where(np.arange(len(F))[:, None] < M, cc - np.array([0, ry - .4 * rr, 0]), cc - np.array([0, ry + rr, 0]))
        bad = (fn * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
        parts.append((Vt, F)); meta.append(dict(top=float(top), rimY=float(ry), R=float(rr), N=N))
    # trunk: hexagonal, radii from the drawn rows
    tb = rows_half(m, 355, cu) / S * 1.04; tt = rows_half(m, 322, cu) / S
    Ct = np.array([[0, 0, 0], [0, yv(322), 0], [0, tiers[-1][1] + .45, 0]])
    trunk = loft(Ct, [tb, tt, tt * .85], 6, phase=.25, E1=np.tile([1., 0, 0], (3, 1)), E2=np.tile([0, 0, -1.], (3, 1)))
    return dict(tiers=dict(low=G.merge(parts), sway=True), trunk=dict(low=trunk, sway=False)), dict(tiers=meta, tips=tips, notches=notch)
# ======================================================================= rocks
def poly_mask(shape, pts):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m.astype(bool)
def carved_hull(name, mask, zc, kz, npts, rng, h=.012, ymin=0., xz_shift=None):
    """volume inside the outline (seen from the art camera) and inside an elliptical depth bound (half depth = kz * the row's half width,
    centred at depth zc) -> convex hull -> farthest-point subset of npts hull vertices -> hull"""
    pr = V.proj(name); cu, v0, S = V.GEO[name]; ys, xs = np.nonzero(mask)
    x0, x1 = (xs.min() - cu) / S - .02, (xs.max() - cu) / S + .02
    yhi = ((v0 - ys.min()) / S + 1.5 * SP) / CP + .05
    X = np.arange(x0, x1, h); Y = np.arange(ymin, yhi, h); Z = np.arange(zc - 1.6, zc + 1.6, h)
    pts = []
    for y in Y:
        # row half width / centre at this height (axis point projected)
        vv = int(round(v0 - S * (y * CP - zc * SP)))
        if vv < 0 or vv >= mask.shape[0]: continue
        rx = np.nonzero(mask[vv])[0]
        if not len(rx): continue
        hw = (rx.max() - rx.min()) / 2 / S; xc = ((rx.max() + rx.min()) / 2 - cu) / S
        XX, ZZ = np.meshgrid(X, Z, indexing='ij'); ok = ((XX - xc) / max(hw, 1e-3)) ** 2 + ((ZZ - zc) / max(kz * hw, 1e-3)) ** 2 <= 1
        P = np.stack([XX[ok], np.full(ok.sum(), y), ZZ[ok]], 1)
        if not len(P): continue
        u, v, _ = pr(P.astype(F32)); ui = np.round(u).astype(int); vi = np.round(v).astype(int)
        inn = (ui >= 0) & (ui < mask.shape[1]) & (vi >= 0) & (vi < mask.shape[0]); inn[inn] = mask[vi[inn], ui[inn]]
        pts.append(P[inn])
    P = np.concatenate(pts); hull = ConvexHull(P); hv = P[hull.vertices]
    # farthest point subset (start from the extreme points so the outline corners survive)
    sel = [int(np.argmax(hv[:, 1])), int(np.argmin(hv[:, 0])), int(np.argmax(hv[:, 0]))]
    # keep the ground contact wide: a farthest-point ring of the hull's lowest vertices first
    low_i = np.nonzero(hv[:, 1] < ymin + .03)[0]
    if len(low_i):
        ring = [low_i[int(np.argmax(hv[low_i, 2]))]]
        while len(ring) < min(max(5, npts // 4), len(low_i)):
            dd = np.min(np.linalg.norm(hv[low_i][:, None] - hv[ring][None], axis=2), 1); ring.append(low_i[int(np.argmax(dd))])
        sel += [int(i) for i in ring if i not in sel]
    d = np.min(np.linalg.norm(hv[:, None] - hv[sel][None], axis=2), 1)
    while len(sel) < min(npts, len(hv)):
        i = int(np.argmax(d)); sel.append(i); d = np.minimum(d, np.linalg.norm(hv - hv[i], axis=1))
    Q = hv[sel]; h2 = ConvexHull(Q); Fh = h2.simplices.copy()
    v, f = G.orient_out(Q, Fh, Q.mean(0))
    # drop the bottom faces lying on the ground (never seen)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True)
    keep = ~((fn[:, 1] < -.97) & (v[f].max(1)[:, 1] < ymin + .02)); f = f[keep]
    used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); return v[used], rm[f]
BOULDER_SMALL = {'left': [(940, 349), (941, 322), (950, 306), (975, 299), (1000, 302), (1012, 316), (1016, 349)],
                 'mid': [(1070, 350), (1074, 320), (1084, 297), (1110, 291), (1142, 299), (1162, 316), (1166, 350)],
                 'right': [(1160, 348), (1163, 315), (1180, 297), (1200, 284), (1226, 294), (1237, 318), (1236, 348)]}
def boulder_masks(m): return {k: poly_mask(m.shape, p) & m for k, p in BOULDER_SMALL.items()}
def rock_masks(m): return poly_mask(m.shape, [(176, 655), (178, 625), (192, 607), (213, 597), (236, 606), (247, 624), (244, 652)]) & m
def boulder(rng):
    n = 'boulder'; rgb, m, C = V.obj(n)
    masks = boulder_masks(m)
    big = m & ~ndi.binary_dilation(masks['left'] | masks['mid'] | masks['right'], iterations=1)
    bv, bf = carved_hull(n, V.largest(big), 0., .85, 64, rng)
    small = []
    for k, zc, kz, npn in (('left', .55, .8, 18), ('mid', .62, .85, 22), ('right', .45, .85, 22)):
        small.append(carved_hull(n, masks[k], zc, kz, npn, rng, h=.008))
    return dict(rock=dict(low=(bv, bf), sway=False), small=dict(low=G.merge(small), sway=False)), dict(small_masks={k: v for k, v in masks.items()})
def rock(rng):
    n = 'rock'; rgb, m, C = V.obj(n)
    peb = rock_masks(m)
    main = m & ~ndi.binary_dilation(peb, iterations=1)
    mv, mf = carved_hull(n, V.largest(main), 0., .8, 30, rng, h=.006)
    pv, pf = carved_hull(n, peb, .3, .8, 14, rng, h=.005)
    # the second pebble (the batch-5 drawing shows one at the left too): the drawn pebble's shape, turned and set at the back left
    a = 2.3; c, s = np.cos(a), np.sin(a); Rm = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    pc = pv.mean(0) * [1, 0, 1]; q = (pv - pc) @ Rm.T * [.8, .75, .8] + np.array([-.3, 0, -.34])
    p2 = (q.astype(F32), pf.copy())
    return dict(main=dict(low=(mv, mf), sway=False), pebble=dict(low=G.merge([(pv, pf), p2]), sway=False)), dict(peb=peb)
# ======================================================================= bush
FLOWERS = [((367.5, 577.5), 'pink'), ((410, 512), 'white'), ((477.5, 479), 'pink'), ((507.5, 575), 'white')]   # drawn centres
def flower(c, nrm, R, rng, twist):
    nrm = nrm / np.linalg.norm(nrm); t = np.cross(nrm, [0, 1, 0]);
    if np.linalg.norm(t) < 1e-3: t = np.cross(nrm, [1, 0, 0])
    t /= np.linalg.norm(t); b = np.cross(nrm, t); Vf = []; Fp = []; Fc = []
    for k in range(5):
        a = twist + 2 * np.pi * k / 5; e = np.cos(a) * t + np.sin(a) * b; w = -np.sin(a) * t + np.cos(a) * b
        # a puffy petal: low at the base, raised shoulders, rolled-down tip (so its facets catch the light differently, as drawn)
        base = c + e * R * .16 + nrm * R * .08
        sL = c + e * R * .5 + w * R * .44 + nrm * R * .2; sR = c + e * R * .5 - w * R * .44 + nrm * R * .2
        tL = c + e * R * .9 + w * R * .26 + nrm * R * .1; tR = c + e * R * .9 - w * R * .26 + nrm * R * .1
        tip = c + e * R * 1.02 + nrm * R * .0; back = c + e * R * .55 - nrm * R * .08; i = len(Vf); Vf += [base, sL, tL, tip, tR, sR, back]
        Fp += [(i, i + 5, i + 4), (i, i + 4, i + 3), (i, i + 3, i + 2), (i, i + 2, i + 1), (i + 6, i + 1, i + 5)]
    i0 = len(Vf); Vf.append(c + nrm * R * .36)
    for k in range(6):
        a = twist + 2 * np.pi * k / 6; Vf.append(c + (np.cos(a) * t + np.sin(a) * b) * R * .3 + nrm * R * .16)
    Fc = [(i0, i0 + 1 + k, i0 + 1 + (k + 1) % 6) for k in range(6)]
    Vf = np.array(Vf, F32)
    # orient petals: top faces toward +nrm, back faces toward -nrm
    Fp = np.array(Fp); fn = np.cross(Vf[Fp[:, 1]] - Vf[Fp[:, 0]], Vf[Fp[:, 2]] - Vf[Fp[:, 0]]); top = np.tile([1, 1, 1, 1, 0], 5).astype(bool)
    s = fn @ nrm; bad = (top & (s < 0)) | (~top & (s > 0)); Fp[bad] = Fp[bad][:, ::-1]
    _, fc = G.orient_dir(Vf, np.array(Fc), nrm)
    return Vf, Fp, fc
def bush(rng):
    n = 'bush'; rgb, m, C = V.obj(n); cu, v0, S = V.GEO[n]
    gm = m.copy()
    ys, xs = np.nonzero(gm); top = (v0 - ys.min()) / S / CP; hw = (xs.max() - xs.min()) / 2 / S
    c = np.array([((xs.max() + xs.min()) / 2 - cu) / S, top * .3, 0.]); r = np.array([hw, top * .7, hw * 1.05])   # a dome sitting on the ground
    cl = [dict(c=c, r=r, n=30, rb=.24, flat=True)]
    sph, cid = clump_spheres(n, gm, cl, rng)
    body_d = blob(sph, [(c, r * .82)], .008)          # (no ground clip here: it stalls the decimator; the part below ground is flattened after)
    # the game body here (so the flowers can sit on IT): clean, decimate, flatten what is under the ground
    dv, df, dn = clean(*body_d); lv, lf = decimate(dv, df, 330)
    dv = dv.copy(); dv[:, 1] = np.maximum(dv[:, 1], 0); df = df[dv[df][:, :, 1].max(1) > 1e-4]
    lv = lv.copy(); lv[:, 1] = np.maximum(lv[:, 1], 0); lf = lf[lv[lf][:, :, 1].max(1) > 1e-4]
    ar = np.linalg.norm(np.cross(lv[lf[:, 1]] - lv[lf[:, 0]], lv[lf[:, 2]] - lv[lf[:, 0]]), axis=1); lf = lf[ar > 1e-7]
    used = np.unique(lf); rm = -np.ones(len(lv), int); rm[used] = np.arange(len(used)); lv = lv[used]; lf = rm[lf]
    T0, T1, T2 = lv[lf[:, 0]].astype(float), lv[lf[:, 1]].astype(float), lv[lf[:, 2]].astype(float)
    fnl = np.cross(T1 - T0, T2 - T0); fnl /= np.linalg.norm(fnl, axis=1, keepdims=True)
    def hit(o, d):      # nearest ray / game-triangle hit (Moller-Trumbore over all triangles)
        e1, e2 = T1 - T0, T2 - T0; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = o - T0; uu = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); vv_ = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
        good = ok & (uu >= 0) & (vv_ >= 0) & (uu + vv_ <= 1) & (t > 0); k = np.argmin(np.where(good, t, np.inf)); return o + d * t[k], fnl[k]
    # flowers where drawn: the game body's surface under the drawn centre (a ray from the drawing's camera)
    fl = []
    for (fu, fv), col in FLOWERS:
        A = (v0 - fv) / S; dd = 4.; o = np.array([(fu - cu) / S, A * CP + dd * SP, -A * SP + dd * CP]); p, nr = hit(o, -V.DIR); fl.append((p, nr, col))
    # the unseen back: the same four turned about 180 degrees round the bush (rotational symmetry), at the surface there
    back = []
    for p, nr, col in fl:
        a = np.pi + rng.uniform(-.35, .35); cs, sn = np.cos(a), np.sin(a); q = p - [c[0], 0, c[2]]
        q = np.array([cs * q[0] + sn * q[2], min(q[1], .85 * (c[1] + r[1])), -sn * q[0] + cs * q[2]]); h = np.array([q[0], 0, q[2]]); h /= np.linalg.norm(h)
        o = np.array([c[0], q[1] + .25, c[2]]) + h * 3; d = np.array([c[0], q[1], c[2]]) - o; d /= np.linalg.norm(d)
        pp, nn = hit(o, d); back.append((pp, nn, col))
    R = 34 / S; petals = {'pink': [], 'white': []}; cents = []; fmeta = []
    for i, (p, nr, col) in enumerate(fl + back):
        nf = nr / np.linalg.norm(nr); hz = np.array([p[0] - c[0], 0, p[2] - c[2]]); hz /= max(np.linalg.norm(hz), 1e-6)
        nf = nf + (V.DIR if i < 4 else hz) * .6; nf /= np.linalg.norm(nf)
        Vf, Fp, Fc = flower(p + nf * R * .02, nf, R * (1 + rng.uniform(-.05, .05)), rng, rng.uniform(0, 1.2))
        petals[col].append((Vf, Fp)); cents.append((Vf, Fc)); fmeta.append(dict(c=p.tolist(), n=nf.tolist(), col=col, drawn=i < 4))
    return dict(body=dict(dense=(dv, df, dn), low=(lv, lf), sway=True), pink=dict(low=G.merge(petals['pink']), sway=True, palette='pink'),
                white=dict(low=G.merge(petals['white']), sway=True, palette='white'), centre=dict(low=G.merge(cents), sway=True, palette='orange')), \
        dict(flowers=fmeta, body=dict(c=c.tolist(), r=r.tolist()))
# ======================================================================= main
PRE = {'oak': 'o', 'birch': 'b', 'pine': 'p', 'boulder': 'm', 'rock': 'r', 'bush': 'u'}
def main(only=None):
    rng = np.random.default_rng(11); t0 = time.time()
    dense = {}; low = {}; rig = {}; fit = []; ious = {}
    for name, fn in (('oak', oak), ('birch', birch), ('pine', pine), ('boulder', boulder), ('rock', rock), ('bush', bush)):
        if only and name not in only: continue
        parts, meta = fn(rng); pre = PRE[name]; rig[name] = {k: v for k, v in meta.items() if k not in ('mask', 'small_masks', 'peb')}
        allv = []; allf = []
        for pn, P in parts.items():
            key = pre + '_' + pn
            if 'dense' in P and 'low' in P: dense[key] = P['dense']; low[key] = P['low']
            elif 'dense' in P:
                dv, df, dn = clean(*P['dense']); lv, lf = decimate(dv, df, P['target'])
                if P.get('ground'):      # flatten what is under the ground; drop the low faces lying flat on it
                    dv = dv.copy(); dv[:, 1] = np.maximum(dv[:, 1], 0); lv = lv.copy(); lv[:, 1] = np.maximum(lv[:, 1], 0); lf = lf[lv[lf][:, :, 1].max(1) > 1e-4]
                    keep = dv[df][:, :, 1].max(1) > 1e-4; df = df[keep]
                dense[key] = (dv, df, dn); low[key] = (lv, lf)
            else:
                lv, lf = P['low']; lv = np.asarray(lv, F32); lf = np.asarray(lf, np.int64)
                # dense: flat subdivision, about 0.012 units per step
                area = np.linalg.norm(np.cross(lv[lf[:, 1]] - lv[lf[:, 0]], lv[lf[:, 2]] - lv[lf[:, 0]]), axis=1).sum() / 2
                nsub = int(np.clip(np.sqrt(area / len(lf) / (P.get('step', .016) ** 2 / 2)), 4, 40))
                Pd, Fd, Nd, _ = G.subdivide(lv, lf, nsub); dense[key] = (Pd, Fd, Nd); low[key] = (lv, lf)
            rig[name].setdefault('parts', {})[pn] = dict(sway=P['sway'], palette=P.get('palette'), low_tris=int(len(low[key][1])), dense_tris=int(len(dense[key][1])))
            allv.append(low[key][0]); allf.append(low[key][1])
        lv, lf = G.merge(list(zip(allv, allf))); _, mm, _ = V.obj(name); pr = V.proj(name)
        sil = G.raster(lv, lf, pr, mm.shape); ious[name] = round(G.iou(sil, mm), 3)
        x0, y0, x1, y1 = V.OBJ[name]['box']; rgb = V.sheet()[0]; vis = (rgb[y0:y1, x0:x1] * .55).astype(np.uint8)
        a, b = mm[y0:y1, x0:x1], sil[y0:y1, x0:x1]; vis[a & ~b] = (255, 0, 0); vis[b & ~a] = (0, 120, 255); e = b & ~ndi.binary_erosion(b); vis[e] = (255, 255, 0)
        fit.append(vis); rig[name]['tris'] = int(len(lf)); rig[name]['bbox'] = [lv.min(0).tolist(), lv.max(0).tolist()]
        for k in [k for k in low if k.startswith(pre + "_")]: print("   ", k, "low", len(low[k][1]), "dense", len(dense[k][1]))
        print(f'{name:8s} game tris {len(lf):4d}  dense tris {sum(len(dense[k][1]) for k in dense if k.startswith(pre + "_")):8d}  outline IoU {ious[name]}  ({time.time() - t0:.0f}s)', flush=True)
    if not only:
        np.savez(V.ME + 'out/dense.npz', **{k + '_' + s: a for k, (v, f, nn) in dense.items() for s, a in (('v', v), ('f', f), ('n', nn))})
        np.savez(V.ME + 'out/low_exact.npz', **{k + '_' + s: a for k, (v, f) in low.items() for s, a in (('v', v), ('f', f.astype(np.int32)))})
        json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1, default=float)
        print('dense total', sum(len(d[1]) for d in dense.values()), 'game total', sum(len(l[1]) for l in low.values()), 'IoU', ious)
    Hm = max(f.shape[0] for f in fit); row = np.hstack([np.pad(f, ((0, Hm - f.shape[0]), (0, 4), (0, 0)), constant_values=255) for f in fit])
    cv2.imwrite(V.ME + 'out/fit.png', cv2.cvtColor(row, cv2.COLOR_RGB2BGR))
if __name__ == '__main__': main(sys.argv[1:] or None)
