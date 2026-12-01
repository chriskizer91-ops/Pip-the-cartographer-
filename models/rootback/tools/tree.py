# The oak. Both views carry the SAME tree drawing (907 px apart), so the tree is built in the vertical plane that both cameras see
# alike (the bisector of the two view directions) and given depth so both silhouettes stay exact:
#  * a union of spheres on the drawing's medial axis (a sphere looks like the same disc from every side: round branches);
#  * the leaf masses are thickened further, as far as the outline allows (a point t units off the plane shifts 0.55*t*S px on screen).
# The four acorns are cut out of the drawing and made separate faceted parts (acorn.py places them at the same spots).
# Output: out/tree.npz (v, f, plane coords), out/tree.json (plane frame)
import numpy as np, json, sys, os, time, cv2
from scipy import ndimage as ndi
from skimage.morphology import medial_axis
sys.path.insert(0, os.path.dirname(__file__))
import views as V, hull as Hl
F32 = np.float32
Q = V.CAM['q']; SC = V.CAM['side']; s_, c_ = np.sin(Q['yaw']), np.cos(Q['yaw'])
# plane: points whose 3/4 column = side column - TREE_SHIFT. x = X0 + KX*z
KX = -(1 - s_) / c_; X0 = ((SC['cx'] - V.TREE_SHIFT) - Q['cx']) / V.S / c_
D = np.array([KX, 0, 1], F32); D /= np.linalg.norm(D); N = np.array([D[2], 0, -D[0]], F32)   # in-plane horizontal; normal (towards both cameras)
if (N @ np.array([1, 0, 0], F32)) < 0: N = -N
DZ = float(D[2]); SH_N = float(abs(-N[2]))                     # screen px per unit along the plane / along the normal (side camera, /S)
ACORNS = [(1255, 249, 9, 11), (1280, 258, 12, 12), (1515, 298, 12, 12), (1543, 300, 12, 12)]   # side drawing: nut centre u, v, half w, half h
def plane_to_world(sc, y, t):
    z = sc * D[2] + t * N[2]; x = X0 + KX * (sc * D[2]) + (sc * D[0] - KX * sc * D[2]) + t * N[0]
    return np.stack([x, y, z], -1).astype(F32)
def world_of(u, v):
    """side-drawing pixel -> plane coords (sc, y) at t = 0"""
    return (SC['cx'] - u) / (V.S * DZ), (SC['cv'] - v) / V.S
if __name__ == '__main__':
    t0 = time.time(); M = np.load(V.ME + 'out/masks.npz'); T = M['tree_s'].copy(); rgb, fg, bg = V.sheet()
    acorn = np.zeros_like(T)
    for u, v, hw, hh in ACORNS: cv2.ellipse(acorn.view(np.uint8), (u, v - 3), (hw + 3, hh + 9), 0, 0, 360, 1, -1)
    T &= ~acorn; T = ndi.binary_opening(T, iterations=1)
    lab, n = ndi.label(T); sz = ndi.sum(T, lab, range(1, n + 1)); T = np.isin(lab, 1 + np.argmax(sz))
    skel, dist = medial_axis(T, return_distance=True); vs, us = np.nonzero(skel); R = dist[vs, us] + .7
    print('medial axis points', len(us), 'max radius px %.0f' % R.max(), flush=True)
    h = float(os.environ.get('RB_TH', .02))
    us0, us1 = np.nonzero(T.any(0))[0][[0, -1]]; vs0, vs1 = np.nonzero(T.any(1))[0][[0, -1]]
    sc_lo, _ = world_of(us1 + 2, 0); sc_hi, _ = world_of(us0 - 2, 0); _, y_lo = world_of(0, vs1 + 2); _, y_hi = world_of(0, vs0 - 2)
    SCg = np.arange(sc_lo, sc_hi, h, dtype=F32); Yg = np.arange(y_lo - .25, y_hi + .02, h, dtype=F32)
    Hs = np.zeros((len(SCg), len(Yg)), F32)
    sc_i, y_i = world_of(us.astype(F32), vs.astype(F32)); r_i = R / V.S
    for a, b, r in zip(sc_i, y_i, r_i):
        i0, i1 = np.searchsorted(SCg, [a - r, a + r]); j0, j1 = np.searchsorted(Yg, [b - r, b + r])
        if i1 <= i0 or j1 <= j0: continue
        q = r * r - (SCg[i0:i1, None] - a) ** 2 - (Yg[None, j0:j1] - b) ** 2
        np.maximum(Hs[i0:i1, j0:j1], np.sqrt(np.maximum(q, 0)), out=Hs[i0:i1, j0:j1])
    # leaf masses: as thick as the outline allows (screen distance to the outline / (0.55 S)), eased in so the rim stays round
    H_, S_, Vv = V.hsv(rgb); leaf = T & (rgb[..., 1].astype(int) > rgb[..., 0].astype(int) - 10) & (H_ > 50)
    leaf = ndi.binary_closing(leaf, iterations=4) & T; Dpx = ndi.distance_transform_edt(T)
    UU, VVg = np.meshgrid(SC['cx'] - SCg * V.S * DZ, SC['cv'] - Yg * V.S, indexing='ij')
    Dg = Hl.G.sample(Dpx, UU, VVg); Lg = Hl.G.sample(ndi.gaussian_filter(leaf.astype(F32), 6), UU, VVg)
    Ht = .85 * Dg / (SH_N * V.S) * np.clip(Lg * 1.6 - .3, 0, 1)
    Ht = np.minimum(Ht, np.sqrt(np.maximum(Ht, 0) * 2.2))          # rounded top (no tent ridge)
    Hm = np.maximum(Hs, Ht); Hm = ndi.gaussian_filter(Hm, 1.2)
    # trunk foot: carry the bottom row's thickness down 0.25 units into the shell
    jb = np.searchsorted(Yg, y_lo + .02); Hm[:, :jb] = np.maximum(Hm[:, :jb], Hm[:, jb:jb + 1] * .95)
    tmax = float(Hm.max()) + .05; Tg = np.arange(-tmax, tmax + h, h, dtype=F32)
    print('plane grid', Hm.shape, 'thickness max %.2f' % (2 * Hm.max()), round(time.time() - t0, 1), flush=True)
    f = Hm[:, :, None] - np.abs(Tg)[None, None, :]; f = ndi.gaussian_filter(f, .8)
    f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1
    vv, fc, _, _ = Hl.marching_cubes(f, 0, spacing=(h, h, h)); del f
    vv = vv + np.array([SCg[0], Yg[0], Tg[0]], F32); fc = fc[:, ::-1].astype(np.int32)
    P = plane_to_world(vv[:, 0], vv[:, 1], vv[:, 2])
    vol = np.einsum('ij,ij->i', P[fc[:, 0]], np.cross(P[fc[:, 1]], P[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    np.savez(V.ME + 'out/tree.npz', tree_v=P, tree_f=fc, tree_pl=vv.astype(F32))
    json.dump(dict(X0=float(X0), KX=float(KX), D=D.tolist(), N=N.tolist(), DZ=DZ, base=plane_to_world(*world_of(1330, 400), 0).tolist()), open(V.ME + 'out/tree.json', 'w'), indent=1)
    print('tree tris', len(fc), 'bbox', P.min(0).round(2), P.max(0).round(2), round(time.time() - t0, 1))
