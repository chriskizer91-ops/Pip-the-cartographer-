# Driftwood game shapes (low poly, from picture measurements of the K1 drawing, bottom row fourth: dbg/grid.png).
# A weathered pale log lying on the ground, its hollow end at the front left, running back to the right, with two long branches and one
# short stub. Every limb is a faceted tube through picture points (u, v) given at a chosen height y above the ground (the K1 sheet's
# 15 deg camera then fixes its depth), so its picture outline is exactly where it is drawn.
#   main   : 5-sided tube, 4 segments (40) + far end cap (3)          the log, thick at the hollow end, tapering to the right tip
#   hollow : rim (10) + inner sleeve (10) + inner back wall (3)       the open, hollow front-left end
#   upper  : 5-sided tube, 2 segments (20) + end cap (3)              the long branch running back to the right, its tip propped up
#   rise   : 4-sided tube, 2 segments (16) + end cap (2)              the branch rising up to the right
#   stub   : 4-sided tube, 1 segment (8) + end cap (2)                the short broken stub on top
#                                                                                                        total 117 triangles
import numpy as np
F32 = np.float32
# camera of the drawing (orthographic, yaw 0): the K1 sheet's 15 deg pitch (same as every other K1 model); s = px per metre (sculpt.py
# rescales to the card's ~2.5 m anyway), u0 / v0 = the picture point of the model origin before centring
CAM0 = dict(th=0.0, ph=np.radians(15.0), s=172.0, u0=1270.0, v0=985.0)
# limbs: sides, then nodes (u, v, picture radius px, where): 'g' = resting on the ground (its depth follows from its picture row);
# 'a' = on the log's centre line (a branch's first node, hidden inside the log, so branches need no welding: its depth is the log's
# depth there); a number = depth (m) behind the branch's first node (+ = further back). Heights then follow from the picture rows.
LIMBS = {
    'main':  (5, [(1085., 927., 52., 'g'), (1125., 924., 48., 'g'), (1210., 920., 40., 'g'), (1320., 912., 26., 'g'), (1477., 915., 15., 'g')]),
    'upper': (5, [(1250., 900., 24., 'a'), (1360., 868., 19., .30), (1462., 846., 17., .55)]),
    'rise':  (4, [(1272., 895., 18., 'a'), (1312., 851., 15., .10), (1352., 812., 14., .22)]),
    'stub':  (4, [(1207., 893., 12., 'a'), (1224., 863., 7., .04)]),
}
HOLLOW = dict(rim=.64, depth=.42, inner=.56)    # inner opening radius (fraction of the end radius), sleeve depth (m), back-wall radius
BOT = np.cos(np.radians(36))                    # a 5-sided ring with a corner on top rests on its flat bottom face at 0.81 r
def cam_of(c=None): return dict(CAM0) if c is None else c
def lift_z(cam, u, v, z):
    """the point seen at picture (u, v) at depth z (world z)"""
    ph, s = cam['ph'], cam['s']; x = (u - cam['u0']) / s; y = ((cam['v0'] - v) / s + z * np.sin(ph)) / np.cos(ph); return np.array([x, y, z])
def lift(cam, u, v, y):
    """the point seen at picture (u, v) at height y above the ground"""
    ph, s = cam['ph'], cam['s']; x = (u - cam['u0']) / s; z = (y * np.cos(ph) - (cam['v0'] - v) / s) / np.sin(ph); return np.array([x, y, z])
def frames(P):
    T = np.zeros_like(P)
    for i in range(len(P)):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; T[i] = (b - a) / np.linalg.norm(b - a)
    out = []
    for t in T:
        up = np.array([0., 1, 0]) - t * t[1]; up /= np.linalg.norm(up); sd = np.cross(t, up); out.append((t, up, sd))
    return out
def ring(c, fr, r, k, rot=0.):
    t, up, sd = fr; a = np.radians(90 + rot + 360 / k * np.arange(k)); return c + r * (np.cos(a)[:, None] * sd + np.sin(a)[:, None] * up)
def tube(cam, sides, nodes, cap_end=True, open_start=True, axis=None):
    s = cam['s']; P = []; R = []; z0 = None
    for u, v, r, h in nodes:
        rm = r / s
        if h == 'g': p = lift(cam, u, v, rm * BOT)
        elif h == 'a': x = (u - cam['u0']) / s; z0 = float(np.interp(x, axis[:, 0], axis[:, 2])); p = lift_z(cam, u, v, z0)
        else: p = lift_z(cam, u, v, z0 - float(h))
        P.append(p); R.append(rm)
    P = np.array(P); FR = frames(P); Vs = [ring(P[i], FR[i], R[i], sides) for i in range(len(P))]; V_ = np.concatenate(Vs); F = []
    k = sides
    for i in range(len(P) - 1):
        for j in range(k):
            a, b, c, d = i * k + j, i * k + (j + 1) % k, (i + 1) * k + j, (i + 1) * k + (j + 1) % k; F += [(a, c, b), (b, c, d)]
    if cap_end:
        o = (len(P) - 1) * k; F += [(o, o + j, o + j + 1) for j in range(1, k - 1)]
    return V_, np.array(F, np.int64), P, R, FR
def orient_out(v, f, axis_pts):
    """flip faces so they point away from the limb's centre line (nearest axis point) / along the axis at the ends"""
    v = np.asarray(v, np.float64); f = f.copy(); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1)
    d = np.linalg.norm(c[:, None] - axis_pts[None], axis=2); near = axis_pts[d.argmin(1)]; bad = (n * (c - near)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]; return f
def dense_axis(P, n=40):
    return np.concatenate([P[i] + (P[i + 1] - P[i]) * np.linspace(0, 1, n)[:, None] for i in range(len(P) - 1)])
def build(cam=None, limbs=LIMBS):
    """{'main', 'hollow', 'upper', 'rise', 'stub': (v, f)} in the drawing's frame (before centring / scaling)"""
    cam = cam_of(cam); out = {}; main_ax = None
    for n, (k, nodes) in limbs.items():
        v, f, P, R, FR = tube(cam, k, nodes, axis=main_ax); ax = dense_axis(P)
        if n == 'main': main_ax = ax
        # the far end cap: push the axis point outward so the cap faces away along the limb
        ax = np.vstack([ax, P[-1] - FR[-1][0] * R[-1] * .5]); f = orient_out(v, f, ax)
        if n == 'main':
            ax0 = np.vstack([P[0] + FR[0][0] * R[0] * .5]); out['_main0'] = (P[0], FR[0], R[0])
        out[n] = (v.astype(F32), f)
    # hollow end: rim from the outer ring to an inner ring, a sleeve going into the log, and its back wall (all facing the opening)
    c0, fr, r0 = out.pop('_main0'); t = fr[0]; k = 5
    outer = ring(c0, fr, r0, k); inner = ring(c0 + t * .01, fr, r0 * HOLLOW['rim'], k); deep = ring(c0 + t * HOLLOW['depth'], fr, r0 * HOLLOW['inner'], k)
    v = np.concatenate([outer, inner, deep]); F = []
    for j in range(k):
        a, b = j, (j + 1) % k; F += [(a, b, k + a), (b, k + b, k + a)]                     # rim
        F += [(k + a, k + b, 2 * k + a), (k + b, 2 * k + b, 2 * k + a)]                   # sleeve
    F += [(2 * k, 2 * k + j, 2 * k + j + 1) for j in range(1, k - 1)]                     # back wall
    F = np.array(F, np.int64); n_ = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); cc = v[F].mean(1)
    rim = np.arange(len(F)) < 0; want = np.zeros((len(F), 3))
    for i in range(len(F)):
        if i % 4 < 2 and i < 4 * k: want[i] = -t                                          # rim faces out of the end
        elif i < 4 * k: want[i] = (c0 + t * ((cc[i] - c0) @ t)) - cc[i]                    # sleeve faces the hollow's axis
        else: want[i] = -t                                                                # back wall faces the opening
    bad = (n_ * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    out['hollow'] = (v.astype(F32), F)
    return out
NAMES = ('main', 'hollow', 'upper', 'rise', 'stub')
if __name__ == '__main__':
    p = build(); allv = np.concatenate([x[0] for x in p.values()])
    for n, (k, nodes) in LIMBS.items():
        P = tube(cam_of(), k, nodes, axis=dense_axis(tube(cam_of(), *LIMBS['main'])[2]))[2]; print(n, P.round(2).tolist())
    print({n: len(x[1]) for n, x in p.items()}, sum(len(x[1]) for x in p.values()), 'ptp', np.ptp(allv, 0).round(2), 'min y', allv[:, 1].min().round(3))
