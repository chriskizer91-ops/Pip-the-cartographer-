# Ink bottle game shapes (low poly), placed through the K0 drawing's camera (bottom row SECOND; dbg/grid.png gives the sheet pixels).
# Frame: bottle axis = y, base centre at the origin (picture (u0, v0)); the quill leans toward +x (camera right) in a plane through
# the axis that faces the camera.
#   glass : 8-sided faceted bottle, 6 rings (bottom, lower belt, widest, shoulder knee, neck base, neck top) = 5 bands x 16     80
#           (no bottom cap: it stands on the floor)
#   brass : neck ring: outer band (16) + flat top (16)                                                                         32
#   ink   : the dark opening: a shallow 8-triangle cone dipping into the ring                                                    8
#   quill : one sheet (drawn both sides in the game), split along the shaft into two vanes; each vane is ear-clipped, its barb
#           tips set back from the shaft (a V crease, so the vanes are faceted)                                               ~30
import numpy as np
import views as V
F32 = np.float32
K = 8
TH = np.radians(-50.)                         # the kit camera's yaw (the other K0 props fit near -48 .. -52 deg)
CAM0 = dict(th=TH, ph=np.radians(12.), s=810., u0=543., v0=914.)
A00 = np.radians(0.)                          # octagon phase (fitted)
# bottle profile measured on the sheet (row of the ring's centre in the picture, drawn half-width in px), bottom to top
PROF = [(914., 66.), (886., 92.), (840., 102.5), (797., 80.), (779., 49.), (750., 47.)]   # the neck top hides inside the brass ring (no gap)
RING = dict(bot=(755., 54.), top=(734., 54.), hole=36., dip=.035)
# quill outline on the sheet (from dbg/quill_poly.png): shaft from the tip down to the stalk's foot in the opening; left vane
# outline (tip -> stalk foot, left edge) and right vane outline (stalk foot -> tip, right edge)
SHAFT = [(728., 518.), (670., 555.), (630., 595.), (595., 640.), (567., 695.), (548., 746.)]
LEFT = [(666., 526.), (596., 561.), (588., 594.), (578., 578.), (564., 593.), (562., 621.), (555., 612.), (538., 653.), (545., 677.),
        (552., 706.), (548., 718.), (543., 746.)]
RIGHT = [(553., 746.), (561., 724.), (567., 712.), (588., 706.), (592., 697.), (627., 687.), (649., 665.), (636., 659.), (662., 651.),
         (691., 609.), (669., 605.), (701., 584.)]
CREASE = .22                                  # barb tips set back (along the view) by this fraction of their distance from the shaft
def orient(v, f, want):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * want).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return f
def width_factor(cam, a0):
    R = V.cam_vectors(cam['th'], cam['ph'])[0]; a = a0 + 2 * np.pi * np.arange(K) / K
    return float(np.max(np.cos(a) * R[0] + np.sin(a) * R[2]))
def ring(cam, row, hw, a0, ycen=None):
    """an octagon ring whose silhouette half-width in the picture is hw px, its centre seen at picture row `row`"""
    s, ph = cam['s'], cam['ph']; rc = hw / s / width_factor(cam, a0); y = (cam['v0'] - row) / (s * np.cos(ph)) if ycen is None else ycen
    a = a0 + 2 * np.pi * np.arange(K) / K; return np.stack([rc * np.cos(a), np.full(K, y), rc * np.sin(a)], 1)
def bands(rings):
    v = np.vstack(rings); F = []
    for i in range(len(rings) - 1):
        for j in range(K):
            a, b, c, d = i * K + j, i * K + (j + 1) % K, (i + 1) * K + j, (i + 1) * K + (j + 1) % K; F += [(a, c, b), (b, c, d)]
    return v, np.array(F)
def outward(v, F):
    c = v[F].mean(1); return orient(v, F, np.stack([c[:, 0], np.zeros(len(F)), c[:, 2]], 1))
def glass(cam, a0, prof=PROF):
    rs = [ring(cam, r, w, a0) for r, w in prof]; rs[0][:, 1] = 0.          # the bottom ring sits on the floor
    v, F = bands(rs); return v.astype(F32), outward(v, F)
def brass(cam, a0, P=RING):
    b, t = ring(cam, *P['bot'], a0), ring(cam, *P['top'], a0)
    hole = ring(cam, P['top'][0], P['hole'], a0)
    v, F = bands([b, t]); F = outward(v, F)
    v2 = np.vstack([t, hole]); F2 = []
    for j in range(K):
        a, b_, c, d = j, (j + 1) % K, K + j, K + (j + 1) % K; F2 += [(a, c, b_), (b_, c, d)]
    F2 = orient(v2, np.array(F2), np.tile([0, 1., 0], (len(F2), 1)))
    vv = np.vstack([v, v2]); FF = np.vstack([F, F2 + len(v)])
    hv = np.vstack([hole, [[0, hole[0, 1] - P['dip'], 0]]]); hf = np.array([(K, j, (j + 1) % K) for j in range(K)])
    hf = orient(hv, hf, np.tile([0, 1., 0], (K, 1)))
    return (vv.astype(F32), FF), (hv.astype(F32), hf)
def earclip(P):
    """triangulate a simple 2-D polygon (picture pixels) by ear clipping; returns index triples"""
    P = np.asarray(P, np.float64); idx = list(range(len(P))); area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    sg = 1 if area > 0 else -1; T = []
    cr = lambda a, b, c: ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * sg
    while len(idx) > 3:
        best = None
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = P[i0], P[i1], P[i2]
            if cr(a, b, c) <= 1e-9: continue
            if any(cr(a, b, P[j]) > 0 and cr(b, c, P[j]) > 0 and cr(c, a, P[j]) > 0 for j in idx if j not in (i0, i1, i2)): continue
            # prefer fat ears (the smallest angle largest) so the vanes get even facets
            e = [np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)]; q = cr(a, b, c) / max(e) ** 2
            if best is None or q > best[0]: best = (q, k)
        if best is None: break
        k = best[1]; T.append((idx[k - 1], idx[k], idx[(k + 1) % len(idx)])); idx.pop(k)
    T.append(tuple(idx)); return T
def seg_dist(p, A):
    d = []
    for a, b in zip(A[:-1], A[1:]):
        ab = b - a; t = np.clip((p - a) @ ab / (ab @ ab), 0, 1); d.append(np.linalg.norm(p - a - ab * t))
    return min(d)
def quill(cam, crease=CREASE):
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); n = np.array([D[0], 0, D[2]]); n /= np.linalg.norm(n)   # the plane faces the camera
    S = np.array(SHAFT); L_ = np.array(LEFT); Rt = np.array(RIGHT)
    polyL = np.vstack([S[:1], L_, S[:0:-1]])           # tip, left edge down to the stalk foot, back up the shaft (foot .. second point)
    polyR = np.vstack([S[::-1], Rt[::-1]])             # stalk foot up the shaft to the tip, then the right edge back down to the foot
    pts = []; F = []
    for poly in (polyL, polyR):
        base = len(pts); T = earclip(poly)
        for (u, v) in poly:
            p = V.pic_on_plane(cam, u, v, n, 0.)
            d = seg_dist(np.array([u, v]), S) / cam['s']; pts.append(p - D * crease * d)
        F += [(a + base, b + base, c + base) for a, b, c in T]
    v = np.array(pts); F = orient(v, np.array(F), np.tile(D, (len(F), 1)))
    return v.astype(F32), F
def build(cam, a0=A00):
    (bv, bf), (hv, hf) = brass(cam, a0)
    return {'glass': glass(cam, a0), 'brass': (bv, bf), 'ink': (hv, hf), 'quill': quill(cam)}
NAMES = ('glass', 'brass', 'ink', 'quill')
if __name__ == '__main__':
    p = build(CAM0); print({n: len(x[1]) for n, x in p.items()}, sum(len(x[1]) for x in p.values()))
