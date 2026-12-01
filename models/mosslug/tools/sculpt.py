# Dense mosslug: one rounded visual hull per part (shell, body, two eyestalks), carved row by row from the front and side views of
# sheet a. Each row's cross-section is a superellipse spanning the front-view and side-view runs; the shell's two flat-ish sides get
# the coil relief seen in the side view (a raised ring with a crease round it and a sunken middle) on both sides.
import numpy as np, cv2, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V
t0 = time.time()
H = float(os.environ.get('MOSS_H', 1.15))   # voxel size in sheet pixels
# coil (side-view pixels): ring = ellipse E2, hole = circle E1
E2 = (1155.0, 398.0, 84.0, 95.0); E1 = (1173.0, 401.0, 27.0)
G_CREASE, G_HOLE, W_OUT = 16.0, 12.0, .16     # crease depth px, extra depth of the sunken middle, crease fall-off outside the ring (in rho)
def relief(v, zs):
    """x-extent change (px, <= 0) of the shell side at side-view pixel (zs, v)"""
    cx, cy, rx, ry = E2; rho = np.sqrt(((zs - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
    hx, hy, hr = E1; rh = np.sqrt((zs - hx) ** 2 + (v - hy) ** 2) / hr
    rho1 = .31
    out = np.where(rho >= 1, -G_CREASE * np.exp(-(rho - 1) / W_OUT), 0.)
    t = np.clip((rho - rho1) / (1 - rho1), 0, 1)
    ring = -G_CREASE * (1 - np.sin(np.pi * t) ** .55)
    out = np.where(rho < 1, ring, out)
    out = np.where(rh < 1, -G_CREASE - G_HOLE * np.sqrt(np.clip(1 - rh ** 2, 0, 1)), out)
    return out
def runs(row):
    d = np.diff(np.r_[0, row.astype(np.int8), 0]); a = np.nonzero(d == 1)[0]; b = np.nonzero(d == -1)[0]; return [(s, e) for s, e in zip(a, b) if e - s >= 2]
def row_spans(mf, ms, vg, smooth):
    """per row: front run (a,b) and side run (c,d), outermost extents; rows without both are skipped. The extents are smoothed along
    the rows (moss fringe and flowers on the outline make them jump from row to row, which would carve ridges)"""
    R = np.full((len(vg), 4), np.nan)
    for i, v in enumerate(vg):
        xr = runs(mf[int(v)]); zr = runs(ms[int(v)])
        if xr and zr: R[i] = (xr[0][0], xr[-1][1], zr[0][0], zr[-1][1])
    ok = ~np.isnan(R[:, 0])
    if smooth and ok.sum() > 3:
        i0, i1 = np.nonzero(ok)[0][[0, -1]]; idx = np.arange(i0, i1 + 1)
        for k in range(4):
            col = np.interp(idx, np.nonzero(ok)[0], R[ok, k])
            col = ndi.median_filter(col, 5, mode='nearest'); col = ndi.gaussian_filter1d(col, smooth / H, mode='nearest')
            R[idx, k] = col
        ok = np.zeros(len(vg), bool); ok[idx] = True
    return R, ok
def carve(mf, ms, box, p=2.0, rel=False, smooth=0):
    """box = (u0,u1, v0,v1, z0,z1) in front-u, v and side-u pixels. returns occupancy [v, u, z]"""
    u0, u1, v0, v1, z0, z1 = box
    ug = u0 + (np.arange(int((u1 - u0) / H)) + .5) * H; vg = v0 + (np.arange(int((v1 - v0) / H)) + .5) * H; zg = z0 + (np.arange(int((z1 - z0) / H)) + .5) * H
    occ = np.zeros((len(vg), len(ug), len(zg)), np.float32)
    Rr, ok = row_spans(mf, ms, vg, smooth)
    for i, v in enumerate(vg):
        if not ok[i]: continue
        a, b, c, d = Rr[i]
        cx = (a + b) / 2; rx = max((b - a) / 2, 1); cz = (c + d) / 2; rz = max((d - c) / 2, 1)
        A = np.abs(ug - cx) / rx; Bz = np.abs(zg - cz) / rz
        Xs = rx * (1 - np.minimum(Bz, 1) ** p) ** (1 / p)
        if rel: Xs = Xs + relief(v, zg) * np.clip(Xs / 25, 0, 1)        # fade the relief out where the side surface turns away
        Zs = rz * (1 - np.minimum(A, 1) ** p) ** (1 / p)
        dx = Xs[None, :] - np.abs(ug - cx)[:, None]; dz = Zs[:, None] - np.abs(zg - cz)[None, :]
        occ[i] = np.clip(np.minimum(dx, dz) / H + .5, 0, 1)
    return occ, (ug, vg, zg)
def mesh(occ, grids, sigma=1.0, taubin=6):
    ug, vg, zg = grids
    occ = ndi.gaussian_filter(occ, sigma); occ = np.pad(occ, 2)
    vts, fcs, _, _ = marching_cubes(occ, .5); vts -= 2; del occ
    u = ug[0] + vts[:, 1] * H; v = vg[0] + vts[:, 0] * H; z = zg[0] + vts[:, 2] * H
    P = np.stack([(u - V.FCX) / V.S, (V.GY - v) / V.S, (V.SCZ - z) / V.S], 1).astype(np.float32)
    m = trimesh.Trimesh(P, fcs, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fcs))); cc = max(cc, key=len); fcs = fcs[cc]
    used = np.unique(fcs); remap = -np.ones(len(P), np.int64); remap[used] = np.arange(len(used)); P = P[used]; fcs = remap[fcs]
    m = trimesh.Trimesh(P, fcs, process=False)
    if m.volume < 0: fcs = fcs[:, ::-1].copy(); m = trimesh.Trimesh(P, fcs, process=False)
    if taubin: trimesh.smoothing.filter_taubin(m, lamb=.5, nu=-.53, iterations=taubin)
    return np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.int32)
if __name__ == '__main__':
    M = V.masks()
    PARTS = {
        'shell': (M['shell_f'], M['shell_s'], (28, 400, 144, 520, 955, 1318), 2.2, True, 1.4, 6.0),
        'body':  (M['body_f'], M['body_s'], (30, 396, 316, 571, 852, 1304), 2.4, False, 1.2, 3.0),
        'eyeR':  (M['eyeR_f'], M['eye_s'], (118, 212, 208, 350, 870, 964), 2.0, False, 1.0, 1.0),
        'eyeL':  (M['eyeL_f'], M['eye_s'], (213, 307, 208, 350, 870, 964), 2.0, False, 1.0, 1.0),
    }
    out = {}; tot = 0
    for name, (mf, ms, box, p, rel, sig, smo) in PARTS.items():
        occ, gr = carve(mf, ms, box, p, rel, smo)
        v, f = mesh(occ, gr, sigma=sig); del occ
        out[name + '_v'] = v; out[name + '_f'] = f; tot += len(f)
        print(name, 'tris', len(f), 'bbox', v.min(0).round(3), v.max(0).round(3), round(time.time() - t0, 1), flush=True)
    np.savez(V.D + 'out/dense.npz', **out); print('dense tris', tot)
