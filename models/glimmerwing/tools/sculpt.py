# Dense glimmerwing sculpt.
#  body: implicit field fitted to the measured outlines (spread-view width, side-view front edge), marching cubes (~1M triangles)
#  fur shards, feet, antenna leaflets and the four wings: exact faceted solids, densely subdivided so the art can be painted onto them
# Wings are built in the SPREAD pose (as drawn in the bottom view), each in its own rigid part with a hinge pivot.
# Output: out/dense.npz (per part: v, f, n, s), out/low_exact.npz (exact low meshes of the faceted solids), out/rig.json
import numpy as np, json, sys, os, time, cv2
from skimage.measure import marching_cubes
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V
F32 = np.float32
P = json.load(open(V.ME + 'out/profiles.json'))
SUB = ['fur', 'shard', 'foot', 'stalk', 'leaf', 'wingF', 'wingB']

# ---------------- body field ----------------
fy = np.array(P['front']['y']); fxw = np.array(P['front']['xw'])
sy = np.array(P['side']['y']); szf = np.array(P['side']['zf'])
Y_DOME, Y_TOP, Y_BOT = 1.2, 1.31, .02
XW_D = float(np.interp(Y_DOME, fy, fxw)); ZF_D = float(np.interp(Y_DOME, sy, szf))
def prof(y):
    y = np.asarray(y, F32)
    dome = np.sqrt(np.clip(1 - ((y - Y_DOME) / (Y_TOP - Y_DOME)) ** 2, 0, 1))
    xw = np.where(y > Y_DOME, XW_D * dome, np.interp(y, fy, fxw))
    zf = np.where(y > Y_DOME, ZF_D * dome, np.interp(y, sy, szf))
    zb = .95 * np.where(y > Y_DOME, XW_D * dome, np.interp(y, fy, fxw)) + .03
    return np.maximum(xw, 1e-3), np.maximum(zf, 1e-3), np.maximum(zb, 1e-3)
MUZ_C = np.array([0, .755, .49], F32); MUZ_R = np.array([.085, .05, .075], F32)
def body(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    XW, ZF, ZB = prof(y); Zh = np.where(z > 0, ZF, ZB)
    rr = np.sqrt((x / XW) ** 2 + (z / Zh) ** 2); d = (1 - rr) * np.minimum(XW, Zh)
    d = np.minimum(np.minimum(d, y - Y_BOT), Y_TOP + .002 - y)
    q = (p - MUZ_C) / MUZ_R; dm = (1 - np.sqrt((q * q).sum(-1))) * MUZ_R[1]
    return np.maximum(d, dm)
def grad(fn, p, e=1e-3):
    p = np.asarray(p, F32); return np.array([(fn(p + e * np.eye(3, dtype=F32)[i]) - fn(p - e * np.eye(3, dtype=F32)[i])) / (2 * e) for i in range(3)], F32)
def surf(az, y, fn=None):
    """body surface point at height y in the direction az (degrees from +z toward +x), and its outward normal"""
    fn = fn or body; d = np.array([np.sin(np.radians(az)), 0, np.cos(np.radians(az))], F32)
    ts = np.arange(0, 1.2, .001); pts = np.array([0, y, 0], F32) + ts[:, None] * d; ins = fn(pts) > 0
    t = ts[np.nonzero(ins)[0].max()] if ins.any() else 0.; p = np.array([0, y, 0], F32) + t * d
    g = grad(fn, p); n = -g / max(np.linalg.norm(g), 1e-9); return p, n

def mesh_field(fn, lo, hi, h):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    f = np.empty(n, F32)
    for k in range(n[0]):
        Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1); f[k] = fn(Pp)[0]
    f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1
    v, fc, _, _ = marching_cubes(f, 0, spacing=(h, h, h)); del f
    v = (v + lo).astype(F32); fc = fc[:, ::-1].astype(np.int32)
    vol = np.einsum('ij,ij->i', v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    return v, fc
def smooth_normals(v, f, iters):
    import scipy.sparse as sp
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); N = len(v)
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2]]); j = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    A = sp.coo_matrix((np.ones(len(i), F32), (i, j)), shape=(N, N)).tocsr(); A = A + A.T; A.data[:] = 1; A = A + sp.identity(N, dtype=F32, format='csr')
    for _ in range(iters): n = A @ n; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n.astype(F32)
def orient(v, f, inside):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); cen = v[f].mean(1)
    bad = (n * (cen - inside)).sum(1) < 0; f = f.copy(); f[bad] = f[bad][:, ::-1]; return v, f
_GC = {}
def _grid(n):
    if n in _GC: return _GC[n]
    ii, jj = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); m = ii + jj <= n; ii = ii[m]; jj = jj[m]
    idx = -np.ones((n + 1, n + 1), np.int64); idx[ii, jj] = np.arange(len(ii))
    I, J = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); a = I + J <= n - 1; b = I + J <= n - 2
    t1 = np.stack([idx[I[a], J[a]], idx[I[a] + 1, J[a]], idx[I[a], J[a] + 1]], 1)
    t2 = np.stack([idx[I[b] + 1, J[b]], idx[I[b] + 1, J[b] + 1], idx[I[b], J[b] + 1]], 1)
    _GC[n] = (ii, jj, np.concatenate([t1, t2])); return _GC[n]
def densify(v, f, edge=.006):
    """split every triangle into an n x n grid of small ones (each face keeps its own vertices, so normals stay exactly flat)"""
    V_, F_, N_ = [], [], []; base = 0
    for a, b, c in f:
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n)
        pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= max(np.linalg.norm(nn), 1e-12)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32)
def merge(parts):
    vs, fs, b = [], [], 0
    for v, f in parts: vs.append(v); fs.append(f + b); b += len(v)
    return np.concatenate(vs).astype(F32), np.concatenate(fs).astype(np.int32)

# ---------------- fur shards: leaf-shaped faceted pyramids (kite base on the fur, a raised midrib), pointing down and out ----------------
def shard(root, tip, nrm, width, ridge=None, sink=.03):
    root = np.asarray(root, F32); tip = np.asarray(tip, F32); nrm = np.asarray(nrm, F32); nrm = nrm / np.linalg.norm(nrm)
    ax = tip - root; L = np.linalg.norm(ax); ax /= L; side = np.cross(nrm, ax); side /= max(np.linalg.norm(side), 1e-9)
    up = np.cross(ax, side); ridge = .22 * width if ridge is None else ridge
    R0 = root - ax * sink - up * .02; M = root + ax * L * .42
    v = np.array([R0, M - side * width / 2, M + side * width / 2, tip, M + up * ridge], F32)
    f = np.array([(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2), (0, 2, 1), (1, 2, 3)], np.int32)
    return orient(v, f, v.mean(0) - up * .002)
def tip_from(root, nrm, L, out_deg):
    """tip of a shard rooted at root: downhill along the fur, tilted out_deg away from it"""
    dn = np.array([0, -1, 0], F32); t = dn - nrm * (dn @ nrm)
    t = t / np.linalg.norm(t) if np.linalg.norm(t) > 1e-3 else np.array([0, 0, 1], F32)
    a = np.radians(out_deg); d = t * np.cos(a) + nrm * np.sin(a); return root + d * L
def peaks(y, raw, base, prom=.012, gap=.045):
    e = np.asarray(raw) - np.asarray(base); out = []
    for i in range(2, len(e) - 2):
        if e[i] > prom and e[i] >= e[max(0, i - 6):i + 7].max():
            if not out or y[i] - out[-1][0] > gap: out.append((y[i], raw[i], e[i]))
    return out
def shard_list():
    S = []   # (name, root, tip, normal, width)
    # 1) rim shards: the jagged fur tips of the spread view's outline (mirrored left/right) and the side view's front edge
    fr = np.array(P['front']['raw']); fb = np.array(P['front']['xw'])
    for k, (yp, w, e) in enumerate(peaks(fy, fr, fb)):
        if yp > 1.24 or yp < .06: continue
        for sx, nm in ((1, 'L'), (-1, 'R')):
            p, n = surf(90 * sx, min(yp + .055, 1.22)); tip = np.array([sx * w, yp, 0], F32)
            S.append(('r%s%d' % (nm, k), p, tip, n, .1 + .4 * e))
    sr = np.array(P['side']['raw']); sb = np.array(P['side']['zf'])
    for k, (yp, z, e) in enumerate(peaks(sy, sr, sb)):
        if .58 < yp < 1.1 or yp < .06 or yp > 1.24: continue      # the face has no shards
        p, n = surf(0, min(yp + .055, 1.22)); S.append(('f%d' % k, p, np.array([0, yp, z], F32), n, .1 + .4 * e))
    # 2) rings: the collar ruff, the belly row, the head-top tufts and the back (seen when the wings open)
    rings = [('c', .63, range(-112, 113, 28), .2, 28, .14), ('b', .40, range(-140, 141, 35), .18, 22, .13),
             ('k', .97, range(125, 236, 37), .2, 20, .14), ('m', .66, range(140, 221, 40), .2, 20, .14), ('n', .3, range(160, 201, 40), .18, 20, .13),
             ('h', 1.2, list(range(-150, -59, 45)) + list(range(60, 151, 45)) + [180], .17, 35, .12)]
    for nm, y, azs, L, out, w in rings:
        for az in azs:
            p, n = surf(az, y); S.append(('%s%d' % (nm, az), p, tip_from(p, n, L, out), n, w))
    # 3) the crest tuft on top of the head (one up, two to the sides, one back)
    for nm, (tx, ty, tz) in (('t0', (0, 1.40, .04)), ('tL', (.09, 1.36, .0)), ('tR', (-.09, 1.36, .0)), ('tB', (0, 1.35, -.1))):
        p, n = surf({'t0': 0, 'tL': 90, 'tR': -90, 'tB': 180}[nm], 1.28)
        S.append((nm, p * np.array([.5, 1, .5], F32), np.array([tx, ty, tz], F32), np.array([0, 0, 1], F32), .1))
    return S

# ---------------- feet: three pairs of short faceted seed shapes, pointing down and forward ----------------
FEET = [('0', .19, .20), ('1', .17, -.02), ('2', .16, -.33)]
def foot(sx, z, x):
    top = np.array([sx * x, .2, z - .05], F32); bot = np.array([sx * x, 0.0, z + .07], F32); ax = bot - top; L = np.linalg.norm(ax); ax /= L
    e1 = np.cross(ax, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); mid = top + ax * L * .55; r = .085
    ring = [mid + r * (np.cos(2 * np.pi * k / 5 + .3) * e1 + np.sin(2 * np.pi * k / 5 + .3) * e2) for k in range(5)]
    v = np.array(ring + [top, bot], F32); f = []
    for k in range(5): f += [(k, (k + 1) % 5, 5), (k, 6, (k + 1) % 5)]
    v, f = orient(v, np.array(f, np.int32), mid); v[:, 1] = np.maximum(v[:, 1], 0); return v, f

# ---------------- antennae: a brown stalk with a fan of golden leaflets ----------------
ANT0 = dict(base=[.12, 1.22, .14], end=[.34, 1.47, .0], alpha=40., phi0=100., phi1=12., L0=.2, L1=.38, wr=.26, n=9)
def ant_params():
    fp = V.ME + 'out/antenna.json'
    return dict(ANT0, **json.load(open(fp))) if os.path.exists(fp) else dict(ANT0)
def ant_parts(sx, prm):
    """list of (name, v, f, sub) for one antenna; sx=+1 the creature's left"""
    B = np.array(prm['base'], F32) * [sx, 1, 1]; E = np.array(prm['end'], F32) * [sx, 1, 1]; a = np.radians(prm['alpha'])
    D = np.array([sx * np.cos(a), 0, -np.sin(a)], F32); up = np.array([0, 1, 0], F32); nf = np.cross(D, up); nf /= np.linalg.norm(nf)
    out = []
    # stalk: a thin four-sided beam, base sunk in the head
    ax = E - B; L = np.linalg.norm(ax); u = ax / L; e1 = np.cross(u, [0, 0, 1]); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1)
    w0, w1 = .028, .012; A0 = B - u * .06
    vs = [A0 + w0 * (s1 * e1 + s2 * e2) for s1, s2 in ((1, 1), (-1, 1), (-1, -1), (1, -1))] + [E + w1 * (s1 * e1 + s2 * e2) for s1, s2 in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    f = []
    for i in range(4): j = (i + 1) % 4; f += [(i, j, 4 + j), (i, 4 + j, 4 + i)]
    v, f = orient(np.array(vs, F32), np.array(f, np.int32), (A0 + E) / 2); out.append(('stalk', v, f, 'stalk'))
    n = int(prm['n'])
    for k in range(n):
        t = k / (n - 1); r = B + ax * (.18 + .82 * t); phi = np.radians(prm['phi0'] + (prm['phi1'] - prm['phi0']) * t)
        d = np.cos(phi) * D + np.sin(phi) * up; d /= np.linalg.norm(d); Lk = prm['L0'] + (prm['L1'] - prm['L0']) * t
        wd = np.cross(nf, d); wd /= np.linalg.norm(wd); wk = Lk * prm['wr']
        tip = r + d * Lk; M = r + d * Lk * .45; fold = nf * wk * .18
        v = np.array([r, M - wd * wk / 2 - fold, M + wd * wk / 2 - fold, tip], F32)
        ff = np.array([(0, 1, 3), (0, 3, 2)], np.int32)          # two-sided leaf, folded along its midrib: front pair faces +nf
        if np.cross(v[1] - v[0], v[3] - v[0]) @ nf < 0: ff = ff[:, ::-1].copy()
        f = np.vstack([ff, ff[:, ::-1]])
        out.append(('leaf%d' % k, v, f, 'leaf'))
    return B, out

# ---------------- wings: outlines from the spread view, gem-faceted plates, spread pose ----------------
WZ = -.30                                         # plane of the spread wings (behind the body)
HINGE = {'U': np.array([.25, .95, WZ], F32), 'L': np.array([.25, .48, WZ], F32)}
SPLIT = [(180, 800), (300, 800), (396, 806), (527, 762), (640, 735), (764, 715)]   # upper / lower wing boundary, image-left side
def wing_masks():
    rgb, fg, bg, C = V.sheet()
    reg = V.region(fg, V.P_REG); wing = reg & ndi.binary_dilation(C['wing'], iterations=6)
    # the body in the spread view: everything that is not wing in the central columns (rows from measure.py)
    body_m = np.zeros_like(fg)
    for v in range(540, 976):
        row = reg[v] & ~C['wing'][v]; a = b = int(V.P_CX)
        if not row[a]: continue
        while a > 0 and (row[a - 1] or row[a - 2]): a -= 1
        while b < row.size - 1 and (row[b + 1] or row[b + 2]): b += 1
        body_m[v, a:b + 1] = True
    wing &= ~body_m; wing = ndi.binary_fill_holes(ndi.binary_closing(wing, iterations=2))
    Hh, Wd = fg.shape; vv, uu = np.mgrid[0:Hh, 0:Wd]
    sp = np.array(SPLIT, float); ul = np.abs(uu - V.P_CX); split_v = np.interp(V.P_CX - ul, sp[:, 0], sp[:, 1])
    upper = wing & (vv < split_v); lower = wing & (vv >= split_v)
    return upper, lower, body_m
def wing_outline(mask, body_m, hinge, sx, nkeep=14):
    """mirror-averaged outline of one wing (model x,y, counter-clockwise, even vertex count), the hidden root closed through the hinge"""
    H, Wd = mask.shape; m = mask.astype(np.float32); cx = int(round(V.P_CX))
    mir = m[:, np.clip(2 * cx - np.arange(Wd), 0, Wd - 1)]
    sym = (cv2.GaussianBlur(m, (0, 0), 1.5) + cv2.GaussianBlur(mir, (0, 0), 1.5)) / 2 > .5
    side = (np.arange(Wd) > cx) if sx > 0 else (np.arange(Wd) < cx); sym &= side[None]
    bm = body_m | body_m[:, np.clip(2 * cx - np.arange(Wd), 0, Wd - 1)]
    hu = V.P_CX + hinge[0] * sx * V.SP; hv = V.P_G - hinge[1] * V.SP
    near = sym & ndi.binary_dilation(bm, iterations=6)
    ys, xs = np.nonzero(near); pts = np.vstack([np.stack([xs, ys], 1), [[hu, hv - 40], [hu, hv + 40], [hu, hv]]]).astype(np.int32)
    hull = cv2.convexHull(pts); fill = np.zeros(sym.shape, np.uint8); cv2.fillPoly(fill, [hull], 1); sym |= fill.astype(bool)
    cs, _ = cv2.findContours(sym.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    eps = 1.0
    while True:
        ap = cv2.approxPolyDP(c, eps, True)[:, 0].astype(np.float32)
        if len(ap) <= nkeep: break
        eps *= 1.1
    if len(ap) % 2:   # even count: split the longest edge
        e = np.linalg.norm(np.roll(ap, -1, 0) - ap, axis=1); i = int(np.argmax(e)); ap = np.insert(ap, i + 1, (ap[i] + ap[(i + 1) % len(ap)]) / 2, 0)
    xy = np.stack([(ap[:, 0] - V.P_CX) / V.SP, (V.P_G - ap[:, 1]) / V.SP], 1).astype(F32)
    a = .5 * np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1])
    if a < 0: xy = xy[::-1].copy()
    return xy, sym
def poly_centroid(xy):
    x, y = xy[:, 0], xy[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1); cr = x * y1 - x1 * y; A = cr.sum() / 2
    return np.array([((x + x1) * cr).sum() / (6 * A), ((y + y1) * cr).sum() / (6 * A)], F32)
def wing_plate(xy, hf=.05, hb=.03, seed=0):
    """gem plate: outline ring (thin edge), inner ring raised, centre raised more; front faces +z. vertices in model space (spread pose)"""
    N = len(xy); c = poly_centroid(xy); rng = np.random.default_rng(seed)
    inner = [c + (.5 + .08 * rng.standard_normal()) * (xy[i] - c) for i in range(0, N, 2)]; K = len(inner)
    hi = hf * (.55 + .15 * rng.standard_normal(K)); hbi = hb * (.55 + .1 * rng.standard_normal(K))
    P3 = lambda p, z: [p[0], p[1], WZ + z]
    v = [P3(p, 0) for p in xy] + [P3(q, h) for q, h in zip(inner, hi)] + [P3(c, hf)] + [P3(q, -h) for q, h in zip(inner, hbi)] + [P3(c, -hb)]
    v = np.array(v, F32); o = N; cf = N + K; ob = N + K + 1; cb = N + 2 * K + 1
    ff = []
    for k in range(K):
        i0 = 2 * k; i1 = i0 + 1; i2 = (i0 + 2) % N; k1 = (k + 1) % K
        ff += [(i0, i1, o + k), (i1, o + k1, o + k), (i1, i2, o + k1), (o + k, o + k1, cf)]
    ff = np.array(ff, np.int32)
    back = lambda a: a if a < N else (cb if a == cf else a - o + ob)
    fb = np.vectorize(back)(ff).astype(np.int32)
    # front faces must face +z, back faces -z
    nfz = np.cross(v[ff[:, 1]] - v[ff[:, 0]], v[ff[:, 2]] - v[ff[:, 0]])[:, 2]; ff[nfz < 0] = ff[nfz < 0][:, ::-1]
    nbz = np.cross(v[fb[:, 1]] - v[fb[:, 0]], v[fb[:, 2]] - v[fb[:, 0]])[:, 2]; fb[nbz > 0] = fb[nbz > 0][:, ::-1]
    return v, ff, fb
def wing_list():
    upper, lower, body_m = wing_masks(); out = []
    for nm, m, hg, hf, hb in (('U', upper, HINGE['U'], .055, .03), ('L', lower, HINGE['L'], .045, .025)):
        for sx, S in ((1, 'L'), (-1, 'R')):
            xy, sym = wing_outline(m, body_m, hg, sx, 14 if nm == 'U' else 12)
            v, ff, fb = wing_plate(xy, hf, hb, seed=(nm == 'U') * 2 + (sx > 0))
            out.append(('w' + nm + S, v, ff, fb, hg * np.array([sx, 1, 1], F32)))
    return out

def main():
    t = time.time(); out = {}; rig = {'parts': {}, 'pivots': {}, 'groups': {}, 'sub': SUB}; tot = 0; low = {}
    def add(name, group, v, f, n, sub):
        nonlocal tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.full(len(v), SUB.index(sub), np.uint8)
        rig['parts'][name] = group; tot += len(f)
    v, f = mesh_field(body, (-.68, Y_BOT - .01, -.66), (.68, Y_TOP + .01, .68), .0040); add('body', 'body', v, f, smooth_normals(v, f, 3), 'fur')
    print('body field tris', len(f), round(time.time() - t, 1), flush=True)
    # shards (one part: all shards share the body group)
    sl = shard_list(); parts = []
    for nm, r, tip, n, w in sl: parts.append(shard(r, tip, n, w))
    lv, lf = merge(parts); low['shards'] = (lv, lf); v, f, n = densify(lv, lf, .006); add('shards', 'body', v, f, n, 'shard')
    print('shards', len(sl), 'dense tris', len(f), flush=True)
    parts = [foot(sx, z, x) for nm, x, z in FEET for sx in (1, -1)]
    lv, lf = merge(parts); low['feet'] = (lv, lf); v, f, n = densify(lv, lf, .005); add('feet', 'body', v, f, n, 'foot')
    prm = ant_params()
    for sx, S in ((1, 'L'), (-1, 'R')):
        B, parts = ant_parts(sx, prm); g = 'ant' + S; rig['pivots'][g] = B.round(4).tolist(); rig['groups'][g] = 'body'
        st = [(v, f) for nm, v, f, sub in parts if sub == 'stalk']; lv_ = [(v, f) for nm, v, f, sub in parts if sub == 'leaf']
        for nm2, pl, sub in (('st' + S, st, 'stalk'), ('lf' + S, lv_, 'leaf')):
            lv, lf = merge(pl); low[nm2] = (lv, lf); v, f, n = densify(lv, lf, .012 if sub == 'stalk' else .008); add(nm2, g, v, f, n, sub)
    for nm, v0, ff, fb, hg in wing_list():
        rig['pivots'][nm] = hg.round(4).tolist(); rig['groups'][nm] = 'body'
        for nm2, fc, sub in ((nm + 'F', ff, 'wingF'), (nm + 'B', fb, 'wingB')):
            low[nm2] = (v0, fc); v, f, n = densify(v0, fc, .0085); add(nm2, nm, v, f, n, sub)
    rig['pivots']['body'] = [0, .6, 0]
    for k, g in rig['parts'].items(): print('%-8s %-6s tris %8d' % (k, g, int(len(out[k + '_f']))))
    np.savez(V.ME + 'out/dense.npz', **out)
    np.savez(V.ME + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, round(time.time() - t, 1))
if __name__ == '__main__': main()
