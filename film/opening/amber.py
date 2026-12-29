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
def sprout(S, name, shape, pos, axis, normal, size, col, leaf=.5, rough=.6, spec=.25, dark=.55, wide=1.):
    """thousands of single leaves or blades in one mesh: each grows from pos along axis, its face toward normal"""
    P, T = shape; ax = nrm(axis); sd = nrm(np.cross(ax, normal)); nn = np.cross(sd, ax); size = np.broadcast_to(size, (len(pos),))[:, None, None]; V = pos[:, None] + size * (P[None, :, :1] * wide * sd[:, None] + P[None, :, 1:2] * ax[:, None] + P[None, :, 2:] * nn[:, None]); n = len(P)
    F = (T[None] + (np.arange(len(pos)) * n)[:, None, None]).reshape(-1, 3); c = col[:, None] * (dark + (1 - dark) * P[None, :, 1:2]) ; return S.mesh(name, V.reshape(-1, 3), F, [S.vcol(rough=rough, leaf=leaf, spec=spec)], col=np.broadcast_to(c, V.shape).reshape(-1, 3))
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
    """shafts of low sun between the trees, all along the sun's direction"""
    R = np.random.default_rng(seed); d = S.sundir
    for i in range(n): p = np.array(c, 'f8') + R.uniform(-1, 1, 3) * spread; w = R.uniform(*width); beam(S, p + d * length * up, p - d * length * (1 - up), w, w * 1.25, col=col, k=k * R.uniform(.5, 1.3), n=2, seed=i)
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
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); oi = N('ShaderNodeObjectInfo'); uv = N('ShaderNodeUVMap', 0); q = N.vmath('SUBTRACT', uv, (.5, .5, 0)); r = N.vmath('LENGTH', q, out=1); sd = N.math('MULTIPLY', oi.outputs['Random'], 37.); v = N.vmath('ADD', uv, N.vec(sd, N.math('MULTIPLY', sd, 1.7), 0.)); a = oi.outputs['Alpha']; no = N.noise(v, 2.6, 5., .6, w=N.math('MULTIPLY', a, .5))
    e = N.step(.50, .02, N.math('ADD', r, N.math('MULTIPLY', N.math('SUBTRACT', no, .5), .85))); e = N.math('MULTIPLY', e, N.step(.5, .36, r)); lit = N.step(.18, .86, N.math('ADD', N.xyz(uv)[1], N.math('MULTIPLY', N.math('SUBTRACT', no, .5), 1.1))); c = N.mix(lit, dark, col); al = N.math('MULTIPLY', e, a, clamp=True); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeMixShader', 0, i0=al, i1=N('ShaderNodeBsdfTransparent', 0), i2=N('ShaderNodeEmission', 0, Color=c, Strength=1.))); m.cycles.emission_sampling = 'NONE'; sun = S.sundir
    for i, (t0, life, p, vel, s0, s1, k) in enumerate(puffs):
        o = S.mesh(name, np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0.]]), np.array([[0, 1, 2], [0, 2, 3]]), [m], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1.]])); p, vel = np.array(p, 'f8'), np.array(vel, 'f8')
        def f(t):
            u = np.clip((t - t0) / life, 0, 1); d = 1 - math.exp(-2.6 * u); x = p + vel * life / 2.6 * d; s_ = s0 + (s1 - s0) * (1 - (1 - u) ** 2.2); z = nrm(np.array(cam(t)['eye'], 'f8') - x); y = sun - z * (sun @ z); y = nrm(y if np.linalg.norm(y) > .05 else np.array([0, 1., 0])); M = np.eye(4); M[:3, :3] = np.stack([np.cross(y, z), y, z], 1) * (s_ if t >= t0 else 1e-3); M[:3, 3] = x; return M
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
class Giant:
    """Old Rootback from his two-million-triangle sculpt. body(t) -> (x, y, z, yaw, pitch, roll) with y = how high his soles' level is; feet[k](t) -> where the sole is (world);
    head(t) -> dict(yaw, pitch, roll, out (model units forward), lid 0 open..1 shut)"""
    HIP = dict(FL=(1.92, 2., 1.9), FR=(-1.92, 2., 1.9), BL=(1.92, 2., -2.18), BR=(-1.92, 2., -2.18)); HEAD = np.array([0, 2.37, 2.52]); TREE = np.array([.19, 4.26, -.67])
    def __init__(s, S, body, feet, head, sway=None, moss=26000, leaves=24000, legk=.85):
        s.legk = legk; s.S, s.body, s.feet, s.head = S, body, feet, head; Z = np.load(RB); R = np.random.default_rng(1); s.sway = sway or (lambda t: (0., 0.)); names = [k[:-2] for k in Z if k.endswith('_v')]; G = dict(body=[n for n in names if n[:4] in ('coat', 'tail', 'rock', 'shro', 'spri')], tree=[n for n in names if n[:4] in ('tree', 'acor')], head=['head'], **{k: [n for n in names if n.startswith('leg' + k)] for k in s.HIP}); piv = dict(body=np.zeros(3), tree=s.TREE, head=s.HEAD, **{k: np.array(v) for k, v in s.HIP.items()}); s.o = {}
        for g, ns in G.items():
            V, F, C, k = [], [], [], 0
            for n in ns:
                v, f, c = Z[n + '_v'].astype('f8'), Z[n + '_f'], lin(Z[n + '_col'] / 255.); nn = Z[n + '_n']
                if n == 'coat': c = s._coat(v, nn, c)
                if n == 'head': c = s._head(v, nn, c)
                if n == 'tree': c, leafy = s._tree(v, c); s._leaves(v, f, c, leafy, leaves, R)
                if n in ('coat', 'head') or n.startswith('leg') and not n[5:]: s._moss(n, g, v, f, c, piv[g], moss, R)
                V.append(v - piv[g]); F.append(f + k); C.append(c); k += len(v)
            s.put(S.mesh('rootback ' + g, np.concatenate(V), np.concatenate(F), [s.headmat() if g == 'head' else S.vcol(rough=.86, spec=.2, gain=1.08)], col=np.concatenate(C)), g)
        s.coat = (Z['coat_v'].astype('f8'), Z['coat_f']); s.rock = (Z['rock0_v'].astype('f8'), Z['rock0_f'])
    def put(s, o, g, f=None): s.o[len(s.o)] = o; s.S.move(o, (lambda t: s.M(g, t)) if f is None else f); return o
    # ---- where everything is
    def M(s, g, t):
        x, y, z, yw, pt, rl = s.body(t); A = TRS((x, y, z), yw) @ T3((0, 2.1 * SC, 0)) @ TRS((0, 0, 0), 0, pt, rl) @ T3((0, -2.1 * SC, 0)) @ TRS(s=SC)
        if g == 'body': return A
        if g == 'tree': a, b = s.sway(t); return A @ T3(s.TREE) @ TRS((0, 0, 0), 0, a, b)
        if g == 'head': h = s.head(t); return A @ T3(s.HEAD + [0, .10 * min(h.get('out', 0), 0), h.get('out', 0.)]) @ TRS((0, 0, 0), h.get('yaw', 0), h.get('pitch', 0), h.get('roll', 0))
        H = (A @ np.append(s.HIP[g], 1))[:3]; F = np.array(s.feet[g](t), 'f8'); a = nrm(mix(np.array([0, 1., 0]), nrm(H - F), s.legk)); fw = np.array([math.sin(yw), 0, math.cos(yw)]); X = nrm(np.cross(a, fw)); Zz = np.cross(X, a); M = np.eye(4); M[:3, :3] = np.stack([X, a, Zz], 1) * SC; M[:3, 3] = F + a * 2 * SC; return M
    def at(s, p, t): return (s.M('body', t) @ np.append(p, 1))[:3]
    # ---- paint
    def _coat(s, v, n, c):
        k = ss(.25, .6, n[:, 1]) * ss(2.35, 2.75, v[:, 1]); g = fbm(v[:, 0] * 2.2 + 9, v[:, 2] * 2.2 + 9, 4, 5); m = mix(np.array([.045, .075, .012]), np.array([.13, .17, .02]), g[:, None]); beige = (c.min(1) > .25) & (v[:, 1] < 4.4); c = np.where(beige[:, None], np.array([.20, .10, .045]), c); return mix(c, m, (k * .92)[:, None])
    def _head(s, v, n, c):
        ax = np.abs(v[:, 0]); e = np.linalg.norm(np.stack([ax - .955, v[:, 1] - 2.865, (v[:, 2] - 4.215) * .8], 1), axis=1); warm = ss(2.6, 4., c[:, 0] / np.maximum(c[:, 2], .004)) * ss(.03, .10, c[:, 0]) * (c[:, 0] > c[:, 1] * 1.25) * ss(.84, .74, ax) * ss(.30, .42, ax) * ss(2.55, 2.65, v[:, 1]) * ss(3.7, 3.9, v[:, 2]) * ss(.25, .29, e); g = fbm(v[:, 0] * 3 + 5, v[:, 1] * 3 + v[:, 2] * 2, 4, 9); st = mix(np.array([.12, .085, .05]), np.array([.30, .23, .14]), g[:, None]); c = mix(c, st, np.clip(warm * 1.3, 0, 1)[:, None]); top = ss(.45, .75, n[:, 1] + .5 * (g - .5)) * ss(2.9, 3.05, v[:, 1]) * ss(.27, .36, e) * ss(4.35, 3.9, v[:, 2]); return mix(c, mix(np.array([.05, .08, .012]), np.array([.14, .18, .02]), g[:, None]), top[:, None])
    def _tree(s, v, c):
        beige = (c.min(1) > .28) & (c[:, 0] < c[:, 2] * 2.4); green = (c[:, 1] > c[:, 0] * 1.02) & (v[:, 1] > 5.2); L = green | (beige & (v[:, 1] > 5.2)); return np.where(L[:, None], np.array([.035, .07, .008]), np.where(beige[:, None], np.array([.16, .06, .02]), c)), L
    def _leaves(s, v, f, c, L, n, R):
        p, nn, q = samples(v, f, n, R, L[f].all(1) * 1.); cc = nrm(p - p.mean(0)); p = p + nn * R.uniform(-.02, .10, (n, 1)); h = ss(5.6, 7.9, p[:, 1])[:, None]; col = mix(np.array([.10, .17, .012]), np.array([.42, .46, .035]), h * R.random((n, 1)) ** .7) * R.uniform(.7, 1.25, (n, 1)); au = R.random(n) < .13; col[au] = AMBER[R.integers(0, 3, int(au.sum()))] * .8
        s.put(sprout(s.S, 'oak leaves', leafshape('oak'), p - s.TREE, cc + R.normal(size=(n, 3)) * .7 + [0, -.35, 0], nn + [0, .5, 0] + R.normal(size=(n, 3)) * .4, R.uniform(.15, .30, n), col, leaf=.55), 'tree')
    def _moss(s, name, g, v, f, c, piv, n, R):
        fc = c[f].mean(1); gr = fc[:, 1] > fc[:, 0] * .98; no = nrm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
        if name == 'coat': gr = gr & (v[f[:, 0], 1] > 2.2) & (no[:, 1] > -.1)
        elif name == 'head': m = v[f[:, 0]]; gr = gr & (np.minimum(np.linalg.norm(m - [.95, 2.88, 4.22], axis=1), np.linalg.norm(m - [-.95, 2.88, 4.22], axis=1)) > .36); n = n // 4
        else: n = n // 12
        if gr.sum() < 50: return
        p, nn, q = samples(v, f, n, R, gr * 1.); up = np.clip(nn[:, 1:2], 0, 1); ax = nn * mix(.35, .5, up) + R.normal(size=(n, 3)) * .45 + np.array([0, 1., 0]) * mix(-1.1, .9, up); col = fc[q] * R.uniform(1.1, 2.3, (n, 1)) * [1.15, 1.1, .8]; flat = up[:, 0] > .75
        s.put(sprout(s.S, 'moss ' + name, leafshape('blade'), p - piv - nn * .01, ax, nn + R.normal(size=(n, 3)) * .3, R.uniform(.05, .13, n) * np.where(flat, 1.35, 1.), col, leaf=.4), g)
    def headmat(s):
        """his own painted face; the eyes glow a little, and a lid of stone slides over them when he blinks (lid 0..1)"""
        def b(N):
            c = N.attr('color', 'Color'); P = N('ShaderNodeTexCoord').outputs['Object']; x, y, z = N.xyz(P); hx = N.math('SUBTRACT', N.math('ABSOLUTE', x), .955); up = N.math('SUBTRACT', z, 2.865 - s.HEAD[1]); fz = N.math('SUBTRACT', N.math('MULTIPLY', y, -1.), 4.215 - s.HEAD[2]); r = N.vmath('LENGTH', N.vec(hx, N.math('MULTIPLY', up, .92), N.math('MULTIPLY', fz, .85)), out=1); lid = N('ShaderNodeValue'); lid.name = 'lid'; ino = N.step(.285, .235, r)
            line = N.math('SUBTRACT', .27, N.math('MULTIPLY', lid.outputs[0], .52)); line = N.math('SUBTRACT', line, N.math('MULTIPLY', N.math('MULTIPLY', hx, hx), 1.2)); cov = N.math('MULTIPLY', N.step(-.008, .008, N.math('SUBTRACT', up, line)), ino); edge = N.math('MULTIPLY', N.math('MULTIPLY', N.step(-.045, -.005, N.math('SUBTRACT', up, line)), ino), N.math('GREATER_THAN', lid.outputs[0], .01)); g = N.noise(P, 5., 4., .6); st = N.mix(g, (.085, .060, .025), (.20, .15, .07)); glow = N.math('MULTIPLY', N.math('SUBTRACT', 1., N.math('MAXIMUM', cov, edge)), N.step(.24, .20, r))
            c = N.mix(edge, c, (.05, .02, .008)); c = N.mix(cov, c, st); c = N('ShaderNodeHueSaturation', 0, Color=c, Saturation=1.05, Value=1.12); bm = N('ShaderNodeBump', 0, Strength=.5, Distance=.03, Height=N.math('ADD', N.math('MULTIPLY', N.noise(P, 14., 4., .6), .5), N.math('MULTIPLY', cov, .25)))
            return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=N.math('SUBTRACT', .85, N.math('MULTIPLY', glow, .65)), Specular_IOR_Level=.3, Normal=bm, Emission_Color=c, Emission_Strength=N.math('MULTIPLY', glow, .45))
        m = s.S.mat(('rootface', id(s)), b); s.S.each(m.node_tree.nodes['lid'].outputs[0], lambda t: s.head(t).get('lid', 0.)); return m

# ---------------------------------------------------------------------------------------------------- the hill
HX, HZ, HY = 140., 118., 22.
class Hill:
    """the mossy hill he sleeps under: his own shell, and a skirt of turf and earth that breaks into plates when he gets up"""
    def __init__(s, S, L, G, lift, t0=0., n=190, seed=7, still=False, R0=(8.2, 8.6), height=5.0, yaw=0.):
        s.S = S; R = np.random.default_rng(seed); nt, nr = 300, 34; cx, cz = G.body(0)[0], G.body(0)[2]; th = np.linspace(0, 2 * np.pi, nt, endpoint=False); rh = .60 + 1.55 * np.linspace(0, 1, nr) ** 1.15; TH, RH = np.meshgrid(th, rh); TH = TH + R.normal(0, .004, TH.shape); RH = RH + R.normal(0, .010, RH.shape); X, Z = cx + np.sin(TH) * RH * R0[0], cz + np.cos(TH) * RH * R0[1]
        gy = np.array([L.y(x, z, 23.8 if False else 34.) or HY for x, z in zip(X.ravel(), Z.ravel())]).reshape(X.shape); s.ground = lambda x, z: L.y(x, z, 34.) or HY; prof = height * (1 - ss(.52, 1.95, RH)) ** 1.25; nz = fbm(X / 5 + 3, Z / 5 + 3, 4, 3); H = gy + prof * (.80 + .45 * nz) + .35 * (nz - .5) + .62 * np.exp(-((RH - .93) / .20) ** 2) * np.clip(np.cos(TH - YAW), 0, 1) ** 2 - .18 * ss(1.6, 2.1, RH); P = np.stack([X, H, Z], -1).reshape(-1, 3); i = np.arange(nt * nr).reshape(nr, nt); j = np.roll(i, -1, 1); T = np.concatenate([np.stack([i[:-1], i[1:], j[:-1]], -1).reshape(-1, 3), np.stack([j[:-1], i[1:], j[1:]], -1).reshape(-1, 3)])
        rr = RH.ravel(); sd = np.stack([R.random(n) * 6.283, .60 + 1.5 * R.random(n) ** .9], 1); sp = np.stack([np.sin(sd[:, 0]) * sd[:, 1] * R0[0] + cx, np.cos(sd[:, 0]) * sd[:, 1] * R0[1] + cz], 1); cc = P[T].mean(1)[:, [0, 2]]; cc = cc + np.stack([fbm(cc[:, 0] / 1.3, cc[:, 1] / 1.3, 3, 5) - .5, fbm(cc[:, 0] / 1.3 + 30, cc[:, 1] / 1.3, 3, 5) - .5], 1) * 1.6; who = np.argmin(((cc[:, None] - sp[None]) ** 2).sum(-1), 1)
        gn = mix(np.array([.055, .070, .012]), np.array([.16, .17, .022]), fbm(P[:, 0] / 1.7, P[:, 2] / 1.7, 4, 8)[:, None]); lf = np.array([.30, .12, .025]); col = mix(gn, lf, (ss(1.0, 1.9, rr) * .9)[:, None]); soil = np.array([.085, .040, .018]); s.pl = []; lm = S.vcol(rough=.95, spec=.1); s.lift = lift; s.G = G; s.land = []
        for k in range(n):
            f = T[who == k]
            if len(f) < 3: continue
            v, inv = np.unique(f, return_inverse=True); inv = inv.reshape(-1, 3); p = P[v]; c = p.mean(0); m = len(v); thk = R.uniform(.7, 1.5); lo = c + (p - c) * [.78, 1, .78] - [0, thk, 0] + R.normal(size=(m, 3)) * .12; e = {}
            for a, b, d in inv:
                for q in ((a, b), (b, d), (d, a)): e[q] = 1
            E = [q for q in e if (q[1], q[0]) not in e]; W = np.concatenate([p, lo, p[[q[0] for q in E]], p[[q[1] for q in E]], lo[[q[0] for q in E]], lo[[q[1] for q in E]]]); ne = len(E); a = 2 * m + np.arange(ne); F = np.concatenate([inv, inv[:, ::-1] + m, np.stack([a, a + 2 * ne, a + ne], 1), np.stack([a + ne, a + 2 * ne, a + 3 * ne], 1)]); C = np.concatenate([col[v], np.tile(soil, (m, 1)) * R.uniform(.6, 1.3, (m, 1)), np.tile(soil * 1.3, (2 * ne, 1)) * R.uniform(.7, 1.3, (2 * ne, 1)), np.tile(soil, (2 * ne, 1)) * R.uniform(.5, 1.2, (2 * ne, 1))])
            ob = [S.mesh('turf', W - c, F, [lm], col=C)]; ro = rr[v].mean(); area = len(f); ng = int(area * 1.6 * (1.4 - .55 * ro)) + 2
            q, nn, ff = samples(p, inv, ng, R); ax = nn * .9 + R.normal(size=(ng, 3)) * .35 + [0, .4, 0]; ob.append(sprout(S, 'turf grass', leafshape('blade'), q - c - nn * .02, ax, R.normal(size=(ng, 3)), R.uniform(.22, .55, ng) * (1.1 if ro < 1.3 else .8), col[v][inv[ff, 0]] * R.uniform(1.1, 2., (ng, 1)) * [1.1, 1.1, .9], leaf=.45)); nl = int(area * .30) + 1; q, nn, ff = samples(p, inv, nl, R); ob.append(sprout(S, 'turf leaves', leafshape(), q - c + nn * .04, R.normal(size=(nl, 3)) * [1, .25, 1], nn + R.normal(size=(nl, 3)) * .35, R.uniform(.18, .42, nl), AMBER[R.integers(0, 5, nl)] * R.uniform(.5, 1.1, (nl, 1)), wide=1.3, leaf=.35))
            s.pl.append((c, ro, thk, ob))
        for k, (c, ro, thk, ob) in enumerate(s.pl):
            if still: M = [T3(c)]; f = lambda t, M=M: M[0]
            else: f = s.fly(c, ro, thk, np.random.default_rng(100 + k), np.array([cx, 0, cz]), t0)
            for o in ob:
                if still: o.location = bv(c)
                else: S.move(o, f)
    def fly(s, c, ro, thk, R, o, t0):
        """carried up on his back, sliding, then falling and coming to rest; the outer plates are only pushed up and aside"""
        out = nrm((c - o) * [1, 0, 1]); ax = np.cross([0, 1, 0], out); w = float(1 - ss(1.02, 1.62, ro)); thr = R.uniform(.5, 1.6) + 2.2 * max(0, .95 - ro) * 1.6; dt = 1 / 240; N = int((s.S.T + .2) / dt); p = c.copy(); v = np.zeros(3); a = 0.; tw = 0.; free = rest = False; va = 0.; K = []; h0 = s.lift(t0); slide = 0.; jig = R.normal(size=3) * .10; vs = R.uniform(.8, 1.6); av = R.uniform(.5, 1.5); yw = R.normal() * .5
        for i in range(N):
            t = i * dt; h = s.lift(t) - h0
            if not free:
                j = float(ss(.0, .10, t)); slide += vs * max(h - .25, 0) * 1.3 * dt * (1. if w > .3 else .35); q = c + [0, h * w + .22 * j * (1 - w) * (1.8 - min(ro, 1.8)) + float(ss(0, 1.6, h)) * .55 * (1 - w) * max(0, 1.75 - ro), 0] + out * (slide + .25 * j * (ro > 1.) + float(ss(.2, 2.5, h)) * 2.3 * max(0, 1.9 - ro) * (1 - w)) + jig * j - np.array([0, .30 * slide * w + (1 - w) * float(ss(.5, 2.8, h)) * 1.06 * max(0, c[1] - s.ground(c[0], c[2]) + .1), 0]); v = (q - p) / dt if i else v; p = q; a = .10 * j * R.uniform(.99, 1.01) + .26 * bump(.1, 1.6, 4.4, h) * (1.9 - min(ro, 1.9)) + .05; va = 0.
                if w > .3 and h * w > thr: free = True; v = v + out * R.uniform(.4, 1.6) + R.normal(size=3) * .3; va = av
            elif not rest:
                v[1] -= 9.8 * dt; p = p + v * dt; va += .8 * dt; a += va * dt; tw += yw * dt; g = s.ground(p[0], p[2]) if i % 6 == 0 or 'g' not in dir() else g
                if p[1] < g + thk * .35 and v[1] < 0: s.land.append((t, p.copy(), abs(v[1]))); rest = True; vr = v * [.35, 0, .35]; vk = va * .5; tr = t
            else: u = math.exp(-6 * (t - tr)); p = p + vr * u * dt; a += vk * u * dt; a += (round(a / math.pi) * math.pi + .12 - a) * 7 * dt * min(1, (t - tr) * 6)      # flops over flat
            K.append(T3(p) @ rot(ax, a) @ rot((0, 1, 0), tw))
        return lambda t: K[int(np.clip(t / dt, 0, N - 1))]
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
    u = up(t); return blend(T3((.02, 1.00, .40)) @ rot((1, 0, 0), .30), P.W('body/head', t) @ T3((0, 1.69, .575)) @ rot((1, 0, 0), .16), u) @ TRS(s=HK)
def horn(S, P, up): return Actor(S, 'conchhorn', path=lambda t: P.path(t) @ hornpose(P, up, t), emitk=.6)
def hold(up, sd): q = 1 if sd == 'R' else -1; return lambda t, P: ((hornpose(P, up, t) @ np.array([q * .13, -.07, .20 if q > 0 else .34, 1.]))[:3], 1.)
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
    S.sky('amber', sun=(.715, .242, -.655), **AIR); eye0, eye1 = np.array([114.5, 24.0, 151.]), np.array([129.3, 27.0, 138.0]); L = wood(S, (135, 40, 120), near=45, n=130000, trees=[(206, 98, 1., 1.), (228, 120, 2.2, 1.05), (182, 36, 4., 1.1)], clear=[(118, 143, 13), (127, 137, 11), (112, 136, 10)], light=(141, 121), view=[((114.5, 24, 151), (141, 30, 116), 50), ((129.3, 27, 138), (142, 28, 121), 40)]); G = sleeper(S, L); Hill(S, L, G, lambda t: 0., still=True)
    pp = G.at(onshell(G, .75, 2.0), 0); up = lambda t: float(ss(.55, 1.60, t)); blow = lambda t: float(ss(1.55, 1.9, t)); P = Rig(S, [(-9, 'idle', 0, .8)], lambda t: TRS(pp, yaw=-1.42), faces=[(-9, 'neutral'), (.75, 'determined')], hide=['sword'], reach=dict(R=hold(up, 'R'), L=hold(up, 'L')), joints={'body/head': nod(lambda t: .10 * bump(.2, .7, 1.2, t) - .34 * blow(t)), 'body': nod(lambda t: .07 * bump(.5, 1.3, 1.65, t) - .12 * blow(t))}); horn(S, P, up)
    S.subj = lambda t: pp + [0, 1.5, 0]; S.area(pp + [-6, 1.5, 5], pp + [0, 1.6, 0], 2.5, (1., .72, .5), 130); S.eyef = cam = lambda t: dict(eye=mix(eye0, eye1, float(ss(-.4, 3.9, t))), at=mix((141, 30.5, 116), pp + [.2, 1.75, 0], float(ss(-.2, 3.4, t))), fov=mix(50, 25, float(ss(-.4, 3.8, t))), fstop=6, focus=pp)
    litter(S, L, (125, 22, 138), 20, 9000); rays(S, (150, 36, 105), (26, 10, 16), n=9, k=.16); T1 = 1.75; clock = lambda t: t if t < T1 else T1 + .55 * (1 - math.exp(-(t - T1) / .55)) + .04 * (t - T1); hp = pp + [0, 2, 0]
    push = lambda t, p: nrm(p - hp) * (2.2 * float(ss(T1, 3.2, t)) * np.exp(-np.linalg.norm(p - hp, axis=1) / 7))[:, None]
    fall(S, 'leaves', 420, ((112, 22, 100), (156, 46, 150)), clock, push=push, size=.30); fall(S, 'near', 34, ((118, 24, 126), (136, 32, 146)), clock, push=push, size=.17, seed=4)
    open_sky(S, pp + [0, 1.6, 0], 3.); S.cam(cam)
def e2(S):
    H0, H1, H2 = .83, 1.69, 2.32                                # the paws: 68.43, 69.29, and his whole weight at 69.92
    S.sky('amber', sun=(.80, .30, -.62), **AIR | dict(suni=7.5, hazed=125, haze0=24)); eye0, eye1 = np.array([152.2, 23.0, 140.0]), np.array([154.6, 23.1, 142.2]); L = wood(S, eye0, near=50, n=140000, trees=[(206, 98, 1., 1.), (182, 36, 4., 1.1), (112, 86, 3., .95)], clear=[(150, 136, 15), (160, 146, 13), (158, 131, 10)], light=(141, 122), view=[((152.2, 23, 140), (141.5, 25, 121), 72), ((154.6, 23, 142.2), (143.6, 28, 124), 72)]); F = feet_at(HX, HZ, YAW); fw = np.array([math.sin(YAW), 0, math.cos(YAW)]); sd = np.array([math.cos(YAW), 0, -math.sin(YAW)])
    rise = lambda t: curve([(0, 0), (.22, .035), (H0, .24), (1.25, .46), (H1, .66), (H2, 1.03), (2.75, 1.), (3.5, 1.)], t); tre = lambda t: float(np.exp(-3.2 * max(t, 0)) + .6 * np.exp(-6 * abs(t - H0)) + .5 * np.exp(-6 * abs(t - H1)) + 1.0 * np.exp(-5 * max(t - H2, 0)) * (t >= H2 - .04)); shk = lambda t, k: k * tre(t) * math.sin(47 * t + k)
    body = lambda t: (HX, HY - LOW * SC * (1 - rise(t)) + shk(t, .035), HZ, YAW + .015 * math.sin(2 * t), curve([(0, 0), (.4, -.03), (1.1, -.17), (1.75, -.06), (2.2, .05), (2.6, 0), (3.5, 0)], t), curve([(0, 0), (.5, .05), (H0, .07), (1.3, -.05), (H1, -.06), (2.2, .01), (3.5, 0)], t))
    def paw(k, side, tl, th, lift):
        a = F[k] + sd * side * 3.4 + fw * 1.6 - [0, 2.4, 0]; b = F[k] + sd * side * .5 + fw * .3
        def f(t): u = float(ss(tl, th, t)) ** 1.35; return a * (1 - u) + b * u + np.array([0, lift * math.sin(math.pi * min(u, 1)) ** 1.2, 0]) + sd * side * .4 * math.sin(math.pi * u)
        return f
    rear = lambda k, side: (lambda t: F[k] + sd * side * 1.6 * (1 - rise(t)) - [0, 2.0 * max(0, 1 - rise(t) * 1.25), 0]); feet = dict(FL=paw('FL', 1, .14, H0, 3.4), FR=paw('FR', -1, .95, H1, 3.0), BL=rear('BL', 1), BR=rear('BR', -1))
    toward = lambda t: eye0
    head = lambda t: dict(out=curve([(0, -1.45), (.35, -1.35), (1.2, -.35), (1.9, .10), (2.4, .18), (3.3, .55), (3.5, .56)], t), pitch=curve([(0, .30), (.6, .25), (1.3, -.20), (2.0, -.12), (2.45, .10), (3.3, .12)], t), yaw=curve([(0, 0), (1.2, -.30), (1.7, -.42), (2.2, -.40), (3.1, -.10), (3.5, -.07)], t), roll=curve([(0, 0), (1.3, .05), (2.2, 0), (3.2, -.10), (3.5, -.10)], t), lid=curve([(0, 1), (1.55, 1), (2.25, .30), (2.62, .30), (2.80, .92), (3.06, .20), (3.5, .16)], t))
    G = Giant(S, body, feet, head, sway=lambda t: (.05 * math.sin(5.2 * t) * math.exp(-.7 * t) + .035 * (rise(t + .1) - rise(t - .1)) * 8, .06 * math.sin(4.1 * t + 1) * math.exp(-.6 * t))); lift = lambda t: LOW * SC * rise(t); H = Hill(S, L, G, lift)
    q = onshell(G, .75, 2.0); face = [(-9, 'surprised'), (1.9, 'happy')]
    P = Rig(S, [(-9, 'idle', 0, 1), (.05, 'glide', 0, .8), (2.75, 'idle', 0, 1)], lambda t: T3(G.at(q, t)) @ TRS((0, 0, 0), YAW + .25, .10 * math.sin(4.3 * t) * float(ss(0, .3, t) * (1 - ss(2.3, 2.9, t))), .24 * math.sin(3.4 * t + .3) * float(ss(0, .3, t) * (1 - ss(2.2, 2.9, t)))), faces=face, hide=['sword'], blendt=.3)
    cam = lambda t: dict(eye=mix(eye0, eye1, float(ss(-.5, 3.4, t))) + np.array([.10, .22, .1]) * np.array([math.sin(39 * t), math.sin(46 * t + 1), math.sin(33 * t + 2)]) * .5 * tre(t), at=curve([(0, (141.5, 25.2, 121)), (.8, (141.8, 26.2, 121)), (1.7, (142.5, 28.4, 121)), (2.5, (143.2, 29.0, 122)), (3.4, (143.6, 28.4, 124))], t), fov=float(curve([(0, 72), (2.3, 72), (3.5, 61)], t)), fstop=9, focus=22., roll=.6 * math.sin(1.1 * t))
    S.eyef = cam; R = np.random.default_rng(12); D = []
    for i in range(52): a = i * 2.4; r = R.uniform(.95, 1.7); o = np.array([math.sin(a), 0, math.cos(a)]); D.append((R.uniform(-.02, 1.5) * R.random(), R.uniform(1.2, 2.6), np.array([HX, HY + .6, HZ]) + o * 9.5 * r, o * R.uniform(1.5, 5) + [R.normal(), R.uniform(.5, 3.2), 0], .7, R.uniform(2.4, 5.4), R.uniform(.14, .42)))
    for k, h, n in (('FL', H0, 6), ('FR', H1, 6), ('FL', H2, 5), ('FR', H2, 5), ('BL', H2, 4)):
        for i in range(n): a = 6.283 * (i + R.random()) / n; o = np.array([math.sin(a), 0, math.cos(a)]); D.append((h - .03, R.uniform(1., 2.), feet[k](h) + o * 1.6 + [0, .5, 0], o * R.uniform(3, 6) + [0, R.uniform(.3, 1.4), 0], .6, R.uniform(2.2, 3.8), R.uniform(.35, .7)))
    big = sorted(H.land, key=lambda x: -x[2])[:26]
    for t, p, v in big: D.append((t - .02, R.uniform(.9, 1.7), p + [0, .3, 0], (R.normal() * .8, R.uniform(.4, 1.2), R.normal() * .8), .5, R.uniform(1.4, 2.6), R.uniform(.25, .5)))
    dust(S, D, cam); n = 1700; ang = R.random(n) * 6.283; rr = R.uniform(.80, 1.04, n); t0 = R.random(n) ** 1.5 * 2.3; off = np.stack([np.sin(ang) * rr * 3.35, np.full(n, 2.0), np.cos(ang) * rr * 3.5], 1); src = np.array([G.at(o, t) for o, t in zip(off, t0)]) + R.normal(size=(n, 3)) * .15; v0 = np.stack([np.sin(ang), R.uniform(-.2, 1.2, n), np.cos(ang)], 1) * R.uniform(.3, 2.2, (n, 1)); gz = HY + .05
    def clods(t, p0, ph): u = np.clip(t - t0, 0, None)[:, None]; p = src + v0 * u - [0, 4.9, 0] * u * u; dn = p[:, 1] < gz; p[dn, 1] = gz; return p, np.where(u[:, 0] > 0, 1., 0.) 
    drift(S, 'clods', n, ((0, 0, 0), (1, 1, 1)), size=.26, cols=((.10, .05, .022), (.14, .07, .03), (.08, .07, .02)), shape='mote', burst=clods, spin=3.).visible_shadow = True
    flock(S, G.at((.5, 7.0, -.6), 0), n=24, t0=.0, toward=(-.35, .30, .55), size=1.5, speed=14); litter(S, L, (150, 22, 136), 17, 9000); grassy(S, L, (149, 22, 135.5), 9, 4500)
    rays(S, (150, 38, 108), (24, 10, 14), n=9); fall(S, 'leaves', 300, ((130, 22, 104), (162, 48, 146)), lambda t: 1.6 * t, size=.28, vel=(-1.2, -1.2, 1.6)); S.area((166, 34, 148), (143, 29, 122), 14, (1., .66, .42), 4200); open_sky(S, np.array([141, 33.5, 124]), 2.6); open_sky(S, np.array([149, 28, 122]), 2.6); S.cam(cam)
def e3(S):
    V, PER, SW = 2.2, 3.38, 1.12; LAND = dict(FR=.84, BL=1.69, FL=2.53, BR=3.37); Z0 = 100.; X0 = 200. + V * 2.53; HD = -math.pi / 2 - .10; fw = np.array([math.sin(HD), 0, math.cos(HD)]); C = lambda t: np.array([X0, HY, Z0]) + fw * V * t
    S.sky('amber', sun=(.95, .32, .14), **AIR); eye = [np.array([172., 23.0, 119.]), np.array([183.4, 22.6, 108.6])]; L = wood(S, (195, 34, 104), near=55, n=140000, trees=[(236, 84, 1., 1.05), (232, 134, 2.2, 1.), (206, 58, 4., 1.1), (262, 122, .5, 1.1), (178, 62, 2., .9)], clear=[(192, 100, 26), (180, 114, 14), (216, 92, 14), (200, 120, 10)], light=(200, 102), view=[((172, 23, 119), (202, 28, 102), 68), ((183.4, 23, 108.6), (194, 26, 103), 68)])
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
    q = onshell(G, .60, 2.05); wave = lambda t, P: ((.62, 1.98 + .06 * math.sin(9 * t), .30), float(ss(.5, 1.0, t) * (1 - ss(2.3, 2.75, t)))); P = Rig(S, [(-9, 'idle', 0, 1)], lambda t: T3(G.at(q, t)) @ TRS((0, 0, 0), HD + .55, .05 * math.sin(2 * w_ * t), .06 * math.sin(w_ * (t - .3))), faces=[(-9, 'happy'), (2.55, 'surprised'), (2.95, 'happy')], hide=['sword'], reach=dict(R=wave))
    shake = lambda t: np.array([.35 * math.sin(41 * t), math.sin(49 * t + 1), .35 * math.sin(37 * t + 2)]) * .055 * (hit(t) + .6 * math.exp(-4.5 * (t - 2.53)) * (t >= 2.53)); cam = lambda t: dict(eye=mix(eye[0], eye[1], curve([(-.3, 0), (1.3, .52), (2.75, 1.), (3.6, 1.02)], t)) + shake(t), at=curve([(0, C(0) + [-3, 5.5, 2]), (1.2, C(1.2) + [-4, 5.2, 2.5]), (2.45, C(2.45) + [-6.0, 2.9, 3.2]), (2.85, C(2.85) + [-6, 3.3, 3.2]), (3.4, C(3.4) + [-5.5, 5.6, 3.0])], t), fov=68, fstop=10, focus=float(mix(24, 9, float(ss(1, 2.5, t)))), roll=1.2 * math.sin(.9 * t + .4))
    S.eyef = cam; R = np.random.default_rng(5); D = []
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
def e4(S):
    O = np.array([202., 0, 102.]); th = math.radians(36); r, d = np.array([math.cos(th), 0, math.sin(th)]), np.array([math.sin(th), 0, -math.cos(th)]); W0_ = lambda u, v: O + r * u + d * v + [0, 23, 0]; S.sky('amber', sun=(math.sin(th - .92) * .95, .33, -math.cos(th - .92) * .95), **AIR)
    L = wood(S, (200, 34, 108), near=55, n=140000, trees=[(214, 82, 1., 1.05), (232, 100, 2.2, 1.), (196, 62, 4., 1.1), (246, 72, .5, 1.1), (180, 84, 2., .9)], clear=[(200, 104, 13), (194, 112, 11), (206, 97, 9)], light=(202, 102), view=[(W0_(-4.6, -7.2), W0_(-3, .4), 66), (W0_(-1, -7.4), W0_(.6, .4), 62), (W0_(2.6, -6.5), W0_(1, .4), 60), (W0_(-1.3, -5.2), W0_(1.25, .4), 60)]); gy = lambda p: L.y(p[0], p[2], 34) or HY
    def W(u, v, h=0.): p = O + r * u + d * v; return np.array([p[0], gy(p) + h, p[2]])
    H1, H2, H3, END = 1.17, 1.49, 2.54, 2.86
    pu = lambda t: curve([(-.3, -6.6), (0, -4.6), (.62, 1.0), (.95, 1.45), (H1, 1.95), (1.42, 1.9), (H2, 1.55), (1.95, 1.75), (2.3, 1.55), (H3, 1.35), (2.9, 1.3), (3.6, 1.3)], t); pv = lambda t: curve([(-.3, .9), (.62, .3), (1.2, .2), (H2, .55), (1.95, .3), (H3, .1), (3.6, .1)], t)
    ang = lambda a, b: math.atan2(*(lambda q: (q[0], q[2]))(r * a + d * b)); Y = np.unwrap([ang(1, 0), ang(1, .05), ang(1, .1), ang(-1, -.12), ang(-.6, -1), ang(.35, -1), ang(-.3, -1)]); yw = lambda t: curve([(-.3, Y[0]), (.62, Y[1]), (1.22, Y[2]), (1.44, Y[3]), (1.62, Y[3]), (2.05, Y[4]), (2.3, Y[5]), (2.62, Y[5]), (2.95, Y[6]), (3.6, Y[6])], t)
    hop = lambda t: .85 * math.sin(math.pi * np.clip((t - 2.26) / .50, 0, 1)) + .35 * math.sin(math.pi * np.clip((t - 1.66) / .42, 0, 1))
    P = Rig(S, [(-9, 'run', 0, 1), (-.04, 'roll', 0, 1), (.60, 'idle', 0, 1), (H1 - .14, 'attack', 0, 1), (H2 - .15, 'attack2', 0, 1), (1.78, 'idle', 0, 1), (H3 - .24, 'attack3', 0, 1), (2.88, 'idle', 0, 1)], lambda t: T3(W(pu(t), pv(t), hop(t))) @ TRS((0, 0, 0), yw(t)), faces=[(-9, 'determined'), (2.95, 'smug')], blendt=.09)
    def hog(name, keys, tl, hit=None, vel=None, land=.85):
        """rolls along keys [(t, u, v)] until it is hit, then tumbles through the air and sits down dizzy"""
        K = [(k[0], np.array([k[1], k[2]])) for k in keys]
        def pos(t):
            if hit is not None and t > hit: q = t - hit; e = min(q, land); p0 = curve(K, hit); h = 0 if q > land else 4 * vel[2] * (q / land) * (1 - q / land); u = p0 + np.array(vel[:2]) * (e + .25 * (1 - math.exp(-4 * max(q - land, 0)))); return W(u[0], u[1], h)
            u = curve(K, t); return W(u[0], u[1])
        def path(t):
            v = pos(min(t, hit - .01 if hit else 9) + .02) - pos(min(t, hit - .01 if hit else 9) - .02); y = yaw_of(v) if np.linalg.norm(v[[0, 2]]) > .02 else yaw_of(W(pu(t), pv(t)) - pos(t)); M = T3(pos(t)) @ TRS((0, 0, 0), y, s=1.22)
            if hit is not None and t > hit: q = np.clip((t - hit) / land, 0, 1); M = M @ T3((0, .75, 0)) @ rot((1, .15, .1), -2 * math.pi * float(q * (1.6 - .6 * q))) @ T3((0, -.75, 0))
            return M
        A = Actor(S, 'bramblehog', tl, path, name=name, loop=('roll',), blendt=.08); return pos
    A = hog('hogA', [(-.3, 7.5, -.5), (0, 3.6, -.7), (.31, -1.4, -1.3), (.62, -6.2, -4.2), (.95, -9.5, -8.2), (1.4, 0, -13), (1.85, 7.5, -6.5), (2.52, 2.35, -1.0), (2.7, 1, 0)], [(-9, 'roll', 0, 1.2), (H3, 'hurt', 0, .8), (3.2, 'uncurl', 0, 1)], H3, (6.2, 5.5, 3.0), .95)
    Bp = hog('hogB', [(-.3, 9.6, 1.2), (0, 9.2, 1.1), (.50, 9.4, 1.2), (.80, 7., .8), (H1, 3.15, .25), (1.4, 2, .2)], [(-9, 'trot', 0, 1.4), (.02, 'telegraph', 0, 1.), (.52, 'roll', 0, 1.2), (H1, 'hurt', 0, .8), (2.1, 'uncurl', 0, 1)], H1, (6.8, 3.0, 2.3), .8)
    Cc = hog('hogC', [(-.3, -5.6, 7.4), (.55, -6.4, 5.2), (.85, -5.6, 3.8), (H2, .32, .15), (1.8, 2, -.6)], [(-9, 'trot', 0, 1.2), (.60, 'telegraph', 0, 2.), (.84, 'roll', 0, 1.2), (H2, 'hurt', 0, .8), (2.5, 'uncurl', 0, 1)], H2, (-7.4, 4.6, 2.4), .85)
    hitk = lambda t: sum(math.exp(-7 * (t - h)) * (t >= h) * w for h, w in ((.31, .3), (H1, .8), (H2, .8), (H3, 1.4))); sh = lambda t: np.array([.5 * math.sin(43 * t), math.sin(51 * t + 1), .5 * math.sin(37 * t + 2)]) * .05 * hitk(t)
    def cam(t):
        eu = curve([(-.2, -4.6), (.62, -1.2), (1.2, 1.2), (1.6, 2.6), (2.5, .2), (3.6, -1.3)], t); ev = curve([(-.2, -7.2), (.62, -7.4), (1.35, -6.9), (2.4, -6.1), (2.8, -5.6), (3.6, -5.2)], t); eh = curve([(-.2, 1.1), (.7, .9), (1.4, 1.35), (2.35, 1.2), (2.7, .75), (3.6, .85)], t); au = curve([(-.2, -3.0), (.31, -1.6), (.62, .4), (1.0, 2.6), (1.3, 2.7), (1.52, 1.1), (1.9, .6), (2.3, .7), (2.6, 1.5), (3.6, 1.25)], t); return dict(eye=W(eu, ev, eh) + sh(t), at=W(au, .4, curve([(-.2, 1.25), (1.2, 1.5), (2.6, 1.9), (3.6, 1.6)], t)), fov=float(curve([(-.2, 62), (1.2, 58), (2.4, 60), (3.6, 48)], t)), focus=W(pu(t), pv(t), 1.2), fstop=2.2, roll=curve([(-.2, -3), (.62, 2), (1.4, -3), (2.5, 3.5), (3.6, 0)], t))
    S.subj = lambda t: W(pu(t), pv(t), hop(t) + 1.7); S.eyef = cam; R = np.random.default_rng(2); D = []; N0, T0, V0 = [], [], []
    def trail(pos, t0, t1, n, k=1., w=.5):
        for t in np.sort(R.uniform(t0, t1, n)): p = pos(t); v = (pos(t + .02) - pos(t - .02)) / .04; N0.append(p + [R.normal() * w, .05, R.normal() * w]); T0.append(t); V0.append(-v * R.uniform(-.15, .30) + np.cross(v, [0, 1, 0]) * R.normal() * .16 + [0, R.uniform(1.5, 5.5) * k, 0])
    def ring(p, t, n, sp, up): 
        for a in R.random(n) * 6.283: rr = R.uniform(.3, 2.6); o = np.array([math.sin(a), 0, math.cos(a)]); N0.append(p + o * rr + [0, .05, 0]); T0.append(t + rr * .02 - .02); V0.append(o * R.uniform(.4, 1.) * sp + np.cross(o, [0, 1, 0]) * R.uniform(.3, 1.) * sp * .8 + [0, R.uniform(.25, 1.) * up, 0])
    pp = lambda t: W(pu(t), pv(t)); trail(pp, .0, .62, 110, .7); trail(A, 0, 1.0, 190); trail(A, 1.75, H3, 160); trail(Bp, .52, H1, 130); trail(Cc, .86, H2, 130); ring(pp(H1) + r * 1.1, H1, 110, 5, 5); ring(pp(H2) - r * 1.1, H2, 110, 5, 5); ring(pp(H3), H3, 520, 9, 9.5); burstleaves(S, 'torn', np.array(N0), np.array(T0), np.array(V0), size=.24)
    for f, a, b, n in ((A, 0, .9, 8), (A, 1.6, H3, 6), (Bp, .55, H1, 6), (Cc, .9, H2, 6), (pp, 0, .6, 4)):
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
    az = math.radians(200); dr = np.array([math.sin(az), 0, -math.cos(az)]); sd = np.array([-dr[2], 0, dr[0]]); C0 = np.array([150., 62., 70.]); H = 1.70; S.sky('amber', sun=(-.90, .34, .30), **AIR | dict(hazed=190, haze0=26, suni=7.5))
    L = wood(S, C0 + dr * 20, near=45, n=150000, forest=.3, light=(142, 92), wide=17, gap=(181, 221), hole=(139, 100, 12)); hd = yaw_of(dr); top = lambda p: 62.15
    run_ = lambda t: 7.4 + (17.0 - 7.4) * float(np.clip(t, -1, H) + .0) / H; V0 = 9.6 / H
    def pos(t):
        if t <= H: return C0 + dr * run_(t) + [0, .16, 0]
        q = t - H; return C0 + dr * (17.0 + 3.3 * q + (V0 - 3.3) * (1 - math.exp(-2.5 * q)) / 2.5) + [0, .16 + 2.4 * q - 1.05 * q * q, 0]
    P = Rig(S, [(-9, 'run', .1, .62), (H - .12, 'jump', .16, .32), (H + .52, 'glide', 0, .45)], lambda t: T3(pos(t)) @ TRS((0, 0, 0), hd, .10 * float(ss(0, .3, t)) + .16 * float(ss(H + .2, H + 1.3, t)), -.10 * float(ss(H, H + 1.2, t))), faces=[(-9, 'neutral'), (.62, 'blink'), (.73, 'neutral'), (H - .1, 'happy')], hide=['sword'], blendt=.34); feather(S, P, tilt=lambda t: (mix(-.5, -1.35, float(ss(H + .1, H + .8, t))), 0., mix(-.35, .25, float(ss(H + .1, H + .8, t)))))
    up = lambda r_, s_, h: C0 + dr * r_ + sd * s_ + [0, h, 0]; e = [(-.3, up(16.2, 2.7, 1.0)), (1.0, up(16.6, 2.8, 1.25)), (1.6, up(16.9, 2.8, 2.6)), (2.1, up(17.2, 2.3, 5.4)), (2.8, up(18.9, 1.2, 8.0)), (3.7, up(20.6, .5, 9.4))]
    at = lambda t: pos(t) + [0, float(curve([(-.3, 1.75), (1.2, 1.85), (1.7, 2.1), (2.15, 2.2), (2.8, 1.0), (3.6, .1)], t)), 0] + dr * float(curve([(-.3, 0), (1.4, 0), (2.4, .8), (3.6, 1.8)], t)); cam = lambda t: dict(eye=curve(e, t) + wob(t, .05), at=at(t), fov=float(curve([(-.3, 44), (1.0, 54), (1.7, 70), (2.6, 66), (3.6, 60)], t)), focus=pos(t) + [0, 1.4, 0], fstop=3., roll=float(curve([(-.3, 0), (1.5, 2), (2.2, -5), (3.6, -3)], t)))
    S.eyef = cam
    # far below, Old Rootback walks on
    gx = lambda t: np.array([121. + 1.6 * t, HY, 117. + .5 * t]); yw = yaw_of((1.6, 0, .5)); G = Giant(S, lambda t: (*gx(t), yw, 0, 0), {k: (lambda t, k=k: feet_at(*gx(t)[[0, 2]], yw)[k]) for k in Giant.HIP}, lambda t: dict(out=.3, yaw=.2, lid=.2), moss=9000, leaves=12000)
    clock = lambda t: t if t < H else H + .30 * (t - H) + .7 * (1 - math.exp(-(t - H) / .4)) * .4; fall(S, 'leaves', 420, (C0 + dr * 20 - [16, 22, 16], C0 + dr * 20 + [16, 12, 16]), clock, size=.24, vel=(-1.2, -.8, .6)); n = 90; R = np.random.default_rng(3); t0 = R.uniform(.0, H, n); p0 = np.array([pos(t) for t in t0]) + np.stack([R.normal(size=n) * .35, 0 * t0, R.normal(size=n) * .35], 1); burstleaves(S, 'steps', p0, t0, -dr * R.uniform(.3, 1.8, (n, 1)) + [0, 1.6, 0], size=.18); D_ = C0 + [0, .16, 0]; m = 1500; q = 2 + 15 * R.random(m) ** .5; a = R.random(m) * 6.283; sprout(S, 'deck leaves', leafshape(), np.stack([D_[0] + q * np.sin(a), 0 * a + D_[1] + .03, D_[2] + q * np.cos(a)], 1), R.normal(size=(m, 3)) * [1, .2, 1], np.array([0, 1., 0]) + R.normal(size=(m, 3)) * .3, R.uniform(.14, .34, m), AMBER[R.integers(0, 5, m)] * R.uniform(.5, 1.1, (m, 1)), wide=1.3, leaf=.35)
    rays(S, C0 + dr * 34 - [0, 20, 0], (20, 14, 20), n=10, k=.12); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 2.6); S.cam(cam)
def e6(S):
    K = [(-.4, (243, 39.5, 85)), (0, (238, 38.6, 88.5)), (.9, (223.5, 36.6, 97.5)), (1.8, (208.5, 35.2, 100.)), (2.6, (195.5, 35.0, 105.)), (3.4, (184, 32.0, 113.5)), (3.9, (178, 28.5, 118))]; pos = lambda t: curve(K, t); vel = lambda t: (pos(t + .04) - pos(t - .04)) / .08; S.sky('amber', sun=(.88, .30, -.42), **AIR | dict(hazed=190, haze0=26))
    L = wood(S, (210, 36, 102), near=50, n=200000, trees=[(214, 82, 1., 1.05), (203, 121, 2.2, 1.), (234, 112, 4., 1.), (190, 88, .5, .95), (228, 66, 2., 1.1), (252, 130, 1.4, 1.), (268, 84, 3., 1.05)], light=(205, 102), wide=7, view=[(np.array(b) + (np.array(b) - a) * [.3, 0, .3], a, 100) for (_, a), (_, b) in zip(K, K[1:])]); hd = lambda t: yaw_of(vel(t)); turn_ = lambda t: float(np.clip(((hd(t + .15) - hd(t - .15) + math.pi) % (2 * math.pi) - math.pi) / .3 * .9, -.7, .7)); spin = lambda t: 2 * math.pi * float(ss(1.35, 2.32, t)); pit = lambda t: .30 - .9 * float(nrm(vel(t))[1]) * .6 + .25 * float(ss(2.7, 3.5, t))
    path = lambda t: T3(pos(t)) @ TRS((0, 0, 0), hd(t), pit(t), 0) @ T3((0, 1.2, 0)) @ rot((0, 0, 1), -turn_(t) * 1.0 + spin(t)) @ T3((0, -1.2, 0)); P = Rig(S, [(-9, 'glide', 0, 1)], path, faces=[(-9, 'neutral'), (.9, 'happy'), (2.6, 'neutral')], hide=['sword']); feather(S, P)
    c = lambda t: pos(t) + [0, 1.4, 0]; fr = lambda t: (lambda f: (f, np.array([f[2], 0, -f[0]])))(nrm(vel(t) * [1, .3, 1]))
    def cam(t):
        f, q = fr(t); s_ = curve([(-.3, 3.6), (.9, 2.6), (1.9, -1.6), (2.7, -3.2), (3.6, -3.0)], t); a = curve([(-.3, 7.0), (1.4, 6.2), (2.4, 6.4), (3.6, 8.2)], t); h = curve([(-.3, -.6), (1.0, -.9), (2.2, .5), (3.6, 2.0)], t); return dict(eye=c(t) + f * a + q * s_ + [0, h, 0] + wob(t * 1.6, .16), at=c(t) + f * .9 + q * (-.5 * np.sign(s_) * min(1, abs(s_))) , fov=float(curve([(-.3, 58), (1.8, 50), (3.6, 56)], t)), focus=c(t), fstop=2.4, roll=float(curve([(-.3, -7), (1.0, -3), (2.2, 6), (3.6, 3)], t)))
    S.eyef = cam
    for i, (a, b, h, ph, sz, sp) in enumerate(((-2.2, 4.4, .3, 0., .85, 1.), (-4.5, -4.0, 2.0, 2., .85, 1.15), (-1.6, -4.9, -1.5, 4., .75, .9), (-9., 5.6, 2.4, 1., .9, 1.05), (-11, -6., .4, 3., .9, 1.))):
        def g(t, a=a, b=b, h=h, ph=ph):
            f, q = fr(t); w = float(ss(1.3, 2.4, t)); an = ph + 2.6 * t; o = f * (a + .7 * math.sin(1.9 * t + ph)) + q * (b + .6 * math.sin(2.3 * t + ph)) + np.array([0, h + .55 * math.sin(3.1 * t + ph), 0]); return c(t) + o
        A = Actor(S, 'glimmerwing', [(-9, 'hover', ph * .2, sp)], (lambda t, g=g, ph=ph, sz=sz: T3(g(t)) @ TRS((0, 0, 0), hd(t) + .3 * math.sin(2 * t + ph), .18, .22 * math.sin(2.3 * t + ph), sz) @ T3((0, -.9, 0))), name=f'glim{i}', emitk=1.4, loop=('hover',))
    fall(S, 'leaves', 900, ((176, 22, 76), (250, 50, 126)), lambda t: t, size=.24, vel=(-1.4, -1.5, .8)); m = 260; drift(S, 'gold', m, ((178, 26, 80), (246, 46, 122)), vel=(-.4, .1, .2), size=.06, shape='mote', glow=2.2, cols=((1., .50, .12), (1., .62, .20))); rays(S, (212, 38, 100), (34, 7, 17), n=22, length=90, k=.17, width=(1., 3.6)); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 1.); open_sky(S, lambda t: pos(t) + [0, 1.2, 0], 2.8); S.cam(cam); S.lamp(lambda t: cam(t)['eye'] + np.array([0, 1.2, 0]), (1., .74, .5), 260, .6)
    hR = lambda t: (P.M('body/armR/elbowR', t) @ np.append(P.hand('R'), 1))[:3]; hL = lambda t: (P.M('body/armL/elbowL', t) @ np.append(P.hand('L'), 1))[:3]; [ribbon(S, 'wind%d' % i, h, k=.22, w=.022, n=20, env=lambda t: bump(1.35, 1.9, 2.75, t)) for i, h in enumerate((hR, hL))]
AIR = dict(suni=9., haze=(.40, .235, .215), hazes=(2.1, .98, .34), hazed=200, haze0=26, glowk=2.6)
SKY = dict(sun=SUN, **AIR)
SHOT = {'e1': (e1, 'amber'), 'e2': (e2, 'amber'), 'e3': (e3, 'amber'), 'e4': (e4, 'amber'), 'e5': (e5, 'amber'), 'e6': (e6, 'amber')}
if __name__ == '__main__': n = sys.argv.pop(1); S = Stage(n, sky='amber', **SKY); SHOT[n][0](S); S.go(); import resource; print('most memory %.1f GB' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
