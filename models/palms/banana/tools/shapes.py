# Banana plant game shapes (low poly, built straight from picture traces of the K1 drawing, middle row first).
#  clump : the stalk clump at the foot, a 6-sided tapered tube on 3 rings, closed at the top by a low 6-triangle cone (the
#          brown / orange sheath bases)                                                   2 bands x 12 + 6 = 30 triangles
#  leaves: six broad banana leaves. Each is a spine of 8 points: point 0 at the clump top, point 1 the leaf base (one straight
#          stalk segment, a narrow folded strip = the drawn yellow stalk), then 6 blade segments to the blunt tip. Either side of
#          the midrib the blade has one broad panel per segment (its outer corner leaning toward the tip, a shallow notch at each
#          spine point: the drawn torn banana-leaf panels), folded like a roof along the midrib.   4 + 2 x 17 = 38 triangles each
#          Two rise tall at the back (f1 left, f2 right), two arch out at the sides (f3 left, f4 right), two droop in front
#          (f5 big on the right, f6 small on the left).                                     6 x 38 = 228 triangles
# Lifting picture traces into 3D: every leaf lies in the vertical plane at its azimuth az (from +z toward +x) through its stalk
# foot; a spine point seen at picture (u, v) is the point of that plane under that pixel. Blade edges are lifted with part of
# their picture offset turned into depth (the upper edge leans back, the lower edge forward), so the blades face up and toward
# the viewer as drawn, instead of standing in the picture plane.
import numpy as np
import views as V
F32 = np.float32
NS = 6                       # clump sides
# camera of the drawing (orthographic; yaw 0 = looking at the front +z): pitch 15 deg as for the other plants of this sheet,
# u0 / v0 = the clump foot centre on the sheet, s = px per metre (rescaled to 2.5 m in sculpt.py)
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=100.0, u0=210.0, v0=703.0)
# clump rings: picture row of the ring's sides (its centre), half width (px), centre column (px)
RINGS0 = [(703, 33.0, 210.0), (676, 29.0, 210.0), (652, 22.0, 211.0)]
CAP0 = (211.0, 640.0)        # picture position of the top of the clump
CROWN0 = CAP0
d2s = lambda pts: [(8 + x / 3.0, 432 + y / 3.0) for x, y in pts]          # traced on dbg/grid.png (3x zoom of REG)
# leaves: az (deg), spine picture points (clump top, leaf base, blade .. tip), upper / lower half width (px),
# notch depth up / low (fraction of width)
FRONDS0 = {
    'f1': dict(az=-125, sp=d2s([(580, 660), (530, 420), (490, 300), (440, 190), (380, 110), (310, 65), (250, 52), (195, 62)]), wu=22, wl=40, qu=.75, ql=.7),
    'f2': dict(az=125, sp=d2s([(615, 660), (630, 440), (660, 320), (710, 200), (780, 120), (870, 75), (940, 60), (995, 65)]), wu=22, wl=40, qu=.75, ql=.7),
    'f3': dict(az=-80, sp=d2s([(570, 680), (530, 470), (470, 400), (390, 350), (280, 320), (180, 340), (100, 420), (45, 590)]), wu=10, wl=50, qu=.75, ql=.7),
    'f4': dict(az=95, sp=d2s([(650, 660), (720, 470), (800, 400), (880, 345), (960, 320), (1040, 340), (1100, 400), (1140, 475)]), wu=10, wl=40, qu=.75, ql=.7),
    'f5': dict(az=50, sp=d2s([(630, 690), (660, 520), (720, 460), (800, 450), (880, 480), (940, 560), (970, 680), (975, 790)]), wu=12, wl=50, qu=.75, ql=.7),
    'f6': dict(az=-45, sp=d2s([(570, 760), (520, 660), (460, 630), (410, 625), (360, 650), (330, 700), (310, 760), (320, 820)]), wu=10, wl=25, qu=.75, ql=.7),
}
BACK = {}
STALK_W = 4.0                                        # stalk half width (px)
PANEL_W = np.array([.75, .95, 1.0, .95, .8, .5])     # half width at the 6 panel corners (fraction of the leaf's width), base -> tip
LEAD = .3                                            # panel corners sit this far (fraction of a segment) toward the tip
KAPPA = 1.6                                          # how much of a blade's vertical picture offset is turned into depth
FOLD = .25                                           # roof fold: edges drop this fraction of their width below the midrib
NSTALK = 1
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_axis(cam, u, v, z=0.0):
    """point at picture (u, v) on the plane z = const (x free)"""
    _, ph, s, u0, v0 = cam['th'], cam['ph'], cam['s'], cam['u0'], cam['v0']
    x = (u - u0) / s; y = ((v0 - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def trunk(cam, rings=RINGS0, cap=CAP0):
    P = []
    for v, hw, uc in rings:
        c = lift_axis(cam, uc, v); r = hw / cam['s']
        th = np.radians(360.0 / NS * np.arange(NS))
        k = 1 / np.abs(np.sin(th)).max()       # so the ring's silhouette half width seen from the front is hw
        P += list(c + np.stack([r * np.sin(th), np.zeros(NS), r * np.cos(th)], 1) * k)
    P = np.array(P); F = []
    for i in range(len(rings) - 1):
        a0, b0 = i * NS, (i + 1) * NS
        for k in range(NS):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % NS, b0 + k, b0 + (k + 1) % NS; F += [(a, b1, a1), (a, b, b1)]
    top = len(P); P = np.vstack([P, lift_axis(cam, *cap)]); t0 = (len(rings) - 1) * NS
    for k in range(NS): F.append((top, t0 + k, t0 + (k + 1) % NS))
    ax = lift_axis(cam, rings[-1][2], rings[-1][0])[0]
    return orient(P, np.array(F), lambda c: np.r_[ax, c[1] - .2, 0])
def orient(v, f, inside_fn):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ins = np.array([inside_fn(x) for x in c]); bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def frond(cam, d, crown=None):
    """one leaf from its picture trace -> v, f (38, 3), t = position along the leaf 0 (clump) .. 1 (tip)"""
    az = np.radians(d['az']); ph, s = cam['ph'], cam['s']
    sp = np.asarray(d['sp'], np.float64); n = len(sp); foot = sp[0]
    hdir = np.array([np.sin(az), 0, np.cos(az)]); cc = lift_axis(cam, foot[0], foot[1])
    r = (sp[:, 0] - foot[0]) / (s * np.sin(az))
    r = np.maximum(r, .03 * np.arange(n)); r[0] = 0                  # always moving outward from the stalk foot
    S = []
    for i in range(n):
        x = cc[0] + r[i] * hdir[0]; z = cc[2] + r[i] * hdir[2]
        y = ((cam['v0'] - sp[i, 1]) / s + z * np.sin(ph)) / np.cos(ph); S.append([x, y, z])
    S = np.array(S)
    T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N0 = np.stack([T[:, 1], -T[:, 0]], 1)
    if N0[:, 1].mean() > 0: N0 = -N0          # N0 points up the picture (the upper edge)
    def lift_off(du, dv, tt=1.0):
        a = du / s; b = -dv / s; dl = -KAPPA * b * (1 if b > 0 else float(np.clip(.15 + 1.5 * tt, 0, 1)))
        e = np.array([a, b * np.cos(ph) + dl * np.sin(ph), -b * np.sin(ph) + dl * np.cos(ph)])
        e[1] -= FOLD * np.hypot(a, b); return e
    tt_ = np.linspace(0, 1, n)
    V_ = [p for p in S]; t = list(tt_); F = []
    for side, w, q in ((1, d['wu'], d['qu']), (-1, d['wl'], d['ql'])):
        nn = N0 * side
        # stalk strip edges at points 0 and 1
        E = []
        for i in range(NSTALK + 1):
            V_.append(S[i] + lift_off(*(nn[i] * STALK_W), 0)); t.append(tt_[i]); E.append(len(V_) - 1)
        F += [(0, E[0], E[1]), (0, E[1], 1)]
        idx_t, idx_n = [], []
        for k in range(NSTALK + 1, n):     # panel k between spine k-1 and k (corner toward k), notch at spine k (k < n-1)
            j = k - NSTALK - 1; f_ = .5 + LEAD; pu = sp[k - 1] + (sp[k] - sp[k - 1]) * f_
            nk = nn[k - 1] * (1 - f_) + nn[k] * f_; nk /= np.linalg.norm(nk); ww = w * PANEL_W[j]
            tk = tt_[k - 1] + (tt_[k] - tt_[k - 1]) * f_
            base3 = S[k - 1] + (S[k] - S[k - 1]) * f_; V_.append(base3 + lift_off(*(nk * ww), (j + f_) / (n - NSTALK - 1))); t.append(tk); idx_t.append(len(V_) - 1)
            if k < n - 1:
                wn = w * q * .5 * (PANEL_W[j] + PANEL_W[j + 1])
                V_.append(S[k] + lift_off(*(nn[k] * wn), (j + 1) / (n - NSTALK - 1))); t.append(tt_[k]); idx_n.append(len(V_) - 1)
        Nn = [E[-1]] + idx_n + [n - 1]
        for k in range(NSTALK + 1, n):
            j = k - NSTALK - 1; Tk = idx_t[j]
            F.append((k - 1, Nn[j], Tk)); F.append((k - 1, Tk, k))
            if k < n - 1: F.append((k, Tk, Nn[j + 1]))
    V_ = np.array(V_, F32); F = np.array(F, np.int64)
    nrm = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); up = np.array([0, 1, 0]) + .6 * np.array([0, np.sin(ph), np.cos(ph)])
    bad = nrm @ up < 0; F[bad] = F[bad][:, ::-1]
    return V_, F, np.array(t, F32)
def turn_y(v, a, c):
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); c = np.asarray(c); return ((np.asarray(v) - c) @ R.T + c).astype(F32)
def build(cam=None, fronds=FRONDS0, rings=RINGS0, crown=CROWN0):
    """all game shapes: {'trunk': (v, f), 'f1'..'f6': (v, f, t)}"""
    cam = cam_of(cam); out = {'trunk': trunk(cam, rings)}
    for k, d in fronds.items(): out[k] = frond(cam, d)
    return out
