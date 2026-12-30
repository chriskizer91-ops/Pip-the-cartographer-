"""Windmill Rise at sunrise: shots b1 to b8, from the first bass drop to the silence on top of the mill."""
from filmkit import *
from actors import Actor, blinks, folder, decomp, blend
from sets import *
from sets import cache, pc2
HUB = np.array([90., 38.12, 105.5]); MILL = np.array([90., 24., 96.])
BASE = -52.          # the lowland round the home valley lies this deep under it, when it is seen from the mill's top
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
    if glint: spark(S, S.peak + [0, 5, 0], 46 if glint is True else glint)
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
    e = np.array(eye); halo(S, p, 26 * size * f, (1., .86, .62), 34 * k); halo(S, e + (p - e) * 1.02, 95 * 1.02 * size * f, (1., .62, .26), 2.2 * k); halo(S, e + (p - e) * 1.04, 330 * 1.04 * size * f, (1., .50, .20), .55 * k); return p      # one behind the other: cards in one plane speckle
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
def spark(S, p, size=10., col=(1., .86, .55), k=3., f=None):
    """a glint drawn as soft light: a small bright core, thin arms that fade to nothing, a faint warm halo. Faces the camera; p may move; f(t) = how bright"""
    m = bpy.data.materials.new('spark'); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); mt = N.math; u = N.xyz(N('ShaderNodeUVMap', 0)); x, y = (mt('ABSOLUTE', mt('SUBTRACT', mt('MULTIPLY', u[i], 2.), 1.)) for i in (0, 1)); r = mt('SQRT', mt('ADD', mt('MULTIPLY', x, x), mt('MULTIPLY', y, y)))
    def arm(l, w, L_, W_): d = mt('MAXIMUM', mt('SUBTRACT', 1., mt('DIVIDE', l, L_)), 0.); q = mt('DIVIDE', w, mt('ADD', mt('MULTIPLY', d, W_), .004)); return mt('MULTIPLY', mt('POWER', d, 2.2), mt('EXPONENT', mt('MULTIPLY', mt('MULTIPLY', q, q), -1.)))
    g = lambda w: mt('EXPONENT', mt('MULTIPLY', mt('MULTIPLY', r, r), -1. / (w * w))); edge = mt('SUBTRACT', 1., N.step(.55, 1., r)); cv = N('ShaderNodeValue'); cv.name = 'k'; cv.outputs[0].default_value = k
    hot = mt('ADD', mt('ADD', arm(y, x, 1., .030), arm(x, y, .66, .030)), mt('MULTIPLY', g(.055), 2.2)); soft = mt('ADD', mt('MULTIPLY', g(.16), .30), mt('MULTIPLY', g(.42), .06)); sh = N('ShaderNodeAddShader', 0, i0=N('ShaderNodeEmission', 0, Color=mix(col, (1, 1, 1), .45), Strength=mt('MULTIPLY', mt('MULTIPLY', hot, edge), cv.outputs[0])), i1=N('ShaderNodeEmission', 0, Color=col, Strength=mt('MULTIPLY', mt('MULTIPLY', soft, edge), cv.outputs[0])))
    N('ShaderNodeOutputMaterial', i0=N('ShaderNodeAddShader', 0, i0=N('ShaderNodeBsdfTransparent', 0), i1=sh)); m.cycles.emission_sampling = 'NONE'
    o = S.mesh('spark', np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]) * size * 1.5, np.array([[0, 1, 2], [0, 2, 3]]), [m], uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1]]), blender=True); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    if callable(p): S.move(o, lambda t: TRS(p(t)), scale=False); o.rotation_mode = 'XYZ'; [o.animation_data.action and setattr(fc, 'mute', True) for fc in fcurves(o.animation_data) if fc.data_path != 'location']; o.rotation_euler = (0, 0, 0)
    else: o.location = bv(p)
    c = o.constraints.new('TRACK_TO'); c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'; S.later(lambda: setattr(c, 'target', S.camo))
    if f: S.each(cv.outputs[0], lambda t: k * f(t))
    return o
def swell(a, b, c): """a glint that swells from a to b and is gone at c"""; return lambda t: float(ss(a, b, t) * ss(c, b, t))
def clear(S, o, r=2., nv=5):
    """no leaf or petal of this drift ever comes closer to the lens than r metres: those that would shrink away in time. nv = points in one of them (5; a mote has 12)"""
    def go():
        p = o.modifiers['cache'].filepath; raw = open(p, 'rb').read(); N = len(o.data.vertices); V = np.frombuffer(raw[32:], '<f4').reshape(-1, N, 3).copy()
        for i in range(len(V)): Q = V[i].reshape(-1, nv, 3); c = Q.mean(1, keepdims=True); d = np.linalg.norm(c - bv(S.camf((i - 2) / 2 / FPS)['eye']), axis=2, keepdims=True); V[i] = (c + (Q - c) * ss(r, r * 1.6, d)).reshape(-1, 3)
        open(p, 'wb').write(raw[:32] + V.astype('<f4').tobytes())
    S.later(go); return o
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
def hardcut(S, H):
    """several set-ups in one shot: nothing slides from one to the next, and the blur looks forward so that it never mixes two of them"""
    S.sc.render.motion_blur_position = 'START'; S.sc.render.motion_blur_shutter = .4; F = {round(h * FPS) - 1 for h in H}
    for a in bpy.data.actions:
        for q in ([*a.fcurves] if hasattr(a, 'fcurves') else [f for la in a.layers for st in la.strips for cb in st.channelbags for f in cb.fcurves]):
            for k in q.keyframe_points:
                if round(k.co[0]) in F and abs(k.co[0] - round(k.co[0])) < .01: k.interpolation = 'CONSTANT'
    for o in bpy.data.objects:       # what bends (ears, cloth) stands still with the camera in the last picture before a cut: it would smear otherwise
        if 'cache' not in o.modifiers: continue
        n = len(o.data.vertices) * 12
        with open(o.modifiers['cache'].filepath, 'r+b') as g:
            for f in F: g.seek(32 + (2 * f + 2) * n); b = g.read(n); g.seek(32 + (2 * f + 3) * n); g.write(b)
RUN = .6183          # two strides of the run clip, from .267 on: its first pictures are the start of the run and may not come back
def running(T, k=1., t0=-1.): """a run without a seam"""; n = int((T - t0) * k / RUN) + 2; return [(t0 + i * RUN / k, 'run', .267, k) for i in range(n)]
def b1(S):
    """DROP. up past the orchard, over the crest: the sun bursts from behind the mill, the whole valley lies open"""
    V = az(22.6, 7.8); S.sky('dawn', sun=V, haze0=60, hazed=460, hazeh=22, hazez=4, suni=13, glowk=1.5, size=.8, haze=(.20, .36, .68), hazes=(1.9, .98, .42), hor=(1.25, .66, .32), mid=(.20, .42, .74), top=(.03, .13, .48), sky=1.)
    L = rise(S, speed=lambda t: -.42 * t + .62); far(S, .60); S.clouds(az=(-60, 60), n=16, y=(120, 330), r=(900, 1700), size=(50, 130), seed=9, col=(.80, .76, .80)); sunlamp(S, az(74, 20), 13); sundisc(S)
    birds(S, center=(84, 44, 128), r=20, n=11, speed=.5, size=1.)
    mist(S, [(60, 5, 150, 90, 14), (110, 8, 140, 80, 12), (30, 9, 110, 70, 16), (130, 14, 96, 60, 16), (60, 12, 80, 70, 16), (100, 22, 50, 160, 26)], k=.35)
    rays(S, HUB + [18, 0, -30], [(-9, 3, 1.3), (-4, -7, 1.), (5, 5.5, 1.3), (9, -3, 1.8), (-14, -4, 1.5)], k=.15)
    clear(S, drift(S, 'pollen', 70, ((36, 6, 160), (80, 40, 216)), vel=(1.5, .3, .6), size=.07, cols=((1., .65, .3),), shape='mote', glow=1.4), 4., 12)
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
    L = rise(S, sails=False, drop=['prop'], forest=.45, grass=.25); noshade(L, '006', '003', '010', 'forest'); far(S, .6); C = cottage(S, L, .12, 1.15)
    c = np.array([20.41, 0, 192.68]); n = np.array([-.5, 0, .866]); body = [o for (q, k), o in C.obj.items() if q == 'mesh']; w0 = 22, 2, 190
    d = lambda t: curve([(.30, -1.25), (.62, -.75), (1.75, 1.75), (2.15, 2.05)], t); P0 = lambda t: c + n * d(t)
    gx = np.linspace(-1.6, 3, 60); gy = np.array([max(L.y(*(c + n * q)[[0, 2]]), 2 + feet(S, body, (c + n * q)[0] - 22, (c + n * q)[2] - 190, 1.2) if q > -.35 else 2.62) for q in gx]); gy = np.convolve(np.pad(gy, 5, 'edge'), np.ones(11) / 11, 'valid'); print('floor', gy.round(2)[::6])
    def path(t):
        q = d(t); duck = ss(-.9, -.35, q) * ss(.75, .15, q); y = np.interp(q, gx, gy); turn = curve([(1.5, 0), (2.4, .10)], t); return TRS((*(P0(t)[[0]]), y, P0(t)[2]), yaw=yaw_of(n) + turn, pitch=.30 * duck, s=(1, 1 - .10 * duck, 1))
    look = lambda t: TRS(yaw=curve([(1.5, 0), (2.3, -.30), (3.3, -.36)], t), pitch=curve([(1.4, 0), (1.9, .12), (2.7, -.20), (3.3, -.17)], t)); breath = lambda t: TRS(s=(1 + .02 * ss(2.0, 2.8, t), 1 + .035 * ss(2.0, 2.8, t), 1 + .05 * ss(2.0, 2.8, t)), pitch=-.05 * ss(2.0, 2.8, t))
    P = Act(S, 'pip', [(-9, 'walk', 0, .95), (1.85, 'idle', 0, 1)], path, pose=[('body/head', look), ('body', breath)], faces=[(-9, 'neutral'), (1.95, 'blink'), (2.5, 'neutral')], hide=('sword',)); ears(P, lambda t: (.5 * ss(-.8, -.3, d(t)) * ss(.9, .3, d(t)) + gust(t, .12) * ss(1.6, 2.2, t), gust(t, .06, 2)))
    halo(S, (17.93, 5.45, 191.75), .55, (1., .66, .26), 1.3); S.lamp((21.3, 4.0, 191.2), (1, .58, .26), 480, .3)
    drift(S, 'petals', 40, ((12, 1.8, 190), (24, 6.5, 201)), vel=(1.3, -.3, .4), size=.07, cols=((.95, .55, .60), (.95, .80, .55)), shape='petal')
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
def sheet(S, f, w, path=None, curl=.06, n=14, name='sheet', flap=0., seed=0., rough=.75, leaf=.18, mirror=False):
    """a sheet of old paper that lifts a little in the wind. Local space: x right, y up, faces +z. path(t) -> matrix"""
    im = S.img(f); h = w * im.size[1] / im.size[0]; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); U = np.stack([u, v], -1).reshape(-1, 2); i = np.arange(n * n).reshape(n, n); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    def g(t):
        x, y = (U[:, 0] - .5), (U[:, 1] - .5); c = (2 * np.abs(x)) ** 3 * (2 * np.abs(y)) ** 2; z = curl * w * (c * 1.4 + .25 * np.sin(5 * x + 3 * y + seed)) + flap * w * np.sin(7 * t + 6 * x + 4 * y + seed) * (.2 + .8 * U[:, 0]) * (.4 + .6 * (1 - U[:, 1])); P = np.stack([x * w, y * h, z], 1); M = path(t) if path else np.eye(4); return P @ M[:3, :3].T + M[:3, 3]
    return deform(S, name, g, T, [S.paint(f, rough=rough, bump=.1, leaf=leaf, sat=1.)], uv=np.stack([1 - U[:, 0], U[:, 1]], 1) if mirror else U)
def turnto(sh, d0, d1, k=1., s=1.):
    """a limb turned about its joint sh so that what pointed along d0 points along d1 (k of the way), and stretched s"""
    a, b = Vector(d0).normalized(), Vector(d1).normalized(); q = Quaternion().slerp(a.rotation_difference(b), k); M = np.eye(4); M[:3, :3] = np.array(q.to_matrix()) * s; M[:3, 3] = np.array(sh) - M[:3, :3] @ np.array(sh); return M
def frame3(p, up, fwd, s=1.):
    """a matrix from a place, the direction of its +y and roughly of its +z"""
    y = np.array(up, 'f8'); y /= np.linalg.norm(y); z = np.array(fwd, 'f8'); z -= y * (z @ y); z /= np.linalg.norm(z); M = np.eye(4); M[:3, :3] = np.stack([np.cross(y, z), y, z], 1) * s; M[:3, 3] = p; return M
def b3(S):
    """Aunt Vellum gives him the brass spyglass: it lies on her wing, the wing carries it across, both his paws take it; behind them the Atlas glows in the low sun, blotted black but for one hill"""
    S.sky('dawn', sun=az(180.6, 10.4), sunc=(1., .62, .32), suni=13, hazed=420, haze0=30, glowk=1.0, hazeh=26, haze=(.24, .38, .66), hazes=(1.15, .60, .27), mid=(.26, .44, .76), top=(.05, .18, .55), sky=1.15)
    L = rise(S, speed=.3, drop=['prop'], sails=False); noshade(L, '010', 'forest'); far(S, .5, north=False); [setattr(o, 'hide_render', True) for n, o in L.objs.items() if n[:3] in ('011', '013', '012')]; sunlamp(S, az(204, 18)); sundisc(S, .8, .8, eye=(98.2, 25.5, 98.5))
    A = np.array([97.2, 24., 105.4]); w = np.array([-1., 0, .12]); w /= np.linalg.norm(w); out_ = np.array([-w[2], 0, w[0]]) * -1.; V0, P0 = A - w * 1.50, A + w * 1.07   # she stands left (east), he right; the camera looks south, out over the valley
    B0 = A + out_ * 1.45 + w * .24; by = yaw_of(-out_); y0 = L.y(B0[0], B0[2])
    bd = Actor(S, 'mapboard', 'idle', lambda t: TRS([B0[0], y0, B0[2]], yaw=by, s=(1.05, 1.42, 1.05))); [setattr(o, 'visible_shadow', False) for o in bd.obj.values()]
    sheet(S, blotted(), 1.42, lambda t: TRS(B0 - out_ * .34 + [0, 1.72, 0], yaw=by, pitch=-.06), curl=.03, flap=.008, leaf=.45)
    vy = yaw_of(w) - .80; give = lambda t: curve([(-.6, .42), (0, .50), (1.45, 1.), (1.80, 1.), (2.9, .12), (3.8, 0)], t); rest = lambda t: 1 - .55 * ss(1.85, 3.1, t); wv = TRS(yaw=-vy)[:3, :3] @ w       # w seen from her
    wing = lambda t: turnto((.42, 1.42, .04), (.50, -.75, .05), wv * [1, 1, 1] + [0, mix(-.55, -.06, give(t)), .0] + np.array([0, 0, mix(.5, 0, give(t))]), rest(t), 1.12); lean = lambda t: TRS(pitch=.10 * give(t), roll=-.09 * give(t))
    V = Act(S, 'vellum', [(-9, 'idle', .5, 1)], lambda t: TRS(V0, yaw=vy), pose=[('body/head', lambda t: TRS(yaw=-.18 + .06 * ss(1.9, 2.7, t), pitch=curve([(0, .05), (1.4, .13), (2.4, .02)], t), roll=curve([(1.5, 0), (2.7, .09)], t))), ('body/wingL', wing), ('body', lean)], hide=('scroll',)); sharpen(V, 'homestead/vellum')
    py = yaw_of(-w) + .60; take = lambda t: curve([(.55, 0), (1.42, 1.), (1.80, 1.), (2.5, .80), (3.4, .80)], t); hug = lambda t: ss(1.85, 2.6, t)
    lo = lambda t: TRS(pitch=curve([(.3, .02), (1.4, .20), (2.2, .16), (2.9, -.10)], t), yaw=-.10 - .16 * ss(2.2, 2.9, t))
    P = Act(S, 'pip', [(-9, 'idle', 0, 1)], lambda t: TRS(P0, yaw=py), pose=[('body/head', lo), ('body/armR/elbowR', lambda t: TRS(pitch=-.35 * take(t) - .75 * hug(t))), ('body/armL/elbowL', lambda t: TRS(pitch=-.35 * take(t) - .75 * hug(t))), ('body/armR', lambda t: TRS(pitch=-1.02 * take(t) + .35 * hug(t), yaw=-.30 * take(t), roll=0)), ('body/armL', lambda t: TRS(pitch=-1.12 * take(t) + .40 * hug(t), yaw=.20 * take(t))), ('body', lambda t: TRS(pitch=.13 * take(t) * (1 - .7 * hug(t))))], faces=[(-9, 'neutral'), (.45, 'surprised'), (1.95, 'blink'), (2.08, 'neutral'), (2.75, 'happy')], hide=('sword',)); ears(P, lambda t: (gust(t, .10), gust(t, .05, 2)))
    tipw = lambda t: (V.M('body/wingL', t) @ np.array([.93, .84, .06, 1.]))[:3]; paw = lambda q, t: (P.M(f'body/arm{q}/elbow{q}', t) @ np.array([.08 if q == 'R' else -.08, -.36, .04, 1.]))[:3]; mid = lambda t: (paw('L', t) + paw('R', t)) / 2; t1 = 1.80
    print('wing', tipw(0).round(2), tipw(1.6).round(2), 'paws', paw('L', 1.6).round(2), paw('R', 1.6).round(2), 'gap', np.linalg.norm(tipw(1.6) - mid(1.6)).round(2)); up = np.array([0, 1., 0]); k_ = 1.2
    def lie(t): g = give(t); return frame3(tipw(t) + up * .16 + w * .10, -w + up * mix(.75, .36, g), -out_, k_)       # fat end toward her, resting on the wing
    O1 = np.linalg.inv(TRS(mid(t1))) @ lie(t1)
    def spy(t):
        if t <= t1: return lie(t)
        h = ss(t1, 2.65, t); M = TRS(mid(t)) @ O1; Z = frame3(mid(t) - up * .04 * h - out_ * .10 * h - w * .06 * h, up * .50 - w * .87, -out_, k_); return blend(M, Z, h)
    Actor(S, 'spyglass', 'idle', spy, rough=.3, gain=1.3)
    spark(S, lambda t: spy(t)[:3, 3] - out_ * .32 + up * .06, .30, (1, .80, .48), 2.4, swell(1.45, 1.70, 2.25))
    S.area(A - out_ * 6 + [0, 3.2, 0], A + [0, 1.6, 0], 3.0, (1., .78, .58), 260)
    drift(S, 'motes', 60, (A - [5, -.2, 5], A + [5, 5, 4]), vel=(.5, .1, .1), size=.018, cols=((1, .75, .4),), shape='mote', glow=2.)
    g_ = lambda t: glide(0, 1, t, S.T); S.cam(lambda t: dict(eye=A - out_ * mix(7.3, 6.8, g_(t)) - w * mix(1.0, .55, g_(t)) + [0, 1.55, 0], at=A - w * mix(.06, .12, g_(t)) + [0, 1.97, 0], fov=45, focus=np.linalg.norm(A - (A - out_ * mix(7.3, 6.8, g_(t)))), fstop=2.))
def b4(S):
    """quiet. Pip reads the blotted sheet; the wind comes, his ears lift, he looks up, and he has decided"""
    S.sky('dawn', sun=az(182, 8.8), sunc=(1., .62, .32), suni=13, hazed=300, haze0=20, glowk=1.2, hazeh=26, haze=(.24, .38, .66), hazes=(1.25, .66, .30), mid=(.22, .42, .76), top=(.05, .18, .55), sky=1.1)
    L = rise(S, sails=False, drop=['prop']); noshade(L, '010', 'forest'); far(S, .5, north=False); S.clouds(az=(140, 240), n=8, y=(90, 230), r=(1200, 1800), size=(60, 130), seed=9, col=(.80, .76, .80)); sunlamp(S, az(212, 26)); sundisc(S, .9, .8, eye=(101, 25, 98))
    B0 = np.array([99.6, L.y(99.6, 104.4), 104.4]); yaw = math.pi - .22; print(B0, L.y(101, 97.8))
    up = lambda t: ss(1.45, 2.25, t); wind = lambda t: ss(1.05, 1.5, t) * (1 - .45 * ss(1.9, 2.9, t))
    head = lambda t: TRS(pitch=mix(.27 + .03 * math.sin(2 * t), -.13, up(t)), yaw=mix(-.10 + .20 * ss(.1, 1.1, t), .10, up(t)), roll=mix(.06, -.02, up(t)))
    P = Act(S, 'pip', [(-9, 'read', .8, .0), (-8.9, 'idle', 0, 1)], lambda t: TRS(B0, yaw=yaw), pose=[('body/head', head), ('body', lambda t: TRS(pitch=mix(.06, -.05, up(t)), s=(1, 1 + .015 * math.sin(1.9 * t), 1))), ('body/armL', lambda t: TRS(pitch=-.55)), ('body/armR', lambda t: TRS(pitch=-.55))], faces=[(-9, 'neutral'), (.30, 'worried'), (1.62, 'blink'), (1.75, 'worried'), (2.42, 'blink'), (2.54, 'resolve')], hide=('sword', 'handR'))
    ears(P, lambda t: (.12 + .62 * wind(t) * (1 + .22 * math.sin(11 * t)), -.30 * wind(t) * (1 + .3 * math.sin(8 * t + 1))))
    low = lambda t: ss(1.6, 2.7, t); sh = lambda t: TRS(B0, yaw=yaw) @ TRS((.02, mix(.86, .62, low(t)), mix(.88, .76, low(t))), yaw=math.pi, pitch=mix(.66, .92, low(t)), roll=.05 * math.sin(1.3 * t))
    sheet(S, blotted(), .95, sh, curl=.05, flap=.016, leaf=.55, n=20, mirror=True)
    n = np.array([math.sin(yaw), 0, math.cos(yaw)]); r = np.array([n[2], 0, -n[0]]); S.area(B0 + n * 4 + r * 1.5 + [0, 2.6, 0], B0 + [0, 1.6, 0], 2.2, (1., .80, .62), 110)
    drift(S, 'petals', 20, (B0 + [-4, .3, -1.6], B0 + [4, 3.4, 1.4]), vel=(-2.6, .25, .9), size=.05, cols=((.95, .60, .62), (.95, .82, .55)), shape='petal'); drift(S, 'pollen', 26, (B0 + [-3, .4, -1.3], B0 + [3, 3.2, 1.2]), vel=(-1.1, .1, .3), size=.014, cols=((1, .75, .4),), shape='mote', glow=2.)
    k = lambda t: glide(0, 1, t, S.T); eye = lambda t: B0 + n * mix(8.0, 5.5, k(t)) + r * mix(.2, -.7, k(t)) + [0, mix(1.25, 1.05, k(t)), 0]; F = lambda t: P.M('body/head', t)[:3, 3] + n * .52 + [0, .45, 0]
    S.cam(lambda t: dict(eye=eye(t), at=B0 + r * mix(-.75, -.62, k(t)) + [0, mix(1.79, 1.96, ss(.6, 2.6, t)), 0], fov=36, focus=mix(np.linalg.norm(sh(t)[:3, 3] - eye(t)), np.linalg.norm(F(t) - eye(t)), ss(1.25, 1.95, t)), fstop=.8))
def flowers(S, L, pts, seed=1, sc=(.8, 1.3), cols=((.95, .30, .42), (1., .66, .12), (.96, .90, .80), (.62, .35, .85)), h=.46):
    """faceted wild flowers standing in the grass at (x, z) points"""
    R = np.random.default_rng(seed); O = []
    for c in cols:
        P, T, C = [], [], []; a = lambda p, t, q: (T.extend([[i + len(P) for i in f] for f in t]), P.extend(p), C.extend([q] * len(p)))
        a([[-.010, 0, 0], [.010, 0, 0], [.02, h, .03]], [[0, 1, 2]], (.10, .26, .03)); a([[0, h * .3, 0], [.13, h * .55, .05], [.06, h * .38, -.03]], [[0, 1, 2]], (.13, .34, .04))
        for i in range(6): w = i * math.pi / 3; e = np.array([math.cos(w), 0, math.sin(w)]); s_ = np.array([-e[2], 0, e[0]]); q = np.array([.02, h, .03]); a([q, q + e * .055 + s_ * .035 + [0, .035, 0], q + e * .10 + [0, .025, 0], q + e * .055 - s_ * .035 + [0, .035, 0]], [[0, 1, 2], [0, 2, 3]], np.array(c) * (1 if i % 2 else .82))
        q = np.array([.02, h + .02, .03]); a([q + [.025, 0, 0], q + [-.012, 0, .022], q + [-.012, 0, -.022], q + [0, .025, 0]], [[0, 1, 3], [1, 2, 3], [2, 0, 3]], (.95, .62, .08)); O.append(S.mesh('flower', np.array(P), np.array(T), [S.vcol(rough=.6, leaf=.4)], col=np.array(C), link=False))
    K = [(x, y, z) for x, z in pts if (y := L.y(x, z)) is not None]; n = len(K); return S.plant('flowers', O, np.array(K), R.random(n) * 6.28, R.uniform(*sc, n), R.integers(0, len(O), n))
def puffs(S, steps, cam, col=(1., .66, .34), k=.5, size=.5, life=.75, n=5, vel=(0, 0, 0)):
    """soft dust under every step, lit from behind: steps = [(time, place)]"""
    R = np.random.default_rng(6); vel = np.array(vel, 'f8')
    for i, (t0, p) in enumerate(steps):
        a = R.random(n) * 6.283; d = np.stack([np.cos(a), R.uniform(.25, .9, n), np.sin(a)], 1) * R.uniform(.25, .6, (n, 1)); z = R.uniform(.6, 1.2, n) * size
        def g(t, p=np.array(p, 'f8'), d=d, z=z, t0=t0):
            u = max(0., t - t0); e = cam(t); f = np.array(e['at'], 'f8') - e['eye']; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); q = np.cross(r, f); q = p + d * (1 - math.exp(-4 * u)) * 1.1 + vel * u + [0, .06, 0]; s = z * (0 if t < t0 or t > t0 + life else .25 + 1.1 * (1 - math.exp(-3.5 * u))); return (q[:, None] + (np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])[None, :, :1] * r + np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])[None, :, 1:] * up_(q)) * s[:, None, None]).reshape(-1, 3)
        up_ = lambda q: np.array([0, 1., 0]); m = S.light_mat(col, 1., soft=True).copy(); s = [q for q in m.node_tree.nodes if q.type == 'EMISSION'][0].inputs['Strength']; ml = s.links[0].from_node; ml.inputs[1].default_value = 0.; S.each(ml.inputs[1], lambda t, t0=t0: k * float(np.clip(1 - (t - t0) / life, 0, 1)) ** 1.6 * (t >= t0 - .001))
        o = deform(S, f'puff{i}', g, (np.array([[0, 1, 2], [0, 2, 3]])[None] + np.arange(n)[:, None, None] * 4).reshape(-1, 3), [m], uv=np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (n, 1))); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
def b5(S):
    """drums back: he runs, down the ramp and through the tall grass, straight at us, and he gains on us until he fills the picture"""
    S.sky('dawn', sun=az(351, 17), sunc=(1., .62, .32), suni=13, hazed=190, haze0=26, glowk=2.4, hazeh=60, hazez=4, haze=(.22, .38, .68), hazes=(1.4, .74, .34), mid=(.34, .50, .74), top=(.05, .20, .56), hor=(1.2, .72, .42), sky=1.1)
    L = rise(S, speed=.6, drop=['prop'], forest=.6); noshade(L, '010', 'forest'); far(S, .6); S.clouds(az=(-60, 60), n=12, y=(420, 760), r=(900, 1700), size=(60, 150), seed=9, col=(.86, .70, .64)); sunlamp(S, az(48, 27)); sundisc(S, 1., .9, eye=(91, 6, 158)); birds(S, center=(96, 50, 118), r=14, n=7, speed=.7, size=.8)
    zs = np.arange(126, 190, .25); ys = np.array([L.y(90, z) for z in zs]); ys = np.convolve(np.pad(ys, 3, 'edge'), np.ones(7) / 7, 'valid'); ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs), np.diff(ys)))]); s0 = np.interp(138.5, zs, ln); V_ = 7.4; K = .9
    def on(q): z = np.interp(q, ln, zs); return np.array([90 + .45 * math.sin(.30 * (z - 140)) * ss(150, 160, z), np.interp(z, zs, ys), z])
    ph = lambda t: ((t + 1) * K % RUN) / (RUN / 4); air = lambda t: .055 * abs(math.sin(math.pi * (ph(t) - .5)))       # four steps in one round of the clip; between two steps he flies
    p = lambda t: on(s0 + V_ * t) + [0, air(t), 0]; g = lambda t: on(s0 + V_ * t + .7) - on(s0 + V_ * t - .7); sw = lambda t: math.sin(math.pi * (ph(t) + .1) / 1.)
    P = Act(S, 'pip', running(S.T, K), lambda t: TRS(p(t), yaw=yaw_of(g(t))), pose=[('body/head', lambda t: TRS(pitch=.10 - .04 * ss(.3, 2.6, t), yaw=.06 + .06 * math.sin(1.4 * t))), ('body/tail', lambda t: TRS(pitch=-.55 + .12 * math.sin(15 * t))), ('body/armL', lambda t: TRS(roll=-.42)), ('body/armR', lambda t: TRS(roll=.42)), ('body', lambda t: TRS(pitch=.12))], faces=[(-9, 'neutral'), (1.0, 'blink'), (1.1, 'resolve')], hide=('sword',), blendt=.10); S.sc.render.motion_blur_shutter = .26; S.sc.cycles.transparent_max_bounces = 40; ears(P, lambda t: (.24 + .12 * math.sin(17 * t), .08 * math.sin(13 * t)))
    def cam(t):
        q = on(s0 + V_ * t); gap = curve([(-.3, 10.4), (0, 9.6), (1.2, 6.4), (2.4, 3.9), (3.4, 2.35), (4., 1.7)], t); a = on(s0 + V_ * t + gap); k = ss(1.0, 3.2, t)
        e = a + [mix(1.25, 1.0, t / S.T), mix(.50, .78, k), 0] + wob(t * 4., .05, 2); return dict(eye=e, at=q + [mix(.55, .32, k), mix(1.75, 1.78, k), 0], fov=mix(66, 74, t / S.T), focus=float(np.linalg.norm(q + [0, 1.6, .5] - e)), fstop=4., roll=1.8 * math.sin(1.7 * t))
    for i, (x, z, r, n) in enumerate([(90, 163, 6, 26000), (90, 172, 6, 26000), (87, 154, 4, 16000), (93, 154, 4, 16000)]): L.lawn((x, 0, z), r, n, seed=i + 1)
    L.lawn((90, 0, 131), 7, 9000, seed=11); g0 = (.13, .30, .03); r = np.random.default_rng(8)
    for i, z in enumerate(np.arange(141, 171, .8)):       # tall grass on both sides of the lane, within a metre of the glass
        w = ss(155, 159, z); L.lawn((91.98 + .30 * w + .20 * math.sin(7.3 * i), 0, z), .42 + .5 * w, int(130 + 130 * w), h=.43 + .08 * math.sin(3 * i), seed=20 + i, only_green=False, col=g0); L.lawn((88.1 - .35 * w + .2 * math.sin(5.7 * i), 0, z + .4), .42 + .5 * w, int(130 + 130 * w), h=.46 + .10 * math.sin(4 * i), seed=80 + i, only_green=False, col=g0)
    z = r.uniform(147, 171, 150); sd = r.random(150) < .55; flowers(S, L, np.stack([np.where(sd, 91.85 + r.random(150) * .75 * (.4 + ss(155, 159, z)), 88.3 - r.random(150) * .9 * (.4 + ss(155, 159, z))), z], 1))
    st = [((i + .5) * RUN / 4 / K - 1) for i in range(40)]; puffs(S, [(t, on(s0 + V_ * t) + [(.18 if i % 2 else -.18), .02, .1]) for i, t in enumerate(st) if -.4 < t < S.T], cam, k=1.25, size=.7, n=4, life=.62, vel=(0, .25, -.8))
    for nm, x0, x1 in (('petals', 83, 90.2), ('petals2', 93.1, 99)): clear(S, drift(S, nm, 130, ((x0, 2.5, 140), (x1, 8, 182)), vel=(.8, .5, -2.2), size=.075, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal', swirl=1.4), 1.2)
    clear(S, drift(S, 'whip', 60, ((92.4, 3, 146), (94, 7, 184)), vel=(.3, .3, -1.), size=.05, cols=((.95, .82, .50), (.35, .50, .10)), shape='leaf'), .9)
    S.cam(cam); S.area((0, 0, 0), (0, 0, 1), 2.5, (1., .80, .60), 170); a = S.root.objects[-1]
    S.move(a, lambda t: TRS(p(t) + [1.8, 2.6, 5.5], yaw=0) @ TRS(pitch=-math.pi / 2 - .2), scale=False)
def b6(S):
    """up on the sail: he rides a board of the great wheel, it lifts him out over the gorge; the camera flies off sideways, level with him, and there is nothing behind him but the morning"""
    S.sky('dawn', sun=az(78, 12), sunc=(1., .62, .32), suni=13, hazed=900, haze0=120, glowk=1.5, hazeh=170, hazez=BASE, haze=(.22, .38, .68), hazes=(1.15, .66, .36), mid=(.18, .40, .78), top=(.04, .15, .52), sky=1.1)
    a0 = math.radians(-6); L = rise(S, speed=lambda t: a0 - .62 * t, drop=['prop'], forest=0); far(S, .42, glint=False, north=False, r0=1100, base=-34 / .42, low=(.12, .20, .06)); sink(S, L, keep=lambda x, z, u: (x > 60) & (np.hypot(x - 84, z - 107) > 18) & ((x < 150) | (u < .10)))
    lowland(S, L, 38, 172, river=lambda d: 101 + 12 * np.sin(d / 150. + .4) * (1 - .3 * d / 1750), ridges=((420, 60, 26), (680, 90, 48), (1000, 130, 78), (1350, 170, 100)), gold=None, seed=3, glow=.12); S.clouds(az=(50, 150), n=10, y=(120, 330), r=(900, 1700), size=(60, 140), seed=9, col=(.84, .76, .76)); sunlamp(S, az(66, 24)); sundisc(S, 1., .9, eye=(74, 42, 106))
    bo = [o for n, o in L.objs.items() if n[:3] == '016']; h = feet(S, bo, 85.03, 107.3, 60)
    q = lambda t: np.array([85.03, h, 107.45]) + L.ride('016', t); sway = lambda t: .07 * math.sin(2.3 * t) + .03 * math.sin(5.1 * t); yw = lambda t: mix(math.radians(-48), math.radians(-66), ss(.4, 2.6, t))
    P = Act(S, 'pip', [(-9, 'idle', 0, 1.3)], lambda t: TRS(q(t), yaw=yw(t), roll=sway(t), pitch=.05), pose=[('body/head', lambda t: TRS(pitch=curve([(0, .34), (.8, .28), (1.7, -.10), (3.4, -.20)], t), yaw=curve([(0, .12), (1.3, .05), (2.6, .28), (3.4, .34)], t))), ('body/armL', lambda t: TRS(roll=-.95 + .5 * sway(t))), ('body/armR', lambda t: TRS(roll=.95 + .5 * sway(t)))], faces=[(-9, 'surprised'), (1.05, 'blink'), (1.17, 'neutral'), (2.2, 'happy')], hide=('sword',)); ears(P, lambda t: (.45 + .12 * math.sin(12 * t), gust(t, .15)))
    clear(S, drift(S, 'petals', 70, ((70, 26, 98), (100, 58, 118)), vel=(3., 1.2, .8), size=.09, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal'), 1.4); birds(S, center=(104, 37, 110), r=11, n=9, speed=.8, size=.8)
    off = lambda t: (lambda a, d, y: np.array([math.sin(a) * d, y, -math.cos(a) * d]))(math.radians(curve([(-.6, 232), (0, 240), (1.5, 268), (3.4, 280), (4.2, 283)], t)), curve([(-.6, 2.7), (0, 3.3), (1.4, 7.2), (3.4, 11.8), (4.2, 13.)], t), curve([(-.6, 2.2), (0, 2.1), (1.4, 1.7), (3.4, 1.5), (4.2, 1.5)], t))
    S.cam(lambda t: dict(eye=q(t) + off(t) + wob(t * 1.5, .05), at=q(t) + mix((.1, 1.75, 0), (0, .55, -1.2), ss(.2, 3.2, t)), fov=mix(56, 66, ss(0, 3, t)), focus=float(np.linalg.norm(off(t) - [0, 1.6, 0])), fstop=3., roll=mix(-6, 4, ss(-.5, 3.8, t))))
    S.area((0, 0, 0), (0, 0, 1), 2.5, (1., .80, .60), 260); a = S.root.objects[-1]; S.move(a, lambda t: TRS(q(t) + [-3.6, 3.2, 3.2]) @ TRS(yaw=math.radians(-48)) @ TRS(pitch=.42) @ TRS(yaw=math.pi), scale=False)
def b7(S):
    """four fast pictures on the drum fills: eyes and scarf, the blade drawn, the leap across the sun, boots on the balcony"""
    H = [h - S.start for h in (34.78, 35.64, 36.42)]; H = [math.ceil(h * FPS - .01) / FPS for h in H]; e_ = .25 / FPS; part = lambda t: sum(t >= h - e_ for h in H); u = lambda t: t - [0, *H][part(t)]; pick = lambda *f: (lambda t: f[part(t)](u(t))); print('cuts', H)
    S.sky('dawn', sun=az(38, 20), sunc=(1., .62, .32), suni=13, hazed=420, haze0=40, glowk=1.5, hazeh=26, haze=(.22, .38, .68), hazes=(1.4, .74, .34), mid=(.30, .48, .78), top=(.05, .19, .56), hor=(1.2, .72, .42), sky=1.1)
    w0 = math.radians(-215 + 118); L = rise(S, speed=pick(lambda t: w0 - .5 * t, lambda t: w0 - .5 - .5 * t, lambda t: math.radians(76) - .15 * t, lambda t: math.radians(-60) - .5 * t), drop=['prop'], forest=.55); noshade(L, '010', 'forest'); far(S, .6); S.clouds(az=(-60, 58), n=13, y=(300, 700), r=(900, 1700), size=(60, 150), seed=9, col=(.80, .76, .80)); sunlamp(S, az(72, 27))
    h = 34.679; board = lambda t: np.array([85.03, h, 107.45]) + L.ride('016', t); fl = 31.51
    B3 = np.array([86.494, 43.092 + h - 34.619, 107.45]); perch = lambda t: B3 + L.ride('018', H[1] + t); T0 = .13; J0 = perch(T0)
    def jump(t):     # a push off the board, one big arc from right to left before the low sun, over the arm of the sail, down towards the balcony
        q = max(0., (t - T0) / .65); return perch(t) if t < T0 else J0 + [-2.6 * q, 6.4 * q - 8.0 * q * q, -6.6 * q]
    eC = np.array([71.4, 33.2, 105.7]); SD = (TRS(jump(.42), yaw=math.pi + .55, pitch=.50) @ np.array([0, 1.3, 0, 1.]))[:3] - eC; sundisc(S, 1.9, 1.2, d=SD / np.linalg.norm(SD), eye=eC)
    SU = pick(lambda t: az(28, 34), lambda t: az(28, 34), lambda t: SD, lambda t: az(150, 34)); [S.sun.keyframe_insert('rotation_quaternion', frame=fr) for fr in range(-1, S.sc.frame_end + 2) if sunlamp(S, SU(fr / FPS)) is None]; linear(S.sun)
    N = S.wn; am = N('ShaderNodeValue'); lp = N('ShaderNodeLightPath').outputs['Is Camera Ray']; N.l.new(N.math('MULTIPLY', S.k['sky'], N.math('MAXIMUM', lp, am.outputs[0])), S.bg.inputs['Strength']); S.each(am.outputs[0], lambda t: .04 if part(t) == 2 else 1.)       # in the leap he is a dark shape with a burning edge
    for n, o in L.objs.items():      # for the leap the tower stands further off, so that he has the whole sky
        if n[:3] == '013': S.move(o, lambda t: TRS((11., 0, -10.) if part(t) == 2 else (0, 0, 0)))
        if n[:3] == '014': S.move(o, lambda t: (TRS((0, -200., 0)) if part(t) == 2 else np.eye(4)) @ rot_z(L.ang(t)))
    LA = np.array([84.6, fl, 101.4]); CD = np.array([82.6, fl, 97.0]); LD = (CD - LA) / np.linalg.norm(CD - LA); drop_ = lambda t: LA + [0, max(0, 2.2 * (1 - (max(t, 0) / .14)) * 1.0) if t < .14 else 0, 0] - LD * (.9 * max(0, .14 - t) / .14)
    sit = lambda t: curve([(.10, 0), (.25, 1.), (.40, .72), (.80, 0)], t)
    path = pick(lambda t: TRS(board(t), yaw=-.25), lambda t: TRS(board(H[0] + t), yaw=-.35), lambda t: TRS(jump(t), yaw=math.pi + .55, pitch=curve([(0, .10), (.10, .34), (.24, .46), (.44, .52), (.62, .45), (.8, .25)], t), roll=-.08, s=(1, curve([(0, .97), (.09, .82), (.17, 1.09), (.32, 1.), (.8, 1.)], t), 1)), lambda t: TRS(drop_(t) - [0, .13 * sit(t), 0], yaw=yaw_of(LD), s=(1 + .06 * sit(t), 1 - .10 * sit(t), 1)))
    head = pick(lambda t: TRS(pitch=mix(-.10, -.03, ss(.2, .6, t)), yaw=mix(.22, -.10, ss(.1, .6, t))), lambda t: TRS(pitch=-.02, yaw=.1), lambda t: TRS(pitch=-.12 - .28 * ss(.10, .28, t), yaw=.45), lambda t: TRS(pitch=mix(.10, -.10, ss(.25, .6, t)) - .22 * sit(t)))
    fly = lambda t: float(ss(.10, .27, u(t)) * ss(.66, .48, u(t))) if part(t) == 2 else 0.; tuck = lambda t: float(ss(.46, .68, u(t))) if part(t) == 2 else 0.; duck = lambda t: float(ss(0, .09, u(t)) * ss(.17, .11, u(t))) if part(t) == 2 else float(sit(u(t))) if part(t) == 3 else 0.
    draw = lambda t: curve([(0, 0), (.02, .02), (.24, 1.06), (.42, .98), (1.2, 1.)], u(t)) if part(t) == 1 else 0.
    P = Act(S, 'pip', [(-9, 'idle', 0, 1), (H[0] - e_, 'idle', .3, 1), (H[1] - e_, 'idle', 0, 1), (H[2] - e_, 'idle', 0, 1)], path, pose=[('body/head', head), ('body/armL/elbowL/handL/sword', lambda t: TRS(pitch=1.05 * fly(t))), ('body/armL', lambda t: TRS(pitch=-1.26 * draw(t), roll=-.10 * draw(t), yaw=-.30 * draw(t)) @ TRS(roll=-.20 * fly(t) - .35 * tuck(t) - .55 * duck(t), pitch=-1.80 * fly(t) - .8 * tuck(t) + .3 * duck(t))), ('body/armR', lambda t: TRS(roll=.75 * fly(t) + .3 * tuck(t) + .5 * duck(t), pitch=2.0 * fly(t) - .9 * tuck(t) + .5 * duck(t))), ('body', lambda t: TRS((0, -.06 * duck(t), 0), pitch=.28 * duck(t))), ('body/tail', lambda t: TRS(pitch=-1.0 * fly(t) + .3 * tuck(t))),
        ('legL/kneeL', lambda t: TRS(pitch=.35 * fly(t) + 1.5 * tuck(t) + 1.35 * duck(t))), ('legR/kneeR', lambda t: TRS(pitch=.30 * fly(t) + 1.6 * tuck(t) + 1.35 * duck(t))), ('legL', lambda t: TRS(pitch=-1.7 * fly(t) - 1.35 * tuck(t) - .85 * duck(t), s=1 + .22 * fly(t))), ('legR', lambda t: TRS(pitch=.75 * fly(t) - 1.1 * tuck(t) - .85 * duck(t), s=1 + .22 * fly(t)))], blendt=.001, faces=[(-9, 'neutral'), (.36, 'blink'), (.44, 'resolve')])
    ears(P, pick(lambda t: (.35 + .14 * math.sin(13 * t), -.12 + .1 * math.sin(9 * t)), lambda t: (.45, 0), lambda t: (.55 + .1 * math.sin(16 * t), .12), lambda t: (mix(-.45, .12, ss(.12, .34, t)), 0)))
    sw = 'body/armL/elbowL/handL/sword'; tip = lambda t: (P.M(sw, t) @ np.array([0, .40, .05, 1.]))[:3]; spark(S, tip, .26, (1, .90, .70), 2.6, lambda t: swell(H[0] + .32, H[0] + .46, H[0] + .84)(t) + 1.25 * swell(H[2] + .13, H[2] + .24, H[2] + .62)(t))
    def burst(t, p0, ph): a = max(0, t - H[2] - .13); d = np.stack([np.sin(ph[:, 0]), .35 + .5 * np.abs(np.sin(ph[:, 1])), np.cos(ph[:, 0])], 1) * (1.5 + 2.2 * np.abs(np.sin(ph[:, 2:3]))); return LA + [0, .06, 0] + d * (1 - math.exp(-3.2 * a)) / 2.0 - [0, .5 * a * a, 0], np.full(len(p0), 1. if a > 0 and part(t) == 3 else 0.) * np.clip(1.3 - a, 0, 1)
    drift(S, 'dust', 150, ((0, 0, 0), (1, 1, 1)), size=.085, cols=((1., .55, .66), (1., .70, .76), (1., .84, .55)), shape='petal', burst=burst, leaf=.85); drift(S, 'gold', 120, ((0, 0, 0), (1, 1, 1)), size=.030, cols=((1., .66, .26),), shape='mote', glow=3., burst=burst, seed=5)
    pt = drift(S, 'petals', 90, ((74, 28, 96), (98, 50, 116)), vel=(3., .8, 1.), size=.08, cols=((.95, .55, .60), (.95, .82, .50), (.95, .92, .85)), shape='petal')
    def ca(t): b = board(t); return dict(eye=b + [mix(-1.0, -.7, t), 1.75, 4.6 - .9 * t], at=b + [.12, mix(1.80, 1.88, t), 0], fov=28, focus=b + [0, 1.9, .5], fstop=1., roll=-3 + 2 * t)
    def cb(t): b = board(H[0] + t); return dict(eye=b + [-1.9 + .4 * t, .95, 2.9], at=b + [-.42, 1.66, .3], fov=49, focus=b + [-.2, 1.2, .8], fstop=2., roll=8 - 6 * t)
    def cc(t): m = jump(t); return dict(eye=eC, at=mix((83.4, 38.6, 104.6), m + [0, 1.05, -.5], .35), fov=52, focus=float(np.linalg.norm(m - eC)), fstop=5.6, roll=3)
    def cd(t): s_ = .08 * math.exp(-9 * max(0, t - .13)) * math.sin(75 * (t - .13)) * (t > .13); return dict(eye=LA + LD * mix(5.7, 5.1, t) + [0, .50 + s_, 0], at=LA + [0, mix(1.36, 1.48, ss(.2, .75, t)) + s_ * .5, 0], fov=63, focus=LA + LD * .3 + [0, 1.4, 0], fstop=2., roll=2.5)
    lf = np.cross([0, 1., 0], -LD); S.area(LA + LD * 3.6 + lf * 2.1 + [0, 2.3, 0], LA + [0, 1.6, 0], 1.6, (1., .78, .54), 300); ak = S.root.objects[-1].data; [ak.keyframe_insert('energy', frame=fr) for fr in range(-1, S.sc.frame_end + 2) if setattr(ak, 'energy', 300. if part(fr / FPS) == 3 else 0.) is None]; linear(ak); clear(S, pt, 1.3)
    puffs(S, [(H[2] + .14, LA + LD * .2 + lf * q) for q in (-.45, 0, .45)], pick(ca, cb, cc, cd), k=.8, size=.7, n=3, life=.8); S.sc.cycles.transparent_max_bounces = 40
    S.cam(pick(ca, cb, cc, cd)); S.area((82, 38, 118), (84, 38, 106), 4, (1., .80, .60), 420); ar = S.root.objects[-1].data; [ar.keyframe_insert('energy', frame=fr) for fr in range(-1, S.sc.frame_end + 2) if setattr(ar, 'energy', (430, 430, 0, 60)[part(fr / FPS)]) is None]; linear(ar); S.later(lambda: hardcut(S, H))
def farwoods(S, L, name, p, yaw, sc, kind, ci, cols):
    """thousands of the level's real trees far away, as light copies (little memory): ci = which colour of cols"""
    from level import bakes
    D = L.D; BK = bakes(); O = []
    for c in cols:
        for q in L.j['forest']['trees']:
            P, T, U, n = [], [], [], 0
            for g in q: A, t = D.geo(g['geo']); M = np.array(g['matrix']).reshape(4, 4).T; P.append(A['position'] @ M[:3, :3].T + M[:3, 3]); T.append(t + n); U.append(A['uv']); n += len(P[-1]); mt = D.mats[g['mat']]
            m = S.paint(BK[mt['key']][0], leaf=.2, tint=c) if mt['key'] in BK else S.paint(D.texfile(mt['map']), flip=not L.j['textures'][mt['map']]['flipY'], leaf=.2, tint=c); O.append(S.mesh('tree', np.concatenate(P), np.concatenate(T), [m], uv=np.concatenate(U), link=False))
    return S.scatter(name, O, p, yaw=yaw, scale=sc, idx=ci * len(L.j['forest']['trees']) + kind)
def sink(S, L, base=BASE, keep=None):
    """for the views from the mill: the rim walls bow down and the hills outside fall away to a wide lowland, so that home stands high over the world"""
    D = L.D; W, H = D.W, D.D; r = np.random.default_rng(3); outd = lambda x, z: np.maximum.reduce([-x, x - W, -z, z - H, 0 * x])
    low = lambda x, y, z: y - (y - base) * ss(0, 105, outd(x, z)) - np.maximum(y - 4, 0) * .92 * np.maximum.reduce([ss(8, 3.5, x), ss(W - 8, W - 3.5, x), ss(12.5, 9.5, z), ss(H - 9.5, H - 6, z)])
    for n, o in [*L.objs.items(), *((o.name, o) for o in bpy.data.objects if o.name.startswith('grass'))]:
        if n[:3] in ('009', '014', '015', '016', '017', '018', '019', '020', '021', '022', '013') or len(o.data.vertices) < 3 or (len(o.modifiers) == 0 and len(o.data.polygons) < 2000): continue
        v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); y = low(v[:, 0], v[:, 2], -v[:, 1])
        if np.abs(y - v[:, 2]).max() > .01: v[:, 2] = y; o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
    f = L.j['forest']; a, b = D.arr(f['iA']).copy(), D.arr(f['iB']); a[:, 1] = low(a[:, 0], a[:, 1], a[:, 2]); q = outd(a[:, 0], a[:, 2]) < 62
    if keep is not None: q &= keep(a[:, 0], a[:, 2], r.random(len(a)))
    a, b = a[q], b[q]; woods(S, L, 'near wood', a[:, :3], b[:, 0], a[:, 3], np.round(b[:, 1]), np.array(f['tint'])[None] * (.8 + .42 * b[:, 2:3]))
def lowland(S, L, a0, a1, base=BASE, river=lambda d: 6 + 0 * d, ridges=(), d0=150, d1=1750, seed=0, woodk=1., gold=(-40, -9), eye=(90, 96), glow=.7):
    """the wide world under the home hill: meadows with the shadows of clouds sailing over them, lines of hills one behind the other, woods, and a river of light"""
    A_, D_ = np.meshgrid(np.linspace(a0, a1, int((a1 - a0) / .5)), np.geomspace(d0, d1, 190)); r = np.random.default_rng(seed + 11)
    def height(A, D):
        x, z = eye[0] + np.sin(np.radians(A)) * D, eye[1] - np.cos(np.radians(A)) * D; h = base + 9 * fbm(x / 160 + 30, z / 160 + 30, 4, seed) - 4; off = np.abs(A - river(D)) * np.pi / 180 * D; gap = 1 - np.exp(-(off / (46 + .07 * D)) ** 2)
        for i, (d, w, H) in enumerate(ridges): dd = d * (1 + .13 * (fbm(A / 17 + 5 * i + 40, 0 * A + 3, 3, seed + i) - .5) * 2); u = (D - dd) / w; h = h + H * np.exp(-u * u * np.where(u < 0, 1., .5)) * (.16 + .75 * fbm(A / 13 + 9 * i + 40, D / 900 + i, 3, seed + 20 + i, True) + .95 * fbm(x / (1.5 * w) + 40 + i, z / (1.5 * w) + 40, 5, seed + 40 + i, True)) * gap
        bank = ss(44 + .06 * D, 12 + .030 * D, off); return h * (1 - bank) + (base - 1.) * bank, x, z, off
    y, x, z, off = height(A_, D_); P = np.stack([x, y, z], -1).reshape(-1, 3); i = np.arange(x.size).reshape(x.shape); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    n1, n2 = fbm(x / 120 + 7, z / 120 + 7, 4, 5), fbm(x / 60 + 3, z / 60 + 3, 3, 6); c = mix(np.array([.085, .20, .035]), np.array([.20, .30, .05]), ss(.38, .62, n1)[..., None]); c = mix(c, np.array([.42, .33, .08]), (.75 * ss(.56, .64, n2))[..., None]); c = mix(c, np.array([.05, .13, .05]), ss(8, 34, y - base)[..., None]); c = c * (.93 + .14 * r.random(x.shape))[..., None]
    def land(N):
        ck = N('ShaderNodeValue'); ck.name = 'clock'; p = N('ShaderNodeNewGeometry').outputs['Position']; q = N.vmath('ADD', N.vmath('SCALE', p, Scale=1 / 260.), N.vec(N.math('MULTIPLY', ck.outputs[0], .11), 0., 0.)); s = N.step(.40, .56, N.noise(q, 1., 2., .45)); return N('ShaderNodeBsdfDiffuse', 0, Color=N.mix(s, N.mix(1., N.attr('color', 'Color'), (.26, .32, .46), 'MULTIPLY'), N.mix(1., N.attr('color', 'Color'), (1.35, 1.22, 1.), 'MULTIPLY')))
    m = S.mat(('lowland', seed), land); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t); S.mesh('lowland', P, T, [m], col=c.reshape(-1, 3))
    d = np.geomspace(d0 + 20, d1 * .86, 260); a = np.radians(river(d)); cx, cz = eye[0] + np.sin(a) * d, eye[1] - np.cos(a) * d; tx, tz = np.gradient(cx), np.gradient(cz); l = np.hypot(tx, tz); w = (7 + .022 * d) * (.8 + .5 * fbm(d / 90, 0 * d, 3, 2)); P = np.concatenate([np.stack([cx - tz / l * w, 0 * d + base + .6, cz + tx / l * w], 1), np.stack([cx + tz / l * w, 0 * d + base + .6, cz - tx / l * w], 1)]); i = np.arange(259); T = np.concatenate([np.stack([i, i + 260, i + 261], 1), np.stack([i, i + 261, i + 1], 1)])
    def water(N):      # sky in it, and the low sun broken into a thousand flakes
        ck = N('ShaderNodeValue'); ck.name = 'clock'; p = N('ShaderNodeNewGeometry').outputs['Position']; q = N.vmath('ADD', p, N.vec(0., N.math('MULTIPLY', ck.outputs[0], 6.), 0.)); w = N.noise(q, .021, 2., .5); g = N.noise(q, .19, 3., .65); a = N.step(.52, .66, N.math('ADD', N.math('MULTIPLY', w, .45), N.math('MULTIPLY', g, .58)))
        return N('ShaderNodeEmission', 0, Color=N.mix(a, mix((.30, .50, .60), (1., .60, .28), glow), (2.6, 1.7, .75)), Strength=1.)
    m = S.mat(('lightriver', seed), water, .5); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t); S.mesh('river', P, T, [m]); f = L.j['forest']
    def field(name, a, d, n, cols, sc, cut, soft=.5):
        A = r.uniform(*a, n); R = np.sqrt(r.uniform(d[0] ** 2, d[1] ** 2, n)); y, x, z, off = height(A, R); c = fbm(x / 110 + 5, z / 110 + 5, 4, 4) - soft * ss(.55, 1., np.abs(2 * (A - a[0]) / (a[1] - a[0]) - 1)) - .3 * ss(.7, 1., (R - d[0]) / (d[1] - d[0])) - .2 * ss(.1, 0, (R - d[0]) / (d[1] - d[0])); q = (c > cut) & (off > 24 + .05 * R); k = int(q.sum())
        if k: farwoods(S, L, name, np.stack([x, y - .5, z], 1)[q], r.random(k) * 6.28, r.uniform(.8, 1.35, k) * sc, r.integers(0, 3, k), r.integers(0, len(cols), k), cols)
    if gold: field('golden wood', gold, (330, 860), int(9000 * woodk), [(2.9, 1.5, .05), (2.5, 1.1, .03), (3.1, 1.75, .07), (2.1, .8, .03)], 2.0, .27)
    field('low wood', (a0, a1), (240, 620), int(9000 * woodk), [(1.2, 1.35, .5), (.9, 1.1, .4), (1.7, 1.5, .3)], 1.5, .52, .1); field('high wood', (a0, a1), (600, 1250), int(6000 * woodk), [(1.1, 1.2, .5), (.9, 1.05, .45)], 1.9, .52, .1)
def b8(S):
    """silence. on top of the mill he plants the spyglass on the brass pin, then lifts it to his eye; the camera rises back from him, and he stands small and dark before the whole wide world"""
    S.sky('dawn', sun=az(50, 9), sunc=(1., .64, .34), suni=12, hazed=900, haze0=130, glowk=1.6, hazeh=170, hazez=BASE, haze=(.26, .42, .72), hazes=(1.15, .66, .36), mid=(.19, .42, .80), top=(.03, .14, .52), hor=(1.2, .70, .40), sky=1.1)
    L = rise(S, speed=.4, drop=['prop'], forest=0, sails=False); k = .355; far(S, k, glint=False, r0=1150, base=-34 / k, low=(.12, .20, .06)); spark(S, S.peak + [0, 7, 0], 62, (1., .84, .55), 3., lambda t: .35 * float(ss(1.2, 1.9, t)) + .65 * swell(1.9, 2.75, 3.7)(t))
    sink(S, L, keep=lambda x, z, u: (z < 150) & ~((z < 20) & (np.abs(x - 96) < 95) & (u < .86))); river = lambda d: 9 + 13 * np.sin(d / 165. + 2.2) * (1 - .35 * d / 1750)
    R_ = ((430, 60, 26), (680, 90, 46), (1000, 130, 74), (1380, 170, 112)); lowland(S, L, -62, 78, river=river, ridges=R_)
    lowland(S, L, 77.5, 108, river=lambda d: -120 + 0 * d, ridges=R_, gold=None, woodk=.2)      # and on to the right, past the edge of the first pictures
    sunlamp(S, az(72, 21)); sundisc(S, 1.0, .8, eye=(90, 42, 84))
    S.clouds(az=(-60, 80), n=13, y=(60, 190), r=(1300, 2100), size=(70, 150), seed=12, col=(.82, .78, .82)); birds(S, center=(58, 40, -10), r=20, n=11, speed=.35, size=1.)      # to the left: the caption stands on the right
    import bmesh
    for n, o in L.objs.items():
        if n[:3] in ('014', '015', '016', '017', '018', '019', '020', '021', '022', '011'): o.hide_render = True
        if n[:3] == '013':     # the tower itself, which the camera rises through: only the balcony and its rail stay
            b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if (lambda c: c.z > 32.0 and (np.hypot(c.x - 90, -c.y - 96) < 6.9 or c.z > 34.2 or -c.y > 97.))(f.calc_center_median())], context='FACES'); b.to_mesh(o.data); b.free()
    fl = 31.51; Q = np.array([90.8, fl, 89.5]); yw = math.pi + .20; d = np.array([math.sin(yw), 0, math.cos(yw)]); pin = (TRS(Q, yaw=yw) @ np.array([.19, 0, .86, 1.]))[:3]; Actor(S, 'surveypin', 'idle', lambda t: TRS(pin, yaw=2.2, s=.68), gain=1.25)
    up = lambda t: ss(1.30, 2.15, t); pan = lambda t: curve([(1.3, 0), (2.4, 1.), (3.6, 1.12)], t); HR = 'body/armR/elbowR/handR'
    P = Act(S, 'pip', [(-9, 'idle', 0, 1), (-.17, 'plant', .05, .85), (1.30, 'idle', 0, 1)], lambda t: TRS(Q, yaw=yw), blendt=.5, pose=[('body/head', lambda t: TRS(pitch=curve([(.1, .10), (.9, .20), (1.9, -.06), (3.4, -.10)], t), yaw=-.42 * pan(t))), ('body/armR/elbowR', lambda t: TRS(pitch=-.55 * up(t))), ('body/armR', lambda t: TRS(pitch=-.42 * ss(.1, .4, t) * (1 - up(t)) - 1.75 * up(t), s=1 + .15 * up(t))), ('body/armL', lambda t: TRS(pitch=-1.2 * up(t), yaw=-.3 * up(t))), ('body', lambda t: TRS(yaw=-.34 * pan(t)))], hide=('sword', 'handR'), faces=blinks(4)); ears(P, lambda t: (gust(t, .24), gust(t, .12, 2)))
    def glass(t):      # in his hand on the pin, then up to his eye
        a = P.path(t) @ P.turn(HR, t) @ P.raw((0., 'plant', .05 + .17 * .85, .85), HR, 0, min(t, 1.35)); h = P.M('body/head', t); f = h[:3, 2] / np.linalg.norm(h[:3, 2]); e = (h @ np.array([.20, .42, .62, 1.]))[:3]; b_ = frame3(e + f * .42, f, h[:3, 1], 1.05); return blend(a, b_, float(up(t)))
    Actor(S, 'spyglass', 'idle', glass, rough=.35, gain=1.2)
    br = lambda e: math.degrees(math.atan2(Q[0] - e[0], -(Q[2] - e[2])))
    eye = lambda t: curve([(-.8, (86.6, 33.0, 93.6)), (.0, (86.7, 33.0, 92.9)), (1.1, (87.0, 33.3, 93.0)), (2.1, (89.6, 35.0, 98.0)), (3.4, (92.9, 36.6, 102.6)), (4.4, (93.6, 37.1, 104.2))], t)
    def at(t): e = eye(t); return e + np.array(az(br(e) + curve([(0, 4), (1.1, 6), (2.6, 17), (3.5, 19)], t), curve([(0, -.6), (1.1, -1.2), (2.4, -3.8), (3.5, -4.2)], t))) * 30
    S.cam(lambda t: dict(eye=eye(t), at=at(t), fov=mix(56, 69, ss(.6, 3, t)), focus=mix(np.linalg.norm(Q + [0, 1.9, 0] - eye(t)), 60, ss(1.6, 2.6, t)), fstop=5.6))
SHOT = {'b8': (b8, 'dawn'), 'b7': (b7, 'dawn'), 'b6': (b6, 'dawn'), 'b5': (b5, 'dawn'), 'b4': (b4, 'dawn'), 'b3': (b3, 'dawn'), 'b2': (b2, 'dawn'), 'b1': (b1, 'dawn')}
if __name__ == '__main__': run(SHOT)
