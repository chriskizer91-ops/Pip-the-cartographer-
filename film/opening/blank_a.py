"""The map itself (one half of it): g1 the black tide rises, g3 the race along its face, g5 his face and the wave, g7 the torn edge of the world."""
from filmkit import *
from actors import Actor, blinks
from sets import *
from paperworld import *
from rise import Posed, about, rx, glow, _teal
import sets, ink, paperworld
from blank_b import running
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
    V = wave(S, (0, 0), (0, 1), 1500, H, lambda t: -D(t), lambda t: .15 + .85 * ss(.8, 3.2, t), bend=130, cell=4.2, claws=1.5, uneven=1.25, drip=70, fall=0, apron=.8, mat=wet_ink(S, thin=.30, skin=True, run=.05)); coat(V)
    ed = lambda t: -D(t) + 1.55 * H(t) + curve([(0, 6.), (2., 22.), (3.6, 58.)], t); ink.flood(S, ink.line((0, 0), (0, 1), ed, 16., 17.), (-130, 130, -300, -40), 3., thick=.7, height=ground(W, -140, 140, -310, -30, 6.), ripple=.4, mat=wet_ink(S, thin=.30), rim=1.6)          # a black sheet slides over the paper in front of it
    only(S, (cold(S, (0, 40, -240), (-260, 150, 60), 130, 900000), cold(S, (0, 30, -240), (260, 60, -20), 80, 260000, (.52, .46, 1.))), 'wave', 'flood')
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
    La = S.area((-6.5, 5.2, 6.5), (0, y0 + 1.2, .4), 2.4, (1., .72, .42), 460), S.area((5, 3.6, 4.5), (0, y0 + 1.4, .4), 2.4, (.55, .62, 1.), 130)
    for l, e in zip(La, (460, 130)):          # they go out as the shadow of the tide runs over him (97.2)
        for fr in range(-1, S.sc.frame_end + 2): l.data.energy = e * (1 - .93 * float(ss(2.35, 2.75, fr / FPS))); l.data.keyframe_insert('energy', frame=fr)
        linear(l.data)
    for x_ in (-2.6, 2.8): rm = S.lamp((x_, y0 + 4.6, -2.6), (.62, .72, 1.), 420, .4, lambda t: ss(2.3, 2.8, t)); rm.visible_camera = False; only(S, [rm], 'pip')          # what is left: a thin cold rim on his ears and shoulders
    def cam(t): return dict(eye=curve([(0, (1.5, .75, 8.2)), (1.7, (1.9, 1.7, 17.)), (3.6, (2.4, 2.9, 31.))], t) + np.array([0, y0, 0]) + wob(t, .05) + .07 * math.exp(-max(t - .09, 0) / .13) * (t > .08) * np.array([0, math.sin(75 * t), 0]), at=curve([(0, (.5, 2.0, 0)), (1.7, (.5, 3.2, -10.)), (3.6, (.6, 6.6, -20.))], t) + np.array([0, y0, 0]), fov=curve([(0, 64.), (1.7, 56.), (3.6, 49.)], t), focus=(0, y0 + 1.4, 0), fstop=curve([(0, .9), (3.6, .55)], t), roll=curve([(0, 2.), (3.6, -.6)], t))
    S.cam(cam)
# --------------------------------------------------------------------------------------------- g3
def tumble(S, W, places, d, when, kinds, seed=1, dur=.75):
    """drawn trees that the wave knocks over. when(x, z) = second it is hit, d = which way it falls"""
    for i, (x, z, yaw, size, k) in enumerate(places):
        y = (W.y(x, z) or 0) - .1; o = cards(S, [(x, y, z, yaw, size, k)], kinds=(k,), seed=seed + i); c = np.array([x, y, z]); h = when(x, z); ax = np.array([d[1], 0, -d[0]])
        def f(t, c=c, h=h, ax=ax): a = 1.75 * float(np.clip((t - h) / dur, 0, 1)) ** 1.8; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return about(c, np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K)
        S.move(o, f, scale=False)
def sprint(k, t0=-1., lean=.34, legs=1.35, arms=1.5, up=1.):
    """a hard run on top of the run clip: body leaned forward, bigger steps, arms that pump against them. gives pose(n, t) -> matrix; k = speed of the clip"""
    from blank_b import feet, RUN; f = feet(); w = lambda q, t: float(np.interp((t - t0) * k % RUN + .267, np.arange(37) / 30, np.r_[f[q], f[q][0]]) - .06); L = lean if callable(lean) else (lambda t: lean)
    def pose(n, t):
        if n.startswith('leg'): q = n[3]; return about((-.19 if q == 'L' else .19, .59, 0), rx(-legs * w(q, t)))
        G = about((0, .55, 0), TRS(pitch=L(t), yaw=.35 * w('L', t) - .35 * w('R', t))[:3, :3])
        for q, o, x in (('armL', 'R', -.30), ('armR', 'L', .30)):
            if n.startswith('body/' + q): G = G @ about((x, 1.22, .05), rx(-arms * w(o, t) - .25))
        return G
    return pose
def g3(S):
    """long run past the lens, to the LEFT like his neighbours: a strip of sky between him and the wave at first; it gains on him, its crest comes over him, its shadow takes him, drawn trees snap at his heels on the beats"""
    from blank_b import RUN
    S.sky('blank', sun=(-.40, .27, .88), suni=12., glowk=1.7, sky=.66, haze0=60, hazed=700, hazeh=55, **SKY); dk = lambda t: .30 + .26 * ss(.2, 3.2, t)
    skyfade(S, 'blank', dk, top=(.05, .055, .10), mid=(.17, .16, .21), hor=(.78, .54, .38), haze=(.20, .19, .23), hazes=(1.1, .70, .42), sky=.7, glowk=1.4, haze0=60, hazed=700, hazeh=55); sunk(S, lambda t: 1 - .30 * ss(2.4, 3.35, t))
    S.sc.render.motion_blur_shutter = .28; V = 10.4; zp = lambda t: -18. + V * t; d = np.array([.62, .785]); d /= np.linalg.norm(d); k = V / 8.2
    W = blank(S, flat=[(4, -70), (4, 70)], width=17, size=760, cell=5.5, hills=16, cards=40, ring=(130, 330), seed=12, fine=0., near=[(-40, 20, 60)])
    y0 = W.y(0, 0); H = lambda t: curve([(-.2, 17.), (1.6, 18.5), (3.6, 20.)], t); gap = lambda t: curve([(-.2, 26.), (1.2, 20.5), (2.4, 17.), (3.6, 14.2)], t); place = lambda t: d[1] * zp(t) - gap(t) - .95 * H(t)
    K = coat(wave(S, (0, 0), d, 420, H, place, lambda t: .95 + .30 * ss(0, 2.6, t), bend=60, cell=1.0, claws=1.7, uneven=1.35, lean=lambda t: .08 + .26 * ss(.6, 3.2, t), drip=80, fall=60, apron=.55, seed=2., mat=wet_ink(S, thin=.45, skin=True)))
    # a black sheet runs over the paper ahead of it, thin fingers first
    ed = lambda t: d[1] * zp(t) - curve([(-.2, 15.), (.9, 11.5), (2.2, 9.), (3.6, 7.2)], t); gh = ground(W, -70, 30, -90, 60); fl = ink.flood(S, ink.line((0, 0), d, ed, 5.5, 5.), (-62, 13, -62, 42), .8, thick=.26, height=gh, ripple=.5, mat=wet_ink(S, thin=.45), rim=.55)
    sp = sprint(k, lean=lambda t: .36 - .10 * bell(1.45, .5, t)); hd = lambda t: bell(1.45, .50, t)
    P = Fox(S, 'pip', running(-1., S.T + .2, k), lambda t: TRS((0, W.y(0, zp(t)) or y0, zp(t)), yaw=.12), faces=[(-9, 'determined'), (1.08, 'worried'), (1.95, 'determined')], hide=('sword',), blendt=.02,
        pose=lambda n, t: sp(n, t) @ (about((0, 1.3, .1), TRS(pitch=-.30, yaw=.42 + .85 * hd(t))[:3, :3]) if n == 'body/head' else np.eye(4)), warp=windy(lambda t: 1.0 + .12 * math.sin(9 * t)))
    trail(S, lambda t: (0, zp(t)), -3.2, S.T + .1, W.y, every=1.2 / k / 4, r=1.35, dens=22)
    # drawn trees: the wave snaps them, three of them right behind his heels on the beats
    ts = np.linspace(-.6, S.T + 1, 90); eg = np.array([ed(t) - 1.5 for t in ts]); when = lambda x, z: float(np.interp(x * d[0] + z * d[1], eg, ts, left=-9, right=99)); R = np.random.default_rng(3); pl = []
    for i in range(22): x, z = -R.uniform(9, 34), -34 + 4.6 * i + R.uniform(-2, 2); kd = ('pine', 'round', 'grove')[R.integers(3)]; pl.append((x, z, 1.57 + R.normal(0, .3), {'pine': 5.5, 'round': 4.2, 'grove': 6.}[kd] * R.uniform(.75, 1.2), kd))
    tumble(S, W, pl, d, when, None)
    for h, x, back, sz, kd in ((.845, -3.0, 2.2, 5.6, 'pine'), (1.69, -2.4, 2.3, 4.6, 'round'), (2.535, -2.7, 2.0, 6.2, 'pine')): tumble(S, W, [(x, zp(h) - back, 1.45, sz, kd)], (.25, 1.), lambda x_, z_, h=h: h - .16, None, dur=.34, seed=int(h * 10))
    cx = lambda t: curve([(0, 15.), (1.7, 11.4), (3.6, 8.2)], t)
    # crumpled bits of the sheet rushing past, close to the lens
    crumple(S, [(cx((z + 18) / V) - 2.3 - R.uniform(0, 1.6), y0 - .05, z + R.uniform(-1, 1), R.uniform(.35, .9), R.uniform(.18, .5)) for z in np.arange(-34, 36, 3.1)])
    # black rain: thrown from the crest so that it comes down round him and past the lens
    n = 170; t0 = R.uniform(-1.6, 3., n); T_ = R.uniform(1.0, 1.7, n); u = R.uniform(-60, 40, n); p0 = np.array([K.crest(float(a), float(max(b, 0))) + np.array([d[0], 0, d[1]]) * min(b, 0) * 9 for a, b in zip(u, t0)]); te = t0 + T_; tx = np.where(R.random(n) < .18, np.array([cx(a) for a in te]) - R.uniform(1.5, 5, n), R.uniform(-16, 9, n)); tg = np.stack([tx, np.full(n, y0), np.array([zp(a) for a in te]) + R.uniform(-17, 4, n)], 1); q = (abs(tg[:, 0]) > 1.5) | (tg[:, 2] < np.array([zp(a) for a in te]) - 3); p0, tg, T_, t0 = p0[q], tg[q], T_[q], t0[q]; v0 = (tg - p0) / T_[:, None] + np.array([0, 4.9, 0]) * T_[:, None]; dm = wet_ink(S, thin=.45); drops(S, p0, v0, t0, .24 * np.exp(np.minimum(R.normal(-.55, .55, len(p0)), .5)), floor=y0, stretch=.05, mat=dm)
    for i, (h, x, dz, r) in enumerate(((.845, -4.2, -5.0, .8), (1.69, 3.4, -4.4, .7), (2.535, -3.6, -3.4, .9))):      # the big ones land on the beat
        c = np.array([x, y0, zp(h) + dz]); b = K.crest(-8. - 6 * i, max(h - 1.2, 0)); q = 1.2; drops(S, b[None], ((c - b) / q + np.array([0, 4.9 * q, 0]))[None], h - q, np.array([r]), floor=y0, name='big%d' % i, fine=1, stretch=.05, mat=dm); drops(S, *spray(c, 80, up=8.5, out=5.5, size=.24, t0=h, seed=20 + i, dirn=(0, 0, 3.)), floor=y0, name='splash%d' % i, mat=dm)
    wd = run_of(lambda t: 15.); blown(S, 'scraps', 60, ((-12, .1, -16), (12, 5, 16)), lambda t: (.25 * wd(t), .05 * wd(t), wd(t)), .19, 4, spin=5., follow=lambda t: np.array([0, 0, zp(t)]))
    ink_ = [o for o in S.root.objects if o.name.startswith(('wave', 'flood', 'big', 'splash', 'drops'))]
    a_ = cold(S, (-30, 14, 0), (30, 46, 40), 34, 130000), cold(S, (-30, 8, -10), (20, 7, -60), 16, 26000, (.5, .45, 1.)); only(S, a_, 'wave', 'flood', 'big', 'splash', 'drops')
    S.lamp(lambda t: (5.5, y0 + 2.6, zp(t) + 4.5), (1., .80, .58), 230, .8).visible_camera = False; rim = S.lamp(lambda t: (-3.2, y0 + 3.6, zp(t) - 3.0), (.55, .66, 1.), 420, .4); rim.visible_camera = False; only(S, [rim], 'pip')
    def cam(t): z = zp(t); return dict(eye=np.array([cx(t), y0 + curve([(0, 1.05), (3.6, .8)], t), z + curve([(0, 3.), (3.6, 1.6)], t)]) + wob(t * 2.2, .07), at=np.array([0, y0 + curve([(0, 3.3), (1.7, 3.0), (3.6, 2.6)], t), z + curve([(0, -4.2), (1.7, -2.6), (3.6, -1.2)], t)]), fov=curve([(0, 66.), (3.6, 76.)], t), focus=(0, y0 + 1.5, z), fstop=3.2, roll=curve([(0, -2.), (3.6, -5.)], t))
    S.cam(cam)
def bell(c, w, t): return float(ss(c - w, c - w * .45, t) * ss(c + w, c + w * .45, t))
# --------------------------------------------------------------------------------------------- g5
def crumple(S, places, seed=9):
    """crumpled bits of the sheet, without pen lines"""
    P, T, n = [], [], 0
    for i, (x, y, z, r_, h) in enumerate(places): p, t, _ = paperworld.origami(r_, h, seed * 1000 + i); P.append(p + [x, y, z]); T.append(t + n); n += len(p)
    return S.mesh('crumple', np.concatenate(P), np.concatenate(T), [paper_mat(S, (.86, .76, .58), ink=0., thin=.2)])
class Reared(ink.Wave):
    """a wave that rears up in places: rear(u, t) = how many times higher it is there"""
    def __init__(s, *a, rear=None, **k): s.rear = rear; super().__init__(*a, **k)
    def p(s, u, v, t):
        P = super().p(u, v, t); k = np.broadcast_to(s.rear(np.atleast_1d(np.asarray(u, 'f8')), t), (len(P),)); h = np.maximum(P[:, 1], 0); P[:, 1] = np.where(P[:, 1] > 0, h * k, P[:, 1]); a = .22 * h * np.maximum(k - .8, 0); P[:, 0] += s.d[0] * a; P[:, 2] += s.d[1] * a; return P
def g5(S):
    """racing backwards in front of him: boots pound and the sheet bursts under them, drawn trees whip past; the wave leans over behind him, a strip of cold sky over its crest; then his face, arms of ink reach round him from both sides and shut over the lens"""
    S.sky('blank', sun=(-.80, .36, .48), suni=8.5, glowk=1.2, sky=.86, haze0=60, hazed=700, hazeh=55, **SKY); dk = lambda t: .30 + .45 * ss(0, 3.0, t)
    skyfade(S, 'blank', dk, top=(.06, .07, .13), mid=(.20, .21, .30), hor=(.60, .50, .46), haze=(.18, .18, .24), hazes=(.8, .55, .40), sky=.7, glowk=1.2, haze0=60, hazed=700, hazeh=55); sunk(S, lambda t: 1 - .45 * ss(.8, 3.3, t))
    S.sc.render.motion_blur_shutter = .26; V = 10.4; k = V / 8.2; zp = lambda t: -18. + V * t
    W = blank(S, flat=[(0, -90), (0, 60)], width=13, size=620, cell=5.5, hills=4, cards=0, ring=(250, 320), seed=21, near=[(20, -160, 150)]); y0 = W.y(0, 0)
    d = np.array([.30, .954]); d /= np.linalg.norm(d); H = lambda t: curve([(-.2, 15.), (1.6, 18.), (3.6, 23.)], t); G = lambda t: curve([(-.2, 45.), (1.2, 49.), (2.45, 45.), (2.95, 24.), (3.6, 5.)], t); place = lambda t: d[1] * zp(t) - G(t) - .75 * H(t)
    rear = lambda u, t: .62 + (.55 + .35 * ss(0, 1.8, t)) * np.exp(-((u + 14) / 13) ** 2) + (.75 + .55 * ss(0, 2., t)) * np.exp(-((u - 20) / 15) ** 2) + .12 * np.sin(u / 5.5 + .8 * t) + .07 * np.sin(u / 2.3 + 2)
    K = coat(Reared(S, (0, 0), d, 330, H, place, lambda t: .95 + .25 * ss(0, 3, t), bend=30, cell=1.15, claws=1.8, uneven=1.2, rear=rear, lean=lambda t: .12 + .20 * ss(.8, 3.3, t), drip=80, fall=50, apron=.55, seed=5., mat=wet_ink(S, thin=.45, skin=True)))
    ed = lambda t: d[1] * zp(t) - curve([(-.2, 15.), (1.4, 11.), (2.6, 7.), (3.6, 3.)], t); ink.flood(S, ink.line((0, 0), d, ed, 5.5, 5.), (-32, 32, -62, 22), .85, thick=.26, height=ground(W, -40, 40, -70, 30), ripple=.5, mat=wet_ink(S, thin=.45), rim=.55)
    look = lambda t: bell(1.02, .52, t); sp = sprint(k, lean=lambda t: .30 - .06 * look(t), legs=1.5)
    P = Fox(S, 'pip', running(-1., S.T + .2, k), lambda t: TRS((0, W.y(0, zp(t)) or y0, zp(t)), yaw=0.), faces=[(-9, 'determined'), (.66, 'worried'), (1.50, 'determined')], hide=('sword',), blendt=.02,
        pose=lambda n, t: sp(n, t) @ about((0, .55, 0), TRS(yaw=.34 * look(t))[:3, :3]) @ (about((0, 1.3, .1), TRS(pitch=-.28 - .08 * look(t), yaw=.18 + .62 * look(t), roll=.05 * math.sin(5 * t))[:3, :3]) if n == 'body/head' else np.eye(4)) if not n.startswith('leg') else sp(n, t), warp=windy(lambda t: .92 + .12 * math.sin(9 * t)), sss=.04)
    st = 1.2 / k / 4; F = trail(S, lambda t: (0, zp(t)), -3.4, S.T + .1, W.y, every=st, r=1.35, dens=22); kick(S, F.falls, W.y)
    R = np.random.default_rng(3); ts = np.linspace(-.6, S.T + 1, 90); eg = np.array([ed(t) - 1. for t in ts]); when = lambda x, z: float(np.interp(x * d[0] + z * d[1], eg, ts, left=-9, right=99)); pl = []
    for i, z in enumerate(np.arange(-66, 24, 4.4)): sd = 1 if i % 2 else -1; x = (R.uniform(5.2, 8.5) if sd > 0 else -R.uniform(3.6, 7.)) if z > -24 else sd * R.uniform(8, 26); kd = ('pine', 'round', 'grove', 'bush')[R.integers(4)]; kd = 'pine' if kd == 'round' and sd < 0 else kd; pl.append((x, z + R.uniform(-1.2, 1.2), R.normal(0, .3), {'pine': 5.5, 'round': 4.2, 'grove': 6., 'bush': 2.2}[kd] * R.uniform(.7, 1.15), kd))
    # no round trees on his right-hand side: two ink drops crossing one looked like eyes in a pale face
    tumble(S, W, pl, d, when, None, dur=.5); folded(S, [(x, W.y(x, z) - .3, z, r, h) for x, z, r, h in ((-15, -26, 5, 4.5), (17, -30, 5, 4.6), (-19, -10, 5, 4.2), (18, -8, 5, 4.4), (-17, 8, 5, 4.4), (19, 14, 5, 4.6))], eye=(0, 0), seed=4)
    crumple(S, [(sd * R.uniform(2.0, 3.6) + .6, y0 - .05, z + R.uniform(-.6, .6), R.uniform(.35, .8), R.uniform(.15, .42)) for z in np.arange(-14, 26, 1.7) for sd in (-1, 1)])
    def eye(t): z = zp(t); return np.array([curve([(0, 2.6), (1.5, 2.0), (3.6, 1.15)], t), y0 + curve([(0, .50), (1.5, .85), (3.6, 1.0)], t), z + curve([(0, 9.4), (1.0, 8.4), (2.1, 5.6), (3.6, 4.7)], t)]) + wob(t * 2.6, .05)
    # arms of ink: they come round him from both sides, waver, drip, and shut in front of the lens on the last picture
    at_ = lambda t: np.array([curve([(0, .7), (1.7, .55), (3.6, .35)], t), y0 + curve([(0, 2.35), (1.4, 2.1), (2.2, 1.72), (3.6, 1.62)], t), zp(t)]); fov_ = lambda t: curve([(0, 62.), (1.4, 58.), (2.4, 50.), (3.6, 50.)], t)
    # each arm in the picture's own measure: (across -1..1, up -1..1, metres from the lens) for its root, two bends and its tip; when it starts, phase, thickness
    A_ = [((-1.9, .9, 9), (-1.2, 1.2, 6.5), (-1.02, .75, 3.0), (.60, .18, 2.2), .95, 0., .30), ((-1.9, -.6, 8), (-1.35, -.2, 5.5), (-1.05, -.75, 2.9), (.55, -.42, 2.1), 1.35, 1.7, .28), ((-1.2, 1.8, 9), (-.9, 1.7, 5.5), (-.62, 1.3, 3.0), (.45, .52, 2.3), 1.75, 3.1, .26),
          ((1.9, .6, 9), (1.35, 1.1, 6.5), (1.08, .55, 3.0), (-.55, .02, 2.25), 1.1, 4.4, .30), ((1.9, -.7, 8), (1.35, -.3, 5.5), (1.08, -.85, 2.8), (-.60, -.62, 2.1), 1.55, 5.2, .28), ((1.2, 1.8, 9), (1.0, 1.6, 5.5), (.80, 1.25, 3.0), (-.45, .78, 2.3), 1.9, 2.4, .26)]; q = np.linspace(0, 1, 40)
    def arms(t):
        C, Q = [], []; E_ = eye(t); fw = at_(t) - E_; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 1., 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); hf = math.tan(math.radians(fov_(t)) / 2)
        for a0, a1, a2, a3, s0, ph, r in A_:
            g = .62 * float(ss(s0, s0 + 1.15, t)) + .38 * float(ss(2.66, 3.35, t)); u = ink._bez(*[np.array(a, 'f8') for a in (a0, a1, a2, a3)], q * max(g, .02)); d_ = u[:, 2]; w = (np.sin(np.pi * np.minimum(q * 1.05, 1)) * (1 - .6 * ss(2.8, 3.3, t)))
            sx, sy = u[:, 0] + .16 * w * np.sin(q * 8 - 5 * t + ph), u[:, 1] + .30 * w * np.sin(q * 6.5 - 4.2 * t + 2 * ph); C.append(E_ + fw * d_[:, None] + rt * (sx * hf * d_)[:, None] + up * (sy * hf * d_ / 2.39)[:, None])
            Q.append(r * (.06 + .94 * ss(0, .15, g)) * ((1 - q) ** .8 * 1.25 + .025 + .05 * np.exp(-((q - .95) / .04) ** 2) + .14 * np.sin(q * 19 - 7 * t + ph) ** 2 * (1 - q)) * (1 + 1.9 * float(ss(3.12, 3.37, t)) * (.4 + q)))
        return np.array(C), np.array(Q)
    am = wet_ink(S, thin=.4, gain=2.6, top=1.3); ink.tube(S, 'fingers', arms, 40, 10, k=len(A_), mat=am)
    dq = R.uniform(.35, .92, (len(A_), 4)); dl = R.uniform(.5, 1.3, (len(A_), 4)); w7 = np.linspace(0, 1, 7)
    def drips(t):
        C, Q = arms(t); X, Y = [], []
        for i in range(len(A_)):
            for j in range(4): p = np.array([np.interp(dq[i, j], q, C[i][:, c]) for c in range(3)]); r = np.interp(dq[i, j], q, Q[i]); l = dl[i, j] * (.8 + .3 * math.sin(3 * t + j)) * min(1, r / .12); X.append(p - np.outer(w7 * l, [0, 1, .15])); Y.append(r * (.75 * (1 - w7) ** 2.5 + .10 + .22 * np.exp(-((w7 - .9) / .14) ** 2)))
        return np.array(X), np.array(Y)
    ink.tube(S, 'finger drips', drips, 7, 6, k=len(A_) * 4, mat=am)
    n = 90; t0 = R.uniform(-1., 3., n); T_ = R.uniform(1., 1.6, n); te = t0 + T_; p0 = np.array([K.crest(float(a), float(max(b, 0))) for a, b in zip(R.uniform(-34, 34, n), t0)]); tg = np.stack([R.uniform(-10, 10, n), np.full(n, y0), np.array([zp(a) for a in te]) + R.uniform(-12, 3, n)], 1); ok = abs(tg[:, 0]) > 1.6; p0, tg, T_, t0 = p0[ok], tg[ok], T_[ok], t0[ok]; drops(S, p0, (tg - p0) / T_[:, None] + np.array([0, 4.9, 0]) * T_[:, None], t0, .20 * np.exp(np.minimum(R.normal(-.6, .5, len(p0)), .5)), floor=y0, stretch=.05, mat=am)
    for i, (h, x, dz, r) in enumerate(((.845, 3.8, -5.5, .7), (1.69, -3.6, -4.6, .8), (2.535, 3.0, -3.6, .9))): c = np.array([x, y0, zp(h) + dz]); b = K.crest(x * 3, max(h - 1.2, 0)); drops(S, b[None], ((c - b) / 1.2 + np.array([0, 5.88, 0]))[None], h - 1.2, np.array([r]), floor=y0, name='big%d' % i, stretch=.05, mat=am); drops(S, *spray(c, 80, up=8., out=5., size=.22, t0=h, seed=30 + i, dirn=(0, 0, 4.)), floor=y0, name='splash%d' % i, mat=am)
    wd = run_of(lambda t: -4.); blown(S, 'scraps', 70, ((-7, .1, -14), (8, 5, 9)), lambda t: (0, .05 * wd(t), wd(t)), .15, 4, spin=5., follow=lambda t: np.array([0, 0, zp(t)]))
    only(S, (cold(S, (0, 10, -40), (-46, 40, 20), 32, 60000), cold(S, (0, 8, -40), (40, 12, 10), 18, 18000, (.52, .46, 1.))), 'wave', 'flood')
    for x_, p_ in ((3.0, 460), (-2.6, 380)): rim = S.lamp(lambda t, x_=x_: (x_, y0 + 3.6, zp(t) - 2.6), (.55, .68, 1.), p_, .35); rim.visible_camera = False; only(S, [rim], 'pip', 'fingers', 'finger')
    S.lamp(lambda t: (-2.8, y0 + 2.2, zp(t) + 4.2), (1., .80, .55), 180, .7).visible_camera = False; key = S.lamp(lambda t: (3.4, y0 + 1.8, zp(t) + 6.), (.50, .64, 1.), 420, .6); key.visible_camera = False; only(S, [key], 'fingers', 'finger'); k2 = S.lamp(lambda t: (-2.6, y0 + 3.4, zp(t) + 3.), (.60, .56, 1.), 300, .5); k2.visible_camera = False; only(S, [k2], 'fingers', 'finger')
    S.cam(lambda t: dict(eye=eye(t), at=at_(t), fov=fov_(t), focus=(0, y0 + 1.7, zp(t) + .3), fstop=curve([(0, 4.), (1.7, 2.2), (2.7, 2.2), (3.4, 3.)], t), roll=curve([(0, -3.), (3.6, -6.)], t)))
# --------------------------------------------------------------------------------------------- g7
def g7(S):
    """the torn edge of the last sheet: he skids to a stop, scraps fall into nothing, he turns round and there it stands; the light goes out"""
    S.sky('blank', sun=(-.80, .30, -.40), suni=10.5, glowk=1.6, sky=.74, haze0=70, hazed=420, hazeh=40, **SKY); out = lambda t: .30 + .70 * ss(1.2, 3.5, t)
    skyfade(S, 'blank', out, top=(.050, .050, .095), mid=(.15, .12, .17), hor=(.62, .37, .24), haze=(.16, .13, .17), hazes=(.80, .46, .27), sky=.7, glowk=1.2, haze0=60, hazed=340, hazeh=60); sunk(S, lambda t: 1 - .86 * ss(1.3, 3.25, t))
    W = blank(S, flat=[(0, 0), (0, -70)], width=16, edge=((0, 0), (0, 1)), size=640, cell=5.5, hills=40, cards=70, ring=(60, 320), seed=11); y0 = W.y(0, -1.)
    v = lambda t: 10.4 * ss(.95, .30, t); s_ = run_of(v); zp = lambda t: -.62 - (s_(4.) - s_(t)); yaw = lambda t: math.pi * (.42 * ss(1.86, 2.20, t) + .55 * ss(2.12, 2.52, t)); gy = lambda t: W.y(0, min(zp(t), -.7)) or y0
    lean = lambda t: float(ss(.28, .46, t) * ss(1.12, .78, t)); tip = lambda t: float(ss(.90, 1.26, t) * ss(1.72, 1.42, t)); up = lambda t: float(ss(2.2, 3.0, t)); turn = lambda t: float(ss(1.70, 1.98, t) * ss(2.46, 2.12, t))
    def pose(n, t):
        G = about((0, .05, 0), rx(-.42 * lean(t) + .16 * tip(t) + .05 * math.sin(16 * t) * tip(t)))
        if not n.startswith('leg'): G = G @ about((0, .55, .05), TRS(pitch=-.10 * lean(t) + .22 * tip(t) - .12 * up(t), yaw=.38 * ss(1.80, 2.02, t) * ss(2.5, 2.2, t))[:3, :3])
        if n == 'body/head': G = G @ about((0, 1.2, .1), TRS(pitch=.30 * lean(t) + .30 * tip(t) - .36 * up(t), yaw=.34 * ss(1.36, 1.56, t) * ss(1.84, 1.70, t) + 1.05 * turn(t))[:3, :3])
        if n.startswith('body/armR') and n == 'body/armR' or n.startswith('body/armR/'): G = G @ about((.42, .95, 0), TRS(roll=.9 * lean(t) + .8 * tip(t) + .35 * math.sin(19 * t) * tip(t))[:3, :3])
        if n.startswith('body/armL'): G = G @ about((-.42, .95, 0), TRS(roll=-.9 * lean(t) - .8 * tip(t) + .35 * math.sin(19 * t + 1) * tip(t))[:3, :3])
        return G
    P = Fox(S, 'pip', [(-9., 'run', .2, 10.4 / 8.2), (.34, 'block', .4, .3), (1.80, 'walk', .0, 1.75), (2.56, 'idle', .0, 1.)], lambda t: TRS((0, gy(t) - .06 * lean(t), zp(t)), yaw=yaw(t)), faces=[(-9, 'determined'), (.52, 'surprised'), (1.34, 'worried')], hide=('sword',), pose=pose, warp=windy(lambda t: .66 * (1 - ss(.3, .75, t)) - .25 * lean(t) + .10 + .55 * ss(2.0, 3., t)), blendt=.14)
    trail(S, lambda t: (0, zp(t)), -2.4, .62, W.y, every=.24, r=1.3, dens=22)
    H = lambda t: curve([(-.2, 22.), (1.4, 27.), (3.6, 36.)], t); K = wave(S, (0, -70), (0, 1), 400, H, lambda t: curve([(-.2, -92.), (1.4, -42.), (3.6, 0.)], t), lambda t: .8 + .35 * ss(0, 3.2, t), bend=66, cell=1.75, claws=1.7, uneven=1.25, lean=lambda t: .10 * ss(1.5, 3.4, t), drip=56, fall=50, apron=.6, seed=0., mat=wet_ink(S, thin=.5, skin=True)); coat(K); only(S, (cold(S, (0, 16, -40), (-40, 40, 26), 34, 60000), cold(S, (0, 12, -40), (44, 10, 14), 18, 16000, (.52, .46, 1.))), 'wave')
    # under the sheet: its torn layers, one below the other, and then nothing at all
    ea = np.arange(-60, 60.1, .55); nl = 9; RL = np.random.default_rng(8); ey = np.array([W.y(x_, -1.6) or y0 for x_ in ea]); V_, T_, C_ = [], [], []
    for j in range(nl):          # each layer hangs a little further back and is a little darker
        top = -.10 - .42 * j - .13 * j * j; fr_ = -.55 - .16 * j + 1.9 * (sets.fbm(ea / 3.1 + 9 * j, ea * 0 + j, 4, 50 + j) - .5) + .5 * (sets.fbm(ea / .6 + 9 * j, ea * 0 + j, 3, 70 + j) - .5); dp = .18 + .10 * j + .9 * sets.fbm(ea / 1.1, ea * 0 + 3 * j, 4, 90 + j); m_ = len(ea); q0 = len(V_) and sum(len(v) for v in V_); c_ = np.array([.80, .69, .50]) * .52 ** (j + .35)
        V_.append(np.concatenate([np.stack([ea, ey + top, fr_ - 3.], 1), np.stack([ea, ey + top, fr_], 1), np.stack([ea, ey + top - dp, fr_ - .10], 1), np.stack([ea, ey + top - dp - .3, fr_ - 1.4], 1)])); C_.append(np.concatenate([np.tile(c_ * k_, (m_, 1)) for k_ in (.9, 1.05, .60, .2)])); i = np.arange(m_ - 1)
        T_ += [np.concatenate([np.stack([i, i + m_, i + 1], 1), np.stack([i + 1, i + m_, i + m_ + 1], 1)]) + q0 + m_ * k_ for k_ in range(3)]
    lay = S.mesh('layers', np.concatenate(V_), np.concatenate(T_), [S.vcol(rough=.95, spec=.05)], col=np.concatenate(C_))
    def dark_(N): q = N('ShaderNodeNewGeometry').outputs['Position']; n_ = N.noise(q, .012, 4., .6); return N('ShaderNodeEmission', 0, Color=N.mix(N.step(.35, .75, n_), (.0035, .0045, .011), (.013, .015, .030)), Strength=1.)
    vm = S.mat('void', dark_, 0.); r_ = 2500; S.mesh('void', np.array([[-r_, -70, -4], [r_, -70, -4], [r_, -70, 2 * r_], [-r_, -70, 2 * r_], [-r_, -4.5, -4], [r_, -4.5, -4]], 'f8'), np.array([[0, 2, 1], [0, 3, 2], [0, 1, 4], [1, 5, 4]]), [vm]).visible_shadow = False
    # the edge gives way under his boots
    R = np.random.default_rng(6); n = 320; x0 = np.where(R.random(n) < .7, R.normal(0, .8, n), R.uniform(-9, 9, n)); tt = np.where(R.random(n) < .62, R.uniform(.42, 1.15, n), R.uniform(-.6, 3.2, n)); vz = np.where(tt < .95, R.uniform(.3, 4.2, n), R.uniform(.05, .7, n)); vy = np.where(tt < .95, R.uniform(0, 2.6, n), 0.)
    def fall(t, p0, ph): u = np.maximum(t - tt, 0); e = (1 - np.exp(-1.5 * u)) / 1.5; return np.stack([x0 + .35 * np.sin(3 * u + ph[:, 0]) * np.minimum(u, 1) + ph[:, 2] * .05 * u, y0 - .02 + vy * e - 5.2 * u * (u - .35 * e) , .10 + (ph[:, 1] / 6.3 - .8) * .5 + vz * e], 1), np.where(u > 0, 1., 0.) * np.clip(3.4 - u, 0, 1)
    drift(S, 'crumbs', n, ((0, 0, 0), (1, 1, 1)), size=.15, shape='paper', cols=((.80, .70, .52), (.88, .79, .62), (.66, .54, .37)), burst=fall, seed=9, leaf=.4, spin=4.)
    wd = run_of(lambda t: 6 + 10 * ss(1.2, 3., t)); blown(S, 'scraps', 90, ((-14, -3, -22), (14, 9, 13)), lambda t: (0, .06 * wd(t), wd(t)), .18, 4, spin=4.)
    S.area((-5.5, 5., 6.), (0, y0 + 1.3, -.9), 2.2, (1., .74, .46), 420); S.area((5.5, 2.6, 5.5), (0, y0 + 1.4, -.9), 2.5, (.58, .66, 1.), 260)
    def cam(t): return dict(eye=np.array([0, y0, 0]) + curve([(0, (4.4, 1.5, 6.6)), (.62, (3.3, 1.9, 5.0)), (1.16, (1.45, 4.7, 3.0)), (1.46, (1.7, 3.5, 3.5)), (2.05, (2.5, 1.35, 7.0)), (3.6, (1.7, 1.55, 17.))], t) + wob(t * 1.5, .05), at=np.array([0, y0, 0]) + curve([(0, (-.6, .35, -2.5)), (.62, (-.3, 1.0, -1.2)), (1.16, (-.55, .10, .15)), (1.46, (-.15, .85, -.3)), (2.05, (0, 1.75, -4.)), (3.6, (0, 1.9, -20.))], t), fov=curve([(0, 60.), (.62, 58.), (1.16, 86.), (1.46, 66.), (2.2, 62.), (3.6, 74.)], t), focus=(0, y0 + 1.5, zp(t) + .3), fstop=curve([(0, 2.), (.9, 4.), (1.4, 3.), (3.6, 7.)], t), roll=curve([(0, 4.), (1.2, -4.), (3.6, 0.)], t))
    S.cam(cam)
SHOT = {'g1': (g1, 'blank'), 'g3': (g3, 'blank'), 'g5': (g5, 'blank'), 'g7': (g7, 'blank')}
LOOK = {'g1': dict(exposure=1.06, contrast=1.20, glowk=.10), 'g3': dict(exposure=1.12, contrast=1.16), 'g5': dict(exposure=1.10, contrast=1.14), 'g7': dict(exposure=1.10, contrast=1.14)}
if __name__ == '__main__':
    import cutlist; [cutlist.LOOK.setdefault(k, v) for k, v in LOOK.items()]; run(SHOT)
