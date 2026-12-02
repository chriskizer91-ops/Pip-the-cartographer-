# Frog standing stone game shapes (low poly, K4 wetland kit, bottom row, middle), built in metres in the model frame
# (base y = 0, the frog's body centred at x = z = 0, front +z, 1 unit = 1 m; sculpt.py rescales to the card's 2 m height).
# The frog faces the viewer with the sheet camera turned about 20 deg to show its left side (+x) on the picture's right.
#   torso    8-sided carved block: ground -> belly -> shoulders (2 x 16), the top hidden in the head            32
#   head     8-sided wide head: chin -> jaw -> mouth -> brow (3 x 16), flat top (6) and chin cap (6)          60
#   eye      two 8-sided eye domes sticking forward out of the head's top corners: side (16) + face (6) + back (6)  2 x 28
#   leg      two 6-sided front-leg columns with a sloped top facet: side (12) + top (4)                      2 x 16
#   foot     two toe blocks (wedges, 5 faces), the toes painted from the art                                 2 x 10
#   rock     three faceted boulders at the foot (two drawn in front, a dark one behind on the right): 6 + 6 + 1 rings
#   leaf     ten folded leaf cards (2 triangles each), placed from the drawn leaves in the picture           20
#   flower   the pink hibiscus: 5 rounded petals as one 15-point flat star + centre (15)                       15
import numpy as np
import views as V, geo as G
F32 = np.float32
P0 = dict(th=np.radians(21.), ph=np.radians(17.), s=136., u0=712., v0=955.,
          # torso rings: y, half width x, half depth z, centre z
          tor=((0.0, .60, .60, -.32), (.62, .66, .64, -.36), (1.20, .58, .58, -.30)),
          # head rings (chin, jaw, mouth, brow) and the flat top
          hed=((1.06, .28, .20, .25), (1.36, .66, .38, .12), (1.60, .68, .38, .10), (1.82, .55, .32, .05)),
          exc=-.04, ex=.37, ey=1.72, ez0=.05, ez1=.30, er=.17, etilt=.30,          # eyes: x, centre y, back z, front z, radius, tilt up (rad)
          lxc=-.10, lx=.40, lz=.30, lr=.21, ld=.19, ly0=.10, ly1=.80, lslope=.18, lin=.06,   # legs: x, z, half width, half depth, bottom, top, top slope, foot-ward lean
          fxc=-.02, fx=.23, fz=.47, fw=.19, fd=.18, fh=.17, fh1=.09,             # feet: x, centre z, half width, half depth, back height, toe height
          rocks=((-.70, .45, .22, .36, .0), (.68, .50, .33, .44, .4), (.98, .05, .19, .26, .9)))   # x, z, radius, height, spin
# drawn leaves in the K4 picture: base (u, v), tip (u, v), half width (px), tip pushed back (+) / forward (-) in metres, cluster
LEAVES = [((602, 925), (548, 872), 11, .15, 'L'), ((599, 932), (527, 920), 10, -.1, 'L'), ((584, 940), (545, 952), 9, .1, 'L'),
          ((608, 930), (590, 895), 9, .2, 'L'),
          ((826, 878), (880, 817), 13, .15, 'R'), ((843, 903), (896, 868), 11, -.05, 'R'), ((846, 920), (897, 913), 10, .1, 'R'),
          ((836, 925), (870, 942), 10, -.1, 'R'), ((800, 908), (757, 917), 11, .05, 'R'), ((818, 885), (790, 850), 10, .2, 'R')]
FLOWER = dict(c=(818., 893.), r=33., rot=-95.)          # picture centre, petal radius (px), first petal direction (deg, picture)
CLUSTER = {'L': (-.80, .25, .30), 'R': (.85, .35, .20), 'F': (.74, .42, .48)}   # model points whose camera depth the cards take
def cam_of(P): return dict(th=float(P['th']), ph=float(P['ph']), s=float(P['s']), u0=float(P['u0']), v0=float(P['v0']))
def ring(y, hx, hz, zc, N=8, phase=None):
    r = G.oct_ring(y, hx, hz, N, phase); r[:, 2] += zc; return r
def poly_cap(i0, N): return [(i0, i0 + k, i0 + k + 1) for k in range(1, N - 1)]
def loft(rings, top=False, bottom=False, N=8):
    Vv = np.vstack(rings); F = []
    for k in range(len(rings) - 1): F += G.band(k * N, (k + 1) * N, N)
    F = np.array(F); c = Vv[F].mean(1); ctr = np.array([r.mean(0) for r in rings])
    ins = np.stack([np.interp(c[:, 1], ctr[:, 1], ctr[:, 0]), c[:, 1], np.interp(c[:, 1], ctr[:, 1], ctr[:, 2])], 1)
    parts = [G.orient_out(Vv, F, ins)]
    if top: parts.append(G.orient_dir(Vv, poly_cap((len(rings) - 1) * N, N), (0, 1, 0)))
    if bottom: parts.append(G.orient_dir(Vv, poly_cap(0, N), (0, -1, 0)))
    return G.merge(parts)
def torso(P): return loft([ring(*((0.,) + tuple(r[1:]) if i == 0 else r)) for i, r in enumerate(P['tor'])])     # the foot ring stays on the ground
def head(P): return loft([ring(*r) for r in P['hed']], top=True, bottom=True)
def prism(a, b, r, N, up=(0, 1, 0), face=True, rd=None, phase=None, back=False):
    """N-sided prism from a to b (flat face toward 'up' side when phase None), capped at b"""
    a = np.asarray(a, float); b = np.asarray(b, float); t = b - a; t /= np.linalg.norm(t)
    e1 = np.cross(np.asarray(up, float), t); e1 /= np.linalg.norm(e1); e2 = np.cross(t, e1)
    rd = r if rd is None else rd; ph = np.pi / N if phase is None else phase; k = 1 / np.cos(np.pi / N)
    ang = ph + 2 * np.pi * np.arange(N) / N
    ringp = lambda c: np.array([c + k * (r * np.cos(x) * e1 + rd * np.sin(x) * e2) for x in ang])
    Vv = np.vstack([ringp(a), ringp(b)]); F = np.array(G.band(0, N, N)); c = Vv[F].mean(1)
    ins = a + ((c - a) @ t)[:, None] * t
    parts = [G.orient_out(Vv, F, ins)]
    if face: parts.append(G.orient_dir(Vv, poly_cap(N, N), t))
    if back: parts.append(G.orient_dir(Vv, poly_cap(0, N), -t))
    return G.merge(parts)
def eyes(P):
    out = []
    for sx in (-1, 1):
        d = np.array([0, np.sin(P['etilt']), np.cos(P['etilt'])])
        c0 = np.array([P['exc'] + sx * P['ex'], P['ey'], P['ez0']]); c1 = c0 + d * (P['ez1'] - P['ez0'])
        out.append(prism(c0, c1, P['er'], 8, up=(0, 1, 0), back=True))
    return G.merge(out)
def legs(P):
    out = []
    for sx in (-1, 1):
        x0 = P['lxc'] + sx * P['lx']; x1 = P['lxc'] + sx * (P['lx'] - P['lin']); r, d = P['lr'], P['ld']; N = 6
        ang = np.pi / 6 + 2 * np.pi * np.arange(N) / N; k = 1 / np.cos(np.pi / N)
        bot = np.array([(x1 + k * r * np.sin(a), P['ly0'], P['lz'] + .04 + k * d * np.cos(a)) for a in ang])
        top = np.array([(x0 + k * r * np.sin(a), P['ly1'] - P['lslope'] * (k * d * np.cos(a)) / d * .5, P['lz'] + k * d * np.cos(a)) for a in ang])
        Vv = np.vstack([bot, top]); F = np.array(G.band(0, N, N)); c = Vv[F].mean(1)
        ins = np.stack([np.interp(c[:, 1], [P['ly0'], P['ly1']], [x1, x0]), c[:, 1], np.full(len(c), P['lz'])], 1)
        out += [G.orient_out(Vv, F, ins), G.orient_dir(Vv, poly_cap(N, N), (0, 1, .3))]
    return G.merge(out)
def feet(P):
    out = []
    for sx in (-1, 1):
        cx, cz, w, d = P['fxc'] + sx * P['fx'], P['fz'], P['fw'], P['fd']
        Vv = np.array([(cx + w * a, 0. if b < 0 else (P['fh'] if c < 0 else P['fh1']), cz + d * c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
        Q = {'top': (2, 3, 7, 6), 'front': (1, 5, 7, 3), 'back': (0, 2, 6, 4), 'left': (0, 1, 3, 2), 'right': (4, 6, 7, 5)}
        F = []
        for a, b, c_, e in Q.values(): F += [(a, b, c_), (a, c_, e)]
        out.append(G.orient_out(Vv, F, (cx, P['fh'] * .3, cz)))
    return G.merge(out)
def rock(x, z, r, h, spin):
    a0 = np.radians(30) * 0 + spin; A = a0 + 2 * np.pi * np.arange(6) / 6
    rng = np.random.default_rng(int(abs(x) * 100) + 7)
    b = np.array([(x + r * np.cos(a) * rng.uniform(.9, 1.08), 0., z + r * np.sin(a) * rng.uniform(.9, 1.08)) for a in A])
    m = np.array([(x + r * 1.02 * np.cos(a + np.pi / 6) * rng.uniform(.88, 1.05), h * rng.uniform(.55, .68), z + r * 1.02 * np.sin(a + np.pi / 6) * rng.uniform(.88, 1.05)) for a in A])
    t = np.array([[x + r * .1, h, z + r * .05]])
    Vv = np.vstack([b, m, t]); F = G.band(0, 6, 6, stag=True) + G.fan(12, 6, 6); F = np.array(F)
    return G.orient_out(Vv, F, np.array([x, h * .35, z]))
def rocks(P): return G.merge([rock(*q) for q in P['rocks']])
def depth_of(cam, p):
    _, _, D = V.cam_vectors(cam['th'], cam['ph']); return float(np.dot(p, D))
def leaves(P):
    cam = cam_of(P); Vv, F = [], []
    for (bu, bv), (tu, tv), w, dt, cl in LEAVES:
        d0 = depth_of(cam, CLUSTER[cl]); B = np.array([bu, bv], float); T = np.array([tu, tv], float); dd = T - B
        n = np.array([-dd[1], dd[0]]) / np.linalg.norm(dd); M = B + .45 * dd; w = w * 1.4     # the drawn leaves are broad: widest a little below the middle
        pts = [V.pic_point(cam, *B, d0), V.pic_point(cam, *(M + n * w), d0 - .05 + dt * .4), V.pic_point(cam, *T, d0 - dt),
               V.pic_point(cam, *(M - n * w), d0 - .05 + dt * .4)]
        o = len(Vv); Vv += pts; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    return G.orient_dir(np.array(Vv), F, V.cam_vectors(cam['th'], cam['ph'])[2])
def flower(P):
    cam = cam_of(P); d0 = depth_of(cam, CLUSTER['F']); c = np.array(FLOWER['c']); r = FLOWER['r']; pts = []
    for k in range(5):
        a = np.radians(FLOWER['rot'] + 72 * k)
        for da, rr in ((-20, .92), (18, .92), (36, .42)):
            b = a + np.radians(da); pts.append(V.pic_point(cam, *(c + rr * r * np.array([np.cos(b), np.sin(b)])), d0 - .02))
    pts.append(V.pic_point(cam, *c, d0 + .03)); ci = len(pts) - 1
    F = [(ci, k, (k + 1) % 15) for k in range(15)]
    return G.orient_dir(np.array(pts), F, V.cam_vectors(cam['th'], cam['ph'])[2])
def build(P=None):
    P = P0 if P is None else P
    return {'torso': torso(P), 'head': head(P), 'eye': eyes(P), 'leg': legs(P), 'foot': feet(P), 'rock': rocks(P), 'leaf': leaves(P), 'flower': flower(P)}
def tojson(P): return {k: (float(v) if np.ndim(v) == 0 else np.asarray(v, float).tolist()) for k, v in P.items()}
def unjson(d): return {k: (tuple(map(tuple, v)) if isinstance(v, list) and v and isinstance(v[0], list) else v) for k, v in d.items()}
if __name__ == '__main__':
    p = build(); print({k: len(v[1]) for k, v in p.items()}, sum(len(v[1]) for v in p.values()))
