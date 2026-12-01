# Dense body and ball hulls.
# Body: per pixel row an ellipse spanned by the front and side outlines (thorns removed), then cut by the 3/4-front, 3/4-back and back
# outlines (a visual hull: every view's outline is a wall the body may not cross). The 3/4 and back views' camera angle and centre
# column are fitted to the sheet first (silhouette overlap). Ball: a sphere whose radius follows the ball drawing's outline.
import numpy as np, json, sys, os, time, cv2
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, render as R
F32 = np.float32
O = np.load(V.ME + 'out/outlines.npz'); INFO = json.load(open(V.ME + 'out/outlines.json'))
def rot(yaw): return R.rot_y(-yaw)
def project(p, yaw, cx, m=1, sx=1.):
    q = (p * np.array([m, 1, 1], F32)) @ rot(yaw).T; return cx + q[..., 0] * V.S * sx, V.GY - q[..., 1] * V.S, q[..., 2]
def runs_ext(row):
    xs = np.nonzero(row)[0]; return (xs.min(), xs.max() + 1) if len(xs) else None
def sdt(mask):
    """signed distance in px (positive inside)"""
    return (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)).astype(F32)
SD = {k: sdt(O[k]) for k in ('front', 'side', 'q1', 'q3', 'back')}
def sample(img, u, v):
    H, Wd = img.shape; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
# per-row extents (v -> x range, z range)
ROWX = {}; ROWZ = {}
for v in range(INFO['front']['vmin'], INFO['front']['vmax'] + 1):
    e = runs_ext(O['front'][v]); ROWX[v] = ((e[0] - V.FCX) / V.S, (e[1] - V.FCX) / V.S) if e else None
for v in range(INFO['side']['vmin'], INFO['side']['vmax'] + 1):
    e = runs_ext(O['side'][v]); ROWZ[v] = ((V.SCZ - e[1]) / V.S, (V.SCZ - e[0]) / V.S) if e else None
VS = np.array(sorted(set(ROWX) & set(ROWZ)))
YS = (V.GY - VS) / V.S
X0 = np.array([ROWX[v][0] for v in VS]); X1 = np.array([ROWX[v][1] for v in VS]); Z0 = np.array([ROWZ[v][0] for v in VS]); Z1 = np.array([ROWZ[v][1] for v in VS])
o = np.argsort(YS); YS, X0, X1, Z0, Z1 = YS[o], X0[o], X1[o], Z0[o], Z1[o]
# row-to-row pixel noise in the outlines would leave horizontal ridges: smooth the extents over ~3 rows
X0, X1, Z0, Z1 = [ndi.gaussian_filter1d(a, 2.5, mode='nearest') for a in (X0, X1, Z0, Z1)]
def ellip(p, P=2.0):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a, b, c, d = np.interp(y, YS, X0), np.interp(y, YS, X1), np.interp(y, YS, Z0), np.interp(y, YS, Z1)
    cx = (a + b) / 2; rx = np.maximum((b - a) / 2, 1e-3); cz = (c + d) / 2; rz = np.maximum((d - c) / 2, 1e-3)
    e = (np.abs((x - cx) / rx) ** P + np.abs((z - cz) / rz) ** P) ** (1 / P)
    f = (1 - e) * np.minimum(rx, rz)
    return np.minimum(np.minimum(f, y - YS.min()), YS.max() - y)
FITS = None
def body_field(p, views=True):
    f = ellip(p)
    if views and FITS:
        for k in ('q1', 'q3'):     # the back drawing is narrower than the front one (290 vs 306 px): it paints, it doesn't carve
            yaw, cx = FITS[k][:2]; u, v, _ = project(p, yaw, cx); f = np.minimum(f, sample(SD[k], u, v) / V.S + .004)
    return f
BC = INFO['ball']['c']; BALL_C = np.array([0, (V.BGY - BC[1]) / V.S, 0], F32)
_th = np.linspace(0, 360, 720, endpoint=False)
def _ball_r():
    m = O['ball']; c = BC; rs = np.arange(0, 220, .5); r = np.zeros(len(_th))
    for i, t in enumerate(_th):
        u = c[0] + rs * np.cos(np.radians(t)); v = c[1] - rs * np.sin(np.radians(t)); idx = np.nonzero(m[np.clip(v.round().astype(int), 0, m.shape[0] - 1), np.clip(u.round().astype(int), 0, m.shape[1] - 1)])[0]
        r[i] = rs[idx.max()] if len(idx) else 0
    return ndi.gaussian_filter1d(r, 3, mode='wrap') / V.S
BALL_RT = _ball_r(); BALL_RM = float(BALL_RT.mean())
def ball_field(p):
    q = p - BALL_C; ang = np.degrees(np.arctan2(q[..., 1], q[..., 0])) % 360; rr = np.interp(ang, _th, BALL_RT, period=360)
    rxy = np.hypot(q[..., 0], q[..., 1]); w = rxy / np.maximum(np.linalg.norm(q, axis=-1), 1e-6)   # towards the poles (+-z) blend to the mean radius
    R_ = rr * w + BALL_RM * (1 - w); return R_ - np.linalg.norm(q, axis=-1)
def mesh_field(fn, lo, hi, h, sigma=1.0):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]; f = np.empty(n, F32)
    for k in range(n[0]):
        Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1); f[k] = fn(Pp)[0]
    if sigma: f = ndi.gaussian_filter(f, sigma)
    f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1
    v, fc, _, _ = marching_cubes(f, 0, spacing=(h, h, h)); del f
    v = (v + lo).astype(F32); fc = fc[:, ::-1].astype(np.int32)
    m = trimesh.Trimesh(v, fc, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fc))); cc = max(cc, key=len); fc = fc[cc]
    used = np.unique(fc); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; fc = rm[fc].astype(np.int32)
    vol = np.einsum('ij,ij->i', v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    return v, fc
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sil(v, yaw, cx, shape, m=1, sx=1.):
    u, vv, d = project(v, yaw, cx, m, sx); s = zbuf(u, vv, d, shape, 2) > -1e8; return ndi.binary_fill_holes(ndi.binary_closing(s, iterations=2))
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
# A round body's outline barely changes with the camera angle, so the angles come from the feet (their spacing on screen is
# cos(yaw) x their spacing in the front view): 3/4 front .55, 3/4 back 2.35 (between the feet's 2.51 and the face's ~1.95: the
# drawing's snout is exaggerated), back pi (feet symmetric). The centre column is then fitted to the outline.
YAWS = {'q1': .55, 'q3': 2.35, 'back': np.pi}
def fit_views(v):
    sub = v[::4]; out = {}; shape = O['front'].shape
    for k, i in (('q1', 1), ('q3', 3), ('back', 4)):
        ref = O[k]; x0, x1 = V.VIEW_X[i]; best = None; yaw = YAWS[k]
        for sx in (np.arange(.9, 1.031, .01) if k == 'back' else [1.]):
            for cx in np.arange((x0 + x1) / 2 - 40, (x0 + x1) / 2 + 41, 1):
                sc = iou(sil(sub, yaw, cx, shape, 1, sx), ref)
                if best is None or sc > best[0]: best = (sc, float(yaw), float(cx), float(sx))
        out[k] = [best[1], best[2], best[0], best[3]]; print('fit', k, 'yaw %.3f cx %.1f sx %.2f IoU %.3f' % (best[1], best[2], best[3], best[0]), flush=True)
    return out
if __name__ == '__main__':
    t = time.time(); H = float(os.environ.get('BH_H', .0042))
    lo, hi = (-.75, YS.min() - .02, -.72), (.75, YS.max() + .02, .62)
    v0, f0 = mesh_field(lambda p: body_field(p, False), lo, hi, .012, 0); print('coarse hull', len(f0), round(time.time() - t, 1), flush=True)
    FITS = fit_views(v0)
    v, f = mesh_field(body_field, lo, hi, H, 1.0); print('body tris', len(f), v.min(0).round(3), v.max(0).round(3), round(time.time() - t, 1), flush=True)
    shape = O['front'].shape; ious = {'front': iou(sil(v[::2], 0, V.FCX, shape), O['front']), 'side': iou(sil(v[::2], np.pi / 2, V.SCZ, shape), O['side'])}
    for k in ('q1', 'q3', 'back'): ious[k] = iou(sil(v[::2], FITS[k][0], FITS[k][1], shape, 1, FITS[k][3]), O[k])
    print('body hull IoU (thorns removed)', {k: round(x, 3) for k, x in ious.items()})
    r = BALL_RM + .03; bv, bf = mesh_field(ball_field, BALL_C - r, BALL_C + r, H, 1.0); print('ball tris', len(bf), round(time.time() - t, 1))
    np.savez(V.ME + 'out/hull.npz', body_v=v, body_f=f, ball_v=bv, ball_f=bf)
    json.dump({'fits': FITS, 'hull_iou': ious, 'ball_c': BALL_C.tolist(), 'ball_r': BALL_RM}, open(V.ME + 'out/fits.json', 'w'), indent=1)
