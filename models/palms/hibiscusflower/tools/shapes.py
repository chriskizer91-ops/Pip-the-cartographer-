# Hibiscus flower game shapes (low poly, built straight from picture traces of the K1 drawing, middle row fourth).
#  petals p1..p5 : one big five-petal flower. Each petal is a fan round a mid point M (half way out, raised a little so the
#                  petal shows a fold as drawn): centre C - notch - 3 rim points - notch - C.        5 x 6 = 30 triangles
#                  Rim and notch points are traced on the drawn outline (NOTCH0 / RIM0), then fitted.
#  stamen        : the yellow column - a 3-sided tube on 3 rings (2 segments, open ends hidden in the throat / the head)
#                  plus a 3-sided bipyramid head (the drawn knobby stigma cluster).                   12 + 6 = 18 triangles
#  l1..l3        : three leaves behind the flower (upper right, lower right, lower centre): base B (hidden under the petals,
#                  pulled in behind the flower's heart so the leaves join the flower from every side),
#                  two side points, a raised midrib point M and the tip T, folded along the midrib.   3 x 4 = 12 triangles
#                                                                                            total 60 triangles
# Lifting picture traces into 3D: the flower face is a plane through the flower centre whose normal leans 40 deg up from the
# front (+z) - the drawn flower is a little squashed top-to-bottom (190 / 208 px), which at the sheet's 15 deg camera pitch
# means about 40 deg. A picture point (u, v) with an offset o (px, along that normal) is the point of the offset plane under
# that pixel. The leaves lie on a parallel plane 18 px behind; the stamen rises out of the throat toward the viewer.
import numpy as np
import views as V
F32 = np.float32
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=100.0, u0=1336.7, v0=598.3)     # u0, v0 = the flower centre on the sheet
ELEV = np.radians(40.0)
g2s = lambda pts: [(1215 + x / 3.0, 470 + y / 3.0) for x, y in pts]          # traced on dbg/grid.png (3x zoom of REG)
OFF_C, OFF_M, OFF_LEAF, FOLD = -12.0, 4.0, -18.0, 4.0                         # px offsets along the face normal
# petal layering, as drawn: the bottom petal lies over its two neighbours, the right petal over the top one, the upper-left over the
# lower-left (p1 top, p2 upper-left, p3 lower-left, p4 bottom, p5 right); each level lifts a petal's rim 3 px toward the front
LEVEL = [1, 2, 1, 3, 2]; LIFT = 3.0
MIDF = .52                                                                    # petal mid point: this fraction of the rim radius
# stamen: centre line (grid px), depth offsets (px), tube half width (px); head: stem top -> tip, half width, offsets
STEM0 = g2s([(362, 380), (335, 285), (292, 205)]); STEM_OFF = [OFF_C, 22.0, 40.0]; STEM_W = 3.2
HEAD0 = dict(a=g2s([(300, 215)])[0], b=g2s([(215, 45)])[0], w=13.0, oa=38.0, ob=50.0)
# leaves: base (hidden), side a, tip, side b (grid px)
LEAVES0 = {
    'l1': g2s([(470, 300), (575, 200), (805, 245), (660, 345)]),
    'l2': g2s([(450, 500), (660, 455), (720, 668), (470, 590)]),
    'l3': g2s([(380, 470), (270, 580), (315, 700), (450, 590)]),
}
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift(cam, u, v, o=0.0):
    """the point seen at picture (u, v) on the face plane offset o px along its normal (origin = the flower centre)"""
    ph, s = cam['ph'], cam['s']; R, U, D = V.cam_vectors(cam['th'], ph); nf = np.array([0, np.sin(ELEV), np.cos(ELEV)])
    a = (u - cam['u0']) / s; b = (cam['v0'] - v) / s; d = (o / s - a * (R @ nf) - b * (U @ nf)) / (D @ nf)
    return R * a + U * b + D * d
# petal traces on dbg/grid.png: the 5 notch points (where neighbouring petals meet on the outline; p1 top, p2 upper-left,
# p3 lower-left, p4 bottom, p5 right; notch i starts petal i) and 3 rim corners per petal, counter-clockwise
NOTCH0 = g2s([(455, 285), (300, 190), (195, 360), (275, 575), (590, 500)])
RIM0 = [g2s(r) for r in ([(562, 150), (455, 55), (330, 105)],      # p1 top
                         [(150, 178), (42, 280), (70, 378)],       # p2 upper-left
                         [(100, 392), (55, 480), (105, 625)],      # p3 lower-left
                         [(380, 552), (490, 535), (580, 505)],     # p4 bottom
                         [(665, 430), (630, 300), (555, 265)])]    # p5 right
def default_petals(): return dict(notch=[list(p) for p in NOTCH0], rim=[[list(p) for p in r] for r in RIM0])
def petals(cam, P):
    """5 petals -> {name: (v, f)}"""
    out = {}; cu, cv = cam['u0'], cam['v0']; N = np.asarray(P['notch'], float)
    for i in range(5):
        rim = [N[i]] + [np.asarray(p, float) for p in P['rim'][i]] + [N[(i + 1) % 5]]
        mp = np.array([cu, cv]) + (np.asarray(P['rim'][i][1]) - [cu, cv]) * MIDF; lv = LEVEL[i] * LIFT
        # a notch is shared by two petals: both use the higher petal's lift there, so the edges from the centre to the notch
        # meet exactly (no crack between neighbouring petals)
        no = [max(LEVEL[i], LEVEL[i - 1]) * LIFT, max(LEVEL[i], LEVEL[(i + 1) % 5]) * LIFT]
        Vv = [lift(cam, cu, cv, OFF_C), lift(cam, *mp, OFF_M + .5 * lv), lift(cam, *rim[0], no[0])] + \
             [lift(cam, u, v, lv) for u, v in rim[1:4]] + [lift(cam, *rim[4], no[1])]
        # 0 = C, 1 = M, 2..6 = rim (notch, 3 rim, notch)
        F = [(0, 2, 1), (1, 2, 3), (1, 3, 4), (1, 4, 5), (1, 5, 6), (0, 1, 6)]
        out['p%d' % (i + 1)] = face_front(np.array(Vv, F32), np.array(F, np.int64))
    return out
def face_front(v, f):
    """turn every triangle to face the front side of the flower (the face normal side)"""
    nf = np.array([0, np.sin(ELEV), np.cos(ELEV)]); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = f.copy(); bad = n @ nf < 0; f[bad] = f[bad][:, ::-1]; return v.astype(F32), f
def stamen(cam, stem=STEM0, head=HEAD0):
    s = cam['s']; C = [lift(cam, u, v, o) for (u, v), o in zip(stem, STEM_OFF)]; C = np.array(C)
    P = []; F = []
    for i, c in enumerate(C):
        t = C[min(i + 1, 2)] - C[max(i - 1, 0)]; t /= np.linalg.norm(t)
        a = np.cross(t, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(t, a)
        for k in range(3):
            th = 2 * np.pi * k / 3 + np.pi / 2; P.append(c + (STEM_W / s) * (np.cos(th) * a + np.sin(th) * b))
    for i in range(2):
        for k in range(3):
            p, p1, q, q1 = i * 3 + k, i * 3 + (k + 1) % 3, (i + 1) * 3 + k, (i + 1) * 3 + (k + 1) % 3; F += [(p, p1, q1), (p, q1, q)]
    A = lift(cam, *head['a'], head['oa']); B = lift(cam, *head['b'], head['ob']); t = B - A; L = np.linalg.norm(t); t /= L
    a = np.cross(t, [0, 0, 1.]); a /= np.linalg.norm(a); b = np.cross(t, a); m = A + t * L * .45; o = len(P)
    P += [A, B] + [m + (head['w'] / s) * (np.cos(th) * a + np.sin(th) * b) for th in (np.pi / 2, np.pi / 2 + 2.094, np.pi / 2 + 4.189)]
    for k in range(3): F += [(o, o + 2 + k, o + 2 + (k + 1) % 3), (o + 1, o + 2 + (k + 1) % 3, o + 2 + k)]
    v = np.array(P, F32); f = np.array(F, np.int64)
    # outward: away from the column's centre line
    def cen(x):
        best = None
        for p0, p1 in ((C[0], C[1]), (C[1], C[2]), (A, B)):
            d = p1 - p0; tt = np.clip((x - p0) @ d / (d @ d), 0, 1); q = p0 + d * tt
            if best is None or np.linalg.norm(x - q) < np.linalg.norm(x - best): best = q
        return best
    c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); ins = np.array([cen(x) for x in c])
    bad = (n * (c - ins)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    return v, f
def leaf(cam, pts):
    """base, side a, tip, side b (picture) -> v, f (4 triangles), t (0 base .. 1 tip)"""
    B, A, T, Bb = [np.asarray(p, float) for p in pts]; M = B + (T - B) * .5
    B = np.array([cam['u0'], cam['v0']]) + (B - [cam['u0'], cam['v0']]) * .4      # the stalk end tucks in behind the flower's heart
    v = [lift(cam, *B, OFF_C - 6), lift(cam, *A, OFF_LEAF - FOLD), lift(cam, *T, OFF_LEAF), lift(cam, *Bb, OFF_LEAF - FOLD), lift(cam, *M, OFF_LEAF + FOLD)]
    f = np.array([(0, 1, 4), (0, 4, 3), (4, 1, 2), (4, 2, 3)], np.int64); v, f = face_front(np.array(v, F32), f)
    return v, f, np.array([0, .55, 1, .55, .5], F32)
def build(cam=None, P=None, leaves=LEAVES0, stem=STEM0, head=HEAD0):
    """all game shapes: {'p1'..'p5': (v, f), 'stamen': (v, f), 'l1'..'l3': (v, f, t)}"""
    cam = cam_of(cam); P = P or default_petals(); out = petals(cam, P); out['stamen'] = stamen(cam, stem, head)
    for k, d in leaves.items(): out[k] = leaf(cam, d)
    return out
