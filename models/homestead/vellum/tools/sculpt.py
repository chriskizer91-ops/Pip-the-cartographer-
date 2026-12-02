# Dense Aunt Vellum. Organic parts (head + beak, body + tail feathers, wings, feathered legs + boots) are implicit fields fitted to the
# turnaround's outlines (per-row visual hulls from the front + side views, and faceted feather blades sized from the views), meshed with
# marching cubes. The shawl (+ fringe), glasses, brooch, satchel + strap + stud, scroll + cord and boot studs are exact faceted solids,
# split into small triangles so the art can be painted onto them; the game uses their exact low meshes.
# Output: out/dense.npz (per piece v, f, n, sub), out/low_exact.npz, out/rig.json (pieces -> group, kind; pivots)
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
F32 = np.float32
H = float(os.environ.get('VL_H', .006))
fx, fy, sz, bx = V.fx, V.fy, V.sz, V.bx
M = V.masks()
def extents(mask, conv, smooth=2.0):
    rows = np.nonzero(mask.any(1))[0]; lo = []; hi = []
    for v in rows:
        xs = np.nonzero(mask[v])[0]; a, b = conv(xs.min() - .5), conv(xs.max() + .5); lo.append(min(a, b)); hi.append(max(a, b))
    lo = np.array(lo); hi = np.array(hi)
    if smooth:
        lo = ndi.gaussian_filter1d(ndi.median_filter(lo, 3, mode='nearest'), smooth, mode='nearest')
        hi = ndi.gaussian_filter1d(ndi.median_filter(hi, 3, mode='nearest'), smooth, mode='nearest')
    return rows, lo, hi
def rows2(mf, convf, ms, convs, smooth=2.0):
    r1, x0, x1 = extents(mf, convf, smooth); r2, z0, z1 = extents(ms, convs, smooth)
    common = np.intersect1d(r1, r2); i1 = np.searchsorted(r1, common); i2 = np.searchsorted(r2, common)
    y = fy(common.astype(F32)); o = np.argsort(y)
    return dict(y=y[o], x0=x0[i1][o], x1=x1[i1][o], z0=z0[i2][o], z1=z1[i2][o])
R_HEAD = rows2(M['head_f'], fx, M['head_s'], sz, float(os.environ.get('VL_HS', 5.0)))
R_TORSO = rows2(M['torso_f'], fx, M['torso_s'], sz, 2.5)
HEAD_PE = float(os.environ.get('VL_HPE', 3.2))
PROW = float(os.environ.get('VL_PROW', .9))
def head_core(p):
    """per-row hull (front + side outlines), superellipse behind, a shallow prow in front: the facial disc's two halves angle back
    from the beak so the eyes face a little sideways (the side drawing shows the eye ~0.27 m behind the beak, the front drawing both eyes)"""
    R = R_HEAD; x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a0, a1, c0, c1 = (np.interp(y, R['y'], R[k]) for k in ('x0', 'x1', 'z0', 'z1'))
    cx = (a0 + a1) / 2; rx = np.maximum((a1 - a0) / 2, 1e-3); cz = (c0 + c1) / 2; rz = np.maximum((c1 - c0) / 2, 1e-3)
    A = np.abs(x - cx) / rx; B = np.abs(z - cz) / rz
    e = (A ** HEAD_PE + B ** HEAD_PE) ** (1 / HEAD_PE)
    e = np.where(z > cz, np.maximum(e, PROW * np.sqrt(A * A + .004) + B - .06), e)
    f = (1 - e) * np.minimum(rx, rz)
    return np.minimum(f, np.minimum(y - R['y'][0], R['y'][-1] - y))
# feather tufts sticking out of the sides of the head (front / back views: points at v 108, 160, 222; the drawing's jagged outline)
TUFTS = [(108, .62, -.05, .13), (160, .76, -.10, .16), (222, .77, -.08, .16), (262, .66, -.05, .12)]
def tufts(p):
    f = None
    for v, xo, z, r in TUFTS:
        for sx in (1, -1):
            y = fy(v); a = (sx * (xo - .30), y + .03, z); b = (sx * (xo + .015), y - .02, z)
            g = P.eprism(p, a, b, (r, r * 1.3), (.01, .015), 6, 0, np.pi / 6)
            f = g if f is None else np.maximum(f, g)
    return f
BEAK = ((0, 2.27, .50), (0, 2.18, .665))
def beak(p):
    a = np.array(BEAK[0], F32); b = np.array(BEAK[1], F32)
    return P.eprism(p, a, b, (.075, .06), (.012, .01), 6, 0, np.pi / 6, hint=(0, 1, 0))
def torso(p): return P.rowhull(p, R_TORSO, 'super', 2.3)
# tail feathers: a fan of flat pointed blades hanging out under the back of the shawl (back view v 430..535, side view tips back to u 1260)
TAILF = [(-.40, .70, -.60), (-.20, .64, -.68), (0., .62, -.74), (.20, .64, -.68), (.40, .70, -.60)]
def tailf(p):
    f = None
    for x, y, z in TAILF:
        a = (x * .55, 1.12, -.30); b = (x, y, z)
        g = P.eprism(p, a, b, (.13, .05), (.02, .03), 6, 0, np.pi / 6, hint=(0, 0, 1))
        f = g if f is None else np.maximum(f, g)
    return f
# ---------------- wings: a curved shell of feathers round each side of the body (the front, side and back views all show the wing's
# outer face), hanging from under the shawl and flaring out at the bottom, the lower edge cut into pointed feather tips ----------------
WG = dict(ytop=1.56, ybot=.665, a0=.56, a1=1.07, b0=.42, b1=.52, c=.05, p0=np.radians(32), p0L=np.radians(47), p1=np.radians(142), th=.12, nf=7, tooth=.13, pw=1.25)
def wing_ab(y):
    k = np.clip((WG['ytop'] - y) / (WG['ytop'] - WG['ybot']), 0, 1.2) ** WG['pw']
    return WG['a0'] + (WG['a1'] - WG['a0']) * k, WG['b0'] + (WG['b1'] - WG['b0']) * k
def wing(p, sx):
    x = p[..., 0] * sx; y = p[..., 1]; z = p[..., 2] - WG['c']; A, B = wing_ab(y)
    rho = np.sqrt((x / A) ** 2 + (z / B) ** 2); psi = np.arctan2(x, z); tau = WG['th'] / A
    p0 = WG['p0L'] if sx > 0 else WG['p0']       # her left wing starts further back: the scroll is tucked in front of it (front views)
    frad = np.minimum(1 - rho, rho - (1 - tau)) * A
    fang = np.minimum(psi - p0, WG['p1'] - psi) * np.minimum(A, B) * .9
    u = (psi - p0) / (WG['p1'] - p0) * WG['nf']; saw = np.abs((u % 1) - .5) * 2        # 0 at a feather tip, 1 between two
    yb = WG['ybot'] + WG['tooth'] * saw + .05 * np.clip(1 - u, 0, 1)                                # the front feather a little shorter
    fy_ = np.minimum(y - yb, WG['ytop'] - y)
    return np.minimum(np.minimum(frad, fang), fy_)
# ---------------- legs: a feathered stump and a faceted boot (cuff band + shoe with the toe forward and a little out) ----------------
def leg(p, sx):
    x0 = sx * .265; y = p[..., 1]
    stump = P.eprism(p, (x0, .62, -.0), (x0, .36, .0), (.17, .20), (.215, .26), 8)
    cuff = P.eprism(p, (x0 - sx * .01, .405, .0), (x0 - sx * .01, .20, .0), (.215, .265), (.215, .265), 8)
    t = np.clip((.21 - y) / .21, 0, 1)
    cx = x0 + sx * (.0 + .055 * t); hw = .215 + .055 * t; cz = .0 + .085 * t; hd = .265 + .115 * t
    e = P.polyn((p[..., 0] - cx) / hw, (p[..., 2] - cz) / hd, 8, np.pi / 8)
    boot = np.minimum((1 - e) * hw, np.minimum(y - .0, .215 - y))
    return stump, np.maximum(cuff, boot)
# ---------------- meshing ----------------
def mesh_fields(parts, lo, hi, h=H, sigma=.8):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    fmax = np.full(n, -1., F32); lab = np.zeros(n, np.uint8); names = []
    for nm, fn in parts:
        if nm not in names: names.append(nm)
        li = names.index(nm)
        for k in range(n[0]):
            Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1)
            f = fn(Pp)[0].astype(F32); sub = fmax[k]; m = f > sub; sub[m] = f[m]; lab[k][m] = li
    if sigma: fmax = ndi.gaussian_filter(fmax, sigma)
    fmax[0] = fmax[-1] = fmax[:, 0] = fmax[:, -1] = fmax[:, :, 0] = fmax[:, :, -1] = -1
    v, fc, _, _ = marching_cubes(fmax, 0, spacing=(h, h, h)); del fmax
    vi = np.clip(np.round(v / h).astype(int), 0, n - 1); vl = lab[vi[:, 0], vi[:, 1], vi[:, 2]]
    v = (v + lo).astype(F32); fc = fc[:, ::-1].astype(np.int32)
    m = trimesh.Trimesh(v, fc, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fc))); big = [c for c in cc if len(c) > 2000]
    keep = np.concatenate(big) if big else max(cc, key=len); fc = fc[keep]
    used = np.unique(fc); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; vl = vl[used]; fc = rm[fc].astype(np.int32)
    vol = np.einsum('ij,ij->i', v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    return v, fc, np.array(names)[vl]
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
def surf(fn, x, y, front=True, z_from=1.4, z_to=-1.4):
    zs = np.linspace(z_from, z_to, 2801, dtype=F32) if front else np.linspace(z_to, z_from, 2801, dtype=F32)
    pts = np.stack([np.full_like(zs, x), np.full_like(zs, y), zs], -1); f = fn(pts); i = np.nonzero(f > 0)[0][0]; return float(zs[i])
def push_out(fn, p, dirn, gap=.02, step=.004):
    p = np.array(p, F32); dirn = np.asarray(dirn, F32) / np.linalg.norm(dirn)
    for _ in range(300):
        if fn(p[None])[0] < -gap: break
        p = p + dirn * step
    return p
# ---------------- shawl: a flared cape lofted from the neck to a hem that drops from the front (opening under the brooch) to a V at the back ----------------
SH = dict(yn=1.86, a0=.50, b0=.47, c0=.02, a1=.84, b1=.64, c1=-.02, pe=2.4, flare=.75)
HEM = [(0, 337), (25, 345), (50, 354), (90, 366), (130, 390), (160, 413), (180, 424)]     # hem row (sheet v) by angle from the front (deg)
def hem_y(th):
    a = np.degrees(np.abs(np.arctan2(np.sin(th), np.cos(th)))); return fy(np.interp(a, [h[0] for h in HEM], [h[1] for h in HEM]))
def shawl_pt(th, t, drop=0., grow=0.):
    yh = hem_y(th); y = SH['yn'] + (yh - SH['yn']) * t - drop
    f = np.sin(np.clip(t, 0, 1) * np.pi / 2) ** SH['flare'] + grow
    a = SH['a0'] + (SH['a1'] - SH['a0']) * f; b = SH['b0'] + (SH['b1'] - SH['b0']) * f; c = SH['c0'] + (SH['c1'] - SH['c0']) * f
    s, co = np.sin(th), np.cos(th); e = 2 / SH['pe']
    return np.array((a * np.sign(s) * np.abs(s) ** e, y, c + b * np.sign(co) * np.abs(co) ** e), F32)
NTH, NT = 28, 4
def shawl_mesh():
    ths = np.linspace(-np.pi, np.pi, NTH + 1)[:-1] + np.pi / NTH; ts = [0, .3, .62, .86, 1.0]
    v = np.array([shawl_pt(th, t) for t in ts for th in ths], F32); f = []
    for i in range(len(ts) - 1):
        for k in range(NTH):
            j = (k + 1) % NTH; A, B, C, Dd = i * NTH + k, i * NTH + j, (i + 1) * NTH + j, (i + 1) * NTH + k; f += [(A, C, B), (A, Dd, C)]
    f = np.array(f, np.int32)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1); out = cen - np.array((0, cen[:, 1].mean(), 0)) * 0
    out = cen.copy(); out[:, 1] = 0; out[:, 2] -= SH['c1']; bad = (n * out).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    return v, f
NFR = 34
def fringe_mesh():
    """strips hanging from the hem, one double-sided quad each"""
    V_ = []; F_ = []; L = .19; w = np.pi * 2 / NFR * .27
    for k in range(NFR):
        th = -np.pi + (k + .5) * 2 * np.pi / NFR
        q = [shawl_pt(th - w, 1.0), shawl_pt(th + w, 1.0), shawl_pt(th + w, 1.0, L, .05), shawl_pt(th - w, 1.0, L, .05)]
        b = len(V_); V_ += q; F_ += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    v = np.array(V_, F32); f = np.array(F_, np.int32)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1); out = cen.copy(); out[:, 1] = 0; bad = (n * out).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    return v, f
# ---------------- glasses: two gold wire rims low on the beak, a bridge over it, temples back along the head ----------------
GL = dict(x=.257, y=2.236, z=.50, R=.119, Ry=.108, r=.02, yaw=.42, gap=.045)
def ring(c, nrm, R, Ry, r, n=10, m=3):
    v, f = P.torus((0, 0, 0), (0, 0, 1), 1, r / R, n, m, hint=(0, 1, 0))
    v = v * np.array((R, Ry, R), F32)
    nn = np.asarray(nrm, F32); nn /= np.linalg.norm(nn); yw = np.arctan2(nn[0], nn[2]); c_, s_ = np.cos(yw), np.sin(yw)
    Ry_ = np.array([[c_, 0, s_], [0, 1, 0], [-s_, 0, c_]], F32); return v @ Ry_.T + np.asarray(c, F32), f
def tube(pts, r, n=4, caps=True):
    ms = []
    for i in range(len(pts) - 1):
        a = np.asarray(pts[i], F32); b = np.asarray(pts[i + 1], F32)
        ms.append(P.lathe(a, b - a, [(0, r), (float(np.linalg.norm(b - a)), r)], n, cap0=caps and i == 0, cap1=caps and i == len(pts) - 2))
    return P.merge(*ms)
def glasses():
    g = GL; ms = []
    if g['z'] is None: g['z'] = max(surf(head_core, g['x'], g['y']), surf(head_core, -g['x'], g['y'])) + g['gap']
    for sx in (1, -1):
        c = (sx * g['x'], g['y'], g['z']); nrm = (sx * np.sin(g['yaw']), 0, np.cos(g['yaw'])); ms.append(ring(c, nrm, g['R'], g['Ry'], g['r']))
    # bridge: an arch over the beak between the inner rim tops
    xi = g['x'] - g['R'] * np.cos(g['yaw']) * .92; zi = g['z'] + g['R'] * np.sin(g['yaw']) * .92
    ms.append(tube([(-xi, g['y'] + .02, zi), (-.05, g['y'] + .075, zi + .035), (.05, g['y'] + .075, zi + .035), (xi, g['y'] + .02, zi)], g['r'] * .9))
    # temples: from the outer rim edges back along the side of the head (side view: back to u ~1100, z ~0.07), pushed out of the head
    for sx in (1, -1):
        xo = sx * (g['x'] + g['R'] * np.cos(g['yaw'])); zo = g['z'] - g['R'] * np.sin(g['yaw'])
        pts = [(xo, g['y'] + .03, zo)]
        for z in (.28, .10, -.05):
            p = np.array((xo, g['y'] + .05, z), F32); pts.append(push_out(head_core, p, (sx, 0, 0), .006))
        ms.append(tube(pts, g['r'] * .85))
    return P.merge(*ms)
# ---------------- scroll (its own piece: the 'give' one-shot lifts it): a rolled sheet with a looser outer turn at the top + a red cord ----------------
SC_A = np.array((.42, .88, .44), F32); SC_B = np.array((.68, 1.91, .60), F32)
def scroll():
    ax = SC_B - SC_A; L = float(np.linalg.norm(ax))
    prof = [(0, .0), (0, .135), (L * .62, .145), (L * .64, .165), (L * .97, .19), (L, .19), (L, .12), (L * .96, .07), (L * .96, 0)]
    return P.lathe(SC_A, ax, prof, 8, cap0=False, cap1=False), L
def cord():
    ax = SC_B - SC_A; L = float(np.linalg.norm(ax)); u = ax / L; c = SC_A + u * L * .60
    v, f = P.torus(c, u, .155, .022, 8, 3); q = v - v.mean(0)
    if np.einsum('ij,ij->i', q[f[:, 0]], np.cross(q[f[:, 1]], q[f[:, 2]])).sum() < 0: f = f[:, ::-1].copy()     # faces out
    return v, f
# ---------------- satchel on her left hip front, strap from under the shawl at the right chest, gold stud on the flap ----------------
BAG = dict(c=(.44, .90, .44), h=(.25, .26, .16), yaw=.42)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
def satchel():
    c = np.asarray(BAG['c'], F32); h = np.asarray(BAG['h'], F32); R = rot_y(BAG['yaw'])
    body = P.box(-h, h, shrink=(.02, .02)); body = ((body[0]) @ R.T + c, body[1])
    # the flap: a thin slab over the top front, hanging two thirds down the front
    fl = P.box((-h[0] - .015, -h[1] * .25, h[2] - .005), (h[0] + .015, h[1] + .02, h[2] + .035)); fl = (fl[0] @ R.T + c, fl[1])
    return P.merge(body, fl)
def bag_point(lx, ly, lz):
    return np.asarray(BAG['c'], F32) + rot_y(BAG['yaw']) @ np.array((lx, ly, lz), F32)
def strap_pts():
    # from under the shawl (right chest, front view u 238 v 352) down across the belly to the bag's top left corner (u 305 v 440)
    pts = [(fx(236), fy(345)), (fx(255), fy(378)), (fx(275), fy(410)), (fx(292), fy(432))]
    out = []
    for x, y in pts: z = surf(torso, x, y); out.append((x, y, z + .025))
    out.append(tuple(bag_point(-BAG['h'][0] + .06, BAG['h'][1] - .02, BAG['h'][2] * .3)))
    return np.array(out, F32)
def strap():
    pts = strap_pts(); ms = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = b - a; L = float(np.linalg.norm(d)); u = d / L
        nrm = np.array((0, 0, 1), F32); s = np.cross(u, nrm); s /= np.linalg.norm(s); nrm = np.cross(s, u)
        R = np.stack([s, u, nrm], 1); c = (a + b) / 2; ms.append(P.obox_mesh(c, (.045, L / 2 + .012, .012), R, bottom=False))
    return P.merge(*ms)
def stud(c, nrm, r=.035, hgt=.025, n=6):
    return P.lathe(c, nrm, [(0, r), (hgt * .5, r), (hgt, r * .55), (hgt * 1.15, 0)], n, cap0=False)
# rig
PIV = {'body': (0, .58, 0), 'head': (0, 1.86, .02), 'wingL': (.50, 1.52, .05), 'wingR': (-.50, 1.52, .05),
       'legL': (.265, .58, 0), 'legR': (-.265, .58, 0), 'bag': (.40, 1.25, .30), 'scroll': tuple(SC_A.tolist()), 'shawl': (0, 1.86, .02)}
if __name__ == '__main__':
    t0 = time.time(); out = {}; low = {}; pieces = {}; tot = 0
    def add(name, group, v, f, n, sub, kind):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.asarray(sub)
        pieces[name] = dict(group=group, kind=kind); tot += len(f)
        print('%-8s %-6s tris %7d' % (name, group, len(f)), np.round(v.min(0), 2), np.round(v.max(0), 2), round(time.time() - t0, 1), flush=True)
    def field(name, group, parts, lo, hi, h=H, sigma=.8):
        v, f, sub = mesh_fields(parts, lo, hi, h, sigma); add(name, group, v, f, vnormals(v, f), sub, 'field')
    def solid(name, group, lv, lf, sub, edge=.008):
        low[name] = (lv.astype(F32), lf.astype(np.int32)); v, f, n = P.densify(lv, lf, edge); add(name, group, v, f, n, np.full(len(v), sub), 'exact')
    only = sys.argv[1:] or None
    field('head', 'head', [('head', head_core), ('head', tufts), ('beak', beak)], (-.85, 1.75, -.80), (.85, 3.05, .72))
    field('torso', 'body', [('torso', torso), ('tail', tailf)], (-.62, .5, -.85), (.62, 1.95, .66))
    field('wingL', 'wingL', [('wing', lambda p: wing(p, 1))], (.15, .55, -.62), (1.20, 1.62, .62))
    field('wingR', 'wingR', [('wing', lambda p: wing(p, -1))], (-1.20, .55, -.62), (-.15, 1.62, .62))
    for nm, sx in (('legL', 1), ('legR', -1)):
        field(nm, nm, [('leg', lambda p, sx=sx: leg(p, sx)[0]), ('boot', lambda p, sx=sx: leg(p, sx)[1])], (sx * .32 - .40, -.01, -.42), (sx * .32 + .40, .66, .55))
    lv, lf = shawl_mesh(); solid('shawl', 'shawl', lv, lf, 'shawl', .008)
    lv, lf = fringe_mesh(); solid('fringe', 'shawl', lv, lf, 'fringe', .006)
    lv, lf = glasses(); solid('glasses', 'head', lv, lf, 'gold', .005)
    zb = shawl_pt(0., (SH['yn'] - fy(330)) / (SH['yn'] - hem_y(0.)))[2] + .01
    lv, lf = P.lathe((0, fy(330), zb), (0, 0, 1), [(0, .105), (.02, .105), (.035, .075), (.055, 0)], 8); solid('brooch', 'shawl', lv, lf, 'gold', .005)
    (sv, sf), L = scroll(); solid('scroll', 'scroll', sv, sf, 'scroll', .008)
    cv, cf = cord(); solid('cord', 'scroll', cv, cf, 'cord', .006)
    lv, lf = satchel(); solid('bag', 'bag', lv, lf, 'bag', .008)
    lv, lf = strap(); solid('strap', 'body', lv, lf, 'strap', .007)
    sc = bag_point(0, -BAG['h'][1] * .05, BAG['h'][2] + .035); lv, lf = stud(sc, rot_y(BAG['yaw']) @ np.array((0, 0, 1), F32)); solid('bagstud', 'bag', lv, lf, 'gold', .004)
    ms = []
    for sx in (1, -1):
        c = np.array((sx * (.265 + .205), .31, 0), F32); ms.append(stud(c, (sx, 0, 0), .04, .03))
    lv, lf = P.merge(*ms[:1]); solid('rivetL', 'legL', lv, lf, 'gold', .004)
    lv, lf = P.merge(*ms[1:]); solid('rivetR', 'legR', lv, lf, 'gold', .004)
    np.savez(V.D + 'out/dense.npz', **out)
    np.savez(V.D + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump({'pieces': pieces, 'pivots': {k: list(v) for k, v in PIV.items()}}, open(V.D + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t0, 1))
