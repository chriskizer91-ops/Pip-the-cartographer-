# Dense hulls for the shell+plastron and the head (marching cubes): per height an ellipse (superellipse) spanned by the side view's
# length and the 3/4 view's width, then carved by the side view, the 3/4 view and the mirrored 3/4 view (left-right symmetry).
# Each part's 3/4 centre column is chosen so the part is centred on x = 0. Output: out/hull.npz, out/fits.json
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
F32 = np.float32
M = np.load(V.ME + 'out/masks.npz'); SH = M['fg'].shape
Q = V.CAM['q']; SC = V.CAM['side']; s_, c_ = np.sin(Q['yaw']), np.cos(Q['yaw'])
def sdt(mask): return (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)).astype(F32)
def ext(row):
    xs = np.nonzero(row)[0]; return (xs.min(), xs.max() + 1) if len(xs) else None
def rows_fit(mq, ms, P=2.3, bcap=None):
    """per height: z range (side), x half width (3/4), and the 3/4 centre column that puts the part on x = 0"""
    Y, Z0, Z1, B, CX, Wt = [], [], [], [], [], []
    for v in range(SH[0]):
        y = (SC['cv'] - v) / V.S; es = ext(ms[v]); eq = ext(mq[int(round(Q['cv'] - y * V.S))])
        if not es or not eq: continue
        z0, z1 = (SC['cx'] - es[1]) / V.S, (SC['cx'] - es[0]) / V.S; A = (z1 - z0) / 2; zc = (z0 + z1) / 2
        w = (eq[1] - eq[0]) / 2 / V.S; b = np.sqrt(max(w * w - (A * s_) ** 2, (.3 * w) ** 2)) / c_
        if bcap: b = min(b, bcap(y))
        Y.append(y); Z0.append(z0); Z1.append(z1); B.append(b); CX.append((eq[0] + eq[1]) / 2 + zc * s_ * V.S); Wt.append(w)
    o = np.argsort(Y); Y, Z0, Z1, B, CX, Wt = [np.array(a)[o] for a in (Y, Z0, Z1, B, CX, Wt)]
    Z0, Z1 = [ndi.gaussian_filter1d(a, 3, mode="nearest") for a in (Z0, Z1)]; B = ndi.gaussian_filter1d(B, 7, mode="nearest")
    return dict(Y=Y, Z0=Z0, Z1=Z1, B=B, P=P, cx=float(np.average(CX, weights=Wt)))
def ell_field(p, R):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; Y = R['Y']
    a, b, rb = np.interp(y, Y, R['Z0']), np.interp(y, Y, R['Z1']), np.interp(y, Y, R['B'])
    cz = (a + b) / 2; rz = np.maximum((b - a) / 2, 1e-3); rx = np.maximum(rb, 1e-3)
    rx = rx * (1 - R.get('egg', 0) * np.clip((z - cz) / rz, -1, 1))          # egg plan: narrower towards the front (+z)
    e = (np.abs(x / rx) ** R['P'] + np.abs((z - cz) / rz) ** R['P']) ** (1 / R['P'])
    return np.minimum(np.minimum((1 - e) * np.minimum(rx, rz), y - Y.min()), Y.max() - y)
def carve(p, f, part, SDq, SDs):
    for vw in G.views(part):
        u, v, _ = G.project(p, vw); f = np.minimum(f, G.sample(SDq if vw['src'] == 'q' else SDs, u, v) / V.S + .004)
    return f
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
def sil(v, vw):
    u, vv, d = G.project(v, vw); s = G.zbuf(u, vv, d, SH, 2) > -1e8; return ndi.binary_fill_holes(ndi.binary_closing(s, iterations=2))
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
if __name__ == '__main__':
    t = time.time(); fits = {}; out = {}
    hb = float(os.environ.get('RB_H', .02))
    for part, mq, ms, P, cap, lo, hi, h in (
            ('body', M['body_q'], M['body_s'], 2.15, lambda y: 2.15 if y < 1.62 else 9, (-3.75, .3, -4.3), (3.75, 4.7, 3.6), hb),
            ('head', M['head_q'], M['head_s'], float(os.environ.get('RB_HP', 2.2)), None, (-1.6, 1.0, 1.6), (1.6, 3.6, 5.0), hb * .6)):
        R = rows_fit(mq, ms, P, cap); R['egg'] = float(os.environ.get('RB_EGG', .3)) if part == 'head' else 0.; fits['cx_' + part] = R['cx']; G.FITS['cx_' + part] = R['cx']
        print(part, 'cx %.1f' % R['cx'], 'y %.2f..%.2f' % (R['Y'].min(), R['Y'].max()), 'max half-width %.2f' % R['B'].max(), flush=True)
        SDq, SDs = sdt(mq), sdt(ms)
        v, f = mesh_field(lambda p: carve(p, ell_field(p, R), part, SDq, SDs), lo, hi, h, 1.0)
        vws = G.views(part); ious = {'q': iou(sil(v[::2], vws[0]), mq), 'side': iou(sil(v[::2], vws[2]), ms)}
        print(part, 'tris', len(f), 'bbox', v.min(0).round(2), v.max(0).round(2), 'hull IoU', ious, round(time.time() - t, 1), flush=True)
        out[part + '_v'] = v; out[part + '_f'] = f; fits['iou_' + part] = ious
    np.savez(V.ME + 'out/hull.npz', **out); json.dump(fits, open(V.ME + 'out/fits.json', 'w'), indent=1)
