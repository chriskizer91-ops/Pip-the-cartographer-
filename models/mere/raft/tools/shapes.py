# Log raft game shapes (low poly, K4 wetland kit, middle row, middle), built in metres in the model frame
# (base y = 0 = the log bottoms, footprint centred at x = z = 0, logs along z, the cut log ends = drawn front at +z).
#   logs     five 8-sided logs side by side (flat top face, so the deck is flat), each 8 sides + 2 end caps,
#            minus the side faces pressed flat against the next log (never seen): 5 x 28 - 8 x 2 = 124
#   bars     two square cross-sticks lying on the logs near the front and back ends: 2 x 12                    24
#   ropes    the rope lying along each cross-stick between its two lashings: 3-sided, 1 segment, ends buried     12
#            in the lashings: 2 x 6
#   lash     four rope lashings (each end of each cross-stick, round the outer log): a tent-shaped collar over    96
#            the top and sides of the log and over the stick: 3 arcs of 6 points (buried, out, buried)
#            = 2 bands x 5 x 2 + 2 end caps x 2: 4 x 24
#   pole     the punting pole, its own piece: square stick 4 sides + 2 caps                                      12
#   Total 260 triangles (the lashing end caps are single triangles).
# The pole's foot is wedged in the groove between the 4th and 5th logs at their front ends (picture point fb, x = 1.5 log widths:
# the drawing puts it there, below the deck top); its tip is the picture point ft in the same x (the pole leans straight back).
import numpy as np
import views as V, geo as G
F32 = np.float32; NLOG = 5
P0 = dict(th=np.radians(31.5), ph=np.radians(22.2), s=90.4, u0=754.5, v0=567.8, d=.615, L=3.31,   # start: a first fit of the logs
          zf=1.09, zb=-1.18, cw=.052, xe=(-1.55, 1.71, -1.43, 1.59),     # cross-sticks: front z, back z, half size, end x (front L, R, back L, R)
          rr=.075, lw=.07, rl=.1,                                    # rope radius, lashing half width (along z), lashing bulge
          fb=(750., 589.), ft=(869., 365.), pw=.056)                 # pole: foot and tip picture points, half width
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
def at_height(cam, u, v, y):
    """the point seen at picture (u, v) whose world height is y"""
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); a = (u - cam['u0']) / cam['s']; b = (cam['v0'] - v) / cam['s']
    dep = (y - U[1] * b) / D[1]; return R * a + U * b + D * dep
def at_x(cam, u, v, x):
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); a = (u - cam['u0']) / cam['s']; b = (cam['v0'] - v) / cam['s']
    dep = (x - R[0] * a - U[0] * b) / D[0]; return R * a + U * b + D * dep
K8 = 1 / np.cos(np.pi / 8)
def oct2(r):
    """8-gon (flat top / sides) in the (x, y) plane, radius to the flats r"""
    a = np.radians(22.5 + 45 * np.arange(8)); return np.stack([np.cos(a), np.sin(a)], 1) * r * K8
def prism(C0, C1, prof, E1, E2):
    """closed prism along C0 -> C1 with a convex 2D profile (K, 2) in the (E1, E2) plane: K sides x 2 + 2 caps x (K - 2)"""
    K = len(prof); Vv = [np.asarray(C0) + p[0] * E1 + p[1] * E2 for p in prof] + [np.asarray(C1) + p[0] * E1 + p[1] * E2 for p in prof]
    F = G.band(0, K, K) + [(0, k, k + 1) for k in range(1, K - 1)] + [(K, K + k, K + k + 1) for k in range(1, K - 1)]
    c = (np.asarray(C0) + np.asarray(C1)) / 2; return G.orient_out(np.array(Vv), F, c)
def log_x(P, i): return (i - (NLOG - 1) / 2) * P['d']
def logs(P):
    d, L = P['d'], P['L']; out = []
    for i in range(NLOG):
        x = log_x(P, i); v, f = prism((x, d / 2, -L / 2), (x, d / 2, L / 2), oct2(d / 2), np.array([1., 0, 0]), np.array([0, 1., 0]))
        n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        hide = ((n[:, 0] < -.99) & (i > 0)) | ((n[:, 0] > .99) & (i < NLOG - 1))     # side faces pressed against the next log: never seen
        out.append((v, f[~hide]))
    return G.merge(out)
def bar_y(P): return P['d'] + P['cw']
def bars(P):
    cw = P['cw']; sq = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float) * cw; out = []
    for z, (xa, xb) in ((P['zf'], P['xe'][:2]), (P['zb'], P['xe'][2:])):
        out.append(prism((xa, bar_y(P), z), (xb, bar_y(P), z), sq, np.array([0, 1., 0]), np.array([0, 0, 1.])))
    return G.merge(out)
TRI = np.array([(np.cos(a), np.sin(a)) for a in np.radians([90, 210, 330])])
def ropes(P):
    rr = P['rr']; out = []; xa, xb = log_x(P, 0), log_x(P, NLOG - 1)
    for z in (P['zf'], P['zb']):
        y = P['d'] + 2 * P['cw'] + rr * .2; zz = z                       # thicker than the stick and centred on it: the drawing shows mostly rope
        out.append(G.tube(np.array([(xa, y, zz), (xb, y, zz)]), TRI * rr, np.array([[0, 0, 1.]] * 2), np.array([[0, 1., 0]] * 2)))
    return G.merge(out)
def lash_one(P, x, z):
    """tent collar round the log at x, over the cross-stick at z: 3 arcs of 6 points (buried at z - lw, out at z, buried at z + lw)"""
    d, cw, rl, lw = P['d'], P['cw'], P['rl'], P['lw']; R8 = d / 2 * K8; yc = d / 2
    ang = np.radians([-112.5, -67.5, -22.5, 22.5, 67.5, 112.5])                      # from the top (+y), round toward +x
    def arc(out, zz):
        pts = []
        for k, a in enumerate(ang):
            if k in (2, 3):     # top two: over the cross-stick
                hx = d / 2 * np.tan(np.pi / 8) + out; y = (d + 2 * cw + out) if out > 0 else d - .008
                pts.append((x + np.sign(a) * hx, y, zz))
            else:
                r = R8 + out; pts.append((x + r * np.sin(a), yc + r * np.cos(a), zz))
        return pts
    A = arc(-.008, z - lw); B = arc(rl, z); C = arc(-.008, z + lw); Vv = np.array(A + B + C); F = []
    for a0, b0 in ((0, 6), (6, 12)):
        for k in range(5): F += [(a0 + k, a0 + k + 1, b0 + k + 1), (a0 + k, b0 + k + 1, b0 + k)]
    F = np.array(F, np.int64); cen = Vv[F].mean(1)
    # inside = the nearest point on the log's axis-ish (the log centre line, raised to the stick for the top faces)
    inside = np.stack([np.full(len(F), x), np.where(cen[:, 1] > d, d + cw * .5, yc), cen[:, 2]], 1)
    v, f = G.orient_out(Vv, F, inside)
    caps = np.array([(0, 6, 12), (5, 11, 17)], np.int64); vc, fc = G.orient_out(Vv, caps, np.array([[x, yc, z], [x, yc, z]]))
    return G.merge([(v, f), (vc, fc)])
def lash(P):
    xs = (log_x(P, 0), log_x(P, NLOG - 1)); return G.merge([lash_one(P, x, z) for z in (P['zf'], P['zb']) for x in xs])
def pole_ends(P):
    cam = cam_of(P); B = at_x(cam, *P['fb'], 1.5 * P['d']); T = at_x(cam, *P['ft'], B[0]); return B, T
def pole(P):
    B, T = pole_ends(P); t = T - B; t /= np.linalg.norm(t); e1 = np.cross(t, [0, 1., 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, t)
    sq = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float) * P['pw']; return prism(B, T, sq, e1, e2)
def build(P=None):
    P = P0 if P is None else P
    return {'logs': logs(P), 'bars': bars(P), 'ropes': ropes(P), 'lash': lash(P), 'pole': pole(P)}
def tojson(P): return {k: (np.asarray(v, float).tolist() if isinstance(v, (tuple, list, np.ndarray)) else float(v)) for k, v in P.items()}
def unjson(d):
    P = dict(d)
    for k in ('xe', 'fb', 'ft'): P[k] = tuple(d[k])
    return P
if __name__ == '__main__':
    p = build(); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()))
