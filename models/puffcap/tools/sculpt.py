# Dense puffcap: a rounded visual hull per part (cap, body, two arms, two feet), carved row by row from the front and side views of sheet a.
import numpy as np, cv2, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import pv as V
t0 = time.time()
rgb, fg, bg = V.sheet('a'); sh = fg.shape
vv = np.arange(sh[0])[:, None]; uu = np.arange(sh[1])[None, :]
F = fg & (uu < 480); Sd = fg & (uu > 900) & (uu < 1300)
cap_f = F & V.above(sh, V.C_F); cap_s = Sd & V.above(sh, V.C_S)
armR_f = V.poly(sh, V.ARM_F) & F; armL_f = V.poly(sh, V.mirror_x(V.ARM_F)) & ndi.binary_dilation(F, iterations=2)
arm_s = V.poly(sh, V.ARM_S)
# the arms only cut the body where they stand clear of its outline (x < 162 / x > 349); inside it the body keeps its round side
body_f = F & ~V.above(sh, V.C_F) & ~(V.poly(sh, V.ARM_F) & (uu < 162)) & ~(V.poly(sh, V.mirror_x(V.ARM_F)) & (uu > 2 * V.FCX - 162)) & (vv < 584)
body_f = ndi.binary_opening(body_f, iterations=2)
body_s = Sd & V.poly(sh, V.BODY_S) & (vv < 584) & ~V.poly(sh, [(900, 340), (1001, 396), (997, 440), (985, 470), (900, 470)])   # gill scraps left of the face
# the body hides under the gills: let its front outline continue up to a dome inside the cap (the head top arc is C_F itself)
footR_f = F & (vv > 562) & (uu >= 166) & (uu <= 252); footL_f = F & (vv > 562) & (uu >= 259) & (uu <= 345)
foot_s = Sd & (vv > 562) & (uu >= 1028) & (uu <= 1128)
H = 1.0
def runs(row):
    d = np.diff(np.r_[0, row.astype(np.int8), 0]); a = np.nonzero(d == 1)[0]; b = np.nonzero(d == -1)[0]; return [(s, e) for s, e in zip(a, b) if e - s >= 2]
def carve(mf, ms, box, p=2.0, n=0, merge=True):
    """box = (u0,u1, v0,v1, z0,z1) in front-u, v and side-u pixels. returns occupancy [v, u, zs]; n>0 = n-gon cross-section"""
    u0, u1, v0, v1, z0, z1 = box
    ug = u0 + (np.arange(int((u1 - u0) / H)) + .5) * H; vg = v0 + (np.arange(int((v1 - v0) / H)) + .5) * H; zg = z0 + (np.arange(int((z1 - z0) / H)) + .5) * H
    occ = np.zeros((len(vg), len(ug), len(zg)), np.float32)
    for i, v in enumerate(vg):
        xr = runs(mf[int(v)]); zr = runs(ms[int(v)])
        if not xr or not zr: continue
        if merge: a, b = xr[0][0], xr[-1][1]; c, d = zr[0][0], zr[-1][1]
        else: a, b = max(xr, key=lambda r: r[1] - r[0]); c, d = max(zr, key=lambda r: r[1] - r[0])
        cx = (a + b) / 2; rx = (b - a) / 2; cz = (c + d) / 2; rz = (d - c) / 2
        A = np.abs((ug[:, None] - cx) / rx); Bz = np.abs((zg[None, :] - cz) / rz)
        if n:
            th = np.arctan2(Bz * rz, A * rx); en = (A ** p + Bz ** p) ** (1 / p)
            en = en * np.cos(np.pi / n) / np.cos((th % (2 * np.pi / n)) - np.pi / n)
        else: en = (A ** p + Bz ** p) ** (1 / p)
        occ[i] = np.clip((1 - en) * min(rx, rz) / H + .5, 0, 1)
    return occ, (ug, vg, zg)
def mesh(occ, grids, sigma=1.0, taubin=6):
    ug, vg, zg = grids
    occ = ndi.gaussian_filter(occ, sigma); occ = np.pad(occ, 2)
    vts, fcs, _, _ = marching_cubes(occ, .5); vts -= 2
    u = ug[0] + vts[:, 1] * H; v = vg[0] + vts[:, 0] * H; z = zg[0] + vts[:, 2] * H
    P = np.stack([(u - V.FCX) / V.S, (V.GY - v) / V.S, (V.SCZ - z) / V.S], 1).astype(np.float32)
    m = trimesh.Trimesh(P, fcs, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fcs))); cc = max(cc, key=len); fcs = fcs[cc]
    used = np.unique(fcs); remap = -np.ones(len(P), np.int64); remap[used] = np.arange(len(used)); P = P[used]; fcs = remap[fcs]
    m = trimesh.Trimesh(P, fcs, process=False)
    if m.volume < 0: fcs = fcs[:, ::-1].copy(); m = trimesh.Trimesh(P, fcs, process=False)
    if taubin: trimesh.smoothing.filter_taubin(m, lamb=.5, nu=-.53, iterations=taubin)
    return np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.int32)
PARTS = {
    'cap':   (cap_f, cap_s, (40, 472, 174, 492, 905, 1300), 2.0),
    'body':  (body_f, body_s, (150, 362, 385, 590, 975, 1180), 2.0),
    'armR':  (armR_f, arm_s, (84, 190, 450, 560, 1044, 1130), 2.0),
    'armL':  (armL_f, arm_s, (321, 427, 450, 560, 1044, 1130), 2.0),
    'footR': (footR_f, foot_s, (160, 258, 556, 626, 1022, 1134), 2.0),
    'footL': (footL_f, foot_s, (253, 351, 556, 626, 1022, 1134), 2.0),
}
if __name__ == '__main__':
    out = {}; tot = 0
    for name, (mf, ms, box, p) in PARTS.items():
        occ, gr = carve(mf, ms, box, p, n=8 if name.startswith('foot') else 0, merge=name == 'cap')
        v, f = mesh(occ, gr, sigma=(2.2, 1.0, 1.0) if name in ('cap', 'body') else 1.0); del occ   # extra smoothing across rows: the carve is row by row
        out[name + '_v'] = v; out[name + '_f'] = f; tot += len(f)
        print(name, 'tris', len(f), 'bbox', v.min(0).round(3), v.max(0).round(3), round(time.time() - t0, 1), flush=True)
    np.savez(V.D + 'out/dense.npz', **out); print('dense tris', tot)
    dbg = rgb.copy()
    for mk, col in [(cap_f, (255, 0, 0)), (cap_s, (255, 0, 0)), (body_f, (0, 255, 0)), (body_s, (0, 255, 0)), (armR_f | armL_f | arm_s, (255, 0, 255)), (footR_f | footL_f | foot_s, (0, 0, 255))]:
        e = mk & ~ndi.binary_erosion(mk, iterations=2); dbg[e] = col
    cv2.imwrite(V.D + 'out/parts.png', cv2.cvtColor(dbg[160:640, 30:1300], cv2.COLOR_RGB2BGR))
