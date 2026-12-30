"""Amberfall at sunset: shots e1-e6.   e1 the horn, e2 the hill stands up, e3 Old Rootback walks, e4 the Bramblehogs, e5 the leap, e6 the glide."""
from filmkit import *
from actors import Actor, blinks, blend
from sets import *
import sets
RB = W0 + '/readers/models/work/models/rootback/out/dense_painted.npz'
SC = 2.4                                                      # Old Rootback's size: his eyes are as big as Pip's head
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def T3(p): M = np.eye(4); M[:3, 3] = p; return M
def rot(axis, a):
    k = nrm(np.asarray(axis, 'f8')); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; return M
def turn(u, v):
    """the smallest turn that brings direction u to direction v"""
    u, v = nrm(np.asarray(u, 'f8')), nrm(np.asarray(v, 'f8')); c = np.cross(u, v); s, d = np.linalg.norm(c), float(u @ v); return np.eye(4) if s < 1e-7 else rot(c, math.atan2(s, d))
def bump(a, b, c, t):
    """0 -> 1 -> 0"""
    return float(ss(a, b, t) * (1 - ss(b, c, t)))
# ---------------------------------------------------------------------------------------------------- leaves, moss
def leafshape(kind='amber'):
    if kind == 'oak': Y, W = [0, .22, .40, .64, 1], [.03, .27, .15, .33, .0]
    elif kind == 'blade': Y, W = [0, .5, 1], [.10, .07, 0]
    else: Y, W = [0, .42, 1], [.02, .30, 0]
    P, T = [], []
    for y, w in zip(Y, W): P += [[-w, y, w * .28], [0, y, 0], [w, y, w * .28]]
    for i in range(len(Y) - 1): a = 3 * i; T += [[a, a + 1, a + 4], [a, a + 4, a + 3], [a + 1, a + 2, a + 5], [a + 1, a + 5, a + 4]]
    if W[-1] == 0: n = len(P); P = P[:n - 3] + [P[n - 2]]; k = n - 3; T = [[min(q, k) if q >= k else q for q in t] for t in T]; T = [t for t in T if len(set(t)) == 3]
    P = np.array(P); P[:, 2] -= .22 * P[:, 1] ** 2; return P, np.array(T)
def blades(shape, pos, axis, normal, size, col, dark=.55, wide=1.):
    """thousands of single leaves or blades in one mesh: each grows from pos along axis, its face toward normal"""
    P, T = shape; ax = nrm(axis); sd = nrm(np.cross(ax, normal)); nn = np.cross(sd, ax); size = np.broadcast_to(size, (len(pos),))[:, None, None]; V = pos[:, None] + size * (P[None, :, :1] * wide * sd[:, None] + P[None, :, 1:2] * ax[:, None] + P[None, :, 2:] * nn[:, None]); n = len(P)
    F = (T[None] + (np.arange(len(pos)) * n)[:, None, None]).reshape(-1, 3); c = col[:, None] * (dark + (1 - dark) * P[None, :, 1:2]) ; return V.reshape(-1, 3), F, np.broadcast_to(c, V.shape).reshape(-1, 3)
def sprout(S, name, shape, pos, axis, normal, size, col, leaf=.5, rough=.6, spec=.25, dark=.55, wide=1.): V, F, c = blades(shape, pos, axis, normal, size, col, dark, wide); return S.mesh(name, V, F, [S.vcol(rough=rough, leaf=leaf, spec=spec)], col=c)
def joined(S, name, parts, mats):
    """several (points, triangles, colours) as one mesh, one material each: far fewer things to carry from picture to picture"""
    k = np.cumsum([0] + [len(p[0]) for p in parts]); return S.mesh(name, np.concatenate([p[0] for p in parts]), np.concatenate([np.asarray(p[1]) + a for p, a in zip(parts, k)]), mats, col=np.concatenate([p[2] for p in parts]), mi=np.concatenate([np.full(len(p[1]), i % len(mats)) for i, p in enumerate(parts)]))
def samples(P, T, n, R, w=None):
    """n points spread evenly over triangles: points, normals, which triangle"""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; N = np.cross(b - a, c - a); A = np.linalg.norm(N, axis=1); q = A if w is None else A * w; f = R.choice(len(T), n, p=q / q.sum()); u, v = R.random(n), R.random(n); k = u + v > 1; u[k], v[k] = 1 - u[k], 1 - v[k]; return a[f] + (b - a)[f] * u[:, None] + (c - a)[f] * v[:, None], N[f] / np.maximum(A[f], 1e-9)[:, None], f
def leafy(P, T, m, red=.5): c = np.asarray(m['attrs']['color'])[:, :3]; f = c[T].mean(1); return c, T[(f[:, 2] < .09) & (f[:, 0] > red) & (P[T].mean(1)[:, 1] > 34)]
AMBER = np.array([(.72, .20, .025), (.80, .33, .03), (.86, .47, .05), (.58, .09, .018), (.78, .26, .02)])
def wood(S, eye, near=60., n=150000, keep=None, crown=(.45, 1.1), forest=.5, grass=1., trees=(), clear=(), light=None, wide=15., gap=None, hole=None, view=()):
    """Amberfall with real leaves on its giant trees. eye: where the camera lives (leaves are finer and thicker there); trees: more giant trees (x, z, turn, size)"""
    def inview(p, pad=14.):
        """view = [(eye, at, fov)...]: what no camera of the shot ever sees is not built (memory)"""
        q = np.zeros(len(p), bool)
        for e, a, fv in view: e = np.array(e, 'f8'); f = nrm((np.array(a, 'f8') - e) * [1, 0, 1]); d = (p - e)[:, [0, 2]]; r = np.hypot(d[:, 0], d[:, 1]); q |= (d @ f[[0, 2]] > r * math.cos(math.radians(min(fv / 2 + pad, 180)))) | (r < 26)
        return q if len(view) else ~q
    S.sc.render.use_simplify = True; S.sc.cycles.texture_limit_render = '2048'
    def k(m):
        P = np.asarray(m['P']); w = m['who'] or ''; key = str(m['material'].get('key'))
        if view and not m.get('instances') and len(P) and not inview(P[::7]).any() and not (trees and key == 'forestpiece' and P[:, 0].min() > 270 and P[:, 2].max() < 80): return False
        if w or 'charms' in key or 'glimmer' in key: return bool(w.startswith('prop') and len(P) and P[:, 1].max() > 50 and 'survey' not in key)
        if key == 'forestpiece' and P[:, 0].min() > 130 and P[:, 0].max() < 148 and P[:, 2].min() > 109 and P[:, 2].max() < 125: return False
        if clear and 'planted' in key:
            T = m['T']; n = next((x for x in (892, 772) if len(T) % x == 0 and 'flora' in key), 1); c = P[T].mean(1).reshape(-1, n, 3).mean(1); q = np.zeros(len(c), bool)      # whole trees go, never half a one
            for x, z, r in clear: q |= np.hypot(c[:, 0] - x, c[:, 2] - z) < r
            m['T'] = T[~np.repeat(q, n)]
        if gap and key == 'forestpiece' and P[:, 1].max() > 60:       # the rope rail of the crown deck stays out where he leaps
            c = P.reshape(-1, 3, 3).mean(1); a = np.degrees(np.arctan2(c[:, 0] - 150, -(c[:, 2] - 70))) % 360; q = (np.abs(np.hypot(c[:, 0] - 150, c[:, 2] - 70) - 17.4) < .7) & (c[:, 1] > 62.12) & (c[:, 1] < 65) & (a > gap[0]) & (a < gap[1]); P = P.copy(); P[np.repeat(q, 3)] = [150, 40, 70]; m['P'] = P
        if hole and key == 'forestpiece':
            low = (np.hypot(P[:, 0] - 118, P[:, 2] - 104) < 8.5) & (P[:, 1] < 34)
            if low.any(): P = P.copy(); P[low] = [150, 40, 70]; m['P'] = P
                                   # whole balls of leaves that would stand in the way of the view down
            c, q = leafy(P, m['T'], m, .28); c = P[q].mean(1)
            if len(q):
                _, v = np.unique(np.round(P[q].reshape(-1, 3), 1), axis=0, return_inverse=True); v = v.reshape(-1, 3); lab = np.arange(v.max() + 1)
                for _ in range(60):
                    f = lab[v].min(1); n = lab.copy(); [np.minimum.at(n, v[:, i], f) for i in range(3)]
                    if (n == lab).all(): break
                    lab = n
                f = lab[v[:, 0]]; bad = np.unique(f[np.hypot(c[:, 0] - hole[0], c[:, 2] - hole[1]) < hole[2]]); P = P.copy(); P[q[np.isin(f, bad)].ravel()] = [150, 40, 70]; m['P'] = P
        return keep(m, P) if keep else True
    clear = [*clear, *((x, z, 9.5 * s_) for x, z, _, s_ in trees)]; from load_dump import Scene; old = Scene.instances
    def near_out(D, m):                                         # small bushes stand clear of the camera too
        M = old(D, m)
        if M is None: return None
        q = np.ones(len(M), bool)
        for x, z, r in clear: q &= np.hypot(M[:, 0, 3] - x, M[:, 2, 3] - z) > r
        return M[q] if q.any() else M[:1]
    Scene.instances = near_out; L = S.level('amberfall', keep=k, forest=0, grass=grass); Scene.instances = old
    if forest:
        f = L.j['forest']; ar = L.D.arr; q = inview(ar(f['iA'])[:, :3], 6.); L.D.arr = lambda r: ar(r)[q] if r is f['iA'] or r is f['iB'] else ar(r); L.forest(forest); L.D.arr = ar
    R = np.random.default_rng(11); E = np.array(eye, 'f8'); Q = []; ws = []
    big = [m for m in L.ground if m[2]['material'].get('key') == 'forestpiece']
    for P, T, m in big: P = np.asarray(P, 'f8'); c, q = leafy(P, T, m); Q.append((P, q, c))
    if trees:                                                   # more giants, grown from the one that stands alone
        P, T, m = next(x for x in L.ground if x[2]['material'].get('key') == 'forestpiece' and x[0][:, 0].min() > 270 and x[0][:, 2].max() < 80); src = next(o for nme, o in L.objs.items() if int(nme.split()[0]) == [i for i, q in enumerate(L.D.meshes()) if q is m or (len(q['P']) == len(P) and np.allclose(np.asarray(q['P'])[:9], P[:9]))][0]); P = np.asarray(P, 'f8'); c0 = np.array([290., 22., 60.]); c, q = leafy(P, T, m)
        for x, z, a, s_ in trees: M = TRS((x, L.y(x, z, 34) or 22., z), a, s=s_) @ T3(-c0); o = src.copy(); S.root.objects.link(o); o.matrix_world = Matrix((B @ M @ Bi).tolist()); Q.append((P @ M[:3, :3].T + M[:3, 3], q, c))
    PP, TT, CC, k_ = [], [], [], 0
    for P, q, c in Q: PP.append(P); TT.append(q + k_); CC.append(c); k_ += len(P)
    P, T, C = np.concatenate(PP), np.concatenate(TT), np.concatenate(CC); d = np.linalg.norm(P[T].mean(1) - E, axis=1); w = 1 / (1 + (d / near) ** 2); p, nn, f = samples(P, T, n, R, w); d = np.linalg.norm(p - E, axis=1); sz = R.uniform(*crown, n) * np.clip(.7 + d / near * .55, .7, 2.6); u = R.normal(size=(n, 3)); p = p + nn * R.uniform(-.25, .55, (n, 1)) * np.minimum(sz, 1.4)[:, None]
    base = C[T[f]].mean(1); red = (base[:, 0] > base[:, 1] * 2.6)[:, None]; pick = np.where(red, AMBER[[3, 0, 4, 3]][R.integers(0, 4, n)], AMBER[[1, 2, 2, 4, 0]][R.integers(0, 5, n)]); col = pick * R.uniform(.65, 1.15, (n, 1)); ax, nr = u + nn * .7 + [0, -.8, 0], nn + R.normal(size=(n, 3)) * .5; S.sc.cycles.transparent_max_bounces = 48; L.crown = (P, T); az = math.atan2(S.sundir[0], -S.sundir[2])
    def corr(p): a = np.arctan2(p[:, 0] - light[0], -(p[:, 2] - light[1])) - az; return np.abs(np.degrees((a + np.pi) % (2 * np.pi) - np.pi)) < wide
    if light is None: sprout(S, 'crowns', leafshape(), p, ax, nr, sz, col, leaf=.55, wide=1.25); return L
    k = corr(p); sprout(S, 'crowns', leafshape(), p[~k], ax[~k], nr[~k], sz[~k], col[~k], leaf=.55, wide=1.25)
    if k.any(): sprout(S, 'crowns lit', leafshape(), p[k], ax[k], nr[k], sz[k], col[k], leaf=.55, wide=1.25).visible_shadow = False
    for o in S.root.objects:
        if o.type == 'MESH' and not o.name.startswith(('crowns', 'water', 'grass')) and ('Mesh' in o.name or 'forest' in o.name):
            v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)[::3]; M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]; q = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); q = q[q[:, 1] > 30]
            if len(q) and corr(q).mean() > .04: o.visible_shadow = False
    return L
def litter(S, L, c, r, n=16000, size=(.16, .42), seed=5, top=34., name='litter', inner=0.):
    """fallen leaves lying on the ground"""
    R = np.random.default_rng(seed); q = inner + (r - inner) * R.random(n) ** .6; a = R.random(n) * 6.283; x, z = c[0] + q * np.cos(a), c[2] + q * np.sin(a); y = np.array([L.y(i, j, top) or -99 for i, j in zip(x, z)]); k = y > -90; m = int(k.sum()); p = np.stack([x, y, z], 1)[k] + [0, .03, 0]; ax = R.normal(size=(m, 3)) * [1, .22, 1]; col = AMBER[R.integers(0, 5, m)] * R.uniform(.45, 1.1, (m, 1)); return sprout(S, name, leafshape(), p, ax, np.array([0, 1., 0]) + R.normal(size=(m, 3)) * .35, R.uniform(*size, m) * (.7 + .6 * q[k] / r), col, wide=1.3, leaf=.35)
def grassy(S, L, c, r, n=5000, h=(.16, .42), seed=6, col=(.12, .11, .02)):
    """dry grass in loose patches, thinning out: no edge"""
    R = np.random.default_rng(seed); q = np.abs(R.normal(size=n)) * r * .55; a = R.random(n) * 6.283; x, z = c[0] + q * np.cos(a), c[2] + q * np.sin(a); k = fbm(x / 2.6 + 40, z / 2.6 + 40, 3, seed) > .50; x, z = x[k], z[k]; y = np.array([L.y(i, j, 34.) or -99 for i, j in zip(x, z)]); k = y > -90; p = np.repeat(np.stack([x, y - .02, z], 1)[k], 5, 0); m = len(p); p = p + R.normal(size=(m, 3)) * [.07, 0, .07]; sprout(S, 'grassy', leafshape('blade'), p, R.normal(size=(m, 3)) * [.4, .1, .4] + [0, 1, 0], R.normal(size=(m, 3)), R.uniform(*h, m), np.array(col) * R.uniform(.6, 1.7, (m, 1)) * [1.1, 1, 1], leaf=.5, wide=.55)
def clear_lens(S, t, p):
    """nothing drifts right in front of the glass"""
    f = getattr(S, 'eyef', None)
    if f is None: return 1.
    e = np.array(f(t)['eye']); k = ss(1.6, 4.0, np.linalg.norm(p - e, axis=1)); g = getattr(S, 'subj', None)
    if g is not None: d = np.array(g(t)) - e; L_ = np.linalg.norm(d); d = d / L_; a = (p - e) @ d; r = np.linalg.norm(p - e - a[:, None] * d, axis=1); k = np.where(a < L_ + .5, np.minimum(k, ss(.35, .75, r / (.35 + 1.5 * np.clip(a / L_, 0, 1)))), k)      # and nothing hides his face
    return k
def rays(S, c, spread, n=9, length=70., width=(1.2, 4.), k=.10, col=(1., .50, .15), seed=3, up=.5):
    """shafts of low sun between the trees, all along the sun's direction. One card each, turned to the camera (two crossed ones cost twice as much and look the same)"""
    R = np.random.default_rng(seed); d = S.sundir; L = []
    for i in range(n): p = np.array(c, 'f8') + R.uniform(-1, 1, 3) * spread; w = R.uniform(*width); L.append((p + d * length * up, p - d * length * (1 - up), w, k * R.uniform(.5, 1.3)))
    def go():
        for a, b, w, q in L: m = (a + b) / 2; e = np.mean([np.array(S.camf(t)['eye'], 'f8') for t in (0, S.T / 2, S.T)], 0) - m; s_ = nrm(np.cross(b - a, e)); o = S.mesh('beam', np.array([a - s_ * w, a + s_ * w, b + s_ * w * 1.25, b - s_ * w * 1.25]), np.array([[0, 1, 2], [0, 2, 3]]), [S.light_mat(col, q, soft='beam')], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1.]])); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    S.later(go)
def open_sky(S, p, t):
    """the film lamp: whatever still stands between p(t) and the sun lets it through; says what it was"""
    def go():
        d = Vector(bv(S.sundir)); seen = []; S.sc.frame_set(int(t * FPS)); dg = bpy.context.evaluated_depsgraph_get(); o = Vector(bv(p(t) if callable(p) else p)) + d * 2.2
        for _ in range(60):
            hit, at, _, _, ob, _ = S.sc.ray_cast(dg, o, d)
            if not hit: break
            o = at + d * .05; ob = bpy.data.objects.get(ob.name) or ob
            if ob.visible_shadow and ob.name not in seen and not ob.name.startswith(('fall', 'leaves', 'near', 'rootback', 'moss', 'oak', 'turf')): seen.append(ob.name); ob.visible_shadow = False
        print('sun let through:', seen, flush=True)
    S.later(go)
# ---------------------------------------------------------------------------------------------------- dust
def dust(S, puffs, cam, col=(1.15, .60, .24), dark=(.30, .15, .09), name='dust'):
    """soft billows. puffs: list of (t0, life, position, velocity, size0, size1, strength). cam(t) -> dict(eye=..)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); oi = N('ShaderNodeObjectInfo'); uv = N('ShaderNodeUVMap', 0); q = N.vmath('SUBTRACT', uv, (.5, .5, 0)); r = N.vmath('LENGTH', q, out=1); sd = N.math('MULTIPLY', oi.outputs['Random'], 37.); v = N.vmath('ADD', uv, N.vec(sd, N.math('MULTIPLY', sd, 1.7), 0.)); a = oi.outputs['Alpha']; no = N.noise(v, 2.6, 3., .6, w=N.math('MULTIPLY', a, .5))
    e = N.step(.50, .02, N.math('ADD', r, N.math('MULTIPLY', N.math('SUBTRACT', no, .5), .85))); e = N.math('MULTIPLY', e, N.step(.5, .36, r)); lit = N.step(.18, .86, N.math('ADD', N.xyz(uv)[1], N.math('MULTIPLY', N.math('SUBTRACT', no, .5), 1.1))); c = N.mix(lit, dark, col); al = N.math('MULTIPLY', e, a, clamp=True); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeMixShader', 0, i0=al, i1=N('ShaderNodeBsdfTransparent', 0), i2=N('ShaderNodeEmission', 0, Color=c, Strength=1.))); m.cycles.emission_sampling = 'NONE'; sun = S.sundir
    for i, (t0, life, p, vel, s0, s1, k) in enumerate(puffs):
        o = S.mesh(name, np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0.]]), np.array([[0, 1, 2], [0, 2, 3]]), [m], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1.]])); p, vel = np.array(p, 'f8'), np.array(vel, 'f8')
        def f(t):
            u = np.clip((t - t0) / life, 0, 1); d = 1 - math.exp(-2.6 * u); x = p + vel * life / 2.6 * d; s_ = s0 + (s1 - s0) * (1 - (1 - u) ** 2.2); z = nrm(np.array(cam(t)['eye'], 'f8') - x); y = sun - z * (sun @ z); y = nrm(y if np.linalg.norm(y) > .05 else np.array([0, 1., 0])); M = np.eye(4); M[:3, :3] = np.stack([np.cross(y, z), y, z], 1) * (s_ if t0 <= t < t0 + life else 1e-3); M[:3, 3] = x; return M          # not there, not drawn
        S.move(o, f); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        for fr in range(-1, S.sc.frame_end + 2): t = fr / FPS; u = (t - t0) / life; o.color = (1, 1, 1, k * float(ss(0, .10, u) * (1 - ss(.25, 1., u)))); o.keyframe_insert('color', frame=fr)
        linear(o)
def flock(S, src, n=14, t0=.05, seed=2, size=1.1, toward=None, col=(.05, .035, .03), spread=6., speed=15.):
    """birds that burst out of a tree"""
    R = np.random.default_rng(seed); p0 = np.array(src) + R.normal(size=(n, 3)) * spread * .35; v = nrm(np.stack([R.normal(size=n), R.uniform(.25, .9, n), R.normal(size=n)], 1) + (np.array(toward) if toward is not None else 0)) * R.uniform(.7, 1.2, (n, 1)) * speed; dl = t0 + R.random(n) * .45; ph = R.random(n) * 6.28; V = np.array([[0, 0, .5], [0, 0, -.45], [1.1, 0, -.12], [-1.1, 0, -.12], [.5, .05, .12], [-.5, .05, .12]]); F = np.array([[0, 1, 4], [4, 1, 2], [0, 5, 1], [5, 3, 1]]); T = (F[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3)
    def f(t):
        O = []
        for i in range(n): u = max(t - dl[i], 0); p = p0[i] + v[i] * (u + .25 * (math.exp(-4 * u) - 1)) + [0, 1.2 * u * u, 0]; d = nrm(v[i] * [1, .5, 1]); s_ = nrm(np.cross([0, 1, 0], d)); up = np.cross(d, s_); fl = .75 * math.sin(15 * t + ph[i]); w = V.copy() * size * float(ss(0, .15, u) + 1e-3); w[2:4, 1] += fl * size * float(ss(0, .15, u)); w[4:, 1] += .35 * fl * size * float(ss(0, .15, u)); O.append(p + w[:, :1] * s_ + w[:, 1:2] * up + w[:, 2:] * d)
        return np.concatenate(O)
    return deform(S, 'flock', f, T, [S.plain(col)])
# ---------------------------------------------------------------------------------------------------- Pip with hands that reach
class Rig(Actor):
    """Pip whose arms can reach for a point and whose head and body can turn. reach: {'R': f(t, rig) -> (point in Pip's own space, weight)}, joints: {part: f(t) -> 4x4 turn about its joint}"""
    def __init__(s, S, tl, path, reach=None, joints=None, **k): s.reach, s.joints = reach or {}, joints or {}; super().__init__(S, 'pip', tl, path, extra=s._x, **k)
    def base(s, n, t):
        q, p, u = s.at(t); M = s.raw(q, n, 0, t)
        if p is not None and u < 1: a = s.raw(p, n, 0, t); M = M if a is None else a if M is None else blend(a, M, u)
        return M
    def W(s, n, t):
        """the turn (in Pip's space) put on part n"""
        W = np.eye(4)
        for j, f in s.joints.items():
            if n == j or n.startswith(j + '/'): c = s.base(j, t)[:3, 3]; W = W @ T3(c) @ f(t) @ T3(-c)
        for sd, f in s.reach.items():
            a, e = f'body/arm{sd}', f'body/arm{sd}/elbow{sd}'
            if n.startswith(a):
                T, k = f(t, s); A, E = s.base(a, t), s.base(e, t); W0_ = W; ps, pe = (W0_ @ A)[:3, 3], (W0_ @ E)[:3, 3]; h = (W0_ @ E @ np.append(s.hand(sd), 1))[:3]; T = mix(h, np.array(T, 'f8'), k); la, lb = np.linalg.norm(pe - ps), np.linalg.norm(h - pe); d = T - ps; g = np.clip(np.linalg.norm(d) / (.96 * (la + lb)), 1, 1.32); la, lb = la * g, lb * g; G_ = TRS(s=g); D = np.clip(np.linalg.norm(d), abs(la - lb) + .01, la + lb - .002); d = nrm(d); x = (la * la - lb * lb + D * D) / (2 * D); r = math.sqrt(max(la * la - x * x, 0)); po = pe - ps; po = po - d * (po @ d); po = nrm(po if np.linalg.norm(po) > 1e-3 else np.array([0, -1., 0])); ne = ps + d * x + po * r; nh = ps + d * D
                if n == a: W = T3(ps) @ turn(pe - ps, ne - ps) @ G_ @ T3(-ps) @ W0_
                else: W = T3(ne) @ turn(h - pe, nh - ne) @ G_ @ T3(-pe) @ W0_
        return W
    def hand(s, sd): return dict(R=np.array([.16, -.42, .14]), L=np.array([-.10, -.30, .20]))[sd] if not hasattr(s, 'hd') else s.hd[sd]
    def _x(s, n, t):
        M = s.base(n, t); return None if M is None else np.linalg.inv(M) @ s.W(n, t) @ M
# ---------------------------------------------------------------------------------------------------- Old Rootback
def clump(v, f, c, size):
    """the same shape with fewer triangles, for when he is far away: points closer together than size become one"""
    _, i, j = np.unique(np.floor(v / size).astype('i8'), axis=0, return_index=True, return_inverse=True); j = j.ravel(); n = np.bincount(j).astype('f8'); V = np.stack([np.bincount(j, v[:, k]) / n for k in range(3)], 1); C = np.stack([np.bincount(j, c[:, k]) / n for k in range(3)], 1); F = j[f]; return V, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])], C
class Giant:
    """Old Rootback from his two-million-triangle sculpt. body(t) -> (x, y, z, yaw, pitch, roll) with y = how high his soles' level is; feet[k](t) -> where the sole is (world);
    head(t) -> dict(yaw, pitch, roll, out (model units forward), lid 0 open..1 shut)"""
    HIP = dict(FL=(1.92, 2., 1.9), FR=(-1.92, 2., 1.9), BL=(1.92, 2., -2.18), BR=(-1.92, 2., -2.18)); HEAD = np.array([0, 2.37, 2.52]); TREE = np.array([.19, 4.26, -.67])
    def __init__(s, S, body, feet, head, sway=None, moss=26000, leaves=24000, legk=.85, coarse=0., fullcrown=False):
        s.fullcrown = fullcrown; s.legk = legk; s.S, s.body, s.feet, s.head = S, body, feet, head; Z = np.load(RB); R = np.random.default_rng(1); s.sway = sway or (lambda t: (0., 0.)); names = [k[:-2] for k in Z if k.endswith('_v')]; G = dict(body=[n for n in names if n[:4] in ('coat', 'tail', 'rock', 'shro', 'spri')], tree=[n for n in names if n[:4] in ('tree', 'acor')], head=['head'], **{k: [n for n in names if n.startswith('leg' + k)] for k in s.HIP}); piv = dict(body=np.zeros(3), tree=s.TREE, head=s.HEAD, **{k: np.array(v) for k, v in s.HIP.items()}); s.o = {}
        for g, ns in G.items():
            V, F, C, k = [], [], [], 0
            for n in ns:
                v, f, c = Z[n + '_v'].astype('f8'), Z[n + '_f'], lin(Z[n + '_col'] / 255.); nn = Z[n + '_n']
                if n == 'coat': c = s._coat(v, nn, c)
                if n == 'head': c = s._head(v, nn, c)
                elif n[:4] not in ('tree', 'acor', 'shro'): c = s._dull(c)
                if n == 'tree': c, leafy = s._tree(v, c); s._leaves(v, f, c, leafy, leaves, R)
                if n in ('coat', 'head') or n.startswith('leg') and not n[5:]: s._moss(n, g, v, f, c, piv[g], moss, R)
                if coarse: v, f, c = clump(v, f, c, coarse)
                V.append(v - piv[g]); F.append(f + k); C.append(c); k += len(v)
            s.put(S.mesh('rootback ' + g, np.concatenate(V), np.concatenate(F), [s.headmat() if g == 'head' else S.vcol(rough=.86, spec=.2, gain=1.08)], col=np.concatenate(C)), g)
        s.coat = (Z['coat_v'].astype('f8'), Z['coat_f']); s.rock = (Z['rock0_v'].astype('f8'), Z['rock0_f'])
    def put(s, o, g, f=None): s.o[len(s.o)] = o; s.S.move(o, (lambda t: s.M(g, t)) if f is None else f); return o
    # ---- where everything is
    def M(s, g, t):
        x, y, z, yw, pt, rl = s.body(t); A = TRS((x, y, z), yw) @ T3((0, 2.1 * SC, 0)) @ TRS((0, 0, 0), 0, pt, rl) @ T3((0, -2.1 * SC, 0)) @ TRS(s=SC)
        if g == 'body': return A
        if g == 'tree': a, b = s.sway(t); return A @ T3(s.TREE) @ TRS((0, 0, 0), 0, a, b)
        if g == 'head': h = s.head(t); return A @ T3(s.HEAD + [0, .10 * min(h.get('out', 0), 0) + h.get('dy', 0.), h.get('out', 0.)]) @ TRS((0, 0, 0), h.get('yaw', 0), h.get('pitch', 0), h.get('roll', 0))
        H = (A @ np.append(s.HIP[g], 1))[:3]; F = np.array(s.feet[g](t), 'f8'); a = nrm(mix(np.array([0, 1., 0]), nrm(H - F), s.legk)); fw = np.array([math.sin(yw), 0, math.cos(yw)]); X = nrm(np.cross(a, fw)); Zz = np.cross(X, a); M = np.eye(4); M[:3, :3] = np.stack([X, a, Zz], 1) * SC; M[:3, 3] = F + a * 2 * SC; return M
    def at(s, p, t): return (s.M('body', t) @ np.append(p, 1))[:3]
    # ---- paint
    def _coat(s, v, n, c):
        k = ss(.25, .6, n[:, 1]) * ss(2.35, 2.75, v[:, 1]); g = fbm(v[:, 0] * 2.2 + 9, v[:, 2] * 2.2 + 9, 4, 5); m = mix(np.array([.045, .075, .012]), np.array([.13, .17, .02]), g[:, None]); beige = (c.min(1) > .25) & (v[:, 1] < 4.4); c = np.where(beige[:, None], np.array([.20, .10, .045]), c); return mix(c, m, (k * .92)[:, None])
    def _stone(s, p, seed=4, size=.17):
        """his own grey-brown stone in small flat planes, as it is on the beak and in the painting"""
        R = np.random.default_rng(seed); q = R.uniform([-1.5, 1.6, 2.3], [1.5, 3.6, 4.8], (int(3 * 2 * 2.5 / size ** 3 * .55), 3)); from scipy.spatial import cKDTree; d, i = cKDTree(q).query(p, 2); tone = R.uniform(.74, 1.24, len(q))[i[:, 0]]; edge = ss(.035, .0, d[:, 1] - d[:, 0]); g = fbm(p[:, 0] * 3 + 5, p[:, 1] * 3 + p[:, 2] * 2, 4, 9); return mix(np.array([.175, .130, .085]), np.array([.40, .305, .205]), g[:, None]) * (tone ** 1.5 + .30 * edge)[:, None]
    def _dull(s, c, k=1.):
        """lemon-yellow moss becomes the dull green of old moss (his painted eyes and stone keep their colour)"""
        w = ss(.60, .82, c[:, 1] / np.maximum(c[:, 0], .004)) * ss(1.9, 3.0, c[:, 1] / np.maximum(c[:, 2], .004)) * k; l = np.clip(c @ np.array([.30, .65, .05]) / .42, 0, 1) ** .8; return mix(c, mix(np.array([.022, .036, .010]), np.array([.135, .180, .040]), l[:, None]), w[:, None])
    def _head(s, v, n, c):
        """the smears between his eyes, the hard dark wedge under the brow and the lemon moss are painted over with his own stone and old moss; the eyes and the mouth are untouched"""
        ax = np.abs(v[:, 0]); e = np.linalg.norm(np.stack([ax - .955, v[:, 1] - 2.865, (v[:, 2] - 4.215) * .8], 1), axis=1); g = fbm(v[:, 0] * 3 + 5, v[:, 1] * 3 + v[:, 2] * 2, 4, 9); st = s._stone(v); eye = ss(.255, .30, e); fr = ss(3.5, 3.8, v[:, 2])
        c = s._dull(c, eye); mossy = ss(.85, 1.05, c[:, 1] / np.maximum(c[:, 0], .004)); beak = ss(.42, .22, ax - .28 * ss(3.0, 2.6, v[:, 1])); low = 2.60 + .10 * (g - .5); brow = ss(low, low + .14, v[:, 1]) * fr * eye * (1 - beak * ss(3.02, 2.90, v[:, 1])); c = mix(c, st, np.clip(brow * (1 - .85 * mossy * (v[:, 1] < 2.8)), 0, 1)[:, None])
        l = c.mean(1, keepdims=True); c = mix(c, mix(c, l * np.array([1.10, 1., .86]), .45), ((1 - mossy) * eye)[:, None])                   # old grey stone, not orange clay
        dn = ss(.70, .80, ax) * ss(2.46, 2.36, v[:, 1]) * ss(2.10, 2.20, v[:, 1]) * fr * ss(.55, .30, c.mean(1) / np.maximum(st.mean(1), .02)); c = mix(c, st * .8, (dn * .7)[:, None])          # the tips of the mouth line that hang down are softened
        ring = ss(.36, .29, e) * eye; c = c * (1 - .45 * ring)[:, None]; top = ss(.45, .75, n[:, 1] + .5 * (g - .5)) * ss(2.9, 3.05, v[:, 1]) * ss(.29, .38, e) * ss(4.35, 3.9, v[:, 2]); return mix(c, mix(np.array([.040, .062, .012]), np.array([.12, .155, .030]), g[:, None]), top[:, None])
    def _tree(s, v, c):
        beige = (c.min(1) > .28) & (c[:, 0] < c[:, 2] * 2.4); green = (c[:, 1] > c[:, 0] * 1.02) & (v[:, 1] > 5.2); L = green | (beige & (v[:, 1] > 5.2)); L = L | ((v[:, 1] > 5.6) & ((c[:, 1] > c[:, 0] * .55) | (c[:, 2] > c[:, 0] * .25))) if s.fullcrown else L; c = np.where(beige[:, None], np.array([.16, .06, .02]), c); l = c.mean(1, keepdims=True); return np.where(L[:, None], np.array([.035, .07, .008]), mix(c, l * [1.1, 1., .85], .35) * .62), L      # the bark steps back so that Pip stands out
    def _leaves(s, v, f, c, L, n, R):
        p, nn, q = samples(v, f, n, R, L[f].all(1) * 1.); cc = nrm(p - p.mean(0)); p = p + nn * R.uniform(-.02, .10, (n, 1)); h = ss(5.6, 7.9, p[:, 1])[:, None]; col = mix(np.array([.10, .17, .012]), np.array([.42, .46, .035]), h * R.random((n, 1)) ** .7) * R.uniform(.7, 1.25, (n, 1)); au = R.random(n) < .13; col[au] = AMBER[R.integers(0, 3, int(au.sum()))] * .8
        s.put(sprout(s.S, 'oak leaves', leafshape('oak'), p - s.TREE, cc + R.normal(size=(n, 3)) * .7 + [0, -.35, 0], nn + [0, .5, 0] + R.normal(size=(n, 3)) * .4, R.uniform(.15, .30, n), col, leaf=.55), 'tree')
    def _moss(s, name, g, v, f, c, piv, n, R):
        fc = c[f].mean(1); gr = fc[:, 1] > fc[:, 0] * .98; no = nrm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
        if name == 'coat': gr = gr & (v[f[:, 0], 1] > 2.2) & (no[:, 1] > -.1)
        elif name == 'head': m = v[f[:, 0]]; gr = gr & (np.minimum(np.linalg.norm(m - [.95, 2.88, 4.22], axis=1), np.linalg.norm(m - [-.95, 2.88, 4.22], axis=1)) > .34); n = int(n / 2.5)
        else: n = n // 12
        if gr.sum() < 50: return
        p, nn, q = samples(v, f, n, R, gr * 1.); up = np.clip(nn[:, 1:2], 0, 1); ax = nn * mix(.35, .5, up) + R.normal(size=(n, 3)) * .45 + np.array([0, 1., 0]) * mix(-1.1, .9, up); col = fc[q] * R.uniform(1.1, 2.3, (n, 1)) * [1.15, 1.1, .8]; flat = up[:, 0] > .75
        s.put(sprout(s.S, 'moss ' + name, leafshape('blade'), p - piv - nn * .01, ax, nn + R.normal(size=(n, 3)) * .3, R.uniform(.05, .13, n) * np.where(flat, 1.35, 1.), col, leaf=.4), g)
    def headmat(s):
        """his own painted face; the eyes glow a little, and a lid of stone slides over them when he blinks (lid 0..1)"""
        def b(N):
            c = N.attr('color', 'Color'); P = N('ShaderNodeTexCoord').outputs['Object']; x, y, z = N.xyz(P); hx = N.math('SUBTRACT', N.math('ABSOLUTE', x), .955); up = N.math('SUBTRACT', z, 2.865 - s.HEAD[1]); fz = N.math('SUBTRACT', N.math('MULTIPLY', y, -1.), 4.215 - s.HEAD[2]); r = N.vmath('LENGTH', N.vec(hx, N.math('MULTIPLY', up, .92), N.math('MULTIPLY', fz, .85)), out=1); lid = N('ShaderNodeValue'); lid.name = 'lid'; ino = N.step(.285, .235, r)
            line = N.math('SUBTRACT', .27, N.math('MULTIPLY', lid.outputs[0], .52)); line = N.math('SUBTRACT', line, N.math('ADD', N.math('MULTIPLY', N.math('MULTIPLY', hx, hx), 1.1), N.math('MULTIPLY', hx, .24)))          # the lid hangs lower on the outside: an old, gentle eye
            under = N.math('SUBTRACT', -.150, N.math('MULTIPLY', N.math('MULTIPLY', hx, hx), 1.5)); hi = N.step(-.008, .008, N.math('SUBTRACT', up, line)); lo = N.step(.008, -.008, N.math('SUBTRACT', up, under)); cov = N.math('MULTIPLY', N.math('MAXIMUM', hi, lo), ino)
            edge = N.math('MULTIPLY', N.math('MULTIPLY', N.step(-.055, -.004, N.math('SUBTRACT', up, line)), ino), N.math('GREATER_THAN', lid.outputs[0], .01)); g = N.noise(P, 5., 4., .6); fold = N.step(.020, .0, N.math('ABSOLUTE', N.math('SUBTRACT', N.math('SUBTRACT', up, line), .075))); st = N.mix(N.math('MULTIPLY', fold, .55), N.mix(g, (.145, .108, .072), (.32, .245, .165)), (.045, .032, .020)); glow = N.math('MULTIPLY', N.math('SUBTRACT', 1., N.math('MAXIMUM', cov, edge)), N.step(.24, .20, r))
            ball = N.step(.275, .235, r); rp = N.vmath('LENGTH', N.vec(N.math('ADD', hx, .02), N.math('MULTIPLY', N.math('ADD', up, .035), .92), 0.), out=1); pup = N.math('MULTIPLY', N.step(.105, .070, rp), ball); c = N.mix(ball, c, N.mix(1., c, (.62, .50, .42), 'MULTIPLY')); c = N.mix(N.math('MULTIPLY', pup, .88), c, (.030, .012, .005))
            cat = N.math('MULTIPLY', N.step(.034, .022, N.vmath('LENGTH', N.vec(N.math('ADD', hx, .065), N.math('SUBTRACT', up, .028), 0.), out=1)), glow)
            c = N.mix(edge, c, (.05, .02, .008)); c = N.mix(cov, c, st); c = N.mix(cat, c, (.9, .80, .62)); c = N('ShaderNodeHueSaturation', 0, Color=c, Saturation=1.0, Value=1.10); bm = N('ShaderNodeBump', 0, Strength=.5, Distance=.03, Height=N.math('ADD', N.math('MULTIPLY', N.noise(P, 14., 4., .6), .5), N.math('MULTIPLY', cov, .45)))
            return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=N.math('SUBTRACT', .85, N.math('MULTIPLY', glow, .60)), Specular_IOR_Level=.3, Normal=bm, Emission_Color=c, Emission_Strength=N.math('MULTIPLY', glow, .09))
        m = s.S.mat(('rootface', id(s)), b); s.S.each(m.node_tree.nodes['lid'].outputs[0], lambda t: max(.30, s.head(t).get('lid', 0.))); return m          # never wide open: heavy, kind old lids, whoever calls him

# ---------------------------------------------------------------------------------------------------- the hill
HX, HZ, HY = 140., 118., 22.
class Hill:
    """the mossy hill he sleeps under: his own shell, and a skirt of turf and earth that breaks into clods when he gets up. yaw: where his head will break through; eye: the side the camera is on (the far side gets less grass);
    bare: (x, z, r) no turf there (where Pip stands); t0: when it begins to swell"""
    def __init__(s, S, L, G, lift, t0=-.42, n=190, seed=7, still=False, R0=(8.2, 8.6), height=5.0, yaw=None, eye=None, bare=None, burst=9.):
        s.S = S; R = np.random.default_rng(seed); nt, nr = 300, 34; cx, cz = G.body(0)[0], G.body(0)[2]; th = np.linspace(0, 2 * np.pi, nt, endpoint=False); rh = .60 + 1.55 * np.linspace(0, 1, nr) ** 1.15; TH, RH = np.meshgrid(th, rh); TH = TH + R.normal(0, .004, TH.shape); RH = RH + R.normal(0, .010, RH.shape); X, Z = cx + np.sin(TH) * RH * R0[0], cz + np.cos(TH) * RH * R0[1]; yaw = YAW if yaw is None else yaw; s.yaw = yaw; s.burst = burst
        gy = np.array([L.y(x, z, 34.) or HY for x, z in zip(X.ravel(), Z.ravel())]).reshape(X.shape); s.ground = lambda x, z: L.y(x, z, 34.) or HY; prof = height * (1 - ss(.52, 1.95, RH)) ** 1.25; nz = fbm(X / 5 + 3, Z / 5 + 3, 4, 3); H = gy + prof * (.80 + .45 * nz) + .35 * (nz - .5) + .62 * np.exp(-((RH - .93) / .20) ** 2) * np.clip(np.cos(TH - yaw), 0, 1) ** 2 - .18 * ss(1.6, 2.1, RH); P = np.stack([X, H, Z], -1).reshape(-1, 3); i = np.arange(nt * nr).reshape(nr, nt); j = np.roll(i, -1, 1); T = np.concatenate([np.stack([i[:-1], i[1:], j[:-1]], -1).reshape(-1, 3), np.stack([j[:-1], i[1:], j[1:]], -1).reshape(-1, 3)])
        if bare is not None: m_ = P[T].mean(1); T = T[np.hypot(m_[:, 0] - bare[0], m_[:, 2] - bare[1]) > bare[2]]
        rr = RH.ravel(); sd = np.stack([R.random(n) * 6.283, .60 + 1.5 * R.random(n) ** .9], 1); sp = np.stack([np.sin(sd[:, 0]) * sd[:, 1] * R0[0] + cx, np.cos(sd[:, 0]) * sd[:, 1] * R0[1] + cz], 1); cc = P[T].mean(1)[:, [0, 2]]; cc = cc + np.stack([fbm(cc[:, 0] / 1.3, cc[:, 1] / 1.3, 3, 5) - .5, fbm(cc[:, 0] / 1.3 + 30, cc[:, 1] / 1.3, 3, 5) - .5], 1) * 1.6; who = np.argmin(((cc[:, None] - sp[None]) ** 2).sum(-1), 1)
        gn = mix(np.array([.055, .070, .012]), np.array([.16, .17, .022]), fbm(P[:, 0] / 1.7, P[:, 2] / 1.7, 4, 8)[:, None]); lf = np.array([.30, .12, .025]); col = mix(gn, lf, (ss(1.0, 1.9, rr) * .9)[:, None]); soil = np.array([.085, .040, .018]); s.pl = []; s.lift = lift; s.G = G; s.land = []; mats = [S.vcol(rough=.95, spec=.1), S.vcol(rough=.6, leaf=.45, spec=.25), S.vcol(rough=.6, leaf=.35, spec=.25)]; al = []; ey = None if eye is None else nrm((np.array(eye, 'f8') - [cx, 0, cz]) * [1, 0, 1])
        for k in range(n):
            f = T[who == k]
            if len(f) < 3: continue
            v, inv = np.unique(f, return_inverse=True); inv = inv.reshape(-1, 3); p = P[v]; c = p.mean(0); m = len(v); far = ey is not None and float((c - [cx, 0, cz]) @ ey) < -1.5; e = {}
            for a, b, d in inv:
                for q in ((a, b), (b, d), (d, a)): e[q] = 1
            E = [q for q in e if (q[1], q[0]) not in e]; ne = len(E); rim = np.zeros(m, bool); rim[np.array(E).ravel()] = True; ps = p.copy()
            if still: lo = p - [0, .8, 0]
            else:                                                               # a clod: rounded shoulders, a round belly of earth
                thk = R.uniform(.55, 1.05); d = np.hypot(p[:, 0] - c[0], p[:, 2] - c[2]); d = d / max(d.max(), .1); ps[rim] += (c - p[rim]) * [.07, 0, .07] - [0, .15, 0]; lo = c + (p - c) * [.74, .8, .74] - np.stack([0 * d, thk * (.30 + .70 * (1 - d ** 2)), 0 * d], 1) + R.normal(size=(m, 3)) * .07
            W = np.concatenate([ps, lo, ps[[q[0] for q in E]], ps[[q[1] for q in E]], lo[[q[0] for q in E]], lo[[q[1] for q in E]]]); a = 2 * m + np.arange(ne); F = np.concatenate([inv, inv[:, ::-1] + m, np.stack([a, a + 2 * ne, a + ne], 1), np.stack([a + ne, a + 2 * ne, a + 3 * ne], 1)]); C = np.concatenate([col[v], np.tile(soil, (m, 1)) * R.uniform(.6, 1.3, (m, 1)), col[v][[q[0] for q in E]] * .55, col[v][[q[1] for q in E]] * .55, np.tile(soil, (2 * ne, 1)) * R.uniform(.5, 1.2, (2 * ne, 1))])
            ro = rr[v].mean(); area = len(f); ng = int(area * (1.6 if still else .5 if far else 2.0) * (1.4 - .55 * ro)) + 2; q, nn, ff = samples(ps, inv, ng, R); ax = nn * .9 + R.normal(size=(ng, 3)) * .35 + [0, .4, 0]; g1 = blades(leafshape('blade'), q - c - nn * .02, ax, R.normal(size=(ng, 3)), R.uniform(.22, .55, ng) * (1.1 if ro < 1.3 else .8), col[v][inv[ff, 0]] * R.uniform(1.1, 2., (ng, 1)) * [1.1, 1.1, .9])
            if not still and not far:                                           # grass hangs over every broken edge
                k_ = ne * 2; h_ = R.integers(0, ne, k_); u = R.random((k_, 1)); A0, A1 = ps[[q[0] for q in E]][h_], ps[[q[1] for q in E]][h_]; q = A0 * (1 - u) + A1 * u; o = nrm((q - c) * [1, 0, 1]); g2 = blades(leafshape('blade'), q - c - o * .05, o * R.uniform(.3, 1.1, (k_, 1)) + [0, .35, 0] + R.normal(size=(k_, 3)) * .3, R.normal(size=(k_, 3)) + [0, 1, 0], R.uniform(.22, .5, k_), col[v][[E[i][0] for i in h_]] * R.uniform(1., 1.9, (k_, 1)) * [1.1, 1.1, .9]); g1 = (np.concatenate([g1[0], g2[0]]), np.concatenate([g1[1], g2[1] + len(g1[0])]), np.concatenate([g1[2], g2[2]]))
            nl = int(area * (.12 if far else .30)) + 1; q, nn, ff = samples(ps, inv, nl, R); lv = blades(leafshape(), q - c + nn * .04, R.normal(size=(nl, 3)) * [1, .25, 1], nn + R.normal(size=(nl, 3)) * .35, R.uniform(.18, .42, nl), AMBER[R.integers(0, 5, nl)] * R.uniform(.5, 1.1, (nl, 1)), wide=1.3); parts = [(W - c, F, C), g1, lv]
            if still: al += [(p_[0] + c, p_[1], p_[2]) for p_ in parts]
            else: s.pl.append((c, ro, thk, joined(S, 'turf', parts, mats)))
        if still: joined(S, 'turf', al, mats); return
        for k, (c, ro, thk, ob) in enumerate(s.pl): S.move(ob, s.fly(c, ro, thk, np.random.default_rng(100 + k), np.array([cx, 0, cz]), t0), scale=False)
    def fly(s, c, ro, thk, R, o, t0):
        """carried up on his back, sliding, then falling and settling low, grass side up; the outer clods heave up along the crack and sink back aside. In front of his head they are thrown out when he breaks through (t = burst)"""
        out = nrm((c - o) * [1, 0, 1]); sdw = np.cross([0, 1, 0], out); ax = sdw; w = float(1 - ss(.93, 1.12, ro)); fr = float(ss(.66, .86, out @ [math.sin(s.yaw), 0, math.cos(s.yaw)]) * (ro < 1.62)); ring = math.exp(-((ro - 1.20) / .26) ** 2); thr = R.uniform(1.15, 2.3) + 2.2 * max(0, .85 - ro); tb = s.burst - R.uniform(.0, .22); side = 1. if sdw @ [math.sin(s.yaw), 0, math.cos(s.yaw)] < 0 else -1.
        dt = 1 / 240; N = int((s.S.T + .2 - t0) / dt); p = c.copy(); v = np.zeros(3); a = 0.; tw = 0.; free = rest = False; va = 0.; K = []; slide = 0.; jig = R.normal(size=3) * [.10, .05, .10]; vs = R.uniform(.8, 1.6); av = R.uniform(-.2, .9); yw = R.normal() * .5; tilt = R.uniform(.55, 1.35); pop = R.uniform(.75, 1.12); low = R.uniform(.02, .20); lean = R.normal() * .10; g = s.ground(p[0], p[2]); hp = s.lift(t0)
        for i in range(N):
            t = t0 + i * dt; h = s.lift(t); sw = float(ss(t0, .10, t))
            if not free:
                slide += vs * max(h - .5, 0) * 1.3 * dt * (1. if w > .3 else .35); back = float(ss(1.0, 2.9, h)); bulge = fr * float(ss(.35, .80, t)) if s.burst < 8 else 0.
                q = c + [0, h * w + (1 - w) * ring * pop * 1.9 * sw * (1 - back) + .5 * bulge, 0] + out * (slide + (1 - w) * (.45 * sw + 2.3 * back * max(0, 1.9 - ro)) + .8 * bulge) + jig * sw - np.array([0, .30 * slide * w + (1 - w) * back * max(0, c[1] - s.ground(c[0], c[2]) - low), 0]); v = (q - p) / dt if i else v; p = q; a = (.10 * w + 1.0 * ring * (1 - w * .6) * tilt * (1 - .8 * back)) * sw + .35 * bulge + lean * sw; va = 0.
                if fr > .3 and t >= tb: free = True; v = out * R.uniform(.5, 2.6) + sdw * (side * R.uniform(2.6, 6.2)) + [0, R.uniform(.2, 2.6) * fr, 0]; va = av * 1.6
                elif w > .3 and h * w > thr: free = True; v = np.array([v[0], min(v[1], 1.), v[2]]) + out * R.uniform(.6, 1.8) + R.normal(size=3) * .3; va = av
            elif not rest:
                v[1] -= 9.8 * dt; p = p + v * dt; a += va * dt; tw += yw * dt; g = s.ground(p[0], p[2]) if i % 6 == 0 else g
                if p[1] < g + thk * .55 and v[1] < 0: s.land.append((t, p.copy(), abs(v[1]))); rest = True; vr = v * [.35, 0, .35]; tr = t; y0 = p[1]; a0 = a
            else: u = t - tr; p = p + vr * math.exp(-6 * u) * dt; k = float(ss(0, .30, u)); p[1] = y0 * (1 - k) + (g + low) * k; a = a0 * (1 - k) + lean * k                       # the soft earth gives: they lie low
            K.append(T3(p) @ rot(ax, a) @ rot((0, 1, 0), tw))
        return lambda t: K[int(np.clip((t - t0) / dt, 0, N - 1))]
# ---------------------------------------------------------------------------------------------------- the shots
SUN = (.77, .27, -.64)
LOW = 1.80                                                    # how deep he sleeps (his own units)
def feet_at(x, z, yaw, y=HY):
    c, q = math.cos(yaw), math.sin(yaw); return {k: np.array([x + (c * p[0] + q * p[2]) * SC, y, z + (-q * p[0] + c * p[2]) * SC]) for k, p in Giant.HIP.items()}
YAW = .30
def sleeper(S, L, **k):
    F = feet_at(HX, HZ, YAW); return Giant(S, lambda t: (HX, HY - LOW * SC, HZ, YAW, 0., 0.), {q: (lambda t, p=p: p + [0, -LOW * SC, 0]) for q, p in F.items()}, lambda t: dict(out=-1.45, pitch=.25, lid=1.), sway=lambda t: (.008 * math.sin(1.1 * t), .010 * math.sin(.9 * t + 1)), **k)
HK = .78
def hornpose(P, up, t):
    """the Conch Horn in Pip's own space. up(t): 0 = held low, 1 = at his mouth"""
    u = up(t); return blend(T3((.02, 1.00, .40)) @ rot((1, 0, 0), .30), P.W('body/head', t) @ T3((.04, 1.545, .575)) @ rot((1, 0, 0), .02), u) @ TRS(s=HK)
def edge(S, P, k=1., rim=(.86, .93, 1.), side=1.):
    """a little cool light behind his shoulder and a breath of warm light on his face, so that a small orange fox stays readable in an orange wood"""
    def at(t, a, b, c): p = P.path(t)[:3, 3]; e = nrm((np.array(S.eyef(t)['eye'], 'f8') - p) * [1, 0, 1]); s_ = np.array([e[2], 0, -e[0]]); return p + e * a + s_ * b * side + [0, c, 0]
    S.lamp(lambda t: at(t, -1.5, 1.1, 2.9), rim, 120 * k, .25); S.lamp(lambda t: at(t, 2.4, .7, 2.0), (1., .84, .66), 70 * k, .4)
def horn(S, P, up): return Actor(S, 'conchhorn', path=lambda t: P.path(t) @ hornpose(P, up, t), emitk=.6)
def hold(up, sd): q = 1 if sd == 'R' else -1; return lambda t, P: ((hornpose(P, up, t) @ np.array([.13, -.17, .60, 1.]) if q > 0 else np.array([-.12, -.17, .48, 1.]))[:3], 1.)
def nod(f): return lambda t: rot((1, 0, 0), f(t))
def fall(S, name, n, box, clock, seed=1, size=.16, vel=(1.1, -.9, .4), swirl=1., spin=2.2, push=None, cols=None, kind='amber', wide=1.3):
    """leaves in the air whose time is clock(t): they can slow down and hang. push(t, p) -> offset"""
    R = np.random.default_rng(seed); lo, hi = np.array(box[0], 'f8'), np.array(box[1], 'f8'); p0 = lo + R.random((n, 3)) * (hi - lo); ph = R.random((n, 5)) * 6.283; sp = R.uniform(.6, 1.4, n); sz = size * R.uniform(.6, 1.5, n); V, F = leafshape(kind); V = (V - [0, .5, 0]) * [wide, 1, 1]; nv = len(V); vel = np.array(vel, 'f8'); C = np.array(cols) if cols is not None else AMBER * 1.1
    def f(t):
        c = clock(t); u = p0 + vel * c * sp[:, None] + swirl * .5 * np.stack([np.sin(c * 1.3 * sp + ph[:, 0]) + .4 * np.sin(2.9 * c + ph[:, 1]), .4 * np.sin(c * 2.1 * sp + ph[:, 1]), np.cos(c * 1.1 * sp + ph[:, 2])], 1); w = (u - lo) / (hi - lo); fr = w - np.floor(w); p = lo + fr * (hi - lo); s_ = sz * np.clip(np.minimum(fr, 1 - fr).min(1) * 14, 0, 1)
        if push is not None: p = p + push(t, p)
        s_ = s_ * clear_lens(S, t, p)
        a, b, g = spin * c * sp + ph[:, 0], spin * .6 * c * sp + ph[:, 1], ph[:, 3]; v = V[None] * s_[:, None, None]; x, y, z = v[..., 0], v[..., 1], v[..., 2]; ca, sa, cb, sb, cg, sg = [q[:, None] for q in (np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(g), np.sin(g))]; y, z = ca * y - sa * z, sa * y + ca * z; x, z = cb * x + sb * z, -sb * x + cb * z; x, y = cg * x - sg * y, sg * x + cg * y; return (np.stack([x, y, z], -1) + p[:, None]).reshape(-1, 3)
    return deform(S, name, f, (F[None] + (np.arange(n) * nv)[:, None, None]).reshape(-1, 3), [S.vcol(rough=.6, leaf=.6)], col=np.repeat(C[R.integers(0, len(C), n)] * R.uniform(.7, 1.2, (n, 1)), nv, 0))
STAND = (.85, 3.62, 2.05)                                     # where Pip stands on the shell (his own units; the height is found)
def onshell(G, x, z):
    """a place on the shell, in Rootback's own units"""
    from mathutils.bvhtree import BVHTree
    v, f = G.coat; q = f[(np.abs(v[f[:, 0], 0] - x) < .5) & (np.abs(v[f[:, 0], 2] - z) < .5) & (v[f[:, 0], 1] > 2.5)]; h = BVHTree.FromPolygons(v.tolist(), q.tolist(), all_triangles=True).ray_cast(Vector((x, 9, z)), Vector((0, -1, 0)), 20)[0]; return np.array([x, h[1] - .015, z])
def e1(S):
    S.sky('amber', sun=(.55, .225, -.80), **AIR); eye0, eye1 = np.array([122.5, 23.9, 153.5]), np.array([137.4, 26.75, 137.0]); L = wood(S, (138, 40, 124), near=45, n=110000, clear=[(118, 143, 13), (127, 143, 13), (131, 146, 12), (136, 139, 10), (120, 152, 10)], light=(143, 121), wide=17, view=[(eye0, (142, 30, 116), 52), ((132, 25, 143), (143, 28, 118), 40)]); G = sleeper(S, L, fullcrown=True, leaves=60000); Hill(S, L, G, lambda t: 0., still=True, eye=eye0)      # seen end-on the bare lobes of his tree looked like an ape's face
    pp = G.at(onshell(G, 1.30, 2.55), 0) + [0, .10, 0]; up = lambda t: float(ss(.55, 1.55, t)); blow = lambda t: float(ss(1.50, 1.80, t)); P = Rig(S, [(-9, 'idle', 0, .8)], lambda t: TRS(pp, yaw=-1.08), faces=[(-9, 'neutral'), (.75, 'determined')], hide=['sword'], reach=dict(R=hold(up, 'R'), L=hold(up, 'L')), joints={'body/head': nod(lambda t: .10 * bump(.2, .7, 1.2, t) - .30 * blow(t)), 'body': nod(lambda t: .07 * bump(.5, 1.3, 1.65, t) - .12 * blow(t))}); horn(S, P, up)
    S.subj = lambda t: pp + [0, 1.5, 0]; S.area(pp + [-4, 1.5, 8], pp + [0, 1.6, 0], 2.5, (1., .78, .58), 150); S.eyef = cam = lambda t: dict(eye=curve([(-.8, eye0 - (eye1 - eye0) * .10), (.4, mix(eye0, eye1, .10)), (1.6, mix(eye0, eye1, .52)), (2.6, mix(eye0, eye1, .90)), (4.2, eye1)], t), at=curve([(-.8, (141.6, 30.6, 116)), (.4, (142, 30.0, 117)), (1.6, mix((142, 29.6, 117), pp + [0, 1.6, 0], .62)), (2.5, pp + [.30, 1.60, .15]), (4.2, pp + [.22, 1.62, .10])], t), fov=float(curve([(-.8, 50), (.4, 46), (1.6, 34), (2.6, 26), (4.2, 22)], t)), fstop=float(curve([(0, 6), (1.6, 3), (2.6, 1.0), (4, .8)], t)), focus=pp + [-.4, 1.5, .5])
    litter(S, L, (130, 22, 141), 18, 8000); rays(S, (152, 36, 103), (24, 10, 16), n=7, k=.16); T1 = 1.75; clock = lambda t: t if t < T1 else T1 + .55 * (1 - math.exp(-(t - T1) / .55)) + .04 * (t - T1); hp = pp + [0, 2, 0]
    push = lambda t, p: nrm(p - hp) * (2.2 * float(ss(T1, 3.2, t)) * np.exp(-np.linalg.norm(p - hp, axis=1) / 7))[:, None]
    fall(S, 'leaves', 380, ((118, 22, 100), (160, 46, 150)), clock, push=push, size=.30); fall(S, 'near', 30, ((124, 24, 128), (142, 32, 148)), clock, push=push, size=.17, seed=4)
    open_sky(S, pp + [0, 1.6, 0], 3.); S.cam(cam)
def e2(S):
    H0, H1, H2 = .805, 1.665, 2.297; Y = .45                     # 68.43 first paw down and his head breaks through, 69.29 the second paw, 69.92 his whole weight. The picture opens a moment after the hit at 67.60: everything is already on its way
    S.sky('amber', sun=(-.83, .25, -.56), **AIR | dict(suni=10., hazed=150, haze0=26, mid=(1.02, .62, .37), top=(.46, .33, .37))); eye0, eye1 = np.array([159.4, 23.3, 139.6]), np.array([156.4, 23.15, 136.9]); L = wood(S, eye0, near=50, n=130000, clear=[(150, 132, 15), (160, 142, 13), (154, 126, 9), (145, 130, 9)], light=(143, 121), wide=24., view=[(eye0, (142, 26, 121), 84), (eye1, (143, 30, 122), 86)]); F = feet_at(HX, HZ, Y); fw = np.array([math.sin(Y), 0, math.cos(Y)]); sd = np.array([math.cos(Y), 0, -math.sin(Y)])
    rise = lambda t: curve([(-.42, 0), (-.06, .16), (.16, .32), (.45, .36), (H0, .56), (1.10, .60), (H1, .84), (1.85, .87), (H2, 1.03), (2.75, 1.), (3.5, 1.)], t); tre = lambda t: float(1.2 * np.exp(-3.4 * max(t, 0)) + .7 * np.exp(-6 * abs(t - H0)) + .6 * np.exp(-6 * abs(t - H1)) + 1.1 * np.exp(-5 * max(t - H2, 0)) * (t >= H2 - .04)); shk = lambda t, k: k * tre(t) * math.sin(47 * t + k)
    body = lambda t: (HX, HY - LOW * SC * (1 - rise(t)) + shk(t, .035), HZ, Y + .015 * math.sin(2 * t), curve([(-.4, 0), (.15, -.07), (H0, -.15), (1.2, -.13), (1.75, -.05), (H2 - .05, .05), (2.6, 0), (3.5, 0)], t), curve([(-.4, 0), (.4, .05), (H0, .075), (1.3, -.05), (H1, -.06), (2.2, .01), (3.5, 0)], t))
    def paw(k, side, tl, th, lift):
        a = F[k] + sd * side * 3.0 + fw * 1.4 - [0, 2.4, 0]; b = F[k] + sd * side * .5 + fw * .3
        def f(t): u = float(ss(tl, th, t)) ** 1.35; return a * (1 - u) + b * u + np.array([0, lift * math.sin(math.pi * min(u, 1)) ** 1.2, 0]) + sd * side * .4 * math.sin(math.pi * u)
        return f
    rear = lambda k, side: (lambda t: F[k] + sd * side * 1.6 * (1 - rise(t)) - [0, 2.0 * max(0, 1 - rise(t) * 1.25), 0]); feet = dict(FL=paw('FL', 1, .02, H0, 3.6), FR=paw('FR', -1, .92, H1, 3.2), BL=rear('BL', 1), BR=rear('BR', -1))
    head = lambda t: dict(dy=curve([(1.9, 0), (3.2, -.36), (3.5, -.38)], t), out=curve([(-.4, -1.45), (.25, -1.35), (H0, -.10), (1.1, .16), (1.9, .12), (2.35, .22), (3.3, .55), (3.5, .56)], t), pitch=curve([(-.4, .30), (.35, .25), (H0, -.12), (1.05, -.13), (1.9, .0), (2.4, .17), (3.3, .21)], t), yaw=curve([(0, 0), (H0, -.10), (1.6, -.26), (2.1, -.24), (3.0, .10), (3.5, .12)], t), roll=curve([(0, 0), (H0, .07), (1.3, .05), (2.2, 0), (3.2, -.09), (3.5, -.09)], t), lid=curve([(0, 1), (1.15, 1), (1.75, .42), (2.42, .40), (2.62, 1.), (2.80, 1.), (3.12, .42), (3.5, .38)], t))
    G = Giant(S, body, feet, head, sway=lambda t: (.05 * math.sin(5.2 * t) * math.exp(-.7 * max(t, 0)) + .035 * (rise(t + .1) - rise(t - .1)) * 8, .06 * math.sin(4.1 * t + 1) * math.exp(-.6 * max(t, 0)))); q = onshell(G, *BROW); pq = G.at(q, 0); lift = lambda t: LOW * SC * rise(t); H = Hill(S, L, G, lift, n=280, yaw=Y, eye=eye0, bare=(pq[0], pq[2], 2.1), burst=H0)
    P = Rig(S, [(-9, 'idle', 0, 1), (-.25, 'glide', 0, .8), (2.75, 'idle', 0, 1)], lambda t: T3(G.at(q, t)) @ TRS((0, 0, 0), Y + .30, .10 * math.sin(4.3 * t) * float(ss(-.2, .2, t) * (1 - ss(2.3, 2.9, t))), .24 * math.sin(3.4 * t + .3) * float(ss(-.2, .2, t) * (1 - ss(2.2, 2.9, t)))), faces=[(-9, 'surprised'), (1.9, 'happy')], hide=['sword'], blendt=.3)
    V_, F_ = ico(4); V_ = V_ * (1 + .10 * (fbm(V_[:, 0] * 3 + 9, V_[:, 2] * 3 + V_[:, 1] * 2 + 9, 3, 2)[:, None] - .5)); core = S.mesh('turf core', V_ * [7.4, 4.3, 7.4], F_, [S.vcol(rough=1., spec=.05)], col=np.array([.030, .015, .008]) * np.random.default_rng(1).uniform(.6, 1.5, (len(V_), 1))); S.move(core, lambda t: TRS((HX, HY - .2, HZ), s=(1, 1 - .97 * float(ss(.45, 1., rise(t))), 1)))      # dark earth inside the hill: nobody looks through it
    cam = lambda t: dict(eye=mix(eye0, eye1, float(ss(-.7, 3.2, t))) + np.array([.10, .22, .1]) * np.array([math.sin(39 * t), math.sin(46 * t + 1), math.sin(33 * t + 2)]) * .5 * tre(t), at=curve([(-.2, (142.0, 26.4, 121)), (.45, (142.0, 26.9, 121)), (1.1, (142.3, 28.2, 121.3)), (1.75, (142.7, 29.6, 121.7)), (2.4, (143.0, 30.3, 122)), (3.4, (143.0, 29.3, 122))], t), fov=float(curve([(0, 80), (2.3, 86), (3.5, 84)], t)), fstop=9, focus=float(mix(24, 17, float(ss(1., 2.6, t)))), roll=.6 * math.sin(1.1 * t))
    S.eyef = cam; edge(S, P); R = np.random.default_rng(12); D = []; se = nrm((eye0 - [HX, 0, HZ]) * [1, 0, 1]); seen = lambda o: o @ se > -.45
    for i in range(46):                                          # the crack all round him blows out dust on the hit, then it keeps pouring
        a = i * 2.4; o = np.array([math.sin(a), 0, math.cos(a)]); f_ = i < 22
        if seen(o): D.append((-.24 + .10 * R.random() if f_ else R.uniform(.1, 1.6), R.uniform(.8, 1.25) if f_ else R.uniform(1.1, 2.), np.array([HX, HY + (2.4 if f_ else .8), HZ]) + o * 9.8 * (1. if f_ else R.uniform(.95, 1.5)), o * (R.uniform(6, 12) if f_ else R.uniform(3, 7)) + [R.normal(), R.uniform(4., 9.) if f_ else R.uniform(.5, 2.4), 0], 1.3 if f_ else .7, R.uniform(4., 6.8) if f_ else R.uniform(2.6, 5.2), R.uniform(.32, .52) if f_ else R.uniform(.10, .26)))
    for k, h, n in (('FL', H0, 6), ('FR', H1, 6), ('FL', H2, 4), ('FR', H2, 4), ('BL', H2, 3)):
        for i in range(n): a = 6.283 * (i + R.random()) / n; o = np.array([math.sin(a), 0, math.cos(a)]); D.append((h - .03, R.uniform(1., 2.), feet[k](h) + o * 1.6 + [0, .5, 0], o * R.uniform(3, 6) + [0, R.uniform(.3, 1.4), 0], .6, R.uniform(2.2, 3.8), R.uniform(.28, .5)))
    hp = np.array([HX, HY + 3.4, HZ]) + fw * 10
    for i in range(7): D.append((H0 - .10 + .06 * R.random(), R.uniform(1., 1.8), hp + sd * R.uniform(-3, 3) + [0, R.uniform(-2, 1), 0], fw * R.uniform(2, 5) + sd * R.normal() * 3 + [0, R.uniform(0, 3), 0], .7, R.uniform(2.4, 4.2), R.uniform(.25, .45)))
    for t, p, v in sorted((q_ for q_ in H.land if seen(nrm((q_[1] - [HX, 0, HZ]) * [1, 0, 1]))), key=lambda x: -x[2])[:18]: D.append((t - .02, R.uniform(.9, 1.7), p + [0, .3, 0], (R.normal() * .8, R.uniform(.4, 1.2), R.normal() * .8), .5, R.uniform(1.4, 2.6), R.uniform(.2, .4)))
    dust(S, D, cam, col=(1.25, .69, .29), dark=(.40, .21, .11)); n = 1700; m = 700; ang = Y + R.normal(size=n) * 1.15; ang[m:] = R.random(n - m) * 6.283; rr = R.uniform(.80, 1.04, n); t0 = R.random(n) ** 1.5 * 2.3; t0[:m] = -.22 + .16 * R.random(m); t0[m:m + 350] = H0 - .12 + .12 * R.random(350); ang[m:m + 350] = Y + R.normal(size=350) * .30; off = np.stack([np.sin(ang) * rr * 3.35, np.full(n, 2.0), np.cos(ang) * rr * 3.5], 1); off = np.stack([math.cos(Y) * off[:, 0] - math.sin(Y) * off[:, 2], off[:, 1], math.sin(Y) * off[:, 0] + math.cos(Y) * off[:, 2]], 1); src = np.array([G.at(o, t) for o, t in zip(off, t0)]) + R.normal(size=(n, 3)) * .15; o_ = np.stack([np.sin(ang), 0 * ang, np.cos(ang)], 1); v0 = (o_ + [0, .5, 0] * R.uniform(-.4, 2.4, (n, 1))) * R.uniform(.3, 2.2, (n, 1)); src[:m] = [HX, HY + 2.6, HZ] + o_[:m] * R.uniform(8.6, 10.6, (m, 1)); v0[:m] = o_[:m] * R.uniform(.5, 5, (m, 1)) + np.stack([R.normal(size=m), R.uniform(4, 11.5, m), R.normal(size=m)], 1); v0[m:m + 350] = o_[m:m + 350] * R.uniform(2, 8, (350, 1)) + np.stack([R.normal(size=350), R.uniform(1, 6, 350), R.normal(size=350)], 1); src[m:m + 350, 1] += R.uniform(-1, 1.5, 350); gz = HY + .05
    def clods(j):
        def f(t, p0, ph): u = np.clip(t - t0[j], 0, None)[:, None]; p = src[j] + v0[j] * u - [0, 4.9, 0] * u * u; dn = p[:, 1] < gz; p[dn, 1] = gz; return p, np.where(u[:, 0] > 0, 1., 0.)
        return f
    j_ = R.permutation(n)                                         # mostly crumbs, some lumps, some torn tufts of grass
    for nm, j, sz, shp, cl in (('clods', j_[:1050], .11, 'mote', ((.20, .095, .04), (.13, .06, .026), (.26, .13, .055))), ('clods lumps', j_[1050:1250], .30, 'mote', ((.13, .062, .028), (.18, .085, .036))), ('clods tufts', j_[1250:], .30, 'leaf', ((.10, .12, .02), (.16, .16, .03), (.30, .14, .03)))): drift(S, nm, len(j), ((0, 0, 0), (1, 1, 1)), size=sz, cols=cl, shape=shp, burst=clods(j), spin=3.5, leaf=.45).visible_shadow = True
    flock(S, G.at((.5, 7.0, -.6), 0), n=16, t0=-.25, toward=(-.70, .45, -.60), size=1.2, speed=14); litter(S, L, (152, 22, 133), 17, 8000); grassy(S, L, (152, 22, 132), 9, 4500)
    rays(S, (136, 36, 114), (22, 9, 16), n=8, k=.14); fall(S, 'leaves', 260, ((130, 22, 104), (160, 48, 142)), lambda t: 1.6 * t, size=.28, vel=(-1.2, -1.2, 1.6)); S.area((168, 33, 140), (146, 28, 125), 14, (1., .80, .60), 6000); S.area(np.array([HX, 46, HZ]) + S.sundir * [11, 0, 11], (HX + 2, 31, HZ + 3), 4, (1., .80, .50), 17000); open_sky(S, np.array([141, 33.5, 124]), 2.6); open_sky(S, np.array([149, 28, 122]), 2.6); open_sky(S, pq + [0, 5, 0], 2.6); S.cam(cam)
BROW = (-1.45, 2.70)                                         # e2, e3: Pip stands out on the very front of the shell, over the old fellow's brow, with sky behind him
def stride(C, HD, V, gy, LAND=dict(FR=.84, BL=1.69, FL=2.53, BR=3.37), PER=3.38, SW=1.12):
    """four feet that walk under a body moving along C(t): planted while they carry, lifted in their turn"""
    fw = np.array([math.sin(HD), 0, math.cos(HD)])
    def foot(k):
        p = Giant.HIP[k]; off = np.array([math.cos(HD) * p[0] + math.sin(HD) * p[2], 0, -math.sin(HD) * p[0] + math.cos(HD) * p[2]]) * SC; ahead = V * (PER - SW) / 2 + (1.1 if k[0] == 'F' else .6); H = LAND[k]; spot = lambda n: (lambda q: np.array([q[0], gy(q[0], q[2]), q[2]]))(C(H + n * PER) + off + fw * ahead)
        def f(t):
            n = math.ceil((t - H) / PER - 1e-9); tl = H + n * PER; b, a = spot(n), spot(n - 1); u = np.clip((t - (tl - SW)) / SW, 0, 1); m = float(ss(0, .92, u)); up = float(ss(0, .42, u) * (1 - ss(.60, 1., u) ** 1.7)); return a * (1 - m) + b * m + [0, 1.95 * up - .32, 0]
        return f
    return {k: foot(k) for k in LAND}
def e3(S):
    V, PER, SW = 2.2, 3.38, 1.12; LAND = dict(FR=.84, BL=1.69, FL=2.53, BR=3.37); Z0 = 100.; X0 = 200. + V * 2.53; HD = -math.pi / 2 - .10; fw = np.array([math.sin(HD), 0, math.cos(HD)]); C = lambda t: np.array([X0, HY, Z0]) + fw * V * t
    S.sky('amber', sun=(.95, .32, .14), **AIR); eye = [np.array([172., 23.0, 119.]), np.array([183.0, 22.7, 109.4]), np.array([177.2, 22.9, 113.6])]; L = wood(S, (195, 34, 104), near=55, n=140000, trees=[(236, 84, 1., 1.05), (232, 134, 2.2, 1.), (206, 58, 4., 1.1), (262, 122, .5, 1.1), (178, 62, 2., .9)], clear=[(192, 100, 26), (180, 114, 14), (216, 92, 14), (200, 120, 10)], light=(200, 102), view=[((172, 23, 119), (202, 28, 102), 68), ((183.4, 23, 108.6), (194, 26, 103), 68)])
    G0 = {k: float(L.y(C(1.7)[0], C(1.7)[2], 34) or HY) for k in LAND}; gy = lambda x, z: L.y(x, z, 34) or HY
    def foot(k):
        p = Giant.HIP[k]; off = np.array([math.cos(HD) * p[0] + math.sin(HD) * p[2], 0, -math.sin(HD) * p[0] + math.cos(HD) * p[2]]) * SC; ahead = V * (PER - SW) / 2 + (1.1 if k[0] == 'F' else .6); H = LAND[k]; spot = lambda n: (lambda q: np.array([q[0], gy(q[0], q[2]), q[2]]))(C(H + n * PER) + off + fw * ahead)
        def f(t):
            n = math.ceil((t - H) / PER - 1e-9); tl = H + n * PER; b, a = spot(n), spot(n - 1); u = np.clip((t - (tl - SW)) / SW, 0, 1); m = float(ss(0, .92, u)); up = float(ss(0, .42, u) * (1 - ss(.60, 1., u) ** 1.7)); return a * (1 - m) + b * m + [0, 1.95 * up - .32, 0]
        return f
    feet = {k: foot(k) for k in LAND}; hit = lambda t: sum(math.exp(-4.5 * (t - H)) * (t >= H) * w for H, w in ((-.02, .5), (.84, .8), (1.69, .5), (2.53, 1.3), (3.36, .6))); w_ = 2 * math.pi / PER
    body = lambda t: (*(C(t) + [0, .28 * math.cos(2 * w_ * (t - .42)) - .06 - .16 * hit(t) * math.exp(-1), 0]), HD + .035 * math.sin(w_ * (t - .4)), .030 * math.sin(2 * w_ * (t - .1)), .055 * math.sin(w_ * (t + .02)))
    head = lambda t: dict(out=.35 + .10 * math.sin(2 * w_ * t), pitch=.02 + .07 * math.sin(2 * w_ * (t - .25)), yaw=.10 + .16 * float(ss(.6, 2.6, t)), roll=.05 * math.sin(w_ * t), lid=curve([(0, .22), (1.45, .22), (1.58, .95), (1.80, .20), (3.5, .2)], t))
    G = Giant(S, body, feet, head, sway=lambda t: (.03 * math.sin(2 * w_ * (t - .5)) + .02 * math.sin(5 * t) * hit(t), .045 * math.sin(w_ * (t - .5))), moss=30000, leaves=30000, legk=.45)
    q = onshell(G, .95, 3.0); wave = lambda t, P: ((-1.02 + .14 * math.sin(9.5 * t), 2.22 - .05 * math.sin(9.5 * t), .22), float(ss(.35, .75, t) * (1 - .8 * bump(2.40, 2.60, 2.90, t)))); P = Rig(S, [(-9, 'idle', 0, 1)], lambda t: T3(G.at(q, t)) @ TRS((0, 0, 0), HD + .72, .05 * math.sin(2 * w_ * t), .06 * math.sin(w_ * (t - .3))), faces=[(-9, 'happy'), (2.55, 'surprised'), (2.95, 'happy')], hide=['sword'], reach=dict(L=wave))
    shake = lambda t: np.array([.35 * math.sin(41 * t), math.sin(49 * t + 1), .35 * math.sin(37 * t + 2)]) * .055 * (hit(t) + .6 * math.exp(-4.5 * (t - 2.53)) * (t >= 2.53)); cam = lambda t: dict(eye=curve([(-.3, eye[0]), (1.1, mix(eye[0], eye[1], .42)), (2.30, eye[1]), (2.62, eye[1]), (2.99, eye[2]), (3.7, eye[2] + [-.7, .1, .5])], t) + shake(t), at=curve([(0, C(0) + [-3, 5.5, 2]), (1.2, C(1.2) + [-4, 5.4, 2.5]), (2.1, C(2.1) + [-5.0, 4.6, 3.0]), (2.62, C(2.62) + [-6.0, 4.2, 3.2]), (3.02, C(3.02) + [-6.5, 8.6, 1.6]), (3.5, C(3.5) + [-6.5, 8.6, 1.6])], t), fov=float(curve([(-.3, 68), (2.1, 72), (2.55, 74), (3.0, 60), (3.6, 57)], t)), fstop=10, focus=float(curve([(0, 24), (1.2, 19), (2.5, 10), (2.9, 17), (3.5, 17)], t)), roll=1.2 * math.sin(.9 * t + .4))
    S.eyef = cam; edge(S, P); R = np.random.default_rng(5); D = []
    for k, H in LAND.items():
        for n in (0, -1):
            h = H + n * PER
            if h < -1.2 or h > S.T: continue
            for i in range(9 if (k == 'FL') else 5): a = 6.283 * (i + R.random()) / 7; o = np.array([math.sin(a), 0, math.cos(a)]); D.append((h - .04, R.uniform(1.1, 2.2), feet[k](h) + o * 2.2 + [0, .45, 0], o * R.uniform(3, 7) + [0, R.uniform(.3, 1.6), 0], .7, R.uniform(2.2, 4.2), R.uniform(.35, .7)))
    dust(S, D, cam); litter(S, L, (190, 22, 106), 26, 15000); grassy(S, L, (186, 22, 109), 12, 5000); H0 = 2.53; pf = feet['FL'](H0); n = 520; a = R.random(n) * 6.283; r0 = R.uniform(1.8, 5.5, n); p0 = pf + np.stack([np.sin(a) * r0, np.full(n, .05), np.cos(a) * r0], 1); burstleaves(S, 'kick', p0, np.full(n, H0) + (r0 - 1.8) * .018, np.stack([np.sin(a), 0 * a, np.cos(a)], 1) * R.uniform(1.5, 5, (n, 1)) + np.stack([0 * a, R.uniform(2.0, 6.5, n) * np.exp(-(r0 - 1.8) / 4), 0 * a], 1), size=.30)
    for k, H, m in (('FR', .84, 160), ('BL', 1.69, 120)): a = R.random(m) * 6.283; r0 = R.uniform(1.8, 4, m); burstleaves(S, 'kick' + k, feet[k](H) + np.stack([np.sin(a) * r0, 0 * a + .05, np.cos(a) * r0], 1), np.full(m, H), np.stack([np.sin(a) * 3, R.uniform(1.5, 5, m), np.cos(a) * 3], 1), size=.30, seed=int(H * 10))
    rays(S, (206, 40, 92), (24, 8, 16), n=10); fall(S, 'leaves', 420, ((168, 22, 82), (216, 50, 124)), lambda t: t, size=.30, vel=(-1.4, -1.5, .8)); birds(S, n=8, center=(215, 62, 80), r=22, size=.9); S.area((184, 40, 126), (200, 28, 102), 14, (1., .66, .42), 4600); open_sky(S, lambda t: C(t) + [-5, 14, 0], 1.); open_sky(S, lambda t: C(t) + [2, 9, 8], 1.); S.cam(cam)
def burstleaves(S, name, p0, t0, v0, size=.25, seed=3, drag=2.2, fallv=1.3, floor=None):
    """leaves that lie on the ground until t0, then are flung up with speed v0, slow down in the air and flutter down again"""
    R = np.random.default_rng(seed); n = len(p0); ph = R.random((n, 4)) * 6.283; sz = size * R.uniform(.6, 1.4, n); V, F = leafshape(); V = (V - [0, .5, 0]) * [1.3, 1, 1]; nv = len(V); fl = p0[:, 1] if floor is None else np.full(n, floor)
    def f(t):
        u = np.clip(t - t0, 0, None); e = (1 - np.exp(-drag * u)) / drag; p = p0 + v0 * e[:, None]; p[:, 1] -= fallv * np.clip(u - e, 0, None) * 1.6; on = np.clip(u * 5, 0, 1); p[:, 0] += .35 * on * np.sin(3 * u + ph[:, 0]); p[:, 2] += .35 * on * np.cos(2.6 * u + ph[:, 1]); low = p[:, 1] < fl; p[low, 1] = fl[low]; air = np.where(low & (u > .3), .15, 1.) * on; sp = 7 * np.exp(-1.0 * u) * u + 1.5 * u; a, b, g = (sp + ph[:, 0]) * air, (sp * .7 + ph[:, 1] - 3.1) * air * .8, ph[:, 2]
        v = V[None] * (sz * clear_lens(S, t, p))[:, None, None]; x, y, z = v[..., 0], v[..., 2], v[..., 1]; ca, sa, cb, sb, cg, sg = [q[:, None] for q in (np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(g), np.sin(g))]; x, z = cg * x + sg * z, -sg * x + cg * z; y, z = ca * y - sa * z, sa * y + ca * z; x, y = cb * x - sb * y, sb * x + cb * y; return (np.stack([x, y, z], -1) + p[:, None]).reshape(-1, 3)
    return deform(S, name, f, (F[None] + (np.arange(n) * nv)[:, None, None]).reshape(-1, 3), [S.vcol(rough=.6, leaf=.6)], col=np.repeat(AMBER[R.integers(0, 5, n)] * R.uniform(.7, 1.2, (n, 1)), nv, 0))
def spark(S, name, p, t0, k=1., away=(0, 0, 0)):
    """the picture of a blow: a thin ring of light that opens round the blade, and sparks thrown out of it"""
    n = 56; a = np.linspace(0, 2 * np.pi, n, endpoint=False); j = np.roll(np.arange(n), -1); i = np.arange(n); w = .972 + .020 * np.sin(2 * a + 1); P = np.concatenate([np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([np.cos(a), np.sin(a), 0 * a], 1) * w[:, None]]); T = np.concatenate([np.stack([i, j, i + n], 1), np.stack([j, j + n, i + n], 1)]); m = S.light_mat((1., .62, .24), 5.); m = m.copy() if hasattr(m, 'copy') else m; o = S.mesh(name + ' ring', P, T, [m]); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; q = 1 / FPS
    def f(t): z = nrm(np.array(S.eyef(t)['eye']) - p); x = nrm(np.cross([0, 1, 0], z)); M = np.eye(4); M[:3, :3] = np.stack([x, np.cross(z, x), z], 1) * (k * (.40 + .85 * (1 - math.exp(-11 * max(t - t0, 0)))) if t0 - .5 * q < t < t0 + .24 else 1e-3); M[:3, 3] = p + z * .5; return M
    S.move(o, f)
    if hasattr(m, 'node_tree'): e = [x for x in m.node_tree.nodes if x.type == 'EMISSION'][0].inputs['Strength']; S.each(e, lambda t: 1.9 * float(np.clip(1 - (t - t0) / .17, 0, 1)) ** 1.6 if t >= t0 - .5 * q else 0.)
    N = int(70 * k); R = np.random.default_rng(int(t0 * 100)); v = nrm(R.normal(size=(N, 3))) * R.uniform(2, 11, (N, 1)) + np.asarray(away) * 4 + [0, 1.5, 0]; life = R.uniform(.12, .38, N)
    def burst(t, p0, ph): u = np.clip(t - t0, 0, None); return p + v * float((1 - np.exp(-5 * u)) / 5) - np.array([0, 1., 0]) * 3 * u * u, np.where((t >= t0 - .5 * q) & (u < life), 1 - .8 * u / life, 0.)
    drift(S, name, N, ((0, 0, 0), (1, 1, 1)), size=.075, shape='mote', glow=5., cols=((1., .50, .12), (1., .70, .30)), burst=burst)
def e4(S):
    O = np.array([202., 0, 102.]); th = math.radians(36); r, d = np.array([math.cos(th), 0, math.sin(th)]), np.array([math.sin(th), 0, -math.cos(th)]); W0_ = lambda u, v: O + r * u + d * v + [0, 23, 0]; S.sky('amber', sun=(math.sin(th - .92) * .95, .33, -math.cos(th - .92) * .95), **AIR)
    L = wood(S, (200, 34, 108), near=55, n=140000, trees=[(214, 82, 1., 1.05), (232, 100, 2.2, 1.), (196, 62, 4., 1.1), (246, 72, .5, 1.1), (180, 84, 2., .9)], clear=[(200, 104, 13), (194, 112, 11), (206, 97, 9)], light=(202, 102), view=[(W0_(-4.6, -7.2), W0_(-3, .4), 66), (W0_(-1, -7.4), W0_(.6, .4), 62), (W0_(2.6, -6.5), W0_(1, .4), 60), (W0_(-1.3, -5.2), W0_(1.25, .4), 60)]); gy = lambda p: L.y(p[0], p[2], 34) or HY
    def W(u, v, h=0.): p = O + r * u + d * v; return np.array([p[0], gy(p) + h, p[2]])
    H1, H2, H3, END = 1.17, 1.49, 2.54, 2.86
    pu = lambda t: curve([(-.3, -6.6), (0, -4.6), (.62, 1.0), (.95, 1.45), (H1, 1.95), (1.42, 1.9), (H2, 1.55), (1.95, 1.75), (2.3, 1.55), (H3, 1.35), (2.9, 1.3), (3.6, 1.3)], t); pv = lambda t: curve([(-.3, .9), (.62, .3), (1.2, .2), (H2, .55), (1.95, .3), (H3, .1), (3.6, .1)], t)
    ang = lambda a, b: math.atan2(*(lambda q: (q[0], q[2]))(r * a + d * b)); Y = np.unwrap([ang(1, 0), ang(1, -.1), ang(1, -.80), ang(1, -.95), ang(-1, -.80), ang(-1, -.95), ang(-.2, -1), ang(1, -1.05), ang(.8, -1), ang(-.3, -1)]); yw = lambda t: curve([(-.3, Y[0]), (.62, Y[1]), (.95, Y[2]), (H1, Y[2]), (H1 + HOLD, Y[3]), (H2, Y[4]), (H2 + HOLD, Y[5]), (1.98, Y[6]), (2.28, Y[7]), (H3 + HOLD, Y[7]), (2.72, Y[8]), (2.98, Y[9]), (3.6, Y[9])], t); HOLD = 2 / FPS
    hop = lambda t: .85 * math.sin(math.pi * np.clip((t - 2.26) / .58, 0, 1)) + .35 * math.sin(math.pi * np.clip((t - 1.72) / .40, 0, 1))
    swing = lambda clip, h, c, v=1.: [(h - c, clip, 0, v), (h, clip, c, .04), (h + HOLD, clip, c + .004, v)]         # the blade meets the hog at second c of the swing, both hang there for two pictures, then it goes through
    P = Rig(S, [(-9, 'run', 0, 1), (-.04, 'roll', 0, 1), (.60, 'idle', 0, 1), *swing('attack', H1, .125), *swing('attack2', H2, .115), (1.80, 'idle', 0, 1), *swing('attack3', H3, .315), (2.92, 'idle', 0, 1)], lambda t: T3(W(pu(t), pv(t), hop(t))) @ TRS((0, 0, 0), yw(t)), faces=[(-9, 'determined'), (3.0, 'smug')], blendt=.07)
    def meet(h, lx, lz, far=2.08): y = yw(h); a = np.array([math.cos(y) * lx + math.sin(y) * lz, 0, -math.sin(y) * lx + math.cos(y) * lz]); a = nrm(a) * far; return pu(h) + a @ r, pv(h) + a @ d
    def hog(name, keys, tl, hit, vel, at, up=.0):
        """rolls along keys [(t, u, v)] into the blade, hangs on it for two pictures, then is shot away, tumbling, and is out of the picture within a third of a second"""
        K = [(k[0], np.array([k[1], k[2]])) for k in keys] + [(hit, np.array(at))]; go = hit + HOLD
        def pos(t):
            if t > hit: q = max(t - go, 0); u = K[-1][1] + np.array(vel[:2]) * q; return W(at[0], at[1], up) + r * vel[0] * q + d * vel[1] * q + np.array([.05 * math.sin(150 * t) * (q == 0), vel[2] * q - 4.9 * q * q, 0])
            u = curve(K, t); return W(u[0], u[1], up * float(ss(hit - .22, hit, t)))
        def path(t):
            tt = min(t, hit - .03); v = pos(tt + .02) - pos(tt - .02); y = yaw_of(v) if np.linalg.norm(v[[0, 2]]) > .02 else yaw_of(W(pu(t), pv(t)) - pos(t)); M = T3(pos(t)) @ TRS((0, 0, 0), y, s=1.22 if t < go + .5 else 1e-3)
            if t > go: M = M @ T3((0, .75, 0)) @ rot((1, .25, .15), -19. * (t - go)) @ T3((0, -.75, 0))
            return M
        A = Actor(S, 'bramblehog', tl, path, name=name, loop=('roll',), blendt=.08); return pos
    m1, m2, m3 = meet(H1, -.10, 1.45), meet(H2, .10, 1.43), meet(H3, -.20, 1.45, 2.0)
    A = hog('hogA', [(-.3, 7.5, -.5), (0, 3.6, -.7), (.31, -1.4, -1.3), (.62, -6.2, -4.2), (.95, -9.5, -8.2), (1.4, 0, -13), (1.75, 11.5, -8.5), (2.15, 8.2, -2.6)], [(-9, 'roll', 0, 1.2), (H3, 'hurt', 0, .8)], H3, (25., 7., 8.5), m3, .55)
    Bp = hog('hogB', [(-.3, 9.6, 1.2), (0, 9.2, 1.1), (.50, 9.4, 1.0), (.80, 7., .3)], [(-9, 'trot', 0, 1.4), (.02, 'telegraph', 0, 1.), (.52, 'roll', 0, 1.2), (H1, 'hurt', 0, .8)], H1, (19., 6., 6.5), m1, .25)
    Cc = hog('hogC', [(-.3, -5.6, 7.4), (.55, -6.8, 4.6), (.95, -5.6, 1.4)], [(-9, 'trot', 0, 1.2), (.60, 'telegraph', 0, 2.), (.90, 'roll', 0, 1.2), (H2, 'hurt', 0, .8)], H2, (-19., 6., 7.), m2, .25)
    hitk = lambda t: sum(math.exp(-7 * (t - h)) * (t >= h) * w for h, w in ((.31, .3), (H1, .8), (H2, .8), (H3, 1.4))); sh = lambda t: np.array([.5 * math.sin(43 * t), math.sin(51 * t + 1), .5 * math.sin(37 * t + 2)]) * .05 * hitk(t)
    def cam(t):
        eu = curve([(-.2, -4.6), (.62, -1.2), (1.2, 1.2), (1.6, 2.6), (2.5, .2), (3.6, -1.3)], t); ev = curve([(-.2, -7.2), (.62, -7.4), (1.35, -6.9), (2.4, -6.1), (2.8, -5.6), (3.6, -5.2)], t); eh = curve([(-.2, 1.1), (.7, .9), (1.4, 1.35), (2.35, 1.2), (2.7, .75), (3.6, .85)], t); au = curve([(-.2, -3.0), (.31, -1.6), (.62, .4), (1.0, 2.6), (1.3, 2.7), (1.52, 1.1), (1.9, .6), (2.3, .7), (2.6, 1.5), (3.6, 1.25)], t); return dict(eye=W(eu, ev, eh) + sh(t), at=W(au, .4, curve([(-.2, 1.25), (1.2, 1.5), (2.35, 1.85), (2.66, 2.35), (3.0, 1.75), (3.6, 1.62)], t)), fov=float(curve([(-.2, 62), (1.2, 58), (2.4, 62), (2.7, 60), (3.6, 47)], t)), focus=W(pu(t), pv(t), 1.2), fstop=2.2, roll=curve([(-.2, -3), (.62, 2), (1.4, -3), (2.5, 3.5), (3.6, 0)], t))
    S.subj = lambda t: W(pu(t), pv(t), hop(t) + 1.7); S.eyef = cam; R = np.random.default_rng(2); D = []; N0, T0, V0 = [], [], []
    for h, m_, k in ((H1, m1, 1.), (H2, m2, 1.01), (H3, m3, 1.35)): spark(S, 'hit%d' % int(h * 100), mix(W(pu(h), pv(h), hop(h) + 1.25), W(*m_, 1.15), .60), h, k, away=nrm(W(*m_) - W(pu(h), pv(h))))          # contact
    def trail(pos, t0, t1, n, k=1., w=.5):
        for t in np.sort(R.uniform(t0, t1, n)): p = pos(t); v = (pos(t + .02) - pos(t - .02)) / .04; N0.append(p + [R.normal() * w, .05, R.normal() * w]); T0.append(t); V0.append(-v * R.uniform(-.15, .30) + np.cross(v, [0, 1, 0]) * R.normal() * .16 + [0, R.uniform(1.5, 5.5) * k, 0])
    def ring(p, t, n, sp, up): 
        for a in R.random(n) * 6.283: rr = R.uniform(.3, 2.6); o = np.array([math.sin(a), 0, math.cos(a)]); N0.append(p + o * rr + [0, .05, 0]); T0.append(t + rr * .02 - .02); V0.append(o * R.uniform(.4, 1.) * sp + np.cross(o, [0, 1, 0]) * R.uniform(.3, 1.) * sp * .8 + [0, R.uniform(.25, 1.) * up, 0])
    pp = lambda t: W(pu(t), pv(t)); trail(pp, .0, .62, 110, .7); trail(A, 0, 1.0, 190); trail(A, 2.0, H3, 130); trail(Bp, .52, H1, 130); trail(Cc, .86, H2, 130); ring(pp(H1) + r * 1.1, H1, 110, 5, 5); ring(pp(H2) - r * 1.1, H2, 110, 5, 5); ring(pp(H3), H3, 520, 9, 9.5); burstleaves(S, 'torn', np.array(N0), np.array(T0), np.array(V0), size=.24)
    for f, a, b, n in ((A, 0, .9, 8), (A, 2.05, H3, 5), (Bp, .55, H1, 6), (Cc, .9, H2, 6), (pp, 0, .6, 4)):
        for t in np.linspace(a, b, n): D.append((t, R.uniform(.7, 1.3), f(t) + [0, .35, 0], (R.normal() * .5, R.uniform(.3, 1), R.normal() * .5), .35, R.uniform(1., 1.8), R.uniform(.25, .45)))
    for i in range(12): a = i * .5236; o = np.array([math.sin(a), 0, math.cos(a)]); D.append((H3 - .02, R.uniform(.8, 1.5), pp(H3) + o * 1.4 + [0, .4, 0], o * R.uniform(3, 6) + [0, .8, 0], .6, R.uniform(1.6, 2.4), R.uniform(.16, .28)))
    dust(S, D, cam); litter(S, L, W(0, -1), 15, 17000, size=(.16, .34)); grassy(S, L, W(0, -3), 9, 4500); rays(S, W(3, 12, 12), (16, 8, 12), n=9); fall(S, 'leaves', 260, (W(0, 2) - [14, 0, 14], W(0, 2) + [14, 14, 14]), lambda t: 1.3 * t, size=.24, vel=(-1.4, -1.5, .8)); S.area(W(-5, -10, 9), W(1, 0, 1), 8, (1., .72, .52), 1000); open_sky(S, pp(2.9) + [0, 1.5, 0], 2.9); open_sky(S, pp(1.2) + [0, 1., 0], 1.2); S.cam(cam)
def feather(S, P, k=1.15, glow=60., tilt=(-.5, .0, -.35)):
    """the Gale Feather in his right hand, with a breath of cool light"""
    def M(t): E = P.M('body/armR/elbowR', t); h = (E @ np.append(P.hand('R'), 1))[:3]; R_ = P.path(t).copy(); R_[:3, 3] = h; return R_ @ TRS((0, 0, 0), *(tilt(t) if callable(tilt) else tilt)) @ TRS(s=k) @ T3((.30, .42, 0))
    A = Actor(S, 'galeFeather', path=M, emitk=.45); S.lamp(lambda t: (M(t) @ np.array([0, 0, .25, 1]))[:3], (.62, .90, 1.), glow, .2); return M
def ribbon(S, name, f, n=26, dt=.03, w=.05, col=(.75, .95, 1.), k=.6, env=lambda t: 1.):
    """a thread of wind that trails behind a moving point f(t)"""
    def g(t):
        Q = np.array([f(t - i * dt) for i in range(n)]); d = nrm(np.gradient(Q, axis=0)); e = nrm(np.array(S.camf(t)['eye']) - Q); s_ = nrm(np.cross(d, e)) * (w * env(t) + 1e-5) * np.linspace(1, 0, n)[:, None] ** .7; return np.concatenate([Q - s_, Q + s_])
    i = np.arange(n - 1); T = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]); o = deform(S, name, g, T, [S.light_mat(col, k)]); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
def e5(S):
    az = math.radians(200); dr = np.array([math.sin(az), 0, -math.cos(az)]); sd = np.array([-dr[2], 0, dr[0]]); C0 = np.array([150., 62., 70.]); H = 1.69; S.sky('amber', sun=(-.90, .34, .30), **AIR | dict(hazed=165, haze0=26, suni=8.))
    L = wood(S, C0 + dr * 20, near=45, n=150000, forest=.3, light=(142, 92), wide=17, gap=(168, 234), hole=(139, 100, 12), clear=[(136, 144, 10)], view=[(C0 + dr * a_ + sd * 5.5 + [0, 1, 0], C0 + dr * b_, 70) for a_, b_ in ((11, 3), (9.5, 6), (8.4, 9.5), (8.2, 13), (10, 18), (15, 24), (21, 30))]); hd = yaw_of(dr); VR = 8.0; R0_ = 17.05 - VR * H
    veer = lambda t: .95 * float(ss(H + .25, H + 1.35, t)); TR = np.cumsum([(dr * math.cos(veer(H + i / 240)) + sd * math.sin(veer(H + i / 240))) * (4.2 + (VR - 4.2) * math.exp(-2.5 * i / 240)) / 240 for i in range(500)], 0)      # in the air he swings out to the right, over the open wood
    def pos(t):
        if t <= H: return C0 + dr * (R0_ + VR * max(t, -.5)) + [0, .16, 0]
        q = t - H; return C0 + dr * 17.05 + TR[int(np.clip(q * 240, 0, len(TR) - 1))] + [0, .16 + 3.1 * q - 1.75 * q * q, 0]
    lean = lambda t: .12 * float(ss(0, .3, t)) + .88 * float(ss(H + .10, H + .85, t))                       # from the run into lying on the wind
    P = Rig(S, [(-9, 'run', .1, .87), (H - .16, 'jump', .12, .45), (H + .42, 'glide', 0, .45)], lambda t: T3(pos(t)) @ TRS((0, 0, 0), hd - veer(t), 0, 0) @ T3((0, 1.15, 0)) @ TRS((0, 0, 0), 0, lean(t), .16 * bump(H + .25, H + .85, H + 1.9, t)) @ T3((0, -1.15, 0)), faces=[(-9, 'neutral'), (.40, 'happy'), (H - .3, 'determined'), (H + .3, 'happy')], hide=['sword'], blendt=.30, reach=dict(R=lambda t, P: ((1.05, 1.42 + .05 * math.sin(5 * t), -.80 * float(ss(H + .1, H + .7, t))), float(ss(H - .05, H + .45, t))), L=lambda t, P: ((-1.40, 1.20 - .05 * math.sin(5 * t), .42), float(ss(H - .05, H + .45, t)))), joints={k: (lambda t, a=a: rot((1, 0, 0), a * float(ss(H + .15, H + .8, t)) + .10 * math.sin(6 * t + 9 * a) * float(ss(H + .5, H + .9, t)))) for k, a in (('legL', .55), ('legR', .80))} | {'body/head': lambda t: rot((0, 1, 0), -.62 * float(ss(H + .45, H + 1.1, t))) @ rot((1, 0, 0), -.70 * float(ss(H + .2, H + .9, t)))}); feather(S, P, tilt=lambda t: (mix(-.5, 0., float(ss(H - .05, H + .4, t))), -1.05 * float(ss(H, H + .6, t)), -.35))
    up = lambda r_, s_, h: C0 + dr * r_ + sd * s_ + [0, h, 0]; e = [(-.3, up(11.6, 4.8, .55)), (.35, up(9.9, 5.8, .7)), (.80, up(8.4, 6.0, 1.2)), (1.2, up(8.2, 5.4, 2.0)), (H, up(9.8, 4.6, 2.7)), (2.2, up(14.0, 4.7, 4.6)), (2.8, up(17.6, 6.2, 6.0)), (3.7, up(20.4, 8.0, 6.3))]
    at = lambda t: pos(t) + curve([(-.3, (0, 1.42, 0)), (.45, (0, 1.62, 0)), (.8, (0, 1.58, 0)), (1.25, (0, 1.45, 0)), (H, (0, 1.7, 0)), (2.05, (0, 1.7, 0)), (2.6, (0, 1.1, 0)), (3.4, (0, .48, 0)), (3.6, (0, .42, 0))], t) + dr * float(curve([(-.3, 0), (.7, .3), (1.2, 1.6), (H, 1.6), (2.4, 1.2), (3.6, 1.0)], t)); cam = lambda t: dict(eye=curve(e, t) + wob(t, .05), at=at(t), fov=float(curve([(-.3, 52), (.8, 62), (1.25, 66), (H, 66), (2.6, 65), (3.6, 64)], t)), focus=pos(t) + [0, 1.3, 0], fstop=4., roll=float(curve([(-.3, 0), (1.2, 1.5), (2.2, -4), (3.6, -3)], t)))
    S.eyef = cam
    # far below, Old Rootback walks on
    d5 = np.array([-1., 0, 0]); hr = yaw_of(d5); C5 = lambda t: np.array([ROOT5[0], L.y(*ROOT5, 34) or HY, ROOT5[1]]) + d5 * 2.4 * t; G = Giant(S, lambda t: (*C5(t), hr + .035 * math.sin(1.86 * t), .03 * math.sin(3.7 * t), .055 * math.sin(1.86 * t)), stride(C5, hr, 2.4, lambda x, z: L.y(x, z, 34) or HY), lambda t: dict(out=.4, yaw=.15, pitch=-.05, lid=.3), moss=9000, leaves=9000, legk=.45, coarse=.045)
    clock = lambda t: t if t < H else H + .30 * (t - H) + .7 * (1 - math.exp(-(t - H) / .4)) * .4; fall(S, 'leaves', 420, (C0 + dr * 20 - [16, 22, 16], C0 + dr * 20 + [16, 12, 16]), clock, size=.24, vel=(-1.2, -.8, .6)); n = 90; R = np.random.default_rng(3); t0 = R.uniform(.0, H, n); p0 = np.array([pos(t) for t in t0]) + np.stack([R.normal(size=n) * .35, 0 * t0, R.normal(size=n) * .35], 1); burstleaves(S, 'steps', p0, t0, -dr * R.uniform(.3, 1.8, (n, 1)) + [0, 1.6, 0], size=.18); D_ = C0 + [0, .16, 0]; m = 1500; q = 2 + 15 * R.random(m) ** .5; a = R.random(m) * 6.283; sprout(S, 'deck leaves', leafshape(), np.stack([D_[0] + q * np.sin(a), 0 * a + D_[1] + .03, D_[2] + q * np.cos(a)], 1), R.normal(size=(m, 3)) * [1, .2, 1], np.array([0, 1., 0]) + R.normal(size=(m, 3)) * .3, R.uniform(.14, .34, m), AMBER[R.integers(0, 5, m)] * R.uniform(.5, 1.1, (m, 1)), wide=1.3, leaf=.35)
    rays(S, C0 + dr * 34 - [0, 20, 0], (20, 14, 20), n=10, k=.12); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 2.6); S.cam(cam)
ROOT5 = (141.5, 145.5)
def e6(S):
    K = [(-.4, (243, 39.5, 85)), (0, (238, 38.6, 88.5)), (.9, (223.5, 36.6, 97.5)), (1.8, (208.5, 35.2, 100.)), (2.6, (195.5, 35.0, 105.)), (3.4, (184, 32.0, 113.5)), (3.9, (178, 28.5, 118))]; pos = lambda t: curve(K, t); vel = lambda t: (pos(t + .04) - pos(t - .04)) / .08; S.sky('amber', sun=(.88, .30, -.42), **AIR | dict(hazed=190, haze0=26))
    L = wood(S, (210, 36, 102), near=50, n=200000, trees=[(214, 82, 1., 1.05), (203, 121, 2.2, 1.), (234, 112, 4., 1.), (190, 88, .5, .95), (228, 66, 2., 1.1), (252, 130, 1.4, 1.), (268, 84, 3., 1.05)], light=(205, 102), wide=7, view=[(np.array(b) + (np.array(b) - a) * [.3, 0, .3], a, 100) for (_, a), (_, b) in zip(K, K[1:])]); hd = lambda t: yaw_of(vel(t)); turn_ = lambda t: float(np.clip(((hd(t + .15) - hd(t - .15) + math.pi) % (2 * math.pi) - math.pi) / .3 * .9, -.7, .7)); spin = lambda t: 2 * math.pi * float(ss(1.35, 2.32, t)); pit = lambda t: .30 - .9 * float(nrm(vel(t))[1]) * .6 + .25 * float(ss(2.7, 3.5, t))
    path = lambda t: T3(pos(t)) @ TRS((0, 0, 0), hd(t), pit(t), 0) @ T3((0, 1.2, 0)) @ rot((0, 0, 1), -turn_(t) * 1.0 + spin(t)) @ T3((0, -1.2, 0)); P = Rig(S, [(-9, 'glide', 0, 1)], path, faces=[(-9, 'neutral'), (.9, 'happy'), (2.6, 'neutral')], hide=['sword']); feather(S, P)
    c = lambda t: pos(t) + [0, 1.4, 0]; fr = lambda t: (lambda f: (f, np.array([f[2], 0, -f[0]])))(nrm(vel(t) * [1, .3, 1]))
    def cam(t):
        f, q = fr(t); s_ = curve([(-.3, 3.6), (.9, 2.6), (1.9, -1.6), (2.7, -3.2), (3.6, -3.0)], t); a = curve([(-.3, 7.0), (1.4, 6.2), (2.4, 6.4), (3.6, 8.2)], t); h = curve([(-.3, -.6), (1.0, -.9), (2.2, .5), (3.6, 2.0)], t); return dict(eye=c(t) + f * a + q * s_ + [0, h, 0] + wob(t * 1.6, .16), at=c(t) + f * .9 + q * (-.5 * np.sign(s_) * min(1, abs(s_))) , fov=float(curve([(-.3, 58), (1.8, 50), (3.6, 56)], t)), focus=c(t), fstop=2.4, roll=float(curve([(-.3, -7), (1.0, -3), (2.2, 6), (3.6, 3)], t)))
    S.eyef = cam
    for i, (a, b, h, ph, sz, sp) in enumerate(((-6.5, 7.9, 1.2, 1.42, .85, 1.), (-3.62, -6.72, 2.99, .37, .85, 1.15), (-1.6, -4.9, -1.5, 4., .75, .9), (-5.2, 7.8, -3.6, 2.12, .85, 1.05), (-5.4, -8.9, 1.1, 3.75, .85, 1.))):
        def g(t, a=a, b=b, h=h, ph=ph):
            f, q = fr(t); w = float(ss(1.3, 2.4, t)); an = ph + 2.6 * t; o = f * (a + .7 * math.sin(1.9 * t + ph)) + q * (b + .6 * math.sin(2.3 * t + ph)) + np.array([0, h + .55 * math.sin(3.1 * t + ph), 0]); return c(t) + o
        A = Actor(S, 'glimmerwing', [(-9, 'hover', ph * .2, sp)], (lambda t, g=g, ph=ph, sz=sz: T3(g(t)) @ TRS((0, 0, 0), hd(t) + .3 * math.sin(2 * t + ph), .18, .22 * math.sin(2.3 * t + ph), sz) @ T3((0, -.9, 0))), name=f'glim{i}', emitk=1.4, loop=('hover',))
    fall(S, 'leaves', 900, ((176, 22, 76), (250, 50, 126)), lambda t: t, size=.24, vel=(-1.4, -1.5, .8)); m = 260; drift(S, 'gold', m, ((178, 26, 80), (246, 46, 122)), vel=(-.4, .1, .2), size=.06, shape='mote', glow=2.2, cols=((1., .50, .12), (1., .62, .20))); rays(S, (212, 38, 100), (34, 7, 17), n=22, length=90, k=.17, width=(1., 3.6)); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 1.); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 2.8); S.cam(cam); S.lamp(lambda t: cam(t)['eye'] + np.array([0, 1.2, 0]), (1., .74, .5), 260, .6)
    hR = lambda t: (P.M('body/armR/elbowR', t) @ np.append(P.hand('R'), 1))[:3]; hL = lambda t: (P.M('body/armL/elbowL', t) @ np.append(P.hand('L'), 1))[:3]; [ribbon(S, 'wind%d' % i, h, k=.22, w=.022, n=20, env=lambda t: bump(1.35, 1.9, 2.75, t)) for i, h in enumerate((hR, hL))]
AIR = dict(suni=9., haze=(.40, .235, .215), hazes=(2.1, .98, .34), hazed=200, haze0=26, glowk=2.6)
SKY = dict(sun=SUN, **AIR)
SHOT = {'e1': (e1, 'amber'), 'e2': (e2, 'amber'), 'e3': (e3, 'amber'), 'e4': (e4, 'amber'), 'e5': (e5, 'amber'), 'e6': (e6, 'amber')}
def light_load(S):
    """last thing before drawing: the plans are thrown away, only the scene stays (memory)"""
    def go(): import gc, ctypes; S.levels.clear(); S.actors = []; S.hooks[:] = []; S.camf = S.eyef = S.subj = None; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
    S.later(go)
if __name__ == '__main__': n = sys.argv.pop(1); S = Stage(n, sky='amber', **SKY); SHOT[n][0](S); light_load(S); S.go(); import resource; print('most memory %.1f GB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
