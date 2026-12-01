# Cameras of the two drawings (orthographic, yaw about y, a small downward pitch) and their mirrors (for the unseen right side).
import numpy as np, json, os
import views as V
F32 = np.float32
def rot(yaw):
    c, s = np.cos(yaw), np.sin(yaw); return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]], F32)   # rows: screen x, y, depth (towards camera)
def mk(name, src, m=1, prio=1., cx=None, **kw):
    c = dict(V.CAM[src]); c.update(kw)
    if cx is not None: c['cx'] = cx
    return dict(name=name, src=src, m=m, prio=prio, yaw=float(c['yaw']), cx=float(c['cx']), cv=float(c['cv']), pitch=float(c['pitch']))
def project(p, vw):
    p = np.asarray(p, F32) * np.array([vw['m'], 1, 1], F32); q = p @ rot(vw['yaw']).T
    cp, sp = np.cos(vw['pitch']), np.sin(vw['pitch'])
    y = q[..., 1] * cp - q[..., 2] * sp; d = q[..., 2] * cp + q[..., 1] * sp
    return vw['cx'] + q[..., 0] * V.S, vw['cv'] - y * V.S, d
def vdir(vw):
    """unit vector from the model towards this view's camera"""
    cp, sp = np.cos(vw['pitch']), np.sin(vw['pitch'])
    d = rot(vw['yaw']).T @ np.array([0, sp, cp], F32); return (d * np.array([vw['m'], 1, 1], F32)).astype(F32)
def zbuf(u, v, depth, shape, k=2):
    H, Wd = shape; zb = np.full(H * Wd, -1e9, F32)
    for dx in range(k):
        for dy in range(k):
            ui = (u + dx - (k - 1) / 2).round().astype(int); vi = (v + dy - (k - 1) / 2).round().astype(int); ok = (ui >= 0) & (ui < Wd) & (vi >= 0) & (vi < H)
            np.maximum.at(zb, vi[ok] * Wd + ui[ok], depth[ok])
    return zb.reshape(H, Wd)
def sample(img, u, v):
    H, Wd = img.shape[:2]; return img[np.clip(np.round(v).astype(int), 0, H - 1), np.clip(np.round(u).astype(int), 0, Wd - 1)]
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
FITS = json.load(open(V.ME + 'out/fits.json')) if os.path.exists(V.ME + 'out/fits.json') else {}
def views(part):
    """the cameras used for one part: its own fitted 3/4 centre column (each part is centred on x = 0), side, and both mirrors"""
    cx = FITS.get('cx_' + part, V.CAM['q']['cx'])
    return [mk('q', 'q', cx=cx), mk('qM', 'q', m=-1, prio=.9, cx=cx), mk('side', 'side'), mk('sideM', 'side', m=-1, prio=.9)]
