# Bell buoy game shapes (low poly, K4 wetland kit, middle row, right), built in metres in the model frame
# (y = 0 is the waterline, the float centred at x = z = 0, the brass frame standing in the x-y plane, front +z, 1 unit = 1 m).
#   float    a 12-sided faceted float (a face to the front, as drawn): top cone fan (12), three bands (top rim -> widest ->
#            waterline -> bottom rim, 3 x 24), flat 12-sided bottom (10)                                                94
#   bracket  two square brass brackets on the float's top: 5 faces each (the bottom is sunk in the float)              20
#   post     two square bars: straight up from the bracket, then bent in to the ring (2 segments x 4 sides each)     32
#   ring     the top ring: 6 segments, 3-sided section (flat face to the front and back ridge), open in the middle   36
#   hanger   the bell's link: a 3-sided bar from the bell's crown up through the ring's bottom bar, capped              7
#   bell     8-sided bell: flat crown (6), crown -> shoulder -> low waist -> flared lip (3 x 16), the inside (8 fan)    62
#   clapper  a 4-sided drop hanging out of the mouth                                                                  8
#   Total 259 triangles. Pieces in the game: body (float, brackets, posts, ring) and bell (hanger, bell, clapper on a pivot).
import numpy as np
import views as V, geo as G
F32 = np.float32
P0 = dict(th=np.radians(2.), ph=np.radians(19.5), s=145., u0=1244., v0=605.,
          ya=.68, y1=.643, r1=.566, y2=.285, r2=.67, r3=.58, y4=-.14, r4=.47, yb=-.17,        # float profile (r = silhouette half width)
          bx=.37, bw=.12, bd=.10, by0=.60, by1=.82,                                         # brackets: x, half width, half depth, bottom, top
          px=.325, pw=.058, ye=1.24, pe=.12, yc=1.63, ro=.17, ri=.08, rt=.035,              # posts: x, half width, elbow y, end x; ring
          yt=1.418, rc=.097, ys=1.32, rs=.152, yw=1.12, rw=.185, yl=1.06, rl=.245, yi=1.24,  # bell profile; inside apex
          yk=.965, rk=.055, yk1=.895, hy=1.60)                                              # clapper widest y, radius, tip; hanger top
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
NF = 12
def ring12(y, r, N=NF): return G.oct_ring(y, r, r, N)
def floatb(P):
    R = [ring12(P['y1'], P['r1']), ring12(P['y2'], P['r2']), ring12(0., P['r3']), ring12(P['y4'], P['r4'])]
    Vv = np.vstack(R + [[(0, P['ya'], 0)]]); ap = len(Vv) - 1; F = []
    for k in range(3): F += G.band(k * NF, (k + 1) * NF, NF)
    F += G.fan(ap, 0, NF)
    b0 = 3 * NF; F += [(b0, b0 + k, b0 + k + 1) for k in range(1, NF - 1)]          # flat bottom (10)
    F = np.array(F); c = Vv[F].mean(1); ins = np.stack([np.zeros(len(F)), np.clip(c[:, 1], P['y4'], P['y1']), np.zeros(len(F))], 1)
    v, f = G.orient_out(Vv, F[:-(NF - 2)], ins[:-(NF - 2)]); return G.merge([(v, f), G.orient_dir(Vv, F[-(NF - 2):], (0, -1, 0))])
def box(c, h, faces=('top', 'front', 'back', 'left', 'right')):
    c = np.asarray(c, float); h = np.asarray(h, float)
    Vv = np.array([c + h * (sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    Q = {'top': (2, 3, 7, 6), 'front': (1, 5, 7, 3), 'back': (0, 2, 6, 4), 'left': (0, 1, 3, 2), 'right': (4, 6, 7, 5), 'bottom': (0, 4, 5, 1)}
    F = []
    for k in faces: a, b, cc, d = Q[k]; F += [(a, b, cc), (a, cc, d)]
    return G.orient_out(Vv, F, c)
def brackets(P):
    hy = (P['by1'] - P['by0']) / 2
    return G.merge([box((sx * P['bx'], P['by0'] + hy, 0), (P['bw'], hy, P['bd'])) for sx in (-1, 1)])
def bar(C, hw, hd):
    """square bar along a polyline C in the x-y plane: hw = half width in the plane, hd = half depth in z; mitred bends"""
    C = np.asarray(C, float); n = len(C); Z = np.array([0, 0, 1.]); Vv = []
    for i in range(n):
        if i == 0: t = C[1] - C[0]
        elif i == n - 1: t = C[-1] - C[-2]
        else:
            a = C[i] - C[i - 1]; b = C[i + 1] - C[i]; t = a / np.linalg.norm(a) + b / np.linalg.norm(b)
        t = t / np.linalg.norm(t); w = np.cross(Z, t); k = 1.
        if 0 < i < n - 1:
            a = (C[i] - C[i - 1]); a /= np.linalg.norm(a); k = 1 / max(.3, float(np.dot(a, t)))
        Vv += [C[i] + w * hw * k * sw + Z * hd * sd for sw, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F = []
    for i in range(n - 1): F += G.band(i * 4, (i + 1) * 4, 4)
    Vv = np.array(Vv); F = np.array(F); c = Vv[F].mean(1)
    # inside: nearest point on the centre line
    best = None
    for i in range(n - 1):
        a, b = C[i], C[i + 1]; d = b - a; tt = np.clip(((c - a) @ d) / (d @ d), 0, 1); p = a + tt[:, None] * d
        dist = np.linalg.norm(c - p, axis=1); best = (p, dist) if best is None else (np.where((dist < best[1])[:, None], p, best[0]), np.minimum(dist, best[1]))
    return G.orient_out(Vv, F, best[0])
def post_line(P, sx):
    a = np.radians(40); rm = (P['ro'] + P['ri']) / 2
    return [(sx * P['px'], P['by1'] - .06, 0), (sx * P['px'], P['ye'], 0), (sx * rm * np.cos(a) * .9, P['yc'] - rm * np.sin(a) * .9, 0)]
def posts(P): return G.merge([bar(post_line(P, sx), P['pw'], P['pw']) for sx in (-1, 1)])
def ring(P):
    yc, ro, ri, t = P['yc'], P['ro'], P['ri'], P['rt']; Vv = []
    for k in range(6):
        a = np.radians(60 * k); d = np.array([np.cos(a), np.sin(a), 0])
        Vv += [np.array([0, yc, 0]) + d * ri + (0, 0, t), np.array([0, yc, 0]) + d * ro + (0, 0, t), np.array([0, yc, 0]) + d * (ro + ri) / 2 - (0, 0, t)]
    F = []
    for k in range(6):
        a0, a1 = 3 * k, 3 * ((k + 1) % 6)
        for i in range(3):
            p, q = a0 + i, a0 + (i + 1) % 3; p1, q1 = a1 + i, a1 + (i + 1) % 3; F += [(p, q, q1), (p, q1, p1)]
    Vv = np.array(Vv); F = np.array(F); c = Vv[F].mean(1); d = c - (0, yc, 0); d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True)
    return G.orient_out(Vv, F, np.array([0, yc, 0]) + d * (ro + ri) / 2)
def hanger(P):
    r = .03; y0, y1 = P['yt'] - .03, P['hy']; Vv = []
    for y in (y0, y1):
        for a in np.radians([90, 210, 330]): Vv.append((np.cos(a) * r * 1.3, y, np.sin(a) * r))
    F = G.band(0, 3, 3); v, f = G.orient_out(np.array(Vv), F, np.array([[0, (y0 + y1) / 2, 0]] * len(F)))
    return G.merge([(v, f), G.orient_dir(Vv, [(3, 4, 5)], (0, 1, 0))])
def bell(P):
    N = 8; R = [G.oct_ring(P[y], P[r], P[r], N) for y, r in (('yt', 'rc'), ('ys', 'rs'), ('yw', 'rw'), ('yl', 'rl'))]
    Vv = np.vstack(R + [[(0, P['yi'], 0)]]); ap = len(Vv) - 1; F = []
    for k in range(3): F += G.band(k * N, (k + 1) * N, N)
    out = np.array(F); c = Vv[out].mean(1); ins = np.stack([np.zeros(len(out)), c[:, 1], np.zeros(len(out))], 1)
    parts = [G.orient_out(Vv, out, ins)]
    parts.append(G.orient_dir(Vv, [(0, k, k + 1) for k in range(1, N - 1)], (0, 1, 0)))                 # flat crown (6)
    parts.append(G.orient_dir(Vv, G.fan(ap, 3 * N, N), (0, -1, 0)))                                      # the inside (8)
    return G.merge(parts)
def clapper(P):
    r = P['rk']; Vv = [(0, P['yi'] - .1, 0)] + [(np.cos(a) * r, P['yk'], np.sin(a) * r) for a in np.radians([45, 135, 225, 315])] + [(0, P['yk1'], 0)]
    F = [(0, 1 + k, 1 + (k + 1) % 4) for k in range(4)] + [(5, 1 + k, 1 + (k + 1) % 4) for k in range(4)]
    return G.orient_out(np.array(Vv), F, (0, P['yk'], 0))
def build(P=None):
    P = P0 if P is None else P
    return {'float': floatb(P), 'bracket': brackets(P), 'post': posts(P), 'ring': ring(P), 'hanger': hanger(P), 'bell': bell(P), 'clapper': clapper(P)}
def tojson(P): return {k: float(v) for k, v in P.items()}
def unjson(d): return dict(d)
if __name__ == '__main__':
    p = build(); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()))
