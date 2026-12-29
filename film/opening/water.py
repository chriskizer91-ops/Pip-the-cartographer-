"""Conch Cove (c1-c4) and Mirrormere (d1-d3)."""
from filmkit import *; from actors import Actor, blinks; from sets import *
import cutlist
def hit(S, H): return H - S.start
WARM = (-.80, .40, .30)
def swell(t, a, w=.25): """0 -> 1, arriving exactly at a"""; return float(ss(a - w, a, t))
def poke(t, a, up=.05, down=.5): """a short bump: up fast, dies slowly"""; return 0. if t < a - up else float(ss(a - up, a, t)) if t < a else math.exp(-(t - a) / down)
class Warp(Actor):
    """an actor whose clips run on another clock (slow motion): warp(film second) -> action second"""
    def __init__(s, *a, warp=None, **k): s.warp = warp or (lambda t: t); super().__init__(*a, **k)
    def at(s, t): return super().at(s.warp(t))
    def fr(s, q, t): return super().fr(q, s.warp(t))
def sea(S, L=None, shal=(.10, .62, .56), mid=(.012, .36, .42), deep=(.004, .15, .24), rough=.04, bump=.16, speed=1., foam=1., wake=None, glowk=.10, fallw=(1., 1., 1.), still=0., key='sea'):
    """my own sunny water: turquoise by depth, foam at the shore, falling water. wake(N, P) -> more foam (0..1)"""
    def b(N):
        ti = N.xyz(N.attr('tinfo')); P = N('ShaderNodeNewGeometry').outputs['Position']; clock = N('ShaderNodeValue'); clock.name = 'clock'; clock = clock.outputs[0]; T = lambda k: N.math('MULTIPLY', clock, k * speed); n = N.noise(P, .22, 2.); sh = ti[0]
        c = N.mix(N.step(.1, 1.7, N.math('ADD', sh, N.math('MULTIPLY', n, .6))), shal, mid); c = N.mix(N.step(1.6, 4.6, N.math('ADD', sh, n)), c, deep)
        edge = N.math('SUBTRACT', sh, N.math('MULTIPLY', N.noise(P, 1.3, 3., .5, w=T(.35)), .5)); fo = N.math('MULTIPLY', N.step(.18, .02, edge), .9 * foam)
        web = N('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', _voronoi_dimensions='4D', Vector=N.vmath('ADD', P, N.vmath('SCALE', N.noise(P, .8, 2., out='Color'), Scale=1.2)), W=T(.45), Scale=.55).outputs[0]; web = N.math('MULTIPLY', N.step(.055, .0, web), N.step(.42, .7, N.noise(P, .16, 2.)))
        c = N.mix(N.math('MULTIPLY', web, .30), c, (.50, .92, .85))
        if wake: fo = N.math('MAXIMUM', fo, wake(N, P, T))
        h = N.math('ADD', N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(.35), T(.2), 0.)), .9, 3., .55, w=T(.25)), .6), N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(-.3), T(.4), 0.)), 3.2, 2., .5, w=T(.6)), .22)); h = N.math('ADD', h, N.math('MULTIPLY', fo, .25))
        nb = N('ShaderNodeBump', 0, Strength=bump, Distance=.35, Height=h); base = N.mix(fo, c, (.93, .97, .95)); w = N('ShaderNodeBsdfPrincipled', 0, Base_Color=base, Roughness=N.math('ADD', rough, N.math('MULTIPLY', fo, .6)), Specular_IOR_Level=.5, IOR=1.33, Normal=nb, Emission_Color=base, Emission_Strength=glowk)
        v = N('ShaderNodeCombineXYZ', 0, i0=N.math('ADD', N.xyz(P)[0], N.xyz(P)[1]), i1=0., i2=N.math('ADD', N.math('MULTIPLY', N.xyz(P)[2], .13), T(.95))); st = N.noise(v, 1.7, 5., .62); f2 = N.math('GREATER_THAN', ti[1], .5); fc = N.mix(N.step(.30, .60, st), (.22, .66, .68), fallw)
        fb = N('ShaderNodeBump', 0, Strength=.7, Distance=.3, Height=st); fall = N('ShaderNodeBsdfPrincipled', 0, Base_Color=fc, Roughness=.35, Normal=fb, Emission_Color=fc, Emission_Strength=.16); fall = N('ShaderNodeMixShader', 0, i0=.35, i1=fall, i2=N('ShaderNodeBsdfTranslucent', 0, Color=fc))
        return N('ShaderNodeMixShader', 0, i0=f2, i1=w, i2=fall)
    m = S.mat((key, S.name), b); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t + 3)
    if L:
        for o in L.objs.values():
            if o.data.materials and o.data.materials[0] == L.watermat: o.data.materials[0] = m
    return m
def flock(S, name, P0, V, size=.7, col=(.92, .92, .90), t0=0., seed=1, flap=9., curl=.5):
    """birds that take off at t0 and fly, each from P0[i] with speed V[i]"""
    R = np.random.default_rng(seed); n = len(P0); ph = R.random((n, 4)) * 6.283; W = np.array([[0, 0, .46], [0, .02, -.50], [.09, 0, .05], [-.09, 0, .05], [0, -.09, .02], [0, .09, .06], [0, .05, .20], [0, .05, -.10], [.52, .12, .20], [.50, .12, -.06], [1.22, .04, -.16], [-.52, .12, .20], [-.50, .12, -.06], [-1.22, .04, -.16], [.13, .02, -.62], [-.13, .02, -.62]]); F = np.array([[0, 2, 5], [0, 5, 3], [0, 4, 2], [0, 3, 4], [1, 5, 2], [1, 3, 5], [1, 2, 4], [1, 4, 3], [6, 8, 7], [7, 8, 9], [8, 10, 9], [6, 7, 11], [7, 12, 11], [11, 12, 13], [1, 14, 15]]); T = (F[None] + np.arange(n)[:, None, None] * len(W)).reshape(-1, 3); dl = R.random(n) * .35
    def f(t):
        out = []
        for i in range(n):
            u = max(0., t - t0 - dl[i]); e = u - .35 * (1 - math.exp(-u / .35)); v = V[i]; p = P0[i] + v * e + curl * np.array([math.sin(1.3 * u + ph[i, 0]) - math.sin(ph[i, 0]), .6 * (math.sin(1.7 * u + ph[i, 1]) - math.sin(ph[i, 1])), math.sin(1.1 * u + ph[i, 2]) - math.sin(ph[i, 2])]); d = v / np.linalg.norm(v); s_ = np.cross(d, [0, 1, 0]); s_ /= np.linalg.norm(s_); up = np.cross(s_, d); a = (.75 * math.sin(flap * t + ph[i, 3]) + .15) * (1 if u > 0 else .0); w = W.copy() * size; sp = min(1., .25 + u * 4); w[8:14, 0] *= sp; w[[10, 13], 1] += a * size; w[[8, 9, 11, 12], 1] += a * .52 * size; out.append(p - w[:, :1] * s_ + w[:, 1:2] * up + w[:, 2:] * d)
        return np.concatenate(out)
    return deform(S, name, f, T, [S.plain(col, leaf=.3)])
def ballistic(S, name, src, v, t0, size=.06, col=((.9, .97, 1.),), g=9.8, floor=None, life=1.6, seed=1, warp=None, drag=0., shape='mote', glow=0., leaf=.35):
    """drops or grains thrown from src[i] with speed v[i] at t0[i]; gone when they fall under `floor` or after `life`"""
    n = len(src); src, v, t0 = np.asarray(src, 'f8'), np.asarray(v, 'f8'), np.broadcast_to(np.asarray(t0, 'f8'), (n,)); w = warp or (lambda t: t); R = np.random.default_rng(seed + 9); L = life * R.uniform(.6, 1.2, n)
    def f(t, p0, ph):
        u = w(t) - t0; q = np.maximum(u, 0); e = (1 - np.exp(-drag * q)) / drag if drag else q; p = src + v * e[:, None]; p[:, 1] -= .5 * g * q * q; s = (u > 0) * np.clip((L - u) / (.35 * L), 0, 1) * np.clip(u / .05, 0, 1)
        if floor is not None: s = s * (p[:, 1] > floor)
        return p, s
    return drift(S, name, n, ((0, 0, 0), (1, 1, 1)), size=size, cols=col, shape=shape, burst=f, seed=seed, glow=glow, leaf=leaf)
def puffs(S, name, P, size, col, k=.5, f=None, asp=1., nscale=.35):
    """soft round breaths of mist: P(t) -> (n,3), size(t) -> (n,), all facing the camera (cards turned by hand to the camera path)"""
    S.sc.cycles.transparent_max_bounces = 48; S.sc.cycles.min_transparent_bounces = 24; n = len(P(0.)); T = (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(n)[:, None, None] * 4).reshape(-1, 3); uv = np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (n, 1)).astype(float); C = np.array([[-asp, -1], [asp, -1], [asp, 1], [-asp, 1]], 'f8')
    def g(t):
        c = S.camf(t); e = np.array(c['eye'], 'f8'); p = P(t); d = p - e; d /= np.linalg.norm(d, axis=1)[:, None]; r = np.cross(d, [0, 1, 0]); r /= np.linalg.norm(r, axis=1)[:, None]; u = np.cross(r, d); s = np.broadcast_to(size(t), (n,))[:, None, None]; return (p[:, None] + (r[:, None] * C[None, :, :1] + u[:, None] * C[None, :, 1:]) * s).reshape(-1, 3)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); u = N('ShaderNodeUVMap', 0); r = N.vmath('LENGTH', N.vmath('SUBTRACT', u, (.5, .5, 0)), out=1); w = N('ShaderNodeValue'); w.name = 'k'; P_ = N('ShaderNodeNewGeometry').outputs['Position']; a = N.math('MULTIPLY', N.math('MULTIPLY', N.math('POWER', N.step(.5, 0., r), 1.5), N.step(.25, .7, N.noise(P_, nscale, 3.))), w.outputs[0]); w.outputs[0].default_value = k
    N('ShaderNodeOutputMaterial', i0=N('ShaderNodeMixShader', 0, i0=a, i1=N('ShaderNodeBsdfTransparent', 0), i2=N('ShaderNodeEmission', 0, Color=col, Strength=1.))); m.cycles.emission_sampling = 'NONE'
    if f: S.each(w.outputs[0], lambda t: k * f(t))
    def late():
        o = deform(S, name, g, T, [m], uv=uv); o.visible_shadow = o.visible_diffuse = False
    S.later(late)
import bpy
# ------------------------------------------------------------------------------------------------ Conch Cove
def cove(S, sun=WARM, drop=(), **k):
    L = S.level('conch-cove', drop=['pip', 'npc:shellback', 'foe', 'chest', *drop], keep=k.pop('keep', None)); S.sky('cove', sun=sun, **{**dict(hazed=330, haze0=30), **k}); S.peaks(center=(48, 0, 64), base=-90, r0=260, high=380, thin=.8, north=False); return L
def c1(S):
    L = cove(S, sun=(-.80, .42, .34), sunc=(1., .69, .37), suni=6.6, keep=lambda m: not (m['who'] == 'prop' and m['P'][:, 2].min() > 107 and m['P'][:, 0].max() < 13)); S.clouds(az=(-70, 90), n=30); sea(S, L)
    a = np.array([13.2, 0, 119.5]); b = np.array([17.4, 0, 112.4]); d = np.linalg.norm(b - a); stop = 1.25; v = 8.2
    def s_(t): x = t - .1; te = .75; return (d - v * .28 * math.exp(-0) + v * min(x - te, 0)) if x < te else d - v * .28 * math.exp(-(x - te) / .28)
    def path(t): u = s_(t) / d; p = a + (b - a) * u; y = L.y(p[0], p[2], 30); return TRS((p[0], y, p[2]), yaw_of(b - a) + .25 * ss(.8, 1.6, t))
    P = Actor(S, 'pip', [(-9, 'run', 0, 1), (.95, 'idle', 0, 1)], path, faces=blinks(S.T)); y = path(3)[1, 3]; print('Pip', path(3)[:3, 3])
    R = np.random.default_rng(5); n = 16; H = hit(S, 43.13); p0 = np.stack([R.uniform(20, 30, n), R.uniform(8, 11, n), R.uniform(96, 112, n)], 1); flock(S, 'gulls', p0, np.stack([R.uniform(2, 9, n), R.uniform(5, 8, n), R.uniform(-9, -3, n)], 1), t0=H - 1.0, size=.72)
    birds(S, center=(48, 33, 30), r=14, col=(.8, .8, .8), size=.8)
    puffs(S, 'spray', lambda t: np.array([[46 + 2.2 * i, 15 + .8 * math.sin(t + i) + .5 * (i % 3), 11 + (i % 2) * 1.5] for i in range(5)] + [[57, 7.6, 65 + 2 * i] for i in range(2)]), lambda t: 3.4, (.95, .93, .88), .55)
    S.cam(lambda t: dict(eye=curve([(-.8, (9.8, 17.0, 122.6)), (1.7, (10.6, 18.9, 121.6)), (4.6, (11.6, 20.4, 120.9))], t), at=curve([(-.8, (28, 17.6, 82)), (1.7, (40, 18.0, 60)), (4.6, (42, 14.6, 52))], t), fov=62, focus=curve([(0, 5.), (.9, 10.), (2.4, 40.), (3.4, 60.)], t), fstop=2.8))
def cut_water(S, L, inside):
    """takes a piece out of the level's water (where inside(centres of its triangles) is true) so that a moving sheet can lie there; gives back the points and their depth"""
    Q, D = [], []
    for o in L.objs.values():
        me = o.data
        if not me.materials or 'tinfo' not in me.attributes or 'fall' in o.name: continue
        n = len(me.vertices); v = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); g = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); d = np.empty(n * 3, 'f4'); me.attributes['tinfo'].data.foreach_get('vector', d); d = d.reshape(-1, 3); t = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', t); t = t.reshape(-1, 3); k = inside(g[t].mean(1)) & (d[t][:, :, 1].max(1) < .5)
        Q.append(g[np.unique(t[k])]); D.append(d[np.unique(t[k]), 0]); T = t[~k]; m = S.mesh(o.name + 'x', g, T, list(me.materials), attrs={'tinfo': d}); o.hide_render = True; me.materials[0] = me.materials[0]
    return np.concatenate(Q), np.concatenate(D)
def sheet(S, name, X, Z, h, mat, y=0., depth=None):
    """a moving sheet of water over the grid X x Z: h(x, z, t) -> height. depth = (points, values) from cut_water or a number"""
    gx, gz = np.meshgrid(X, Z); gx, gz = gx.ravel(), gz.ravel(); w, n = len(X), len(Z); i = np.arange(w * n).reshape(n, w); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[:-1, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3)]); ti = np.zeros((len(gx), 3))
    if not isinstance(depth, tuple): ti[:, 0] = 5. if depth is None else depth
    else:
        from mathutils.kdtree import KDTree; K = KDTree(len(depth[0])); [K.insert((p[0], 0, p[2]), j) for j, p in enumerate(depth[0])]; K.balance(); ti[:, 0] = [depth[1][K.find((a, 0, b))[1]] for a, b in zip(gx, gz)]
    return deform(S, name, lambda t: np.stack([gx, y + h(gx, gz, t), gz], 1), T, [mat], attrs={'tinfo': ti})
def c2(S):
    L = cove(S, sun=(-.80, .50, .46), sunc=(1., .74, .42), suni=6.4, hazed=230); S.clouds(az=(-70, 70), n=26)
    A, D, V = np.array([59.5, 0, 95.5]), np.array([.10, 0, 1.]), 4.8; D = D / np.linalg.norm(D); N_ = np.array([D[2], 0, -D[0]]); yw = yaw_of(D); K = 1.62; H = hit(S, 46.27)
    pos = lambda t: A + D * V * t
    front = lambda x, z, t: .42 * np.exp(-((((x - A[0]) * D[0] + (z - A[2]) * D[2]) - (V * H + 1.2) - 1.1 * (t - H)) / 1.7) ** 2) * (1 - ss(H + .1, H + 1.1, t)) * ss(H - 1.5, H - .3, t)       # one bigger wave he rides over on the hit
    def h(x, z, t):
        p = pos(t); lz = (x - p[0]) * D[0] + (z - p[2]) * D[2]; lx = (x - p[0]) * N_[0] + (z - p[2]) * N_[2]; d = 1.9 - lz; ax = np.abs(lx); w0 = 1.0 + .34 * np.maximum(d, 0) ** .85; f = np.where(d > -.3, np.exp(-np.maximum(d, 0) / 9.), 0)
        w = .46 * f * np.exp(-((ax - w0) / (.38 + .03 * np.maximum(d, 0))) ** 2) - .16 * f * np.exp(-(ax / np.maximum(w0 * .7, .1)) ** 2) * (d > 0) + .10 * f * np.cos(3.2 * d) * np.exp(-(ax / np.maximum(w0, .1)) ** 2) * (d > 2.5)
        return w + .07 * np.sin(.9 * x + 1.7 * t) * np.cos(.7 * z - 1.3 * t) + .04 * np.sin(2.1 * x - .8 * z + 2.6 * t) + front(x, z, t)
    y0 = lambda t: float(.05 * math.sin(1.7 * t) + .8 * front(*[np.array(q) for q in (pos(t)[0], pos(t)[2])], t))
    def ride(t): p = pos(t); g = (y0(t + .16) - y0(t - .16)) / .32; return TRS((p[0], -.55 * K + y0(t), p[2]), yw + .03 * math.sin(1.1 * t), -.05 - .13 * g, .045 * math.sin(1.9 * t), K)
    def wake(N, P, T):
        c = [N('ShaderNodeValue') for _ in range(2)]; [setattr(q, 'name', 'w%d' % i) for i, q in enumerate(c)]; q = N.xyz(P); dx = N.math('SUBTRACT', q[0], c[0].outputs[0]); dz = N.math('SUBTRACT', N.math('MULTIPLY', q[1], -1.), c[1].outputs[0]); lz = N.math('ADD', N.math('MULTIPLY', dx, D[0]), N.math('MULTIPLY', dz, D[2])); lx = N.math('ABSOLUTE', N.math('ADD', N.math('MULTIPLY', dx, N_[0]), N.math('MULTIPLY', dz, N_[2]))); d = N.math('SUBTRACT', 1.9, lz); dd = N.math('MAXIMUM', d, 0.); w0 = N.math('ADD', 1.0, N.math('MULTIPLY', .34, N.math('POWER', dd, .85)))
        e = N.math('ABSOLUTE', N.math('SUBTRACT', lx, w0)); wd = N.math('ADD', .55, N.math('MULTIPLY', dd, .05)); v = N.step(1., .1, N.math('DIVIDE', e, wd)); fd = N.math('MULTIPLY', N.step(-.35, .2, d), N.step(14., 1., d)); inn = N.math('MULTIPLY', N.step(0., -.8, N.math('SUBTRACT', lx, w0)), N.math('MULTIPLY', N.step(1., 3., d), N.step(12., 2., d))); br = N.step(.36, .56, N.noise(P, 2.6, 4., .62, w=T(.7)))
        return N.math('MULTIPLY', N.math('MAXIMUM', N.math('MULTIPLY', v, fd), N.math('MULTIPLY', inn, .55)), N.math('ADD', N.math('MULTIPLY', br, .85), N.math('MULTIPLY', N.step(2.2, 0., dd), .25)), clamp=True)
    m = sea(S, L, wake=wake, bump=.13, glowk=.22, mid=(.02, .46, .50), deep=(.006, .24, .34)); [S.each(m.node_tree.nodes['w%d' % i].outputs[0], (lambda j: lambda t: pos(t)[j])(q)) for i, q in enumerate((0, 2))]
    dep = cut_water(S, L, lambda c: (c[:, 1] < .06) & (c[:, 2] > 88.) & (c[:, 0] > 43)); sheet(S, 'lagoon', np.arange(43, 90.5, .32), np.arange(88, 124.5, .32), h, m, depth=dep)
    T_ = Actor(S, 'shellback', [(-9, 'idle', 0, 1.5)], ride, rough=.55); deck = lambda t: ride(t) @ TRS((.26, 1.315, .22), 0, 0, 0, 1 / K)
    P = Actor(S, 'pip', [(-9, 'idle', 0, 1)], lambda t: deck(t) @ TRS((0, 0, 0), -.10 + .10 * math.sin(.9 * t), .10 * (y0(t + .1) - y0(t - .1)) / .2, -.05 * math.sin(1.9 * t)), faces=[(-9, 'neutral'), (.9, 'blink'), (1.02, 'neutral'), (H - .1, 'happy')])
    R = np.random.default_rng(2); n = 6000; t0 = R.uniform(-.6, S.T, n); sd = R.choice([-1, 1], n); bow = np.array([pos(t) for t in t0]) + D * (1.5 + R.uniform(-.8, .5, n))[:, None] + N_ * (sd * R.uniform(.8, 1.4, n))[:, None] + [0, .1, 0]; big = np.clip(1 - np.abs(t0 - H - .05) / .22, 0, 1)
    v = D * (V * .55 + R.uniform(0, 1.6, n))[:, None] + N_ * (sd * R.uniform(.5, 2.2, n) * (1 + 1.0 * big))[:, None] + np.array([0, 1., 0]) * (R.gamma(3., .55, n) * (1 + 1.5 * big))[:, None]; ballistic(S, 'drops', bow, v, t0, size=.034, col=((.95, 1., 1.), (.75, .95, .95)), floor=-.05, life=1.2)
    m2 = 5000; a = R.uniform(-1.3, 1.3, m2); u = R.uniform(.4, 1., m2); src = pos(H) + D * 1.7 + N_ * (a * 1.2)[:, None]; v = D * (V + 2.2 * u * np.cos(a))[:, None] + N_ * (3.6 * u * np.sin(a))[:, None] + np.array([0, 1, 0]) * R.uniform(1.5, 5.6, m2)[:, None] * u[:, None]; ballistic(S, 'burst', src, v, H - .06 + R.uniform(0, .12, m2), size=.038, col=((.96, 1., 1.), (.70, .94, .95)), floor=-.05, life=1.3, seed=4)
    flock(S, 'gulls', np.stack([R.uniform(50, 66, 9), R.uniform(9, 14, 9), R.uniform(70, 86, 9)], 1), np.stack([R.uniform(-1, 3, 9), R.uniform(-.3, .8, 9), R.uniform(3, 5, 9)], 1), t0=-3., size=.5, flap=7.)
    puffs(S, 'fallmist', lambda t: np.array([[56 + 2.6 * i, .9 + .3 * math.sin(2 * t + i), 91.5 + .8 * (i % 2)] for i in range(5)]), lambda t: 2.2, (.95, .95, .92), .6)
    def cam(t): p = pos(t); q = p + D * mix(10.6, 8.6, ss(-.8, 3.9, t)) + N_ * mix(2.6, 3.4, t / 3.4) + wob(t, .05); return dict(eye=(q[0], .60 + .5 * float(h(np.array(q[0]), np.array(q[2]), t)) + .22 * poke(t, H + .12, .15, .4), q[2]), at=p + [0, 2.05 + y0(t) * .5, 0] - N_ * 1.7, fov=58, focus=np.linalg.norm(p + D * .5 - q), fstop=2.2, roll=1.4 * math.sin(1.2 * t))
    S.cam(cam)
def clock(keys, T):
    """slow motion: keys = [(film second, speed)], smooth between them -> a function film second -> action second"""
    x = np.arange(-1, T + 1, 1 / 240); r = np.interp(x, [k[0] for k in keys], [k[1] for k in keys]); c = np.concatenate([[0], np.cumsum(r[:-1]) / 240]); c -= np.interp(0., x, c); return lambda t: float(np.interp(t, x, c))
def c3(S):
    L = cove(S, sun=(-.78, .50, .36), sunc=(1., .72, .40), suni=6.6, hazed=230); S.clouds(az=(-80, 60), n=24); sea(S, L)
    H = hit(S, 49.90); W = clock([(-1, 1), (.98, 1), (1.12, .16), (2.18, .16), (2.40, 1.1), (4, 1.)], S.T); aH = W(H); print('# action second of the hit', aH)
    gy = L.y(41., 114.5, 6.); G = np.array([41.4, gy, 114.6]); K = 1.36; lo = .98; print('# ground', gy)
    g = lambda x, z: (L.y(x, z, 7.) if L.y(x, z, 7.) is not None else gy)
    # --- the crab
    def crab(t):
        a = W(t); out = ss(.10, .31, a); lunge = poke(a, .64, .16, .16); kb = 1.1 * (1 - math.exp(-max(0, a - aH) / .16)); p = G + np.array([-.55, 0, .35]) * lunge * 1.0 + np.array([-.25, 0, .55]) * kb; d = -math.pi / 2 + .62 + .35 * ss(.95, 1.5, a); sh = .05 * math.sin(60 * a) * ss(-.3, .05, a) * (1 - ss(.10, .2, a)); return TRS((p[0], g(p[0], p[2]) - .05, p[2]), d + sh, .10 * poke(a, aH, .03, .25), sh * .5, K)
    C = Warp(S, 'snapclaw', [(-9, 'popout', 0, 0.), (-.08, 'popout', 0, 1.0), (.42, 'pinch', 0, 1.45), (.92, 'idle', 0, 1.6), (aH - .02, 'hurt', 0, .8)], crab, warp=W, rough=.7, blendt=.07)
    # --- Pip: runs in, rolls past behind it, leaps up over it, comes down on it, lands in front
    z0 = 113.6; A = np.array([32.6, 0, z0]); pts = [(0., (33.2, 0, 113.9)), (.52, (37.45, 0, 113.4)), (.75, (40.0, 0, 111.7)), (lo, (42.9, 0, 111.5)), (lo + .10, (43.25, 0, 111.7))]; up = np.array([43.25, 0, 111.7]); top = np.array([42.05, 0, 113.45]); land = np.array([39.35, 0, 116.6]); tl = aH + .34
    def pip(t):
        a = W(t)
        if a < lo + .10:
            q = pts; i = max([j for j in range(len(q)) if q[j][0] <= a] or [0]); i = min(i, len(q) - 2); u = (a - q[i][0]) / (q[i + 1][0] - q[i][0]); p = mix(q[i][1], q[i + 1][1], u); d = np.subtract(q[i + 1][1], q[i][1]); yw = [yaw_of(np.subtract(q[j + 1][1], q[j][1])) for j in range(len(q) - 1)]; y = yw[0] if a < .45 else mix(yw[0], yw[1], ss(.45, .6, a)) if a < .75 else mix(yw[1], math.pi / 2 - 1.9 + .0, ss(.80, lo + .10, a)); h = 0.
        elif a < aH: u = (a - lo - .10) / (aH - lo - .10); p = mix(up, top, u); h = 1.5 * u + 4 * .98 * u * (1 - u); y = math.pi / 2 - 1.9 + mix(0, -.25, u)
        else: u = min(1, (a - aH) / (tl - aH)); p = mix(top, land, u); h = 1.5 * (1 - u) + 4 * .5 * u * (1 - u); y = math.pi / 2 - 2.15 + .55 * u
        return TRS((p[0], g(p[0], p[2]) + h, p[2]), y, -.10 * ss(lo + .1, lo + .2, a) * (1 - ss(aH - .1, aH, a)))
    Pi = Warp(S, 'pip', [(-9, 'run', 0, 1), (.47, 'roll', 0, 1.18), (lo + .02, 'jump', .06, 1.05), (aH - .10, 'airatk', .06, 1.), (tl - .02, 'attack3', .30, .9), (tl + .3, 'idle', 0, 1)], pip, warp=W, faces=[(-9, 'determined'), (hit(S, 50.30), 'smug')], blendt=.08)
    # --- sand
    R = np.random.default_rng(3); sand = ((.93, .62, .22), (.80, .46, .13), (.98, .76, .38)); n = 9000; a = R.uniform(0, 6.283, n); r = R.uniform(.55, 1.05, n); s0 = G + np.stack([np.cos(a) * r * K * .75, np.full(n, .05), np.sin(a) * r * K * .7], 1); v = np.stack([np.cos(a) * R.uniform(.6, 4.2, n), R.gamma(3.2, 1.15, n), np.sin(a) * R.uniform(.6, 4.2, n)], 1); ballistic(S, 'sandburst', s0, v, .24 + R.uniform(0, .09, n), size=.034, col=sand, floor=gy - .02, life=1.9, warp=W, drag=1.1, leaf=.2)
    n = 90; a = R.uniform(0, 6.283, n); s1 = G + np.stack([np.cos(a) * .9, R.uniform(.1, 1., n), np.sin(a) * .9], 1); ballistic(S, 'chips', s1, np.stack([np.cos(a) * R.uniform(1, 4, n), R.uniform(2, 6.5, n), np.sin(a) * R.uniform(1, 4, n)], 1), .27, size=.17, col=((.95, .62, .20), (.85, .50, .16)), floor=gy, life=2.6, seed=5, warp=W, shape='paper', leaf=0.)
    n = 2600; tt = R.uniform(.50, lo + .12, n); q = np.array([pip(float(x))[:3, 3] for x in tt]); ballistic(S, 'rollsand', q + R.normal(0, .25, (n, 3)) * [1, .2, 1], np.stack([R.normal(1., 1.3, n), R.gamma(3., .75, n), R.normal(.6, 1.4, n)], 1), tt, size=.032, col=sand, floor=gy - .02, life=1.5, seed=6, warp=W, drag=.8, leaf=.2)
    n = 9000; a = R.uniform(0, 6.283, n); hc = np.array([crab(H)[0, 3], gy, crab(H)[2, 3]]); s2 = hc + np.stack([np.cos(a) * 1.3, np.full(n, .05), np.sin(a) * 1.2], 1); k = R.uniform(.3, 1., n); ballistic(S, 'hitsand', s2, np.stack([np.cos(a) * 6.8 * k, R.gamma(2.6, 1.2, n), np.sin(a) * 6.8 * k], 1), aH - .015 + R.uniform(0, .05, n), size=.034, col=sand, floor=gy - .02, life=1.2, seed=7, warp=W, drag=1.6, leaf=.2)
    n = 80; a = R.uniform(0, 6.283, n); tip = np.array([hc[0], gy + 1.75, hc[2]]); ballistic(S, 'sparks', np.tile(tip, (n, 1)) + R.normal(0, .3, (n, 3)) * [1, .3, 1], np.stack([np.cos(a) * R.uniform(1, 8, n), R.uniform(0, 7, n), np.sin(a) * R.uniform(1, 8, n)], 1), aH - .01, size=.05, col=((1., .78, .35), (1., .9, .6)), life=.45, seed=8, warp=W, drag=2., glow=9.); n = 26; a = R.uniform(0, 6.283, n); ballistic(S, 'chips2', np.tile(tip, (n, 1)) + R.normal(0, .3, (n, 3)), np.stack([np.cos(a) * R.uniform(1, 5, n), R.uniform(1, 5.5, n), np.sin(a) * R.uniform(1, 5, n)], 1), aH, size=.20, col=((.95, .62, .20), (.85, .50, .16)), floor=gy, life=2.4, seed=9, warp=W, shape='paper', leaf=0.)
    S.lamp(tip + [0, .3, .5], (1, .8, .45), 300., .2, lambda t: poke(t, H, .03, .07))
    def dust(t0, c, n, sp, seed):
        q = np.random.default_rng(seed); a = q.uniform(0, 6.283, n); d = np.stack([np.cos(a), q.uniform(.15, .5, n), np.sin(a)], 1); w = q.uniform(.5, 1, n); puffs(S, 'dust%d' % seed, lambda t: c + d * (sp * w * (1 - math.exp(-max(0, W(t) - t0) * 2.2)))[:, None] + [0, .35, 0], lambda t: (.5 + .9 * (1 - math.exp(-max(0, W(t) - t0) * 2.5))) * (1. if W(t) > t0 else 1e-3), (.80, .52, .24), .5, f=lambda t: float(ss(0, .08, W(t) - t0) * np.exp(-max(0, W(t) - t0 - .05) / .55)), nscale=1.1)
    dust(.24, G, 12, 2.2, 1); dust(aH - .02, hc, 14, 3.0, 2)
    shake = lambda t: (np.array([math.sin(71 * t), math.sin(83 * t + 1), 0]) * .07) * (poke(t, .31, .04, .16) + 1.3 * poke(t, H, .03, .18))
    S.cam(lambda t: dict(eye=curve([(-.5, (41.8, gy + 1.15, 124.6)), (.7, (41.0, gy + .95, 123.9)), (2.3, (39.4, gy + .60, 122.9)), (2.75, (39.2, gy + .75, 123.2)), (4, (39.0, gy + .9, 123.5))], t) + shake(t), at=curve([(-.5, (38.4, gy + 1.75, 114)), (.6, (39.6, gy + 1.75, 114)), (1.5, (41.2, gy + 2.3, 113.6)), (2.35, (41.3, gy + 2.55, 113.8)), (2.7, (40.6, gy + 1.75, 114.8)), (4, (40.4, gy + 1.6, 115))], t) + shake(t) * .5, fov=curve([(0, 56.), (.9, 56.), (2.2, 57.), (2.7, 52.), (4, 46.)], t), focus=curve([(0, 10.6), (.9, 10.2), (2.3, 9.4), (2.8, 7.2), (4, 7.)], t), fstop=2.))
def c4(S):
    L = cove(S, sun=(.62, .62, -.62), sunc=(1., .70, .40), suni=4.6, hazed=170, haze0=20, glowk=1.3, sky=.75); sea(S, L); O = np.array([40.6, 0, 111.4]); O[1] = L.y(O[0], O[2], 7.) - .14; K = 1.95; Mc = TRS(O, 1.02, 0, 0, K); print('# clam', O)
    H0, H1 = hit(S, 51.60), hit(S, 53.24); q = lambda *p: (Mc @ np.array([*p, 1.]))[:3]
    Actor(S, 'clam', [(-9, 'open', .10, 0.), (.12, 'open', .10, 1.25 / (H0 + .10 - .12))], lambda t: Mc, rough=.45, emitk=1.2)
    lid = lambda t: float(ss(.05, H0 + .12, t))
    def horn(t): u = ss(H0 - .45, H1, t); return Mc @ TRS((.05, .60 + .40 * u + .02 * math.sin(2.2 * t), -.55 + .02 * math.sin(1.3 * t)), .10 + .55 * math.sin(.55 * t - .3), -.35, .15, .78)
    Actor(S, 'conchhorn', [(-9, 'idle', 0, 1)], horn, rough=.3, emitk=1.)
    px = q(1.72, 0, .42); gy = L.y(px[0], px[2], 7.); f = q(-1.2, 0, .55) - px
    pp = lambda t: TRS((px[0], gy, px[2]) + f / np.linalg.norm(f) * (.22 * ss(H0 - .3, H0 + .9, t)), yaw_of(f) + .16 - .10 * ss(H0, H1, t) + .03 * math.sin(1.1 * t), .05 + .10 * ss(H0 - .3, H1, t))
    Actor(S, 'pip', [(-9, 'idle', 0, 1)], pp, faces=[(-9, 'neutral'), (.42, 'blink'), (.54, 'surprised'), (H1 - .72, 'blink'), (H1 - .60, 'surprised'), (H1 - .12, 'happy')], extra=lambda n, t: TRS((0, 0, 0), .10 + .04 * math.sin(1.6 * t), .10 + .04 * math.sin(1.2 * t + 1), .06 * math.sin(.9 * t)) if n == 'body/head' else None)
    sh = lambda t: .04 + .96 * lid(t) * (1 + .06 * math.sin(7 * t) + .04 * math.sin(11.3 * t + 1)) + .30 * poke(t, H0, .15, .5)
    S.lamp(q(.55, .95, .05), (.62, .97, .92), 140., .2, sh); S.lamp(q(.10, .80, .30), (1., .86, .66), 62., .2, sh); S.lamp(q(-.55, 1.25, -.1), (1., .86, .72), 45., .2, sh)
    halo(S, lambda t: q(0, .62, -.17), 1.7, (.50, .92, .86), .55); halo(S, lambda t: horn(t)[:3, 3] + [0, .1, 0], 1.0, (1., .72, .55), .22)
    R = np.random.default_rng(3); n = 80; s0 = np.stack([R.uniform(-.7, .7, n), R.uniform(.5, .9, n), R.uniform(-.8, .5, n)], 1); w0 = np.array([q(*p) for p in s0]); t0 = R.uniform(.3, 3.2, n); w = np.stack([R.normal(0, .12, n), R.uniform(.25, .75, n), R.normal(0, .12, n)], 1); ballistic(S, 'glow', w0, w, t0, size=.030, col=((.6, 1., .95), (1., .9, .7)), g=0., life=1.3, glow=7.)
    drift(S, 'air', 60, (q(1.2, .3, -3), q(5, 3., 3)) if False else ((px[0] - 4, gy, px[2] - 6), (px[0] + 5, gy + 4, px[2] + 1)), vel=(.2, .05, .1), size=.022, cols=((1., .85, .55),), shape='mote', glow=4., seed=5)
    S.cam(lambda t: (lambda u: dict(eye=q(*mix((-2.75, 1.10, .95), (-2.05, 1.16, .80), u)), at=q(*mix((.9, .84, .02), (.9, .95, .08), u)), fov=mix(43, 41, u), focus=curve([(0, 5.8), (.7, 5.8), (1.3, 8.0), (3.4, 6.7)], t), fstop=1.1))(ss(-.6, 4.2, t)))
# ------------------------------------------------------------------------------------------------ Mirrormere
MY = 2.            # the lake
def mirror(S, key='mirror', deep=(.012, .055, .065), rough=.0, bump=.02, refl=.30, foam=None, rings=None):
    """still water that gives the world back. foam(N, x, z, T) and rings(N, x, z, T) -> numbers from 0"""
    def b(N):
        P = N('ShaderNodeNewGeometry').outputs['Position']; c = N('ShaderNodeValue'); c.name = 'clock'; T = lambda k: N.math('MULTIPLY', c.outputs[0], k); q = N.xyz(P); x, z = q[0], N.math('MULTIPLY', q[1], -1.); h = N.math('ADD', N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(.25), T(.15), 0.)), .7, 3., .5, w=T(.2)), .7), N.math('MULTIPLY', N.noise(N.vmath('ADD', P, N.vec(T(-.2), T(.3), 0.)), 2.6, 2., .5, w=T(.4)), .2)); fo = foam(N, x, z, T, P) if foam else None
        nb = N('ShaderNodeBump', 0, Strength=bump, Distance=.35, Height=h)
        if rings: nb = N('ShaderNodeBump', 0, Strength=1., Distance=1., Height=rings(N, x, z, T), Normal=nb)
        base = N.mix(fo, deep, (.90, .95, .95)) if foam else deep; d = N('ShaderNodeBsdfPrincipled', 0, Base_Color=base, Roughness=.6, Specular_IOR_Level=.0, Normal=nb, Emission_Color=base, Emission_Strength=.12); fr = N('ShaderNodeFresnel', 0, IOR=1.36, Normal=nb); f = N.math('ADD', refl, N.math('MULTIPLY', fr, 1 - refl), clamp=True)
        if foam: f = N.math('MULTIPLY', f, N.math('SUBTRACT', 1., N.math('MULTIPLY', fo, .92)))
        g = N('ShaderNodeBsdfGlossy', 0, Color=(.95, .97, .98), Roughness=N.math('ADD', rough, N.math('MULTIPLY', N.step(.56, .72, N.noise(N.vmath('MULTIPLY', P, (.012, .05, 0)), 1., 2.)), .05)), Normal=nb); return N('ShaderNodeMixShader', 0, i0=f, i1=d, i2=g)
    m = S.mat((key, S.name), b); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t + 3); return m
def mere(S, which='mirrormere', keep=None, drop=(), forest=1., **k):
    L = S.level(which, drop=['pip', 'foe', 'npc', 'chest', *drop], keep=keep, forest=forest); S.sky('mist', **k); return L
def ghost(o, camera=True, glossy=True): o.visible_camera = camera; o.visible_glossy = glossy; o.visible_shadow = o.visible_diffuse = camera
def fade(S, objs, f):
    """these objects melt into the bright air behind them: f(t) = how much of them is left (sky colour, not see-through: clean at few samples)"""
    k = S.k; b = bv(S.sundir)
    def air(N):
        v = N.vmath('SCALE', N('ShaderNodeNewGeometry').outputs['Incoming'], Scale=-1.); z = N.xyz(v)[2]; c = N.mix(N.step(0, .30, z), k['hor'], k['mid']); c = N.mix(N.step(.10, .85, z), c, k['top']); sd = N.math('MAXIMUM', N.vmath('DOT_PRODUCT', v, b, 1), 0); hz = N.mix(N.math('POWER', sd, 6.), k['haze'], k['hazes']); c = N.mix(N.math('MULTIPLY', N.step(.16, -.01, z), .85), c, hz)
        g = N.math('ADD', N.math('MULTIPLY', N.math('POWER', sd, 9.), .22 * k['glowk']), N.math('MULTIPLY', N.math('POWER', sd, 160.), 1.1 * k['glowk'])); c = N.mix(1., c, N.vmath('SCALE', N.vec(*k['glow']), Scale=g), 'ADD'); return N('ShaderNodeEmission', 0, Color=c, Strength=k['sky'] * .90)
    for o in objs:
        for i, m in enumerate(o.data.materials):
            m = m.copy(); o.data.materials[i] = m; t = m.node_tree; N = Nodes(t); out = [n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'][0]; s_ = out.inputs[0].links[0].from_socket; v = N('ShaderNodeValue'); t.links.new(N('ShaderNodeMixShader', 0, i0=v.outputs[0], i1=air(N), i2=s_), out.inputs[0]); S.each(v.outputs[0], f)
def carve(S, L, x0, x1, z0, z1, y0=2.02, skip=()):
    """cuts everything of the ground inside the box out of the level and gives it back as its own objects (the belfry's island)"""
    R = []
    for n, o in list(L.objs.items()):
        me = o.data; nv = len(me.vertices); nl = len(me.loops)
        if o in skip: continue
        if nl == 0 or nv == 0:                                                            # copies on points: shrink those inside
            a = me.attributes.get('scl')
            if a is None or not nv: continue
            v = np.empty(nv * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); q = np.empty(nv * 3, 'f4'); a.data.foreach_get('vector', q); q = q.reshape(-1, 3); q[(v[:, 0] > x0) & (v[:, 0] < x1) & (-v[:, 1] > z0) & (-v[:, 1] < z1)] = 1e-4; a.data.foreach_set('vector', q.ravel()); continue
        if 'fall' in n or 'hills' in n or 'water' in n: continue
        v = np.empty(nv * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', t); t = t.reshape(-1, 3); c = v[t].mean(1); k = (c[:, 0] > x0) & (c[:, 0] < x1) & (-c[:, 1] > z0) & (-c[:, 1] < z1) & (v[t][:, :, 2].max(1) > y0)
        if not k.any() or k.all(): (R.append(o) if k.any() else None); continue
        import bmesh; o2 = o.copy(); o2.data = me.copy(); S.root.objects.link(o2)
        for q, w in ((o, k), (o2, ~k)): bm = bmesh.new(); bm.from_mesh(q.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(w)[0]], context='FACES'); bm.to_mesh(q.data); bm.free()
        R.append(o2)
    return R
def shift(dy): M = np.eye(4); M[1, 3] = dy; return M
def raft(S, path, faces=None, clip='idle', look=None, **k):
    Actor(S, 'raft', [(-9, 'idle', 0, 1)], lambda t: path(t) @ TRS((0, -.22, 0), 0, 0, 0, 1.12)); return Actor(S, 'pip', [(-9, clip, 0, .8)] if isinstance(clip, str) else clip, lambda t: path(t) @ TRS((-.12, .40, -.05)), faces=faces, extra=look, **k)
def d1(S):
    L = mere(S, sun=(.42, .135, .90), suni=3.4, size=2.6, hazed=115, haze0=34, hazeh=30, haze=(.50, .60, .70), hazes=(1.25, .84, .58), sunc=(1., .66, .42), glowk=1.3, glow=(1., .62, .36), disc=3.); T0 = [o for n, o in L.objs.items() if n[:3] in ('028', '029')]
    L2 = S.level('mirrormere_whole', keep=lambda m: m['tris'] in (1532, 698, 236) and 60 < m['P'][:, 0].mean() < 80, drop=['pip', 'foe', 'npc', 'chest'], forest=0, grass=0, water=False); print('# whole', list(L2.objs))
    for o in T0: ghost(o, True, False)
    for o in L2.objs.values(): ghost(o, False, True)
    left = lambda t: 1 - float(ss(1.3, 3.3, t)) * .38; fade(S, T0, left)
    cut_water(S, L, lambda c: (c[:, 1] < 2.05)); X = np.concatenate([np.arange(18, 236, 6.)]); Z = np.concatenate([np.arange(14, 226, 6.)])
    rp = lambda t: np.array([50.6 + .75 * t, MY, 60.5 + .55 * t])
    def rings(N, x, z, T): p = rp(1.7); dx, dz = N.math('SUBTRACT', x, float(p[0])), N.math('SUBTRACT', z, float(p[2])); r = N.math('SQRT', N.math('ADD', N.math('MULTIPLY', dx, dx), N.math('MULTIPLY', dz, dz))); return N.math('MULTIPLY', N.math('SINE', N.math('SUBTRACT', N.math('MULTIPLY', r, 3.2), T(4.2))), N.math('MULTIPLY', .006, N.math('EXPONENT', N.math('MULTIPLY', r, -.16))))
    sheet(S, 'mere', X, Z, lambda x, z, t: 0 * x, mirror(S, bump=.012, rings=rings), y=MY)
    raft(S, lambda t: TRS(rp(t) + [0, .015 * math.sin(1.3 * t), 0], .42, .008 * math.sin(1.1 * t), .012 * math.sin(.9 * t + 1)), look=lambda n, t: TRS((0, 0, 0), .10 * math.sin(.8 * t), -.12, 0) if n == 'body/head' else None)
    R = np.random.default_rng(4); n = 16; p0 = np.stack([R.uniform(25, 120, n), MY + R.uniform(1.2, 3.5, n), R.uniform(84, 150, n)], 1); puffs(S, 'mist', lambda t: p0 + np.array([.9, 0, .1]) * t, lambda t: np.linspace(3.5, 6., n), (.86, .80, .78), .42, asp=4., nscale=.09)
    q0 = np.array([[58., 5, 117], [70, 9, 120], [79, 6, 118], [66, 14, 122], [74, 16, 122], [72, 22, 122], [68, 5, 121], [76, 11, 120]]); puffs(S, 'veil', lambda t: q0 + np.array([1.5, .15, 0]) * t, lambda t: np.array([7., 8, 7, 7, 7, 6, 7, 7]), (.90, .84, .80), .8, f=lambda t: float(ss(.6, 3.0, t)), asp=2.2, nscale=.08)
    birds(S, center=(95, 30, 160), r=16, n=7, speed=.25, col=(.20, .20, .24), size=.9)
    S.cam(lambda t: dict(eye=mix((41.0, 6.6, 38.5), (43.4, 5.6, 41.5), curve([(-.6, 0.), (4.6, 1.)], t)), at=mix((68.0, .3, 133), (69.0, 1.0, 133), t / 3.4), fov=69, focus=27., fstop=1.6))
def rain(S, name, src, v, t0, y, w=.03, stretch=.045, g=9.8, col=(.88, .96, 1.), life=9.):
    """falling water: thin splinters drawn out along their own speed; y(t) = the lake where they end"""
    n = len(src); src, v, t0 = np.asarray(src, 'f8'), np.asarray(v, 'f8'), np.asarray(t0, 'f8'); T = (np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3], [0, 2, 1]])[None] + np.arange(n)[:, None, None] * 4).reshape(-1, 3); R = np.random.default_rng(1); W = w * R.uniform(.5, 1.6, n)
    def f(t):
        u = t - t0; q = np.maximum(u, 0)[:, None]; p = src + v * q; p[:, 1] -= .5 * g * q[:, 0] ** 2; V = v.copy(); V[:, 1] -= g * q[:, 0]; ok = (u > 0) & (p[:, 1] > y) & (u < life); s_ = np.where(ok, 1., 0.)[:, None]; sp = np.linalg.norm(V, axis=1)[:, None]; d = V / np.maximum(sp, 1e-6); a = np.cross(d, [.3, .2, .9]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(d, a); k = W[:, None] * s_; L_ = (sp * stretch + W[:, None]) * s_; p = np.where(ok[:, None], p, src[:1] * 0 + [71., -40., 133.])
        return np.stack([p + a * k, p - a * k * .5 + b * k * .87, p - a * k * .5 - b * k * .87, p - d * L_ * 2], 1).reshape(-1, 3)
    return deform(S, name, f, T, [S.plain(col, rough=.3, emit=.20, leaf=.3)])
def d2(S):
    HB, HA, HE = 0., hit(S, 60.03), hit(S, 60.83); C = np.array([71., MY, 133.])
    L = mere(S, 'mirrormere_whole', sun=(.300, .26, .93), suni=8.5, size=1.2, hazed=230, haze0=48, hazeh=24, haze=(.30, .42, .56), hazes=(1.35, .84, .50), sunc=(1., .68, .40), glowk=2.1, glow=(1., .58, .28), disc=14., top=(.07, .16, .34), mid=(.24, .36, .52), hor=(.95, .68, .48), sky=.72); T0 = [o for n, o in L.objs.items() if n[:3] in ('028', '029', '030', '087', '088', '089')]; bell = [o for n, o in L.objs.items() if n[:3] == '030'][0]
    isl = [o for o in carve(S, L, 60, 83, 122, 143.5, skip=T0)]; stones = [o for n, o in L.objs.items() if n[:3] == '031']
    e = [(-.5, -36.), (.42, -35.2), (.85, -27.), (1.7, -7.4), (HA, .22), (HA + .32, -.10), (HA + .7, 0.), (9, 0.)]
    up = lambda t: curve(e, t)
    for o in T0 + isl:
        if o is not bell: S.move(o, lambda t: shift(up(t)), scale=False)
    pv = np.array([70.96, 26.2, 133.]); sw = lambda t: .55 * math.sin(5.2 * t) * (.45 + .55 * ss(HA - .3, HA, t)) * math.exp(-max(0, t - HA) * .3); S.move(bell, lambda t: shift(up(t)) @ TRS(pv) @ TRS((0, 0, 0), 0, sw(t)) @ TRS(-pv), scale=False)
    cut_water(S, L, lambda c: (c[:, 1] < 2.05)); ev = [(-.02, 13., .10, 1.1, 5), (.48, 17., .95, 2.6, 2), (HA - .06, 23., 2.6, 4.0, 2)]      # rings: born, speed, height, length, how many crests
    vel = lambda t: max(0., (up(t + .04) - up(t - .04)) / .08) / 24.
    def h(x, z, t):
        r = np.hypot(x - C[0], z - C[2]); a = np.arctan2(z - C[2], x - C[0]); y = 2.4 * vel(t + .05) * np.exp(-(r / 11.5) ** 2) * (1 + .25 * np.sin(5 * a + 3 * t)) + (.35 * np.exp(-((r - 9) / 5.) ** 2) * np.sin(2.3 * x + 9 * t) * np.cos(2.1 * z - 8 * t)) * min(1, vel(t) * 1.6 + .5 * poke(t, HA, .1, .5))
        for tb, c, A, wl, m in ev:
            if t < tb: continue
            R_ = 5. + c * (t - tb); q = (R_ - r) / wl; env = np.exp(-((q - m * .30) / (m * .52)) ** 2) * ss(0, 1.1 * wl, R_ + 1.2 * wl - r); y = y + A * env * (np.cos(q * 2 * np.pi * .62 - .3) * (.74 + .20 * np.sin(5 * a + 9 * tb) + .14 * np.sin(11 * a + 2 * t)) + .22 * np.sin(1.5 * x + 1.1 * z + 5 * t) * np.cos(1.3 * z - .8 * x + 4 * t) + .13 * np.sin(3.1 * x - 2.3 * z - 7 * t)) * np.minimum(1.3, (12. / np.maximum(r, 4.)) ** .42)
        return y + .035 * np.sin(.6 * x + 1.4 * t) * np.cos(.5 * z - 1.1 * t)
    def foam(N, x, z, T, P):
        dx, dz = N.math('SUBTRACT', x, float(C[0])), N.math('SUBTRACT', z, float(C[2])); r = N.math('SQRT', N.math('ADD', N.math('MULTIPLY', dx, dx), N.math('MULTIPLY', dz, dz))); br = N.noise(P, .9, 5., .65, w=T(1.2)); V = [N('ShaderNodeValue') for _ in range(6)]; [setattr(v, 'name', 'f%d' % i) for i, v in enumerate(V)]
        disk = N.math('MULTIPLY', N.step(3., -4., N.math('SUBTRACT', r, V[0].outputs[0])), V[1].outputs[0]); crest = N.math('MULTIPLY', N.step(2.6, .2, N.math('ABSOLUTE', N.math('SUBTRACT', r, V[2].outputs[0]))), V[3].outputs[0]); c2_ = N.math('MULTIPLY', N.step(1.7, .1, N.math('ABSOLUTE', N.math('SUBTRACT', r, V[4].outputs[0]))), V[5].outputs[0]); return N.math('MULTIPLY', N.math('MAXIMUM', N.math('MAXIMUM', disk, crest), c2_), N.step(.36, .56, br), clamp=True)
    m = mirror(S, 'boil', bump=.06, foam=foam, refl=.16, deep=(.02, .085, .10)); V = m.node_tree.nodes; S.each(V['f0'].outputs[0], lambda t: 7. + 9. * ss(.4, HA, t) + 5. * max(0, t - HA)); S.each(V['f1'].outputs[0], lambda t: float(ss(.30, .75, t)) * .95); S.each(V['f2'].outputs[0], lambda t: 5. + 23. * max(0, t - HA + .06) - 1.6); S.each(V['f4'].outputs[0], lambda t: 5. + 17. * max(0, t - .48) - 1.0); S.each(V['f5'].outputs[0], lambda t: float(ss(.55, .8, t) * (1 - ss(1.9, 3.0, t))) * .75); S.each(V['f3'].outputs[0], lambda t: float(ss(HA - .05, HA + .1, t)) * .8)
    X = np.concatenate([np.arange(20, 40, 3.), np.arange(40, 100, .55), np.arange(100, 170, 3.)]); Z = np.concatenate([np.arange(16, 62, 3.), np.arange(62, 160, .55), np.arange(160, 224, 3.)]); sheet(S, 'mere', X, Z, h, m, y=MY)
    # the raft and the small captain
    rb = np.array([62.9, MY, 95.6]); hh = lambda p, t: float(h(np.array(p[0]), np.array(p[2]), t)); d = np.array([.27, 0, .96])
    def rp(t): y = hh(rb, t); s1 = (hh(rb + d * 1.2, t) - hh(rb - d * 1.2, t)) / 2.4; s2 = (hh(rb + [.96 * 1.2, 0, -.27 * 1.2], t) - hh(rb - [.96 * 1.2, 0, -.27 * 1.2], t)) / 2.4; return TRS(rb + [0, y, 0] - d * .9 * ss(HA, S.T + .3, t), .27, -math.atan(s1), math.atan(s2))
    raft(S, rp, look=lambda n, t: TRS((0, 0, 0), 0, -.42 * float(ss(.5, 2.3, t)), 0) if n == 'body/head' else None)
    # water that the tower carries up and lets go: from the eaves, the bell floor, the sill, the island
    R = np.random.default_rng(8); hf = 4.95
    def edge(n, half, y, t0, t1, lift=.45, out=1.2, name='r', w=.036):
        t = t0 + (t1 - t0) * R.random(n) ** 1.6; s = R.integers(0, 4, n); u = R.uniform(-1, 1, n); hx, hz = np.broadcast_to(half, 2); nx = np.where(s == 0, 1, np.where(s == 1, -1, 0)); nz = np.where(s == 2, 1, np.where(s == 3, -1, 0)); x = np.where(nx != 0, nx * hx, u * hx); z = np.where(nz != 0, nz * hz, u * hz); clump = np.sin(u * 23 + s) * .5 + .5; keep = R.random(n) < .12 + .88 * clump ** 2; Y = np.array([up(a) for a in t]) + y; keep &= Y > MY + .3; vy = np.array([(up(a + .02) - up(a - .02)) / .04 for a in t]) * lift; k = R.uniform(.3, 1.4, n) * out
        q = keep; rain(S, name, stretch=.10, src=np.stack([C[0] + x, Y, C[2] + z], 1)[q], v=np.stack([nx * k + R.normal(0, .25, n), vy + R.uniform(-.3, .6, n), nz * k + R.normal(0, .25, n)], 1)[q], t0=t[q], y=MY, w=w)
    edge(12000, 5.3, 27.6, .55, 3.4, name='eaves'); edge(8000, 5.1, 21.0, .9, 3.4, name='bellfloor'); edge(6000, 5.0, 12.5, 1.3, 3.4, name='sill', out=.8); edge(9000, 9.6, 3.4, HA - .55, 3.5, name='isle', out=1.8, lift=.3)
    n = 7000; a = R.uniform(0, 6.283, n); t = .45 + (HA - .40) * R.random(n); k = np.array([vel(q) for q in t]); r = R.uniform(5.2, 8., n); rain(S, 'boilspray', C + np.stack([np.cos(a) * r, 0 * a + .4, np.sin(a) * r], 1), np.stack([np.cos(a) * R.uniform(1, 5, n), (3. + R.gamma(3, 2.2, n)) * (.4 + .7 * k), np.sin(a) * R.uniform(1, 5, n)], 1), t, MY, w=.05)
    n = 8000; a = R.uniform(0, 6.283, n); rain(S, 'crown', C + np.stack([np.cos(a) * 10.5, 0 * a + .3, np.sin(a) * 10.5], 1), np.stack([np.cos(a) * R.uniform(3, 11, n), R.gamma(3.4, 3.0, n), np.sin(a) * R.uniform(3, 11, n)], 1), HA - .05 + R.uniform(0, .14, n), MY, w=.06)
    q = np.random.default_rng(3); nn = 22; aa = q.uniform(0, 6.283, nn); w_ = q.uniform(.6, 1.2, nn); puffs(S, 'breath', lambda t: C + np.stack([np.cos(aa) * (7 + 5 * ss(.4, HA, t) + 13 * w_ * (1 - math.exp(-max(0, t - HA) * 1.6))), 1.2 + 2.6 * w_ * ss(.4, HA + .4, t), np.sin(aa) * (7 + 5 * ss(.4, HA, t) + 13 * w_ * (1 - math.exp(-max(0, t - HA) * 1.6)))], 1), lambda t: (2.6 + 1.6 * ss(.4, HA, t) + 2.4 * ss(HA, HA + .6, t)) * w_, (.95, .90, .86), .62, f=lambda t: float(ss(.35, .9, t)), asp=1.7, nscale=.30)
    n = 14; p0 = np.stack([q.uniform(20, 120, n), MY + q.uniform(1., 3., n), q.uniform(105, 165, n)], 1); puffs(S, 'mist', lambda t: p0 + (p0 - C) * .06 * ss(0, 3, t), lambda t: np.linspace(3.5, 6., n), (.88, .82, .78), .40, asp=4., nscale=.09, f=lambda t: 1 - .75 * float(ss(.2, 2.6, t)))
    S.glint((70.96, 37.2, 133), 4.5, k=10., f=lambda t: poke(t, HA + .05, .12, .22))
    sh = lambda t: np.array([math.sin(41 * t), math.sin(53 * t + 1), 0]) * (.05 * vel(t) + .16 * poke(t, HA, .05, .22) + .02 * poke(t, .02, .05, .2))
    def cam(t): e = np.array([50.9, 0, 73.6]) - np.array([.27, 0, .96]) * 2.2 * ss(.3, 3.4, t); y = MY + 1.15 + .85 * hh(e, t) + .5 * ss(.5, 3.2, t); return dict(eye=(e[0], y, e[2]) + sh(t), at=curve([(-.3, (74.5, 7.0, 133)), (.35, (74.5, 7.6, 133)), (1.8, (74., 15.0, 133)), (HA + .1, (73.6, 16.7, 133)), (4, (73.4, 17.0, 133))], t) + sh(t) * 4, fov=mix(69, 74, ss(.6, 2.8, t)), focus=26., fstop=4., roll=.0)
    S.cam(cam)
def d3(S):
    L = mere(S, 'mirrormere_whole', sun=(.66, .24, -.60), suni=5.4, size=1.2, hazed=95, haze0=22, hazeh=32, haze=(.50, .60, .70), hazes=(1.3, .88, .60), sunc=(1., .70, .44), glowk=1.4, glow=(1., .62, .34), disc=8.); S.clouds(az=(0, 120), n=12)
    top = 2.66; St = [np.array(p, 'f8') for p in ((46.7, MY + .42, 170.6), (48.98, top, 166.), (50.98, top, 161.97), (52.98, top, 158.01), (54.98, top, 154.05), (56.98, top, 150.0), (60.0, top, 146.0), (64.2, 3.5, 141.4))]
    F = [hit(S, q) for q in (60.62, 61.15, 61.68, 62.31, 62.84, 63.37, 63.90, 64.43)]                                                    # his feet meet a stone
    Actor(S, 'raft', [(-9, 'idle', 0, 1)], lambda t: TRS((46.6 - .5 * ss(-.2, 1.5, t), MY - .22 - .10 * poke(t, F[0], .05, .4), 170.7 + .9 * ss(-.2, 1.5, t)), .5 + .15 * ss(-.2, 2, t), .08 * poke(t, F[0], .05, .5), 0, 1.12), hide=('pole',))
    d = np.array([.48, 0, -.877]); gr = .09
    def pip(t):
        i = int(np.clip(np.searchsorted(F, t, 'right') - 1, 0, len(F) - 2)); a, b = F[i], F[i + 1]; u = np.clip((t - a - gr) / (b - a - gr), 0, 1); v = np.clip((t - a) / gr, 0, 1) if t < a + gr else 1; p0, p1 = St[i] - d * .35, St[i + 1] - d * .35; run = d * .7 * ss(0, 1, np.clip((t - a) / gr, 0, 1)); s0 = p0 + run * [1, 0, 1]; p = s0 + (p1 - s0) * u; T_ = b - a - gr; hgt = 9.8 * .55 * T_ ** 2 / 8; p[1] = mix(St[i][1], St[i + 1][1], u) + 4 * hgt * u * (1 - u) - .10 * (1 - abs(2 * v - 1)) * (u <= 0); q = yaw_of(St[i + 1] - St[i]); q0 = yaw_of(St[i] - St[i - 1]) if i else q; return TRS(p, mix(q0, q, ss(0, .25, u)), .16 - .30 * u)
    TL = [(-9, 'run', 0, 1)]
    for i in range(len(F) - 1): TL += [(F[i] - .02, 'run', .30 * (i % 2) * 2, 1.5), (F[i] + gr, 'jump', .10, .62 / max(F[i + 1] - F[i] - gr, .1) * .9)]
    Pi = Actor(S, 'pip', TL, pip, faces=[(-9, 'happy'), (F[2] + .1, 'determined'), (F[4], 'happy')], blendt=.09)
    cut_water(S, L, lambda c: (c[:, 1] < 2.05)); wk = np.array([-.894, 0, -.447]); sk = lambda t: np.array([51.98, MY, 160.]) + wk * 5.0 * (t - .5 * (F[2] + F[3]) - .04)
    def ripples(x, z, t):
        y = 0 * x
        for i, f in enumerate(F):
            if 0 < t - f < 1.6: r = np.hypot(x - St[i][0], z - St[i][2]); R_ = 1.1 + 3.4 * (t - f); y = y + .11 * math.exp(-(t - f) * 1.6) * np.exp(-((r - R_) / .55) ** 2) * np.cos((r - R_) * 5.5)
        p = sk(t); w = wk; lz = (x - p[0]) * w[0] + (z - p[2]) * w[2]; lx = np.abs((x - p[0]) * w[2] - (z - p[2]) * w[0]); b = np.maximum(-lz + .7, 0); y = y + .07 * np.exp(-((lx - .5 - .42 * b) / .22) ** 2) * np.exp(-b / 4.5) * (lz < .8)
        return y + .02 * np.sin(.9 * x + 1.4 * t) * np.cos(.8 * z - 1.1 * t)
    X = np.concatenate([np.arange(20, 40, 2.), np.arange(40, 68, .16), np.arange(68, 172, 4.)]); Z = np.concatenate([np.arange(16, 138, 4.), np.arange(138, 178, .16), np.arange(178, 224, 4.)]); sheet(S, 'mere', X, Z, ripples, mirror(S, 'lake', bump=.035, refl=.24), y=MY)
    Actor(S, 'pondskater', [(-9, 'walk', 0, 1.6)], lambda t: TRS(sk(t) + [0, .02, 0], yaw_of(wk) + .08 * math.sin(2 * t), 0, .05 * math.sin(3 * t), 1.0), rough=.4)
    R = np.random.default_rng(6); S0, V0, T_ = [], [], []
    for i, f in enumerate(F[:-1]):
        n = 420; a = R.uniform(0, 6.283, n); S0.append(St[i] + np.stack([np.cos(a) * 1.05, 0 * a - .5, np.sin(a) * 1.05], 1)); V0.append(np.stack([np.cos(a) * R.uniform(.6, 2.6, n), R.gamma(3, .75, n), np.sin(a) * R.uniform(.6, 2.6, n)], 1)); T_.append(f + R.uniform(-.01, .05, n))
    rain(S, 'steps', np.concatenate(S0), np.concatenate(V0), np.concatenate(T_), MY, w=.018, stretch=.03)
    n = 12; q = np.random.default_rng(3); p0 = np.stack([q.uniform(55, 130, n), MY + q.uniform(1., 3., n), q.uniform(90, 140, n)], 1); puffs(S, 'mist', lambda t: p0 + np.array([.8, 0, 0]) * t, lambda t: np.linspace(3., 5.5, 12), (.90, .82, .76), .42, asp=4., nscale=.09)
    n = 900; te = R.uniform(-1.5, 3.4, n); s = R.integers(0, 4, n); u = R.uniform(-1, 1, n) * 5.2; k = np.where(s % 2, 5.2, -5.2); rain(S, 'drip', np.stack([71 + np.where(s < 2, k, u), np.full(n, 29.5), 133 + np.where(s < 2, u, k)], 1), np.stack([R.normal(0, .4, n), 0 * u, R.normal(0, .4, n)], 1), te, 3.5, w=.05)
    pc = lambda t: np.mean([pip(t + k)[:3, 3] for k in np.linspace(-.16, .16, 9)], 0)
    def cam(t):
        c = pc(t); u = t / S.T; side = np.array([-.877, 0, -.48]); q = St[1] + d * (7.6 + 5.0 * u) + side * (4.6 + 2.5 * math.exp(-((t - 1.55) / .7) ** 2)); lk = ss(1.7, 3.4, t); return dict(eye=(q[0], MY + 1.25 + .55 * math.exp(-((t - 1.5) / .7) ** 2) + .05 * math.sin(2.1 * t), q[2]), at=c + d * mix(.3, 2.3, lk) + np.array([.6, 0, -1.6]) * lk + [0, mix(1.05, 6.4, ss(1.75, 3.6, t)) + .42 * math.exp(-((t - 1.25) / .65) ** 2), 0], fov=mix(64, 79, ss(.3, 2.6, t)), focus=max(3.2, np.linalg.norm(c + [0, 1.2, 0] - [q[0], MY + 1.4, q[2]])), fstop=3.5, roll=3. * math.sin(math.pi * np.clip((t - .7) / 1.8, 0, 1)))
    S.cam(cam)
SHOT = {'c1': (c1, 'cove'), 'c2': (c2, 'cove'), 'c3': (c3, 'cove'), 'c4': (c4, 'cove'), 'd1': (d1, 'mist'), 'd2': (d2, 'mist'), 'd3': (d3, 'mist')}
if __name__ == '__main__': run(SHOT)
