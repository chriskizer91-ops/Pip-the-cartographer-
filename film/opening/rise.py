"""The world stands up out of the page: h1 (Pip plants the brass pin) and h2 (flying with the front of colour over Windmill Rise)."""
from filmkit import *
from actors import Actor, blinks
from sets import *
from paperworld import *
import sets, paperworld
class Posed(Actor):
    """an Actor whose parts can be turned as a whole after the clip (pose(name, t, M) -> a turn in Pip's own space or None), with ears and scarf that the wind takes (warp), and legs from another clip"""
    def __init__(s, *a, pose=None, warp=None, legs=None, **k): s.pose, s.warp, s.legs = pose, warp, legs; super().__init__(*a, extra=s._x, **k)
    def raw(s, q, n, k, t):
        if s.legs and n.startswith('leg'):
            q = s.legs
            if q[1] not in s.idx: s.idx[q[1]] = {(m['name'], 0): i for i, m in enumerate(s.m.clip(q[1])[0]['meshes'])}
        return super().raw(q, n, k, t)
    def _x(s, n, t):
        if not s.pose: return None
        G = s.pose(n, t); q, _, _ = s.at(t); Lm = s.raw(q, n, 0, t); return None if G is None or Lm is None else np.linalg.inv(Lm) @ G @ Lm
    def _cache(s, o, n, k, N):
        if not s.warp or n not in ('body', 'body/head'): return super()._cache(o, n, k, N)
        def f(t):
            q, _, _ = s.at(t); i = s.idx[q[1]][(n, k)]; J, a, b, u = s.fr(q, t); buf = s.m.clip(q[1])[1]; A, C = J['frames'][a]['meshes'][i], J['frames'][b]['meshes'][i]; p = s.m.arr(buf, A['pos']).reshape(-1, 3); p = p * (1 - u) + s.m.arr(buf, C['pos']).reshape(-1, 3) * u; Lm = s.raw(q, n, k, t); L = (p - Lm[:3, 3]) @ np.linalg.inv(Lm[:3, :3]).T; p = s.warp(n, L.copy(), t) @ Lm[:3, :3].T + Lm[:3, 3]; G = s.pose(n, t) if s.pose else None; p = p if G is None else p @ G[:3, :3].T + G[:3, 3]; m = s.path(t); return p @ m[:3, :3].T + m[:3, 3]
        P = [bv(f(h / 2 / FPS)) for h in range(-2, 2 * N + 4)]; d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); g = f'{d}/{s.S.name}_{os.getpid()}_posed_{n.replace("/", "_")}.pc2'; sets.pc2(g, P); sets.cache(s.S, o, g)
def about(c, R): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.array(c) - R @ np.array(c); return M
def rx(a): return TRS(pitch=a)[:3, :3]
def slowmo(S, clock):
    """everything that ink.py and sets.py build inside `with slowmo(S, clock):` lives on the bent clock"""
    from contextlib import contextmanager
    @contextmanager
    def cm():
        d, e = sets.deform, S.each; sets.deform = lambda S_, n, f, T, m, **k: d(S_, n, lambda t: f(clock(t)), T, m, **k); S.each = lambda sock, f: e(sock, lambda t: f(clock(t)))
        try: yield
        finally: sets.deform = d; del S.each
    return cm()
def ramp(keys):
    """time bent by speeds: keys (t, speed)"""
    T = np.linspace(-1, 12, 13 * 240 + 1); v = np.interp(T, [k[0] for k in keys], [k[1] for k in keys]); c = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(T))]); c -= np.interp(0, T, c); return lambda t: float(np.interp(t, T, c))
# --------------------------------------------------------------------------------------------- h1
def h1(S):
    HIT = .06
    ck = ramp([(0, 1), (.26, 1), (.50, .20), (1.30, .20), (1.85, .75), (2.4, 1.0), (3.4, 1.0)])
    S.sky('blank', sun=(-.80, .30, -.40), suni=10.5, glowk=1.6, sky=.84, haze0=70, hazed=420, hazeh=40)
    back = lambda t: float(ss(.55, 2.3, t))          # the light comes back as the wave falls to gold
    skyfade(S, 'blank', lambda t: 1 - back(t), top=(.050, .050, .095), mid=(.15, .12, .17), hor=(.62, .37, .24), haze=(.16, .13, .17), hazes=(.80, .46, .27), sky=.7, glowk=1.2, haze0=60, hazed=340, hazeh=60); sunk(S, lambda t: .16 + .84 * back(t))
    F = Front(S, circle((0, 0), [(HIT, 0), (.12, 1.7), (.30, 7.5), (.52, 14), (.95, 30), (1.5, 66), (2.1, 118), (3., 230)]), edge=.03, clock=ck, gold=8., pop=(10., .40), lag=.05, climb=.02)
    W = blank(S, flat=[(0, 0), (0, -70)], width=24, near=[(0, -60, 60), (4, 34, 14)], front=F, fine=46, cards=190, hills=60, ring=(95, 640), seed=11)
    y0 = W.y(0, 0); print('ground', y0, 'end of the clock', ck(S.T))
    # ---- Pip drives it in with both hands
    face = [(-9, 'determined'), (.62, 'surprised'), (1.65, 'happy')]
    def pose(n, t):
        c = ck(t); up = ss(.55, 1.5, t); G = np.eye(4); br = .012 * math.sin(2.3 * t); blow = math.exp(-max(t - HIT, 0) / .9) * ss(HIT, HIT + .10, t)
        if not n.startswith('leg'): G = about((0, .55, .1), rx(-.10 * blow - .10 * up + br)) @ G
        if n == 'body/head': G = G @ about((0, 1.2, .36), TRS(pitch=-.34 * up - .06 * blow + .3 * br, yaw=.10 * math.sin(.9 * t + .5) * up, roll=.05 * math.sin(1.3 * t))[:3, :3])
        return G
    def warp(n, L, t):
        b = ss(HIT, HIT + .09, t) * (.35 + .65 * math.exp(-max(ck(t) - .1, 0) / .55)); q = ck(t) * 17 + t * 3
        if n == 'body/head':
            for sx in (-1, 1):
                k = ss(.72, 1.25, L[:, 1]) * (L[:, 0] * sx > .16) * ss(.14, .30, L[:, 0] * sx); a = -k * (1.05 * b + .10 * math.sin(q + sx)) ; y, z = L[:, 1] - .72, L[:, 2] + .02; ca, sa = np.cos(a), np.sin(a); L[:, 1], L[:, 2] = np.where(k > 0, .72 + y * ca - z * sa, L[:, 1]), np.where(k > 0, -.02 + y * sa + z * ca, L[:, 2])
        else:
            k = ((L[:, 0] > .06) & (L[:, 0] < .38) & (L[:, 2] > .12) & (L[:, 1] < .62) & (L[:, 1] > -.08)) * ss(.62, .05, L[:, 1]) * SC(L); a = k * (1.5 * b + .16 * math.sin(q * .8)); y, z = L[:, 1] - .62, L[:, 2] - .30; ca, sa = np.cos(a), np.sin(a); L[:, 0] += k * .30 * b * (1 + .3 * math.sin(q)); L[:, 1], L[:, 2] = np.where(k > 0, .62 + y * ca + z * sa, L[:, 1]), np.where(k > 0, .30 - y * sa + z * ca, L[:, 2])
        return L
    teal = {}
    def SC(L): return teal.setdefault('k', _teal())
    P = Posed(S, 'pip', [(0., 'airatk', .135, 1.)], lambda t: TRS((0, y0, -.60)), faces=face, hide=('sword',), pose=pose, warp=warp, legs=(-9., 'block', .4, 0.), sss=.05)
    A = pin(S, lambda t: TRS((0, y0 + .55 * (1 - ss(-.04, HIT, t)), 0), yaw=.5, pitch=.05), stones=(F, (0, y0, 0)), wind=1.6)
    # ---- the wave, and how it turns to gold
    try:
        import ink
        with slowmo(S, ck): ink.wave(S, (0, -70), (0, 1), 360, 32, lambda t: 5 * min(t, .3), 1.05, bend=66, cell=1.7, claws=1.25, burst=(.10, (0, y0, 0), 145), drip=46, fall=0)
    except ImportError: pass
    # ---- what springs up
    def lens(x, z): u = np.clip(z / 9., 0, 1); return (np.abs(x - .34 * z) < .75 + .7 * u) & (z > .15) & (z < 9.5) & (np.random.default_rng(1).random(len(x)) < np.where(z < 2.2, .85, .94))
    meadow(S, F, W.y, (0, 1.6), 9, 6500, seed=3, near=1.8, mix_=(.60, .29, .11), size=(.5, 1.0), skip=lens); meadow(S, F, W.y, (0, 5), 42, 9000, seed=4, inner=1.5, near=2.4, size=(.9, 2.0), mix_=(.72, .12, .16), skip=lens)
    R = np.random.default_rng(6); T_ = []
    while len(T_) < 95:
        a, r = R.random() * 6.283, 10 + 95 * R.random() ** 1.1; x, z = math.sin(a) * r, math.cos(a) * r
        if z > -2 and abs(x - .2 * z) < 6. + .30 * z: continue                      # the camera's way out
        if any(math.hypot(x - q[0], z - q[1]) < 4.2 + r * .05 for q in T_): continue
        k = R.choice(['oak', 'birch', 'pine', 'bush', 'fern', 'boulder'], p=[.26, .18, .24, .16, .10, .06]); h = dict(oak=6.5, birch=6.5, pine=8., bush=1.8, fern=1.1, boulder=1.4)[k] * R.uniform(.7, 1.3) * (1 if r > 18 else .7); T_.append((x, z, k, h / height(k)))
    wood(S, F, W.y, T_, late=.10)
    F.flakes(700, (0, 0), 26, W.y, size=.15, up=9., life=1.5, seed=5, skip=lambda x, z: (np.abs(x - .32 * z) < 1.9) & (z > .8) & (z < 9.)); F.flakes(700, (0, -10), 95, W.y, size=.42, up=15., life=1.8, seed=6, inner=20)
    ring(S, (0, 0), lambda t: circle_r(F, ck(t)), W.y, k=lambda t: 7 * ss(HIT - .02, HIT + .03, t) * math.exp(-max(ck(t) - .12, 0) * 6.), width=2.6, wall=1.3)
    # ---- light: the pin's own, then the sun comes back when the wave is gone
    S.lamp((.3, y0 + .22, .75), (1., .70, .34), 640, .25, lambda t: ss(HIT - .02, HIT + .04, t) * (.16 + 1.0 * math.exp(-max(t - HIT, 0) / .55))); glow(S, halo(S, (0, y0 + .9, -1.6), 4.2, (1., .60, .22), 1.), lambda t: ss(HIT - .02, HIT + .05, t) * (.25 + .9 * math.exp(-max(t - HIT, 0) / .5)))
    S.lamp((6., 4.6, 7.5), (.66, .76, 1.), 2600, 1.2, lambda t: 1 - .55 * ss(HIT, .5, t))
    def cam(t):
        e = curve([(0, (2.9, .95, 8.0)), (1.25, (1.8, 1.2, 6.5)), (1.95, (2.3, 2.3, 10.5)), (2.65, (4.6, 6.6, 20.)), (3.5, (8., 13.5, 34.))], t); at = curve([(0, (-.35, 2.15, -.5)), (1.25, (-.2, 2.05, -.5)), (1.95, (0, 2.7, -3.)), (2.65, (0, 3.2, -10)), (3.5, (0, 3.0, -20))], t)
        q = .10 * math.exp(-max(t - HIT, 0) / .22) * ss(HIT - .01, HIT + .02, t); e = np.array(e) + [0, y0, 0] + q * np.array([.35 * math.sin(61 * t), .5 * math.sin(83 * t), 0]); return dict(eye=e, at=np.array(at) + [0, y0, 0], fov=curve([(0, 70.), (1.25, 60.), (2.2, 59.), (3.5, 62.)], t), focus=(0, y0 + 1.6, -.2), fstop=curve([(0, 2.8), (1.2, 2.8), (2.2, 8.), (3.5, 11.)], t), roll=curve([(0, -3.), (1.2, -1.), (3.5, 0.)], t))
    S.cam(cam)
def glow(S, o, f):
    """a halo whose strength follows f(t)"""
    m = o.data.materials[0] = o.data.materials[0].copy(); e = next(n for n in m.node_tree.nodes if n.type == 'EMISSION').inputs['Strength']; q = e.links[0].from_node; k = q.inputs[1].default_value; S.each(q.inputs[1], lambda t: k * f(t)); return o
def circle_r(F, c):
    """radius of a circle-front at front time c"""
    r = np.linspace(0, 600, 2400); return float(np.interp(c, np.maximum.accumulate(F.w(r, 0 * r) + np.arange(2400) * 1e-9), r))
def _teal():
    """which of Pip's body points are scarf"""
    from pipload import Model; from PIL import Image; m = Model(PIPD); me = m.clip('idle')[0]['meshes'][0]; A = m.geo(me['geo'])[1]; bk = m.M['bakes'][m.clip('idle')[0]['mats'][me['mat'][0]]['bake']]; im = np.asarray(Image.open(m.d + '/' + bk['albedo']).convert('RGB')).astype(float); h, w = im.shape[:2]; c = im[np.clip(((1 - A['uv'][:, 1]) * h).astype(int), 0, h - 1), np.clip((A['uv'][:, 0] * w).astype(int), 0, w - 1)]; return (c[:, 1] > c[:, 0] * 1.2).astype(float)
# --------------------------------------------------------------------------------------------- h2
MILL = np.array([90., 24., 96.])
def h2(S):
    """low and fast over the inked map, with the front of colour running ahead: hills fold up, trees swing up, the creek turns to water, and the mill rises last"""
    d = np.array([.40, -.917]); d /= np.linalg.norm(d); V = 46.; p0 = np.array([46., 205.])
    def when(x, z):
        x, z = np.asarray(x, 'f8'), np.asarray(z, 'f8'); a = (x - p0[0]) * d[0] + (z - p0[1]) * d[1]; b = -(x - p0[0]) * d[1] + (z - p0[1]) * d[0]; q = a - 14 * np.exp(-(b / 26) ** 2) + b * b / 640 + 5 * (fbm(x / 31, z / 31, 2, 5) - .5); q = np.where(q > 116, 116 + (q - 116) * .08, q); return np.where((z > 207) & (np.hypot(x - 60, z - 206) > 9), 1e4, -.02 + q / V)
    S.mapsat = .62
    F = Front(S, when, edge=.026, ground=(7., .58), pop=(10., .40), gold=9., climb=.018, lag=.10, rough=.7)
    c = lambda t: curve([(0, (33., 12., 240.)), (.9, (44., 14.5, 214.)), (1.8, (58., 20., 188.)), (2.7, (68.5, 27., 168.)), (3.6, (75., 30.5, 156.))], t)
    def see(x, z): e = np.array([x - 33, z - 242]); L = np.hypot(*e); return L < 330 and (e @ d) > .30 * L - 14
    L = rising(S, 'windmill-rise', F, forest=.5, grass=.45, see=see)
    # ---- more trees along the flight, on level green ground
    R = np.random.default_rng(12); T_ = []; K = []; cs = [c(t) for t in np.arange(.6, 3.5, .15)]
    for _ in range(1500):
        a = R.random() * 150; b = R.normal() * (16 + a * .55); x, z = p0[0] + d[0] * a - d[1] * b, p0[1] + d[1] * a + d[0] * b; e = min(np.hypot(x - q[0], z - q[2]) for q in cs)
        if not (6 < x < 162 and 8 < z < 206) or e < 4.5 or np.hypot(x - 90, z - 96) < 17 or np.hypot(x - 22, z - 190) < 10 or np.hypot(x - 90, z - 125) < 13: continue
        h = [L.y(x + i, z + j) for i, j in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))]
        if None not in h and max(h) - min(h) < .5: K.append((x, h[0], z, L.bvh().ray_cast(Vector((x, 400., z)), Vector((0, -1, 0)), 1000)[2]))
    g = L.albedo_at(np.array(K)); n = len(K)
    for (x, _, z, _), g_ in zip(K, g):
        if len(T_) >= 210 or not g_[1] > g_[0] * 1.12 or any(np.hypot(x - q[0], z - q[1]) < 3.4 for q in T_): continue
        k = R.choice(['oak', 'birch', 'pine', 'bush'], p=[.30, .20, .28, .22]); T_.append((x, z, k, dict(oak=6., birch=6.2, pine=7.6, bush=1.9)[k] * R.uniform(.7, 1.25) / height(k)))
    print('trees', len(T_), n); wood(S, F, L.y, T_, late=.16)
    # ---- the mill: pushes up last out of its own drawing, and its sails fly open on the cut
    T0, T1 = 2.36, 3.30
    def lift(t):
        a = max(t - T0, 0); e = float(spring(a * .92, 4.6, .52)); w = float(ss(0, .34, a)) * (1 + .10 * (1 - e)); D = np.diag([max(w, 1e-3), max(e, 1e-3), max(w, 1e-3), 1.]); D[:3, 3] = MILL - D[:3, :3] @ MILL; return about(MILL, rx(-.30 * (1 - e))) @ D
    hub = np.array([90., 38.12, 105.5])
    def rz(a): M = np.eye(4); q, s_ = math.cos(a), math.sin(a); M[:2, :2] = [[q, -s_], [s_, q]]; k = np.array([hub[0], hub[1], 0.]); M[:3, 3] = k - M[:3, :3] @ k; return M
    def spin(t): return .5 - 5.2 * (1 - math.exp(-max(t - T0 - .25, 0) * 1.5)) / 1.5
    def blade(t): k = max(.04, float(spring(t - T1 + .42, 9., .45))); D = np.eye(4); D[0, 0] = D[1, 1] = k; D[:3, 3] = hub - D[:3, :3] @ hub; return rz(spin(t)) @ D
    for n, o in L.objs.items():
        i = int(n[:3])
        if not 13 <= i <= 22: continue
        o.modifiers.clear(); P = points(o); put(o, 'wc', T0 + .30 + (P[:, 2] - 24) * .020); S.move(o, lift if i <= 13 else (lambda t: lift(t) @ blade(t)))
    for o in S.root.objects:          # the posts and pots round the mill wait for it
        if o.type != 'MESH' or 'rise' not in o.modifiers or o.name.startswith('peaks'): continue
        def g(k, m=1): v = np.zeros(len(o.data.vertices) * m, 'f4'); at = o.data.attributes.get(k); at and at.data.foreach_get('vector' if m == 3 else 'value', v); return v.reshape(-1, 3) if m == 3 else v
        P = points(o); pop = g('pop') > .5; pv = g('piv', 3); q = np.where(pop, np.hypot(pv[:, 0] - 90, pv[:, 1] + 97), np.hypot(P[:, 0] - 90, P[:, 1] + 97)) < 13; post = q & ~pop & (P[:, 2] > 23.6) & (np.hypot(P[:, 0] - 90, P[:, 1] + 97) > 2) & (o.get('kind') == 'piece')
        if post.any():                 # only whole things that stand higher than the terrace
            T = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', T); lab, _, _ = paperworld._islands(P, T.reshape(-1, 3), grow=-9.); hi = np.full(lab.max() + 1, -1e9); np.maximum.at(hi, lab, P[:, 2]); lo = -hi * 0 + 1e9; np.minimum.at(lo, lab, P[:, 2]); post &= (hi[lab] > 26.) & (lo[lab] > 22.5)
        else: post = np.zeros(len(P), bool)
        q = (q & pop) | post
        if not q.any(): continue
        w, late, wc = g('when'), g('late'), g('wc'); l2 = np.where(q, np.maximum(T0 + .22 - w, 0) + .1 * (P[:, 0] % 1), late); put(o, 'late', l2); put(o, 'wc', wc + np.where(q, l2 - late, 0))
        if post.any(): put(o, 'pop', np.where(post, 1., g('pop'))); print('posts', o.name, post.sum()); c0 = np.array([P[post, 0].mean(), P[post, 1].mean(), 24.]); put(o, 'piv', np.where(post[:, None], c0, pv)); put(o, 'hinge', np.where(post, 0., g('hinge')))
    F.flakes(1500, (66, 160), 74, lambda x, z: 0., size=.30, up=11., life=1.2, seed=5)
    keep = F.when; F.when = lambda x, z: T0 + .10 + .02 * np.hypot(x - 90, z - 100); F.flakes(420, (90, 100), 15, lambda x, z: L.y(x, z), size=.42, up=16., life=1.3, seed=7); F.when = keep
    pk = S.peaks(glint=False); pk.scale = (1, 1, .62); pk.visible_shadow = False; P = points(pk); F.rise(pk, skin=True, when=2.2 + np.hypot(P[:, 0] - 90, P[:, 1] + 100) / 2600 * .95 + .4 * (fbm(P[:, 0] / 420 + 30, P[:, 1] / 420 + 30, 3, 9) - .5)); skyfade(S, 'blank', lambda t: ss(2.5, .7, t), top=(.56, .56, .55), mid=(.86, .79, .69), sky=.84)
    R = np.random.default_rng(21); pl = []        # until then the horizon is folded paper
    for i in range(34): a = math.radians(-62 + 124 * (i + R.uniform(-.4, .4)) / 33 + 14); r = R.uniform(350, 820); q = r * R.uniform(.13, .20); pl.append((60 + math.sin(a) * r, 0, 190 - math.cos(a) * r, q, q * R.uniform(.62, .95)))
    for o in folded(S, pl, eye=(60, 190), seed=3): P = points(o); c0 = np.array([(p[0], -p[2]) for p in pl]); i = np.argmin(np.hypot(P[:, None, 0] - c0[None, :, 0], P[:, None, 1] - c0[None, :, 1]) / np.array([p[3] for p in pl]), 1) if len(P) < 60000 else np.zeros(len(P), int); F.sink(o, np.stack([c0[i, 0], 0 * P[:, 0], -c0[i, 1]], 1), dur=.30); put(o, 'when', 2.42 + .012 * i)
    S.clouds(az=(-80, 60), n=20, y=(200, 430), seed=6)
    def cam(t): e = np.array(c(t)); a = curve([(0, (54, 1., 197)), (.9, (64, 2., 170)), (1.8, (78, 13., 130)), (2.7, (87.5, 29.5, 98)), (3.6, (90, 37.6, 96))], t); return dict(eye=e + wob(t * 1.6, .10), at=a, fov=curve([(0, 74.), (2.0, 68.), (3.6, 64.)], t), fstop=11, focus=30., roll=curve([(0, 5.), (1.3, -5.), (2.6, 1.5), (3.6, 0.)], t))
    S.cam(cam)
SHOT = {'h1': (h1, 'blank'), 'h2': (h2, 'dawn')}
if __name__ == '__main__': run(SHOT)
