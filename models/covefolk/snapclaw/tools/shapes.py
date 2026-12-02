# Snapclaw shapes: exact low faceted solids (the game shapes), all in the model frame (base y = 0, faces +z, crab's left = +x).
import numpy as np
from scipy.spatial import ConvexHull
F32 = np.float32
# ---------------- shell: a sandstone block = a general six-sided box (top and bottom rectangles may differ), every corner cut off,
# every face centre pushed out a little (so each face breaks into the drawn triangle facets); the convex hull of those points.
SHELL0 = dict(hwT=.55, hwB=.6, zfT=.42, zbT=-.53, zfB=.55, zbB=-.55, yT=1.38, ybF=.6, ybB=.36, c=.18, bF=.03, bB=.03, bS=.03, bT=.03, bD=.0,
              yM=.95, zM=.6, hwM=.5, cT=1., yN=.9, zN=-.55, hwN=.5)
# yM, zM, hwM: a ridge across the front face at height yM (the side drawing's front leans back above it and in below it);
# yN, zN, hwN: the same across the back; cT: how much bigger the top corners are cut than the bottom ones (the slanted top facets)
def shell_pts(q):
    T = [(sx * q['hwT'], q['yT'], z) for z in (q['zfT'], q['zbT']) for sx in (-1, 1)]
    B = [(sx * q['hwB'], q['ybF'] if z > 0 else q['ybB'], z) for z in (q['zfB'], q['zbB']) for sx in (-1, 1)]
    C = np.array(T + B, np.float64)          # 0..3 top (front L, front R, back L, back R), 4..7 bottom
    E = [(0, 1), (2, 3), (0, 2), (1, 3), (4, 5), (6, 7), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    nb = {i: [] for i in range(8)}
    for a, b in E: nb[a].append(b); nb[b].append(a)
    P = []
    for i in range(8):
        cc = q['c'] * (q.get('cT', 1.) if i < 4 else 1.)
        for j in nb[i]: P.append(C[i] + (C[j] - C[i]) * cc * (.5 if (i < 4) != (j < 4) else 1.) * .5)
    if 'yM' in q:
        for sx in (-1, 1): P.append((sx * q['hwM'], q['yM'], q['zM'])); P.append((sx * q['hwN'], q['yN'], q['zN']))
    P = np.array(P)
    # face centres, pushed out along the face normal
    faces = {'F': [0, 1, 5, 4], 'B': [2, 3, 7, 6], 'L': [0, 2, 6, 4], 'R': [1, 3, 7, 5], 'T': [0, 1, 3, 2], 'D': [4, 5, 7, 6]}
    cen = C.mean(0); out = [P]
    for k, ids in faces.items():
        fc = C[ids].mean(0); a, b, d = C[ids[0]], C[ids[1]], C[ids[2]]; n = np.cross(b - a, d - a); n /= np.linalg.norm(n)
        if n @ (fc - cen) < 0: n = -n
        bk = {'F': 'bF', 'B': 'bB', 'L': 'bS', 'R': 'bS', 'T': 'bT', 'D': 'bD'}[k]
        out.append((fc + n * q[bk])[None])
    return np.vstack(out)
def hull(P):
    h = ConvexHull(P); f = h.simplices.copy(); v = P.astype(F32)
    cen = P.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * (v[f].mean(1) - cen)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); return v[used], rm[f].astype(np.int32)
def shell_mesh(q): return hull(shell_pts(q))

# ---------------- convex building blocks ----------------
def frame(axis, up=(0, 1, 0)):
    a = np.asarray(axis, np.float64); a = a / np.linalg.norm(a); u = np.asarray(up, np.float64)
    if abs(a @ u) > .95: u = np.array([1., 0, 0]) if abs(a[0]) < .9 else np.array([0, 0, 1.])
    e1 = np.cross(a, u); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, a); return a, e1, e2
def prism_pts(a, b, r1, r2, n=6, spin=0., up=(0, 1, 0), flat=1.):
    """n-sided tapered beam from a to b (radius r1 at a, r2 at b; r2 = 0 gives a point); flat < 1 squashes it along e2"""
    a = np.asarray(a, np.float64); b = np.asarray(b, np.float64); ax, e1, e2 = frame(b - a, up); P = []
    for p, r in ((a, r1), (b, r2)):
        if r <= 1e-6: P.append(p[None]); continue
        t = spin + 2 * np.pi * np.arange(n) / n; P.append(p + r * (np.cos(t)[:, None] * e1 + flat * np.sin(t)[:, None] * e2))
    return np.vstack(P)
def ellip_pts(c, r, nseg=8, nring=5, rot=np.eye(3), spin=0.):
    """faceted ellipsoid: nring latitude rings of nseg points plus two poles (axis = local y)"""
    P = [(0, 1, 0), (0, -1, 0)]
    for i in range(1, nring + 1):
        ph = np.pi * i / (nring + 1); off = (i % 2) * np.pi / nseg
        for j in range(nseg):
            t = spin + off + 2 * np.pi * j / nseg; P.append((np.sin(ph) * np.cos(t), np.cos(ph), np.sin(ph) * np.sin(t)))
    P = np.array(P) * np.asarray(r, np.float64); return P @ np.asarray(rot).T + np.asarray(c, np.float64)
def rotx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

# ---------------- the crab under the block (creature's left = +x; the right side is the mirror) ----------------
# body: one faceted ovoid; eyes: a stalk and a ball each; claws: arm, palm (a big faceted ovoid) and the fixed lower finger, plus a
# separate movable upper finger; legs: four a side, each three beams (hip -> knee, knee -> ankle, ankle -> pointed tip).
CRAB0 = dict(by=.40, bz=.05, brx=.42, bry=.2, brz=.5,
             ex=.16, ey=.70, ez=.55, er=.085, sy=.40, sz=.48, sr=.035,
             cx=.36, cy=.30, cz=.5, crx=.22, cry=.22, crz=.27, cyaw=.25, sx_=.24, sy_=.40, sz_=.36, ar=.07,
             fl=.18, fr=.06, fd=.55, fdn=.35,
             lw1=.105, lw2=.097, lw3=.088, la=.64,
             k0x=.56, k0y=.47, k0z=.42, t0x=.56, t0z=.48,
             k1x=.74, k1y=.50, k1z=.16, t1x=.82, t1z=.14,
             k2x=.72, k2y=.50, k2z=-.18, t2x=.80, t2z=-.30,
             k3x=.58, k3y=.47, k3z=-.40, t3x=.62, t3z=-.50)
def leg_pts(q, k, sx=1):
    K = np.array([sx * q['k%dx' % k], q['k%dy' % k], q['k%dz' % k]]); T = np.array([sx * q['t%dx' % k], 0., q['t%dz' % k]])
    Hh = np.array([sx * q['brx'] * .62, q['by'] + .02, K[2] * .75 + q['bz'] * .25])
    A = K + (T - K) * q['la'] + np.array([sx * .04, 0, 0])
    sp = np.pi / 6
    return [prism_pts(Hh, K + (K - Hh) / np.linalg.norm(K - Hh) * .02, q['lw1'] * 1.08, q['lw1'] * .92, 6, sp),
            prism_pts(K - (A - K) / np.linalg.norm(A - K) * .05, A, q['lw2'] * 1.02, q['lw2'] * .88, 6, sp),
            prism_pts(A - (T - A) / np.linalg.norm(T - A) * .03, T, q['lw3'], 0., 6, sp)], (Hh, K, A, T)
FING = (((.20, .42, .74), (.11, .30, .87), (.055, .135, .91), .066), ((.30, .11, .76), (.21, .045, .87), (.12, .02, .89), .06))
def claw_frame(q, sx):
    rot = roty(sx * q['cyaw']) @ rotx(.15)
    return np.array([sx * q['cx'], q['cy'], q['cz']]), rot
def claw_pts(q, sx=1):
    c, rot = claw_frame(q, sx)
    palm = ellip_pts(c, (q['crx'], q['cry'], q['crz']), 9, 5, rot @ rotx(np.pi / 2))
    shoulder = np.array([sx * q['sx_'], q['sy_'], q['sz_']])
    arm = prism_pts(shoulder, c + (shoulder - c) * .35, q['ar'], q['ar'] * 1.2, 6)
    # fingers start at the palm's inner front and point forward, inward and down
    base = c + rot @ np.array([-sx * q['crx'] * .45, 0, q['crz'] * .75])
    d = rot @ np.array([-sx * q['fd'], -q['fdn'], 1.]); d /= np.linalg.norm(d)
    lo = base + np.array([0, -q['cry'] * .45, 0]); hi = base + np.array([0, q['cry'] * .35, 0])
    lower = prism_pts(lo - d * .05, lo + d * q['fl'] * .8, q['fr'], 0., 5, flat=.7)
    upper = prism_pts(hi - d * .05, hi + d * q['fl'], q['fr'] * 1.05, 0., 5, flat=.7)
    # the pincer fingers as read off the front and side drawings (base, bend, tip, radius), mirrored for the right claw: each is two
    # beams, a broad base and a short curved point, following the palm's inner front (upper = the movable finger)
    M = np.array([sx, 1, 1.]); out = {}
    for nm, (b0, b1, b2, r) in zip(('upper', 'lower'), FING):
        b0, b1, b2 = np.array(b0) * M, np.array(b1) * M, np.array(b2) * M
        out[nm] = [prism_pts(b0, b1 + (b1 - b0) / np.linalg.norm(b1 - b0) * .02, r, r * .8, 6, flat=.9), prism_pts(b1, b2, r * .82, 0., 6, flat=.9)]
    hi = np.array(FING[0][0]) * M
    return dict(arm=arm, palm=palm, lower=out['lower'], upper=out['upper']), hi
def eye_pts(q, sx=1):
    e = np.array([sx * q['ex'], q['ey'], q['ez']]); s0 = np.array([sx * q['ex'] * .95, q['sy'], q['sz']])
    return dict(ball=ellip_pts(e, (q['er'], q['er'] * 1.08, q['er'] * .9), 8, 4), stalk=prism_pts(s0, e - (e - s0) / np.linalg.norm(e - s0) * q['er'] * .5, q['sr'], q['sr'] * .9, 6))
def body_pts(q):
    return ellip_pts((0, q['by'], q['bz']), (q['brx'], q['bry'], q['brz']), 10, 4)
def crab_hulls(q):
    """every convex chunk of the standing crab (for outline fitting), as point sets"""
    out = [body_pts(q)]
    for sx in (1, -1):
        for k in range(4): out += leg_pts(q, k, sx)[0]
        cl = claw_pts(q, sx)[0]; out += [cl['arm'], cl['palm']] + cl['lower'] + cl['upper']; out += list(eye_pts(q, sx).values())
    return out
