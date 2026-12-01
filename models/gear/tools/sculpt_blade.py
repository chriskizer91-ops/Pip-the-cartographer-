# Clover Blade: dense sculpt + exact game meshes, fitted to the front and side drawings of refs/batch1/blade_a_clover_guard.png.
# Units: origin = centre of the grip, blade along +y, flat of the blade facing +z (x = width). 740 px of the sheet = 1 unit, which
# makes the sword exactly as long as the old makeSword() (0.925 before Pip's 1.3 scale).
#  blade  : exact faceted leaf (outline + green bevel band + central ridge), outline / ridge taken row by row from the front / side
#           views; dense copy = the same facets split into ~1.5 px triangles
#  guard  : clover-heart guard, sculpted as a height field over the drawn guard outline (rounded slab as thick as the side view, the
#           curled leaf rolled into a spiral scroll, the heart lobes and the leaf tails pillowed, a pyramid point in the middle),
#           meshed with marching cubes at 0.6 px; the game mesh is that sculpt cut down
#  grip   : octagonal leather grip with raised end bands and criss-cross strap ridges (marching cubes); game mesh = exact octagon
#  ring / gem : pommel ring (lathe) and the emerald (double crown), exact + densified
import numpy as np, cv2, sys, os, json, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import fast_simplification, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P, guardlow as GL
F32 = np.float32; S = V.B_S; FX = V.B_FX; V0 = V.B_V0
def U(x=0., y=None, z=0.):           # sheet px (x relative to the centre line, row v, z px) -> units
    return np.array([x / S, (V0 - y) / S, z / S], F32)
def to_units(p):                     # p[..., (xpx_rel, v, zpx)]
    q = np.asarray(p, F32).copy(); q[..., 0] /= S; q[..., 1] = (V0 - q[..., 1]) / S; q[..., 2] /= S; return q
# ---------------- blade ----------------
OUT_Y = [111, 132, 160, 195, 235, 280, 325, 365, 400, 435, 470, 530]          # outline rows (tip first)
RIDGE = [(200, 23.), (262, 28.5), (330, 32.5), (400, 28.), (455, 22.), (530, 19.)]   # (row, half thickness px) from the side view
BEVEL = 14.0; RING_Z = 7.0
def half_widths():
    rgb, fg, _ = V.blade_sheet(); hw = {}
    for y in range(111, 470):
        c = np.nonzero(fg[y, 22:360])[0]
        if len(c): hw[y] = ((FX - 22 - c.min()) + (22 + c.max() - FX)) / 2      # symmetrised
    return hw
def blade_mesh():
    hw = half_widths(); hw[111] = 0.
    def w(y):
        if y <= 465: return float(np.mean([hw[k] for k in range(max(111, y - 2), min(466, y + 3)) if k in hw]))
        return float(np.interp(y, [465, 470, 500, 530], [hw[465], 79., 66., 55.]))
    O = [(0., 111.)] + [(w(y), float(y)) for y in OUT_Y[1:]]                   # right half outline (x >= 0)
    O = np.array(O, F32)
    # ring = outline moved inwards by the bevel width along the outline normal
    R = []
    for i in range(len(O)):
        if i == 0: R.append((0., 111. + BEVEL * 1.45)); continue
        a = O[i - 1]; b = O[min(i + 1, len(O) - 1)]; t = b - a; t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])   # points to -x side? fix sign
        if n[0] > 0: n = -n
        p = O[i] + n * BEVEL
        if i == len(O) - 1: p = (O[i][0] - BEVEL, O[i][1])
        R.append(p)
    R = np.array(R, F32)
    K = [(0., R[0][1], RING_Z)] + [(0., y, z) for y, z in RIDGE]
    verts = []; idx = {}
    def vid(key, p):
        if key not in idx: idx[key] = len(verts); verts.append(p)
        return idx[key]
    tris = []; glow = []
    for s in (1, -1):
        for h in (1, -1):                       # h = which half (x sign)
            o = lambda i: vid(('o', 0 if i == 0 else h, i), (h * O[i][0], O[i][1], 0.))
            r = lambda i: vid(('r', s, 0 if i == 0 else h, i), (h * R[i][0], R[i][1], s * RING_Z))
            k = lambda j: r(0) if j == 0 else vid(('k', s, j), (0., K[j][1], s * K[j][2]))
            for i in range(len(O) - 1):          # bevel band
                tris += [(o(i), o(i + 1), r(i + 1)), (o(i), r(i + 1), r(i))]; glow += [1, 1]
            i = j = 0; nR = len(R) - 1; nK = len(K) - 1
            while i < nR or j < nK:               # zipper ring <-> ridge
                if j == nK or (i < nR and R[i + 1][1] <= K[j + 1][1]): tris.append((r(i), r(i + 1), k(j))); i += 1
                else: tris.append((r(i), k(j + 1), k(j))); j += 1
                glow.append(0)
    v = to_units(np.array(verts, F32)); f = np.array(tris, np.int32); glow = np.array(glow, np.int8)
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); keep = a > 1e-10; f = f[keep]; glow = glow[keep]
    # outward = away from the blade's centre line
    cen = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); ax = cen.copy(); ax[:, 0] = 0; ax[:, 2] = 0
    bad = (n * (cen - ax)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    return v, f, glow
# ---------------- guard (height field over the drawn outline, marching cubes) ----------------
H_ = .6                                       # voxel size in px
GX0, GX1, GY0, GY1, GZ = -175.2, 175.2, 455., 600., 46.2
CURL = dict(c=(-92.5, 535.5), rx=44., ry=47.5)    # left curl (x relative to the centre line); the right one is its mirror
HEART = [(0, 580), (-12, 562), (-22, 540), (-27, 515), (-32, 490), (-43, 474), (-57, 466), (-71, 467), (-83, 475), (-89, 490), (-88, 505),
         (-81, 518), (-66, 531), (-46, 544), (-26, 559), (-11, 572)]
SWEEP = [(-94, 562), (-70, 556), (-45, 552), (-22, 560), (0, 582), (0, 592), (-20, 588), (-50, 583), (-80, 587), (-96, 584)]
FLEUR = dict(top=507., mid=540., bot=578., hw=19.5, h=34.)
def prof(t): t = np.clip(t, 0, 1); return np.sqrt(1 - (1 - t) ** 2)
def guard_mask(xs, ys):
    rgb, fg, _ = V.blade_sheet(); h = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV_FULL).astype(F32); Hh = h[..., 0] * 360 / 256; Ss = h[..., 1] / 255; Vv = h[..., 2] / 255
    gold = (Hh > 25) & (Hh < 62) & (Ss > .42) & (Vv > .45)
    m = np.zeros_like(fg); m[455:600, 22:360] = True; g = gold & fg & m
    g = ndi.binary_closing(g, iterations=2); g = ndi.binary_fill_holes(g)
    lab, n = ndi.label(g); sz = ndi.sum(g, lab, range(1, n + 1)); g = lab == 1 + int(np.argmax(sz))
    # behind the blade the guard is hidden: fill the notch between the two top lobes
    notch = np.zeros_like(g); notch[480:585, int(FX - 40):int(FX + 41)] = True; g |= notch & ndi.binary_closing(g, iterations=25)
    # symmetrise about the centre line (union of the drawing and its mirror, at sub-pixel resolution)
    u = FX + xs; gi = ndi.map_coordinates(g.astype(F32), [ys, u], order=1) > .5; gm = ndi.map_coordinates(g.astype(F32), [ys, FX - xs], order=1) > .5
    return gi | gm
def poly_sdf(shape_xy, pts, X, Y):
    """signed distance (px, + inside) to a traced polygon, on the grid X, Y"""
    sc = 4.; x0 = X.min(); y0 = Y.min(); Hh, Ww = X.shape
    m = np.zeros((Hh, Ww), np.uint8); q = np.array([((px - x0) / H_, (py - y0) / H_) for px, py in pts], np.float32)
    cv2.fillPoly(m, [np.round(q * sc).astype(np.int32)], 1, shift=2)
    m = m.astype(bool); return (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) * H_
def guard_height():
    xs = np.arange(GX0, GX1 + 1e-6, H_, dtype=F32); ys = np.arange(GY0, GY1 + 1e-6, H_, dtype=F32); X, Y = np.meshgrid(xs, ys)
    M = guard_mask(X, Y)
    din = ndi.distance_transform_edt(M) * H_; dout = ndi.distance_transform_edt(~M) * H_
    Hb = 27. * prof(din / 13.)
    comps = [Hb]
    DH = poly_sdf(None, HEART, X, Y); DS = poly_sdf(None, SWEEP, X, Y)
    for sx in (1, -1):
        Xs = X * sx       # evaluate the left-side shapes on the mirrored grid
        # curled leaf: a rolled scroll. Outer tube, a spiral groove, the inner tube a little lower
        cx, cy = CURL['c']; ex = (Xs - cx) / CURL['rx']; ey = (Y - cy) / CURL['ry']; t = np.sqrt(ex ** 2 + ey ** 2)
        phi = (np.arctan2(ey, ex) + np.pi * .35) % (2 * np.pi) / (2 * np.pi)
        rg = .36 + .2 * phi                                          # the spiral line (radius grows once round)
        Hc = 40. * prof((1 - t) * CURL['rx'] / 15.)
        Hc = Hc - 11. * np.exp(-((t - rg) / .055) ** 2) * (t < 1)
        Hc = np.where(t < rg - .03, np.minimum(Hc, 36. * prof((rg - t) * CURL['rx'] / 9.) + 2.), Hc)
        comps.append(np.where(t < 1, Hc, -1e3))
        dh = DH if sx == 1 else DH[:, ::-1]; ds = DS if sx == 1 else DS[:, ::-1]
        comps.append(np.where(dh > 0, 39. * prof(dh / 12.), -1e3)); comps.append(np.where(ds > 0, 31. * prof(ds / 8.), -1e3))
    # middle point: a four-sided pyramid
    ady = np.where(Y < FLEUR['mid'], (FLEUR['mid'] - Y) / (FLEUR['mid'] - FLEUR['top']), (Y - FLEUR['mid']) / (FLEUR['bot'] - FLEUR['mid']))
    Hf = FLEUR['h'] * (1 - np.abs(X) / FLEUR['hw'] - ady); comps.append(np.where(Hf > 0, Hf + 4., -1e3))
    Hh = np.max(np.stack(comps), 0)
    Hh = np.where(M, np.maximum(Hh, .3), -dout)
    return xs, ys, Hh
def guard_low():
    xs, ys, Hh = guard_height()
    v, f = GL.mesh(xs, ys, Hh, H_, eps=float(os.environ.get('GUARD_EPS', 3.6)), n_int=int(os.environ.get('GUARD_PTS', 14)))
    return to_units(v), f[:, ::-1].astype(np.int32).copy()        # (rows run down, units run up: flip the winding)
def guard_mesh():
    xs, ys, Hh = guard_height(); zs = np.arange(-GZ, GZ + 1e-6, H_, dtype=F32)
    g = Hh[None, :, :] - np.abs(zs)[:, None, None]                # (z, y, x)
    v, f, _, _ = marching_cubes(g.astype(F32), 0, spacing=(H_, H_, H_)); del g
    p = np.stack([v[:, 2] + GX0, v[:, 1] + GY0, v[:, 0] - GZ], 1)  # (x px rel, v, z px)
    f = f[:, ::-1].copy()
    return to_units(p), f.astype(np.int32)
# ---------------- grip ----------------
GR = dict(top=585., bot=705., rx=37.5, rz=30.5, band=15.)
def grip_dense():
    h = .5; xs = np.arange(-46, 46.01, h, dtype=F32); zs = np.arange(-40, 40.01, h, dtype=F32); ys = np.arange(578, 712.01, h, dtype=F32)
    Z, Y, X = np.meshgrid(zs, ys, xs, indexing='ij')
    e = P.polyn(X / GR['rx'], Z / GR['rz'], 8, np.pi / 8)
    band = ((Y < GR['top'] + GR['band']) | (Y > GR['bot'] - GR['band'])).astype(F32)
    th = np.arctan2(Z / GR['rz'], X / GR['rx']); arc = th * 34.
    s1 = (Y + arc) / 31.; s2 = (Y - arc) / 31.
    strap = np.maximum(np.exp(-((s1 - np.round(s1)) / .06) ** 2), np.exp(-((s2 - np.round(s2)) / .06) ** 2)) * (1 - band)
    r = 1 + (2.6 * band + 1.3 * strap) / GR['rx']
    f = (r - e) * GR['rz']
    f = np.minimum(f, np.minimum(Y - GR['top'] + 4, GR['bot'] + 4 - Y))
    v, fc, _, _ = marching_cubes(f.astype(F32), 0, spacing=(h, h, h)); del f
    p = np.stack([v[:, 2] - 46, v[:, 1] + 578, v[:, 0] - 40], 1); return to_units(p), fc[:, ::-1].astype(np.int32).copy()
def grip_low():
    t = lambda y: (V0 - y) / S
    prof_ = [(t(GR['bot'] + 4), 40. / S), (t(GR['bot'] - GR['band']), 38. / S), (t(GR['top'] + GR['band']), 38. / S), (t(GR['top'] - 4), 40. / S)]
    v, f = P.lathe((0, 0, 0), (0, 1, 0), prof_, n=8, spin=np.pi / 8, sx=1., sy=GR['rz'] / GR['rx'], cap0=False, cap1=False)
    return v, f
# ---------------- pommel ----------------
POM_V = 747.
def ring_low():
    c = U(0, POM_V, 0); k = 1 / S
    prof_ = [(-27 * k, 31 * k), (-30 * k, 46 * k), (-17 * k, 51.5 * k), (17 * k, 51.5 * k), (30 * k, 46 * k), (27 * k, 31 * k)]
    return P.lathe(c, (0, 0, 1), prof_, n=10, spin=np.pi / 10, cap0=False, cap1=False, hint=(0, 1, 0))
def gem_low():
    c = U(0, POM_V, 0); k = 1 / S
    prof_ = [(-43 * k, 15 * k), (0., 31.5 * k), (43 * k, 15 * k)]
    return P.lathe(c, (0, 0, 1), prof_, n=8, spin=np.pi / 8, hint=(0, 1, 0))
def decimate(v, f, target):
    vj = v + np.random.default_rng(5).normal(0, 5e-5, v.shape).astype(F32)
    v2, f2 = fast_simplification.simplify(vj, f, target_count=target, agg=7)
    m = trimesh.Trimesh(v2, f2, process=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    return np.asarray(m.vertices, F32), np.asarray(m.faces, np.int32)
def build():
    t0 = time.time(); out = {}; info = {}
    bv, bf, bglow = blade_mesh()
    dv, df, dn, src = P.densify_bisect(bv, bf, edge=.0022)
    out.update(blade_v=dv, blade_f=df, blade_n=dn, blade_glow=bglow[src].astype(np.int8), blade_lv=bv, blade_lf=bf, blade_lglow=bglow)
    info['blade'] = dict(kind='exact', group='sword', low=len(bf)); print('blade low', len(bf), 'dense', len(df), round(time.time() - t0, 1), flush=True)
    gv, gf = guard_mesh(); m = trimesh.Trimesh(gv, gf, process=False); gn = np.asarray(m.vertex_normals, F32)
    lv, lf = guard_low()
    out.update(guard_v=gv, guard_f=gf, guard_n=gn, guard_lv=lv, guard_lf=lf)
    info['guard'] = dict(kind='field', group='sword', low=len(lf)); print('guard dense', len(gf), 'low', len(lf), round(time.time() - t0, 1), flush=True)
    rv, rf = grip_dense(); m = trimesh.Trimesh(rv, rf, process=False); rn = np.asarray(m.vertex_normals, F32); lv, lf = grip_low()
    out.update(grip_v=rv, grip_f=rf, grip_n=rn, grip_lv=lv, grip_lf=lf)
    info['grip'] = dict(kind='field', group='sword', low=len(lf)); print('grip dense', len(rf), 'low', len(lf), round(time.time() - t0, 1), flush=True)
    for name, fn in (('ring', ring_low), ('gem', gem_low)):
        lv, lf = fn(); dv, df, dn, _ = P.densify_bisect(lv, lf, edge=.0018)
        out.update(**{name + '_v': dv, name + '_f': df, name + '_n': dn, name + '_lv': lv, name + '_lf': lf})
        info[name] = dict(kind='exact', group='sword', low=len(lf)); print(name, 'low', len(lf), 'dense', len(df), flush=True)
    np.savez(V.D + 'out/blade.npz', **out)
    tot = sum(len(out[k + '_f']) for k in info); low = sum(i['low'] for i in info.values())
    json.dump(dict(pieces=info, dense=tot, low=low), open(V.D + 'out/blade.json', 'w'), indent=1)
    print('sword dense triangles', tot, 'game triangles', low, round(time.time() - t0, 1))
if __name__ == '__main__': build()
