# Fern clump game shapes (low poly, built straight from picture traces of the K1 drawing, middle row, second).
#  No trunk: nine arching fronds meet at one root point just above the ground.
#  Each frond: a spine of T+1 points with a saw-toothed blade either side (T pinna tips per side pointing a little toward the frond
#  tip, notches part-way to the spine), folded slightly like a roof along the spine; 6T - 4 triangles.
#    A (tall, rising at the back)              T = 4 -> 20 triangles
#    B, C (back-left, left), E (front, drooping), F, G (back-right, right), H (front-right)   T = 3 -> 14 each
#    D (low front-left), I (low right)          T = 2 -> 8 each              total 20 + 6 x 14 + 2 x 8 = 120
# Lifting picture traces into 3D: every frond lies in the vertical plane at its azimuth az (from +z toward +x) through the root;
# a spine point seen at picture (u, v) is the point of that plane under that pixel. Blade edges are lifted with part of their
# picture offset turned into depth (the upper edge leans back, the lower edge forward), so the blades face up as drawn.
import numpy as np
import views as V
F32 = np.float32
# ---- camera of the drawing (orthographic; yaw 0 = looking at the front +z): pitch 15 deg as for the palms of this sheet; u0 / v0 =
# the clump's foot on the ground (the bottom of the dark stem mass), s = px per metre (rescaled to 1.2 m tall by sculpt.py)
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=180.0, u0=595.0, v0=694.0)
CROWN0 = (595.0, 684.0)      # picture position of the root point (where the fronds meet)
FRONDS0 = {
    'fa': dict(az=-150, sp=[(596, 682), (592, 600), (583, 556), (560, 512), (522, 497)], wu=26, wl=26, qu=.55, ql=.55),
    'fb': dict(az=-125, sp=[(590, 682), (560, 592), (522, 560), (463, 567)], wu=15, wl=19, qu=.55, ql=.55),
    'fc': dict(az=-90, sp=[(588, 684), (540, 612), (485, 607), (437, 660)], wu=18, wl=24, qu=.55, ql=.55),
    'fd': dict(az=-50, sp=[(585, 686), (532, 646), (479, 690)], wu=13, wl=15, qu=.55, ql=.55),
    'fe': dict(az=-15, sp=[(598, 684), (562, 636), (546, 662), (540, 711)], wu=18, wl=18, qu=.55, ql=.55, rmax=.75),
    'ff': dict(az=145, sp=[(600, 682), (630, 566), (664, 535), (709, 521)], wu=15, wl=18, qu=.55, ql=.55),
    'fg': dict(az=105, sp=[(602, 682), (650, 588), (700, 580), (737, 617)], wu=18, wl=18, qu=.55, ql=.55),
    'fh': dict(az=35, sp=[(600, 684), (632, 588), (670, 610), (684, 664)], wu=24, wl=22, qu=.55, ql=.55),
    'fi': dict(az=70, sp=[(605, 686), (680, 640), (726, 677)], wu=16, wl=18, qu=.55, ql=.55),
}
BACK = {}
LEAD = .30                                   # pinna tips sit this far (fraction of a segment) toward the frond tip
KAPPA = 1.6                                  # how much of a blade's vertical picture offset is turned into depth
FOLD = .15                                   # roof fold: edges drop this fraction of their width below the spine
def teeth_w(T): return np.interp((np.arange(T) + .5) / T, [0, .4, 1], [.85, 1.0, .62])
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_axis(cam, u, v, z=0.0):
    """point at picture (u, v) on the plane z = const (x free)"""
    ph, s, u0, v0 = cam['ph'], cam['s'], cam['u0'], cam['v0']
    x = (u - u0) / s; y = ((v0 - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def frond(cam, d, crown=CROWN0):
    """one frond from its picture trace -> v, f, t = position along the frond 0 (base) .. 1 (tip)"""
    az = np.radians(d['az']); ph, s = cam['ph'], cam['s']
    hdir = np.array([np.sin(az), 0, np.cos(az)]); cc = lift_axis(cam, crown[0], crown[1])
    sp = np.asarray(d['sp'], np.float64); n = len(sp); T = n - 1; TW = teeth_w(T)
    if abs(np.sin(az)) > .35: r = (sp[:, 0] - crown[0]) / (s * np.sin(az))
    else:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; r = d.get('rmax', 1.0) * L / L[-1]
    r = np.maximum(r, .03 + .06 * np.arange(n)); r[0] = .03       # always moving outward from the root
    S = []
    for i in range(n):
        x = cc[0] + r[i] * hdir[0]; z = cc[2] + r[i] * hdir[2]
        y = ((cam['v0'] - sp[i, 1]) / s + z * np.sin(ph)) / np.cos(ph); S.append([x, max(y, .03), z])
    S = np.array(S)
    T_ = np.gradient(sp, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N0 = np.stack([T_[:, 1], -T_[:, 0]], 1)
    if N0[:, 1].mean() > 0: N0 = -N0          # N0 points up the picture (the upper edge)
    def lift_off(du, dv, tt=1.0):
        a = du / s; b = -dv / s; dl = -KAPPA * b * (1 if b > 0 else float(np.clip(.15 + 1.5 * tt, 0, 1)))
        e = np.array([a, b * np.cos(ph) + dl * np.sin(ph), -b * np.sin(ph) + dl * np.cos(ph)])
        e[1] -= FOLD * np.hypot(a, b); return e
    V_ = [p for p in S]; t = list(np.linspace(0, 1, n)); F = []
    for side, w, q in ((1, d['wu'], d['qu']), (-1, d['wl'], d['ql'])):
        nn = N0 * side
        idx_t, idx_n = [], []
        for k in range(1, n):
            f_ = .5 + LEAD; nk = nn[k - 1] * (1 - f_) + nn[k] * f_; nk /= np.linalg.norm(nk)
            ww = w * TW[k - 1]
            base3 = S[k - 1] + (S[k] - S[k - 1]) * f_; V_.append(base3 + lift_off(*(nk * ww), (k - 1 + f_) / (n - 1))); t.append((k - 1 + f_) / (n - 1)); idx_t.append(len(V_) - 1)
            if k < n - 1:
                V_.append(S[k] + lift_off(*(nn[k] * ww * q), k / (n - 1))); t.append(k / (n - 1)); idx_n.append(len(V_) - 1)
        Nn = [0] + idx_n + [n - 1]
        for k in range(1, n):
            Tk = idx_t[k - 1]
            if k > 1: F.append((k - 1, Nn[k - 1], Tk))
            F.append((k - 1, Tk, k))
            if k < n - 1: F.append((k, Tk, Nn[k]))
    V_ = np.array(V_, F32); V_[:, 1] = np.maximum(V_[:, 1], .01); F = np.array(F, np.int64)
    nrm = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); up = np.array([0, 1, 0]) + .6 * np.array([0, np.sin(ph), np.cos(ph)])
    bad = nrm @ up < 0; F[bad] = F[bad][:, ::-1]
    return V_, F, np.array(t, F32)
def turn_y(v, a, c):
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); c = np.asarray(c); return ((np.asarray(v) - c) @ R.T + c).astype(F32)
def build(cam=None, fronds=FRONDS0, crown=CROWN0):
    """all game shapes: {'fa'..'fi': (v, f, t)}"""
    cam = cam_of(cam); out = {}
    for k, d in fronds.items(): out[k] = frond(cam, d, crown)
    return out
