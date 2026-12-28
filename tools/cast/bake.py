"""Turns a big painted model into a small one: fewer triangles, a fresh unwrap, and its paint baked onto one new picture.
Used by characters.py and blades.py. Needs numpy, scipy, pillow, meshoptimizer, xatlas."""
import base64, io, json, os, zlib
import numpy as np
import ctypes, meshoptimizer, xatlas
from meshoptimizer._loader import lib as MO
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

_z, _p = ctypes.c_size_t, ctypes.c_void_p   # the wrapper leaves this one's types out
MO.meshopt_simplifyWithAttributes.argtypes = [_p, _p, _z, _p, _z, _z, _p, _z, _p, _z, _p, _z, ctypes.c_float, ctypes.c_uint, _p]
MO.meshopt_simplifyWithAttributes.restype = _z
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def weld(P, T, tol=5):
    """joins vertices at the same place: (kept vertex numbers, triangles over them)"""
    _, first, inv = np.unique(np.round(P, tol), axis=0, return_index=True, return_inverse=True)
    t = inv.ravel()[T]; ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return first, t[ok]


def parts(T, n):
    r = np.concatenate([T[:, 0], T[:, 1]]); c = np.concatenate([T[:, 1], T[:, 2]])
    return connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)[1]


def normals(P, T):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-20)[:, None], a / 2


def simplify(P, T, keep, attrs=None, weight=0.):
    """keep: share of the triangles to keep"""
    want = max(4, int(len(T) * keep)) * 3
    if want >= T.size: return T
    out = np.zeros(T.size, 'u4'); a = (attrs if attrs is not None else np.zeros((len(P), 1))).astype('f4')
    k = meshoptimizer.simplify_with_attributes(out, np.ascontiguousarray(T, 'u4').ravel(), np.ascontiguousarray(P, 'f4'), np.ascontiguousarray(a), np.full(a.shape[1], weight, 'f4'), vertex_lock=np.zeros(len(P), 'u1'), target_index_count=want, target_error=.2)
    return out[:k].reshape(-1, 3).astype('i8')


def unwrap(P, T, size, gain=None, pad=2):
    """a new unwrap; gain: how much bigger each triangle is drawn on the picture (1 = its true size). (vertex numbers, triangles, uv 0..1)"""
    # triangles with different gains can't share a scaled vertex, so each gain is its own mesh in the packing
    gain = np.ones(len(T)) if gain is None else gain; at = xatlas.Atlas(); groups = []
    for g in np.unique(gain):
        t = T[gain == g]; v, tt = np.unique(t, return_inverse=True); at.add_mesh((P[v] * g).astype('f4'), tt.reshape(-1, 3).astype('u4')); groups.append(v)
    co = xatlas.ChartOptions(); co.max_cost = 4.; po = xatlas.PackOptions(); po.resolution = size; po.padding = pad; po.bilinear = True; po.create_image = False
    # the biggest scale that still fits one picture
    lo, hi, best = 1., None, None; s = size / max(np.ptp(P, axis=0).max() * 2.5, 1e-9)
    for _ in range(14):
        a2 = xatlas.Atlas()
        for g, v in zip(np.unique(gain), groups):
            t = T[gain == g]; a2.add_mesh((P[v] * g).astype('f4'), np.searchsorted(v, t).astype('u4'))
        po.texels_per_unit = s; a2.generate(co, po)
        fits = a2.atlas_count == 1 and max(a2.width, a2.height) <= size
        if fits: best = (a2, s); lo = s; s = s * 1.25 if hi is None else (lo + hi) / 2
        else: hi = s; s = s / 1.25 if best is None else (lo + hi) / 2
        if hi and best and hi / lo < 1.01: break
    at, s = best; V, F, U, o = [], [], [], 0
    for k, v in enumerate(groups):
        m, f, uv = at[k]; V.append(v[m]); F.append(f.astype('i8') + o); U.append(uv * [at.width, at.height] / size); o += len(m)
    print('   unwrap: %d charts, %.0f pixels a unit' % (at.chart_count, s)); return np.concatenate(V), np.concatenate(F), np.concatenate(U)


def scatter(P, T, n):
    """n points spread over the surface: (triangle, barycentric)"""
    _, a = normals(P, T); a = np.maximum(a, a.sum() * 1e-7); rng = np.random.default_rng(7)
    k = np.maximum(3, np.round(a / a.sum() * n)).astype(int); tri = np.repeat(np.arange(len(T)), k); u = rng.random((len(tri), 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]
    return tri, np.column_stack([1 - u.sum(1), u])


def paint_from(P, T, UV, img, n=2500000, lift=None):
    """the big model as a cloud of painted points, to bake from"""
    tri, b = scatter(P, T, n); p = (P[T[tri]] * b[:, :, None]).sum(1); nn = normals(P, T)[0][tri]; uv = (UV[T[tri]] * b[:, :, None]).sum(1)
    a = np.asarray(img, 'f4'); h, w = a.shape[:2]; x = np.clip((uv[:, 0] * w).astype(int), 0, w - 1); y = np.clip((uv[:, 1] * h).astype(int), 0, h - 1)
    return p, nn, a[y, x]


def bake(P, T, UV, size, cloud, bend=.012, over=2):
    """fills the new picture: every pixel takes the paint of the nearest point of the big model facing the same way.
    bend: how many metres off a turned-away point counts as being"""
    S = size * over; img = np.zeros((S, S, 3), 'f4'); hit = np.zeros((S, S), bool); N = normals(P, T)[0]
    px, py, q, qn = [], [], [], []
    for t in range(len(T)):
        a = UV[T[t]] * S; x0, y0 = np.floor(a.min(0) - 1).astype(int); x1, y1 = np.ceil(a.max(0) + 1).astype(int)
        gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1, S)), np.arange(max(y0, 0), min(y1, S))); gx = gx.ravel(); gy = gy.ravel()
        d = (a[1, 1] - a[2, 1]) * (a[0, 0] - a[2, 0]) + (a[2, 0] - a[1, 0]) * (a[0, 1] - a[2, 1])
        if abs(d) < 1e-12: continue
        X = gx + .5 - a[2, 0]; Y = gy + .5 - a[2, 1]; u = ((a[1, 1] - a[2, 1]) * X + (a[2, 0] - a[1, 0]) * Y) / d; v = ((a[2, 1] - a[0, 1]) * X + (a[0, 0] - a[2, 0]) * Y) / d; w = 1 - u - v
        e = -.75 / np.sqrt(abs(d)); k = (u > e) & (v > e) & (w > e)
        px.append(gx[k]); py.append(gy[k]); q.append(u[k, None] * P[T[t, 0]] + v[k, None] * P[T[t, 1]] + w[k, None] * P[T[t, 2]]); qn.append(np.repeat(N[t][None], k.sum(), 0))
    px, py, q, qn = map(np.concatenate, (px, py, q, qn)); cp, cn, cc = cloud
    tree = cKDTree(np.column_stack([cp, cn * bend])); _, i = tree.query(np.column_stack([q, qn * bend]), k=4, workers=4)
    img[py, px] = cc[i].mean(1); hit[py, px] = True
    # soft edges: spread the paint outwards so no black shows at a seam, then halve
    from scipy.ndimage import distance_transform_edt
    ii = distance_transform_edt(~hit, return_distances=False, return_indices=True); img = img[ii[0], ii[1]]
    out = Image.fromarray(np.clip(img, 0, 255).astype('u1')).resize((size, size), Image.BOX); print('   baked %.0f%% of a %d picture' % (hit.mean() * 100, size)); return out


def order(T, n):
    """triangles in a neighbourly order, vertices numbered as they are first used: it squeezes smaller"""
    out = np.zeros(T.size, 'u4'); meshoptimizer.optimize_vertex_cache(out, T.astype('u4').ravel(), T.size, n); t = out.reshape(-1, 3).astype('i8')
    _, f = np.unique(t.ravel(), return_index=True); keep = t.ravel()[np.sort(f)]; new = np.full(n, -1, 'i8'); new[keep] = np.arange(len(keep)); return new[t], keep


def squeeze(arrays):
    """arrays -> one deflated block. Each column is stored as differences, low bytes then high bytes (shared/cast.js reads it back)"""
    raw = b''
    for a in arrays:
        a = a.reshape(len(a), -1).astype('i8')
        for c in range(a.shape[1]):
            d = np.diff(a[:, c], prepend=0) & 0xffff; raw += (d & 255).astype('u1').tobytes() + (d >> 8).astype('u1').tobytes()
    z = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(z.compress(raw) + z.flush()).decode()


def webp(img, q=86):
    b = io.BytesIO(); img.save(b, 'WEBP', quality=q, method=6); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


def write(group, data):
    p = os.path.join(ROOT, 'src', 'extra', group + '.json'); os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(data, open(p, 'w'), separators=(',', ':')); print('%s: %d KB' % (p, os.path.getsize(p) // 1024))
