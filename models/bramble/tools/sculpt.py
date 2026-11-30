# Dense Bramble. Organic parts are implicit fields fitted to the turnaround's outlines (per-row visual hulls carved from two views,
# plus faceted limbs sized from the front and side views), meshed with marching cubes. Hard props the art draws as distinct shapes
# (pots, scrolls, lantern, jar, spectacles, pockets, book, pen, pouch, buckles, buttons) are exact faceted solids, split into small
# triangles so the art can be painted onto them; the game uses their exact low meshes.
# Output: out/dense.npz (per piece v, f, n), out/low_exact.npz, out/rig.json (pieces -> rig part, pivots, parents, paint kinds)
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
F32 = np.float32
H = float(os.environ.get('BR_H', .0078)); HH = float(os.environ.get('BR_HH', .006))      # voxel size of the organic parts (units; 157 px = 1 unit, so ~0.9 px)
fx = lambda u: (u - V.FCX) / V.S; fy = lambda v: (V.GY - v) / V.S; sz = lambda u: (V.SCZ - u) / V.S; bx = lambda u: (V.BCX - u) / V.S
M = V.masks()
# ---------------- per-row extents of the traced outlines ----------------
def extents(mask, conv, smooth=2.0):
    """rows of a mask -> (v, lo, hi) in model units via conv(u); outermost run per row; smoothed along the rows"""
    rows = np.nonzero(mask.any(1))[0]; lo = []; hi = []
    for v in rows:
        xs = np.nonzero(mask[v])[0]; a, b = conv(xs.min() - .5), conv(xs.max() + .5); lo.append(min(a, b)); hi.append(max(a, b))
    lo = np.array(lo); hi = np.array(hi)
    if smooth: lo = ndi.gaussian_filter1d(ndi.median_filter(lo, 3, mode='nearest'), smooth, mode='nearest'); hi = ndi.gaussian_filter1d(ndi.median_filter(hi, 3, mode='nearest'), smooth, mode='nearest')
    return rows, lo, hi
def rows2(mf, convf, ms, convs, smooth=2.0, zscale=1., zanchor=1.):
    r1, x0, x1 = extents(mf, convf, smooth); r2, z0, z1 = extents(ms, convs, smooth)
    common = np.intersect1d(r1, r2); i1 = np.searchsorted(r1, common); i2 = np.searchsorted(r2, common)
    X0, X1, Z0, Z1 = x0[i1], x1[i1], z0[i2], z1[i2]
    if zscale != 1:     # thin the part in depth, keeping the edge at zanchor (1 = front, 0 = back)
        keep = Z0 + (Z1 - Z0) * zanchor; Z0 = keep - (keep - Z0) * zscale; Z1 = keep + (Z1 - keep) * zscale
    y = fy(common.astype(F32)); o = np.argsort(y)
    return dict(y=y[o], x0=X0[o], x1=X1[o], z0=Z0[o], z1=Z1[o])
R_HEAD = rows2(M['head_f'], fx, M['head_s'], sz, 2.5)
R_EARL = rows2(M['earL_f'], fx, M['ear_s'], sz, 1.5, .72, 1.)
R_EARR = rows2(M['earR_f'], fx, M['ear_s'], sz, 1.5, .72, 1.)
R_TORSO = rows2(M['torso_f'], fx, M['torso_s'], sz, 2.5)
R_PACK = rows2(M['pack_b'], bx, M['pack_s'], sz, 2.0)
def head_core(p): return P.rowhull(p, R_HEAD, 'head', 1.0)
def ear(p, R): return P.rowhull(p, R, 'diamond')
def torso(p): return P.rowhull(p, R_TORSO, 'super', 2.4)
def pack(p): return P.rowhull(p, R_PACK, 'super', 4.0)
def surf_z(fn, x, y, front=True, z_from=1.4, z_to=-1.6):
    """z of a field's surface along a ray parallel to z at (x, y), from the front (or the back)"""
    zs = np.linspace(z_from, z_to, 3001, dtype=F32) if front else np.linspace(z_to, z_from, 3001, dtype=F32)
    pts = np.stack([np.full_like(zs, x), np.full_like(zs, y), zs], -1); f = fn(pts); i = np.nonzero(f > 0)[0][0]; return float(zs[i])
def surf_x(fn, y, z, plus=True, x_from=1.5):
    xs = np.linspace(x_from if plus else -x_from, 0, 2001, dtype=F32)
    pts = np.stack([xs, np.full_like(xs, y), np.full_like(xs, z)], -1); f = fn(pts); i = np.nonzero(f > 0)[0][0]; return float(xs[i])
# ---------------- limbs (measured: front view x / y, side view z) ----------------
def sleeve(p, sx):
    return np.maximum(P.eprism(p, (sx * .74, 1.68, -.05), (sx * .78, 1.45, -.05), (.15, .225), (.155, .24), 8),
                      P.eprism(p, (sx * .785, 1.525, -.05), (sx * .79, 1.31, -.05), (.165, .258), (.165, .26), 8))       # rolled cuff
def paw(p, sx):
    c = (sx * .845, 1.075, -.045); return P.chambox(p, c, (.168, .262, .195), 2.1, .03)
def thigh(p, sx): return P.pcone(p, (sx * .33, .66, 0), (sx * .335, .40, 0), .19, .185, 8)
def boot(p, sx):
    y = p[..., 1]
    e = P.polyn((p[..., 0] - sx * .345) / .255, (p[..., 2] - .0) / .30, 8, np.pi / 8)
    cuff = np.minimum((1 - e) * .25, np.minimum(y - .25, .428 - y))
    t = np.clip((.27 - y) / .27, 0, 1)
    cx = sx * (.345 + .008 * t); hw = .245 + .035 * t; cz = .0 + .045 * t; hd = .29 + .07 * t
    e = P.polyn((p[..., 0] - cx) / hw, (p[..., 2] - cz) / hd, 8, np.pi / 8)
    low = np.minimum((1 - e) * hw, np.minimum(y - .0, .275 - y))
    return np.maximum(cuff, low)
TAIL_B = np.array((0, .67, -.40), F32); TAIL_T = np.array((0, .575, -.965), F32)
TAIL_R = [(-.1, 0), (0, .13), (.2, .18), (.5, .215), (.74, .19), (.9, .12), (1.0, .03), (1.02, 0)]
def tail(p):
    ax = TAIL_T - TAIL_B; L = np.linalg.norm(ax); u, e1, e2 = P.frame(ax, (0, 1, 0))
    q = p - TAIL_B; t = (q @ u) / L; r = np.maximum(P.interp(t, TAIL_R), 1e-4)
    return np.minimum(r * (1 - P.polyn((q @ e1) / r, (q @ e2) / r, 7)), np.minimum(t + .1, 1.02 - t) * L)
# ---------------- backpack: hull + raised flaps, straps, pockets, belt (slabs that follow its surface) ----------------
def slab(p, base, t, x0, x1, y0, y1, zcut):
    """a raised patch t thick on the back face of the pack (z < zcut), inside x0..x1, y0..y1"""
    return np.minimum(np.minimum(P.rect2(p[..., 0], p[..., 1], x0, x1, y0, y1), base + t), zcut - p[..., 2])
def leaf(c, n, t, L, W, two=True):
    """a two-sided leaf blade: base, two shoulders, tip, a raised midrib point"""
    c = np.asarray(c, F32); n = np.asarray(n, F32); n /= np.linalg.norm(n); t = np.asarray(t, F32); t = t - n * (t @ n); t /= np.linalg.norm(t); w = np.cross(n, t)
    base = c - t * L * .5; tip = c + t * L * .5 + n * .02; s1 = c - t * L * .05 + w * W * .5; s2 = c - t * L * .05 - w * W * .5; mid = c + n * .018
    v = np.array([base, s1, tip, s2, mid], F32); f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], np.int32)
    nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f[(nn @ n) < 0] = f[(nn @ n) < 0][:, ::-1]
    return v, (np.concatenate([f, f[:, ::-1]]) if two else f)
def pack_parts():
    out = [('pack', pack, (-.75, .7, -1.25), (.75, 2.72, -.38))]
    zb = -.9
    out.append(('pack', lambda p: slab(p, pack(p), .04, -.49, .43, 1.82, 2.60, zb), (-.6, 1.75, -1.3), (.55, 2.7, -.85)))     # top flap
    out.append(('strap', lambda p: slab(p, pack(p), .065, -.075, .075, 1.57, 2.68, zb), (-.15, 1.5, -1.3), (.15, 2.75, -.85)))  # centre strap
    out.append(('pack', lambda p: slab(p, pack(p), .07, -.56, -.11, 1.06, 1.76, zb), (-.65, 1.0, -1.3), (-.05, 1.82, -.85)))    # lower pocket
    out.append(('pack', lambda p: slab(p, pack(p), .095, -.575, -.095, 1.50, 1.765, zb), (-.65, 1.45, -1.3), (-.05, 1.82, -.85)))
    out.append(('strap', lambda p: np.minimum(np.minimum(.08 - np.abs(p[..., 1] - 1.33), pack(p) + .035), -.42 - p[..., 2]), (-.8, 1.2, -1.3), (.8, 1.46, -.38)))   # belt
    out.append(('pack', lambda p: np.minimum(np.minimum(.13 - np.abs(p[..., 1] - .93), pack(p) + .03), -.42 - p[..., 2]), (-.8, .75, -1.3), (.8, 1.1, -.38)))      # bottom roll
    return out
# ---------------- herbs: a bundle of leaf blades on stems, tied, with a little sack (the badger's right side of the pack) ----------------
HERB_C = np.array((-.86, 1.82, -.75), F32)
def herbs():
    rng = np.random.default_rng(7); parts = []
    for i in range(40):
        a = rng.uniform(0, 2 * np.pi); h = rng.uniform(.08, .6); rr = .05 + .42 * h * rng.uniform(.6, 1.0)
        c = HERB_C + np.array((np.cos(a) * rr * .85, h, np.sin(a) * rr * .8), F32)
        d = np.array((np.cos(a) * .5, 1., np.sin(a) * .5), F32); d /= np.linalg.norm(d)
        parts.append((c, d, rng.uniform(.07, .1)))
    def leaves(p):
        f = None
        for c, d, L in parts:
            u, e1, e2 = P.frame(d, (0, 0, 1)); q = p - c
            g = (1 - np.sqrt(((q @ u) / L) ** 2 + ((q @ e1) / (L * .55)) ** 2 + ((q @ e2) / .018) ** 2)) * .018
            f = g if f is None else np.maximum(f, g)
        return f
    stems = lambda p: P.pcone(p, HERB_C + (0, .12, 0), HERB_C + (0, -.24, 0), .075, .06, 7)
    tie = lambda p: np.maximum(P.pcone(p, HERB_C + (0, .02, 0), HERB_C + (0, -.035, 0), .088, .088, 7), P.pcone(p, HERB_C + (0, .37, 0), HERB_C + (0, .32, 0), .07, .07, 7))
    sack = lambda p: P.chambox(p, HERB_C + (0, -.17, .0), (.12, .12, .115), 2.2, .02)
    lo = HERB_C - (.36, .45, .36); hi = HERB_C + (.36, .72, .36)
    return [('herb', leaves, lo, hi), ('herbstem', stems, lo, hi), ('tie', tie, lo, hi), ('sack', sack, lo, hi)]
# ---------------- meshing ----------------
def mesh_fields(parts, lo, hi, h=H, sigma=.8):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    fmax = np.full(n, -1., F32); lab = np.zeros(n, np.uint8); names = []
    for nm, fn, plo, phi in parts:
        if nm not in names: names.append(nm)
        li = names.index(nm)
        i0 = [max(0, int((plo[k] - lo[k]) / h) - 1) for k in range(3)]; i1 = [min(n[k], int((phi[k] - lo[k]) / h) + 2) for k in range(3)]
        for k in range(i0[0], i1[0]):
            Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1][i0[1]:i1[1]], ax[2][i0[2]:i1[2]], indexing='ij'), -1)
            f = fn(Pp)[0].astype(F32); sub = fmax[k, i0[1]:i1[1], i0[2]:i1[2]]; m = f > sub
            sub[m] = f[m]; lab[k, i0[1]:i1[1], i0[2]:i1[2]][m] = li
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
    sub = np.array([names[i] for i in range(len(names))])[vl]
    return v, fc, sub
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
# rig: part -> pivot, parent
PIV = {'body': (0, .62, 0), 'head': (0, 1.84, .02), 'armL': (.74, 1.64, -.05), 'armR': (-.74, 1.64, -.05), 'legL': (.34, .62, 0), 'legR': (-.34, .62, 0),
       'pack': (0, 1.85, -.45), 'lantern': (.84, 2.51, -.67), 'lglass': (.84, 2.51, -.67)}
PARENT = {'head': 'body', 'armL': 'body', 'armR': 'body', 'pack': 'body', 'lantern': 'pack', 'lglass': 'lantern'}
if __name__ == '__main__':
    t0 = time.time(); out = {}; low = {}; pieces = {}; tot = 0
    def add(name, group, v, f, n, sub, kind):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.asarray(sub)
        pieces[name] = dict(group=group, kind=kind); tot += len(f)
        print('%-9s %-8s tris %7d' % (name, group, len(f)), np.round(v.min(0), 2), np.round(v.max(0), 2), round(time.time() - t0, 1), flush=True)
    def field(name, group, parts, lo, hi, h=H, sigma=.8):
        v, f, sub = mesh_fields(parts, lo, hi, h, sigma); add(name, group, v, f, vnormals(v, f), sub, 'field')
    def solid(name, group, lv, lf, sub, edge=.011):
        low[name] = (lv.astype(F32), lf.astype(np.int32)); v, f, n = P.densify(lv, lf, edge); add(name, group, v, f, n, np.full(len(v), sub), 'exact')
    # --- head: core (octagon rows, wedge face) + two diamond-section ears
    field('head', 'head', [('head', head_core, (-.85, 1.7, -.55), (.85, 3.0, .85)), ('ear', lambda p: ear(p, R_EARL), (.2, 2.3, -.2), (.85, 3.0, .3)),
                           ('ear', lambda p: ear(p, R_EARR), (-.85, 2.3, -.2), (-.2, 3.0, .3))], (-.9, 1.68, -.6), (.9, 3.02, .9), HH)
    # --- spectacles: two rings in front of the eyes (front view: centres x=170 / 232, v=373, radius 18 px; side view: lens plane u=780)
    SPY = fy(373); SPR = .113; specs = []
    for sx in (1, -1):
        cx = sx * .197; zf = surf_z(head_core, cx, SPY); zc = max(zf + .045, sz(781))
        specs.append(P.torus((cx, SPY, zc), (0, 0, 1), SPR, .016, 9, 4))
        # temple arm: from the ring's outer edge back along the head side into the fur
        xo = sx * (.197 + SPR); zin = .30; xin = surf_x(head_core, SPY + .01, zin, sx > 0) - sx * .02
        a = np.array((xo, SPY + .01, zc), F32); b = np.array((xin, SPY + .02, zin), F32); d = b - a; L = np.linalg.norm(d)
        u, e1, e2 = P.frame(d, (0, 1, 0)); Rm = np.stack([e1, e2, u], 1)
        specs.append(P.obox_mesh((a + b) / 2, (.009, .009, L / 2), Rm))
        print('lens', sx, 'face z', round(zf, 3), 'ring z', round(zc, 3), 'temple to', np.round(b, 3))
    zc = specs[0][0][:, 2].mean()
    specs.append(P.obox_mesh((0, SPY + .025, zc + .005), (.09, .011, .011), np.eye(3)))     # bridge
    lv, lf = P.merge(*specs); solid('specs', 'head', lv, lf, 'specs', .005)
    # --- body: torso hull + tail
    field('torso', 'body', [('torso', torso, (-.9, .35, -.8), (.9, 1.9, .9)), ('tail', tail, (-.35, .3, -1.05), (.35, 1.0, -.3))], (-.9, .35, -1.05), (.9, 1.9, .9))
    # apron pockets, book, pen, pouch: exact blocks on the apron surface (front view x / y, depth from the torso surface)
    def onapron(x0, x1, y0, y1, t, back=.03, nx=3, ny=2):
        xs = np.linspace(x0, x1, nx + 1); ys = np.linspace(y0, y1, ny + 1); Vf = []; Vb = []
        for y in ys:
            for x in xs: z = surf_z(torso, x, y); Vf.append((x, y, z + t)); Vb.append((x, y, z - back))
        Vf = np.array(Vf, F32); Vb = np.array(Vb, F32); NV = len(Vf); idx = lambda i, j: j * (nx + 1) + i; F = []
        for j in range(ny):
            for i in range(nx): F += [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1)), (idx(i, j), idx(i + 1, j + 1), idx(i, j + 1))]
        ring = [idx(i, 0) for i in range(nx)] + [idx(nx, j) for j in range(ny)] + [idx(i, ny) for i in range(nx, 0, -1)] + [idx(0, j) for j in range(ny, 0, -1)]
        for k in range(len(ring)):
            a, b = ring[k], ring[(k + 1) % len(ring)]; F += [(a, b, NV + b), (a, NV + b, NV + a)]
        v = np.concatenate([Vf, Vb]); F = np.array(F, np.int32)
        return P.orient(v, F, v.mean(0) - (0, 0, .02))
    lv, lf = onapron(fx(120), fx(196), fy(625), fy(563), .045); solid('pocketA', 'body', lv, lf, 'pocket')
    lv, lf = onapron(fx(205), fx(236), fy(625), fy(570), .04, nx=1); solid('pocketB', 'body', lv, lf, 'pocket')
    lv1, lf1 = onapron(fx(241), fx(290), fy(622), fy(563), .085, nx=2)
    lv2, lf2 = onapron(fx(238), fx(293), fy(593), fy(561), .105, nx=2, ny=1)
    zb = surf_z(torso, fx(265), fy(588)) + .105
    lv, lf = P.merge((lv1, lf1), (lv2, lf2), P.lathe((fx(265), fy(589), zb - .01), (0, 0, 1), [(0, .028), (.025, .028), (.035, .016)], 8))
    solid('pouch', 'body', lv, lf, 'pouch')
    zbk = surf_z(torso, fx(155), fy(600))
    lv, lf = P.box((fx(129), fy(600), zbk + .0), (fx(182), fy(533), zbk + .07), (0, 0)); solid('book', 'body', lv, lf, 'book')
    zpn = surf_z(torso, fx(218), fy(600)) + .025
    lv, lf = P.lathe((fx(218), fy(600), zpn), (0, 1, 0), [(0, .024), (.30, .024), (.30, .016), (.335, .012), (.345, 0)], 6); solid('pen', 'body', lv, lf, 'pen')
    # --- arms (shoulder pivot), legs (hip pivot)
    for S_, sx in (('L', 1), ('R', -1)):
        lo = (sx * .5 if sx > 0 else -1.12, .72, -.35); hi = (1.12 if sx > 0 else -.5, 1.82, .26)
        field('arm' + S_, 'arm' + S_, [('sleeve', lambda p, sx=sx: sleeve(p, sx), lo, hi), ('paw', lambda p, sx=sx: paw(p, sx), lo, hi)], lo, hi)
        lo = (sx * .02 if sx > 0 else -.7, -.01, -.42); hi = (.7 if sx > 0 else -.02, .72, .48)
        field('leg' + S_, 'leg' + S_, [('leg', lambda p, sx=sx: thigh(p, sx), lo, hi), ('boot', lambda p, sx=sx: boot(p, sx), lo, hi)], lo, hi)
        xb = sx * (.345 + .255 * .97)
        lv, lf = P.lathe((xb, fy(676), .0), (sx, 0, 0), [(0, .046), (.022, .046), (.03, .03)], 6, hint=(0, 1, 0)); solid('btn' + S_, 'leg' + S_, lv, lf, 'gold')
    # --- backpack (+ herbs) as one field piece
    field('pack', 'pack', pack_parts(), (-.8, .68, -1.32), (.8, 2.76, -.36))
    # herbs: a bundle of leaf blades on a stem bunch, tied twice, over a little sack (front view x 20-85 v 350-485, back view x 1675-1755)
    rng = np.random.default_rng(7); ms = []
    for i in range(48):      # one-sided blades facing out of the bunch (from outside it reads as a full, leafy bundle)
        a = 2 * np.pi * i / 48 * 7.0 + rng.uniform(-.3, .3); h = .08 + .5 * ((i * .618) % 1.0); rr = .08 + .32 * h * rng.uniform(.8, 1.0)
        c = HERB_C + np.array((np.cos(a) * rr, h, np.sin(a) * rr * .85), F32)
        tdir = np.array((np.cos(a) * .6, 1., np.sin(a) * .6), F32); nrm = np.array((np.cos(a), .25, np.sin(a)), F32)
        ms.append(leaf(c, nrm, tdir, rng.uniform(.2, .26), rng.uniform(.15, .19), two=False))
    lv, lf = P.merge(*ms); solid('leaves', 'pack', lv, lf, 'herb', .006)
    lv1, lf1 = P.lathe(HERB_C + (0, -.26, 0), (0, 1, 0), [(0, .055), (.40, .07)], 6, cap0=False, cap1=False)
    lv2, lf2 = P.lathe(HERB_C + (0, -.03, 0), (0, 1, 0), [(0, .085), (.06, .085)], 6)
    lv3, lf3 = P.lathe(HERB_C + (0, .30, 0), (0, 1, 0), [(0, .075), (.05, .08)], 6)
    lv, lf = P.merge((lv1, lf1), (lv2, lf2), (lv3, lf3)); solid('stems', 'pack', lv, lf, 'stem', .006)
    lv, lf = P.box(HERB_C + (-.12, -.30, -.11), HERB_C + (.12, -.07, .11), (.03, .03)); solid('sack', 'pack', lv, lf, 'sack', .006)
    # pots: lathes (orange: round, sits in the pack top; blue: oval, in front of it and lower)
    OZ = -.56     # (its body tapers a little towards the bottom, so the blue pot in front shows over it from the side, as drawn)
    lv1, lf1 = P.lathe((0, 0, OZ), (0, 1, 0), [(2.78, .27), (3.30, .36), (3.30, .39), (3.37, .39), (3.37, .36), (3.445, .22), (3.47, .10)], 8, cap0=True)
    lv2, lf2 = P.lathe((0, 0, OZ), (0, 1, 0), [(3.47, .046), (3.52, .046), (3.52, .078), (3.585, .072), (3.595, 0)], 8, cap0=False)
    hs = [P.box((sx * .345 - .07 * (sx < 0), 3.21, OZ - .075), (sx * .345 + .07 * (sx > 0), 3.27, OZ + .075)) for sx in (1, -1)]
    lv, lf = P.merge((lv1, lf1), (lv2, lf2), *[(a, b) for a, b in hs]); solid('potO', 'pack', lv, lf, 'potO')
    BZ = -.36; ks = .80
    lv1, lf1 = P.lathe((0, 0, BZ), (0, 1, 0), [(2.73, .30), (3.07, .33), (3.07, .35), (3.125, .35), (3.125, .33), (3.20, .21), (3.23, .09)], 8, sy=ks, cap0=False, hint=(1, 0, 0))
    lv2, lf2 = P.lathe((0, 0, BZ), (0, 1, 0), [(3.23, .04), (3.27, .04), (3.27, .066), (3.315, .062), (3.325, 0)], 8, cap0=False)
    hs = [P.box((sx * .325 - .07 * (sx < 0), 3.01, BZ - .05), (sx * .325 + .07 * (sx > 0), 3.06, BZ + .05)) for sx in (1, -1)]
    lv, lf = P.merge((lv1, lf1), (lv2, lf2), *hs); solid('potB', 'pack', lv, lf, 'potB')
    # a tall leather block standing on the pack top at the badger's right (front view x 100-130, back view x 1660-1690, top v 230)
    lv, lf = P.box((fx(100), 2.55, -.86), (fx(131), fy(230), -.56), (.015, .02)); solid('lbox', 'pack', lv, lf, 'lbox')
    # scrolls: two rolled tubes leaning out to the badger's left, each with a red tie near its foot
    for nm, a, b, r in (('scrollA', (.40, 2.58, -.50), (.645, 3.255, -.705), .132), ('scrollB', (.545, 2.56, -.60), (.79, 3.085, -.865), .125)):
        a = np.array(a, F32); b = np.array(b, F32); L = float(np.linalg.norm(b - a))
        pr = [(0, r), (L * .16, r), (L * .16, r + .014), (L * .27, r + .014), (L * .27, r), (L, r)]
        lv, lf = P.lathe(a, b - a, pr, 8, hint=(0, 0, 1)); solid(nm, 'pack', lv, lf, 'scroll')
    # jar on the pack's left side (side view u 968-1035, v 455-552), strapped by the belt
    JX, JZ = .50, -.95        # side view puts it at z -0.82, the back view at x 0.39: on the pack's back-left corner it reads in both
    lv, lf = P.lathe((JX, 0, JZ), (0, 1, 0), [(1.10, .19), (1.14, .215), (1.50, .215), (1.565, .185), (1.60, .14), (1.625, .14), (1.625, .158), (1.65, .158),
                                            (1.65, .13), (1.66, .13), (1.735, .138)], 8, cap0=True)
    solid('jar', 'pack', lv, lf, 'jar')
    # buckles (gold frames): big one on the back strap, belt buckles on the back and on the left side, one on the jar's strap
    zbk = surf_z(pack, 0, fy(375), front=False)
    lv, lf = P.frame_mesh((0, fy(375), zbk - .07), (0, 0, -1), (0, 1, 0), .30, .29, .055, .04); solid('bkl1', 'pack', lv, lf, 'gold')
    zb2 = surf_z(pack, bx(1568), 1.33, front=False)
    lv, lf = P.frame_mesh((bx(1568), 1.33, zb2 - .04), (0, 0, -1), (0, 1, 0), .17, .17, .035, .03); solid('bkl2', 'pack', lv, lf, 'gold')
    xs2 = surf_x(pack, 1.33, sz(951), True)
    lv, lf = P.frame_mesh((xs2 + .04, 1.33, sz(951)), (1, 0, 0), (0, 1, 0), .15, .17, .035, .03); solid('bkl3', 'pack', lv, lf, 'gold')
    lv, lf = P.frame_mesh((JX + .155, 1.33, JZ - .155), (.7071, 0, -.7071), (0, 1, 0), .17, .17, .035, .03); solid('bkl4', 'pack', lv, lf, 'gold')
    # jar strap: the belt runs on round the jar
    lv, lf = P.lathe((JX, 0, JZ), (0, 1, 0), [(1.255, .222), (1.405, .222)], 8, cap0=False, cap1=False)
    lf = np.concatenate([lf, lf[:, ::-1]]); solid('jstrap', 'pack', lv, lf, 'strapx')
    zpk = surf_z(pack, bx(1650), fy(490), front=False)
    lv, lf = P.lathe((bx(1650), fy(490), zpk - .085), (0, 0, -1), [(0, .04), (.03, .04), (.042, .022)], 6, hint=(0, 1, 0)); solid('bpk', 'pack', lv, lf, 'gold')
    # lantern peg out of the pack's left side
    xs3 = surf_x(pack, 2.51, -.67, True)
    lv, lf = P.box((xs3 - .04, 2.49, -.70), (.86, 2.535, -.64)); solid('peg', 'pack', lv, lf, 'peg')
    # --- lantern (its own part, hanging from the peg; the glass is a separate piece so it can glow)
    LX, LZ = .84, -.67
    ms = [P.box((LX - .17, 1.72, LZ - .17), (LX + .17, 1.795, LZ + .17)),                            # base plate
          P.box((LX - .07, 1.69, LZ - .07), (LX + .07, 1.72, LZ + .07)),
          P.box((LX - .17, 2.165, LZ - .17), (LX + .17, 2.30, LZ + .17), (.11, .11)),               # cap (frustum)
          P.box((LX - .055, 2.30, LZ - .055), (LX + .055, 2.345, LZ + .055)),
          P.torus((LX, 2.425, LZ), (.7071, 0, .7071), .068, .014, 10, 4)]                          # ring
    for ix in (-1, 1):
        for iz in (-1, 1): ms.append(P.box((LX + ix * .135 - .028, 1.795, LZ + iz * .135 - .028), (LX + ix * .135 + .028, 2.165, LZ + iz * .135 + .028)))
    lv, lf = P.merge(*ms); solid('lantern', 'lantern', lv, lf, 'lantern')
    lv, lf = P.box((LX - .128, 1.795, LZ - .128), (LX + .128, 2.165, LZ + .128), bottom=False); solid('lglass', 'lglass', lv, lf, 'glass')
    np.savez(V.D + 'out/dense.npz', **out)
    np.savez(V.D + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump({'pieces': pieces, 'pivots': {k: list(v) for k, v in PIV.items()}, 'parent': PARENT}, open(V.D + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t0, 1))
