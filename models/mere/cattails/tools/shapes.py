# Cattail reeds game shapes (low poly, built straight from picture traces of the K4 drawing, top row, middle).
#  Three cattails: a thin stem (one twisted strip, 2 triangles), a 5-sided faceted head (5 sides x 2 + a 3-triangle top = 13),
#  and a pale spike on top (one twisted strip, 2).                                         3 x 17 = 51
#  Ten flat-faceted leaves (26 triangles) from the foot, the beach grass way:
#    bent  (base, bend, tip traced): a strap of 5 points, 3 triangles   x 7 = 21
#    folded (base, tip traced): a roof fold at the foot, 2 triangles     x 2 = 4
#    flat (base, tip traced): one triangle                                x 1 = 1
#  Stones: two big ones (3-sided blocks with a flat top, 7 triangles) and three small ones (squat 3-sided lumps, 3).  14 + 9 = 23
#  Total 100 triangles.  The blue pool at the foot is not modelled (task card).
# Lifting picture traces into 3D: a point on the ground lies under its pixel; any other point is the point seen at its pixel whose
# world z is given (base z, plus a lean dz shared out along the length), so the clump has depth while the drawn view stays exact.
# "Twisted strip": the bottom edge runs 45 deg one way across the view, the top edge 45 deg the other way, so a stem or spike keeps
# some width from every side with only 2 triangles.
import numpy as np
import views as V
F32 = np.float32
# ---- camera of the drawing (orthographic, yaw 0 = looking at the front +z): pitch 15 deg as for the willow of this sheet (K4);
# u0 / v0 = the clump's centre on the ground, s = px per metre (rescaled to the card's 1.5 m height by sculpt.py)
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=200.0, u0=760.0, v0=315.0)
#   sp: picture trace base .. tip; w: half widths (px) at every point but the tip; dz: tip's forward lean (m of world z, + toward the front)
BLADES0 = {
    'l1': dict(sp=[(722, 309), (680, 172), (625, 113)], w=[20, 16], dz=-0.20),             # long upper-left
    'l3': dict(tw=-1, sp=[(712, 310), (640, 205), (595, 222)], w=[16, 13], dz=0.10),       # far left, low, drooping tip
    'l4': dict(sp=[(716, 312), (648, 248), (618, 285)], w=[15, 11], dz=0.22),              # lower left, drooping (front)
    'l6': dict(tw=-1, sp=[(790, 309), (850, 165), (905, 120)], w=[20, 16], dz=-0.20),      # long upper-right
    'l7': dict(sp=[(798, 309), (855, 205), (893, 183)], w=[18, 14], dz=0.02),              # right, middle
    'l8': dict(tw=-1, sp=[(803, 312), (880, 225), (923, 258)], w=[16, 12], dz=0.18),       # far right, low, drooping tip (front)
    'l2': dict(sp=[(730, 308), (688, 206), (632, 164)], w=[18, 12], dz=-0.05),            # left, middle, arching over
    'lc': dict(sp=[(740, 311), (733, 176)], w=[18], dz=0.10, fold=True),                  # centre-left, upright
    'ld': dict(sp=[(776, 311), (791, 141)], w=[18], dz=-0.08, flat=True),                 # centre-right, upright (back), one flat triangle
    'le': dict(sp=[(750, 314), (756, 166)], w=[16], dz=0.06, fold=True),                  # centre, upright, between the stems
}
#   cattails: stem base on the ground (picture u, world z); head bottom / head top / spike tip picture points; lean dz per segment (m);
#   half widths px: stem, head, spike
CATS0 = {
    'a': dict(u=756., z=-0.02, hb=(735., 152.), ht=(721.5, 86.), tip=(714., 63.), dz=(0.0, -0.02, -0.01), w=(5.5, 16., 5.5)),
    'b': dict(u=754., z=-0.16, hb=(782., 110.), ht=(796.5, 42.), tip=(805., 19.), dz=(0.0, -0.02, -0.01), w=(5.5, 20., 6.)),
    'c': dict(u=772., z=0.06, hb=(806.5, 172.), ht=(825., 110.), tip=(838., 89.), dz=(0.0, 0.02, 0.01), w=(5.5, 18., 5.5)),
}
#   stones: ground centre (picture u, v), base radius, top radius, height (px); turn (deg, 0 = a corner to the front); big ones 7 tris
STONES0 = {
    'ra': dict(u=668., v=314., rb=38., rt=26., h=30., turn=35.),            # big left
    'rb': dict(u=830., v=314., rb=37., rt=25., h=32., turn=-35.),            # big right
    'rc': dict(u=637., v=320., rb=13., h=14., turn=60.),                    # small, far left
    'rd': dict(u=714., v=322., rb=19., h=13., turn=60.),                    # small, front middle-left
    're': dict(u=862., v=321., rb=18., h=15., turn=60.),                    # small, front right
}
FOLD = .5                                    # roof fold: the base ridge sits this fraction of the half width nearer the camera
TWIST = .9                                   # bent leaves turn this far out of the picture plane (one edge nearer, the other farther; sign 'tw')
NSIDE = 5
DEPTH = 2.2                                  # leaf leans (dz) are multiplied by this so the clump is round from the side (front view unchanged)
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift(cam, u, v, z):
    """the 3D point seen at picture (u, v) whose world z is z (camera yaw 0)"""
    ph, s = cam['ph'], cam['s']; x = (u - cam['u0']) / s; y = ((cam['v0'] - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def ground(cam, u, v):
    """the ground point (y = 0) seen at picture (u, v)"""
    z = (v - cam['v0']) / (cam['s'] * np.sin(cam['ph'])); return lift(cam, u, v, z)
def fix_facing(Vv, F, D, out_from=None):
    F = np.array(F, np.int64); nrm = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]])
    if out_from is None: bad = nrm @ D < 0
    else: bad = np.einsum('ij,ij->i', nrm, Vv[F].mean(1) - out_from) < 0
    F[bad] = F[bad][:, ::-1]; return F
def blade(cam, d):
    """one leaf from its picture trace -> v, f, t = position along the leaf 0 (base) .. 1 (tip)"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']
    sp = np.asarray(d['sp'], np.float64); n = len(sp)
    a0, b0 = (sp[0, 0] - cam['u0']) / s, (cam['v0'] - sp[0, 1]) / s; dep0 = -U[1] * b0 / D[1]       # base on the ground
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]; fr = L / L[-1]
    z0 = U[2] * b0 + D[2] * dep0; bb = (cam['v0'] - sp[:, 1]) / s
    dep = (z0 + fr * d['dz'] * DEPTH - U[2] * bb) / D[2]
    P = lambda uv, dd: V.pic_point(cam, uv[0], uv[1], dd)
    T_ = np.gradient(sp, axis=0) if n > 2 else np.repeat(np.diff(sp, axis=0), 2, 0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N = np.stack([-T_[:, 1], T_[:, 0]], 1)
    if d.get('flat'):
        w = d['w'][0]; Vv = [P(sp[0] + N[0] * w, dep[0]), P(sp[0] - N[0] * w, dep[0]), P(sp[1], dep[1])]; F = [(0, 1, 2)]; t = [0, 0, 1]
    elif d.get('fold'):
        w = d['w'][0]; Vv = [P(sp[0] + N[0] * w, dep[0]), P(sp[0], dep[0] + FOLD * w / s), P(sp[0] - N[0] * w, dep[0]), P(sp[1], dep[1])]
        F = [(0, 1, 3), (1, 2, 3)]; t = [0, 0, 0, 1]
    else:
        Vv = []; t = []
        for i in range(n - 1):
            w = d['w'][i]; q = d.get('tw', 1) * TWIST * w / s
            Vv += [P(sp[i] + N[i] * w, dep[i] + q), P(sp[i] - N[i] * w, dep[i] - q)]; t += [fr[i]] * 2
        Vv.append(P(sp[-1], dep[-1])); t.append(1.)
        F = [(0, 1, 3), (0, 3, 2), (2, 3, 4)]
    Vv = np.array(Vv, F32); Vv[:, 1] = np.maximum(Vv[:, 1], 0)
    return Vv, fix_facing(Vv, F, D), np.array(t, F32)
def strip(a, b, wa, wb, D):
    """twisted strip from a (bottom centre) to b (top centre), half widths wa, wb (m)"""
    c = np.sqrt(.5); ea = np.array([c, 0, c]); eb = np.array([c, 0, -c])
    Vv = np.array([a - ea * wa, a + ea * wa, b - eb * wb, b + eb * wb], F32)
    return Vv, fix_facing(Vv, [(0, 1, 3), (0, 3, 2)], D)
def head(a, b, r, D):
    """5-sided faceted cattail head from a (bottom centre) to b (top centre), radius r (m); one corner toward the camera; open bottom"""
    e = (b - a) / np.linalg.norm(b - a); n1 = np.cross(e, [1., 0, 0]); n1 /= np.linalg.norm(n1); n2 = np.cross(n1, e)   # n1 ~ toward the camera
    ang = np.arange(NSIDE) * 2 * np.pi / NSIDE; ring = np.cos(ang)[:, None] * n1 + np.sin(ang)[:, None] * n2
    Vv = np.vstack([a + r * ring, b + r * .92 * ring]).astype(F32); F = []
    for i in range(NSIDE):
        j = (i + 1) % NSIDE; F += [(i, j, NSIDE + j), (i, NSIDE + j, NSIDE + i)]
    F += [(NSIDE, NSIDE + 1, NSIDE + 2), (NSIDE, NSIDE + 2, NSIDE + 3), (NSIDE, NSIDE + 3, NSIDE + 4)]
    c = (a + b) / 2; return Vv, fix_facing(Vv, F, D, out_from=c)
def cattail(cam, d):
    """stem, head, spike of one cattail -> {'s'..: (v, f, t)} with t = sway share (stem 0 .. 1 at the head)"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']
    g = ground(cam, d['u'], cam['v0'] + d['z'] * s * np.sin(cam['ph'])); g[2] = d['z']
    z1 = d['z'] + d['dz'][0]; z2 = z1 + d['dz'][1]; z3 = z2 + d['dz'][2]
    hb = lift(cam, *d['hb'], z1); ht = lift(cam, *d['ht'], z2); tp = lift(cam, *d['tip'], z3)
    ws, wh, wk = (x / s for x in d['w'])
    sv, sf = strip(g, hb, ws, ws * .8, D); hv, hf = head(hb, ht, wh, D); kv, kf = strip(ht, tp, wk, wk * .7, D)
    ts = np.array([0, 0, 1, 1], F32)
    return {'s': (sv, sf, ts), 'h': (hv, hf, np.ones(len(hv), F32)), 'k': (kv, kf, np.ones(len(kv), F32))}
def stone(cam, d):
    """a stone on the ground: big = 3-sided block with a flat top (7 tris), small = squat 3-sided lump (3 tris)"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']; c = ground(cam, d['u'], d['v'])
    a0 = np.radians(d['turn']); ang = a0 + np.arange(3) * 2 * np.pi / 3
    ring = np.stack([np.sin(ang), np.zeros(3), np.cos(ang)], 1); h = d['h'] / s
    if 'rt' in d:
        tr = np.stack([np.sin(ang + .35), np.zeros(3), np.cos(ang + .35)], 1)
        Vv = np.vstack([c + ring * d['rb'] / s, c + tr * d['rt'] / s + [0, h, 0]]).astype(F32)
        F = [(3, 4, 5)] + [f for i in range(3) for f in ((i, (i + 1) % 3, 3 + (i + 1) % 3), (i, 3 + (i + 1) % 3, 3 + i))]
    else:
        Vv = np.vstack([c + ring * d['rb'] / s, c + [-.15 * d['rb'] / s, h, -.1 * d['rb'] / s]]).astype(F32)
        F = [(0, 1, 3), (1, 2, 3), (2, 0, 3)]
    cc = Vv.mean(0); cc[1] = h * .3; return Vv, fix_facing(Vv, F, D, out_from=cc), np.zeros(len(Vv), F32)
def build(cam=None, blades=BLADES0, cats=CATS0, stones=STONES0):
    """all game shapes: {name: (v, f, t)}; leaves l*, stems s*, heads h*, spikes k*, stones r*"""
    cam = cam_of(cam); out = {k: blade(cam, d) for k, d in blades.items()}
    for k, d in cats.items():
        for p, x in cattail(cam, d).items(): out[p + k] = x
    for k, d in stones.items(): out[k] = stone(cam, d)
    return out
