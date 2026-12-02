# Dense Fennimore. Organic parts (head + eye bumps, torso + vest, arms + hands, legs + three-toed feet) are implicit fields fitted to
# the turnaround's outlines (per-row visual hulls from the front + side views, and faceted limbs sized from the views), meshed with
# marching cubes. The rain hat (+ band), fishing rod (+ cord wraps, butt cap), line, bobber, hook, creel basket (+ lid, stud),
# strap, buckle and vest buttons are exact faceted solids, split into small triangles so the art can be painted onto them; the game
# uses their exact low meshes.
# Output: out/dense.npz (per piece v, f, n, sub), out/low_exact.npz, out/rig.json (pieces -> group, kind; pivots; rod / line numbers)
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, prims as P
F32 = np.float32
H = float(os.environ.get('FN_H', .0062))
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
R_HEAD = rows2(M['head_f'], fx, M['head_s'], sz, 3.0)
R_TORSO = rows2(M['torso_f'], fx, M['torso_s'], sz, 2.5)
def head_core(p): return P.rowhull(p, R_HEAD, 'super', float(os.environ.get('FN_HPE', 2.3)))
def surf(fn, x, y, front=True, z_from=1.4, z_to=-1.4):
    zs = np.linspace(z_from, z_to, 2801, dtype=F32) if front else np.linspace(z_to, z_from, 2801, dtype=F32)
    pts = np.stack([np.full_like(zs, x), np.full_like(zs, y), zs], -1); f = fn(pts); i = np.nonzero(f > 0)[0][0]; return float(zs[i])
# eye bumps: the front drawing's eyes (centres u 196 / 308, v 232), domes pushed out of the face by about 6 cm
EYE_X, EYE_Y, EYE_R = .31, fy(232), (.185, .185, .16)
EYE_Z = surf(head_core, EYE_X, EYE_Y) - EYE_R[2] + .065
def eyes(p): return np.maximum(P.ellip(p, (EYE_X, EYE_Y, EYE_Z), EYE_R), P.ellip(p, (-EYE_X, EYE_Y, EYE_Z), EYE_R))
# ---------------- torso + vest: the traced outline (with the vest) is the vest; the shirt opening at the front and the body below
# the hem sit 3.5 cm inside it, so the vest's edges are real steps ----------------
def torso(p): return P.rowhull(p, R_TORSO, 'super', 2.3)
HEM, OW, VT = fy(492), .215, .035
def vest_region(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    return np.minimum(y - HEM, np.maximum(np.abs(x) - OW, -z - .05))
def vest(p): return np.minimum(torso(p), vest_region(p) * .6)
def body(p):
    y = p[..., 1]; inset = VT * np.clip((y - (HEM - .16)) / .1, 0, 1); return torso(p) - inset
# ---------------- arms: thick upper arm out and down from the vest's armhole, a mitten hand with three fingers and a thumb ----------------
def arm(p, sx):
    q = p * np.array((sx, 1, 1), F32)       # build the right-hand side (+x here) and mirror
    up = P.eprism(q, (.50, 1.43, -.13), (.80, 1.05, -.11), (.155, .15), (.13, .13), 8)
    palm = P.chambox(q, (.845, .955, -.11), (.12, .10, .145), 2.0, .03)
    hand = palm
    for z, l in ((-.225, .12), (-.11, .145), (.005, .12)):
        g = P.eprism(q, (.86, .96, z), (.875, .96 - l - .07, z + .01), (.06, .055), (.048, .045), 6, .025, np.pi / 6)
        hand = np.maximum(hand, g)
    th = P.eprism(q, (.74, .97, -.05), (.69, .845, .0), (.055, .055), (.042, .042), 6, .025, np.pi / 6)
    return up, np.maximum(hand, th)
# ---------------- legs: a thick stump and a broad foot pad with three fat toes fanning forward and out ----------------
LEG_X = .355
TOES = [(.24, .47, .155), (.55, .39, .16), (.82, .17, .15)]        # (|x| of the tip, z of the tip, root half width)
def leg(p, sx):
    q = p * np.array((sx, 1, 1), F32); y = p[..., 1]
    stump = P.eprism(q, (LEG_X, .60, -.03), (LEG_X, .10, .0), (.215, .26), (.175, .20), 8)
    pad = P.ellip(q, (LEG_X + .07, .05, .03), (.24, .12, .27))
    foot = pad
    for tx, tz, w in TOES:
        g = P.eprism(q, (LEG_X + .02, .09, .02), (tx, .045, tz), (w * .62, .085), (w * .42, .045), 6, .03, np.pi / 6, hint=(0, 1, 0))
        foot = np.maximum(foot, g)
    return np.minimum(stump, y), np.minimum(foot, y)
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
def push_out(fn, p, dirn, gap=.02, step=.004):
    p = np.array(p, F32); dirn = np.asarray(dirn, F32) / np.linalg.norm(dirn)
    for _ in range(400):
        if fn(p[None])[0] < -gap: break
        p = p + dirn * step
    return p
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F32)
# ---------------- rain hat: a faceted lathe in its own frame, tilted back (fitted by tools/hatfit.py -> out/hat.json) ----------------
HATP = json.load(open(V.D + 'out/hat.json'))['p'] if os.path.exists(V.D + 'out/hat.json') else \
    dict(cy=2.30, cz=-.12, tilt=.35, rx=.88, rz=.84, droop=.30, cr=.45, ch=.42)
HAT_N = 10
def hat_mesh(p=None, n=HAT_N):
    """returns (crown+brim mesh, band mesh) in model space. p = dict(cy, cz, tilt, rx, rz, droop, cr, ch)"""
    p = p or HATP
    rx, rz, dr, cr, ch = p['rx'], p['rz'], p['droop'], p['cr'], p['ch']; k = rz / rx
    th = .05       # brim thickness
    prof = [(-dr - th, rx), (-dr, rx), (-dr * .45, rx * .80), (0, cr * 1.05), (.012, cr), (ch * .55, cr * .97), (ch * .82, cr * .78), (ch * .96, cr * .40), (ch, 0)]
    cv, cf = P.lathe((0, 0, 0), (0, 1, 0), prof, n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    uv_, uf_ = P.lathe((0, 0, 0), (0, 1, 0), [(.0, cr * 1.0), (-dr * .45 - th, rx * .80), (-dr - th, rx)], n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    bv, bf = P.lathe((0, 0, 0), (0, 1, 0), [(.0, cr * 1.065), (ch * .30, cr * 1.03)], n, spin=np.pi / n, sx=1., sy=k, cap0=False, cap1=False, hint=(1, 0, 0))
    hv, hf = P.merge((cv, cf), (uv_, uf_))
    t = p['tilt']; c, s = np.cos(t), np.sin(t)
    Rx = np.array([[1, 0, 0], [0, c, s], [0, -s, c]], F32)       # tilt back: local +y leans towards -z, the front brim rises
    o = np.array((0, p['cy'], p['cz']), F32)
    return (hv @ Rx.T + o, hf), (bv @ Rx.T + o, bf)
def hat_clear(p):
    """positive below the hat's inside (crown cavity + drooping brim), so the head never pokes through the hat"""
    p_ = HATP; t = p_['tilt']; c, s_ = np.cos(t), np.sin(t)
    Rx = np.array([[1, 0, 0], [0, c, s_], [0, -s_, c]], F32); q = (p - np.array((0, p_['cy'], p_['cz']), F32)) @ Rx
    k = p_['rz'] / p_['rx']; r = np.sqrt(q[..., 0] ** 2 + (q[..., 2] / k) ** 2) / np.cos(np.pi / HAT_N)     # the facets' flats lie inside the circle
    hmax = np.interp(r, [0, p_['cr'] * .85, p_['cr'] * 1.0, p_['rx']], [p_['ch'] * .7, p_['ch'] * .5, -.01, -p_['droop'] - .01])
    return hmax - q[..., 1] - .045
def head_clip(p): return np.minimum(head_core(p), hat_clear(p))
# ---------------- fishing rod on his back: butt behind his left hip-back, tip up past his left shoulder (back + front + side views) ----------------
ROD_B = np.array((.22, fy(413), -.62), F32); ROD_T = np.array((1.0, 2.43, -.78), F32)
ROD_R0, ROD_R1 = .08, .068      # the drawn rod is ~25 px (0.14 m) across
WRAPS = [.92, .62, .32]          # cord wraps along the rod (fraction of its length), as drawn
def rod_mesh(rows=1):
    ax = ROD_T - ROD_B; L = float(np.linalg.norm(ax))
    r = lambda t: ROD_R0 + (ROD_R1 - ROD_R0) * t
    body = P.lathe(ROD_B, ax, [(0, 0)] + [(L * t, r(t)) for t in np.linspace(0, 1, rows + 1)] + [(L, 0)], 6, spin=0., hint=(0, 0, 1))
    wr = []
    for t in WRAPS:
        a, b = (t - .04) * L, (t + .04) * L
        wr.append(P.lathe(ROD_B, ax, [(a, r(t) - .004), (a, r(t) + .018), (b, r(t) + .018), (b, r(t) - .004)], 6, spin=0., cap0=False, cap1=False, hint=(0, 0, 1)))
    cap = P.lathe(ROD_B, ax, [(-.02, 0), (-.02, ROD_R0 * .9), (0, ROD_R0 + .012), (.07, ROD_R0 + .012), (.075, 0)], 6, spin=0., hint=(0, 0, 1))
    return body, P.merge(*wr), cap, L
def rod_point(t): return ROD_B + (ROD_T - ROD_B) * t
# line hangs from the top wrap; bobber and hook below it (front / back / side views)
LINE_T = .93
BOB_C = np.array((0, 1.80, 0), F32); BOB_R = .105
def line_bob():
    A = rod_point(LINE_T); A = A + np.array((0, -ROD_R1 - .01, 0), F32)
    c = np.array((A[0], BOB_C[1], A[2]), F32); top = c + (0, BOB_R + .045, 0)
    ln = P.lathe(top, A - top, [(0, .009), (float(np.linalg.norm(A - top)), .009)], 3, cap0=False, cap1=False)
    prof = [(-BOB_R, 0), (-BOB_R * .92, BOB_R * .42), (-BOB_R * .55, BOB_R * .86), (0, BOB_R), (BOB_R * .55, BOB_R * .86), (BOB_R * .92, BOB_R * .42), (BOB_R, 0)]
    bob = P.lathe(c, (0, 1, 0), prof, 7)
    stem = P.lathe(c + (0, BOB_R * .9, 0), (0, 1, 0), [(0, .022), (.06, .018), (.06, 0)], 5, cap0=False)
    # hook: swivel under the bobber, straight shank, then a J bend whose point turns up on his right side (-x, as drawn from the front)
    h0 = c + (.035, -BOB_R + .01, 0); hs = [h0, h0 + (0, -.08, 0), h0 + (0, -.30, 0)]
    R_, ctr = .05, h0 + (-.05, -.30, 0)
    for a in np.linspace(0, np.pi * 1.05, 5)[1:]: hs.append(ctr + (R_ * np.cos(a), -R_ * np.sin(a), 0))
    hs.append(hs[-1] + (0, .07, 0))
    ms = [P.lathe(hs[i], hs[i + 1] - hs[i], [(0, .017), (float(np.linalg.norm(hs[i + 1] - hs[i])), .017)], 4, cap0=i == 0, cap1=i == len(hs) - 2) for i in range(len(hs) - 1)]
    sw = P.lathe(h0 + (0, -.08, 0), (0, 1, 0), [(0, .0), (0, .03), (.06, .03), (.08, .0)], 4)
    return ln, P.merge(bob, stem), P.merge(sw, *ms), A, top
# ---------------- creel basket on his left hip (the lid with a brass stud faces out and a little forward) ----------------
BAG = dict(c=(.62, fy(491), .11), h=(.31, .23, .11), yaw=np.radians(60))
def bag_point(lx, ly, lz): return np.asarray(BAG['c'], F32) + rot_y(BAG['yaw']) @ np.array((lx, ly, lz), F32)
def basket():
    c = np.asarray(BAG['c'], F32); h = np.asarray(BAG['h'], F32); R = rot_y(BAG['yaw'])
    b = P.box(-h, h, shrink=(.015, .015)); b = (b[0] @ R.T + c, b[1])
    lid = P.box((-h[0] - .018, h[1] - .05, -h[2] - .018), (h[0] + .018, h[1] + .025, h[2] + .02), shrink=(.03, .03)); lid = (lid[0] @ R.T + c, lid[1])
    flap = P.box((-h[0] * .62, -h[1] * .05, h[2] - .005), (h[0] * .62, h[1] - .03, h[2] + .03)); flap = (flap[0] @ R.T + c, flap[1])
    return P.merge(b, lid, flap)
def stud(c, nrm, r=.035, hgt=.025, n=6):
    return P.lathe(c, nrm, [(0, r), (hgt * .5, r), (hgt, r * .55), (hgt * 1.15, 0)], n, cap0=False)
# ---------------- cross-body strap: right shoulder -> down the chest (buckle) -> basket; and down the back -> basket ----------------
STRAP_F = [(172, 350), (200, 373), (230, 395), (265, 421), (293, 443)]      # front view pixels
STRAP_B = [(2010, 342), (1960, 380), (1900, 421), (1868, 444)]             # back view pixels
def strap_pts():
    f = []
    for u, v in STRAP_F: x, y = fx(u), fy(v); f.append(push_out(torso, (x, y, 0), (0, 0, 1), .0) + (0, 0, .02))
    b = []
    for u, v in STRAP_B: x, y = bx(u), fy(v); b.append(push_out(torso, (x, y, 0), (0, 0, -1), .0) + (0, 0, -.02))
    top = push_out(torso, (-.44, 1.30, 0), (0, 1, 0), .0) + (0, .02, 0)
    pf = [bag_point(-BAG['h'][0] + .03, BAG['h'][1] + .02, .0)]; pb = [bag_point(BAG['h'][0] - .03, BAG['h'][1] + .02, .0)]
    return np.array(pb[::-1] + b[::-1] + [top] + f + pf, F32)
def strap():
    pts = strap_pts(); ms = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = b - a; L = float(np.linalg.norm(d)); u = d / L
        m = (a + b) / 2; nrm = np.array((m[0] * .3, 0, m[2]), F32) if abs(m[2]) > .15 else np.array((0, 1, 0), F32)
        nrm = nrm - u * (nrm @ u); nrm /= np.linalg.norm(nrm); s = np.cross(u, nrm)
        R = np.stack([s, u, nrm], 1); ms.append(P.obox_mesh(m, (.058, L / 2 + .015, .013), R, bottom=False))
    return P.merge(*ms)
# rig
PIV = {'body': (0, .55, 0), 'head': (0, 1.42, .0), 'hat': None, 'armL': (.53, 1.39, -.13), 'armR': (-.53, 1.39, -.13),
       'legL': (LEG_X, .55, 0), 'legR': (-LEG_X, .55, 0), 'bag': None, 'rod': None, 'line': None, 'bob': None}
if __name__ == '__main__':
    t0 = time.time(); out = {}; low = {}; pieces = {}; tot = 0
    def add(name, group, v, f, n, sub, kind):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.asarray(sub)
        pieces[name] = dict(group=group, kind=kind); tot += len(f)
        print('%-8s %-6s tris %7d' % (name, group, len(f)), np.round(v.min(0), 2), np.round(v.max(0), 2), round(time.time() - t0, 1), flush=True)
    def field(name, group, parts, lo, hi, h=H, sigma=.8):
        v, f, sub = mesh_fields(parts, lo, hi, h, sigma); add(name, group, v, f, vnormals(v, f), sub, 'field')
    def solid(name, group, lv, lf, sub, edge=.008, dense=None):
        low[name] = (lv.astype(F32), lf.astype(np.int32)); dv, df = dense if dense is not None else (lv, lf)
        v, f, n = P.densify(dv, df, edge); add(name, group, v, f, n, np.full(len(v), sub), 'exact')
    print('eye z', EYE_Z)
    field('head', 'head', [('head', head_clip), ('eye', eyes)], (-.80, 1.25, -.62), (.80, 2.62, .80))
    field('torso', 'body', [('body', body), ('vest', vest)], (-.82, .2, -.78), (.82, 1.56, .78))
    for nm, sx in (('armL', 1), ('armR', -1)):
        field(nm, nm, [('arm', lambda p, sx=sx: arm(p, sx)[0]), ('hand', lambda p, sx=sx: arm(p, sx)[1])],
              (min(sx * .34, sx * 1.08), .66, -.45), (max(sx * .34, sx * 1.08), 1.62, .2))
    for nm, sx in (('legL', 1), ('legR', -1)):
        field(nm, nm, [('leg', lambda p, sx=sx: leg(p, sx)[0]), ('foot', lambda p, sx=sx: leg(p, sx)[1])],
              (min(sx * .02, sx * 1.02), -.012, -.40), (max(sx * .02, sx * 1.02), .66, .66))
    (hv, hf), (bv, bf) = hat_mesh(); solid('hat', 'hat', hv, hf, 'hat', .009); solid('band', 'hat', bv, bf, 'band', .006)
    (rv, rf), (wv, wf), (cv, cf), RL = rod_mesh(); solid('rod', 'rod', rv, rf, 'rod', .007, dense=rod_mesh(24)[0]); solid('wraps', 'rod', wv, wf, 'cord', .004)
    solid('rodcap', 'rod', cv, cf, 'brass', .004)
    (lv, lf), (bbv, bbf), (hkv, hkf), LA, LTOP = line_bob()
    solid('line', 'line', lv, lf, 'line', .008); solid('bobber', 'bob', bbv, bbf, 'bobber', .005); solid('hook', 'bob', hkv, hkf, 'hook', .004)
    lv, lf = basket(); solid('bag', 'bag', lv, lf, 'bag', .007)
    lv, lf = stud(bag_point(0, BAG['h'][1] * .25, BAG['h'][2] + .03), rot_y(BAG['yaw']) @ np.array((0, 0, 1), F32), .04, .03); solid('bagstud', 'bag', lv, lf, 'brass', .004)
    lv, lf = strap(); solid('strap', 'body', lv, lf, 'strap', .009)
    # buckle on the chest strap (a brass square frame turned 45 degrees) and two brass vest buttons
    bc = push_out(torso, (fx(230), fy(395), 0), (0, 0, 1), .0) + (0, 0, .045)
    lv, lf = P.frame_mesh(bc, (0, .15, 1), (1, 1, 0), .19, .19, .045, .04); solid('buckle', 'body', lv, lf, 'brass', .004)
    ms = []
    for u, v in ((199, 410), (192, 456)):
        c = push_out(vest, (fx(u), fy(v), 0), (0, 0, 1), .0) + (0, 0, -.004); ms.append(stud(c, (-.25, 0, 1), .055, .035, 6))
    lv, lf = P.merge(*ms); solid('buttons', 'body', lv, lf, 'brass', .004)
    hc = np.array((0, HATP['cy'], HATP['cz']), F32)
    PIV.update(hat=tuple(hc.tolist()), bag=tuple(bag_point(0, BAG['h'][1], 0).tolist()), rod=tuple(rod_point(.12).tolist()),
               line=tuple(LA.tolist()), bob=tuple(LTOP.tolist()))
    np.savez(V.D + 'out/dense.npz', **out)
    np.savez(V.D + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump({'pieces': pieces, 'pivots': {k: [float(x) for x in v] for k, v in PIV.items()},
               'rod': {'b': ROD_B.tolist(), 't': ROD_T.tolist(), 'len': RL, 'lineAt': LA.tolist(), 'bobTop': LTOP.tolist()}},
              open(V.D + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t0, 1))
