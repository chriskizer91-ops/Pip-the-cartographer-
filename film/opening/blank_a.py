"""The map itself (one half of it): g1 the black tide rises, g3 the race along its face, g5 his face and the wave, g7 the torn edge of the world."""
from filmkit import *
from actors import Actor, blinks
from sets import *
from paperworld import *
from rise import Posed, about, rx, glow, _teal
import sets, ink, paperworld
from ink import wave, glints, tendrils, spray, drops, floaters, beads
TEAL = {}
def windy(k, f=17.):
    """ears and scarf in the wind: k(t) 0..1.3 = how strong"""
    def warp(n, L, t):
        b = float(k(t)); q = t * f
        if n == 'body/head':
            for sx in (-1, 1):
                w = ss(.72, 1.25, L[:, 1]) * (L[:, 0] * sx > .16) * ss(.14, .30, L[:, 0] * sx); a = -w * b * (.95 + .13 * math.sin(q + sx) + .06 * math.sin(q * 1.7 + 2 * sx)); y, z = L[:, 1] - .72, L[:, 2] + .02; ca, sa = np.cos(a), np.sin(a); L[:, 1], L[:, 2] = np.where(w > 0, .72 + y * ca - z * sa, L[:, 1]), np.where(w > 0, -.02 + y * sa + z * ca, L[:, 2])
        else:
            if 'k' not in TEAL: TEAL['k'] = _teal()
            w = ((L[:, 0] > .06) & (L[:, 0] < .38) & (L[:, 2] > .12) & (L[:, 1] < .62) & (L[:, 1] > -.08)) * ss(.62, .05, L[:, 1]) * TEAL['k']; a = w * b * (1.45 + .2 * math.sin(q * .8)); y, z = L[:, 1] - .62, L[:, 2] - .30; ca, sa = np.cos(a), np.sin(a); L[:, 0] += w * .30 * b * (1 + .3 * math.sin(q)); L[:, 1], L[:, 2] = np.where(w > 0, .62 + y * ca + z * sa, L[:, 1]), np.where(w > 0, .30 - y * sa + z * ca, L[:, 2])
        return L
    return warp
class Fox(Posed):
    """Posed, but every pose and the wind also hold while one clip melts into the next"""
    def local(s, n, t, k=0):
        ex, s.extra = s.extra, None; Mb = Actor.local(s, n, t, k); s.extra = ex; G = s.pose(n, t) if s.pose else None; return Mb if Mb is None or G is None else G @ Mb
    def _cache(s, o, n, k, N):
        def pts(q, t):
            i = s.idx[q[1]][(n, k)]; J, a, b, u = s.fr(q, t); buf = s.m.clip(q[1])[1]; A, C = J['frames'][a]['meshes'][i], J['frames'][b]['meshes'][i]; rest = s.m.geo(J['meshes'][i]['geo'])[1]['position']
            def one(F): Mx = np.array(F['m'], 'f8').reshape(4, 4).T; return s.m.arr(buf, F['pos']).reshape(-1, 3) if 'pos' in F else rest @ Mx[:3, :3].T + Mx[:3, 3]
            return one(A) * (1 - u) + one(C) * u
        def f(t):
            q, p, u = s.at(t); v = pts(q, t); v = v if p is None or u >= 1 else pts(p, t) * (1 - u) + v * u
            if s.warp and n in ('body', 'body/head'): ex, s.extra = s.extra, None; Lm = Actor.local(s, n, t, k); s.extra = ex; L = (v - Lm[:3, 3]) @ np.linalg.inv(Lm[:3, :3]).T; v = s.warp(n, L.copy(), t) @ Lm[:3, :3].T + Lm[:3, 3]
            G = s.pose(n, t) if s.pose else None; v = v if G is None else v @ G[:3, :3].T + G[:3, 3]; m = s.path(t); return bv(v @ m[:3, :3].T + m[:3, 3])
        d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); g = f'{d}/{s.S.name}_{os.getpid()}_fox_{len(getattr(s.S, "temp", []))}.pc2'; sets.pc2(g, [f(h / 2 / FPS) for h in range(-2, 2 * N + 4)]); sets.cache(s.S, o, g)
SKY = dict(top=(.33, .36, .42), mid=(.68, .64, .56), hor=(1.05, .84, .58))
def only(S, lights, *names):
    """these lights shine on the ink alone"""
    c = bpy.data.collections.new('ink only'); [c.objects.link(o) for o in S.root.objects if o.name.startswith(names)]
    for l in lights: l.light_linking.receiver_collection = c
def run_of(v, T=8.):
    """distance covered at speed v(t), from 0"""
    q = np.linspace(-1, T, int((T + 1) * 240) + 1); c = np.concatenate([[0], np.cumsum([(v(a) + v(b)) / 2 * (b - a) for a, b in zip(q[:-1], q[1:])])]); c -= np.interp(0, q, c); return lambda t: float(np.interp(t, q, c))
def blown(S, name, n, box, way, size=.2, seed=1, follow=None, **k):
    """scraps of paper in a wind: way(t) -> (dx, dy, dz) how far the air has travelled. box may ride along with follow(t)"""
    R = np.random.default_rng(seed); lo, hi = np.array(box[0], 'f8'), np.array(box[1], 'f8'); sp = R.uniform(.7, 1.3, (n, 1)); fo = follow or (lambda t: 0.)
    def f(t, p0, ph): o = np.asarray(fo(t)); u = p0 + np.array(way(t)) * sp + .5 * np.stack([np.sin(2.1 * t + ph[:, 0]), .7 * np.sin(2.9 * t + ph[:, 1]), np.sin(1.7 * t + ph[:, 2])], 1) - o; w = (u - lo) / (hi - lo); fr = w - np.floor(w); return lo + fr * (hi - lo) + o, np.clip(np.minimum(fr, 1 - fr).min(1) * 12, 0, 1)
    return drift(S, name, n, box, size=size, shape='paper', cols=((.88, .79, .62), (.93, .86, .72), (.74, .62, .43)), burst=f, seed=seed, leaf=.45, **k)
def flock(S, n, center, spread, size=.8, seed=3, col=(.90, .82, .66), name='flock', beat=9.):
    """folded paper birds. center(t) -> where the flock is; they look the way they fly"""
    R = np.random.default_rng(seed); ph = R.random((n, 4)) * 6.283; o = R.normal(0, 1, (n, 3)) * spread; sz = size * R.uniform(.75, 1.25, n); V = np.array([[0, .05, .75], [0, .16, -.1], [0, 0, -.8], [1.15, 0, -.25], [-1.15, 0, -.25], [.45, .08, .12], [-.45, .08, .12]]); F = np.array([[0, 1, 5], [5, 1, 3], [1, 2, 3], [0, 6, 1], [6, 4, 1], [1, 4, 2]]); T = (F[None] + np.arange(n)[:, None, None] * 7).reshape(-1, 3)
    def f(t):
        c, d = np.array(center(t), 'f8'), np.array(center(t + .05), 'f8') - np.array(center(t - .05), 'f8'); d /= np.linalg.norm(d) + 1e-9; s_ = np.cross([0, 1, 0], d); s_ /= np.linalg.norm(s_); up = np.cross(d, s_); out = []
        for i in range(n):
            v = V * sz[i]; fl = math.sin(beat * (1 + .15 * math.sin(ph[i, 1])) * t + ph[i, 0]); v = v.copy(); v[3:5, 1] += (.15 + .62 * fl) * sz[i]; v[5:, 1] += .25 * fl * sz[i]; p = c + o[i] + [.6 * math.sin(1.3 * t + ph[i, 2]), .5 * math.sin(1.9 * t + ph[i, 3]), 0]; out.append(p + v[:, :1] * s_ + v[:, 1:2] * up + v[:, 2:] * d)
        return np.concatenate(out)
    return deform(S, name, f, T, [S.vcol(rough=.9, leaf=.4)], col=np.tile(col, (7 * n, 1)) * np.repeat(R.uniform(.8, 1.1, (n, 1)), 7, 0))
# --------------------------------------------------------------------------------------------- g1
def g1(S):
    """he drops onto bare paper; the far line rises into a tide, blots out the sun, and its shadow runs up to his boots"""
    S.sky('blank', sun=(-.26, .165, -.95), suni=9.5, glowk=1.7, disc=6., size=1.0, haze0=40, hazed=1500, hazeh=60, **SKY)
    W = blank(S, flat=[(0, 34), (0, -40), (8, -330)], width=20, size=1500, cell=8., hills=90, cards=130, ring=(70, 640), seed=7, fine=30, near=[(10, -300, 95), (10, -470, 150), (10, -640, 190)])
    y0 = W.y(0, 0); D = lambda t: curve([(0, 560.), (1.1, 500.), (2.4, 345.), (3.6, 236.)], t); H = lambda t: curve([(0, 7.), (.7, 14.), (1.7, 36.), (2.6, 56.), (3.6, 76.)], t)
    V = wave(S, (0, 0), (0, 1), 1500, H, lambda t: -D(t), lambda t: .15 + .85 * ss(.8, 3.2, t), bend=130, cell=4.2, claws=1.5, uneven=1.25, drip=70, fall=0, apron=.8, mat=ink.ink_mat(S, gain=.55, thin=.30))
    only(S, glints(S, V, 3.2, side=1, k=.55), 'wave')
    # Pip lands, sees it, backs away
    bk = lambda t: 1.35 * ss(2.30, 3.42, t); fallh = lambda t: 12. * max(0., .075 - t)
    P = Fox(S, 'pip', [(-9., 'jump', .66, 0.), (.02, 'jump', .66, .5), (.20, 'idle', 0., 1.), (2.28, 'walk', 1.1, -1.05)], lambda t: TRS((.0, (W.y(0, bk(t)) or y0) + fallh(t), bk(t)), yaw=math.pi + .16), faces=[(-9, 'worried')], blendt=.2, hide=('sword',),
        pose=lambda n, t: (lambda sq, up, gust: (about((0, .5, .05), rx(.42 * sq - .10 * up - .05 * gust)) if not n.startswith('leg') else np.eye(4)) @ (about((0, 1.2, .1), TRS(pitch=.18 * sq - .30 * up, yaw=.05 * math.sin(1.2 * t))[:3, :3]) if n == 'body/head' else np.eye(4)))(math.exp(-((t - .17) / .13) ** 2), ss(.7, 2.8, t), ss(2., 3., t)),
        warp=windy(lambda t: .75 * math.exp(-((t - .02) / .10) ** 2) + .10 + .75 * ss(1.7, 2.9, t)))
    # near things: drawn trees the camera backs past, scraps thrown by the landing, then the wind that the tide pushes ahead of itself
    cards(S, [(-6.8, W.y(-6.8, 13) - .1, 13, .25, 8.2, 'pine'), (-2.75, W.y(-2.75, 24.2) - .1, 24.2, .2, 6.8, 'pine'), (7.7, W.y(7.7, 22.5) - .1, 22.5, -.3, 7.4, 'pine'), (12.5, W.y(12.5, 8) - .1, 8, .1, 8., 'grove'), (-15, W.y(-15, -14) - .1, -14, .1, 7.5, 'round'), (17, W.y(17, -26) - .1, -26, .1, 8.5, 'pine')], ['pine', 'round', 'grove'], seed=5)
    def dust(t, p0, ph): a = ph[:, 0]; u = max(t - .09, 0); q = (.4 + ph[:, 1] / 5.); e = (1 - math.exp(-2.6 * u)) / 2.6; r = .35 + 7.5 * q * e; a = np.where(np.abs(np.angle(np.exp(1j * (a - .18)))) < .42, a + 1.2, a); return np.stack([np.sin(a) * r, y0 + .06 + np.maximum((1.2 + 2.6 * (ph[:, 2] / 6.28)) * q * u - 2.0 * u * u, 0) + .05 * np.sin(5 * t + a), np.cos(a) * r], 1), float(u > 0) * np.clip(1 - (t - .7 - ph[:, 3] / 8) / .9, 0, 1)
    drift(S, 'landing', 130, ((0, 0, 0), (1, 1, 1)), size=.17, shape='paper', cols=((.88, .79, .62), (.95, .88, .74)), burst=dust, seed=9, leaf=.4)
    wd = run_of(lambda t: 1.2 + 19 * ss(1.5, 3.2, t)); blown(S, 'scraps', 150, ((-16, .2, -44), (16, 11, 30)), lambda t: (.12 * wd(t), .10 * wd(t), wd(t)), .20, 4, spin=4.)
    flock(S, 34, lambda t: (-2 + 5 * t, 17 + 1.5 * t, -205 + 62 * t), (17, 5.5, 26), 1.25, 5)
    # what lights him when the sun is gone: the last warm sky behind us
    S.area((-6.5, 5.2, 6.5), (0, y0 + 1.2, .4), 2.4, (1., .72, .42), 460); S.area((5, 3.6, 4.5), (0, y0 + 1.4, .4), 2.4, (.55, .62, 1.), 130)
    def cam(t): return dict(eye=curve([(0, (1.5, .75, 8.2)), (1.7, (1.9, 1.7, 17.)), (3.6, (2.4, 2.9, 31.))], t) + np.array([0, y0, 0]) + wob(t, .05) + .07 * math.exp(-max(t - .09, 0) / .13) * (t > .08) * np.array([0, math.sin(75 * t), 0]), at=curve([(0, (.5, 2.0, 0)), (1.7, (.5, 3.2, -10.)), (3.6, (.6, 6.6, -20.))], t) + np.array([0, y0, 0]), fov=curve([(0, 64.), (1.7, 56.), (3.6, 49.)], t), focus=(0, y0 + 1.4, 0), fstop=curve([(0, .9), (3.6, .55)], t), roll=curve([(0, 2.), (3.6, -.6)], t))
    S.cam(cam)
# --------------------------------------------------------------------------------------------- g3
def tumble(S, W, places, d, when, kinds, seed=1):
    """drawn trees that the wave knocks over. when(x, z) = second it is hit, d = which way it falls"""
    for i, (x, z, yaw, size, k) in enumerate(places):
        y = (W.y(x, z) or 0) - .1; o = cards(S, [(x, y, z, yaw, size, k)], kinds=(k,), seed=seed + i); c = np.array([x, y, z]); h = when(x, z); ax = np.array([d[1], 0, -d[0]])
        def f(t, c=c, h=h, ax=ax): a = 1.75 * float(np.clip((t - h) / .75, 0, 1)) ** 1.8; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return about(c, np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K)
        S.move(o, f, scale=False)
def g3(S):
    """long run past the lens: Pip races along the face of the wave, its crest hangs over him, black rain, paper hills go under"""
    S.sky('blank', sun=(.46, .27, .85), suni=9.5, glowk=1.7, sky=.66, haze0=60, hazed=700, hazeh=55, **SKY)
    skyfade(S, 'blank', lambda t: .42, top=(.05, .05, .095), mid=(.17, .14, .20), hor=(.78, .52, .36), haze=(.24, .20, .23), hazes=(1.1, .70, .42), sky=.7, glowk=1.4, haze0=60, hazed=700, hazeh=55)
    S.sc.render.motion_blur_shutter = .28; V = 10.4; zp = lambda t: -18. + V * t; d = np.array([-.72, .69]); d /= np.linalg.norm(d)
    W = blank(S, flat=[(-4, -70), (-4, 70)], width=17, size=760, cell=5.5, hills=30, cards=60, ring=(95, 330), seed=12, fine=0.)
    y0 = W.y(0, 0); H = lambda t: curve([(-.2, 25.), (1.6, 32.), (3.6, 42.)], t); gap = lambda t: curve([(-.2, 17.), (1.7, 9.), (3.6, 2.6)], t); place = lambda t: d[1] * zp(t) - gap(t) - 1.72 * H(t)
    K = wave(S, (0, 0), d, 520, H, place, lambda t: .85 + .3 * ss(0, 3, t), bend=75, cell=1.75, claws=1.7, uneven=1.25, lean=lambda t: .05 + .20 * ss(.4, 3.4, t), drip=80, fall=60, apron=.55, seed=2., mat=ink.ink_mat(S, gain=.8, thin=.45))
    only(S, glints(S, K, 1.7, side=1, k=.8), 'wave')
    P = Fox(S, 'pip', [(-9., 'run', 0., V / 8.2)], lambda t: TRS((0, W.y(0, zp(t)) or y0, zp(t)), yaw=0.), faces=[(-9, 'determined'), (1.02, 'worried'), (1.95, 'determined')], hide=('sword',),
        pose=lambda n, t: (about((0, .55, 0), rx(.16)) if not n.startswith('leg') else np.eye(4)) @ (about((0, 1.2, .1), TRS(pitch=-.12 - .10 * bell(1.45, .5, t), yaw=-.58 - .40 * bell(1.45, .5, t))[:3, :3]) if n == 'body/head' else np.eye(4)), warp=windy(lambda t: .72 + .1 * math.sin(9 * t)))
    trail(S, lambda t: (0, zp(t)), -3.2, S.T + .1, W.y, every=1.2 / (V / 8.2) / 4, r=1.35, dens=22)
    # hills of folded paper and drawn trees that go under
    folded(S, [(x, W.y(x, z) - .3, z, r, h) for x, z, r, h in ((21, -21, 7, 6.5), (30, -4, 9, 9), (20, 9, 5.5, 5), (38, 15, 10, 10.5), (26, 27, 7, 6.5), (47, 38, 11, 11), (30, 48, 8, 7.5), (22, 64, 7, 6.5), (55, 66, 13, 12), (40, 84, 10, 9))], eye=(-15, 0), seed=4)
    ts = np.linspace(-.2, S.T + 1, 90); eg = np.array([place(t) + 1.60 * H(t) for t in ts]); when = lambda x, z: float(np.interp(x * d[0] + z * d[1], eg, ts, left=-9, right=99)); R = np.random.default_rng(3); pl = []
    for i in range(15): x, z = R.uniform(8, 30), -30 + 6.4 * i + R.uniform(-3, 3); k = ('pine', 'round', 'grove')[R.integers(3)]; pl.append((x, z, -1.57 + R.normal(0, .3), {'pine': 6.5, 'round': 5., 'grove': 7.}[k] * R.uniform(.8, 1.25), k))
    pl = [p for p in pl if when(p[0], p[1]) > .1 or True]; tumble(S, W, pl, d, when, None)
    cx = lambda t: curve([(0, -15.), (1.7, -11.4), (3.6, -8.4)], t)
    # crumpled bits of the sheet rushing past, close to the lens
    folded(S, [(cx((z + 18) / V) + 2.3 + R.uniform(0, 1.6), y0 - .05, z + R.uniform(-1, 1), R.uniform(.35, .9), R.uniform(.18, .5)) for z in np.arange(-34, 36, 3.1)], eye=(-13, 0), seed=9, name='crumple')
    # black rain: thrown from the crest so that it comes down round him and past the lens
    n = 230; t0 = R.uniform(-1.6, 3., n); T_ = R.uniform(1.0, 1.7, n); u = R.uniform(-40, 90, n); p0 = np.array([K.crest(float(a), float(max(b, 0))) + np.array([d[0], 0, d[1]]) * min(b, 0) * 9 for a, b in zip(u, t0)]); te = t0 + T_; tx = np.where(R.random(n) < .22, np.array([cx(a) for a in te]) + R.uniform(1.5, 5, n), R.uniform(-9, 16, n)); tg = np.stack([tx, np.full(n, y0), np.array([zp(a) for a in te]) + R.uniform(-15, 13, n)], 1); q = (abs(tg[:, 0]) > 1.5) | (tg[:, 2] < np.array([zp(a) for a in te]) - 3); p0, tg, T_, t0 = p0[q], tg[q], T_[q], t0[q]; v0 = (tg - p0) / T_[:, None] + np.array([0, 4.9, 0]) * T_[:, None]; drops(S, p0, v0, t0, .30 * np.exp(np.minimum(R.normal(-.55, .55, len(p0)), .5)), floor=y0, stretch=.035)
    for i, (h, x, dz, r) in enumerate(((.845, 4.2, -5.0, .95), (1.69, -3.4, -4.0, .8), (2.535, 3.6, -2.6, 1.1))):      # the big ones land on the beat
        c = np.array([x, y0, zp(h) + dz]); b = K.crest(-8. - 12 * i, max(h - 1.2, 0)); q = max(1.2, .1); drops(S, b[None], ((c - b) / q + np.array([0, 4.9 * q, 0]))[None], h - q, np.array([r]), floor=y0, name='big%d' % i, fine=1, stretch=.03); drops(S, *spray(c, 80, up=8.5, out=5.5, size=.26, t0=h, seed=20 + i, dirn=(0, 0, 3.)), floor=y0, name='splash%d' % i)
    wd = run_of(lambda t: 15.); blown(S, 'scraps', 60, ((-12, .1, -16), (12, 5, 16)), lambda t: (-.25 * wd(t), .05 * wd(t), wd(t)), .19, 4, spin=5., follow=lambda t: np.array([0, 0, zp(t)]))
    S.lamp(lambda t: (-5.5, y0 + 2.6, zp(t) + 4.5), (1., .80, .58), 170, .8).visible_camera = False
    def cam(t): z = zp(t); return dict(eye=np.array([cx(t), y0 + curve([(0, .95), (3.6, .75)], t), z + curve([(0, 1.5), (3.6, -1.)], t)]) + wob(t * 2.2, .07), at=np.array([0, y0 + curve([(0, 3.45), (1.7, 2.95), (3.6, 2.3)], t), z + curve([(0, 2.6), (1.7, .6), (3.6, .9)], t)]), fov=curve([(0, 68.), (3.6, 74.)], t), focus=(0, y0 + 1.5, z), fstop=3.2, roll=curve([(0, 2.), (3.6, 5.)], t))
    S.cam(cam)
def bell(c, w, t): return float(ss(c - w, c - w * .45, t) * ss(c + w, c + w * .45, t))
# --------------------------------------------------------------------------------------------- g5
def g5(S):
    """racing backwards in front of him: he looks round, the wave closes in until it fills the picture and its fingers come over the top"""
    S.sky('blank', sun=(-.80, .36, .48), suni=8.5, glowk=1.2, sky=.86, haze0=60, hazed=700, hazeh=55, **SKY); dk = lambda t: .22 + .56 * ss(0, 3.2, t)
    skyfade(S, 'blank', dk, top=(.05, .05, .095), mid=(.15, .12, .18), hor=(.66, .42, .30), haze=(.20, .16, .20), hazes=(.9, .55, .34), sky=.7, glowk=1.2, haze0=60, hazed=700, hazeh=55); sunk(S, lambda t: 1 - .45 * ss(.3, 3.4, t))
    S.sc.render.motion_blur_shutter = .26; V = 10.4; zp = lambda t: -18. + V * t; xp = lambda t: 0.
    W = blank(S, flat=[(0, -90), (0, 60)], width=13, size=620, cell=5.5, hills=34, cards=0, ring=(60, 300), seed=21); y0 = W.y(0, 0)
    H = lambda t: curve([(-.2, 21.), (1.6, 28.), (3.6, 38.)], t); gap = lambda t: curve([(-.2, 44.), (1.3, 25.), (2.6, 9.), (3.6, 4.)], t); place = lambda t: zp(t) - gap(t) - 1.72 * H(t)
    K = wave(S, (0, 0), (0, 1), 330, H, place, lambda t: .85 + .3 * ss(0, 3, t), bend=62, cell=1.75, claws=1.8, uneven=1.3, lean=lambda t: .04 + .16 * ss(.8, 3.4, t), drip=64, fall=60, apron=.55, seed=5., mat=ink.ink_mat(S, gain=.8, thin=.45)); GL = glints(S, K, 2.2, side=-1, k=.8)
    look = lambda t: bell(1.12, .56, t)
    P = Fox(S, 'pip', [(-9., 'run', .1, V / 8.2)], lambda t: TRS((xp(t), W.y(0, zp(t)) or y0, zp(t)), yaw=0.), faces=[(-9, 'determined'), (.72, 'worried'), (1.64, 'determined')],
        pose=lambda n, t: (about((0, .55, 0), TRS(pitch=.14, yaw=.40 * look(t))[:3, :3]) if not n.startswith('leg') else np.eye(4)) @ (about((0, 1.2, .1), TRS(pitch=-.14 - .12 * look(t), yaw=.16 + .62 * look(t), roll=.05 * math.sin(5 * t))[:3, :3]) if n == 'body/head' else np.eye(4)), warp=windy(lambda t: .66 + .1 * math.sin(9 * t)), sss=.04)
    trail(S, lambda t: (0, zp(t)), -3.4, S.T + .1, W.y, every=1.2 / (V / 8.2) / 4, r=1.35, dens=22)
    R = np.random.default_rng(3); ts = np.linspace(-.2, S.T + 1, 90); eg = np.array([place(t) + 1.60 * H(t) for t in ts]); when = lambda x, z: float(np.interp(z - 62 * (x / 165) ** 2, eg, ts, left=-9, right=99))
    pl = []
    for i, z in enumerate(np.arange(-64, 30, 6.4)): sd = 1 if i % 2 else -1; x = sd * R.uniform(7.5, 15) if z > -22 else sd * R.uniform(6, 26); k = ('pine', 'round', 'grove')[R.integers(3)]; pl.append((x, z + R.uniform(-1.5, 1.5), R.normal(0, .3), {'pine': 6.5, 'round': 5., 'grove': 7.}[k] * R.uniform(.8, 1.25), k))
    tumble(S, W, pl, (0, 1), when, None); folded(S, [(x, W.y(x, z) - .3, z, r, h) for x, z, r, h in ((-24, -44, 8, 8), (21, -52, 8, 9), (-30, -18, 9, 9), (28, -24, 8, 7.5), (-17, -66, 7, 7), (14, -74, 7, 7), (30, 6, 9, 8), (-33, 8, 9, 9))], eye=(0, 0), seed=4)
    def eye(t): z = zp(t); return np.array([curve([(0, 2.5), (1.7, 1.9), (3.6, 1.15)], t), y0 + curve([(0, 1.05), (1.7, 1.15), (3.6, .95)], t), z + curve([(0, 9.2), (1.4, 6.6), (3.6, 4.7)], t)]) + wob(t * 2.6, .05)
    # the fingers: they grow out of the hanging crest, come over the top of the picture and close round him
    F_ = [(-15, -4.6, 1.4, 5.5, 1.30, 0.), (-6, -2.1, 3.9, 4.6, 1.75, 1.3), (3, 1.0, 4.4, 5.2, 2.05, 2.1), (12, 3.4, 3.3, 4.2, 1.55, 3.3), (21, 6.0, 1.3, 6.0, 1.15, 4.7)]; q = np.linspace(0, 1, 26)      # u on the crest, where the tip ends: x, y, metres behind him; starts at; phase
    def fingers(t):
        C, Q = [], []
        for u, x, y, bz, s0, ph in F_:
            a = np.array(K.p(u, ink.LIP - .015, t)[0]); g = float(ss(s0, s0 + 1.45, t)); wv = np.array([math.sin(1.9 * t + ph), .7 * math.sin(2.4 * t + 2 * ph), math.sin(1.6 * t + ph)]); kk = 1 - .26 * float(ss(2.55, 3.45, t)); tip = np.array([x * kk, y0 + 2. + (y - 2.) * kk, zp(t) - bz * kk]) + .22 * wv; up = mix(a, tip, .55) + np.array([x * .4, 7 + .22 * H(t), 3.]); c = mix(a, tip, .9) + np.array([x * .35, 5.5, 1.8]); full = ink._bez(a, up, c, tip, q); sh = ink._bez(a, a + [0, 1.5, 2.], a + [0, 1., 4.], a + [0, -2., 5.], q); p = mix(sh, full, g); L = np.sin(q * 9 - 4 * t + ph)[:, None] * np.array([.35, .15, .2]) * (q * (1 - q) * 4)[:, None]; C.append(p + L); Q.append((2.8 * (1 - q) ** 2 + 1.35 * (1 - q) ** .8 + .05 + .30 * np.exp(-((q - .80) / .07) ** 2) * g) * (1.35 if abs(x) < 3 else 1.1) * (.35 + .65 * g) * (1 + .10 * np.sin(q * 31 + ph)))
        return np.array(C), np.array(Q)
    ink.tube(S, 'fingers', fingers, 26, 11, k=len(F_), mat=ink.ink_mat(S, gain=1.1, thin=.45)); only(S, GL, 'wave', 'fingers')
    n = 120; t0 = R.uniform(-1., 3., n); T_ = R.uniform(1., 1.6, n); te = t0 + T_; p0 = np.array([K.crest(float(a), float(max(b, 0))) for a, b in zip(R.uniform(-34, 34, n), t0)]); tg = np.stack([R.uniform(-10, 10, n), np.full(n, y0), np.array([zp(a) for a in te]) + R.uniform(-9, 4, n)], 1); ok = abs(tg[:, 0]) > 1.6; p0, tg, T_, t0 = p0[ok], tg[ok], T_[ok], t0[ok]; drops(S, p0, (tg - p0) / T_[:, None] + np.array([0, 4.9, 0]) * T_[:, None], t0, .26 * np.exp(np.minimum(R.normal(-.6, .5, len(p0)), .5)), floor=y0, stretch=.035)
    for i, (h, x, dz, r) in enumerate(((.845, 3.4, -5.5, .8), (1.69, -3.6, -4.6, .9), (2.535, 3.0, -3.6, 1.0))): c = np.array([x, y0, zp(h) + dz]); b = K.crest(x * 3, max(h - 1.2, 0)); drops(S, b[None], ((c - b) / 1.2 + np.array([0, 5.88, 0]))[None], h - 1.2, np.array([r]), floor=y0, name='big%d' % i, stretch=.03); drops(S, *spray(c, 80, up=8., out=5., size=.24, t0=h, seed=30 + i, dirn=(0, 0, 4.)), floor=y0, name='splash%d' % i)
    wd = run_of(lambda t: 17.); blown(S, 'scraps', 55, ((-8, .1, -14), (8, 6, 9)), lambda t: (0, .05 * wd(t), wd(t)), .16, 4, spin=5., follow=lambda t: np.array([0, 0, zp(t)]))
    rim = S.lamp(lambda t: (3.6, y0 + 3.4, zp(t) - 3.0), (.52, .48, 1.), 420, .5); rim.visible_camera = False; only(S, [rim], 'pip'); S.lamp(lambda t: (-2.8, y0 + 2.2, zp(t) + 4.2), (1., .78, .52), 95, .7).visible_camera = False
    S.cam(lambda t: dict(eye=eye(t), at=np.array([curve([(0, .9), (1.7, .55), (3.6, .55)], t), y0 + curve([(0, 2.8), (1.7, 2.2), (3.6, 2.28)], t), zp(t)]), fov=curve([(0, 58.), (1.7, 52.), (3.6, 50.)], t), focus=(0, y0 + 1.75, zp(t) + .4), fstop=1.6, roll=curve([(0, -2.), (3.6, -5.)], t)))
# --------------------------------------------------------------------------------------------- g7
def g7(S):
    """the torn edge of the last sheet: he skids to a stop, scraps fall into nothing, he turns round and there it stands; the light goes out"""
    S.sky('blank', sun=(-.80, .30, -.40), suni=10.5, glowk=1.6, sky=.74, haze0=70, hazed=420, hazeh=40, **SKY); out = lambda t: .30 + .70 * ss(1.2, 3.5, t)
    skyfade(S, 'blank', out, top=(.050, .050, .095), mid=(.15, .12, .17), hor=(.62, .37, .24), haze=(.16, .13, .17), hazes=(.80, .46, .27), sky=.7, glowk=1.2, haze0=60, hazed=340, hazeh=60); sunk(S, lambda t: 1 - .86 * ss(1.3, 3.25, t))
    W = blank(S, flat=[(0, 0), (0, -70)], width=16, edge=((0, 0), (0, 1)), size=640, cell=5.5, hills=40, cards=70, ring=(60, 320), seed=11); y0 = W.y(0, -1.)
    v = lambda t: 10.4 * ss(.95, .30, t); s_ = run_of(v); zp = lambda t: -.95 - (s_(4.) - s_(t)); yaw = lambda t: math.pi * ss(1.42, 2.08, t) * .97; gy = lambda t: W.y(0, min(zp(t), -.7)) or y0
    lean = lambda t: float(ss(.30, .50, t) * ss(1.02, .80, t)); tip = lambda t: float(ss(.84, 1.06, t) * ss(1.42, 1.14, t)); up = lambda t: float(ss(1.8, 2.9, t))
    def pose(n, t):
        G = about((0, .05, 0), rx(-.42 * lean(t) + .16 * tip(t) + .05 * math.sin(16 * t) * tip(t)))
        if not n.startswith('leg'): G = G @ about((0, .55, .05), rx(-.10 * lean(t) + .22 * tip(t) - .12 * up(t)))
        if n == 'body/head': G = G @ about((0, 1.2, .1), TRS(pitch=.30 * lean(t) + .30 * tip(t) - .36 * up(t), yaw=-.5 * bell(1.45, .4, t))[:3, :3])
        if n.startswith('body/armR') and n == 'body/armR' or n.startswith('body/armR/'): G = G @ about((.42, .95, 0), TRS(roll=.9 * lean(t) + .8 * tip(t) + .35 * math.sin(19 * t) * tip(t))[:3, :3])
        if n.startswith('body/armL'): G = G @ about((-.42, .95, 0), TRS(roll=-.9 * lean(t) - .8 * tip(t) + .35 * math.sin(19 * t + 1) * tip(t))[:3, :3])
        return G
    P = Fox(S, 'pip', [(-9., 'run', .2, 10.4 / 8.2), (.34, 'block', .4, .3), (1.40, 'walk', .0, 1.5), (2.10, 'idle', .0, 1.)], lambda t: TRS((0, gy(t) - .06 * lean(t), zp(t)), yaw=yaw(t)), faces=[(-9, 'determined'), (.52, 'surprised'), (1.15, 'worried')], hide=('sword',), pose=pose, warp=windy(lambda t: .66 * (1 - ss(.3, .75, t)) - .25 * lean(t) + .10 + .55 * ss(2.0, 3., t)), blendt=.14)
    trail(S, lambda t: (0, zp(t)), -2.4, .62, W.y, every=.24, r=1.3, dens=22)
    H = lambda t: curve([(-.2, 22.), (1.4, 27.), (3.6, 36.)], t); K = wave(S, (0, -70), (0, 1), 400, H, lambda t: curve([(-.2, -92.), (1.4, -42.), (3.6, 1.)], t), lambda t: .8 + .35 * ss(0, 3.2, t), bend=66, cell=1.75, claws=1.7, uneven=1.25, lean=lambda t: .10 * ss(1.5, 3.4, t), drip=56, fall=50, apron=.6, seed=0., mat=ink.ink_mat(S, gain=.8, thin=.5)); only(S, glints(S, K, 3., side=-1, k=.6), 'wave')
    # the edge gives way under his boots
    R = np.random.default_rng(6); n = 240; x0 = np.where(R.random(n) < .7, R.normal(0, .8, n), R.uniform(-9, 9, n)); tt = np.where(R.random(n) < .62, R.uniform(.42, 1.15, n), R.uniform(-.6, 3.2, n)); vz = np.where(tt < .95, R.uniform(.3, 4.2, n), R.uniform(.05, .7, n)); vy = np.where(tt < .95, R.uniform(0, 2.6, n), 0.)
    def fall(t, p0, ph): u = np.maximum(t - tt, 0); e = (1 - np.exp(-1.5 * u)) / 1.5; return np.stack([x0 + .35 * np.sin(3 * u + ph[:, 0]) * np.minimum(u, 1) + ph[:, 2] * .05 * u, y0 - .02 + vy * e - 3.4 * (u - e) , .10 + (ph[:, 1] / 6.3 - .8) * .5 + vz * e], 1), np.where(u > 0, 1., 0.) * np.clip(3.2 - u, 0, 1)
    drift(S, 'crumbs', n, ((0, 0, 0), (1, 1, 1)), size=.15, shape='paper', cols=((.80, .70, .52), (.88, .79, .62), (.66, .54, .37)), burst=fall, seed=9, leaf=.4, spin=4.)
    wd = run_of(lambda t: 6 + 10 * ss(1.2, 3., t)); blown(S, 'scraps', 90, ((-14, -3, -22), (14, 9, 13)), lambda t: (0, .06 * wd(t), wd(t)), .18, 4, spin=4.)
    S.area((-5.5, 5., 6.), (0, y0 + 1.3, -.9), 2.2, (1., .74, .46), 300); S.area((5.5, 2.6, 5.5), (0, y0 + 1.4, -.9), 2.5, (.58, .66, 1.), 260)
    def cam(t): return dict(eye=np.array([0, y0, 0]) + curve([(0, (4.4, 1.5, 6.6)), (1.0, (3.5, 1.15, 5.7)), (2.0, (2.5, 1.2, 8.6)), (3.6, (1.7, 1.75, 16.))], t) + wob(t * 1.5, .05), at=np.array([0, y0, 0]) + curve([(0, (-.6, .35, -2.5)), (1.0, (-.45, 1.12, -1.2)), (2.0, (0, 2.6, -6.)), (3.6, (0, 6.3, -20.))], t), fov=curve([(0, 60.), (1.0, 54.), (2.1, 62.), (3.6, 76.)], t), focus=(0, y0 + 1.5, zp(t) + .3), fstop=curve([(0, 2.), (1.3, 2.), (3.6, 6.)], t), roll=curve([(0, 4.), (1.2, 2.), (3.6, 0.)], t))
    S.cam(cam)
SHOT = {'g1': (g1, 'blank'), 'g3': (g3, 'blank'), 'g5': (g5, 'blank'), 'g7': (g7, 'blank')}
LOOK = {'g1': dict(exposure=1.06, contrast=1.20, glowk=.10), 'g3': dict(exposure=1.12, contrast=1.16), 'g5': dict(exposure=1.10, contrast=1.14), 'g7': dict(exposure=1.10, contrast=1.14)}
if __name__ == '__main__':
    import cutlist; [cutlist.LOOK.setdefault(k, v) for k, v in LOOK.items()]; run(SHOT)
