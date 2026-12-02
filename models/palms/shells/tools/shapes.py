# Seashell cluster game shapes (low poly, built straight from picture measurements of the K1 drawing, bottom row third).
# The drawing is an orthographic camera (yaw 0, the K1 sheet's 15 deg pitch), so every shape is laid out in PICTURE space (u, v in
# sheet pixels) and lifted into 3D: depths only change where things sit front-to-back, never the outline.
#  big   - the big standing scallop: hinge at the bottom, a fan of 6 ribs-groups up to the top rim; front = hinge fan to a middle ring
#          (6) + middle ring to rim band (12), pushed toward the viewer (domed); flat back (6); the square "ears" at the hinge (2) = 26
#  conch - the spiral shell lying on its side: spire tip -> spire whorl ring -> body whorl ring -> siphon tip, 6 sides (6+12+6) = 24
#  pink  - small pink scallop, hinge at the top, rim at the bottom, open cup (front dome only): 5 + 10 = 15
#  cream - small cream scallop, same build = 15                                                                       total 80
# Each shell is first laid on a plane leaning back by `lean` (deg from vertical) through depth 0, domed toward the viewer by
# `bulge` (sliding along the view ray, so the outline stays), then slid along the view ray until its lowest point touches y = 0.
import numpy as np
import views as V
F32 = np.float32
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=450.0, u0=832.0, v0=960.0)
# picture measurements (sheet px, dbg/grid.png): H = hinge, R = rim points (left to right), a = where the middle ring sits between
# hinge and rim (fraction), w = middle ring widened about the hinge-to-rim-centre line, bulge = dome height (fraction of the shell's
# picture size), lean = plane tilt back from vertical (deg)
SHELLS0 = {
 'big':   dict(H=(833., 896.), R=[(757., 860.), (764., 830.), (788., 808.), (830., 797.), (868., 806.), (897., 829.), (913., 868.)],
               a=.55, w=1.0, bulge=.16, lean=25., ears=[(806., 888.), (861., 888.), (862., 919.), (808., 918.)]),
 'pink':  dict(H=(920., 889.), R=[(872., 922.), (883., 943.), (907., 954.), (935., 953.), (957., 941.), (968., 922.)],
               a=.5, w=1.2, bulge=.22, lean=55.),
 'cream': dict(H=(850., 928.), R=[(815., 956.), (825., 968.), (846., 974.), (866., 972.), (880., 965.), (885., 955.)],
               a=.5, w=1.2, bulge=.22, lean=55.),
 'conch': dict(T=(696., 886.), C1=(726., 906.), r1=36., C2=(766., 913.), r2=44., S=(815., 945.)),
}
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift(cam, u, v, d=0.):
    return V.pic_point(cam, u, v, d)
def on_plane(cam, uv, n, p0):
    """3D point seen at picture uv lying on the plane through p0 with normal n"""
    _, _, D = V.cam_vectors(cam['th'], cam['ph']); A = lift(cam, *uv, 0.); return A + D * (np.dot(n, p0 - A) / np.dot(n, D))
def orient(v, f, c):
    v = np.asarray(v, F32); f = np.asarray(f, np.int64).copy(); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = (n * (v[f].mean(1) - c)).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return v, f
def fan(cam, d, back=False):
    _, _, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']
    H = np.array(d['H']); R = np.array(d['R']); k = len(R) - 1; lean = np.radians(d['lean'])
    n = np.array([0, np.sin(lean), np.cos(lean)]); p0 = lift(cam, *R.mean(0))
    cen = R.mean(0); ax = cen - H; ax /= np.linalg.norm(ax); M = []
    for r in R:
        m = H + d['a'] * (r - H); off = m - (H + np.dot(m - H, ax) * ax); M.append(m + (d['w'] - 1) * off)
    size = np.linalg.norm(R[0] - R[-1]) / s
    Hv = on_plane(cam, H, n, p0); Rv = [on_plane(cam, r, n, p0) for r in R]
    Mv = [on_plane(cam, m, n, p0) + D * d['bulge'] * size * np.sin(np.pi * (.25 + .5 * i / k)) / np.sin(np.pi * .75) for i, m in enumerate(M)]
    v = [Hv] + Mv + Rv; f = []
    for i in range(k):
        f.append((0, 1 + i, 2 + i))
        f += [(1 + i, 2 + k + i, 3 + k + i), (1 + i, 3 + k + i, 2 + i)]
    v = np.array(v); c = v.mean(0) - D * size           # facing the viewer: orient from a point behind
    v, f = orient(v, f, c); f = list(map(tuple, f))
    if back:                                             # flat back: hinge to rim fan, facing away
        bf = [(0, 2 + k + i + 1, 2 + k + i) for i in range(k)]
        bv, bf = orient(v, bf, v.mean(0) + D * size); f += list(map(tuple, bf))
    if 'ears' in d:                                      # the square ears at the hinge, a little in front of the fan
        e = [on_plane(cam, p, n, p0) + D * .25 * d['bulge'] * size for p in d['ears']]; b = len(v); v = np.vstack([v, e])
        ef = [(b, b + 1, b + 2), (b, b + 2, b + 3)]; _, ef = orient(v, ef, v[b:].mean(0) - D * size); f += list(map(tuple, ef))
    return np.asarray(v, F32), np.array(f, np.int64)
def conch(cam, d, sides=6):
    R_, U_, D = V.cam_vectors(cam['th'], cam['ph']); s = cam['s']
    T, C1, C2, S = (np.array(d[k]) for k in ('T', 'C1', 'C2', 'S')); v = [lift(cam, *T)]
    for C, r, a0, a1 in ((C1, d['r1'], T, C2), (C2, d['r2'], C1, S)):
        ax = (a1 - a0) / np.linalg.norm(a1 - a0); pp = np.array([-ax[1], ax[0]])      # picture perpendicular of the local axis
        n1 = R_ * pp[0] - U_ * pp[1]; c = lift(cam, *C)
        for j in range(sides):
            t = 2 * np.pi * j / sides; v.append(c + r / s * (np.cos(t) * n1 + np.sin(t) * D))
    v.append(lift(cam, *S)); v = np.array(v); f = []; e = 1 + 2 * sides
    for j in range(sides):
        j1 = (j + 1) % sides; f.append((0, 1 + j, 1 + j1)); f += [(1 + j, 1 + sides + j, 1 + sides + j1), (1 + j, 1 + sides + j1, 1 + j1)]
        f.append((e, 1 + sides + j1, 1 + sides + j))
    c = (lift(cam, *C1) + lift(cam, *C2)) / 2; return orient(v, f, c)
def ground(cam, v):
    _, _, D = V.cam_vectors(cam['th'], cam['ph']); return v + D * (-v[:, 1].min() / D[1])
def build(cam=None, shells=SHELLS0):
    """{'big', 'conch', 'pink', 'cream': (v, f)} in the drawing's frame, each resting on y = 0"""
    cam = cam_of(cam); out = {}
    for n in ('big', 'conch', 'pink', 'cream'):
        d = shells[n]; v, f = conch(cam, d) if n == 'conch' else fan(cam, d, back=(n == 'big'))
        out[n] = (ground(cam, v).astype(F32), f)
    return out
if __name__ == '__main__':
    p = build()
    for n, (v, f) in p.items(): print(n, len(f), 'tris  y', v[:, 1].min().round(3), v[:, 1].max().round(3), ' z', v[:, 2].min().round(3), v[:, 2].max().round(3))
    print('total', sum(len(f) for v, f in p.values()))
