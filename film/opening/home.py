"""Windmill Rise at sunrise: shots b1 to b8, from the first bass drop to the silence on top of the mill."""
from filmkit import *
from actors import Actor, blinks, folder, decomp, blend
from sets import *
from sets import cache, pc2
HUB = np.array([90., 38.12, 105.5]); MILL = np.array([90., 24., 96.])
def rot_z(a, c=HUB): M = np.eye(4); q, s_ = math.cos(a), math.sin(a); M[:2, :2] = [[q, -s_], [s_, q]]; c = np.array([c[0], c[1], 0.]); M[:3, 3] = c - M[:3, :3] @ c; return M
def az(a, el): """direction from a compass bearing (0 north, 90 east) and a height, degrees"""; a, el = math.radians(a), math.radians(el); return (math.sin(a) * math.cos(el), math.sin(el), -math.cos(a) * math.cos(el))
def rise(S, drop=(), speed=.55, sails=True, **k):
    """the home level with the mill's sails turning (every sail's board stays level)"""
    L = S.level('windmill-rise', drop=['pip', 'npc', 'chest', 'foe', *drop], **k)
    if sails:
        R = [o for n, o in L.objs.items() if n[:3] in ('014', '015', '017', '019', '021')]; W = [o for n, o in L.objs.items() if n[:3] in ('016', '018', '020', '022')]; ang = speed if callable(speed) else (lambda t: -speed * t)
        for o in R: S.move(o, lambda t: rot_z(ang(t)))
        AT = {'016': (85.032, 34.619), '018': (86.494, 43.092), '020': (94.968, 41.631), '022': (93.506, 33.157)}     # where each board hangs on its sail
        for o in W:
            c = np.array(AT[[n for n in L.objs if L.objs[n] is o][0][:3]])
            def f(t, c=c): M = np.eye(4); p = rot_z(ang(t)) @ np.array([c[0], c[1], 0, 1.]); M[:2, 3] = p[:2] - c; return M
            S.move(o, f)
        L.ang = ang
        def ride(k, t): c = np.array([*AT[k], 0, 1.]); p = (rot_z(ang(t)) @ c)[:2] - c[:2]; return np.array([p[0], p[1], 0.])
        L.ride = ride                          # how far board k has moved from its place in the game
    return L
def far(S, k=.62, glint=False, **q):
    """the mountains all round, a little lower than the kit's so the far peak fits a wide picture; they throw no shadow on the valley"""
    p = S.peaks(glint=False, **q); p.scale = (1, 1, k); p.visible_shadow = False; S.peak = S.peak * [1, k, 1]
    if glint: S.glint(S.peak + [0, 5, 0], 46 if glint is True else glint)
    return p
def mist(S, spots, col=(1., .72, .42), k=.10, flow=(1.2, 0, 0)):
    """low soft banks of morning mist: (x, y, z, width, height)"""
    m = S.light_mat(col, k, soft=True); R = np.random.default_rng(5); O = []
    for x, y, z, w, h in spots:
        o = S.mesh('mist', np.array([[-w, -h, 0], [w, -h, 0], [w, h, 0], [-w, h, 0]]) / 2, np.array([[0, 1, 2], [0, 2, 3]]), [m], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1]]), blender=False); q = R.uniform(.5, 1.4); S.move(o, lambda t, x=x, y=y, z=z, q=q: TRS((x + flow[0] * q * t, y, z)), scale=False); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; O.append(o)
    return O
def rays(S, at, off, L=150, r=2.2, col=(1., .70, .36), k=.5, d=None):
    """shafts of low sun: they all run away from the sun, so the eye sees them fan out from it. off: list of (side, up, width)"""
    d = -np.array(S.sundir if d is None else d, "f8"); s_ = np.cross(d, [0, 1, 0]); s_ /= np.linalg.norm(s_); u = np.cross(s_, d); at = np.array(at, "f8")
    for a, b, w in off: p = at + s_ * a + u * b; beam(S, p, p + d * L, r * w, r * w * 1.5, col=col, k=k, n=3)
def out(t, T, p=2.2, tail=.08):
    """0..1: enters at full speed, arrives softly, keeps a breath of drift"""
    u = np.clip(t / T, -.05, 1.); return (1 - (1 - min(u, 1)) ** p) * (1 - tail) + tail * u
def sunlamp(S, d, k=None, col=None):
    """the light on the land from another side than the sun we see (a cheat as old as cinema)"""
    b = bv(np.array(d, "f8")); S.sun.rotation_quaternion = Vector(b).to_track_quat("Z", "Y")
    if k: S.sun.data.energy = k
    if col: S.sun.data.color = col
def sundisc(S, size=1., k=1., d=None, dist=2600., eye=(80, 30, 160)):
    """the sun itself: a hot core and two soft rings far away, behind everything"""
    p = np.array(eye) + np.array(S.sundir if d is None else d) * dist; f = dist / 1000.
    halo(S, p, 26 * size * f, (1., .86, .62), 34 * k); halo(S, p, 95 * size * f, (1., .62, .26), 2.2 * k); halo(S, p, 330 * size * f, (1., .50, .20), .55 * k); return p
class Act(Actor):
    """an Actor whose limbs can be turned on top of a clip: pose = [(part, f(t) -> matrix)], inner parts first; everything that hangs on the part follows"""
    def __init__(s, S, id, tl, path, pose=(), **k): s.pose = pose; super().__init__(S, id, tl, path, extra=s.ex if pose else None, **k)
    def turn(s, n, t):
        q, p, u = s.at(t); M = np.eye(4)
        for a, f in s.pose:
            if n == a or n.startswith(a + '/'):
                R = s.raw(q, a, 0, t)
                if p is not None and u < 1: Q = s.raw(p, a, 0, t); R = R if Q is None else blend(Q, R, u)
                M = R @ f(t) @ np.linalg.inv(R) @ M
        return M
    def ex(s, n, t): q = s.at(t)[0]; R = s.raw(q, n, 0, t); return None if R is None else np.linalg.inv(R) @ s.turn(n, t) @ R
    def local(s, n, t, k=0):
        e, s.extra = s.extra, None; M = Actor.local(s, n, t, k); s.extra = e; return M if M is None or not s.pose else s.turn(n, t) @ M
    def _face(s, bk, *a):
        """one more face, put together from the game's own: the eyes of 'determined' with the closed mouth of 'neutral'"""
        F = bk['faces']; f = W0 + '/film/cache/pip_resolve.png'
        if not os.path.exists(f):
            import cv2; d, n = (cv2.imread(f'{s.d}/{F[k]}') for k in ('determined', 'neutral')); h, w = d.shape[:2]; o = d.copy()
            for x0, y0, x1, y1 in ((120, 105, 240, 180), (285, 5, 345, 95)): q = np.s_[int(y0 / 520 * h):int(y1 / 520 * h), int(x0 / 520 * w):int(x1 / 520 * w)]; o[q] = n[q]
            cv2.imwrite(f, o)
        return super()._face({**bk, 'faces': {**F, 'resolve': os.path.relpath(f, s.d)}}, *a)
def ears(P, f, y0=.78):
    """wind in the ears: f(t) -> (back, side) bend in radians, on top of what the clip does. Rewrites the streamed points of the head"""
    for (n, k), o in P.obj.items():
        if n != 'body/head' or o['mode'] != 'pos': continue
        p = o.modifiers['cache'].filepath; raw = open(p, 'rb').read(); h, V = raw[:32], np.frombuffer(raw[32:], '<f4').copy(); N = len(o.data.vertices); V = V.reshape(-1, N, 3)
        for i in range(len(V)):
            t = (i - 2) / 2 / FPS; a, b_ = f(t); M = P.path(t) @ P.turn(n, t) @ P.raw(P.at(t)[0], n, 0, t) if hasattr(P, 'turn') else P.M(n, t); I = np.linalg.inv(M); w = np.stack([V[i][:, 0], V[i][:, 2], -V[i][:, 1]], 1) @ I[:3, :3].T + I[:3, 3]
            k_ = ss(y0 - .1, y0 + .42, w[:, 1]) * (np.abs(w[:, 0]) > .12); y, z = w[:, 1] - y0, w[:, 2].copy(); L = np.maximum(y, 0); w[:, 2] -= np.sin(a * k_) * L; w[:, 0] += np.sin(b_ * k_) * L; w[:, 1] -= (1 - np.cos(np.hypot(a, b_) * k_)) * L
            V[i] = bv(w @ M[:3, :3].T + M[:3, 3])
        open(p, 'wb').write(h + V.astype('<f4').tobytes())
def gust(t, a=.35, s=0.): """uneven wind, never quite still"""; return a * (.6 + .4 * math.sin(2.1 * t + s) + .25 * math.sin(9.3 * t + 2 * s) * (.5 + .5 * math.sin(1.7 * t + s)))
def noshade(L, *k):
    """these pieces of the level throw no shadow (rim walls, the woods behind the camera)"""
    for n, o in L.objs.items():
        if n[:3] in k: o.visible_shadow = False
    for o in bpy.data.objects:
        if 'forest' in k and o.name.startswith('forest'): o.visible_shadow = False
def feet(S, objs, x, z, top):
    """height of the first of these objects under a point"""
    from mathutils.bvhtree import BVHTree
    b = -1e9
    for o in objs:
        if '_bvh' not in o: pass
        q = S.__dict__.setdefault('_bv', {}); t = q.get(o.name)
        if t is None: v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); f = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', f); t = q[o.name] = BVHTree.FromPolygons(v.reshape(-1, 3).tolist(), f.reshape(-1, 3).tolist(), all_triangles=True)
        l = t.ray_cast(Vector((x, -z, top)), Vector((0, 0, -1)), 200)[0]
        if l is not None: b = max(b, l[2])
    return b
def woods(S, L, name, p, yaw, sc, kind, tint):
    """the level's real trees planted where I want them"""
    from level import bakes
    f = L.j['forest']; D = L.D; T_ = getattr(L, '_trees', None); BK = bakes()
    if T_ is None:
        T_ = L._trees = []
        for q in f['trees']:
            P, T, U, n = [], [], [], 0
            for g in q: A, t = D.geo(g['geo']); M = np.array(g['matrix']).reshape(4, 4).T; P.append(A['position'] @ M[:3, :3].T + M[:3, 3]); T.append(t + n); U.append(A['uv']); n += len(P[-1]); mt = D.mats[g['mat']]
            m = S.paint(BK[mt['key']][0], leaf=.2, tint='inst') if mt['key'] in BK else S.paint(D.texfile(mt['map']), flip=not L.j['textures'][mt['map']]['flipY'], leaf=.2, tint='inst'); T_.append(S.mesh('tree', np.concatenate(P), np.concatenate(T), [m], uv=np.concatenate(U), link=False))
    return S.plant(name, T_, p, yaw, sc, kind, tint)
def openland(S, L, pk, k):
    """the rim hills sink away behind the valley's edge, so that from the mill's top one sees the whole world: woods, the golden wood west, the cove's light east"""
    D = L.D; W, H = D.W, D.D; low = lambda x, y, z: y - (y - 3) * .94 * ss(4, 85, np.maximum.reduce([-x, x - W, -z, z - H, 0 * x])) - 5 * ss(60, 150, np.maximum.reduce([-x, x - W, -z, z - H, 0 * x])); r = np.random.default_rng(3)
    for n, o in L.objs.items():
        if n[:3] == '010': v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[:, 2] = low(v[:, 0], v[:, 2], -v[:, 1]); o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    f = L.j['forest']; a, b = D.arr(f['iA']).copy(), D.arr(f['iB']); a[:, 1] = low(a[:, 0], a[:, 1], a[:, 2]); q = (a[:, 2] < 150) & ~((a[:, 2] < 14) & (a[:, 0] > 112) & (r.random(len(a)) < .72)); a, b = a[q], b[q]; woods(S, L, 'near wood', a[:, :3], b[:, 0], a[:, 3], np.round(b[:, 1]), np.array(f['tint'])[None] * (.8 + .42 * b[:, 2:3]))
    from mathutils.bvhtree import BVHTree
    v = np.empty(len(pk.data.vertices) * 3, 'f4'); pk.data.vertices.foreach_get('co', v); t = np.empty(len(pk.data.loops), 'i4'); pk.data.loops.foreach_get('vertex_index', t); B_ = BVHTree.FromPolygons(v.reshape(-1, 3).tolist(), t.reshape(-1, 3).tolist(), all_triangles=True)
    def y(x, z): h = B_.ray_cast(Vector((x, -z, 2000)), Vector((0, 0, -1)), 4000)[0]; return None if h is None else h[2] * k
    def field(name, a0, a1, r0, r1, n, cols, sc, cut=.36, hi=150):
        A = np.radians(r.uniform(a0, a1, n)); R = np.sqrt(r.uniform(r0 ** 2, r1 ** 2, n)); x, z = 90 + np.sin(A) * R, 96 - np.cos(A) * R; c = fbm(x / 110 + 5, z / 110 + 5, 4, 4) - .60 * ss(.45, 1., np.abs(2 * (np.degrees(A) - a0) / (a1 - a0) - 1)) - .3 * ss(.7, 1., (R - r0) / (r1 - r0)) - .25 * ss(.15, 0, (R - r0) / (r1 - r0)); P = [(x[i], h, z[i], i) for i in range(n) if c[i] > cut and (h := y(x[i], z[i])) is not None and 3.5 < h < hi]; P = np.array(P); m = len(P); C = np.array(cols)[r.integers(0, len(cols), m)] * r.uniform(.75, 1.25, (m, 1)); woods(S, L, name, P[:, :3], r.random(m) * 6.28, r.uniform(.8, 1.35, m) * sc, r.integers(0, 3, m), C)
    field('golden wood', -38, 5, 185, 700, 11000, [(3.4, 1.9, .05), (3.0, 1.45, .03), (3.6, 2.2, .08), (2.6, 1.0, .03)], 2.1, .27); field('far wood', 3, 17, 230, 800, 2600, [(1.5, 1.35, .6), (1.1, 1.2, .5)], 1.5, .33); field('high wood', -30, 70, 800, 1500, 5000, [(1.3, 1.2, .5), (1., 1.1, .45), (2.2, 1.3, .1)], 1.7, .38, 62)
    a = np.radians(np.linspace(14, 80, 60)); R = np.linspace(170, 1500, 30); A, R = np.meshgrid(a, R); P = np.stack([90 + np.sin(A) * R, np.full(A.shape, 9.), 96 - np.cos(A) * R], -1).reshape(-1, 3); i = np.arange(P.shape[0]).reshape(A.shape); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    def w(N): p = N('ShaderNodeNewGeometry').outputs['Position']; h = N.noise(p, .35, 3., .6); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.03, .30, .32), Roughness=.22, Specular_IOR_Level=.9, Normal=N('ShaderNodeBump', 0, Strength=.35, Distance=1., Height=h), Emission_Color=(1., .62, .26), Emission_Strength=N.math('MULTIPLY', N.step(.58, .74, N.noise(N.vmath('MULTIPLY', p, (.6, 1.6, 1)), .16, 2., .5)), 3.2))
    S.mesh('cove', P, T, [S.mat('coveglitter', w)])
def hardcut(S, H):
    """several set-ups in one shot: nothing slides from one to the next, and the blur looks forward so that it never mixes two of them"""
    S.sc.render.motion_blur_position = 'START'; S.sc.render.motion_blur_shutter = .4; F = {round(h * FPS) - 1 for h in H}
    for a in bpy.data.actions:
        for q in ([*a.fcurves] if hasattr(a, 'fcurves') else [f for la in a.layers for st in la.strips for cb in st.channelbags for f in cb.fcurves]):
            for k in q.keyframe_points:
                if round(k.co[0]) in F and abs(k.co[0] - round(k.co[0])) < .01: k.interpolation = 'CONSTANT'
RUN = .6183          # two strides of the run clip, from .267 on: its first pictures are the start of the run and may not come back
def running(T, k=1., t0=-1.): """a run without a seam"""; n = int((T - t0) * k / RUN) + 2; return [(t0 + i * RUN / k, 'run', .267, k) for i in range(n)]
def b1(S):
    """DROP. up past the orchard, over the crest: the sun bursts from behind the mill, the whole valley lies open"""
    V = az(22.6, 7.8); S.sky('dawn', sun=V, haze0=60, hazed=460, hazeh=22, hazez=4, suni=13, glowk=1.5, size=.8, haze=(.20, .36, .68), hazes=(1.9, .98, .42), hor=(1.25, .66, .32), mid=(.20, .42, .74), top=(.03, .13, .48), sky=1.)
    L = rise(S, speed=lambda t: -.42 * t + .62); far(S, .60); S.clouds(az=(-60, 60), n=16, y=(120, 330), r=(900, 1700), size=(50, 130), seed=9, col=(.80, .76, .80)); sunlamp(S, az(74, 20), 13); sundisc(S)
    birds(S, center=(84, 44, 128), r=20, n=11, speed=.5, size=1.)
    mist(S, [(60, 5, 150, 90, 14), (110, 8, 140, 80, 12), (30, 9, 110, 70, 16), (130, 14, 96, 60, 16), (60, 12, 80, 70, 16), (100, 22, 50, 160, 26)], k=.35)
    rays(S, HUB + [18, 0, -30], [(-9, 3, 1.3), (-4, -7, 1.), (5, 5.5, 1.3), (9, -3, 1.8), (-14, -4, 1.5)], k=.15)
    drift(S, 'pollen', 70, ((36, 6, 160), (80, 40, 216)), vel=(1.5, .3, .6), size=.07, cols=((1., .65, .3),), shape='mote', glow=1.4)
    def cam(t):
        u = out(t, S.T, 2.1, .1); e = mix((66, 7.5, 180), (46, 25.5, 219), u); a = mix((91, 27, 96), (84.5, 29, 96), u); return dict(eye=e, at=a, fov=mix(66, 55, u), focus=60., fstop=5.6, roll=mix(-2., 0, u))
    S.cam(cam)
def sharpen(A, folder_):
    """the same shapes with their sharper paint (models report, section 10); the picture's alpha is its glow"""
    d = W0 + '/readers/models/work/models/' + folder_ + '/out/'; z = np.load(d + 'game_hi.npz'); S = A.S; names = [k[4:] for k in z.files if k.startswith('pos_')]
    def b(N):
        t = N('ShaderNodeTexImage', _image=S.img(d + 'tile_hi.png'), Vector=N('ShaderNodeUVMap', 0)); c = N('ShaderNodeHueSaturation', 0, Color=t.outputs[0], Saturation=1.06, Value=1.08); g = N.math('DIVIDE', N.math('SUBTRACT', 1, t.outputs[1]), .784, clamp=True); nb = N('ShaderNodeBump', 0, Strength=.35, Distance=.03, Height=N('ShaderNodeRGBToBW', 0, Color=c))
        return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.82, Specular_IOR_Level=.25, Normal=nb, Emission_Color=c, Emission_Strength=N.math('MULTIPLY', g, 1.6))
    S.img(d + 'tile_hi.png').alpha_mode = 'CHANNEL_PACKED'; m = S.mat(('sharp', folder_), b)
    for (n, k), o in A.obj.items():
        if o['mode'] != 'rigid': continue
        v = np.array([q.co[:] for q in o.data.vertices]); q = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); bb = np.concatenate([q.min(0), q.max(0)]); e = {i: np.abs(np.concatenate([z['pos_' + i].min(0), z['pos_' + i].max(0)]) - bb).max() for i in names}; i = min(e, key=e.get)
        if e[i] > .02: print('no sharper paint for', n, k, e[i]); continue
        T = z['idx_' + i].astype(int); u = z['uv_' + i][T]; h = S.mesh('hi ' + i, z['pos_' + i], T, [m], uv=u, link=False); o.data = h.data
def cottage(S, L, opens=99., speed=1.):
    """Pip's map cottage with its round door that opens; the level's own copy goes away"""
    for n, o in L.objs.items():
        if n[:3] in ('123', '124', '126'): o.hide_render = True
    C = Actor(S, 'cottage', [(-9, 'close', 9., 0), (opens, 'open', 0, speed)], lambda t: TRS((22, 2, 190)), name='cottage'); sharpen(C, 'homestead/cottage'); return C
def b2(S):
    """the round teal door swings open, Pip ducks out into the sun and breathes the morning"""
    S.sky('dawn', sun=az(262, 21), sunc=(1., .68, .40), suni=8.5, hazed=320, haze0=30, glowk=.8, haze=(.26, .40, .66), mid=(.24, .44, .80), top=(.06, .20, .62), hor=(.80, .66, .56), sky=1.15)
    L = rise(S, sails=False, drop=['prop']); noshade(L, '006', '003', '010', 'forest'); far(S, .6); C = cottage(S, L, .12, 1.15)
    c = np.array([20.41, 0, 192.68]); n = np.array([-.5, 0, .866]); body = [o for (q, k), o in C.obj.items() if q == 'mesh']; w0 = 22, 2, 190
    d = lambda t: curve([(.30, -1.25), (.62, -.75), (1.75, 1.75), (2.15, 2.05)], t); P0 = lambda t: c + n * d(t)
    gx = np.linspace(-1.6, 3, 60); gy = np.array([max(L.y(*(c + n * q)[[0, 2]]), 2 + feet(S, body, (c + n * q)[0] - 22, (c + n * q)[2] - 190, 1.2) if q > -.35 else 2.62) for q in gx]); gy = np.convolve(np.pad(gy, 5, 'edge'), np.ones(11) / 11, 'valid'); print('floor', gy.round(2)[::6])
    def path(t):
        q = d(t); duck = ss(-.9, -.35, q) * ss(.75, .15, q); y = np.interp(q, gx, gy); turn = curve([(1.5, 0), (2.4, .10)], t); return TRS((*(P0(t)[[0]]), y, P0(t)[2]), yaw=yaw_of(n) + turn, pitch=.30 * duck, s=(1, 1 - .10 * duck, 1))
    look = lambda t: TRS(yaw=curve([(1.5, 0), (2.3, -.30), (3.3, -.36)], t), pitch=curve([(1.4, 0), (1.9, .12), (2.7, -.20), (3.3, -.17)], t)); breath = lambda t: TRS(s=(1 + .02 * ss(2.0, 2.8, t), 1 + .035 * ss(2.0, 2.8, t), 1 + .05 * ss(2.0, 2.8, t)), pitch=-.05 * ss(2.0, 2.8, t))
    P = Act(S, 'pip', [(-9, 'walk', 0, .95), (1.85, 'idle', 0, 1)], path, pose=[('body/head', look), ('body', breath)], faces=[(-9, 'neutral'), (1.95, 'blink'), (2.5, 'neutral')], hide=('sword',)); ears(P, lambda t: (.5 * ss(-.8, -.3, d(t)) * ss(.9, .3, d(t)) + gust(t, .12) * ss(1.6, 2.2, t), gust(t, .06, 2)))
    halo(S, (17.93, 5.45, 191.75), .55, (1., .66, .26), 1.3); S.lamp((21.3, 4.0, 191.2), (1, .58, .26), 420, .3)
    L.lawn((18.2, 2, 200.6), 5, 34000); drift(S, 'petals', 40, ((12, 1.8, 190), (24, 6.5, 201)), vel=(1.3, -.3, .4), size=.07, cols=((.95, .55, .60), (.95, .80, .55)), shape='petal')
    S.cam(lambda t: dict(eye=mix((17.3, 2.35, 203.2), (17.6, 3.1, 200.6), glide(0, 1, t, S.T)), at=mix((20.6, 4.35, 193.), (20.1, 4.05, 193.6), ss(.2, 2.6, t)), fov=42, focus=P0(t) + [0, 3.8, .3] if t > .5 else (20.4, 3.6, 193), fstop=2.))
def blotted():
    """the Atlas sheet of home with the ink run over everything but the hill"""
    f = W0 + '/maps/home_blotted.jpg'
    if os.path.exists(f): return f
    import cv2; im = cv2.imread(W0 + '/maps/windmill-rise_full_2k.jpg').astype('f4') / 255; h, w = im.shape[:2]; X, Y = np.meshgrid(np.arange(w) / w, np.arange(h) / w); n = fbm(X * 5, Y * 5, 6, 3); r = np.random.default_rng(4); d = np.full((h, w), -9., 'f8'); c = (.55, .43 * h / w)
    for i in range(46):
        a = r.random() * 6.283; q = r.uniform(.30, .75); x, y, s_ = c[0] + math.cos(a) * q, c[1] + math.sin(a) * q * 1.2, r.uniform(.05, .17); d = np.maximum(d, s_ - np.hypot(X - x, Y - y))
    for i in range(130): x, y, s_ = r.random(), r.random() * h / w, r.uniform(.002, .012); d = np.maximum(d, (s_ - np.hypot(X - x, Y - y)) if np.hypot(x - c[0], y - c[1]) > .2 else -9)
    d = d + (n - .5) * .12; k = ss(-.004, .004, d)[..., None]; edge = ss(-.05, 0, d)[..., None] * (1 - k); ink = np.array([.055, .025, .035]) * (1 + 1.6 * (fbm(X * 9, Y * 9, 4, 8)[..., None] - .4)); im = im * (1 - .45 * edge) * (1 - k) + ink * k; cv2.imwrite(f, (np.clip(im, 0, 1) * 255).astype('u1'), [1, 93]); return f
def sheet(S, f, w, path=None, curl=.06, n=14, name='sheet', flap=0., seed=0., rough=.75, leaf=.18):
    """a sheet of old paper that lifts a little in the wind. Local space: x right, y up, faces +z. path(t) -> matrix"""
    im = S.img(f); h = w * im.size[1] / im.size[0]; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); U = np.stack([u, v], -1).reshape(-1, 2); i = np.arange(n * n).reshape(n, n); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    def g(t):
        x, y = (U[:, 0] - .5), (U[:, 1] - .5); c = (2 * np.abs(x)) ** 3 * (2 * np.abs(y)) ** 2; z = curl * w * (c * 1.4 + .25 * np.sin(5 * x + 3 * y + seed)) + flap * w * np.sin(7 * t + 6 * x + 4 * y + seed) * (.2 + .8 * U[:, 0]) * (.4 + .6 * (1 - U[:, 1])); P = np.stack([x * w, y * h, z], 1); M = path(t) if path else np.eye(4); return P @ M[:3, :3].T + M[:3, 3]
    return deform(S, name, g, T, [S.paint(f, rough=rough, bump=.1, leaf=leaf, sat=1.)], uv=U)
def b3(S):
    """Aunt Vellum gives him the brass spyglass; between them the Atlas glows in the low sun, blotted black but for one hill"""
    S.sky('dawn', sun=az(190.5, 13.4), sunc=(1., .62, .32), suni=13, hazed=420, haze0=30, glowk=1.0, hazeh=26, haze=(.24, .38, .66), hazes=(1.15, .60, .27), mid=(.26, .44, .76), top=(.05, .18, .55), sky=1.15)
    L = rise(S, speed=.3, drop=['prop']); noshade(L, '010', 'forest'); far(S, .5, north=False); sunlamp(S, az(204, 18)); sundisc(S, .8, .8, eye=(98.4, 25.1, 99.9))
    A = np.array([97.2, 24., 105.4]); w = np.array([-1., 0, .12]); w /= np.linalg.norm(w); out_ = np.array([-w[2], 0, w[0]]) * -1.; V0, P0 = A - w * 1.62, A + w * 1.30; open_ = -.50   # she stands left (east), he right; the camera looks south, out over the valley
    B0 = A + out_ * 1.25 + w * .1; by = yaw_of(-out_); y0 = L.y(B0[0], B0[2]); print('board', B0, y0, out_)
    bd = Actor(S, 'mapboard', 'idle', lambda t: TRS([B0[0], y0, B0[2]], yaw=by, s=(1.05, 1.42, 1.05))); [setattr(o, 'visible_shadow', False) for o in bd.obj.values()]
    sheet(S, blotted(), 1.42, lambda t: TRS(B0 - out_ * .34 + [0, 1.72, 0], yaw=by, pitch=-.06), curl=.03, flap=.008, leaf=.45)
    V = Act(S, 'vellum', [(-9, 'idle', .5, 1), (.10, 'give', .1, .92)], lambda t: TRS(V0, yaw=yaw_of(w) + open_), pose=[('body/head', lambda t: TRS(yaw=.12, pitch=.12 * ss(.3, 1.2, t), roll=.10 * ss(1.9, 2.7, t)))], hide=('scroll',)); sharpen(V, 'homestead/vellum')
    lo = lambda t: TRS(pitch=curve([(.3, .05), (1.4, .20), (2.2, .24), (2.8, -.06)], t), yaw=-.12 * ss(2.9, 2.4, t)); P = Act(S, 'pip', [(-9, 'idle', 0, 1), (.75, 'read', 0, .8)], lambda t: TRS(P0, yaw=yaw_of(-w) - open_), pose=[('body/head', lo)], faces=[(-9, 'neutral'), (.55, 'surprised'), (1.75, 'neutral'), (2.3, 'blink'), (2.42, 'neutral')], hide=('sword', 'handR')); ears(P, lambda t: (gust(t, .10), gust(t, .05, 2)))
    G = lambda t: V.M('body/wingL', t) @ np.array([.10, -.38, .30, 1.])
    def spy(t):
        k = ss(1.35, 1.95, t); a = G(t)[:3]; b_ = (P.M('body/armR/elbowR', t) @ np.array([.06, -.36, .10, 1.]))[:3]; q = mix(a, b_, k) + [0, .10 * math.sin(math.pi * k), 0]; return TRS(q, yaw=by, roll=mix(1.0, -.5, k), s=1.35)
    Actor(S, 'spyglass', [(-9, 'idle', 0, 1), (2.1, 'extend', 0, 1)], spy, rough=.3, gain=1.3); print('hands', G(1.3).round(2), spy(2.3)[:3, 3].round(2))
    S.glint(spy(1.72)[:3, 3] - out_ * .3,   .22, (1, .85, .55), 7, lambda t: ss(1.45, 1.72, t) * ss(2.35, 1.8, t))
    S.area(A - out_ * 5 + [0, 3.2, 0], A + [0, 1.6, 0], 3.0, (1., .78, .58), 190)
    drift(S, 'motes', 60, (A - [5, -.2, 5], A + [5, 5, 4]), vel=(.5, .1, .1), size=.018, cols=((1, .75, .4),), shape='mote', glow=2.)
    S.cam(lambda t: dict(eye=A - out_ * mix(5.9, 5.3, glide(0, 1, t, S.T)) - w * mix(2.0, 1.5, glide(0, 1, t, S.T)) + [0, 1.12, 0], at=A - w * .12 + [0, 1.66, 0], fov=51, focus=spy(t)[:3, 3], fstop=1.6))
def b4(S):
    """quiet. Pip reads the blotted sheet; the wind comes, his ears lift, he looks up, and he has decided"""
    S.sky('dawn', sun=az(182, 8.8), sunc=(1., .62, .32), suni=13, hazed=300, haze0=20, glowk=1.2, hazeh=26, haze=(.24, .38, .66), hazes=(1.25, .66, .30), mid=(.22, .42, .76), top=(.05, .18, .55), sky=1.1)
    L = rise(S, sails=False, drop=['prop']); noshade(L, '010', 'forest'); far(S, .5, north=False); S.clouds(az=(140, 240), n=8, y=(90, 230), r=(1200, 1800), size=(60, 130), seed=9, col=(.80, .76, .80)); sunlamp(S, az(212, 26)); sundisc(S, .9, .8, eye=(101, 25, 98))
    B0 = np.array([99.6, L.y(99.6, 104.4), 104.4]); yaw = math.pi - .22; print(B0, L.y(101, 97.8))
    up = lambda t: ss(1.45, 2.25, t); wind = lambda t: ss(1.05, 1.5, t) * (1 - .45 * ss(1.9, 2.9, t))
    head = lambda t: TRS(pitch=mix(.27 + .03 * math.sin(2 * t), -.13, up(t)), yaw=mix(-.10 + .20 * ss(.1, 1.1, t), .10, up(t)), roll=mix(.06, -.02, up(t)))
    P = Act(S, 'pip', [(-9, 'read', .8, .0), (-8.9, 'idle', 0, 1)], lambda t: TRS(B0, yaw=yaw), pose=[('body/head', head), ('body', lambda t: TRS(pitch=mix(.06, -.05, up(t)), s=(1, 1 + .015 * math.sin(1.9 * t), 1))), ('body/armL', lambda t: TRS(pitch=-.55)), ('body/armR', lambda t: TRS(pitch=-.55))], faces=[(-9, 'neutral'), (.30, 'worried'), (1.62, 'blink'), (1.75, 'worried'), (2.42, 'blink'), (2.54, 'resolve')], hide=('sword', 'handR'))
    ears(P, lambda t: (.12 + .62 * wind(t) * (1 + .22 * math.sin(11 * t)), -.30 * wind(t) * (1 + .3 * math.sin(8 * t + 1))))
    low = lambda t: ss(1.6, 2.7, t); sh = lambda t: TRS(B0, yaw=yaw) @ TRS((.02, mix(1.0, .66, low(t)), mix(.80, .74, low(t))), yaw=math.pi, pitch=mix(.55, .85, low(t)), roll=.05 * math.sin(1.3 * t))
    sheet(S, blotted(), .95, sh, curl=.05, flap=.016, leaf=.55, n=20)
    n = np.array([math.sin(yaw), 0, math.cos(yaw)]); r = np.array([n[2], 0, -n[0]]); S.area(B0 + n * 4 + r * 1.5 + [0, 2.6, 0], B0 + [0, 1.6, 0], 2.2, (1., .80, .62), 110)
    drift(S, 'petals', 20, (B0 + [-4, .3, -1.6], B0 + [4, 3.4, 1.4]), vel=(-2.6, .25, .9), size=.05, cols=((.95, .60, .62), (.95, .82, .55)), shape='petal'); drift(S, 'pollen', 26, (B0 + [-3, .4, -1.3], B0 + [3, 3.2, 1.2]), vel=(-1.1, .1, .3), size=.014, cols=((1, .75, .4),), shape='mote', glow=2.)
    k = lambda t: glide(0, 1, t, S.T); eye = lambda t: B0 + n * mix(6.4, 5.0, k(t)) + r * mix(.2, -.7, k(t)) + [0, mix(1.25, 1.05, k(t)), 0]; F = lambda t: P.M('body/head', t)[:3, 3] + n * .52 + [0, .45, 0]
    S.cam(lambda t: dict(eye=eye(t), at=B0 + r * mix(-.75, -.62, k(t)) + [0, mix(1.72, 1.92, ss(.8, 2.6, t)), 0], fov=36, focus=mix(np.linalg.norm(sh(t)[:3, 3] - eye(t)), np.linalg.norm(F(t) - eye(t)), ss(1.25, 1.95, t)), fstop=.8))
def b5(S):
    """drums back: he runs, down the ramp and through the grass, straight at us, the mill high behind him"""
    S.sky('dawn', sun=az(351, 17), sunc=(1., .62, .32), suni=13, hazed=190, haze0=26, glowk=2.4, hazeh=60, hazez=4, haze=(.22, .38, .68), hazes=(1.4, .74, .34), mid=(.34, .50, .74), top=(.05, .20, .56), hor=(1.2, .72, .42), sky=1.1)
    L = rise(S, speed=.6, drop=['prop']); noshade(L, '010', 'forest'); far(S, .6); S.clouds(az=(-60, 60), n=12, y=(420, 760), r=(900, 1700), size=(60, 150), seed=9, col=(.86, .70, .64)); sunlamp(S, az(48, 27)); sundisc(S, 1., .9, eye=(91, 6, 158)); birds(S, center=(96, 50, 118), r=14, n=7, speed=.7, size=.8)
    zs = np.arange(132, 186, .25); ys = np.array([L.y(90, z) for z in zs]); ys = np.convolve(np.pad(ys, 3, 'edge'), np.ones(7) / 7, 'valid'); ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs), np.diff(ys)))]); s0 = np.interp(138.5, zs, ln)
    def on(q): z = np.interp(q, ln, zs); return np.array([90 + .45 * math.sin(.30 * (z - 140)) * ss(150, 160, z), np.interp(z, zs, ys), z])
    p = lambda t: on(s0 + 7.4 * t); g = lambda t: p(t + .1) - p(t - .1)
    P = Act(S, 'pip', running(S.T, .9), lambda t: TRS(p(t), yaw=yaw_of(g(t)), pitch=.10), pose=[('body/head', lambda t: TRS(pitch=.16, yaw=.08 + .08 * math.sin(1.4 * t)))], faces=[(-9, 'neutral'), (1.0, 'blink'), (1.1, 'resolve')], hide=('sword',), blendt=.10); S.sc.render.motion_blur_shutter = .36; ears(P, lambda t: (.25 + .10 * math.sin(17 * t), .05 * math.sin(13 * t)))
    for i, (x, z, r, n) in enumerate([(90, 163, 6, 42000), (90, 172, 6, 42000), (87, 154, 4, 16000), (93, 154, 4, 16000)]): L.lawn((x, 0, z), r, n, seed=i + 1)
    L.lawn((92.6, 0, 164), 3.2, 1100, h=.46, seed=9); L.lawn((92.8, 0, 172), 4, 1200, h=.46, seed=10); L.lawn((90, 0, 131), 7, 9000, seed=11)
    for i, z in enumerate(np.arange(140.5, 157.5, 1.1)): L.lawn((92.05 + .22 * math.sin(7.3 * i), 0, z), .40 + .16 * math.sin(4.1 * i), 150, h=.42, seed=20 + i, only_green=False, col=(.13, .30, .03)); L.lawn((88.1 + .2 * math.sin(5.7 * i), 0, z + .4), .42 + .16 * math.sin(3.3 * i), 170, h=.42, seed=40 + i, only_green=False, col=(.13, .30, .03))
    for nm, x0, x1 in (('petals', 83, 90.2), ('petals2', 93.1, 99)): drift(S, nm, 130, ((x0, 2.5, 140), (x1, 8, 182)), vel=(.8, .5, -2.2), size=.075, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal', swirl=1.4); drift(S, 'whip', 60, ((92.4, 3, 146), (94, 7, 184)), vel=(.3, .3, -1.), size=.05, cols=((.95, .82, .50), (.35, .50, .10)), shape='leaf')
    def cam(t):
        a = on(s0 + 7.4 * t + mix(4.6, 3.7, t / S.T)); e = a + [mix(1.5, 1.15, t / S.T), mix(.72, .92, ss(1.6, 2.7, t)), 0] + wob(t * 4., .07, 2); q = p(t); return dict(eye=e, at=q + [mix(.75, .55, t / S.T), mix(1.75, 1.85, t / S.T), 0], fov=73, focus=float(np.linalg.norm(q + [0, 1.6, 0] - e)), fstop=4.5, roll=2.2 * math.sin(1.7 * t))
    S.cam(cam); S.area((0, 0, 0), (0, 0, 1), 2.5, (1., .80, .60), 170); a = S.root.objects[-1]
    S.move(a, lambda t: TRS(p(t) + [1.8, 2.6, 5.5], yaw=0) @ TRS(pitch=-math.pi / 2 - .2), scale=False)
def b6(S):
    """up on the sail: he rides a board of the great wheel, the camera flies off him and up, the hill and the valley fall away under his boots"""
    S.sky('dawn', sun=az(30, 14), sunc=(1., .62, .32), suni=13, hazed=300, haze0=26, glowk=1.5, hazeh=20, hazez=3, haze=(.22, .38, .68), hazes=(1.4, .74, .34), mid=(.18, .40, .78), top=(.04, .15, .52), sky=1.1)
    a0 = math.radians(-20); L = rise(S, speed=lambda t: a0 - .54 * t, drop=['prop']); noshade(L, '010', 'forest'); sunlamp(S, az(98, 24))
    bo = [o for n, o in L.objs.items() if n[:3] == '016']; h = feet(S, bo, 85.03, 107.3, 60)
    q = lambda t: np.array([85.03, h, 107.45]) + L.ride('016', t); sway = lambda t: .07 * math.sin(2.3 * t) + .03 * math.sin(5.1 * t)
    P = Act(S, 'pip', [(-9, 'idle', 0, 1.3)], lambda t: TRS(q(t), yaw=-.45 + .3 * ss(1, 3, t), roll=sway(t), pitch=.05), pose=[('body/head', lambda t: TRS(pitch=curve([(0, .32), (.9, .25), (1.9, -.22), (3.4, -.34)], t), yaw=curve([(0, .15), (1.3, .0), (2.6, -.25), (3.4, -.3)], t))), ('body/armL', lambda t: TRS(roll=-.95 + .5 * sway(t))), ('body/armR', lambda t: TRS(roll=.95 + .5 * sway(t)))], faces=[(-9, 'surprised'), (1.05, 'blink'), (1.17, 'neutral'), (2.2, 'happy')], hide=('sword',)); ears(P, lambda t: (.45 + .12 * math.sin(12 * t), gust(t, .15)))
    drift(S, 'petals', 70, ((70, 26, 100), (100, 58, 124)), vel=(3., 1.2, .8), size=.09, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal'); birds(S, center=(88, 33, 116), r=11, n=9, speed=.8, size=.8)
    mist(S, [(60, 7, 130, 70, 12), (112, 8, 128, 60, 12), (90, 9, 62, 90, 14), (40, 9, 100, 60, 14)], k=.22)
    k = lambda t: ss(-.9, 3.9, t) * 1.0; off = lambda t: curve([(-.9, (-1.5, 1.6, 3.0)), (0, (-1.9, 2.4, 3.6)), (1.4, (-3.4, 6.0, 7.4)), (3.4, (-4.8, 11.6, 11.0)), (4.2, (-5.4, 13.4, 12.4))], t)
    S.cam(lambda t: dict(eye=q(t) + off(t) + wob(t * 1.5, .05), at=q(t) + mix((.3, 1.7, 0), (2.4, -1.2, -1.), ss(0, 3.3, t)), fov=mix(58, 70, ss(0, 3, t)), focus=float(np.linalg.norm(off(t) - [0, 1.6, 0])), fstop=3., roll=mix(-6, 5, ss(-.5, 3.8, t))))
def b7(S):
    """four fast pictures on the drum fills: eyes and scarf, the blade drawn, the leap across the sun, boots on the balcony"""
    H = [h - S.start for h in (34.78, 35.64, 36.42)]; H = [math.ceil(h * FPS - .01) / FPS for h in H]; e_ = .25 / FPS; part = lambda t: sum(t >= h - e_ for h in H); u = lambda t: t - [0, *H][part(t)]; pick = lambda *f: (lambda t: f[part(t)](u(t))); print('cuts', H)
    S.sky('dawn', sun=az(38, 20), sunc=(1., .62, .32), suni=13, hazed=420, haze0=40, glowk=1.5, hazeh=26, haze=(.22, .38, .68), hazes=(1.4, .74, .34), mid=(.30, .48, .78), top=(.05, .19, .56), hor=(1.2, .72, .42), sky=1.1)
    w0 = math.radians(-215 + 118); L = rise(S, speed=pick(lambda t: w0 - .5 * t, lambda t: w0 - .5 - .5 * t, lambda t: math.radians(35) - .5 * t, lambda t: math.radians(-60) - .5 * t), drop=['prop']); noshade(L, '010', 'forest'); far(S, .6); S.clouds(az=(-60, 100), n=16, y=(300, 700), r=(900, 1700), size=(60, 150), seed=9, col=(.80, .76, .80)); sunlamp(S, az(72, 27)); sundisc(S, 1.5, 1., d=az(91.5, 27.5), eye=(73.6, 33.4, 105.4))
    h = 34.679; board = lambda t: np.array([85.03, h, 107.45]) + L.ride('016', t); fl = 31.51
    def jump(t):     # off the side of the upper board, round under it, through the gap between two sails, down to the balcony
        q = .10 + .74 * np.clip(t / .80, -.1, 1.1); return np.array([83.7 - 2.2 * q * (1 - q) + 1.2 * q, 40.3 + 2. * q - 10.8 * q * q, 107.3 - 6.1 * max(q, 0) ** 2.2])
    LA = np.array([84.6, fl, 101.4]); CD = np.array([82.6, fl, 97.0]); LD = (CD - LA) / np.linalg.norm(CD - LA); drop_ = lambda t: LA + [0, max(0, 2.2 * (1 - (max(t, 0) / .14)) * 1.0) if t < .14 else 0, 0] - LD * (.9 * max(0, .14 - t) / .14)
    path = pick(lambda t: TRS(board(t), yaw=-.25), lambda t: TRS(board(H[0] + t), yaw=-.35), lambda t: TRS(jump(t), yaw=math.pi + .62, pitch=.30 - .45 * t, roll=-.12), lambda t: TRS(drop_(t), yaw=yaw_of(LD), pitch=.14 * ss(.10, .2, t) * ss(.62, .3, t), s=(1 + .10 * ss(.12, .18, t) * ss(.42, .2, t), 1 - .22 * ss(.12, .18, t) * ss(.46, .2, t), 1)))
    head = pick(lambda t: TRS(pitch=mix(.16, -.05, ss(.1, .6, t)), yaw=mix(.25, -.12, ss(.1, .6, t))), lambda t: TRS(pitch=-.02, yaw=.1), lambda t: TRS(pitch=-.05), lambda t: TRS(pitch=mix(.25, -.25, ss(.25, .55, t))))
    fly = lambda t: ss(-.05, .16, u(t)) * ss(.80, .60, u(t)) if part(t) == 2 else 0.
    draw = lambda t: curve([(0, 0), (.02, .02), (.24, 1.06), (.42, .98), (1.2, 1.)], u(t)) if part(t) == 1 else 0.
    P = Act(S, 'pip', [(-9, 'idle', 0, 1), (H[0] - e_, 'idle', .3, 1), (H[1] - e_, 'idle', 0, 1), (H[2] - e_, 'jump', .52, .35), (H[2] + .15, 'idle', 0, 1)], path, pose=[('body/head', head), ('body/armL', lambda t: TRS(pitch=-1.26 * draw(t), roll=-.10 * draw(t), yaw=-.30 * draw(t)) @ TRS(roll=-1.25 * fly(t), pitch=-.9 * fly(t))), ('body/armR', lambda t: TRS(roll=1.35 * fly(t), pitch=-.2 * fly(t))), ('legL', lambda t: TRS(pitch=-.75 * fly(t))), ('legR', lambda t: TRS(pitch=.55 * fly(t)))], blendt=.001, faces=[(-9, 'worried'), (.30, 'blink'), (.42, 'resolve'), (H[0], 'resolve'), (H[1], 'happy'), (H[2], 'resolve')])
    ears(P, pick(lambda t: (.35 + .14 * math.sin(13 * t), -.12 + .1 * math.sin(9 * t)), lambda t: (.45, 0), lambda t: (.5 - .9 * t, .1), lambda t: (mix(-.5, .15, ss(.1, .3, t)), 0)))
    sw = 'body/armL/elbowL/handL/sword'; tip = lambda t: (P.M(sw, t) @ np.array([0, .40, .05, 1.]))[:3]; go = S.glint(tip(H[0] + .4), .20, (1, .92, .72), 9, lambda t: ss(H[0] + .34, H[0] + .46, t) * ss(H[0] + .82, H[0] + .60, t)); [go.keyframe_insert('location', frame=fr) for fr in range(-1, S.sc.frame_end + 2) if setattr(go, 'location', bv(tip(fr / FPS))) is None]
    def burst(t, p0, ph): a = max(0, t - H[2] - .13); d = np.stack([np.sin(ph[:, 0]), .35 + .5 * np.abs(np.sin(ph[:, 1])), np.cos(ph[:, 0])], 1) * (1.5 + 2.2 * np.abs(np.sin(ph[:, 2:3]))); return LA + [0, .06, 0] + d * (1 - math.exp(-3.2 * a)) / 2.0 - [0, .5 * a * a, 0], np.full(len(p0), 1. if a > 0 and part(t) == 3 else 0.) * np.clip(1.3 - a, 0, 1)
    drift(S, 'dust', 130, ((0, 0, 0), (1, 1, 1)), size=.07, cols=((.95, .82, .60), (.90, .72, .48), (.98, .62, .66)), shape='petal', burst=burst)
    drift(S, 'petals', 90, ((74, 28, 96), (98, 50, 116)), vel=(3., .8, 1.), size=.08, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal')
    def ca(t): b = board(t); return dict(eye=b + [mix(-1.0, -.7, t), 1.75, 4.6 - .9 * t], at=b + [.12, mix(1.80, 1.88, t), 0], fov=28, focus=b + [0, 1.9, .5], fstop=1., roll=-3 + 2 * t)
    def cb(t): b = board(H[0] + t); return dict(eye=b + [-1.9 + .4 * t, .95, 2.9], at=b + [-.42, 1.66, .3], fov=49, focus=b + [-.2, 1.2, .8], fstop=2., roll=8 - 6 * t)
    def cc(t): m = jump(t); return dict(eye=(73.6, 33.4, 105.4), at=mix((83.4, 37.6, 104.6), m + [0, 1.2, 0], .80), fov=48, focus=float(np.linalg.norm(m - [73.6, 33.4, 105.4])), fstop=5.6, roll=4)
    def cd(t): s_ = .09 * math.exp(-9 * max(0, t - .13)) * math.sin(75 * (t - .13)) * (t > .13); return dict(eye=LA + LD * mix(4.5, 4.1, t) + [0, .38 + s_, 0], at=LA + [0, mix(.95, 1.45, ss(.2, .75, t)) + s_ * .5, 0], fov=58, focus=LA + LD * .3 + [0, .5, 0], fstop=2., roll=3)
    S.cam(pick(ca, cb, cc, cd)); S.area((82, 38, 118), (84, 38, 106), 4, (1., .80, .60), 420); S.later(lambda: hardcut(S, H))
def b8(S):
    """silence. on top of the mill he plants the spyglass on the brass pin; we glide past him, up and out, and see how big the world is"""
    S.sky('dawn', sun=az(50, 8), sunc=(1., .64, .34), suni=12, hazed=1000, haze0=90, glowk=1.7, hazeh=60, haze=(.24, .40, .72), hazes=(1.5, .82, .40), mid=(.19, .42, .80), top=(.03, .14, .52), hor=(1.2, .70, .40), sky=1.1)
    L = rise(S, speed=.4, drop=['prop'], forest=0); pk = far(S, .43, glint=42, r0=170, low=(.12, .20, .06)); openland(S, L, pk, .43); sunlamp(S, az(72, 21)); sundisc(S, 1.0, .8, eye=(90, 42, 84)); mist(S, [(60, 12, -240, 300, 26), (170, 14, -330, 380, 30), (-60, 16, -420, 420, 34), (90, 10, -120, 200, 18)], k=.22, flow=(3, 0, 0))
    S.clouds(az=(-60, 80), n=13, y=(60, 190), r=(1300, 2100), size=(70, 150), seed=12, col=(.82, .78, .82)); birds(S, center=(104, 46, -10), r=22, n=11, speed=.35, size=1.)
    for n, o in L.objs.items():
        if n[:3] == '013':     # the wall the camera starts in
            import bmesh; b = bmesh.new(); b.from_mesh(o.data); k = [f for f in b.faces if (lambda c: np.hypot(c.x - 90, -c.y - 96) < 6.9 and c.z > 32.3 and -c.y < 97.5)(f.calc_center_median())]; bmesh.ops.delete(b, geom=k, context='FACES'); b.to_mesh(o.data); b.free()
    fl = 31.51; Q = np.array([90.8, fl, 89.5]); yw = math.pi + .20; d = np.array([math.sin(yw), 0, math.cos(yw)]); pin = (TRS(Q, yaw=yw) @ np.array([.19, 0, .86, 1.]))[:3]; Actor(S, 'surveypin', 'idle', lambda t: TRS(pin, yaw=2.2, s=.68), gain=1.25)
    P = Act(S, 'pip', [(-9, 'idle', 0, 1), (.10, 'plant', .15, .85)], lambda t: TRS(Q, yaw=yw), pose=[('body/head', lambda t: TRS(pitch=curve([(.1, .10), (.9, .20), (1.6, -.14), (3.4, -.2)], t), yaw=curve([(.8, 0), (1.8, .12), (3.4, .2)], t))), ('body/armR', lambda t: TRS(pitch=-.42 * ss(.1, .4, t)))], hide=('sword',), faces=blinks(4)); ears(P, lambda t: (gust(t, .24), gust(t, .12, 2)))
    eye = lambda t: curve([(-.8, (86.6, 33.0, 93.6)), (.0, (86.7, 33.0, 92.9)), (1.25, (87.0, 33.4, 91.3)), (3.4, (91.5, 47.0, 79.0)), (4.4, (92.6, 50.5, 75.0))], t)
    def at(t): k = ss(.75, 2.8, t); a = mix(48, 8.5, k); p = mix(.4, 1.2, k); return eye(t) + np.array(az(a, p)) * 30
    S.cam(lambda t: dict(eye=eye(t), at=at(t), fov=mix(56, 66, ss(.6, 3, t)), focus=mix(np.linalg.norm(Q + [0, 1.9, 0] - eye(min(t, 1.3))), 60, ss(1.2, 1.9, t)), fstop=4.5))
SHOT = {'b8': (b8, 'dawn'), 'b7': (b7, 'dawn'), 'b6': (b6, 'dawn'), 'b5': (b5, 'dawn'), 'b4': (b4, 'dawn'), 'b3': (b3, 'dawn'), 'b2': (b2, 'dawn'), 'b1': (b1, 'dawn')}
if __name__ == '__main__': run(SHOT)
