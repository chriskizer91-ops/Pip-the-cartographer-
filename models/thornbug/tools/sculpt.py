# Dense thornbug sculpt. Shell, belly, head and mandibles are implicit fields fitted to the measured outlines (marching cubes);
# spikes and the blocky legs are exact faceted solids, densely subdivided so the art can be painted onto them.
# Output: out/dense.npz with, per part: v, f, n (normals), s (sub-label); plus out/rig.json (parts, groups, pivots).
import numpy as np, json, sys, os, time
from skimage.measure import marching_cubes
sys.path.insert(0, os.path.dirname(__file__))
import views as V
F32 = np.float32
P = json.load(open(V.ME + 'out/profiles.json'))
SUB = ['shell', 'spike', 'belly', 'head', 'mand', 'knob', 'upper', 'lower']

# ---------------- shell: the top view's plan, scaled at every height to the front view's width and the side view's length ----------------
fy = np.array(P['front']['y']); fxw = np.array(P['front']['xw'])
sy = np.array(P['side']['y']); szf = np.array(P['side']['zf']); szb = np.array(P['side']['zb'])
pth = np.array(P['top']['th']); pr = np.array(P['top']['r'])
ZLEN = (V.T_V1 - V.T_V0) / 2 / V.T_HW          # plan half-length in plan units
Y_TOP = min(fy.max(), sy.max())
def lip(x, z):
    """height of the shell's bottom edge: level at the sides, arched up over the head at the front"""
    a = np.clip((z - .55) / .5, 0, 1); b = np.clip((np.abs(x) - .15) / .43, 0, 1); b = b * b * (3 - 2 * b)
    return .59 + .155 * a * (1 - b)
def shell(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    XW = np.maximum(np.interp(y, fy, fxw), 1e-3); ZF = np.interp(y, sy, szf); ZB = np.interp(y, sy, szb)
    zc = (ZF + ZB) / 2; zh = np.maximum((ZF - ZB) / 2, 1e-3)
    xp = x / XW; zp = (z - zc) / zh * ZLEN
    th = np.degrees(np.arctan2(-zp, xp)); th = np.where(th < -90, th + 360, th)
    R = np.interp(th, pth, pr); rr = np.hypot(xp, zp)
    d = (R - rr) * np.minimum(XW, zh)
    return np.minimum(np.minimum(d, y - lip(x, z)), Y_TOP - y)
# ---------------- belly: olive under-hull ----------------
BELLY_C = (0, .62, -.2); BELLY_R = (.88, .39, .82)
def belly(p):
    q = (p - np.array(BELLY_C, F32)) / np.array(BELLY_R, F32); e = (np.abs(q[..., 0]) ** 2.4 + np.abs(q[..., 2]) ** 2.4) ** (1 / 2.4)
    e = np.sqrt(e ** 2 + q[..., 1] ** 2)
    return np.minimum((1 - e) * BELLY_R[1], .68 - p[..., 1])
# ---------------- head (under the front lip) and the two mandibles ----------------
HEAD_C = (0, .45, .74); HEAD_R = (.385, .25, .30)
def head(p):
    q = (p - np.array(HEAD_C, F32)) / np.array(HEAD_R, F32); return (1 - np.sqrt((q * q).sum(-1))) * HEAD_R[1]
def rcone(p, a, b, r1, r2):
    a = np.asarray(a, F32); b = np.asarray(b, F32); ba = b - a; L = np.linalg.norm(ba); u = ba / L
    pa = p - a; t = np.clip(pa @ u / L, 0, 1); r = r1 + (r2 - r1) * t
    return r - np.sqrt(((pa - t[..., None] * ba) ** 2).sum(-1))
def mand_pts(sx):
    return [(sx * .205, .40, .93), (sx * .225, .32, 1.0), (sx * .215, .25, 1.04), (sx * .17, .19, 1.06)]
MAND_R = [.052, .045, .03, .014, .002]
def mand(p, sx):
    pts = mand_pts(sx); out = None
    for i in range(3):
        d = rcone(p, pts[i], pts[i + 1], MAND_R[i], MAND_R[i + 1]); out = d if out is None else np.maximum(out, d)
    return out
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

# ---------------- exact faceted solids ----------------
def box(a, b, w1, w2, w1b=None, w2b=None, caps=(False, True), up=(0, 1, 0)):
    """four-sided beam from a to b; cross-section w1 x w2 at a, w1b x w2b at b; caps = (cap at a, cap at b)"""
    a = np.asarray(a, F32); b = np.asarray(b, F32); u = b - a; u /= np.linalg.norm(u)
    e1 = np.cross(u, up); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-4 else np.array([1, 0, 0], F32); e2 = np.cross(e1, u)
    w1b = w1 if w1b is None else w1b; w2b = w2 if w2b is None else w2b
    c = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    v = [a + e1 * s1 * w1 / 2 + e2 * s2 * w2 / 2 for s1, s2 in c] + [b + e1 * s1 * w1b / 2 + e2 * s2 * w2b / 2 for s1, s2 in c]
    f = []
    for i in range(4):
        j = (i + 1) % 4; f += [(i, j, 4 + j), (i, 4 + j, 4 + i)]
    if caps[0]: f += [(0, 2, 1), (0, 3, 2)]
    if caps[1]: f += [(4, 5, 6), (4, 6, 7)]
    return orient(np.array(v, F32), np.array(f, np.int32), (a + b) / 2)
def pyramid(base, axis, r, h, n=5, spin=0.):
    axis = np.asarray(axis, F32); axis /= np.linalg.norm(axis); e1 = np.cross(axis, (0, 1, 0)) if abs(axis[1]) < .95 else np.cross(axis, (1, 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
    ring = [base + r * (np.cos(spin + 2 * np.pi * k / n) * e1 + np.sin(spin + 2 * np.pi * k / n) * e2) for k in range(n)]
    v = np.array(ring + [base + axis * h], F32); f = [(k, (k + 1) % n, n) for k in range(n)]
    return orient(v, np.array(f, np.int32), base + axis * h * .3)
def knob(c, r, rot):
    """chunky faceted ball: an icosahedron"""
    t = (1 + 5 ** .5) / 2
    v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], F32)
    v = v / np.linalg.norm(v[0]) * r
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)], np.int32)
    v = v @ rot.T + np.asarray(c, F32); return orient(v, f, np.asarray(c, F32))
def orient(v, f, inside):
    """make every face point away from an interior point"""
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
def densify(v, f, edge=.007):
    """split every triangle into an n x n grid of small ones (each face keeps its own vertices, so normals stay exactly flat)"""
    V_, F_, N_ = [], [], []; base = 0
    for a, b, c in f:
        A, B, Cc = v[a], v[b], v[c]; L = max(np.linalg.norm(B - A), np.linalg.norm(Cc - B), np.linalg.norm(A - Cc)); n = max(1, int(np.ceil(L / edge)))
        ii, jj, tris = _grid(n)
        pts = A + (B - A) * (ii / n)[:, None] + (Cc - A) * (jj / n)[:, None]
        nn = np.cross(B - A, Cc - A); nn /= np.linalg.norm(nn)
        V_.append(pts); F_.append(np.array(tris) + base); N_.append(np.repeat(nn[None], len(pts), 0)); base += len(pts)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32), np.concatenate(N_).astype(F32)

# ---------------- spikes: 15, placed on the shell along rays from a point inside the dome (azimuth from +z toward +x, elevation) ----------------
SP_O = np.array([0, .6, 0], F32)
SPIKES = [('B', 180, 83, 1.15), ('C', 0, 37, 1.0), ('A', 180, 24, 1.0)]
for nm, az, el in [('1', 142, 49), ('2', 104, 44), ('3', 71, 17), ('5', 116, 17), ('4', 36, 16), ('6', 42, 52)]:
    SPIKES += [('R' + nm, az, el, 1.0), ('L' + nm, -az, el, 1.0)]
SP_R, SP_H = .135, .25
def place_spike(az, el):
    d = np.array([np.cos(np.radians(el)) * np.sin(np.radians(az)), np.sin(np.radians(el)), np.cos(np.radians(el)) * np.cos(np.radians(az))], F32)
    ts = np.arange(0, 2.5, .002); pts = SP_O + ts[:, None] * d; inside = shell(pts) > 0
    t = ts[np.nonzero(inside)[0].max()]; p = SP_O + t * d
    e = 1e-3; g = np.array([(shell(p + e * np.eye(3, dtype=F32)[i]) - shell(p - e * np.eye(3, dtype=F32)[i])) / (2 * e) for i in range(3)], F32)
    nrm = -g / np.linalg.norm(g); ax = nrm * .6 + d * .4; ax /= np.linalg.norm(ax)
    return p, ax

def spike_mesh(prm, mirror=False):
    """prm = azimuth, elevation, lean along azimuth, lean along elevation, size"""
    az, el, da, de, s = prm
    if mirror: az = -az; da = -da
    p, ax0 = place_spike(az, el)
    a = np.radians(az); e_az = np.array([np.cos(a), 0, -np.sin(a)], F32); e_el = np.cross(ax0, e_az); e_el /= np.linalg.norm(e_el)
    ax = ax0 + da * e_az + de * e_el; ax /= np.linalg.norm(ax)
    return pyramid(p - ax * .05, ax, SP_R * s, (SP_H + .05) * s, 5, spin=np.radians(az) * .5), p
def spike_list():
    """(name, params): fitted ones from out/spikes.json when present"""
    fp = V.ME + 'out/spikes.json'
    if os.path.exists(fp):
        out = []
        for nm, *prm in json.load(open(fp)):
            out.append((nm, prm, False))
            if nm.startswith('R'): out.append(('L' + nm[1:], prm, True))
        return out
    return [(nm, [az, el, 0, 0, sc], False) for nm, az, el, sc in SPIKES]

# ---------------- legs (creature's left = +x; mirrored for the right) ----------------
LEGS = {'0': ((.57, .46, .43), (.88, .31, .70), (.87, 0, .73)),       # front
        '1': ((.84, .46, -.14), (1.19, .31, -.27), (1.19, 0, -.27)),   # middle
        '2': ((.67, .46, -.65), (.95, .31, -.90), (.95, 0, -.95))}     # rear
KNOB_R = .118; UP_W = .13; LO_W = (.17, .16, .19, .18)
def leg_parts(sx, k):
    hip, knee, foot = [np.array((sx * p[0], p[1], p[2]), F32) for p in LEGS[k]]
    # knob turned so a flat face points along the leg
    rng = np.random.default_rng(int(k) * 2 + (sx > 0)); q = np.linalg.qr(rng.normal(size=(3, 3)))[0].astype(F32)
    kn = knob(hip, KNOB_R, q)
    top = knee + np.array([0, .035, 0], F32)
    up = box(hip, knee + (knee - hip) / np.linalg.norm(knee - hip) * .04, UP_W, UP_W, caps=(False, True))
    lo = box(top, foot, LO_W[0], LO_W[1], LO_W[2], LO_W[3], caps=(True, True), up=(0, 0, 1))
    lo[0][4:, 1] = 0.     # flat sole on the ground
    return hip, top, kn, up, lo

def main():
    t = time.time(); out = {}; rig = {'parts': {}, 'pivots': {}, 'groups': {}}; tot = 0
    def add(name, group, v, f, n, sub):
        nonlocal tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; out[name + '_s'] = np.full(len(v), SUB.index(sub), np.uint8)
        rig['parts'][name] = group; tot += len(f)
        print('%-8s %-6s tris %8d  bbox %s %s  %.1fs' % (name, group, len(f), v.min(0).round(3), v.max(0).round(3), time.time() - t), flush=True)
    H = .0058
    v, f = mesh_field(shell, (-1.1, .55, -1.14), (1.1, Y_TOP + .02, 1.16), H); add('shell', 'body', v, f, smooth_normals(v, f, 3), 'shell')
    v, f = mesh_field(belly, (-.92, .17, -1.06), (.92, .74, .66), .0065); add('belly', 'body', v, f, smooth_normals(v, f, 3), 'belly')
    v, f = mesh_field(head, (-.42, .17, .42), (.42, .73, 1.07), .0045); add('head', 'head', v, f, smooth_normals(v, f, 3), 'head')
    for S, sx in (('L', 1), ('R', -1)):      # L/R = the creature's own left (+x) and right
        v, f = mesh_field(lambda p, sx=sx: mand(p, sx), (min(sx * .3, sx * .1), .13, .86), (max(sx * .3, sx * .1), .47, 1.1), .0036)
        add('mand' + S, 'head', v, f, smooth_normals(v, f, 2), 'mand')
    low = {}   # exact low meshes for the faceted solids
    for nm, prm, mir in spike_list():
        (lv, lf), _ = spike_mesh(prm, mir)
        low['sp' + nm] = (lv, lf); v, f, n = densify(lv, lf); add('sp' + nm, 'body', v, f, n, 'spike')
    for S, sx in (('L', 1), ('R', -1)):
        for k in LEGS:
            hip, top, kn, up, lo = leg_parts(sx, k); g = 'hip' + S + k; gs = 'shin' + S + k
            rig['pivots'][g] = hip.round(4).tolist(); rig['pivots'][gs] = top.round(4).tolist(); rig['groups'][gs] = g
            for nm, (lv, lf), sub, grp in (('kn' + S + k, kn, 'knob', g), ('up' + S + k, up, 'upper', g), ('lo' + S + k, lo, 'lower', gs)):
                low[nm] = (lv, lf); v, f, n = densify(lv, lf); add(nm, grp, v, f, n, sub)
    rig['pivots']['body'] = [0, .6, 0]; rig['pivots']['head'] = [0, .5, .62]; rig['groups']['head'] = 'body'
    for g in list(rig['pivots']):
        if g.startswith('hip'): rig['groups'][g] = 'body'
    np.savez(V.ME + 'out/dense.npz', **out)
    np.savez(V.ME + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    rig['sub'] = SUB; rig['spikes'] = [s[0] for s in SPIKES]
    json.dump(rig, open(V.ME + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, round(time.time() - t, 1))
if __name__ == '__main__': main()
