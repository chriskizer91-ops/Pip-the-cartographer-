# Heron statue game shapes (low poly, K4 wetland kit, bottom row, left), built in "drawing units" (the camera of out/cam.json with
# s = 100 px per unit; sculpt.py scales everything to the card's 2.5 m). Model frame: base y = 0 (plinth bottom), the lower box's
# footprint centred at x = z = 0, the plinth's drawn wide face to +z.
#   plinth   two stacked stone boxes (fitted from the drawn corners, tools/fit.py), top and four sides each: 2 x 10       20
#   bird     the carved heron: its drawn outline (magenta screen and foliage keyed out, cut at the plinth top) is triangulated in
#            the picture, lifted onto the upright plane through the plinth top's centre that faces the camera's horizontal view
#            direction (the drawing is a side view of the bird), then inflated both ways (front = the drawn side, back = its mirror)
#            with a round section from the outline's distance map: a faceted, closed stone body, neck, head, plume, beak, legs.
#   leaves   leaf cards round the plinth's foot (each 4 triangles, a little V fold along the midrib, double sided in the game),
#            rooted on the lower box's ledge or the ground, tip at the drawn tip
#   flowers  the three pink flowers, flat 8-sided fans (8 triangles), placed once where the drawing puts them
import numpy as np, json, cv2
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
import views as V, geo as G
F32 = np.float32
def load_cam():
    return json.load(open(V.ME + 'out/cam.json'))
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
def on_plane(cam, u, v, n, b):
    """the 3D point seen at picture (u, v) that lies on the plane n . p = b"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); n = np.asarray(n, float)
    p0 = R * (u - cam['u0']) / cam['s'] + U * (cam['v0'] - v) / cam['s']; t = (b - n @ p0) / (n @ D); return p0 + D * t
def box(c, w, h, d):
    x, y, z = c; xs, zs = (x - w / 2, x + w / 2), (z - d / 2, z + d / 2)
    Vv = np.array([(xs[i], y + h * j, zs[k]) for j in (0, 1) for i in (0, 1) for k in (0, 1)], float)   # index = j*4 + i*2 + k
    Q = [(4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]                           # top, left, right, back, front
    F = [(a, b, c_) for a, b, c_, d_ in Q] + [(a, c_, d_) for a, b, c_, d_ in Q]
    return G.orient_out(Vv, F, np.array([x, y + h / 2, z]))
def plinth(P):
    lo = box((0, 0, 0), P['W0'], P['h0'], P['D0']); up = box((P['ox'], P['h0'], P['oz']), P['W1'], P['H1'], P['D1'])
    return G.merge([lo, up])
def top_centre(P): return np.array([P['ox'], P['h0'] + P['H1'], P['oz']])
# ---------------------------------------------------------------- bird
def bird_mask(P):
    rgb, fg, mag = V.sheet(); H, S, Vv = V.hsv(rgb); cam = cam_of(P); proj = V.make_proj(cam)
    green = (H > 45) & (H < 170) & (S > .38); pink = ((H > 300) | (H < 25)) & (S > .25)
    low = np.arange(fg.shape[0])[:, None] > 855          # foliage only reaches up to the tail tip: above that, everything drawn is the bird
    m = fg & ~(low & (green | pink))
    pv, pf = plinth(P); pm = G.raster(pv, pf, proj, fg.shape)
    _, vt, _ = proj(top_centre(P)[None]); m &= ~pm | (np.arange(fg.shape[0])[:, None] < vt[0] + 2)
    m[int(vt[0]) + 3:] = False
    m = ndi.binary_opening(m, iterations=1); lab, n = ndi.label(m); sz = ndi.sum(m, lab, range(1, n + 1))
    m = lab == 1 + int(np.argmax(sz)); h = ndi.binary_fill_holes(m) & ~m; m |= h & fg; h &= ~fg; lab, n = ndi.label(h)       # keep real gaps (between the legs)
    sz = ndi.sum(h, lab, range(1, n + 1)); return m | np.isin(lab, 1 + np.nonzero(sz < 40)[0])
def outlines(M, eps, step):
    """the outer outline and the outlines of the gaps, simplified and resampled (all of them become the rim)"""
    cs, _ = cv2.findContours(M.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c in cs:
        if cv2.contourArea(c) < 40: continue
        poly = cv2.approxPolyDP(c, eps, True)[:, 0].astype(np.float64)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]; k = max(1, int(np.linalg.norm(b - a) // step)); out += [a + (b - a) * j / k for j in range(k)]
    return np.array(out)
def bird(P, eps=1.6, step=24, grid=28, kz=.8, sks=18):
    x0, y0, x1, y1 = V.REG; M = bird_mask(P)[y0:y1, x0:x1]
    out = outlines(M, eps, step)
    from skimage.morphology import skeletonize
    dt = ndi.distance_transform_edt(M); Rl = ndi.maximum_filter(dt, size=21)
    sk = np.argwhere(skeletonize(ndi.binary_erosion(M, iterations=2)) & (dt > 2.5))[:, ::-1].astype(float)
    inner = []
    for p in sk[np.argsort(-dt[sk[:, 1].astype(int), sk[:, 0].astype(int)])]:
        if all(np.hypot(*(p - q)) > sks for q in inner) and np.min(np.hypot(*(out - p).T)) > 5: inner.append(p)
    for yy in np.arange(grid / 2, M.shape[0], grid):
        for xx in np.arange(grid / 2, M.shape[1], grid):
            p = np.array([xx, yy])
            if dt[int(yy), int(xx)] > 7 and all(np.hypot(*(p - q)) > 9 for q in inner): inner.append(p)
    inner = np.array(inner); pts = np.vstack([out, inner]); T = Delaunay(pts).simplices
    Hh, Ww = M.shape
    def inside(p): return M[np.clip(p[:, 1].round().astype(int), 0, Hh - 1), np.clip(p[:, 0].round().astype(int), 0, Ww - 1)]
    cnt = np.zeros(len(T)); ws = [(1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]
    for w in ws: cnt += inside(np.einsum('k,tkd->td', np.array(w), pts[T]))
    T = T[(cnt / len(ws) >= .6) & inside(pts[T].mean(1))]
    nout = len(out); used = np.unique(T); rm = -np.ones(len(pts), int); rm[used] = np.arange(len(used)); pts = pts[used]; T = rm[T]
    rim = used < nout
    d = dt[pts[:, 1].astype(int).clip(0, Hh - 1), pts[:, 0].astype(int).clip(0, Ww - 1)]; R_ = Rl[pts[:, 1].astype(int).clip(0, Hh - 1), pts[:, 0].astype(int).clip(0, Ww - 1)]
    z = kz * np.sqrt(np.maximum(d * (2 * R_ - d), 0)) / P['s']; z[rim] = 0
    cam = cam_of(P); th = cam['th']; Nh = np.array([np.sin(th), 0, np.cos(th)]); b = Nh @ top_centre(P)
    base = np.array([on_plane(cam, u + x0, v + y0, Nh, b) for u, v in pts])
    n = len(pts); bi = np.where(rim, np.arange(n), n + np.cumsum(~rim) - 1)     # back copies of the interior points
    Vv = np.vstack([base + z[:, None] * Nh, base[~rim] - z[~rim, None] * Nh])
    vf, ff = G.orient_dir(Vv, T, Nh); vb, fb = G.orient_dir(Vv, bi[T], -Nh)
    return Vv.astype(F32), np.vstack([ff, fb]), dict(plane_n=Nh.tolist(), plane_b=float(b), z_max=float(z.max()))
# ---------------------------------------------------------------- foliage
# leaf: root (x, y, z in drawing units; 'L' = on the lower box's top ledge, 'G' = ground), drawn tip (u, v), half width px, heading deg
def leaves_def(P):
    h0 = P['h0']; W0 = P['W0'] / 2
    return [  # left cluster
        ((-W0 + .1, h0, .05), (157.5, 872.5), 7.5, 160), ((-W0 + .1, h0, .25), (147.5, 917.0), 7.5, 175),
        ((-.35, 0, -P['D0'] / 2 - .08), (213.0, 861.0), 5.0, 130), ((-.2, 0, -P['D0'] / 2 - .08), (226.0, 867.0), 4.5, 110),
        ((-W0 - .03, 0, .25), (133.8, 967.5), 7.0, 190), ((-W0 - .03, 0, .4), (148.8, 978.0), 6.0, 200),
        # right cluster
        ((W0 - .08, h0, -.38), (367.5, 866.0), 8.0, -40), ((W0 - .12, h0, -.42), (325.0, 862.5), 5.0, -80),
        ((W0 + .03, 0, -.25), (393.8, 916.0), 7.0, -20), ((W0 + .03, 0, -.05), (392.5, 955.0), 7.0, -10),
        ((W0 + .03, 0, .05), (365.0, 981.0), 6.5, 10), ((W0 + .03, 0, .2), (322.0, 975.0), 5.5, 110)]
def leaf(cam, root, tip, hw, head):
    a = np.radians(head); n = np.array([-np.sin(a), 0, np.cos(a)]); root = np.asarray(root, float); b = n @ root
    proj = V.make_proj(cam); ru, rv, _ = proj(root[None]); r2 = np.array([ru[0], rv[0]]); t2 = np.asarray(tip, float)
    ax = t2 - r2; L = np.linalg.norm(ax); ax /= L; pp = np.array([-ax[1], ax[0]])
    pts = [root]
    for f, w in ((.32, 1.15), (.66, 1.3)):
        for sgn in (-1, 1):
            q = r2 + ax * L * f + pp * hw * w * sgn; p = on_plane(cam, q[0], q[1], n, b); pts.append(p + n * .35 * hw * w / cam['s'])   # V fold
    pts.append(on_plane(cam, t2[0], t2[1], n, b))
    F = np.array([(0, 1, 2), (1, 3, 4), (1, 4, 2), (3, 5, 4)])
    return np.array(pts), F
# flower: drawn centre (u, v), radius px, constraint plane (n, b) the centre sits on, facing (world dir)
def flowers_def(P):
    W0 = P['W0'] / 2
    return [((167.5, 944.0), 15.5, (-1, 0, 0), W0 + .1, (-.3, .35, .9)),
            ((348.8, 936.3), 17.0, (1, 0, 0), W0 + .12, (.6, .35, .7)),
            ((364.0, 906.0), 10.0, (1, 0, 0), W0 + .05, (.6, .5, .4))]
def flower(cam, c, r, n, b, face):
    C = on_plane(cam, c[0], c[1], n, b)
    f = np.asarray(face, float); f /= np.linalg.norm(f); e1 = np.cross(f, [0, 1., 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, f)
    R = r / cam['s']; a = np.radians(22.5 + 45 * np.arange(8))
    Vv = np.vstack([C + f * R * .12, C + R * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)])
    F = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)]; return G.orient_dir(Vv, F, f)
def stem(C, w=.018):
    C = np.asarray(C, float); out = []
    for e in (np.array([1., 0, 0]), np.array([0, 0, 1.])):
        Vv = np.array([C - e * w, C + e * w, (C - e * w) * [1, 0, 1], (C + e * w) * [1, 0, 1]]); out.append((Vv, np.array([(0, 2, 3), (0, 3, 1)])))
    return G.merge(out)
def foliage(P):
    cam = cam_of(P); L = [leaf(cam, *d) for d in leaves_def(P)]
    Fl = [flower(cam, c, r, n, b, f) for c, r, n, b, f in flowers_def(P)]
    St = [stem(v[1:].mean(0) - np.asarray(f, float) / np.linalg.norm(f) * .03) for (v, _), (c, r, n, b, f) in zip(Fl, flowers_def(P))]
    return G.merge(L + St), G.merge(Fl)
def build(P=None, info=False):
    P = load_cam() if P is None else P
    bv, bf, bi = bird(P); lv, flv = foliage(P)
    parts = {'plinth': plinth(P), 'bird': (bv, bf), 'leaves': lv, 'flowers': flv}
    return (parts, bi) if info else parts
if __name__ == '__main__':
    p, bi = build(info=True); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()), bi)
