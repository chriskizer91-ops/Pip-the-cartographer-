# Coconut palm game shapes (low poly, built straight from picture traces of the K1 drawing).
#  trunk : a 7-sided tapered tube on 7 rings (flared foot, slight lean toward the crown), open at both ends (foot on the ground,
#          top buried in the crown)                                                                 6 bands x 14 = 84 triangles
#  fronds: each a spine of 5 points with a saw-toothed blade either side (4 leaflet tips per side pointing toward the frond tip,
#          the notches near the spine), folded like a roof along the spine; 20 triangles each. Six are traced from the drawing
#          (F1 / F2 upper, F3 / F4 side, F5 / F6 drooping front), two more droop at the back (F5 / F6 turned 208 deg about the trunk,
#          to azimuth +-150, hidden in the drawing) and one rises at the back (F7).                 9 x 20 = 180 triangles
#  nuts  : three faceted coconuts (two five-sided rings + two points = 20 triangles each)           3 x 20 = 60 triangles
# Lifting picture traces into 3D: every frond lies in the vertical plane at its azimuth az (from +z toward +x) through the crown
# centre; a spine point seen at picture (u, v) is the point of that plane under that pixel. Blade edges are lifted with part of
# their picture offset turned into depth (the upper edge leans back, the lower edge forward), so the blades face up and toward
# the viewer as drawn, instead of standing in the picture plane.
import numpy as np
import views as V
F32 = np.float32
NS = 7                       # trunk sides
# ---- camera of the drawing (orthographic; yaw 0 = looking at the front +z): pitch from the foot's ellipse (13 px deep on a 49 px
# half width -> 15 deg), u0 / v0 = the foot centre on the sheet, s = px per metre (the drawing is ~6 m tall at 65 px / m)
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=65.0, u0=265.0, v0=396.0)
# trunk rings: picture row of the ring's sides (its centre), half width (px), centre column (px)
RINGS0 = [(396, 49.5, 264.8), (372, 43.0, 265.5), (355, 35.5, 266.5), (300, 29.0, 267.0), (250, 23.5, 268.0), (205, 19.0, 270.0), (118, 16.0, 271.0)]
CROWN0 = (271.0, 110.0)      # picture position of the crown centre (where the fronds meet)
# fronds: az (deg), spine picture points (base .. tip), upper / lower half width (px), notch depth up / low (fraction of width)
FRONDS0 = {
    'f1': dict(az=-125, sp=[(262, 104), (250, 62), (222, 38), (175, 39), (128, 60)], wu=14, wl=20, qu=.6, ql=.35),
    'f2': dict(az=125, sp=[(282, 102), (300, 58), (335, 32), (372, 35), (406, 45)], wu=13, wl=19, qu=.6, ql=.35),
    'f3': dict(az=-80, sp=[(262, 112), (212, 96), (158, 104), (122, 136), (105, 208)], wu=15, wl=22, qu=.6, ql=.35),
    'f4': dict(az=80, sp=[(286, 110), (328, 84), (372, 74), (415, 94), (447, 157)], wu=15, wl=22, qu=.6, ql=.35),
    'f5': dict(az=-58, sp=[(256, 122), (226, 148), (205, 178), (196, 210), (197, 246)], wu=16, wl=16, qu=.4, ql=.4),
    'f6': dict(az=58, sp=[(292, 120), (330, 145), (362, 172), (378, 208), (381, 246)], wu=16, wl=16, qu=.4, ql=.4),
    'f7': dict(az=-160, sp=[(266, 108), (255, 98), (243, 90), (230, 84), (218, 80)], wu=12, wl=12, qu=.5, ql=.5),
}
BACK = {'f8': ('f5', 208), 'f9': ('f6', -208)}   # back droopers: copies of the front ones turned about the trunk axis (to az +150 / -150)
TEETH_W = np.array([.8, 1.0, .85, .5])     # half width at the 4 leaflet tips (fraction of the frond's width), base -> tip
LEAD = .38                                   # leaflet tips sit this far (fraction of a segment) toward the frond tip
KAPPA = 2.0                                   # how much of a blade's vertical picture offset is turned into depth
FOLD = .22                                   # roof fold: edges drop this fraction of their width below the spine
# coconuts: picture centre, picture radius, depth in front of the trunk axis (m)
NUTS0 = [((252, 142), 23.0, .60), ((298, 134), 22.5, .56), ((280, 172), 22.0, .72)]
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_axis(cam, u, v, z=0.0):
    """point at picture (u, v) on the plane z = const (x free)"""
    _, ph, s, u0, v0 = cam['th'], cam['ph'], cam['s'], cam['u0'], cam['v0']
    x = (u - u0) / s; y = ((v0 - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def trunk(cam, rings=RINGS0):
    P = []
    for v, hw, uc in rings:
        c = lift_axis(cam, uc, v); r = hw / cam['s']
        th = np.radians(360.0 / NS * np.arange(NS))          # vertex 0 points to the front; faces either side of it
        k = 1 / np.abs(np.sin(th)).max()       # so the ring's silhouette half width seen from the front is hw
        P += list(c + np.stack([r * np.sin(th), np.zeros(NS), r * np.cos(th)], 1) * k)
    P = np.array(P); F = []
    for i in range(len(rings) - 1):
        a0, b0 = i * NS, (i + 1) * NS
        for k in range(NS):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % NS, b0 + k, b0 + (k + 1) % NS; F += [(a, b1, a1), (a, b, b1)]
    return orient(P, np.array(F), lambda c: np.r_[0, c[1], 0] + np.r_[lift_axis(cam, 268, 300)[0], 0, 0])
def orient(v, f, inside_fn):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ins = np.array([inside_fn(x) for x in c]); bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def frond(cam, d, crown=CROWN0):
    """one frond from its picture trace -> v (19, 3), f (20, 3), t (19,) = position along the frond 0 (base) .. 1 (tip)"""
    az = np.radians(d['az']); ph, s = cam['ph'], cam['s']
    hdir = np.array([np.sin(az), 0, np.cos(az)]); cc = lift_axis(cam, crown[0], crown[1])
    sp = np.asarray(d['sp'], np.float64); n = len(sp)
    # radial distance of each spine point along its plane (from its picture column); a near-front / back frond (|sin az| small)
    # gets its radial distances from rmax spread along the trace
    if abs(np.sin(az)) > .35: r = (sp[:, 0] - crown[0]) / (s * np.sin(az))
    else:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; r = d.get('rmax', 1.5) * L / L[-1]
    r = np.maximum(r, .1 + .05 * np.arange(n))                 # always moving outward from the crown
    S = []
    for i in range(n):
        x = cc[0] + r[i] * hdir[0]; z = cc[2] + r[i] * hdir[2]
        y = ((cam['v0'] - sp[i, 1]) / s + z * np.sin(ph)) / np.cos(ph); S.append([x, y, z])
    S = np.array(S)
    # picture tangent / normal of the spine
    T = np.gradient(sp, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N0 = np.stack([T[:, 1], -T[:, 0]], 1)
    if N0[:, 1].mean() > 0: N0 = -N0          # N0 points up the picture (the upper edge)
    def lift_off(du, dv, tt=1.0):
        # (a lower edge comes toward the viewer; near the crown it comes forward less, so it never covers the coconuts)
        a = du / s; b = -dv / s; dl = -KAPPA * b * (1 if b > 0 else float(np.clip(.15 + 1.5 * tt, 0, 1)))
        e = np.array([a, b * np.cos(ph) + dl * np.sin(ph), -b * np.sin(ph) + dl * np.cos(ph)])
        e[1] -= FOLD * np.hypot(a, b); return e
    V_ = [p for p in S]; t = list(np.linspace(0, 1, n)); F = []
    for side, w, q in ((1, d['wu'], d['qu']), (-1, d['wl'], d['ql'])):
        nn = N0 * side                # side +1 = the upper edge in the picture (wu, qu), -1 = the lower edge (wl, ql)
        idx_t, idx_n = [], []
        for k in range(1, n):          # tooth k between spine k-1 and k (toward k), notch at spine k (k < n-1)
            f_ = .5 + LEAD; pu = sp[k - 1] + (sp[k] - sp[k - 1]) * f_; nk = nn[k - 1] * (1 - f_) + nn[k] * f_; nk /= np.linalg.norm(nk)
            ww = w * TEETH_W[k - 1]
            base3 = S[k - 1] + (S[k] - S[k - 1]) * f_; V_.append(base3 + lift_off(*(nk * ww), (k - 1 + f_) / (n - 1))); t.append((k - 1 + f_) / (n - 1)); idx_t.append(len(V_) - 1)
            if k < n - 1:
                V_.append(S[k] + lift_off(*(nn[k] * ww * q), k / (n - 1))); t.append(k / (n - 1)); idx_n.append(len(V_) - 1)
        # triangles: segment k: (S[k-1], N[k-1], T[k]), (S[k-1], T[k], S[k]), (S[k], T[k], N[k])  with N[0] = S[0], N[n-1] = S[n-1]
        Nn = [0] + idx_n + [n - 1]
        for k in range(1, n):
            Tk = idx_t[k - 1]
            if k > 1: F.append((k - 1, Nn[k - 1], Tk))
            F.append((k - 1, Tk, k))
            if k < n - 1: F.append((k, Tk, Nn[k]))
    V_ = np.array(V_, F32); F = np.array(F, np.int64)
    # orient every face "up" (toward +y on average, so the shaded front side is the top of the blade)
    nrm = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]]); up = np.array([0, 1, 0]) + .6 * np.array([0, np.sin(ph), np.cos(ph)])
    bad = nrm @ up < 0; F[bad] = F[bad][:, ::-1]
    return V_, F, np.array(t, F32)
def turn_y(v, a, c):
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); c = np.asarray(c); return ((np.asarray(v) - c) @ R.T + c).astype(F32)
def nut(c, r, rng=None):
    """faceted coconut: top point, a five-sided ring at +0.42 r, a second one turned 36 deg at -0.42 r, bottom point (20 triangles)"""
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
def build(cam=None, fronds=FRONDS0, rings=RINGS0, nuts=NUTS0, crown=CROWN0):
    """all game shapes: {'trunk': (v, f), 'f1'..'f9': (v, f, t), 'nut0'..'nut2': (v, f)}"""
    cam = cam_of(cam); out = {'trunk': trunk(cam, rings)}
    for k, d in fronds.items(): out[k] = frond(cam, d, crown)
    ax = lift_axis(cam, crown[0], crown[1])
    for k, (src, a) in BACK.items():
        v, f, t = out[src]; out[k] = (turn_y(v, np.radians(a), (ax[0], 0, 0)), f.copy(), t.copy())
    for i, ((u, v), rp, z) in enumerate(nuts):
        c = lift_axis(cam, u, v, z); out['nut%d' % i] = nut(c, rp / cam['s'])
    return out
