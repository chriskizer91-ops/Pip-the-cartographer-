# Leaning palm game shapes (low poly, built straight from picture traces of the K1 drawing, top row middle).
#  trunk : a 7-sided tube bent along the drawn curve (10 rings: a flat flared foot on the ground, then rings square to the trunk),
#          one flat face always on TOP of the curve so Pip has a flat strip to walk up; open at both ends   9 bands x 14 = 126
#  fronds: each a spine of 5 points with a saw-toothed blade either side (as the coconut palm), 20 triangles each. Seven are
#          traced from the drawing (fa upper-left, fb top, fc right, fd big right droop, fe front droop, ff small droop under
#          the nuts, fg left middle); two more at the back are turned copies (f8 of fc, f9 of fa).          9 x 20 = 180
#  nuts  : three faceted coconuts (20 triangles each), two drawn in front of the crown, one half hidden below. 3 x 20 = 60
# Lifting a frond trace into 3D (yaw 0 camera, so a picture column IS an x position): each spine point keeps its picture
# position exactly; its depth z grows along the frond by dz metres per metre of trace (dz > 0 = toward the viewer); y then
# follows from the picture row. Blade edges are lifted as in the coconut palm (upper edge leans back, lower edge forward).
import numpy as np
import views as V
F32 = np.float32
NS = 7
# camera of the drawing: same sheet and style as the coconut palm (pitch 15 deg from the foot's ellipse: 13 px deep on a 51 px
# half width); u0 / v0 = the foot centre on the sheet; s = px per metre
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=65.0, u0=609.0, v0=395.0)
# trunk rings: picture centre (u, v) and half width across the trunk (px), measured on the keyed drawing
RINGS0 = [(609, 395, 51), (615, 373, 45), (621, 343, 34), (635, 308, 30), (660, 275, 26.5), (695, 244, 23.5), (735, 221, 19),
          (775, 204, 15.5), (820, 192, 12.5), (872, 179, 11)]
CROWN0 = (885.0, 150.0)
FRONDS0 = {
    'fa': dict(dz=-.25, sp=[(873, 135), (830, 80), (773, 63), (713, 80), (663, 142)], wu=10, wl=40, qu=.5, ql=.4),
    'fb': dict(dz=-.8, sp=[(887, 145), (903, 90), (895, 45), (862, 24), (815, 27)], wu=12, wl=30, qu=.5, ql=.4),
    'fc': dict(dz=-.15, sp=[(893, 152), (933, 115), (967, 97), (1007, 108), (1030, 152)], wu=12, wl=22, qu=.5, ql=.4),
    'fd': dict(dz=.45, sp=[(887, 157), (940, 137), (990, 160), (1018, 207), (1005, 290)], wu=18, wl=22, qu=.45, ql=.45),
    'fe': dict(dz=.7, sp=[(900, 172), (923, 198), (930, 232), (915, 265), (898, 285)], wu=16, wl=16, qu=.4, ql=.4),
    'ff': dict(dz=.6, sp=[(868, 192), (862, 212), (857, 235), (849, 252), (843, 262)], wu=9, wl=9, qu=.4, ql=.4),
    'fg': dict(dz=.45, sp=[(873, 140), (833, 127), (793, 137), (760, 157), (741, 196)], wu=12, wl=24, qu=.45, ql=.45),
}
BACK = {'f8': ('fc', 75), 'f9': ('fa', -65)}   # back fronds: copies turned about the crown's upright axis (degrees)
TEETH_W = np.array([.8, 1.0, .85, .5]); LEAD = .38; KAPPA = 2.0; FOLD = .22
# coconuts: picture centre, picture radius, depth (z, m)
NUTS0 = [((847, 155), 28.0, .55), ((887, 180), 27.0, .62), ((860, 203), 21.0, .15)]
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_axis(cam, u, v, z=0.0):
    ph, s, u0, v0 = cam['ph'], cam['s'], cam['u0'], cam['v0']
    x = (u - u0) / s; y = ((v0 - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def orient(v, f, inside_fn):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ins = np.array([inside_fn(x) for x in c]); bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def trunk_frames(cam, rings=RINGS0):
    """per ring: centre C (3), top direction N (3, in the x-y plane, square to the trunk), radius R (m)"""
    ph, s = cam['ph'], cam['s']; C = np.array([lift_axis(cam, u, v) for u, v, _ in rings])
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0], np.zeros(len(C))], 1); N[N[:, 1] < 0] *= -1
    N[0] = [-T[0, 1], T[0, 0], 0]; N[0] /= np.linalg.norm(N[0])
    out = []
    for i, (u, v, hw) in enumerate(rings):
        n = N[i]; pl = np.hypot(n[0], n[1] * np.cos(ph))          # picture length of the top direction
        R = hw / s / (.95 * max(pl, .5)); c = C[i] - n * .05 * R if i else C[i]
        out.append((c, n, R))
    return out
def trunk(cam, rings=RINGS0):
    P = []; B = np.array([0, 0, 1.])
    th = np.pi / NS * (2 * np.arange(NS) + 1)          # vertices either side of the top: one flat face is the top of the curve
    for i, (c, n, R) in enumerate(trunk_frames(cam, rings)):
        if i == 0:   # flat foot on the ground: horizontal ring (top direction -x = the back of the lean)
            a = np.array([-1., 0, 0]); P += list(c + R * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * B))
        else: P += list(c + R * (np.cos(th)[:, None] * n + np.sin(th)[:, None] * B))
    P = np.array(P); P[:NS, 1] = 0; F = []
    for i in range(len(rings) - 1):
        a0, b0 = i * NS, (i + 1) * NS
        for k in range(NS):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % NS, b0 + k, b0 + (k + 1) % NS; F += [(a, b1, a1), (a, b, b1)]
    cen = np.array([P[i * NS:(i + 1) * NS].mean(0) for i in range(len(rings))])
    def inside(x):
        j = int(np.argmin(np.linalg.norm(cen - x, axis=1))); return cen[j]
    return orient(P, np.array(F), inside)
def top_line(cam, rings=RINGS0):
    """the middle of the flat top face at each ring, and the face width"""
    pts, wid = [], []
    for i, (c, n, R) in enumerate(trunk_frames(cam, rings)):
        if i == 0: continue
        pts.append(c + n * R * np.cos(np.pi / NS)); wid.append(2 * R * np.sin(np.pi / NS))
    return np.array(pts), np.array(wid)
def frond(cam, d, crown=CROWN0):
    ph, s = cam['ph'], cam['s']; cc = lift_axis(cam, crown[0], crown[1])
    sp = np.asarray(d['sp'], np.float64); n = len(sp)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))] / s
    S = []
    for i in range(n):
        z = cc[2] + d['dz'] * L[i]; S.append(lift_axis(cam, sp[i, 0], sp[i, 1], z))
    S = np.array(S)
    T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N0 = np.stack([T[:, 1], -T[:, 0]], 1)
    if N0[:, 1].mean() > 0: N0 = -N0
    def lift_off(du, dv, tt=1.0):
        a = du / s; b = -dv / s; dl = -KAPPA * b * (1 if b > 0 else float(np.clip(.15 + 1.5 * tt, 0, 1)))
        e = np.array([a, b * np.cos(ph) + dl * np.sin(ph), -b * np.sin(ph) + dl * np.cos(ph)])
        e[1] -= FOLD * np.hypot(a, b); return e
    V_ = [p for p in S]; t = list(np.linspace(0, 1, n)); F = []
    for side, w, q in ((1, d['wu'], d['qu']), (-1, d['wl'], d['ql'])):
        nn = N0 * side; idx_t, idx_n = [], []
        for k in range(1, n):
            f_ = .5 + LEAD; nk = nn[k - 1] * (1 - f_) + nn[k] * f_; nk /= np.linalg.norm(nk)
            ww = w * TEETH_W[k - 1]
            base3 = S[k - 1] + (S[k] - S[k - 1]) * f_; V_.append(base3 + lift_off(*(nk * ww), (k - 1 + f_) / (n - 1))); t.append((k - 1 + f_) / (n - 1)); idx_t.append(len(V_) - 1)
            if k < n - 1:
                V_.append(S[k] + lift_off(*(nn[k] * ww * q), k / (n - 1))); t.append(k / (n - 1)); idx_n.append(len(V_) - 1)
        Nn = [0] + idx_n + [n - 1]
        for k in range(1, n):
            Tk = idx_t[k - 1]
            if k > 1: F.append((k - 1, Nn[k - 1], Tk))
            F.append((k - 1, Tk, k))
            if k < n - 1: F.append((k, Tk, Nn[k]))
    V_ = np.array(V_, F32); F = np.array(F, np.int64)
    nrm = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); up = np.array([0, 1, 0]) + .6 * np.array([0, np.sin(ph), np.cos(ph)])
    bad = nrm @ up < 0; F[bad] = F[bad][:, ::-1]
    return V_, F, np.array(t, F32)
def turn_y(v, a, c):
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); c = np.asarray(c); return ((np.asarray(v) - c) @ R.T + c).astype(F32)
def nut(c, r):
    V_ = [c + np.array([0, r, 0])]
    for y, ph in ((.42, 0.), (-.42, 36.)):
        a = np.radians(ph + 72 * np.arange(5)); rr = r * np.sqrt(1 - y * y) * 1.05
        V_ += list(c + np.stack([rr * np.sin(a), np.full(5, y * r), rr * np.cos(a)], 1))
    V_.append(c - np.array([0, r, 0])); V_ = np.array(V_); F = []
    for k in range(5): F.append((0, 1 + k, 1 + (k + 1) % 5))
    for k in range(5):
        a, a1, b, b1 = 1 + k, 1 + (k + 1) % 5, 6 + k, 6 + (k + 1) % 5; F += [(a, b, a1), (a1, b, b1)]
    for k in range(5): F.append((11, 6 + k, 6 + (k + 1) % 5))
    return orient(V_, F, lambda x: c)
def back_copy(out, cam, k, crown=CROWN0):
    src, a = BACK[k]; ax = lift_axis(cam, crown[0], crown[1]); v, f, t = out[src]
    return (turn_y(v, np.radians(a), (ax[0], 0, ax[2])), f.copy(), t.copy())
def build(cam=None, fronds=FRONDS0, rings=RINGS0, nuts=NUTS0, crown=CROWN0):
    cam = cam_of(cam); out = {'trunk': trunk(cam, rings)}
    for k, d in fronds.items(): out[k] = frond(cam, d, crown)
    for k in BACK: out[k] = back_copy(out, cam, k, crown)
    for i, ((u, v), rp, z) in enumerate(nuts):
        c = lift_axis(cam, u, v, z); out['nut%d' % i] = nut(c, rp / cam['s'])
    return out
