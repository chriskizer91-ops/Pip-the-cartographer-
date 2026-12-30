"""Scenery the game has only as flat pictures, made real: clouds, far mountains, leaves in the wind, motes, birds, smoke, beams."""
import bpy, numpy as np
from filmkit import *
def ico(n=2):
    p = (1 + 5 ** .5) / 2; V = np.array([[-1, p, 0], [1, p, 0], [-1, -p, 0], [1, -p, 0], [0, -1, p], [0, 1, p], [0, -1, -p], [0, 1, -p], [p, 0, -1], [p, 0, 1], [-p, 0, -1], [-p, 0, 1]], 'f8'); V /= np.linalg.norm(V[0])
    F = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    for _ in range(n):
        E = {}; V = list(V); G = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in E: E[k] = len(V); q = V[a] + V[b]; V.append(q / np.linalg.norm(q))
            return E[k]
        for a, b, c in F: x, y, z = m(a, b), m(b, c), m(c, a); G += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
        F = np.array(G); V = np.array(V)
    return np.asarray(V), F
def fbm(x, y, o=5, seed=0, ridge=False):
    """smooth value noise, a few octaves"""
    r = np.random.default_rng(seed); t = r.random((256, 256)); out = 0; a = .5; w = 0
    for k in range(o):
        X, Y = x * 2 ** k + 17.3 * k, y * 2 ** k + 9.1 * k; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); u, v = X - i, Y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); q = lambda p, l: t[(j + l) % 256, (i + p) % 256]
        n = (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v; out = out + a * ((1 - abs(2 * n - 1)) ** 2 if ridge else n); w += a; a *= .5
    return out / w
def clouds(S, n=26, r=(520, 1500), y=(170, 420), size=(45, 120), seed=2, az=None, col=(.95, .93, .93), thin=.18, drift=(1.2, 0, .3), glow=.10):
    """big faceted clouds that the sun really lights. az = (from, to) in degrees keeps them in one part of the sky (0 = north, 90 = east)"""
    R = np.random.default_rng(seed); V, F = ico(2); L = []
    def b(N): c = N('ShaderNodeBsdfDiffuse', 0, Color=col); t = N('ShaderNodeBsdfTranslucent', 0, Color=col); m = N('ShaderNodeMixShader', 0, i0=.32, i1=c, i2=t); return N('ShaderNodeAddShader', 0, i0=m, i1=N('ShaderNodeEmission', 0, Color=mix(S.k['haze'], S.k['mid'], .5), Strength=glow))
    m = S.mat(('cloud', col, thin, glow), b, thin)
    for v in range(5):
        P, T, k = [], [], 0; W = R.uniform(1.6, 2.6)
        for i in range(R.integers(9, 15)):
            x = R.normal() * W * .55; h = max(0, 1.05 - abs(x) / W) * R.uniform(.3, 1.); c = np.array([x, h * .62, R.normal() * .45]); s = (.34 + .55 * h) * R.uniform(.7, 1.15); q = V * (1 + .16 * (R.random((len(V), 1)) - .5) * 2) * s * [1.25, .92, 1.05] + c; q[:, 1] = np.where(q[:, 1] < -.05, -.05 + (q[:, 1] + .05) * .12, q[:, 1]); P.append(q); T.append(F + k); k += len(V)
        L.append(S.mesh('cloud', np.concatenate(P), np.concatenate(T), [m], link=False))
    a = np.radians(R.uniform(*(az or (0, 360)), n)); d = R.uniform(*r, n); p = np.stack([np.sin(a) * d, R.uniform(*y, n) * (.6 + .4 * d / r[1]), -np.cos(a) * d], 1); o = S.scatter('clouds', L, p, yaw=-a + R.normal(0, .3, n), scale=R.uniform(*size, n) * (.5 + .5 * d / r[1]), idx=R.integers(0, 5, n))
    S.move(o, lambda t: TRS(np.array(drift) * t)); o.visible_shadow = False; return o
def peaks(S, center=(90, 0, 100), base=0., r0=230, r1=2600, high=420, seed=5, snow=.55, low=(.10, .20, .07), rock=(.20, .21, .27), white=(.86, .90, .98), glint=True, thin=.42, north=True, n=420, m=46):
    """rolling lowland that rises to snowy mountains all round, and in the north the far peak with the glint on it"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); q = np.linspace(0, 1, m) ** 1.7; r = r0 + (r1 - r0) * q; A, R_ = np.meshgrid(a, r); g = np.random.default_rng(seed); A = A + g.normal(0, .25 * 2 * np.pi / n, A.shape); X, Z = np.sin(A) * R_, -np.cos(A) * R_
    f = ss(r0 + 60, r1 * .72, R_); h = fbm(X / 620 + 40, Z / 620 + 40, 5, seed, True) ** 1.6 * high * f + fbm(X / 210 + 9, Z / 210 + 9, 4, seed + 1) * (18 + 60 * f) - 14; h *= 1 - .35 * ss(.9, 1, q)[:, None]
    if north: d = np.hypot(X - 60, Z + 1750); k = np.clip(1 - d / 620, 0, 1); h = np.maximum(h, (k ** 1.35) * high * 2.35 * (.86 + .28 * fbm(X / 150, Z / 150, 4, 3, True)))
    P = np.stack([X + center[0], h + base, Z + center[2]], -1).reshape(-1, 3); i = np.arange(n * m).reshape(m, n); j = np.roll(i, -1, 1); T = np.concatenate([np.stack([i[:-1], i[1:], j[:-1]], -1).reshape(-1, 3), np.stack([j[:-1], i[1:], j[1:]], -1).reshape(-1, 3)])
    hh = (P[:, 1] - base) / high; sn = ss(snow - .12, snow + .12, hh + .22 * (fbm(P[:, 0] / 90, P[:, 2] / 90, 3, 8) - .5)); gr = ss(.34, .16, hh); c = mix(np.tile(rock, (len(P), 1)), np.array(low), gr[:, None]); c = mix(c, np.array(white), sn[:, None]); c = c * (.85 + .3 * g.random((len(P), 1)))
    def b(N): return N('ShaderNodeBsdfDiffuse', 0, Color=N.attr('color', 'Color'))
    o = S.mesh('peaks', P, T, [S.mat(('peaks', thin), b, thin)], col=c); i = int(np.argmax(np.where(np.hypot(P[:, 0] - center[0] - 60, P[:, 2] - center[2] + 1750) < 200, P[:, 1], -1e9))); S.peak = P[i].copy()
    if glint and north: S.glint(S.peak + [0, 6, 0], 60)
    return o
def _glint(S, p, size=10., col=(1., .86, .55), k=14., f=None):
    """a four-pointed star of light that always faces the camera; f(t) = how bright"""
    P, T, U = [], [], []
    for a, L, w in ((0, 1., .035), (np.pi / 2, 1.5, .035), (np.pi / 4, .4, .03), (-np.pi / 4, .4, .03)): d = np.array([np.cos(a), np.sin(a)]); e = np.array([-d[1], d[0]]); i = len(P); P += [d * L, e * w, -d * L, -e * w]; T += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    P = np.array(P) * size; P = np.column_stack([P, np.zeros(len(P))]); V, F = ico(1); T = np.concatenate([np.array(T), F + len(P)]); P = np.concatenate([P, V * size * .05]); m = S.light_mat(col, k); m = m.copy(); o = S.mesh('glint', P, T, [m], blender=True); o.location = bv(p); c = o.constraints.new('TRACK_TO'); c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'; S.later(lambda: setattr(c, 'target', S.camo)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    if f: s = [n for n in m.node_tree.nodes if n.type == 'EMISSION'][0].inputs['Strength']; S.each(s, lambda t: k * f(t))
    return o
Stage.glint = _glint; Stage.clouds = clouds; Stage.peaks = peaks
def _later(S, f): S.hooks.append(f)
Stage.later = _later
def drift(S, name, n, box, vel=(1., -.4, .3), size=.09, cols=((.80, .30, .05), (.85, .48, .08), (.65, .16, .04)), swirl=.6, spin=3., shape='leaf', glow=0., seed=1, leaf=.4, burst=None, objs=None, keep=None):
    """leaves, petals, motes, sparks: n small things moving through a box ((x0,y0,z0),(x1,y1,z1)) and wrapping round it.
    shape: leaf, petal, mote (tiny glowing facet), paper. burst(t, p0, seeds) -> positions replaces the drifting."""
    # keep(t, p) -> 0..1: how big each thing may be there (0 = a place that stays clear)
    R = np.random.default_rng(seed); lo, hi = np.array(box[0], 'f8'), np.array(box[1], 'f8'); p0 = lo + R.random((n, 3)) * (hi - lo); ph = R.random((n, 4)) * 6.283; sp = R.uniform(.6, 1.4, n); sz = size * R.uniform(.55, 1.35, n); vel = np.array(vel, 'f8')
    if shape == 'mote': V, F = ico(0); V = V * .5
    elif shape == 'paper': V = np.array([[-.5, 0, -.35], [.5, .05, -.35], [.5, -.05, .35], [-.5, .06, .35], [0, .09, 0]]); F = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])
    else: w = .33 if shape == 'leaf' else .45; V = np.array([[0, 0, -.6], [w, .1, -.1], [0, 0, .6], [-w, .1, -.1], [0, -.03, -.05]]); F = np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])
    nv = len(V); T = (F[None] + (np.arange(n) * nv)[:, None, None]).reshape(-1, 3); ci = R.integers(0, len(cols), n); col = np.repeat(np.array(cols)[ci] * R.uniform(.8, 1.2, (n, 1)), nv, 0)
    if glow:
        m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeEmission', 0, Color=N.attr('color', 'Color'), Strength=glow)); m.cycles.emission_sampling = 'NONE'
    else: m = S.vcol(rough=.6, leaf=leaf)
    N_ = S.sc.frame_end; import os; d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); f = f'{d}/{S.name}_{os.getpid()}_{name}.pc2'; Q = []
    for h in range(-2, 2 * N_ + 4):
        t = h / 2 / FPS
        if burst is not None: p = burst(t, p0, ph); s_ = 1.
        else: u = p0 + vel * t * sp[:, None] + swirl * np.stack([np.sin(t * 1.1 * sp + ph[:, 0]) + .4 * np.sin(2.7 * t + ph[:, 1]), .5 * np.sin(t * 1.7 * sp + ph[:, 1]), np.cos(t * .9 * sp + ph[:, 2])], 1) * .5; w = (u - lo) / (hi - lo); fr = w - np.floor(w); p = lo + fr * (hi - lo); s_ = np.clip(np.minimum(fr, 1 - fr).min(1) * 14, 0, 1)
        if isinstance(p, tuple): p, s_ = p
        if keep is not None: s_ = s_ * keep(t, p)
        a, b, c = spin * t * sp + ph[:, 0], spin * .7 * t * sp + ph[:, 1], ph[:, 2]; ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c); v = V[None] * (sz * s_)[:, None, None]; x, y, z = v[..., 0], v[..., 1], v[..., 2]
        y, z = ca[:, None] * y - sa[:, None] * z, sa[:, None] * y + ca[:, None] * z; x, z = cb[:, None] * x + sb[:, None] * z, -sb[:, None] * x + cb[:, None] * z; x, y = cc[:, None] * x - sc[:, None] * y, sc[:, None] * x + cc[:, None] * y; Q.append(bv(np.stack([x, y, z], -1).reshape(-1, 3) + np.repeat(p, nv, 0)).astype('<f4'))
    pc2(f, Q); o = S.mesh(name, Q[0], T, [m], col=col, blender=True); cache(S, o, f)
    if shape == 'mote': o.visible_shadow = o.visible_diffuse = False
    return o
def pc2(f, Q):
    with open(f, 'wb') as g:
        g.write(b'POINTCACHE2\0' + np.array([1, len(Q[0])], '<i4').tobytes() + np.array([-1., .5], '<f4').tobytes() + np.array([len(Q)], '<i4').tobytes())
        for v in Q: g.write(np.asarray(v, '<f4').tobytes())
def cache(S, o, f):
    md = o.modifiers.new('cache', 'MESH_CACHE'); md.cache_format = 'PC2'; md.filepath = f; md.frame_start = -2.; md.frame_scale = 2.; md.interpolation = 'LINEAR'; md.forward_axis = 'POS_Y'; md.up_axis = 'POS_Z'; md.deform_mode = 'OVERWRITE'; S.temp = getattr(S, 'temp', []) + [f]
def deform(S, name, f, T, mats, N=None, **k):
    """any mesh whose points are f(t) -> (n,3) game coordinates; T triangles; k as for Stage.mesh"""
    import os; d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); p = f'{d}/{S.name}_{os.getpid()}_{name}.pc2'; Q = [bv(f(h / 2 / FPS)).astype('<f4') for h in range(-2, 2 * S.sc.frame_end + 4)]; pc2(p, Q); o = S.mesh(name, Q[0], T, mats, blender=True, **k); cache(S, o, p); return o
def birds(S, n=9, center=(90, 60, 60), r=30., speed=.35, size=.9, col=(.05, .05, .07), seed=3):
    """a loose flock circling: simple two-winged silhouettes"""
    R = np.random.default_rng(seed); ph = R.random((n, 5)) * 6.283; V = np.array([[0, 0, .5], [0, 0, -.45], [1.1, 0, -.12], [-1.1, 0, -.12], [.5, .05, .12], [-.5, .05, .12]]); F = np.array([[0, 1, 4], [4, 1, 2], [0, 5, 1], [5, 3, 1]]); T = (F[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3); c = np.array(center, 'f8')
    def f(t):
        out = []
        for i in range(n): a = ph[i, 0] * .22 + speed * t; rr = r * (1 + .25 * np.sin(ph[i, 1])); p = c + [np.cos(a) * rr, 4 * np.sin(ph[i, 2] + .5 * t) + 6 * np.sin(ph[i, 3]), np.sin(a) * rr]; d = np.array([-np.sin(a), 0, np.cos(a)]) * np.sign(speed); s_ = np.array([d[2], 0, -d[0]]); fl = .55 * np.sin(9 * t + ph[i, 4]) * (.4 + .6 * (np.sin(.9 * t + ph[i, 1]) > -.2)); v = V.copy() * size; v[2:4, 1] += fl * size; v[4:, 1] += fl * .35 * size; out.append(p + v[:, :1] * s_ + v[:, 1:2] * [0, 1, 0] + v[:, 2:] * d)
        return np.concatenate(out)
    return deform(S, 'birds', f, T, [S.plain(col)])
def beam(S, a, b, r0, r1, col=(1, .8, .5), k=.25, n=5, seed=0):
    """a shaft of light between two points: crossed soft cards"""
    a, b = np.array(a, 'f8'), np.array(b, 'f8'); d = b - a; L = np.linalg.norm(d); d /= L; s_ = np.cross(d, [0, 1, 0]) if abs(d[1]) < .95 else np.array([1., 0, 0]); s_ /= np.linalg.norm(s_); u = np.cross(s_, d); P, T, U = [], [], []
    for i in range(n): w = np.pi * i / n; e = np.cos(w) * s_ + np.sin(w) * u; j = len(P); P += [a - e * r0, a + e * r0, b + e * r1, b - e * r1]; T += [[j, j + 1, j + 2], [j, j + 2, j + 3]]; U += [[0, 0], [1, 0], [1, 1], [0, 1]]
    o = S.mesh('beam', np.array(P), np.array(T), [S.light_mat(col, k / n, soft='beam')], uv=np.array(U)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
def halo(S, p, size, col, k=1.):
    """a soft ball of light that faces the camera"""
    o = S.mesh('halo', np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]) * size, np.array([[0, 1, 2], [0, 2, 3]]), [S.light_mat(col, k, soft=True)], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1]]), blender=True); pf = p if callable(p) else (lambda t: p); S.move(o, lambda t: TRS(pf(t)), scale=False) if callable(p) else setattr(o, 'location', bv(p)); c = o.constraints.new('TRACK_TO'); c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'; S.later(lambda: setattr(c, 'target', S.camo)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
