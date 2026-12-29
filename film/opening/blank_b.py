"""The world of bare paper, second half: g2 (boots and blooms), g4 (arms of ink), g6 (from high above), g8 (silence under the wave), h3 (all the lands)."""
from filmkit import *
from actors import Actor, blinks
from sets import *
from paperworld import *
import sets, paperworld, ink
from home import Act, ears, RUN
from deep import Windy
from rise import slowmo, ramp, about, rx, glow
SUN = (-.88, .25, -.20)
class Fox(Windy, Act):
    """Pip with limbs that can be turned (home.Act) and the wind in his scarf (deep.Windy)"""
def running(t0, T, k=1.): n = int((T - t0) * k / RUN) + 2; return [(t0 + i * RUN / k, 'run', .267, k) for i in range(n)]
_FT = {}
def feet():
    """how far forward each boot is in the run clip (one number per picture of the clip), and the moments of the clip it lands"""
    if not _FT:
        from pipload import Model; m = Model(PIPD); J, _ = m.clip('run'); nm = [q['name'] for q in J['meshes']]
        for q in 'LR': i = nm.index(f'leg{q}/knee{q}'); _FT[q] = np.array([m.verts('run', f, i)[0][:, 2].mean() for f in range(len(J['frames']))])
    return _FT
def only(S, lights, objs, name):
    """these lights shine on these objects alone (so the ink can glint without colouring the paper)"""
    c = bpy.data.collections.new(name); [c.objects.link(o) for o in objs]
    for l in lights: l.light_linking.receiver_collection = c
def tide(S, origin, height, place, lights=1.6, width=420, bend=30, side=-1, thin=.22, at=1.5, **k):
    """the black tide of the paper world: ink.wave without a shadow (the low sun comes past its end), seen clearly through the haze, with its own cold and violet glints"""
    n = len(S.root.objects); W = ink.wave(S, origin, (0, 1), width, height, place, **{**dict(curl=1.05, bend=bend, cell=height / 26, claws=1.5, uneven=1.35, mat=ink.ink_mat(S, thin=thin)), **k}); o = list(S.root.objects)[n:]
    for q in o: q.visible_shadow = False
    if lights: only(S, ink.glints(S, W, at, side, lights), o, 'ink only')
    W.objs = o; return W
def g2(S):
    T = S.T; V = 7.6; K = .86; T0 = -3.2                     # speed, speed of his legs, first step on the paper
    S.sky('blank', sun=(-.86, .25, -.32), suni=11., glowk=1.3, hazed=420, haze0=40, hazeh=60)
    Z = lambda t: V * t; X = lambda t: 2.4 * math.sin(.95 * t + .5)
    W = blank(S, flat=[(0, -190), (0, 60)], width=11, near=[(0, -100, 34)], cards=130, hills=70, seed=7)
    def path(t): x, z = X(t), Z(t); return TRS((x, W.y(x, z), z), yaw=math.atan2(X(t + .02) - X(t - .02), .04 * V), roll=-.10 * math.cos(.95 * t + 2.07))
    f = feet(); big = lambda q: lambda t: TRS(pitch=-1.5 * (np.interp(((t - T0) * K % RUN + .267), np.arange(37) / 30, np.r_[f[q], f[q][0]]) - .06))
    P = Fox(S, 'pip', running(T0, T + .2, K), path, pose=[('legL', big('L')), ('legR', big('R')), ('body', lambda t: TRS(pitch=.12))], hide=('sword',), blendt=.02, faces=[(-9, 'determined')], wind=(.1, .12, -1), long=1.0)
    tide(S, (0, -190), 62, lambda t: 9 * t, lights=.24, mat=ink.ink_mat(S, gain=.6, thin=.22)); S.sc.render.motion_blur_shutter = .36; drift(S, 'scraps', 120, ((-14, 0, -12), (14, 9, 44)), vel=(1.5, .5, 5.), size=.10, cols=((.86, .78, .62), (.92, .86, .74), (.10, .06, .12)), shape='paper', spin=6.)
    R = np.random.default_rng(3); pl = [(-R.uniform(4.2, 10) - (.0 if i % 3 else 5), z + R.uniform(-1, 1), R.uniform(2.6, 6.), ('pine', 'bush', 'pine', 'round', 'grove')[i % 5]) for i, z in enumerate(np.arange(1, 34, 2.4))]; cards(S, [(x, W.y(x, z) - .08, z, R.normal(1.2, .5), h, k) for x, z, h, k in pl], seed=5)
    trail(S, path, T0, T + .1, W.y, r=1.25, every=.155 / K, phase=.02, side=.2, dens=34, speed=7., gold=1.3)
    def cam(t):
        a = math.radians(curve([(0, 138), (1.0, 118), (2.1, 66), (3.4, 26)], t)); d = curve([(0, 3.9), (1., 4.0), (2.1, 6.4), (3.4, 11.6)], t); h = curve([(0, .34), (1., .42), (2.1, 1.6), (3.4, 3.3)], t); m = np.array([X(t) * .85, W.y(X(t), Z(t)), Z(t)])
        e = m + [math.sin(a) * d, h, math.cos(a) * d]; at = m + curve([(0, (0, .74, -.7)), (1., (0, .78, -.9)), (2.1, (.1, 1.7, -1.6)), (3.4, (0, 3.5, -9.))], t); return dict(eye=e, at=at, fov=curve([(0, 56), (1.2, 58), (3.4, 74)], t), focus=m + [0, .5, -.5], fstop=curve([(0, 10), (1, 10), (3.4, 12)], t), roll=curve([(0, -4), (3.4, 2)], t))
    S.cam(cam)
def stride(T0, K, on=lambda t: 1.):
    """bigger steps for a run seen from close: turns for legL and legR"""
    f = feet(); return [(f'leg{q}', lambda t, q=q: TRS(pitch=-1.5 * on(t) * (np.interp(((t - T0) * K % RUN + .267), np.arange(37) / 30, np.r_[f[q], f[q][0]]) - .06))) for q in 'LR']
def track(S, o, f):
    """an object that only changes its place: f(t) -> point"""
    o.animation_data_clear() if False else None
    for fr in range(-1, S.sc.frame_end + 2): o.location = bv(f(fr / FPS)); o.keyframe_insert('location', frame=fr)
    linear(o)
def g4(S):
    T = S.T; H = [h - S.start for h in (105.09, 105.63, 105.94, 106.51, 107.316)]; CUT = H[4]; h1_, h2_ = H[1], H[2] + .03; R0 = h2_ - .20; print('hits', H)
    S.sky('blank', sun=(-.86, .25, -.32), suni=11., glowk=1.3, hazed=420, haze0=40, hazeh=60)
    ck = ramp([(0, 1), (CUT + .07, 1), (CUT + .17, .13), (CUT + .52, .13), (T, .55), (T + 1, .55)])
    sp = [(-3, 7.8), (R0, 7.8), (R0 + .1, 8.6), (R0 + .5, 7.4), (R0 + .7, 7.6), (CUT - .30, 7.6), (CUT - .02, 2.2), (CUT + .3, .6), (9, 0)]; zz = ramp(sp); Z = lambda t: zz(ck(t)) if t > -.9 else zz(-.9) + 7.8 * (t + .9); z1 = Z(CUT)
    W = blank(S, flat=[(0, -190), (0, 70)], width=11, near=[(0, -100, 34), (6, 16, 16)], cards=120, hills=70, seed=7); X = lambda t: 0.
    yw = lambda t: -.10 * ss(CUT - .4, CUT, t)
    hop = lambda t: 1.05 * max(0, 1 - ((ck(t) - CUT - .07) / .32) ** 2); path = lambda t: TRS((0, W.y(0, Z(t)) + hop(t), Z(t)), yaw=yw(t), roll=.12 * hop(t))
    n0 = R0 + .62; TL = running(-.6, R0 - .02) ; TL = [q for q in TL if q[0] < R0] + [(R0, 'roll', 0, 1.)] + [(a, 'run', .267, 1.) for a in np.arange(n0, CUT - .24, RUN)] + [(CUT - .24, 'attack3', 0, 1.), (CUT + .07, 'attack3', .31, .2)]
    P = Fox(S, 'pip', TL, path, pose=[('body/head', lambda t: TRS(pitch=-.10 * ss(CUT, CUT + .5, t))), ('body/armL', lambda t: TRS(pitch=-.75 * ss(CUT - .12, CUT - .02, ck(t)) * ss(CUT + .17, CUT + .08, ck(t))))], blendt=.06, faces=[(-9, 'determined')], wind=(.15, .15, -1), long=.95)
    y = lambda x, z: W.y(x, z); g = lambda x, z: np.array([y(a, b) if y(a, b) is not None else 0. for a, b in zip(np.ravel(x), np.ravel(z))]).reshape(np.shape(x))
    za, zb = Z(h1_), Z(h2_)
    root = lambda x, z: (x, y(x, z) - .3, z)
    QC = .56
    arms = [dict(root=root(-5.5, za - 4.5), target=(-.5, y(0, za - 2.2), za - 2.2), hit=h1_, rise=-.35, r=.85, lift=8, side=.4),
            dict(root=root(-5.2, zb + 1.2), target=(4.6, y(4.6, zb + 1.8), zb + 1.8), hit=h2_, rise=.10, r=.80, lift=4.4, side=0., back=.8),
            dict(root=root(-6.0, z1 - 1.2), target=(3.6, y(0, z1) + .4, z1 + .9), hit=CUT + .012, rise=1.05, r=.80, lift=3.7, side=-.15, back=1.5, cut=(CUT, QC)),
            dict(root=root(7.5, z1 - 13), target=(1.5, y(1.5, z1 - 9), z1 - 9), hit=H[3], rise=.55, r=.9, lift=9, side=-.3),
            dict(root=root(-15, z1 - 15), target=(-7, y(-7, z1 - 9), z1 - 9), hit=H[0], rise=-.6, r=1.1, lift=11, side=.3, after='recoil'),
            dict(root=root(9, z1 - 24), target=(3, 0, z1 - 14), hit=T + 2, rise=1.2, r=1.3, lift=15, side=.5)]
    n = len(S.root.objects)
    with slowmo(S, ck):
        A = ink.tendrils(S, arms, mat=ink.ink_mat(S, gain=.55), floor=lambda x, z: g(x, z), seed=3, n=46, m=10)
        F = [ink.blot((a['root'][0], a['root'][2]), (lambda t, a=a: 2.6 * a['r'] * ss(a['rise'] - .1, a['rise'] + .9, t)), .3, 1.) for a in arms[:5]]; ink.flood(S, ink.grow(*F), (-19, 11, min(a['root'][2] for a in arms) - 4, z1 + 3), .42, thick=.30, height=g, ripple=.4)
        [print(q, A.at(2, q, CUT).round(2)) for q in (.4, .5, .6, .7, .8, .9)]; cp = A.at(2, QC, CUT); print('cut at', cp, 'pip', z1, y(0, z1)); ink.drops(S, *ink.spray(cp, 70, up=5, out=5, size=.20, t0=CUT, dirn=(2.5, 1.0, 4.5), spread=.5, late=.05, seed=9), floor=lambda x, z: g(x, z), name='to lens')
    o = list(S.root.objects)[n:]; L = S.area((9, 9, z1 + 9), (-3, 4, z1 - 4), 7, (.36, .46, 1.), 1500), S.area((-14, 5, z1 + 12), (-3, 4, z1 - 4), 6, (.62, .30, 1.), 1100); only(S, L, o, 'arms only')
    tide(S, (0, -170), 62, lambda t: 9 * ck(t), lights=.24, mat=ink.ink_mat(S, gain=.6, thin=.22))
    TR = trail(S, path, -3., CUT - .1, W.y, r=1.2, every=.155, phase=.02, side=.2, dens=30, speed=7., gold=1.3)
    drift(S, 'scraps', 130, ((-14, 0, -4), (12, 9, z1 + 10)), vel=(1.5, .5, 5.), size=.09, cols=((.86, .78, .62), (.92, .86, .74), (.10, .06, .12)), shape='paper', spin=6.)
    sw = 'body/armL/elbowL/handL/sword'; tip = lambda t: (P.M(sw, t) @ np.array([0, .62, .05, 1.]))[:3]; print('tip', tip(CUT))
    G = S.glint(tip(CUT), .55, (1, .95, .80), 11, lambda t: ss(CUT + .30, CUT + .46, t) * (.35 + .65 * ss(T, CUT + .46, t))); track(S, G, tip)
    S.area((3.5, 4.5, z1 + 6), (0, 1.5, z1), 2.5, (1., .84, .66), 260)
    def cam(t):
        z = Z(t); k = ss(1.45, CUT + .1, t); m = np.array([0, y(0, z), z]); e = curve([(0, (4.6, 1.5, 9.5)), (1.1, (4.4, 1.2, 8.2)), (1.8, (3.8, 1.0, 7.0)), (CUT, (2.4, .42, 6.2)), (T, (1.9, .36, 5.3))], t); a = curve([(0, (-1.6, 2.6, 0)), (1.1, (-.8, 2.0, 0)), (1.8, (-1.4, 2.6, 0)), (CUT, (-.5, 2.35, 0)), (T, (-.4, 2.55, 0))], t)
        q = sum(.09 * math.exp(-max(t - h, 0) / .16) * ss(h - .01, h + .02, t) for h in (h1_, h2_, H[3], CUT)); return dict(eye=m + e + q * np.array([math.sin(63 * t), math.sin(81 * t), 0]), at=m + a, fov=curve([(0, 64), (1.8, 64), (CUT, 62), (T, 58)], t), focus=m + [0, 1.4, .2], fstop=curve([(0, 9), (1.8, 7), (CUT, 3.5), (T, 3.2)], t), roll=curve([(0, 3), (1.2, -5), (CUT, 4), (T, 1)], t))
    S.cam(cam)
def g6(S):
    """111.54 from very high above: one small fox and his thin green trail on an enormous sheet, the black closing in from three sides like a hand"""
    T = S.T; V = 8.; Z = lambda t: V * t; X = lambda t: 5. * math.sin(.33 * t + .4) + 1.2 * math.sin(.9 * t); H1, H2 = 112.39 - S.start, 114.07 - S.start
    S.sky('blank', sun=(-.80, .36, -.42), suni=12., glowk=1., hazed=2600, haze0=150, hazeh=60)
    W = blank(S, flat=[(X(t), Z(t)) for t in np.linspace(-9, 6, 16)], width=15, hills=80, cards=100, seed=9, ring=(34, 300), size=560, grid=24.)
    path = lambda t: TRS((X(t), W.y(X(t), Z(t)), Z(t)), yaw=math.atan2(X(t + .02) - X(t - .02), .04 * V))
    P = Fox(S, 'pip', running(-1., T + .2), path, pose=[('body', lambda t: TRS(pitch=.12))], hide=('sword',), blendt=.02, faces=[(-9, 'determined')], wind=(.1, .12, -1), long=1.3)
    trail(S, path, -8.5, T + .1, W.y, r=1.25, every=.17, phase=.02, side=.25, dens=26, speed=7., gold=1.6, flakes=False)
    # ---- the hand: a palm from the north, fingers from both sides, all reaching for him
    c = lambda t: np.array([X(t), Z(t)]); q_ = lambda t: float(np.clip(.60 * t / T + .16 * ss(H1 - .25, H1, t) + .24 * ss(H2 - .25, H2, t), -.1, 1.05))
    def finger(a, b, w, t0, v, seed):
        """one long finger from a toward b, round tip, wandering edges"""
        a, b = np.array(a, 'f8'), np.array(b, 'f8'); L = np.linalg.norm(b - a); d = (b - a) / L; n = np.array([-d[1], d[0]])
        def f(x, z, t):
            s_ = (x - a[0]) * d[0] + (z - a[1]) * d[1]; l = (x - a[0]) * n[0] + (z - a[1]) * n[1]; l = l + 5 * np.sin(s_ / 23 + seed) + 1.5 * np.sin(s_ / 7.7 + 2 * seed + t); r = v(t) - s_; k = w * (1 + .16 * np.sin(s_ / 13 + seed * 3)) * np.sqrt(np.clip(r / (w * 1.6), 0, 1)) * (1 + .7 * np.clip(-s_ / 60 + .35, 0, 1)); return np.where(r > 0, k - abs(l), -np.hypot(np.minimum(r, 0), np.maximum(abs(l) - w * .3, 0))) + 1.2 * ink.noise(x / 6, z / 6, seed + t * .4)
        return f
    tip = lambda a, b, u, w, sd: finger(a, b, w, 0, (lambda t, L=math.dist(a, b): L * mix(u, 1., q_(t))), sd)
    F = [ink.line((0, 0), (0, 1), lambda t: Z(t) - mix(46, 27, q_(t)), 5., 20., rough=.8), ink.line((0, 0), (-1, .10), lambda t: -mix(66, 45, q_(t)), 8., 24., 3.), ink.line((0, 0), (1, .08), lambda t: -mix(70, 47, q_(t)), 8., 24., 7.),
         tip((-90, -22), (-10, 17), .60, 4.6, 1.), tip((-92, 24), (-8, 38), .62, 5., 2.3), tip((92, -14), (15, 13), .60, 4.6, 4.1), tip((94, 28), (10, 42), .60, 5., 5.2), tip((-24, -70), (-8, 25), .66, 3.7, 6.6), tip((30, -66), (17, 27), .64, 3.7, 7.7)]
    gx, gz = np.arange(-170, 171, 4.), np.arange(-170, 171, 4.); Y = np.array([[W.y(a, b) or 0. for a in gx] for b in gz]); from scipy.ndimage import map_coordinates; hh = lambda x, z: map_coordinates(Y, [(np.asarray(z) + 170) / 4, (np.asarray(x) + 170) / 4], order=1, mode='nearest')
    fl = ink.flood(S, ink.grow(*F, k=2.2), (-165, 165, -165, 120), 1.2, thick=2.3, height=lambda x, z: np.minimum(hh(x, z), 9.), ripple=.7, scale=9., mat=ink.ink_mat(S, gain=.16, rough=.13), flow=.8, rim=5.)
    a = S.area((60, 130, -90), (0, 0, 10), 60, (.36, .46, 1.), 15000), S.area((-70, 110, 90), (0, 0, 10), 50, (.62, .30, 1.), 6000); only(S, a, [fl.obj], 'ink only')
    R = np.random.default_rng(2)
    def cam(t):
        q = ss(-.8, T + .5, t); h = mix(38, 84, q); m = c(t) * [.8, .92]; m = np.array([m[0], 0, m[1]]); a = math.radians(-34 + 13 * t); d = h * mix(.30, .16, q); return dict(eye=m + [math.sin(a) * d, h, math.cos(a) * d], at=m + [0, 0, -2 - 3 * q], fov=54, fstop=22, focus=h)
    S.cam(cam, clip=(1., 9000))
def plot(S, y, c=(0, -.18), r=.46, seed=4):
    """the one small patch of living green: grass, clover leaves and a single flower"""
    L = paperworld._tufts(S); R = np.random.default_rng(seed); o = L[8]; P = points(o); n = len(P) // 2; T = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', T); T = T.reshape(-1, 3); a = o.data.color_attributes[0]; C = np.empty(len(P) * 4, 'f4'); a.data.foreach_get('color', C); C = C.reshape(-1, 4); L[8] = S.mesh('one flower', P[:n] - [P[0, 0], P[0, 1], 0], T[(T < n).all(1)], list(o.data.materials), col=C[:n], colname='shade', link=False, blender=True)
    h_ = .30; V, Tr, Cc = [], [], []; st = np.stack([.022 * np.sin(np.linspace(0, 2.6, 6)), np.linspace(0, h_, 6), np.zeros(6)], 1)
    for i, p in enumerate(st): V += [p + [.0062 * math.cos(b), 0, .0062 * math.sin(b)] for b in (0, 2.09, 4.19)]; Cc += [[.10, .26, .04]] * 3; Tr += [[3 * i - 3 + b, 3 * i - 3 + (b + 1) % 3, 3 * i + b] for b in range(3)] * (i > 0) + [[3 * i - 3 + (b + 1) % 3, 3 * i + (b + 1) % 3, 3 * i + b] for b in range(3)] * (i > 0)
    c0 = st[-1] + [0, .030, 0]; m = 96                      # the head: many small folded petals in a ball, pale below, rose above
    for i in range(m):
        q = 1 - 2 * (i + .5) / m; an = 2.39996 * i; d = np.array([math.cos(an) * math.sqrt(1 - q * q), q, math.sin(an) * math.sqrt(1 - q * q)]); u = np.cross(d, [0, 1, .01]); u /= np.linalg.norm(u); w = np.cross(u, d); L_ = .058 * (.9 + .2 * R.random()) * (1.0 + .12 * q); k = len(V); tip = c0 + d * L_ + np.array([0, .012 * (1 - abs(q)), 0]); mid = c0 + d * L_ * .62; V += [c0 + d * .012, mid - u * .0125, mid + w * .006 + d * .004, mid + u * .0125, tip]; top = np.array([.90, .20, .42]) * (.85 + .3 * R.random()); low = np.array([.95, .66, .62]); col = mix(low, top, ss(-.7, .3, q)); Cc += [col * .55, col * .9, col * 1.05, col * .9, mix(col, np.array([1., .80, .86]), .55)]; Tr += [[k, k + 1, k + 2], [k, k + 2, k + 3], [k + 1, k + 4, k + 2], [k + 2, k + 4, k + 3]]
    L[8] = S.mesh('one flower', np.array(V), np.array(Tr), list(o.data.materials), col=np.array(Cc), colname='shade', link=False)
    m = 230; a = R.random(m) * 6.283; q = np.sqrt(R.random(m)) * r; e = 1 + .25 * np.sin(3 * a + 1); xz = np.stack([c[0] + np.cos(a) * q * e, c[1] + np.sin(a) * q * e * .8], 1); idx = np.where(R.random(m) < .62, R.integers(0, 4, m), 4 + R.integers(0, 3, m)); sc = np.where(idx < 4, R.uniform(.28, .52, m), R.uniform(.45, .8, m)) * (1.1 - .55 * q / r); xz = np.concatenate([xz, [[c[0] + .10, c[1] + .16]]]); idx = np.r_[idx, 8]; sc = np.r_[sc, 1.25]; yw = np.r_[R.random(m) * 6.28, .4]
    S.plant('plot', L, np.stack([xz[:, 0], np.array([y(i, j) for i, j in xz]), xz[:, 1]], 1), yw, sc, idx, np.r_[(.8 + .4 * R.random((m, 1))) * np.ones(3), [[1.15, 1.1, 1.1]]])
    w = np.linspace(0, 2 * np.pi, 41)[:-1]; V = [[c[0], y(*c) + .03, c[1]]]; [V.append([c[0] + math.cos(b) * r * k * (1 + .25 * math.sin(3 * b + 1) + .10 * R.normal()), 0, c[1] + math.sin(b) * r * k * .8 * (1 + .25 * math.sin(3 * b + 1) + .08 * R.normal())]) for k in (.6, 1.12) for b in w]; V = np.array(V); V[1:, 1] = [y(i, j) + (.026 if k < 40 else .004) for k, (i, _, j) in enumerate(V[1:])]; i = np.arange(40); j = (i + 1) % 40; S.mesh('green ground', V, np.concatenate([np.stack([0 * i, 1 + j, 1 + i], 1), np.stack([1 + i, 1 + j, 41 + i], 1), np.stack([1 + j, 41 + j, 41 + i], 1)]), [S.mat('plot ground', grass_bsdf)])
def g8(S):
    """118.30 silence. the wave hangs still over him; his face; he looks down; one clover flower between his boots; he lifts the brass pin; the light narrows. ends where h1 begins"""
    T = S.T; DOWN, SEE = .62, 1.12; CUT = math.ceil((120.007 - S.start) * FPS - .01) / FPS; e_ = .25 / FPS; two = lambda t: t >= CUT - e_; UP = CUT + .10
    S.sky('blank', sun=(-.80, .30, -.40), suni=10.5, glowk=1.6, sky=.84, haze0=70, hazed=420, hazeh=40)
    dark = lambda t: float(ss(T - .85, T - .12, t)); skyfade(S, 'blank', lambda t: 1., top=(.050, .050, .095), mid=(.15, .12, .17), hor=(.62, .37, .24), haze=(.16, .13, .17), hazes=(.80, .46, .27), sky=.7, glowk=1.2, haze0=60, hazed=340, hazeh=60); sunk(S, lambda t: mix(.24, .16, ss(0, 1.5, t)) * (1 - .8 * dark(t)))
    W = blank(S, flat=[(0, 0), (0, -70)], width=24, near=[(0, -60, 60), (4, 34, 14)], cards=190, hills=60, ring=(95, 640), seed=11); y0 = W.y(0, 0)
    slow = lambda t: .30 * (t - T); n = len(S.root.objects)
    with slowmo(S, slow):
        ink.wave(S, (0, -70), (0, 1), 360, 32, lambda t: 1.6 * min(t, 0), 1.05, bend=66, cell=1.7, claws=1.25, drip=46, fall=0); ink.floaters(S, ((-14, 3.5, -26), (12, 13, -5)), 34, .28, vel=(0, -.25, .1))
    o = list(S.root.objects)[n:]
    for q in o: q.visible_shadow = False
    a = S.area((42, 26, -4), (0, 16, -45), 26, (.34, .44, 1.), 15000), S.area((-34, 10, 6), (0, 16, -45), 20, (.62, .30, 1.), 7000); only(S, a, o, 'ink only')
    for l, e in zip(a, (12000, 5500)):
        for fr in range(-1, S.sc.frame_end + 2): l.data.energy = e * (1 - .85 * dark(fr / FPS)); l.data.keyframe_insert('energy', frame=fr)
        linear(l.data)
    # ---- Pip
    br = lambda t: math.sin(2 * math.pi * (t + .15) / 1.15) * mix(1., .5, ss(1.2, 2., t)); dn = lambda t: ss(DOWN - .08, DOWN + .40, t) if not two(t) else .35 * ss(CUT + .5, CUT, t); lift = lambda t: ss(UP - .4, T - .16, t) if two(t) else 0.; tr = lambda t: .015 * math.sin(41 * t) * ss(1.6, .2, t)
    path = lambda t: TRS((0, y0 + .07 * lift(t), -.60))
    P = Act(S, 'pip', [(-9., 'idle', .3, .7), (CUT - e_, 'airatk', .135, 0.)], path, blendt=.001, sss=.05, hide=('sword',), faces=[(-9, 'worried'), (CUT - e_, 'determined')],
        pose=[('body/head', lambda t: TRS(pitch=.70 * dn(t) - .10 * (1 - ss(DOWN - .1, DOWN + .2, t)) * (not two(t)) + .025 * br(t) - .12 * lift(t), yaw=.16 * (1 - ss(.5, 1.1, t)) * math.sin(1.9 * t + .4), roll=.04 * math.sin(1.4 * t) + tr(t))),
              ('body/armR', lambda t: TRS(pitch=-1.10 * lift(t))), ('body/armL', lambda t: TRS(pitch=-1.10 * lift(t))), ('body', lambda t: TRS((0, .012 * br(t), 0), pitch=.10 * dn(t) - .03 * br(t) - .06 * lift(t)))])
    ears(P, lambda t: (mix(.62, .15, ss(CUT, UP + .4, t)) + .05 * math.sin(17 * t) * ss(1.8, 0, t), .10 * math.sin(2.3 * t)))
    plot(S, W.y)
    hand = lambda t: ((P.M('body/armL/elbowL', t) @ np.array([0, -.30, .03, 1.]))[:3] + (P.M('body/armR/elbowR', t) @ np.array([0, -.30, .03, 1.]))[:3]) / 2; print('hands', hand(CUT), hand(T), 'y0', y0)
    brass = lambda t: TRS(hand(t) + [0, -.88, .02], yaw=.5, pitch=.05 - .06 * lift(t)) if two(t) else TRS((0, y0 - 30, 0))
    A = pin(S, brass, wind=.5); gp = lambda t: (brass(t) @ np.array([0, .95, .12, 1.]))[:3]; G = S.glint(gp(T), .20, (1, .80, .45), 9, lambda t: ss(T - .95, T - .62, t) * ss(T - .10, T - .42, t)); track(S, G, gp)
    # ---- light: what is left of the day narrows to him, then goes
    S.lamp((6., y0 + 4.6, 7.5), (.66, .76, 1.), 1700, 1.2, lambda t: mix(1., .75, ss(0, 2, t)) * (1 - .90 * dark(t)))
    s_ = bpy.data.lights.new('spot', 'SPOT'); s_.color = (1., .80, .56); s_.spot_blend = .75; s_.shadow_soft_size = .5; q = bpy.data.objects.new('spot', s_); S.root.objects.link(q); q.location = bv((-3.4, y0 + 9., 3.4)); q.rotation_mode = 'QUATERNION'; q.rotation_quaternion = Vector(bv(np.array([0, y0 + .8, -.3]) - [-3.4, y0 + 9., 3.4])).to_track_quat('-Z', 'Y')
    for fr in range(-1, S.sc.frame_end + 2): t = fr / FPS; s_.spot_size = math.radians(mix(64, 20, ss(.6, T - .2, t))); s_.energy = 2600 * mix(.8, 1.5, ss(.8, 2.4, t)) * (1 - .90 * dark(t)); s_.keyframe_insert('energy', frame=fr); s_.keyframe_insert('spot_size', frame=fr)
    linear(s_)
    drift(S, 'dust', 60, ((-3, y0, -3), (3, y0 + 4, 3)), vel=(.02, -.05, .02), size=.022, cols=((1., .8, .5), (.8, .8, 1.)), shape='mote', glow=1.2, swirl=.25)
    def cam(t):
        if two(t): e = curve([(CUT, (1.15, .50, 3.5)), (T, (1.80, .74, 5.2)), (T + .3, (1.9, .78, 5.4))], t); a = curve([(CUT, (-.12, 1.50, -.5)), (T, (-.25, 1.92, -.5)), (T + .3, (-.25, 1.95, -.5))], t); fv, fo, fs, ro = mix(66, 63, ss(CUT, T, t)), np.array([0, y0 + 1.8, .05]), 1.8, -3 * ss(CUT, T, t)
        else: k = ss(DOWN, SEE + .14, t); e = curve([(0, (1.02, 1.60, 3.35)), (DOWN, (.98, 1.52, 3.05)), (SEE + .16, (.66, .50, 1.86)), (CUT + .1, (.55, .42, 1.62))], t); a = curve([(0, (-.10, 2.02, -.4)), (DOWN, (-.06, 1.96, -.4)), (SEE + .16, (.05, .41, -.25)), (CUT + .1, (.06, .42, -.25))], t); fv, fo, fs, ro = mix(35, 50, k), mix(np.array([0, y0 + 1.95, .05]), np.array([.10, y0 + .42, -.02]), k), mix(1.0, .9, k), 2 - 2 * k
        return dict(eye=np.array(e) + [0, y0, 0] + wob(t * 1.3, .010), at=np.array(a) + [0, y0, 0], fov=fv, focus=fo, fstop=fs, roll=ro)
    S.cam(cam); from home import hardcut; S.later(lambda: hardcut(S, [CUT]))
# ----------------------------------------------------------------------------------------------- h3: five pictures, each its own place
def several(S, parts):
    """several places in one shot: each is built only when a picture of it is drawn (the scene before it is thrown away). parts: (first picture, function(stage), sky)"""
    now = dict(k=None); keep = {}; S.temp = []; n = S.sc.frame_end; name, start = S.name, S.start
    def setup(w=None, spp=24, thr=.03): keep.update(a=(w, spp, thr), th=(S.sc.render.threads_mode, S.sc.render.threads)); S0_setup(w, spp, thr)
    S0_setup = S.setup; S.setup = setup
    def draw(t, out):
        fr = t * FPS + 1e-3; k = max(i for i, p in enumerate(parts) if p[0] <= fr)
        if k != now['k']:
            a, f, sky = parts[k]; b = parts[k + 1][0] if k + 1 < len(parts) else n; old = os.environ.get('NOSEAT'); os.environ['NOSEAT'] = '1'; Q = Stage(name, (b - a + 1) / FPS, sky=sky); (os.environ.pop('NOSEAT') if old is None else None); Q.start = start + a / FPS; f(Q); [h() for h in Q.hooks]; Q.setup(*keep['a']); Q.sc.render.threads_mode = keep['th'][0]
            if keep['th'][0] == 'FIXED': Q.sc.render.threads = keep['th'][1]
            Q.sc.render.motion_blur_position = 'START'; now.update(k=k, Q=Q); S.temp += getattr(Q, 'temp', []); print(f'part {k} built in {time.time() - Q.t0:.0f} s', flush=True)
        return now['Q'].draw(t - parts[k][0] / FPS, out)
    S.draw = draw; S.cam(lambda t: dict(eye=(0, 1, 5), at=(0, 0, 0), fov=50))
def up_(f): return lambda t: TRS(pitch=-f(t))
def h3_mill(S):
    """Aunt Vellum and Bramble on the hill, the mill turning over them"""
    from home import rise, far, az, sunlamp, sundisc
    S.sky('dawn', sun=(-.70, .34, .62), suni=10., hazed=900, haze0=60, glowk=1.2, mid=(.16, .40, .82), top=(.03, .15, .56), sky=1.1); L = rise(S, speed=1.5, grass=.7, forest=.8); far(S, .6); S.clouds(az=(-80, 60), n=22, y=(200, 480), seed=6); y = lambda x, z: L.y(x, z, 32.) or 24.
    v, b = np.array([94.6, 0, 106.6]), np.array([97.9, 0, 107.2]); v[1], b[1] = y(v[0], v[2]), y(b[0], b[2]); print('ground', v, b); hop = lambda t, p, h: h * abs(math.sin(math.pi * (t * 1.75 + p)))
    fl = lambda t: .95 + .45 * math.sin(15 * t)
    Act(S, 'vellum', [(-9, 'idle', 0, 1.)], lambda t: TRS(v + [0, hop(t, .1, .35), 0], yaw=.35), pose=[('body/head', up_(lambda t: .22 + .05 * math.sin(6 * t))), ('body/wingL', lambda t: TRS(roll=fl(t))), ('body/wingR', lambda t: TRS(roll=-fl(t)))])
    Act(S, 'bramble', [(-.5, 'wave', .5, 1.5)], loop=('wave',), path=lambda t: TRS(b + [0, hop(t, .55, .28), 0], yaw=.10), pose=[('body/head', up_(lambda t: .16)), ('body/armL', lambda t: TRS(pitch=-1.9 + .3 * math.sin(11 * t)))])
    L.lawn((96.5, 0, 113), 4.5, 9000); drift(S, 'petals', 260, ((86, 24, 100), (104, 36, 118)), vel=(3., 1.6, 1.5), size=.10, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal'); drift(S, 'gold', 160, ((86, 24, 100), (104, 38, 118)), vel=(1., 3.4, .4), size=.07, cols=((1., .62, .20), (1., .78, .38)), shape='mote', glow=7.); birds(S, center=(80, 60, 80), r=26, n=12)
    S.area((99, 27, 118), (96, 26, 108), 3., (1., .84, .66), 300)
    S.cam(lambda t: dict(eye=mix((99.2, 24.7, 113.8), (98.4, 25.0, 112.9), t / .83), at=mix((94.6, 28.0, 104), (94.9, 27.7, 104), t / .83), fov=68, fstop=6., focus=v + [0, 2, 0], roll=-3 + 3 * t))
def h3_cove(S):
    """Odo with his flag on Shellback's back, the arch and its falls behind them"""
    from water import cove, sea, cut_water, sheet, flock, ballistic
    L = cove(S, sun=(-.80, .50, .46), sunc=(1., .76, .45), suni=7., hazed=300, drop=['npc']); S.clouds(az=(-80, 70), n=26); K = 1.62; A = np.array([60.5, 0, 101.]); D = np.array([.12, 0, 1.]); pos = lambda t: A + D * 3.2 * t; H = .83 * .5
    def h(x, z, t): p = pos(t); r = np.hypot(x - p[0], (z - p[2]) * .8); return .07 * np.sin(.9 * x + 1.7 * t) * np.cos(.7 * z - 1.3 * t) + .04 * np.sin(2.1 * x - .8 * z + 2.6 * t) + .22 * np.exp(-((r - 2.5 - .8 * t) / .5) ** 2) + .10 * np.exp(-((r - 4.2 - 1.2 * t) / .5) ** 2)
    m = sea(S, L, bump=.13, glowk=.20, mid=(.02, .46, .50), deep=(.006, .24, .34)); dep = cut_water(S, L, lambda c: (c[:, 1] < .06) & (c[:, 2] > 88.) & (c[:, 0] > 43)); sheet(S, 'lagoon', np.arange(43, 90.5, .32), np.arange(88, 124.5, .32), h, m, depth=dep)
    up = lambda t: .42 * float(spring(t + .08, 7., .45)) - .42; ride = lambda t: TRS(pos(t) + [0, -.55 * K + .10 + up(t), 0], .45, -.10 + .10 * math.sin(5 * t), .05 * math.sin(4 * t), K)
    Act(S, 'shellback', [(-9, 'idle', 0, 2.)], ride, rough=.55, pose=[('body/head', up_(lambda t: .25 * ss(0, .4, t)))]); deck = lambda t: ride(t) @ TRS((.26, 1.315, .22), 0, 0, 0, 1 / K)
    O = Act(S, 'odo', [(-.5, 'flag', .55, 1.6)], loop=('flag',), path=lambda t: deck(t) @ TRS((0, .30 * abs(math.sin(math.pi * 1.9 * t)), 0), -.25), pose=[('body/head', up_(lambda t: .16)), ('body/armL', lambda t: TRS(pitch=-2.2 + .4 * math.sin(12 * t)))])
    R = np.random.default_rng(3); n = 2600; a = R.uniform(0, 6.283, n); src = pos(.1) + np.stack([np.cos(a) * 1.9, 0 * a + .05, np.sin(a) * 2.2], 1); ballistic(S, 'spray', src, np.stack([np.cos(a) * R.uniform(.5, 2.6, n), R.gamma(3., 1.1, n), np.sin(a) * R.uniform(.5, 2.6, n)], 1), R.uniform(-.15, .25, n), size=.04, col=((.96, 1., 1.), (.75, .95, .95)), floor=-.05, life=1.3)
    flock(S, 'gulls', np.stack([R.uniform(50, 74, 14), R.uniform(5, 14, 14), R.uniform(74, 96, 14)], 1), np.stack([R.uniform(-3, 5, 14), R.uniform(1, 4, 14), R.uniform(2, 6, 14)], 1), t0=-2., size=.6, flap=9.)
    S.cam(lambda t: dict(eye=pos(t) + mix((2.7, .60, 7.6), (2.0, .8, 6.6), t / .63), at=pos(t) + mix((-1.1, 2.95, 0), (-1.0, 2.75, 0), t / .63), fov=64, fstop=5.6, focus=pos(t) + [0, 2.4, 1], roll=4 - 4 * t))
def h3_mere(S):
    """Fennimore on his jetty, the belfry whole behind him, its bell ringing (the hit at 130.13)"""
    from water import mere, cut_water, sheet, mirror, puffs, flock, MY
    HB = 130.13 - S.start; L = mere(S, 'mirrormere_whole', sun=(-.62, .30, .74), suni=8., size=1.2, hazed=700, haze0=60, hazeh=26, haze=(.34, .46, .62), hazes=(1.35, .86, .52), sunc=(1., .70, .42), glowk=1.6, glow=(1., .6, .30), top=(.06, .18, .44), mid=(.20, .38, .62), hor=(.95, .70, .48), sky=.85); bell = [o for n, o in L.objs.items() if n[:3] == '030'][0]; pv = np.array([70.96, 26.2, 133.]); S.move(bell, lambda t: TRS(pv) @ TRS(roll=.6 * math.sin(5.6 * (t - HB) + 1.57)) @ TRS(-pv), scale=False)
    cut_water(S, L, lambda c: (c[:, 1] < 2.05)); X = np.arange(18, 236, 5.); sheet(S, 'mere', X, np.arange(14, 226, 5.), lambda x, z, t: 0 * x, mirror(S, bump=.03, refl=.24), y=MY); S.clouds(az=(200, 330), n=18, y=(180, 420), seed=4)
    f = np.array([157.4, 0, 101.2]); f[1] = 3.42; print('jetty', f); Act(S, 'fennimore', [(-.5, 'talk', .3, 1.6)], loop=('talk',), path=lambda t: TRS(f + [0, .30 * abs(math.sin(math.pi * (1.9 * t + .2))), 0], yaw=1.75), pose=[('body/head', up_(lambda t: .20)), ('body/armL', lambda t: TRS(pitch=-2.1 + .3 * math.sin(13 * t))), ('body/armR', lambda t: TRS(pitch=-1.7 - .3 * math.sin(13 * t)))])
    S.glint((70.96, 37.2, 133), 5., k=10., f=lambda t: ss(HB - .06, HB, t) * math.exp(-max(0, t - HB) / .25)); flock(S, 'pigeons', np.stack([np.random.default_rng(i).normal((71, 27, 133), (3, 2, 3)) for i in range(22)]), np.stack([np.random.default_rng(90 + i).normal((9, 3, -3), (6, 2.5, 5)) for i in range(22)]), t0=HB - .25, size=.8, col=(.95, .93, .90)); drift(S, 'motes', 26, ((148, 3, 92), (168, 9, 108)), size=.05, cols=((1., .8, .45),), shape='mote', glow=4.)
    S.area((165, 7, 97), f + [0, 2, 0], 3., (1., .80, .56), 700)
    S.cam(lambda t: dict(eye=mix((163.6, 4.5, 97.0), (162.9, 4.7, 97.3), t / .54), at=mix((120, 13.0, 116.5), (120, 13.4, 116.5), t / .54), fov=60, fstop=7., focus=f + [0, 2, 0], roll=-3 + 5 * t))
def h3_wood(S):
    """Old Rootback lifts his head in the amber wood and the leaves fly up"""
    import amber as A_
    S.sky('amber', sun=(.95, .32, .14), **A_.AIR); eye = (178.5, 27.4, 113.5); L = A_.wood(S, (195, 34, 104), near=55, n=110000, trees=[(236, 84, 1., 1.05), (232, 134, 2.2, 1.), (206, 58, 4., 1.1), (178, 62, 2., .9)], clear=[(192, 100, 26), (180, 114, 14), (216, 92, 14), (200, 120, 10)], light=(200, 102), view=[(eye, (198, 28, 102), 70)])
    yaw = -math.pi / 2 + .20; C = np.array([199., A_.HY, 101.]); gy = lambda x, z: L.y(x, z, 34) or A_.HY; F = {k: np.array([p[0], gy(p[0], p[2]) - .3, p[2]]) for k, p in A_.feet_at(C[0], C[2], yaw).items()}; C[1] = np.mean([p[1] for p in F.values()]); r = lambda t: float(ss(-.12, .40, t))
    A_.Giant(S, lambda t: (C[0], C[1] - .5 + .75 * r(t), C[2], yaw, -.13 * r(t), .02 * math.sin(5 * t)), {k: (lambda t, p=p: p) for k, p in F.items()}, lambda t: dict(out=.10 + .35 * r(t), pitch=.46 - .50 * r(t), yaw=.10 - .10 * r(t), lid=.75 * (1 - r(t)) + .05), sway=lambda t: (.05 * math.sin(6 * t), .05 * math.sin(5 * t + 1)), moss=22000, leaves=26000)
    A_.litter(S, L, (188, 22, 108), 16, 9000); A_.rays(S, (206, 40, 92), (24, 8, 16), n=9); A_.fall(S, 'leaves', 620, ((172, 21, 88), (212, 44, 122)), lambda t: 1. + t, size=.30, vel=(-1.5, 5.5, 1.2), swirl=2.); S.area((178, 32, 122), (194, 28, 103), 10, (1., .70, .46), 3600)
    S.eyef = cam = lambda t: dict(eye=mix(eye, np.array(eye) + [-.9, .25, .5], t / .54), at=mix((195., 27.6, 102.5), (195.5, 30.2, 102.5), ss(-.1, .5, t)), fov=60, fstop=9, focus=16., roll=3 - 4 * t); S.cam(cam)
def h3_atlas(S):
    """the whole world: every land he has stood on stands up out of its own sheet of the Atlas; the sheets he does not know are still drawings, and the last one, far in the north, is blank"""
    from desk import GRID, SIZE; U = 300 / .893; S.sky('dawn', sun=(-.62, .30, -.52), suni=13., sunc=(1., .66, .36), hazed=5200, haze0=900, hazeh=130, glowk=1.7, haze=(.40, .44, .60), hazes=(1.4, .80, .42), mid=(.30, .42, .66), top=(.06, .16, .46), hor=(1.15, .72, .42), sky=1.)
    MP = W0 + '/maps/'; base = -7.
    def flat(n, w, h, pic, x, z, y): m = S.paint(pic, rough=.92, spec=.1, bump=.1, sat=1., gain=1.05); q = 14; u, v = np.meshgrid(np.linspace(0, 1, q), np.linspace(0, 1, q)); R = np.random.default_rng(len(n)); c = np.minimum(np.hypot(u - 1, v - R.random()), np.hypot(u, v - R.random())); yy = y + 16 * np.clip(.16 - np.hypot(u - round(R.random()), v - round(R.random())), 0, 1) ** 1.4 * 6; P = np.stack([x + (u - .5) * w, yy, z + (v - .5) * h], -1).reshape(-1, 3); i = np.arange(q * q).reshape(q, q); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[:-1, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3)]); return S.mesh('sheet ' + n, P, T, [m], uv=np.stack([u.ravel(), 1 - v.ravel()], 1))
    for n, (i, j) in GRID.items():
        x, z = i * .845 * U, (j - 3) * .80 * U; q = SIZE.get(n, 3392 / 4096); w, h = (.893 * U * q, .893 * U) if q < .74 / .893 else (.74 * U, .74 * U / q)
        if n not in SIZE: flat(n, w, h, MP + ('blank.jpg' if n == 'blank' else n + '_full_2k.jpg'), x, z, base); continue
        flat(n, w * 1.045, h * 1.045, MP + 'blank_2k.jpg', x, z, base); old = set(S.root.objects); L = S.level(n if n != 'mirrormere' else 'mirrormere_whole', drop=['pip', 'npc', 'foe', 'chest'], forest=0, grass=0, keep=lambda m: m['name'] != 'hills'); k = w / L.D.W; M = Matrix((B @ TRS((x - w / 2, base * .4, z - h / 2), s=(k, 1.45 * k, k)) @ Bi).tolist())
        for o in set(S.root.objects) - old:
            if n == 'lantern-deep' and o.type == 'MESH' and len(o.data.vertices) and points(o)[:, 2].max() > 17:        # the cave without its roof
                import bmesh; g = bmesh.new(); g.from_mesh(o.data); bmesh.ops.delete(g, geom=[v for v in g.verts if v.co.z > 17], context='VERTS'); g.to_mesh(o.data); g.free()
            o.matrix_basis = M @ o.matrix_basis
        if n == 'lantern-deep': S.lamp((x, 90, z), (.25, .75, 1.), 900000, 12.); S.lamp((x + 40, 50, z + 60), (.35, .9, .9), 260000, 8.)
    def wood_(N): P = N('ShaderNodeNewGeometry').outputs['Position']; g = N.noise(N.vmath('MULTIPLY', P, (.004, .05, .05)), 1., 5., .6); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=N.mix(g, (.022, .009, .004), (.085, .034, .013)), Roughness=.8, Specular_IOR_Level=.04)
    r = 6000; S.mesh('desk', np.array([[-r, base - 2, -r], [r, base - 2, -r], [r, base - 2, r], [-r, base - 2, r]], 'f8'), np.array([[0, 2, 1], [0, 3, 2]]), [S.mat('desk wood', wood_)])
    [S.clouds(az=a_, n=13, r=(360, 1000), y=(120, 190), size=(12, 28), seed=sd, drift=(16, 0, 4)) for a_, sd in (((-60, -17), 5), ((19, 62), 6))]; birds(S, center=(60, 150, 150), r=40, n=11, size=3.); drift(S, 'gold', 220, ((-430, 0, -420), (430, 190, 260)), vel=(6, 34, 0), size=2.6, cols=((1., .62, .20), (1., .78, .38)), shape='mote', glow=7., swirl=14.)
    S.cam(lambda t: dict(eye=mix((200, 400, 480), (90, 640, 620), t / .85), at=mix((20, 0, -90), (10, 0, -262), t / .85), fov=mix(62, 64, t / .85), fstop=22, focus=500., roll=4 - 4 * t), clip=(1., 9000))
def h3(S):
    f = [round(math.ceil((x - S.start) * FPS - .01)) for x in (129.29, 129.915, 130.4435, 130.98)]; print('cuts', f, S.sc.frame_end); several(S, [(0, h3_mill, 'dawn'), (f[0], h3_cove, 'cove'), (f[1], h3_mere, 'mist'), (f[2], h3_wood, 'amber'), (f[3], h3_atlas, 'dawn')])
SHOT = {'g2': (g2, 'blank'), 'g4': (g4, 'blank'), 'g6': (g6, 'blank'), 'g8': (g8, 'blank'), 'h3': (h3, 'day')}
if __name__ == '__main__': run(SHOT)
