# Dense head: a rounded visual hull carved from the head turnaround (front, side, top), in parts (core, ears, forelock).
import numpy as np, cv2, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
sys.path.insert(0, os.path.dirname(__file__))
import views as V
rgb, fg, bg = V.sheet('head')
sc = V.teal(rgb)
head = fg & ~ndi.binary_dilation(sc, iterations=2)
P = lambda pts: V.poly(fg.shape, pts)
# --- part masks (pixels of the head sheet) ---
uu = np.arange(fg.shape[1])[None, :].astype(np.float32); vv = np.arange(fg.shape[0])[:, None].astype(np.float32)
F_REG = (uu < 445)
earL_f = P([(87, 84), (20, 232), (48, 352), (112, 332), (204, 226), (192, 204)]) & head
earR_f = P([(375, 84), (442, 232), (414, 352), (350, 332), (258, 226), (270, 204)]) & head
fore_f = P([(197, 140), (240, 150), (290, 186), (304, 226), (264, 270), (238, 288), (203, 285), (197, 254), (136, 232), (175, 205), (205, 185)]) & head
roof = 204 + .73 * np.abs(uu - 231)
core_f = (head & F_REG & (vv > roof)) | P([(136, 470), (326, 470), (300, 487), (231, 492), (162, 487)])
core_f = ndi.binary_fill_holes(core_f)
S_REG = (uu > 880) & (uu < 1280)
ear_s = P([(1110, 62), (1066, 240), (1088, 332), (1160, 348), (1217, 332), (1202, 225)]) & head
fore_s = P([(1010, 141), (1078, 150), (1082, 228), (1042, 264), (1002, 292), (926, 286), (934, 229), (975, 213), (1000, 188), (1030, 178)]) & head
core_s = (head & S_REG & P([(890, 385), (958, 316), (1076, 210), (1192, 220), (1224, 330), (1266, 385), (1250, 442), (1190, 490), (980, 490), (900, 412)])) | P([(990, 468), (1180, 468), (1160, 486), (1085, 490), (1010, 486)])
core_s = ndi.binary_fill_holes(core_s)
x0, tv0, x1, tv1 = V.H_TOP
top = fg[tv0:tv1, x0:x1]; top = ndi.binary_dilation(top, iterations=4)

H = 1.5  # px per voxel -> 1.5/309 = .00485 units
U0, U1 = 15, 447; V0, V1 = 80, 496; Z0, Z1 = 895, 1262   # front u range, v range, side u range
nu = int((U1 - U0) / H); nv = int((V1 - V0) / H); nz = int((Z1 - Z0) / H)
ug = U0 + (np.arange(nu) + .5) * H; vg = V0 + (np.arange(nv) + .5) * H; zg = Z0 + (np.arange(nz) + .5) * H
C8, S8 = np.cos(np.pi / 8), np.sin(np.pi / 8)
def runs(row):
    d = np.diff(np.r_[0, row.astype(np.int8), 0]); a = np.nonzero(d == 1)[0]; b = np.nonzero(d == -1)[0]; return [(s, e) for s, e in zip(a, b) if e - s >= 2]
def carve(mf, ms, p=2.0, merge=True, zscale=1.0, zanchor=.5, front_only=False):
    occ = np.zeros((nv, nu, nz), np.float32)
    for i, v in enumerate(vg):
        rf = mf[int(v)]; rs = ms[int(v)]
        xr = runs(rf); zr = runs(rs)
        if not xr or not zr: continue
        if merge: xr = [(xr[0][0], xr[-1][1])]; zr = [(zr[0][0], zr[-1][1])]
        for a, b in xr:
            for c, d in zr:
                cz = (c + d) / 2; rz = (d - c) / 2
                if zscale != 1: c2 = c + (d - c) * zanchor * (1 - zscale); rz *= zscale; cz = c2 + rz
                cx = (a + b) / 2; rx = (b - a) / 2
                a_ = np.abs((ug[:, None] - cx) / rx); b_ = np.abs((zg[None, :] - cz) / rz)
                if p == 8:
                    en = np.maximum(a_ * C8 + b_ * S8, a_ * S8 + b_ * C8) / C8      # octagon, corners on the axes: flat facets, same silhouettes
                    # front half: the face is a wedge (two planes meeting on the nose line, about 28 degrees off frontal as the top view shows), then the cheek planes
                    bs = (cz - zg[None, :]) / rz
                    en = np.where(bs >= 0, np.maximum(.633 * a_ + b_, a_ + .645 * b_), en)
                elif p == 1: en = a_ + b_                                                     # diamond: four-sided pyramids (ears), flat shards (forelock)
                else: en = (a_ ** p + b_ ** p) ** (1 / p)
                o = np.clip((1 - en) * min(rx, rz) / H + .5, 0, 1)
                if front_only: o = o * np.clip((cz + .12 * rz - zg[None, :]) / H + .5, 0, 1)
                occ[i] = np.maximum(occ[i], o)
    return occ
t = time.time()
# cheek fluff: the thin spikes of the front outline become flat pointed fins at the sides instead of ridges round the whole head
# the core's side outline without the spikes: a line through the notches between them (head-sheet pixels), mirrored
Lv = np.interp(vv[:, 0], [300, 340, 372, 421, 448, 476, 495], [36, 50, 50, 60, 86, 118, 150])[:, None]
core_open = core_f & (uu >= Lv) & (uu <= 462 - Lv)
fluff_f = ndi.binary_dilation(core_f & ~core_open, structure=np.ones((3, 1), bool)) & (vv > 330)
core_f0 = core_f; core_f = core_open
def fins(mf, zc=1095., rzf=42.):
    occ = np.zeros((nv, nu, nz), np.float32)
    for i, v in enumerate(vg):
        for a, b in runs(mf[int(v)]):
            L = b - a + 12.; base = b + 8 if (a + b) / 2 < 231 else a - 8; rz = rzf * min(1, L / 30.)
            e = np.abs(ug[:, None] - base) / L + np.abs(zg[None, :] - zc) / rz
            occ[i] = np.maximum(occ[i], np.clip((1 - e) * min(L, rz) / H * .7 + .5, 0, 1))
    return ndi.gaussian_filter(occ, (2.0, 0, 0))
fluff = fins(fluff_f)
core = carve(core_f, core_s, 8)
# clip the core with the top view's outline (kite plan): map hull x-extent and z-extent onto the top view's bbox
xs = np.nonzero(core_f0.any(0))[0]; zs = np.nonzero(core_s.any(0))[0]
cu0, cu1 = min(xs.min(), 20), max(xs.max(), 442); cz0, cz1 = zs.min(), zs.max()   # side u: nose (min) .. back (max)
tu = ((ug - cu0) / (cu1 - cu0) * top.shape[1]).astype(int).clip(0, top.shape[1] - 1)
tv = ((cz1 - zg) / (cz1 - cz0) * top.shape[0]).astype(int).clip(0, top.shape[0] - 1)    # back -> row 0, nose -> last row
clip = top[np.ix_(tv, tu)].T   # [nu, nz]
clip = ndi.gaussian_filter(clip.astype(np.float32), 2)
core *= clip[None]
ears = []
for ef in (earL_f, earR_f):
    e = carve(ef, ear_s, 1, zscale=.8, zanchor=1.0)
    inner = ndi.binary_erosion(ef, iterations=15) & (vv > 118) & (vv < roof + 8)
    cup = carve(inner, ear_s, 1, zscale=.8, zanchor=1.0, front_only=True)
    ears.append(np.minimum(e, 1 - cup))
earL, earR = ears
fore = carve(fore_f, fore_s, 8)
lab = np.argmax(np.stack([core, earL, earR, fore, fluff * (fluff > core)]), 0).astype(np.uint8)
core = np.maximum(core, fluff)
occ = np.maximum(np.maximum(core, fore), np.maximum(earL, earR))
occ = ndi.gaussian_filter(occ, 1.2)
occ = np.pad(occ, 2)
print('carved', occ.shape, time.time() - t)
vts, fcs, _, _ = marching_cubes(occ, .5)
vts -= 2
# voxel index (iv, iu, iz) -> head-local units
u = U0 + (vts[:, 1] + .5) * H; v = V0 + (vts[:, 0] + .5) * H; z = Z0 + (vts[:, 2] + .5) * H
Pm = np.stack([(u - V.H_FRONT_CX) / V.SH, (V.H_V0 - v) / V.SH, (V.H_SIDE_CZ - z) / V.SH], 1).astype(np.float32)
fcs = fcs[:, ::-1].copy()  # keep outward orientation after the axis flips (checked below)
import trimesh
m = trimesh.Trimesh(Pm, fcs, process=False)
if m.volume < 0: fcs = fcs[:, ::-1].copy(); m = trimesh.Trimesh(Pm, fcs, process=False)
comps = m.split(only_watertight=False); print('components', [len(c.faces) for c in comps][:6])
big = max(comps, key=lambda c: len(c.faces))
keep = np.zeros(len(Pm), bool)
# keep only the main component
cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fcs))); cc = max(cc, key=len)
fcs = fcs[cc]; used = np.unique(fcs); remap = -np.ones(len(Pm), np.int64); remap[used] = np.arange(len(used)); Pm = Pm[used]; vts = vts[used]; fcs = remap[fcs]
m = trimesh.Trimesh(Pm, fcs, process=False); trimesh.smoothing.filter_taubin(m, lamb=.5, nu=-.53, iterations=6); Pm = np.asarray(m.vertices, np.float32)
vi = np.clip(np.round(vts).astype(int), 0, np.array(lab.shape) - 1); vlab = lab[vi[:, 0], vi[:, 1], vi[:, 2]]
print('head dense verts', len(Pm), 'tris', len(fcs), 'bbox', Pm.min(0).round(3), Pm.max(0).round(3), 'vol', round(m.volume, 3), time.time() - t)
np.savez(V.W + 'out2/head_dense.npz', v=Pm, f=fcs.astype(np.int32), lab=vlab)
# debug: part masks
dbg = rgb.copy()
for mk, col in [(core_f, (0, 255, 0)), (fluff_f, (255, 255, 0)), (earL_f | earR_f, (255, 0, 255)), (fore_f, (0, 0, 255)), (core_s, (0, 255, 0)), (ear_s, (255, 0, 255)), (fore_s, (0, 0, 255))]:
    edge = mk & ~ndi.binary_erosion(mk, iterations=2); dbg[edge] = col
cv2.imwrite(V.W + 'out2/head_parts.png', cv2.cvtColor(dbg[40:520, 0:1290], cv2.COLOR_RGB2BGR))
