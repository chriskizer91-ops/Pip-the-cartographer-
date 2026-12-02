# Coconut pile game shapes (low poly, from picture measurements of the K1 drawing, bottom row second).
#  three faceted coconuts, each: a flat five-sided top cap, a five-sided ring at the middle turned 36 deg, a flat five-sided bottom
#  cap (3 + 10 + 10 + 3 = 26 triangles), tilted so the top cap (where the three eyes sit) leans toward the viewer as drawn.
#                                                                                                        3 x 26 = 78 triangles
# Placing them: the two front coconuts rest on the ground; the back one rests on both of them, as far forward as it can go
# (touching), so the pile reads as stacked from every side. Its picture centre fixes its height for that depth.
import numpy as np
import views as V
F32 = np.float32
# camera of the drawing (orthographic, yaw 0): the K1 sheet's 15 deg pitch (same as every other K1 model); s = px per metre (any
# value; sculpt.py rescales the pile to the card's 0.8 m), u0 / v0 = the picture point of the model origin before centring
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=290.0, u0=492.0, v0=975.0)
# per nut: picture centre (u, v), picture radius (px), spin about its own axis (deg), tilt of the top toward the viewer (deg)
NUTS0 = [dict(u=498., v=832., r=61., spin=0., tilt=30.),       # back (resting on the two front ones)
         dict(u=433., v=920., r=58., spin=12., tilt=25.),      # front left
         dict(u=547., v=922., r=60., spin=-10., tilt=25.)]     # front right
CAPY, CAPR = .78, .62          # caps: height and radius (fraction of r); the middle ring has radius 1
SNUG = .86                     # the back nut sits this close (fraction of the radii sum) to the front ones: the facets are flatter than
                               # the corner radius r, so faceted coconuts touch at about 0.86 of it
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift(cam, u, v, z):
    """the point seen at picture (u, v) at depth z (world z)"""
    ph, s = cam['ph'], cam['s']; x = (u - cam['u0']) / s; y = ((cam['v0'] - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def rot(spin, tilt):
    a, b = np.radians(spin), np.radians(tilt)
    Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), np.sin(b)], [0, -np.sin(b), np.cos(b)]])     # top (+y) toward +z
    return Rx @ Ry
def nut_local(r):
    V_ = []
    for y, rr, ph in ((CAPY, CAPR, 0.), (0., 1.0, 36.), (-CAPY, CAPR, 0.)):
        a = np.radians(ph + 72 * np.arange(5)); V_ += list(np.stack([rr * np.sin(a), np.full(5, y), rr * np.cos(a)], 1))
    V_ = np.array(V_) * r; F = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]                                      # top cap
    for k in range(5):
        t, t1, m, m1, b, b1 = k, (k + 1) % 5, 5 + k, 5 + (k + 1) % 5, 10 + k, 10 + (k + 1) % 5
        F += [(t, m, t1), (t1, m, m1)]                                                                # upper band (m between t, t1)
        F += [(m, b1, m1), (m, b, b1)]                                                                # lower band
    F += [(10, 12, 11), (10, 13, 12), (10, 14, 13)]                                                   # bottom cap
    return V_, np.array(F, np.int64)
def orient(v, f, c):
    v = np.asarray(v, F32); f = f.copy(); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * (v[f].mean(1) - c)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]; return v, f
def build(cam=None, nuts=NUTS0):
    """{'nut0' (back), 'nut1' (front left), 'nut2' (front right): (v, f)} in the drawing's frame (before centring / scaling)"""
    cam = cam_of(cam); s, ph = cam['s'], cam['ph']; out = {}; cs = {}
    for i in (1, 2):
        d = nuts[i]; r = d['r'] / s; vl, f = nut_local(r); vl = vl @ rot(d['spin'], d['tilt']).T; lo = -vl[:, 1].min()
        # resting on the ground: centre height lo; its picture row then gives its depth
        z = (lo * np.cos(ph) - (cam['v0'] - d['v']) / s) / np.sin(ph); c = lift(cam, d['u'], d['v'], z); cs[i] = (c, r)
        out['nut%d' % i] = orient(vl + c, f, c)
    d = nuts[0]; r = d['r'] / s; vl, f = nut_local(r); vl = vl @ rot(d['spin'], d['tilt']).T
    zf = max(cs[1][0][2], cs[2][0][2]); lo_, hi_ = zf - 3 * r, zf + r
    ok = lambda z: all(np.linalg.norm(lift(cam, d['u'], d['v'], z) - c) >= SNUG * (r + rr) for c, rr in cs.values())
    for _ in range(40):                     # the most forward depth where it still clears both front nuts
        mid = (lo_ + hi_) / 2
        if ok(mid): lo_ = mid
        else: hi_ = mid
    c = lift(cam, d['u'], d['v'], lo_); out['nut0'] = orient(vl + c, f, c)
    return out
