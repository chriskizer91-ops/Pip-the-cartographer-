# Faceted game shapes of the laundry line (K3 farm kit, top row third): two square wooden posts (a wider cap on top, leaning a little
# outward as drawn) standing in faceted stones, a sagging rope tied round each post under the cap (one rope turn, a frayed end poking
# out), six wooden pegs on the rope, three cloths (a cream shirt with teal trim, a red cloth with two cream stripes, a plain white cloth)
# and small grass tufts round the stones.
# Model frame: base at y = 0, the line along x (centred between the posts), facing +z, 1 unit = 1 m.
# Everything is placed from measured sheet pixels through the drawing's camera: P(u, v, z) is the point at depth z (model z) that
# the drawing shows at sheet pixel (u, v). Sizes in sheet px are turned to metres with the camera's s.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
# drawing camera: yaw 0 (front-on), pitch about 13 deg; 4 m end to end (rope end 708 px to rope end 1097 px)
CAM0 = dict(th=np.radians(0.0), ph=np.radians(13.0), s=389 / 4.0, u0=899.5, v0=349.)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def P(cam, u, v, z=0.0):
    th, ph, s = cam['th'], cam['ph'], cam['s']
    x = ((u - cam['u0']) / s + z * np.sin(th)) / np.cos(th)
    y = ((cam['v0'] - v) / s + x * np.sin(th) * np.sin(ph) + z * np.cos(th) * np.sin(ph)) / np.cos(ph)
    return np.array([x, y, z])
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, top=True):
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32); F = []
    fc = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    if top: fc['+y'] = (2, 3, 7, 6)
    for q in fc.values(): F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def ring_wrap(levels, h, c=(0, 0, 0)):
    """rope turn round a square post (half width h): levels = [(height, out)] (out past the post's faces), 4 corners per level"""
    V = []
    for a, o in levels:
        oc = o * .72 if o > 0 else o
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append((c[0] + sx * (h + oc), a, c[2] + sz * (h + oc)))
    F = []
    for i in range(len(levels) - 1): F += G.band(4 * i, 4 * (i + 1), 4)
    V = np.array(V, F32); F = np.array(F, np.int64); cen = V[F].mean(1)
    return G.orient_out(V, F, np.stack([np.full(len(F), c[0]), cen[:, 1], np.full(len(F), c[2])], 1))
def frustum(n, r0, r1, y0, y1, c, jit, phase=0.0):
    """an n-sided stone: bottom radius r0 at y0, top radius r1 at y1, flat top (fan), no bottom; per-corner radius jitter"""
    a = phase + 2 * np.pi * np.arange(n) / n; j = 1 + np.asarray(jit)
    B = np.stack([c[0] + r0 * j * np.sin(a), np.full(n, y0), c[2] + r0 * j * np.cos(a)], 1)
    T = np.stack([c[0] + r1 * j * np.sin(a + .1), np.full(n, y1), c[2] + r1 * j * np.cos(a + .1)], 1)
    V = np.vstack([B, T]); F = G.band(0, n, n); ins = np.array([(c[0], (y0 + y1) / 2, c[2])] * len(F))
    v, f = G.orient_out(V, np.array(F), ins)
    ft = [(n, n + k, n + k + 1) for k in range(1, n - 1)]
    vt, ftt = G.orient_dir(V, np.array(ft), (0, 1, 0))
    return G.merge([(v, f), (V, ftt)])
def tuft(base_c, r, tip, rot=0.0):
    """a grass tuft: a 3-sided pyramid (3 base points round base_c on the ground, apex at tip)"""
    a = rot + 2 * np.pi * np.arange(3) / 3; c = np.asarray(base_c, np.float64)
    V = [c + (r * np.sin(x), 0, r * np.cos(x)) for x in a] + [np.asarray(tip, np.float64)]
    return G.orient_out(np.array(V), [(3, 0, 1), (3, 1, 2), (3, 2, 0)], c + (0, -.05, 0))
def sheet(pts, tris, bulge=None):
    """a cloth: points (u, v) in sheet px at depth z (bulge per point), triangles facing +z"""
    return pts, tris, bulge
# ---------------- measured from the drawing (sheet px) ----------------
POSTS = [dict(ub=756., ut=744.5, sgn=-1), dict(ub=1043., ut=1055., sgn=1)]   # shaft centre at the stone top / under the cap
PW = 33.          # shaft width px
CW = 45.          # cap width px
V_CAPTOP = 85.    # front top edge of the cap
V_CAPBOT = 109.   # bottom of the cap
V_WRAP = (111., 136.)   # the rope turn under the cap
V_STONE_TOP = 313.; V_GROUND = 356.
ROPE = [(772, 128), (790, 132), (820, 139), (850, 144), (875, 147), (900, 148), (930, 147), (960, 143), (985, 139), (1010, 134), (1033, 128)]
ROPE_R = 5.5      # rope radius px
ENDS = [(-1, 708., 117.), (1, 1097., 113.)]    # frayed rope ends: side, tip u, tip v
PEGS = [(799, 116, 148), (847.5, 125, 158), (892.5, 129, 160), (937.5, 128, 160), (977.5, 124, 155), (1011.5, 116, 148)]   # u centre, v top, v bottom
PEG_W = 11.
SHIRT = dict(pts=[(783, 134), (800, 132), (819, 152), (848, 138), (858, 140),               # 0-4 top edge (shoulders, neck, pegs)
                  (760, 172), (767, 192), (781, 185),                                        # 5-7 left sleeve tip top / bottom, armpit
                  (875, 178), (870, 193), (854, 189),                                        # 8-10 right sleeve
                  (779, 231), (816, 232), (853, 230)],                                       # 11-13 hem
             tris=[(0, 7, 6), (0, 6, 5), (4, 8, 9), (4, 9, 10),                              # sleeves
                   (0, 1, 7), (1, 2, 12), (1, 12, 11), (1, 11, 7), (2, 3, 12), (3, 13, 12), (3, 10, 13), (3, 4, 10)],
             bulge=[0, 0, 0, 0, 0, .02, .02, .03, .02, .02, .03, .03, .05, .03])
RED = dict(pts=[(879, 147), (914, 161), (949, 147), (873, 205), (915, 205), (954, 203), (881, 255), (918, 255), (956, 252)],
           tris=[(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (3, 4, 7), (3, 7, 6), (4, 5, 8), (4, 8, 7)],
           bulge=[0, 0, 0, .03, .06, .03, .04, .07, .04])
WHITE = dict(pts=[(964, 140), (995, 148), (1016, 133), (962, 178), (995, 176), (1027, 172), (966, 215), (997, 212), (1030, 206)],
             tris=[(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (3, 4, 7), (3, 7, 6), (4, 5, 8), (4, 8, 7)],
             bulge=[0, 0, 0, .03, .05, .03, .04, .06, .04])
CLOTHS = {'shirt': SHIRT, 'red': RED, 'white': WHITE}
CLOTH_Z = -.01
# grass tufts: (u, v at the ground, z, height px, lean u px)
TUFTS = [(712, 340, .05, 40, -10), (796, 322, -.15, 30, 8), (745, 354, .40, 22, -4),
         (992, 334, .1, 26, -8), (1087, 330, -.05, 38, 10), (1065, 354, .38, 22, 6)]
def parts_custom(cam, p=None):
    s = cam['s']; out = {}
    pw, cw = PW / s / 2, CW / s / 2
    posts, caps, stones, wraps, ends = [], [], [], [], []
    lean = []
    for k, q in enumerate(POSTS):
        yb = P(cam, q['ub'], V_STONE_TOP, pw)[1]; yt = P(cam, q['ut'], V_CAPBOT, pw)[1]
        xb = P(cam, q['ub'], V_STONE_TOP, pw)[0]; xt = P(cam, q['ut'], V_CAPBOT, pw)[0]
        tl = (xt - xb) / (yt - yb); x0 = xb - tl * yb; lean.append((x0, tl))
        shear = lambda v: np.c_[v[:, 0] + x0 + tl * v[:, 1], v[:, 1:]]
        ycap = yt; ytop = P(cam, q['ut'], V_CAPTOP, cw)[1] + tl * 0
        v, f = box(-pw, pw, yb - .12, ycap + .01, -pw, pw, top=False); posts.append((shear(v), f))
        v, f = box(-cw, cw, ycap, ytop, -cw, cw); caps.append((shear(v), f))
        ya, yb2 = P(cam, q['ut'], V_WRAP[1], pw)[1], P(cam, q['ut'], V_WRAP[0], pw)[1]
        wo = 7.5 / s
        v, f = ring_wrap([(ya, -.005), ((ya + yb2) / 2, wo), (yb2, -.005)], pw); wraps.append((shear(v), f))
        # frayed end: a 3-sided cone from the wrap's outer side out to the drawn tip
        sg, tu, tv = ENDS[k]; tip = P(cam, tu, tv, 0); ym = (ya + yb2) / 2 + .03
        xo = x0 + tl * ym + sg * (pw + wo * .72 - .02)
        B = np.array([(xo, ym + .05, 0), (xo, ym - .04, .05), (xo, ym - .04, -.05)]); V_ = np.vstack([B, tip])
        ends.append(G.orient_out(V_, [(3, 0, 1), (3, 1, 2), (3, 2, 0)], (xo - sg * .05, ym, 0)))
        # stone: 6-sided faceted frustum round the post foot
        r0 = P(cam, q['ub'] + 41, V_GROUND, 0)[0] - P(cam, q['ub'], V_GROUND, 0)[0]
        ytop_s = P(cam, q['ub'], V_STONE_TOP, r0 * .72)[1]
        rng = np.random.default_rng(3 + k)
        stones.append(frustum(5, r0, r0 * .74, 0.0, ytop_s, (xb - tl * yb + tl * ytop_s * 0, 0, 0), rng.uniform(-.06, .06, 5), phase=np.pi / 5))
    out['post'] = G.merge(posts); out['cap'] = G.merge(caps); out['stone'] = G.merge(stones); out['wrap'] = G.merge(wraps); out['ends'] = G.merge(ends)
    # rope: a 3-sided tube through the drawn centre line (ends buried in the wraps)
    C = np.array([P(cam, u, v, 0) for u, v in [ROPE[i] for i in (0, 3, 5, 7, 10)]]); r = ROPE_R / s
    C[0, 0] -= .04; C[-1, 0] += .04
    a = np.pi / 2 + 2 * np.pi * np.arange(3) / 3; pr = np.stack([np.cos(a), np.sin(a)], 1) * r * 1.25
    T, E1, E2 = G.frames(C, up_hint=(0, 0, 1.))
    E1 = np.tile([0, 1., 0], (len(C), 1)); E2 = np.cross(T, E1); E2 /= np.linalg.norm(E2, axis=1, keepdims=True); E1 = np.cross(E2, T)
    out['rope'] = G.tube(C, pr, E1, E2)
    # pegs: a wedge each (flat painted front at z = +d, two faces back to a ridge at z = -d, a top), clipped over the rope
    pegs = []
    for u, vt, vb in PEGS:
        d = .075; hw = PEG_W / s / 2
        a_ = P(cam, u, vt, d); b_ = P(cam, u, vb, d); y0, y1 = b_[1], a_[1]; x = a_[0]
        V_ = np.array([(x - hw, y0, d), (x + hw, y0, d), (x + hw, y1, d), (x - hw, y1, d), (x, y0, -d), (x, y1, -d)])
        F = quad(0, 1, 2, 3) + quad(1, 4, 5, 2) + quad(4, 0, 3, 5) + [(3, 2, 5)]
        pegs.append(G.orient_out(V_, F, (x, (y0 + y1) / 2, .02)))
    out['pegs'] = G.merge(pegs)
    # cloths
    for n, cdef in CLOTHS.items():
        V_ = np.array([P(cam, u, v, CLOTH_Z + bz) for (u, v), bz in zip(cdef['pts'], cdef['bulge'])])
        out[n] = G.orient_dir(V_, np.array(cdef['tris']), (0, 0, 1))
    # grass
    tf = []
    for i, (u, v, z, h, lu) in enumerate(TUFTS):
        c = P(cam, u, v, z); c[1] = 0.0; tip = c + (lu / s, h / s, .03 * np.sign(z + .01))
        tf.append(tuft(c, 11 / s, tip, rot=i * .7))
    out['grass'] = G.merge(tf)
    out['_lean'] = lean
    return out
CLOTH_NAMES = ('shirt', 'red', 'white')
