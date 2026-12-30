"""Lantern Deep (f1 the plunge, f2 the glowcaps, f3 the ink wakes) and the end of the climb (h4 a real hill, i1 the hero, i2 the title)."""
from filmkit import *; from actors import Actor, blinks; from sets import *
import sets
# ================================================================ the cave
DEEP = dict(sun=(.35, .75, .55), sunc=(.40, .62, 1.), suni=.8, size=14., haze=(.012, .060, .115), hazes=(.012, .060, .115), hazed=150, haze0=16, hazeh=60, mid=(.010, .034, .075), hor=(.018, .070, .130), top=(.004, .010, .030), sky=2.2)
TRACK = [(32, 22, 40.2), (16, 40, 39.5), (14, 100, 35), (16, 160, 30), (28, 222, 26), (70, 238, 22), (112, 238, 18), (148, 218, 17), (150, 176, 10), (140, 134, 4.5), (165, 118, 5), (190, 128, 10), (201, 136, 12.2)]   # x, z, y: the game's own cart track
def track_points():
    """the same curve the game samples (levels/lantern-deep): points and arc length"""
    C = np.array(TRACK, 'f8'); out = []
    for k in range(len(C) - 1):
        p0, p1, p2, p3 = C[max(k - 1, 0)], C[k], C[k + 1], C[min(k + 2, len(C) - 1)]; n = max(2, math.ceil(np.hypot(*(p2 - p1)[:2])))
        for t in np.arange(n) / n: out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    P = np.array(out + [C[-1]])[:, [0, 2, 1]]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return P, s
_TP, _TS = track_points()
def on_track(s, d=1.2): f = lambda q: np.array([np.interp(q, _TS, _TP[:, i]) for i in range(3)]); a, b = f(s - d), f(s + d); v = (b - a) / np.linalg.norm(b - a); return (f(s - .5) + 2 * f(s) + f(s + .5)) / 4, v
def lights_of(L):
    m = next(m for m in L.D.j['meshes'] if m['name'] == 'halos'); A, _ = L.D.geo(m['geo']); return A['position'], A['col'], A['sz'] / .62
def glow_mat(S, k=1., sat=1.12):
    """the cave's living light: the game's own colours, shining, with just enough shade left on the facets to keep them folded paper"""
    def b(N):
        c = N('ShaderNodeHueSaturation', 0, Color=N.attr('color', 'Color'), Saturation=sat, Value=1.); n = N('ShaderNodeNewGeometry').outputs['True Normal']; up = N.xyz(n)[2]; f = N.math('ADD', .50, N.math('MULTIPLY', up, .34)); f = N.math('MULTIPLY', f, N.math('ADD', .85, N.math('MULTIPLY', N.math('POWER', N.math('SUBTRACT', 1., N.math('ABSOLUTE', up)), 2.), .5)))
        return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.6, Specular_IOR_Level=.3, Emission_Color=c, Emission_Strength=N.math('MULTIPLY', N.math('MULTIPLY', f, k), N.math('ADD', .70, N.math('MULTIPLY', N.noise(N('ShaderNodeNewGeometry').outputs['Position'], .9, 3., .55), .62))))
    return S.mat(('glow', k, sat), b)
def cave(S, eyes, n=18, k=9., far=70, moon=1., drop=(), keep=None, haze=True, calm=None, glow=1.1, **kw):
    """the level with its own lamps: the n glowing things that matter most to a camera passing through `eyes`"""
    L = S.level('lantern-deep', drop=['pip', 'chest', 'foe', *drop], keep=keep, **kw); P, C, Z = lights_of(L); d = np.min([np.linalg.norm(P - np.array(e), axis=1) for e in eyes], 0); w = Z ** 1.6 / (6 + d) ** 1.3; w[d > far] = 0
    for i in np.argsort(-w)[:n]:
        if w[i] > 0: up = np.array([0, .5 if Z[i] < 4 else -.9, 0]); S.lamp(P[i] + up, mix(C[i], (1, 1, 1), .06), k * Z[i] ** 2 * 1.25, r=.35)
    G = glow_mat(S, glow)
    for i, m in enumerate(L.D.meshes()):
        if m['kind'] == 'unlit' and 'color' in m['attrs'] and i not in (37, 38): [o.data.materials.__setitem__(0, G) for q, o in L.objs.items() if q[:3] == f'{i:03d}']
    if calm is not None and L.watermat:
        for q in L.watermat.node_tree.nodes:
            if q.type == 'BUMP' and q.inputs['Strength'].default_value < .5: q.inputs['Strength'].default_value *= calm
    if moon:
        q = bpy.data.lights.new('moon', 'SPOT'); q.color = (.62, .80, 1.); q.energy = 1.0e6 * moon; q.spot_size = math.radians(9.5); q.spot_blend = .35; q.shadow_soft_size = 1.2; o = bpy.data.objects.new('moon', q); S.root.objects.link(o); o.location = bv((126, 92, 78)); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, -1)).to_track_quat('-Z', 'Y')
        beam(S, (126, 118, 78), (126, -34, 78), 4.4, 7.0, (.42, .66, 1.), 1.15 * moon, n=5)
        S.lamp((126, 9, 78), (.45, .70, 1.), 1500 * moon, r=2.5)              # the light the isle throws back
    return L
def notch(L, a=300, b=420, half=3.1):
    """the cutting the cart runs through where the track dips below the shelf (the game means it to be there; its land was not cut yet)"""
    Q = _TP[(_TS > a) & (_TS < b)]; O = [o for o in L.objs.values() if o.data and len(o.data.vertices) and o.name[4:8] in ('Mesh',) and any(k in o.name for k in ('',))]
    for o in O:
        if int(o.name[:3]) > 9: continue
        v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); near = np.where((v[:, 0] > Q[:, 0].min() - 9) & (v[:, 0] < Q[:, 0].max() + 9) & (-v[:, 1] > Q[:, 2].min() - 9) & (-v[:, 1] < Q[:, 2].max() + 9))[0]
        if not len(near): continue
        d = np.hypot(v[near, 0][:, None] - Q[None, :, 0], -v[near, 1][:, None] - Q[None, :, 2]); j = d.argmin(1); k = ss(half + 2.2, half, d.min(1)); top = Q[j, 1] - 2.3 + 5 * (1 - k); v[near, 2] = np.where(k > 0, np.minimum(v[near, 2], np.where(k >= 1, Q[j, 1] - 2.3, top)), v[near, 2]); o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
def roof(S, n=900, seed=4, k=7.):
    """what the game leaves open: the roof of the cave, hanging rock with a sky of glow-worms, and the hole the moon comes in by"""
    m = 74; q = np.linspace(-190, 440, m); X, Z = np.meshgrid(q, q); r = np.random.default_rng(seed); X = X + r.normal(0, 2.4, X.shape); Z = Z + r.normal(0, 2.4, Z.shape)
    d = np.hypot((X - 124) / 1., (Z - 126)); h = 122 - 80 * ss(120, 300, d) - 60 * fbm(X / 55 + 3, Z / 55 + 7, 4, seed, True) ** 1.7 - 16 * r.random(X.shape) ** 6; hole = np.hypot(X - 126, Z - 78); h = np.where(hole < 26, np.maximum(h, 116), h)
    P = np.stack([X, h, Z], -1).reshape(-1, 3); i = np.arange(m * m).reshape(m, m); a, b, c, e = i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]; T = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([b, e, c], -1).reshape(-1, 3)]); g = P[T].mean(1); T = T[np.hypot(g[:, 0] - 126, g[:, 2] - 78) > 8.5]
    col = np.tile([.030, .060, .13], (len(P), 1)) * (.6 + .9 * r.random((len(P), 1))); o = S.mesh('roof', P, T, [S.vcol(rough=.95, spec=.1)], col=col); o.visible_shadow = False
    V, F = ico(0); g = P[T].mean(1); w = np.exp(-np.hypot(g[:, 0] - 126, g[:, 2] - 100) / 90) * (fbm(g[:, 0] / 38, g[:, 2] / 38, 3, 9) > .47); j = r.choice(len(g), n, p=w / w.sum()); u = r.dirichlet((1, 1, 1), n); c = np.einsum('ij,ijk->ik', u, P[T[j]]) - [0, .5, 0]; z = r.uniform(.10, .42, n) ** 1.3 * 1.5
    p = (V[None] * z[:, None, None] + c[:, None]).reshape(-1, 3); f = (F[None] + np.arange(n)[:, None, None] * len(V)).reshape(-1, 3); q = bpy.data.materials.new('worms'); q.use_nodes = True; q.node_tree.nodes.clear(); N = Nodes(q.node_tree); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeEmission', 0, Color=(.22, .95, 1.), Strength=k)); q.cycles.emission_sampling = 'NONE'; o = S.mesh('worms', p, f, [q]); o.visible_shadow = o.visible_diffuse = False
def cart_of(S, L):
    """the game's mine cart and its nose lamp, taken from where they are parked; returns a function that puts them on a path"""
    p, v = on_track(0, 1.); a, b = _TP[0], _TP[1]; M0 = TRS(a, yaw=math.atan2(b[0] - a[0], b[2] - a[2])); I = np.linalg.inv(M0); O = [o for n, o in L.objs.items() if n[:3] in ('037', '038')]
    return lambda f: [S.move(o, lambda t: f(t) @ I, scale=False) for o in O]
def ride(p, v, bank=0., lift=0.):
    """a matrix that sits at p and looks along v, leaning into the bend"""
    return TRS(p, yaw=math.atan2(v[0], v[2]), pitch=-math.asin(np.clip(v[1], -1, 1)), roll=bank) @ TRS((0, lift, 0))
def sparks(S, name, n, born, life=.55, size=.05, g=9.8, cols=((9., 4.2, 1.1), (12., 7.5, 3.), (7., 2.6, .5)), seed=5, streak=.035):
    """n thin streaks of fire. born(u, r) -> (time, place, speed) for the u-th spark (0..1), r = its own 6 random numbers"""
    R = np.random.default_rng(seed).random((n, 6)); Q = [born(i / n, R[i]) for i in range(n)]; t0 = np.array([q[0] for q in Q]); p = np.array([q[1] for q in Q]); v = np.array([q[2] for q in Q]); L = life * (.5 + R[:, 5]); c = np.array(cols)[(R[:, 4] * len(cols)).astype(int)]
    def f(t):
        a = np.clip(t - t0, 0, None)[:, None]; on = (t >= t0) & (t < t0 + L); G = np.array([0, -g, 0]); x = p + v * a + .5 * G * a * a; w = v + G * a; w = w * streak; e = np.cross(w, [.3, 1, .2]); e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-6); s = (size * (1 - np.clip(a[:, 0] / L, 0, 1)) * on)[:, None]; k = on[:, None]
        return np.stack([x - w * k, x + e * s, x + w * k, x - e * s], 1).reshape(-1, 3)
    i = np.arange(n)[:, None, None] * 4; T = (np.array([[0, 1, 2], [0, 2, 3]])[None] + i).reshape(-1, 3)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); N('ShaderNodeOutputMaterial', i0=N('ShaderNodeEmission', 0, Color=N.attr('color', 'Color'), Strength=1.)); m.cycles.emission_sampling = 'NONE'
    o = deform(S, name, f, T, [m], col=np.repeat(c, 4, 0)); o.visible_shadow = o.visible_diffuse = False; return o
def flatten(L, x0, x1, z0, z1, y=1.9):
    """takes one square block of stone out of the picture: everything standing on that patch of ground sinks to y"""
    for o in L.objs.values():
        if not o.data or not len(o.data.vertices) or o.name[4:9] in ('water', 'hills'): continue
        v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); k = (v[:, 0] > x0) & (v[:, 0] < x1) & (-v[:, 1] > z0) & (-v[:, 1] < z1) & (v[:, 2] > y)
        if k.any(): v[k, 2] = y; o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
def tidy(L, a=355, b=420, near=4.0, to=5.2):
    """what grew on the ground that notch() cut away is put back on the edge of the cutting"""
    Q = _TP[(_TS > a) & (_TS < b)]
    for n, o in L.objs.items():
        if not o.data or not len(o.data.vertices) or not 10 < int(n[:3]) < 32: continue
        v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); x, z = v[:, 0], -v[:, 1]; w = np.where((x > Q[:, 0].min() - 8) & (x < Q[:, 0].max() + 8) & (z > 168.5) & (z < (Q[:, 2].max() if int(n[:3]) > 19 else 176.5)) & (v[:, 2] > 10.9))[0]
        if not len(w): continue
        cell = np.round(np.stack([x[w], z[w]], 1) / .4).astype(int); C = {}; [C.setdefault(tuple(c), []).append(i) for c, i in zip(cell, w)]
        while C:      # one plant after another
            k = [next(iter(C))]; g = []
            while k:
                c = k.pop()
                if c in C: g += C.pop(c); k += [(c[0] + i, c[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            c = np.array([x[g].mean(), z[g].mean()]); d = np.hypot(*(Q[:, [0, 2]] - c).T); j = d.argmin()
            if d[j] < near: q = Q[j, [0, 2]]; u = np.array([1. if c[0] > q[0] else -1., 0.]); s_ = u * (to - (c - q) @ u); v[g, 0] += s_[0]
        o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
def hook(S, C, z=2.25, x=-.62):
    """an iron crook on the nose of the cart, for the lantern"""
    q = np.array([[x, .35, z], [x, 1.5, z], [x, 2.55, z + .02], [x, 2.95, z + .16], [x, 3.06, z + .42], [x, 2.92, z + .62]]); w = .042; P, T = [], []
    for i, c in enumerate(q): d = q[min(i + 1, 5)] - q[max(i - 1, 0)]; d /= np.linalg.norm(d); e = np.array([1., 0, 0]); u = np.cross(d, e); P += [c + e * w + u * w, c - e * w + u * w, c - e * w - u * w, c + e * w - u * w]
    for i in range(5): T += [t for j in range(4) for t in ([4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + j], [4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j])]
    o = S.mesh('hook', np.array(P), np.array(T), [S.plain((.05, .045, .04), rough=.5, metal=.6)]); S.move(o, C, scale=False); return q[-1]
def f1(S):
    """84.50 the plunge: close behind him between two walls of rock, one lantern; then the ground ends, he drops away and the whole cave opens under him. The camera dives after him and round to his face"""
    T = S.T; s0 = _TS[np.argmin(np.hypot(_TP[:, 0] - 148.5, _TP[:, 2] - 205) + (_TP[:, 1] > 17) * 99)] + 23.
    vel = lambda t: 15.5 + 3.4 * t; s = lambda t: s0 + 15.5 * t + 1.7 * t * t; bend = lambda t: (lambda a, b: math.atan2(a[0] * b[2] - a[2] * b[0], a[0] * b[0] + a[2] * b[2]))(on_track(s(t) - 4)[1], on_track(s(t) + 4)[1])
    def C(t): p, v = on_track(s(t)); j = .035 * math.sin(41 * t) + .02 * math.sin(67 * t + 1); return ride(p + [0, j * .6, 0], v, bank=np.clip(bend(t) * .55, -.22, .22) + .012 * math.sin(33 * t))
    L = cave(S, [(150, 14, 180), (150, 6, 130)], n=15, moon=1.8); notch(L); tidy(L); flatten(L, 153, 164, 139, 149); roof(S); cart_of(S, L)(C)
    for n, o in L.objs.items():      # the cart's wood stays in the shade, so that the fox is what glows
        if n[:3] == '037':
            m = o.data.materials[0].copy(); o.data.materials[0] = m
            for q in m.node_tree.nodes:
                if q.type == 'HUE_SAT': q.inputs['Value'].default_value *= .42; q.inputs['Saturation'].default_value *= .72
    turn = lambda t: curve([(0, -.40), (.5, -.05), (1.1, .0), (1.8, -.55), (2.5, -.85), (T, -.90)], t)
    P = Windy(S, 'pip', [(-9, 'glide', 0, 1.)], lambda t: C(t) @ TRS((0, .30, -.25), yaw=0.), faces=[(-9, 'determined'), (.95, 'surprised'), (2.35, 'neutral')], hide=('sword',), wind=lambda t: -on_track(s(t))[1] + [0, .22, 0], long=1.7, gust=lambda t: 1.1, root=(.02, .74, -.24), extra=lambda n, t: TRS(yaw=turn(t), pitch=-.06) if n == 'body/head' else None)
    tip = hook(S, C); lantern(S, lambda t: C(t) @ TRS(tip), 800, sway=.22, size=1.25); S.lamp(lambda t: (C(t) @ [.9, 2.2, 2.6, 1])[:3], (1, .66, .32), 420, r=.3)      # the lantern on the nose rims his ears and scarf
    S.lamp(lambda t: (C(t) @ [-2.6, 4.6, -2.8, 1])[:3], (.55, .80, 1.), 800, r=.9); S.lamp(lambda t: (C(t) @ [-2.9, 2.9, 2.9, 1])[:3], (1, .76, .50), 480, r=.6, f=lambda t: ss(.9, 1.7, t))      # the cave's own blue on his back, and a warm light for his face once we come round
    S.lamp((147, 20, 160), (.40, .85, 1.), 5200, r=4.); S.lamp((160, 16, 156), (.30, .80, .95), 2600, r=4.)      # the shore he drops to, no black hole under him
    hot = lambda t: .35 + 1.0 * math.exp(-((t - .85) / .16) ** 2) + 1.2 * math.exp(-((t - 2.11) / .2) ** 2) + 1.5 * ss(2.55, 2.8, t)      # beat 2, the low note at 86.61, and the bend
    U = np.linspace(-.3, T, 800); H = np.cumsum([hot(x) for x in U]); H = H / H[-1]
    def born(u, r):
        t = float(np.interp(u, H, U)); M = C(t); v = on_track(s(t))[1] * vel(t); x = 1.12 if r[0] < .62 else -1.12; q = M @ [x, -.84, -1.05 if r[1] < .7 else 1.05, 1]; side = M[:3, 0] * np.sign(x); return t, q[:3], v * (.34 + .4 * r[2]) + side * (.6 + 4.6 * r[3] ** 2) + np.array([0, 1.2 + 5.5 * r[4] * r[2], 0])
    sparks(S, 'sparks', 900, born, life=.62, size=.04); S.lamp(lambda t: (C(t) @ [1.7, -.7, -1.5, 1])[:3], (1, .45, .13), 420, r=.25, f=lambda t: hot(t) * (.75 + .35 * math.sin(61 * t) * math.sin(37 * t)))
    drift(S, 'motes', 200, ((108, 1, 80), (150, 16, 142)), vel=(.2, .5, .1), size=.085, cols=((.25, .9, .9), (.45, .8, 1.)), shape='mote', glow=3., swirl=1.2)
    ca = lambda t: on_track(s(t))[0]
    eye = lambda t: curve([(-.4, (151.6, 14.6, 197.5)), (0, (151.4, 14.7, 191.6)), (.85, (150.6, 15.4, 177.6)), (1.45, (151.8, 14.2, 166.2)), (2.1, (154.6, 9.4, 151.5)), (2.75, (158.4, 6.3, 138.4)), (T, (161.2, 5.0, 129.4)), (T + .4, (162.0, 4.7, 126.5))], t)
    look = lambda t: curve([(0, (137, 15, 100)), (.85, (134, 11, 96)), (1.45, (133, 7, 90)), (2.1, (131, 7, 84)), (T, (131, 8.5, 74))], t)
    at = lambda t: eye(t) + mix(*[q / np.linalg.norm(q) for q in (look(t) - eye(t), ca(t) + [0, 2.4, 0] - eye(t))], curve([(0, .66), (.5, .72), (1., .74), (1.45, .60), (2.1, .54), (2.7, .57), (T, .66)], t)) * 20
    S.cam(lambda t: dict(eye=eye(t) + wob(t * 3, .08), at=at(t), fov=curve([(0, 58), (.85, 68), (1.5, 72), (2.4, 60), (T, 55)], t), focus=ca(t) + [0, 2, 0], fstop=5.6, roll=curve([(0, 1.), (.85, -1.5), (1.7, -6), (2.4, -4), (T, 3)], t)))
CAPS = [(74, 115), (84.5, 107.5), (94, 98.5), (103, 91), (110.5, 85)]
def cap_tops(L):
    """height of each giant glowcap's crown"""
    P = np.concatenate([m['P'] for m in L.D.meshes() if m['kind'] == 'unlit' and 'color' in m['attrs']]); return [float(P[np.hypot(P[:, 0] - x, P[:, 2] - z) < 1.2, 1].max()) for x, z in CAPS]
def lantern(S, M, power=200, col=(1., .66, .30), f=None, off=(0, -.45, .35), size=1.15, sway=.10):
    """the Glowcap Lantern hung by its ring at M(t), swinging a little, with its light"""
    g = lambda t: (lambda m: TRS(m[:3, 3], yaw=math.atan2(m[0, 2], m[2, 2]), pitch=sway * math.sin(5.1 * t), roll=sway * math.sin(4.3 * t + 1), s=size))(M(t))
    A = Actor(S, 'glowcapLantern', 'idle', g, emitk=5., name=f'lantern{len(S.mats)}')
    def heart(N):
        w = N('ShaderNodeValue'); w.name = 'k'; w.outputs[0].default_value = 1.; r = N.math('POWER', N.math('SUBTRACT', 1., N('ShaderNodeLayerWeight', 'Facing', Blend=.35)), 1.5); return N('ShaderNodeAddShader', 0, i0=N('ShaderNodeBsdfTransparent', 0, Color=(1., .90, .74)), i1=N('ShaderNodeEmission', 0, Color=(1., .55, .20), Strength=N.math('MULTIPLY', N.math('ADD', .5, N.math('MULTIPLY', r, 3.2)), w.outputs[0])))
    hm = S.mat(('heart', id(A)), heart); [(o.data.materials.__setitem__(0, hm), setattr(o, 'visible_shadow', False)) for (n, k), o in A.obj.items() if k in (1, 3)]
    for (n, k), o in A.obj.items():
        if f and k == 2: [S.each(q.inputs['Emission Strength'], lambda t: 5. * f(t)) for q in o.data.materials[0].node_tree.nodes if q.type == 'BSDF_PRINCIPLED']
    if f: S.each(hm.node_tree.nodes['k'].outputs[0], f)
    l = S.lamp(lambda t: (g(t) @ [*off, 1])[:3], col, power, r=.12, f=f); return A, g, l
def trunk(S, x, z, r=.75, y0=-3., y1=18., seed=1):
    """the dark stem of a giant glowcap close to the lens; its cap is far above the picture"""
    w = np.linspace(0, 2 * np.pi, 11)[:-1]; g = np.random.default_rng(seed); P = np.concatenate([np.stack([x + np.cos(w) * r * (1.25 - .3 * u) + .25 * u, np.full(10, y0 + (y1 - y0) * u), z + np.sin(w) * r * (1.25 - .3 * u)], 1) for u in np.linspace(0, 1, 6)]); i = np.arange(60).reshape(6, 10); j = np.roll(i, -1, 1)
    T = np.concatenate([np.stack([i[:-1], i[1:], j[:-1]], -1).reshape(-1, 3), np.stack([j[:-1], i[1:], j[1:]], -1).reshape(-1, 3)]); return S.mesh('trunk', P, T, [S.vcol(rough=.9)], col=np.array([.016, .055, .058]) * g.uniform(.6, 1.3, (60, 1)))
def f2(S):
    """87.88 with him from glowcap to glowcap: he flies at us and past, face lit by his lantern, and the camera turns after him until the moonbeam and the round door stand behind the second landing. Landings at 88.73 and 90.42"""
    T = S.T; L = cave(S, [(92, 2, 113), (98, 6, 104), (104, 4, 94)], n=15, moon=1.8, calm=.35); roof(S, k=9.); Y = cap_tops(L); Q = [np.array([x, y - .02, z]) for (x, z), y in zip(CAPS, Y)]; D = [(Q[i + 1] - Q[i]) * [1, 0, 1] / np.linalg.norm(((Q[i + 1] - Q[i]) * [1, 0, 1])) for i in range(4)]
    H1, H2 = .845, 2.535; A, B, C_ = Q[1], Q[2], Q[3]; L1, L2 = H1 - .66, H2 - .68      # he leaves the caps at L1 and L2
    p1, p2, p3, p4, p5, p6 = A + 3.0 * D[1], B - 2.9 * D[1], B + 3.2 * D[2], C_ - 2.9 * D[2], C_ + .2 * D[2], A - 1.2 * D[1]
    y1, y2 = [math.atan2(d[0], d[2]) for d in (D[1], D[2])]
    def path(t):
        if t < L1: return mix(p6, p1, np.clip(1 + (t - L1) / .55, -1, 1)), y1
        if t < H1: u = (t - L1) / (H1 - L1); return mix(p1, p2, u) + [0, 1.9 * 4 * u * (1 - u), 0], y1
        if t < L2: u = (t - H1) / (L2 - H1); return mix(p2, p3, .55 * u + .45 * u * u), mix(y1, y2, ss(.1, .8, u))
        if t < H2: u = (t - L2) / (H2 - L2); return mix(p3, p4, u) + [0, 1.9 * 4 * u * (1 - u), 0], y2
        u = np.clip((t - H2) / .62, 0, 1); return mix(p4, p5, 1 - (1 - u) ** 2.2), y2
    def push(t, a, b):      # how he is stretched (+) or pressed together (-) round a leap from a to b
        return -.13 * ss(a - .17, a - .05, t) * ss(a + .05, a - .03, t) + .13 * ss(a - .02, a + .09, t) * ss(a + .42, a + .14, t) + .06 * ss(b - .16, b - .05, t) * ss(b + .02, b - .02, t) - .27 * ss(b - .01, b + .07, t) * ss(b + .34, b + .11, t) + .05 * ss(b + .24, b + .34, t) * ss(b + .50, b + .36, t)
    lean = lambda t, a, b: .16 * ss(a - .15, a, t) * ss(b - .12, a + .1, t) - .16 * ss(a + .25, b - .05, t) * ss(b + .10, b - .02, t) + .30 * ss(b, b + .08, t) * ss(b + .36, b + .12, t)
    def body(t):
        q, w = path(t); k = 1 + push(t, L1, H1) + push(t, L2, H2); return TRS(q, yaw=w, pitch=lean(t, L1, H1) + lean(t, L2, H2), s=(k ** -.5, k, k ** -.5))
    leap = lambda a, b: (a - .03, 'jump', .06, .69 / (b - a))
    head = lambda t: TRS(yaw=-.80 * ss(.05, .35, t) * ss(.95, .68, t), pitch=.05 - .24 * ss(2.85, 3.25, t))      # a glance our way on the first leap; at the end he looks up at the door
    P = Windy(S, 'pip', [(-9, 'run', 0, 1), leap(L1, H1), (H1, 'run', .1, 1.), leap(L2, H2), (H2, 'run', .1, .8), (H2 + .34, 'idle', 0, 1.)], body, hide=('sword',), faces=[(-9, 'determined'), (.22, 'neutral'), (1.0, 'determined'), (2.9, 'surprised')], wind=lambda t: -np.array([math.sin(path(t)[1]), 0, math.cos(path(t)[1])]) + [0, .10 - .5 * ss(H2, H2 + .5, t), 0], long=1.5, root=(.02, .74, -.24), extra=lambda n, t: head(t) if n == 'body/head' else None)
    for i, h, d in ((1, H1, D[1]), (2, H2, D[2])):   # a landing wakes the cap: a breath of light and spores
        c = Q[i + 1]; S.lamp(c + [0, 1.0, 0] - 2.2 * d, (.25, 1., .85), 800, r=.8, f=lambda t, h=h: 0 if t < h else math.exp(-(t - h) / .55)); R = np.random.default_rng(i)
        def puff(t, p0, ph, c=c, h=h, d=d): a = max(t - h, 0); q = ph / 6.283; an = ph[:, 0]; r = (.4 + 1.9 * q[:, 1]) + (1 - math.exp(-a * 1.9)) * (1. + 2.6 * q[:, 2]); y = (1 - math.exp(-a * 1.5)) * (.3 + 2.6 * q[:, 3] ** 2); f = c - 2.6 * d; return np.stack([f[0] + np.cos(an) * r, f[1] + y, f[2] + np.sin(an) * r], 1), (0. if t < h else 1.) * np.ones(len(ph)) * math.exp(-a / 1.3)
        drift(S, f'spores{i}', 260, ((0, 0, 0), (1, 1, 1)), size=.075, cols=((.2, 1., .8), (.5, 1., .9)), shape='mote', glow=6., burst=puff, seed=i)
    drift(S, 'motes', 200, ((60, .3, 60), (134, 16, 100)), vel=(.25, .22, .1), size=.07, cols=((.25, .9, .9), (.55, .8, 1.)), shape='mote', glow=3., swirl=1.2)
    pp = lambda t: path(t)[0]; lantern(S, lambda t: P.M('body', t) @ TRS((-.50, .30, .12), yaw=.6), 75); S.lamp(lambda t: pp(t) + [2.6, 2.6, 1.4], (1., .78, .50), 260, r=.4, f=lambda t: 1 - .6 * ss(1.2, 2.2, t)); S.lamp(lambda t: pp(t) + [2.6, 3.2, -2.2], (.50, .76, 1.), 900, r=.8); S.lamp(lambda t: pp(t) + [-3.0, 2.6, 2.4], (1., .74, .46), 330, r=.7, f=lambda t: ss(1.4, 2.2, t))      # his lantern at the hip lights the face, the moon his ears
    eye = lambda t: curve([(-.4, (100.4, 3.2, 112.6)), (0, (99.6, 3.3, 111.4)), (.845, (97.8, 4.2, 109.2)), (1.6, (96.4, 5.6, 106.6)), (2.1, (94.6, 6.7, 103.4)), (2.6, (92.0, 7.4, 100.2)), (T, (91.3, 7.7, 98.1)), (T + .4, (91.3, 7.8, 97.6))], t)
    base = lambda t: Y[1] if t < L1 else mix(Y[1], Y[2], np.clip((t - L1) / (H1 - L1), 0, 1)) if t < L2 else mix(Y[2], Y[3], np.clip((t - L2) / (H2 - L2), 0, 1)); see = lambda t: np.array([1, 0, 1]) * pp(t) + [0, base(t) + .85 * (pp(t)[1] - base(t)) + curve([(0, 1.5), (.845, 1.6), (1.7, 1.7), (2.15, 2.2), (2.6, 1.9), (T, 2.7)], t), 0]
    def at(t): e = eye(t); a, b = [q / np.linalg.norm(q) for q in (see(t) - e, np.array([126, 12, 64]) - e)]; return e + mix(a, b, .50 * ss(1.6, 2.8, t)) * 12
    trunk(S, 98.3, 98.3)      # a dark stem close by on the right hides the door until he has flown past it
    S.cam(lambda t: dict(eye=eye(t) + wob(t, .05), at=at(t), fov=curve([(0, 48), (1.6, 50), (T, 52)], t), focus=pp(t) + [0, 1.5, 0], fstop=2.4, roll=curve([(0, -2.), (1.6, 1.5), (T, 0)], t)))
def aim(M, d):
    """turns a hanging part (it hangs along its own -y) so that it points along d, keeping its own twist"""
    c = -M[:3, 1] / np.linalg.norm(M[:3, 1]); d = np.array(d, 'f8'); d /= np.linalg.norm(d); q = Vector(c).rotation_difference(Vector(d)); R = np.eye(4); R[:3, :3] = np.array(q.to_matrix()); O = M.copy(); O[:3, 3] = 0; O = R @ O; O[:3, 3] = M[:3, 3]; return O
class Holder(Actor):
    """Pip with both hands on something: grip = {'L': f(t), 'R': f(t)} -> where that hand is, in his own space (None = as the clip has it); k(t) how far"""
    def __init__(s, *a, grip=None, k=None, **kw): s.grip, s.kf = grip or {}, k or (lambda t: 1.); super().__init__(*a, **kw)
    def local(s, n, t, k=0):
        M = super().local(n, t, k); sd = n.split('/')[1][3:4] if n.startswith('body/arm') else ''
        if M is None or sd not in s.grip: return M
        g = np.array(s.grip[sd](t), 'f8'); A = super().local('body/arm' + sd, t); E = super().local(f'body/arm{sd}/elbow{sd}', t); p = A[:3, 3]; L1 = np.linalg.norm(E[:3, 3] - p); q = s.kf(t); sx = -1 if sd == 'L' else 1
        u = g - p; u = u / np.linalg.norm(u) + np.array([.75 * sx, -.45, 0]); e = mix(E[:3, 3], p + u / np.linalg.norm(u) * L1, q)
        if n.count('/') == 1: return aim(A, e - p)
        N = E.copy(); N[:3, 3] = e; N = aim(N, mix(-E[:3, 1], (g - e) / np.linalg.norm(g - e), q)); return N if n.endswith('elbow' + sd) else N @ np.linalg.inv(E) @ M
def creeping(seeds, goals, W=300, H=214, seed=3, asp=1.4):
    """when the ink gets to each point of a sheet: it runs along the easiest way through rough paper from the blots, quicker toward `goals`"""
    import heapq; y, x = np.mgrid[0:H, 0:W]; u, v = x / (W - 1), y / (H - 1); n = fbm(u * 13 * asp + 3, v * 13 + 5, 4, seed, True); c = .25 + 5.5 * (1 - n) ** 3; pull = np.min([np.hypot((u - g[0]) * asp, v - g[1]) for g in goals], 0); c = c * (.35 + 1.5 * pull); D = np.full((H, W), 1e9); q = []
    for (a, b, r) in seeds: d = np.hypot((u - a) * asp, v - b) + .035 * (fbm(u * 9 + a * 30, v * 9 + b * 30, 3, 7) - .5); k = d < r; D[k] = 0; [heapq.heappush(q, (0., int(j), int(i))) for j, i in zip(*np.where(k))]
    while q:
        d, j, i = heapq.heappop(q)
        if d > D[j, i]: continue
        for dj, di, w in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            a, b = j + dj, i + di
            if 0 <= a < H and 0 <= b < W and d + w * c[a, b] < D[a, b]: D[a, b] = d + w * c[a, b]; heapq.heappush(q, (D[a, b], a, b))
    return u, v, D
def f3(S):
    """91.26 silence. before the round door, by the light of his lantern: the ink on the sheet creeps toward his fingers, and the light goes"""
    T = S.T; p0 = np.array([126.1, 3.02, 71.2]); dim = lambda t: (1 - .66 * ss(1.9, 2.8, t)) * (1 + .10 * math.sin(23 * t) * math.sin(9.1 * t) - .35 * math.exp(-((t - 1.72) / .06) ** 2)) * (1 - ss(2.80, 3.08, t)); out = lambda t: 1 - ss(2.78, 3.10, t)
    L = cave(S, [(126, 5, 78)], n=0, moon=0, glow=1.0); P_, C_, Z_ = lights_of(L)
    for i in np.argsort(np.linalg.norm(P_ - p0, axis=1))[:9]: S.lamp(P_[i] + [0, .5, 0], C_[i], 7 * Z_[i] ** 2, r=.4, f=out)
    G = glow_mat(S, 1.); bs = [n for n in G.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; N = Nodes(G.node_tree); v = N('ShaderNodeValue'); old = bs.inputs['Emission Strength'].links[0].from_socket; G.node_tree.links.new(N.math('MULTIPLY', old, v.outputs[0]), bs.inputs['Emission Strength']); S.each(v.outputs[0], lambda t: .8 * (1 - .5 * ss(1.7, 2.8, t)) * out(t))
    S.each(S.bg.inputs['Strength'], lambda t: 1.6 * out(t))
    for fr in range(-1, S.sc.frame_end + 2): S.sun.data.energy = S.k['suni'] * float(out(fr / FPS)); S.sun.data.keyframe_insert('energy', frame=fr)
    linear(S.sun.data)
    for k, m_ in S.mats.items():      # the moss and stones that glow by themselves: kept low here, so that the lantern is what counts
        if isinstance(k, tuple) and k[0] and '/textures/' in str(k[0]): [S.each(q.inputs['Emission Strength'], lambda t: .20 * out(t)) for q in m_.node_tree.nodes if q.type == 'BSDF_PRINCIPLED' and q.inputs['Emission Color'].links]
    Y = L.y(p0[0], p0[2], top=8); base = lambda t: TRS((p0[0], Y, p0[2]), yaw=.06)
    look = lambda t: ss(1.75, 2.1, t)
    sheet = lambda t: base(t) @ TRS((.0, 1.13 + .012 * math.sin(2.2 * t) + .02 * look(t), .74 + .03 * look(t)), pitch=.20 + .03 * math.sin(1.7 * t))
    W_, H_ = .94, .80; hand = lambda sx: lambda t: (np.linalg.inv(base(t)) @ sheet(t) @ [sx * (W_ / 2 - .045), .012, -.16, 1])[:3]
    Pp = Holder(S, 'pip', [(-9, 'idle', 0, 1.)], base, hide=('sword',), grip={'L': hand(-1), 'R': hand(1)}, faces=[(-9, 'neutral'), (.72, 'blink'), (.83, 'neutral'), (1.76, 'surprised'), (2.12, 'worried')], extra=lambda n, t: TRS((0, 0, -.05 * look(t)), pitch=.20 - .14 * look(t) + .34 * ss(2.05, 2.55, t), yaw=.05 * math.sin(.9 * t) - .16 * ss(2.0, 2.5, t)) if n == 'body/head' else None)      # a start, then the eyes go down to the ink and stay there
    # the sheet: his real map of this cave, with the ink on it
    W, H = 280, 240; u, v, D = creeping([(.23, .72, .125), (.60, .945, .026), (.735, .955, .018)], [(.035, .34), (.30, .20), (.965, .34)], W, H, asp=1.17); reach = np.percentile(D, 74); D = np.minimum(D / reach, 9.); D[1:-1, 1:-1] = np.min([D[1 + i:H - 1 + i, 1 + j:W - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)
    X, Zz = (u - .5) * W_, (v - .5) * H_; rr = np.random.default_rng(2); hf = .020 * np.sin(u * 7.5) + .045 * (2 * u - 1) ** 2 * (v > -1) - .10 * np.clip(v - .45, 0, 1) ** 2 + .012 * np.sin(v * 9 + 3 * u); fold = lambda a, w: -.010 * np.exp(-(a / w) ** 2); Yh = hf + fold(u - .5, .012) + fold(u - .25, .010) + fold(u - .75, .010) + .35 * fold(v - .5, .030)
    edge = .006 * (fbm(u * 40, v * 40, 3, 5) - .5) * ((u < .01) | (u > .99) | (v < .01) | (v > .99)); PP = np.stack([X + edge, Yh, Zz + edge], -1).reshape(-1, 3); i = np.arange(W * H).reshape(H, W); Tt = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[:-1, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3)])
    def b(N):
        c = N('ShaderNodeTexImage', _image=S.img(W0 + '/maps/lantern-deep_full_2k.jpg'), Vector=N('ShaderNodeUVMap', 0)).outputs[0]; c = N.mix(.38, N.vmath('SCALE', c, Scale=2.3), (.80, .64, .40)); w = N('ShaderNodeValue'); w.name = 'ink'; a = N.attr('when', 'Fac'); k = N.math('SUBTRACT', w.outputs[0], a); wet = N.step(-.012, .012, k); halo_ = N.math('MULTIPLY', N.step(-.10, .0, k), .45); c = N.mix(halo_, c, (.16, .10, .10)); c = N.mix(wet, c, (.004, .003, .009))
        bp = N('ShaderNodeBump', 0, Strength=.9, Distance=.004, Height=N.step(-.02, .10, k)); sh = N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=N.math('SUBTRACT', .85, N.math('MULTIPLY', wet, .73)), Specular_IOR_Level=.5, Normal=bp); return N('ShaderNodeMixShader', 0, i0=N.math('MULTIPLY', N.math('SUBTRACT', 1., wet), .30), i1=sh, i2=N('ShaderNodeBsdfTranslucent', 0, Color=c))
    m = S.mat('sheet', b); o = S.mesh('sheet', PP, Tt, [m], uv=np.stack([u, 1 - v], -1).reshape(-1, 2), attrs={'when': D.ravel()}, smooth=True); S.move(o, sheet)
    S.each(m.node_tree.nodes['ink'].outputs[0], lambda t: .015 + .02 * ss(0, 1.6, t) + .22 * ss(1.55, 2.2, t) + .50 * np.clip((t - 2.0) / 1.0, 0, 1.2) ** 1.3)
    # his lantern on a stone beside him
    st = Actor(S, 'boulder', None, lambda t: TRS((p0[0] + 1.25, Y - .15, p0[2] + .55), yaw=.7, s=.62), name='stone'); lp = p0 + [1.12, 0, .62]; top = 1.6 * .62 - .15 - .06
    lantern(S, lambda t: TRS((lp[0], Y + top + .70 * 1.15, lp[2]), yaw=.4), 95, sway=0., f=dim, off=(-.02, -.30, .0), col=(1., .62, .26)); S.lamp((p0[0] - .5, Y + 2.9, p0[2] + 2.3), (1., .64, .34), 62, r=.45, f=dim)
    drift(S, 'motes', 120, ((119, 3.3, 66.3), (133, 11, 70.4)), vel=(.10, .12, .05), size=.03, cols=((.25, .9, .9), (.9, .7, .4)), shape='mote', glow=2., swirl=.8)
    c0 = np.array([p0[0], Y, p0[2]]); head = lambda t: c0 + [0, 1.95, .35]; sh = lambda t: c0 + [.0, 1.12, .84]
    S.cam(lambda t: dict(eye=c0 + curve([(-.5, (5.9, .95, 15.1)), (0, (5.4, 1.05, 14.0)), (1.8, (.95, 2.75, 4.3)), (T, (.46, 3.2, 3.75)), (T + .5, (.40, 3.25, 3.68))], t) + wob(t, .015), at=curve([(0, c0 + [1.1, 2.62, 0]), (1.8, c0 + [.10, 1.54, .45]), (T, c0 + [.01, 1.45, .58])], t), fov=curve([(0, 50), (1.8, 45), (T, 45)], t), focus=mix(head(t), sh(t) + [0, .3, -.1], ss(1.2, 1.8, t)), fstop=curve([(0, 2.), (1.75, 1.6), (T, 2.8)], t)))
# ================================================================ the whole world, from a green hill
TOP = 128.; SUNW = np.array([-.905, 0, -.425]); SUNW /= np.linalg.norm(SUNW); SIDE = np.array([-SUNW[2], 0, SUNW[0]])          # the sun goes down over the sea, west by north. SIDE = to the right of it
RIVER = np.array([(560, -1500), (330, -1180), (420, -930), (190, -760), (-60, -700), (-235, -600), (-225, -400), (-370, -270), (-560, -330), (-760, -210), (-1010, -330), (-1300, -420)], 'f8')
MILL, LAKE, AMBER = np.array([-20., -470.]), np.array([210., -700.]), np.array([330., -430.])
def _river(x, z):
    d = np.full(np.shape(x), 1e9); t = np.linspace(0, 1, len(RIVER)); Q = np.array([curve(list(zip(t, RIVER)), u) for u in np.linspace(0, 1, 90)])
    for a, b in zip(Q[:-1], Q[1:]): v = b - a; k = np.clip(((x - a[0]) * v[0] + (z - a[1]) * v[1]) / (v @ v), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - k * v[0], z - a[1] - k * v[1]))
    return d
def land_h(x, z):
    """height of the land (metres, sea = 0): the hill he stands on, folded valleys, a river to the sea in the west, the snow in the north and east"""
    x, z = np.asarray(x, 'f8'), np.asarray(z, 'f8'); r = np.hypot(x, z); west = -x + .25 * z; cx = x + 60 * (fbm(x / 300 + 5, z / 300 + 8, 3, 21) - .5); cz = z + 60 * (fbm(x / 300 + 15, z / 300 + 3, 3, 22) - .5)
    h = 14 + 92 * fbm(cx / 520 + 11, cz / 330 + 5, 5, 31, True) ** 1.5 * ss(150, 520, r) + 26 * (fbm(cx / 150 + 2, cz / 150 + 9, 3, 32) - .35)
    far = ss(900, 2700, -z + .55 * x) ; h = h + far * (400 * fbm(cx / 900 + 4, cz / 900 + 1, 5, 33, True) ** 1.35 - 20); h = h + 330 * ss(1500, 3400, z * .7 + x * .4) * fbm(cx / 700, cz / 700, 4, 34, True)
    k = np.clip(1 - np.hypot(x - 150, z + 3350) / 900, 0, 1); h = np.maximum(h, k ** 1.5 * 400 * (.84 + .32 * fbm(x / 210, z / 210, 4, 3, True)) + 175 * np.clip(1 - np.hypot(x - 150, z + 3350) / 330, 0, 1) ** 1.2)
    sea = ss(820, 1180, west + 90 * (fbm(x / 260, z / 260 + 40, 4, 35) - .5) * 2); h = mix(h, -26, sea); isl = np.max([np.clip(1 - np.hypot((x - a) / c, (z - b) / d), 0, 1) ** .8 * e for a, b, c, d, e in ((-1500, -980, 210, 120, 95), (-1900, -560, 300, 130, 70), (-2500, -1350, 420, 210, 150), (-1320, -60, 150, 90, 50), (-3100, -760, 500, 240, 120))], 0); h = np.where(isl > 0, np.maximum(h, -14 + isl * (1 + .5 * (fbm(x / 60, z / 60, 3, 36) - .5))), h)
    m = np.hypot(x - MILL[0], z - MILL[1]); t = 74 - np.floor(np.clip((m - 24) / 17, 0, 4)) * 11 - ss(.72, 1., np.clip((m - 24) / 17, 0, 4) % 1) * 11 * (m < 92) * (m > 24); h = np.where(m < 92, np.maximum(h * ss(20, 100, m), t), h)
    h = np.minimum(h, 1.5 + 60 * np.clip((np.hypot((x - LAKE[0]) / 1.35, z - LAKE[1]) - 112) / 120, -.1, 99)); h = np.minimum(h, -3 + np.clip((_river(x, z) - 15 - 10 * ss(200, 1200, west)) / 34, 0, 99) ** 1.25 * 12)
    hill = np.where(r < 16, TOP - .006 * r * r, TOP - 1.54 - (r - 16) * (.40 + .010 * np.clip(r - 16, 0, 60))) + 6 * (fbm(x / 26, z / 26, 3, 37) - .5) * ss(14, 34, r) - 7 * ss(.52, .60, fbm(x / 40 + 9, z / 40, 2, 38)) * ss(30, 50, r); return np.where(r < 210, np.maximum(h, hill), h)
def tree_lib(S, tint=None):
    """the three real trees of the woods round Windmill Rise"""
    import level as LV; D = LV.Scene(DUMP + 'windmill-rise'); BK = LV.bakes(); L = []
    for q in D.j['forest']['trees']:
        P, T, U, n = [], [], [], 0
        for g in q: A, t = D.geo(g['geo']); M = np.array(g['matrix']).reshape(4, 4).T; P.append(A['position'] @ M[:3, :3].T + M[:3, 3]); T.append(t + n); U.append(A['uv']); n += len(P[-1]); mt = D.mats[g['mat']]
        mat = S.paint(BK[mt['key']][0], leaf=.3, tint='inst') if mt['key'] in BK else S.paint(D.texfile(mt['map']), flip=not D.j['textures'][mt['map']]['flipY'], leaf=.3, tint='inst'); L.append(S.mesh('tree', np.concatenate(P), np.concatenate(T), [mat], uv=np.concatenate(U), link=False))
    return D, L
def world(S, look=None, wide=75, near=1400, far=26000, lawn=9, lawn_at=(0, 0), grass=60000, marks=True, seed=1):
    """everything a camera on the hill sees when it looks along `look` (degrees, 0 = north, -90 = west), `wide` degrees to either side"""
    A = np.radians(np.linspace(-180, 180, 640, endpoint=False)); R_ = np.concatenate([np.linspace(0, 30, 26)[1:], 30 * np.exp(np.linspace(0, np.log(300), 236))[1:]]); g = np.random.default_rng(seed); a, r = np.meshgrid(A, R_); a = a + g.normal(0, .22, a.shape) * (A[1] - A[0]); r = r * (1 + g.normal(0, .006, r.shape)); x, z = np.sin(a) * r, -np.cos(a) * r; h = land_h(x, z); k = int(np.argmax(np.where(np.hypot(x - 150, z + 3350) < 260, h, -1e9))); S.peak = np.array([x.flat[k], h.flat[k] + 6, z.flat[k]])
    P = np.concatenate([np.stack([x, h, z], -1).reshape(-1, 3), [[0, TOP, 0]]]); n, m = r.shape; i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 1); T = np.concatenate([np.stack([i[:-1], j[:-1], i[1:]], -1).reshape(-1, 3), np.stack([j[:-1], j[1:], i[1:]], -1).reshape(-1, 3), np.stack([np.full(m, len(P) - 1), j[0], i[0]], -1)])
    G = P[T]; c = G.mean(1); rc = np.hypot(c[:, 0], c[:, 2])
    dg = lambda x, z: np.degrees(np.arctan2(x, -z)); off = lambda x, z: np.abs((dg(x, z) - look + 180) % 360 - 180)
    if look is not None: q = (off(c[:, 0], c[:, 2]) < wide) | (rc < 260); T, c, rc, G = T[q], c[q], rc[q], G[q]
    N_ = np.cross(G[:, 1] - G[:, 0], G[:, 2] - G[:, 0]); N_ /= np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9); up = np.abs(N_[:, 1]); P = P[T].reshape(-1, 3); T = np.arange(len(P)).reshape(-1, 3); y = c[:, 1]; f1_, f2_ = fbm(c[:, 0] / 95, c[:, 2] / 95, 3, 41), fbm(c[:, 0] / 300 + 7, c[:, 2] / 300, 3, 42); col = mix(np.array([.055, .150, .022]), np.array([.17, .27, .040]), ss(.36, .64, f1_)[:, None]); col = mix(col, np.array([.36, .31, .075]), (ss(.56, .64, f2_) * ss(300, 420, rc))[:, None] * .75)
    am = np.exp(-(np.hypot(c[:, 0] - AMBER[0], (c[:, 2] - AMBER[1]) * 1.2) / 170) ** 4); col = mix(col, np.array([.44, .20, .035]), am[:, None]); rock = ss(.80, .62, up); col = mix(col, np.array([.27, .19, .15]), rock[:, None]); col = mix(col, np.array([.19, .20, .26]), (ss(150, 300, y) * .9)[:, None]); sn = ss(300, 430, y + 200 * (f1_ - .5)) * ss(.35, .55, up); col = mix(col, np.array([.86, .90, .98]), sn[:, None]); sand = ss(5., 2.2, y) * (rc > 300); col = mix(col, np.array([.62, .47, .27]), sand[:, None]); col = col * (.80 + .40 * g.random((len(col), 1)))
    o = S.mesh('land', P, T, [S.vcol(rough=.92, spec=.12)], col=np.repeat(col, 3, 0)); del G, N_, P, T
    def sea(N):
        q = N('ShaderNodeNewGeometry').outputs['Position']; h_ = N.math('ADD', N.noise(q, .045, 3., .6), N.math('MULTIPLY', N.noise(q, .35, 3., .6), .35)); d = N('ShaderNodeCameraData').outputs['View Distance']; b_ = N('ShaderNodeBump', 0, Strength=N.math('DIVIDE', .95, N.math('ADD', 1., N.math('MULTIPLY', d, .0010))), Distance=2.4, Height=h_); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.012, .085, .115), Roughness=.20, Specular_IOR_Level=.6, IOR=1.33, Normal=b_)
    w = np.radians(np.linspace(0, 360, 97)); S.mesh('sea', np.concatenate([[[0, 0, 0]], np.stack([np.sin(w) * 9500, 0 * w, -np.cos(w) * 9500], 1)]), np.stack([np.zeros(96, int), np.arange(2, 98), np.arange(1, 97)], 1), [S.mat('sea', sea)])
    # woods: the game's own trees near, folded ones far away
    D, LT = tree_lib(S)
    def place(n, r0, r1, pw=1.):
        r = r0 + (r1 - r0) * g.random(n) ** pw; an = np.radians((look if look is not None else 0) + g.uniform(-1, 1, n) * (wide if look is not None else 180)); x, z = np.sin(an) * r, -np.cos(an) * r; h = land_h(x, z); e = 2.5; sl = np.hypot(land_h(x + e, z) - h, land_h(x, z + e) - h) / e; am = np.exp(-(np.hypot(x - AMBER[0], (z - AMBER[1]) * 1.2) / 175) ** 4); wd = fbm(x / 130 + 3, z / 130, 4, 43); m_ = np.hypot(x - MILL[0], z - MILL[1])
        ok = (h > 4) & (h < 240) & (sl < .75) & ((wd > .50 - .05 * g.random(n)) | (am > .4) | (g.random(n) < .05)) & (m_ > 78) & (_river(x, z) > 24) & (r > 58); return x[ok], h[ok], z[ok], am[ok] > g.random(ok.sum()), wd[ok]
    x, h, z, am, wd = place(near * 3, 58, 520, .75); x, h, z, am, wd = [q[:near] for q in (x, h, z, am, wd)]; k = g.integers(0, len(LT), len(x)); base = np.array(D.j['forest']['tint']); t = base * (.75 + .5 * g.random((len(x), 1))) * 1.15; t = np.where(am[:, None], np.array([2.6, .95, .22]) * (.7 + .5 * g.random((len(x), 1))), t); sc = g.uniform(1.1, 1.9, len(x)) * np.where(am, 1.7, 1.); S.plant('wood', LT, np.stack([x, h - .3, z], 1), g.random(len(x)) * 6.28, sc, k, t)
    pv, pf, n = [], [], 0
    for y0, y1, rr in ((.12, .66, .30), (.42, 1.05, .20)): w = np.arange(5) / 5 * 6.283 + y0; pv += [[np.cos(q) * rr, y0, np.sin(q) * rr] for q in w] + [[0, y1, 0]]; pf += [[n + (q + 1) % 5, n + q, n + 5] for q in range(5)]; n += 6
    V, F = ico(0); mt = S.vcol('shade', rough=.9, spec=.1, inst=True); far_t = [S.mesh('fir', np.array(pv), np.array(pf), [mt], col=np.full((len(pv), 3), .9), colname='shade', link=False), S.mesh('crown', V * [.40, .42, .40] + [0, .52, 0], F, [mt], col=np.repeat((.75 + .35 * V[:, 1])[:, None], 3, 1), colname='shade', link=False)]
    x, h, z, am, wd = place(far * 3, 420, 3300, .8); x, h, z, am, wd = [q[:far] for q in (x, h, z, am, wd)]; fir = (g.random(len(x)) < .35 + .5 * ss(60, 170, h)) & ~am; t = np.where(fir[:, None], [.030, .085, .030], [.085, .165, .026]) * (.7 + .6 * g.random((len(x), 1))); t = np.where(am[:, None], np.array([.62, .22, .035]) * (.6 + .7 * g.random((len(x), 1))), t); S.plant('far wood', far_t, np.stack([x, h - .6, z], 1), g.random(len(x)) * 6.28, g.uniform(9, 17, len(x)) * np.where(am, 1.7, 1.) * (1 + .3 * ss(900, 2500, np.hypot(x, z))), (~fir).astype(int), t)
    if marks:
        Actor(S, 'windmill', 'idle', lambda t: TRS((MILL[0], float(land_h(*MILL)) - .5, MILL[1]), yaw=.25, s=1.75)); Actor(S, 'belfry', None, lambda t: TRS((LAKE[0] - 25, .2, LAKE[1] + 10), yaw=.3, s=3.6))
    # grass under the lens, made with the level kit's own blades
    import level as LV
    if lawn:
        K = LV.Level.__new__(LV.Level); K.S, K.D, K._bvh = S, D, None; q = np.linspace(-1, 1, 90) * (lawn + 1); X, Z = np.meshgrid(q + lawn_at[0], q + lawn_at[1]); Yy = land_h(X, Z); i = np.arange(8100).reshape(90, 90); K.ground = [(np.stack([X, Yy, Z], -1).reshape(-1, 3), np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[:-1, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3)]), {})]; K.lawn((lawn_at[0], 0, lawn_at[1]), lawn, grass, only_green=False, col=np.array([.135, .215, .036]), h=.42)
    return o
_SC = {}
def scarf_points():
    """which of Pip's body points are his scarf (after rise.py)"""
    if 'k' not in _SC:
        from pipload import Model; from PIL import Image; m = Model(PIPD); J = m.clip('idle')[0]; me = J['meshes'][0]; A = m.geo(me['geo'])[1]; im = np.asarray(Image.open(m.d + '/' + m.M['bakes'][J['mats'][me['mat'][0]]['bake']]['albedo']).convert('RGB')).astype(float); h, w = im.shape[:2]; c = im[np.clip(((1 - A['uv'][:, 1]) * h).astype(int), 0, h - 1), np.clip((A['uv'][:, 0] * w).astype(int), 0, w - 1)]; _SC['k'] = (c[:, 1] > c[:, 0] * 1.2).astype(float)
    return _SC['k']
class Windy(Actor):
    """Pip with the wind in his own scarf: the end that hangs on his chest streams along `wind` (a direction in the world) instead; long = its length in metres"""
    def __init__(s, S, *a, wind=(1, 0, 0), long=1.15, gust=lambda t: 1., root=(.10, .74, -.16), **k): s.wind, s.long, s.gust, s.root = (wind if callable(wind) else (lambda t, w=np.array(wind, 'f8') / np.linalg.norm(wind): w)), long, gust, np.array(root); super().__init__(S, *a, **k); s._ribbon()
    def _keys(s, o, n, k, N):
        if n == 'body':      # the hanging end is taken off the chest
            v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = (scarf_points() > 0) & (v[:, 0] > .06) & (v[:, 0] < .40) & (-v[:, 1] > .10) & (v[:, 2] < .60); v[m, 1] = -np.minimum(-v[m, 1], .13); o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
        super()._keys(o, n, k, N)
    def ears(s, f):
        """turns the ears about their roots: f(t) in radians, + = up and forward (only the points of the ears move, the head stays as the clip has it)"""
        (o,) = [o for (n, k), o in s.obj.items() if n == 'body/head']; J, b = s.m.clip(s.tl[0][1]); i = s.idx[s.tl[0][1]][('body/head', 0)]; p = s.m.arr(b, J['frames'][0]['meshes'][i]['pos']).reshape(-1, 3); e = (np.abs(p[:, 0]) > .20) & (p[:, 2] < .25); w = e * ss(2.14, 2.40, p[:, 1])
        F = next(m for m in o.modifiers if m.type == 'MESH_CACHE').filepath; d = open(F, 'rb').read(); Q = np.frombuffer(d[32:], '<f4').reshape(-1, len(p), 3).copy(); root = [np.where((np.abs(p[:, 1] - 2.2) < .08) & (np.abs(p[:, 0]) > .30) & (p[:, 2] < .25) & (np.sign(p[:, 0]) == q))[0] for q in (-1, 1)]
        for h in range(len(Q)):
            a = f((h - 2) / 2 / FPS)
            if abs(a) < 1e-4: continue
            c = [Q[h][r].mean(0) for r in root]; x = c[1] - c[0]; x = x / np.linalg.norm(x)
            for q, r in zip((-1, 1), c): k = np.where((w > 0) & (np.sign(p[:, 0]) == q))[0]; v = Q[h][k] - r; g = (a * w[k])[:, None]; Q[h][k] = r + v * np.cos(g) + np.cross(x, v) * np.sin(g) + np.outer(v @ x, x) * (1 - np.cos(g))
        open(F, 'wb').write(d[:32] + Q.tobytes())
    def _ribbon(s):
        n = 11; u = np.linspace(0, 1, n)
        def f(t):
            M = s.M('body', t); p0 = (M @ [*s.root, 1])[:3]; g = s.gust(t); w = s.wind(t) + np.array([0, -.16 + .07 * math.sin(1.7 * t), 0]); w /= np.linalg.norm(w); side = np.cross(w, [0, 1, 0]); side /= np.linalg.norm(side); up = np.cross(side, w); ph = 8.2 * t - 5.2 * u
            c = p0 + np.outer(u * s.long * (.90 + .05 * math.sin(3.1 * t)), w) + np.outer(u ** .8 * (.13 * np.sin(ph) + .05 * np.sin(1.9 * ph + 1)) * g, up) + np.outer(u * (.17 * np.sin(ph * .83 + .9)) * g, side); wd = .115 + .035 * u; tw = .55 * np.sin(ph * .7 + .4) * u ** .7 + .25; a = np.cos(tw)[:, None] * up + np.sin(tw)[:, None] * side; b = np.cross(a, w) * .022; e = c.copy(); a = a * wd[:, None]
            r = np.stack([e + a + b, e + a - b, e - a - b, e - a + b], 1); r[-1, :2] += w * .10; return r.reshape(-1, 3)
        T = []
        for i in range(n - 1):
            for j in range(4): q = i * 4 + j; r = i * 4 + (j + 1) % 4; T += [[q, r, q + 4], [r, r + 4, q + 4]]
        T += [[0, 2, 1], [0, 3, 2]] + [[4 * n - 4, 4 * n - 3, 4 * n - 2], [4 * n - 4, 4 * n - 2, 4 * n - 1]]; g = np.random.default_rng(5); c = np.array([.012, .155, .105]) * np.repeat(g.uniform(.75, 1.35, (n, 1)), 4, 0)
        P = f(0.); T = np.array(T); Q = T.ravel(); deform(s.S, f'scarf{id(s) % 997}', lambda t: f(t)[Q], np.arange(len(Q)).reshape(-1, 3), [s.S.vcol(rough=.85, leaf=.30)], col=np.repeat(c[T].mean(1), 3, 0))
def sundisc(S, e, rad=2.6, k=7., col=(1., .42, .13), top=(1., .66, .28), D=7900):
    """the low sun as a real disc, seen through the evening air: e = its height in degrees"""
    d = SUNW * math.cos(math.radians(e)) + np.array([0, math.sin(math.radians(e)), 0]); u = np.cross(SIDE, d); w = np.linspace(0, 2 * np.pi, 129)[:-1]; R = D * math.tan(math.radians(rad)); low = (TOP + 3.9) * (1 - D / 9000); c = np.array([0, TOP, 0]) + d * D; P = np.concatenate([[c], c + np.outer(np.cos(w), SIDE) * R + np.outer(np.sin(w), u) * R]); P[:, 1] = np.maximum(P[:, 1], low); T = np.stack([np.zeros(128, int), 1 + np.arange(128), 1 + (np.arange(128) + 1) % 128], 1)
    def b(N): v = N.xyz(N('ShaderNodeUVMap', 0))[1]; return N('ShaderNodeEmission', 0, Color=N.mix(N.step(0., .9, v), col, top), Strength=N.math('MULTIPLY', N.math('ADD', .55, N.math('MULTIPLY', v, .6)), k))
    o = S.mesh('sundisc', P, T, [S.mat('sundisc', b, thin=0.)], uv=np.concatenate([[[.5, .5]], np.stack([.5 + .5 * np.cos(w), .5 + .5 * np.sin(w)], 1)])); o.visible_shadow = o.visible_diffuse = False; return o
def low_sun(e): d = SUNW * math.cos(math.radians(e)) + np.array([0, math.sin(math.radians(e)), 0]); return tuple(d)
GOLD = ('dawn', dict(sun=low_sun(15.), sunc=(1., .62, .30), suni=10.5, size=1.2, top=(.05, .14, .40), mid=(.26, .34, .52), hor=(1.05, .60, .30), haze=(.44, .42, .52), hazes=(1.25, .70, .34), hazed=2300, haze0=80, hazeh=130, glowk=1.5, sky=1.0))
def h4(S):
    """131.82 silence after the burst: Pip gets his breath back on a real green hill; from his face to what he sees, valley after valley, and far in the north one glint"""
    finer(S, 1.6); T = S.T; world(S, near=2000, far=32000, lawn=15, grass=120000)
    pos = np.array([0, land_h(0., 0.) * 1., 0]); yw = math.pi - .60
    br = lambda t: math.sin(2 * math.pi * t / 1.45) * mix(1., .55, ss(0, T, t))
    P = Windy(S, 'pip', [(-9, 'idle', 0, 1.)], lambda t: TRS(pos, yaw=yw), faces=[(-9, 'surprised'), (.55, 'blink'), (.66, 'neutral'), (1.5, 'blink'), (1.61, 'neutral')], wind=(-.85, .30, .30), long=1.05, root=(.02, .74, -.24), extra=lambda n, t: TRS((0, .012 * br(t), 0), pitch=-.05 * br(t) + (.10 * (1 - ss(.2, 1.2, t)) if n == 'body/head' else 0), yaw=(mix(-.34, .40, ss(.85, 1.8, t)) if n == 'body/head' else 0)) @ (TRS((0, .025 * ss(2.86, 3.0, t), 0), pitch=-.10 * ss(2.86, 3.02, t)) if n == 'body/head' else np.eye(4)) if n in ('body', 'body/head') else None)
    P.ears(lambda t: -.30 * ss(.2, 1.2, t) + .52 * ss(2.86, 2.99, t) - .10 * ss(2.99, 3.2, t))      # one beat after the glint they prick toward it
    halo(S, S.peak - [0, 0, -60], 150, (1., .72, .36), .55); S.glint(S.peak - [0, 20, -40], 85, k=22., f=lambda t: ss(2.28, 2.55, t) * (.55 + .75 * math.exp(-(max(t - 2.55, 0) / .35) ** 2)))
    [S.clouds(az=az, n=n, r=(2600, 6000), y=(520, 1250), size=(130, 380), seed=sd, drift=(4, 0, 1)) for az, n, sd in (((-85, -13), 16, 6), ((19, 70), 10, 7), ((90, 270), 14, 8))]; birds(S, center=(-60, 118, -150), r=34, n=9)
    S.area(pos + [2.5, 3.5, 4.5], pos + [0, 1.8, 0], 3., (1., .82, .66), 130)
    T1 = 2.50; ang = lambda t: 118 - 90 * ss(-.45, T1, t) - 1.2 * t      # where the camera stands round him: degrees from the south, over the east
    def cam(t):
        a = math.radians(ang(t)); d = curve([(-.5, 5.3), (0, 5.3), (1.2, 5.8), (T1, 8.6), (T, 9.1), (T + .5, 9.3)], t); e = pos + [math.sin(a) * d, curve([(0, 1.7), (1.2, 2.0), (T1, 2.7), (T, 2.85), (T + .5, 2.95)], t), math.cos(a) * d]; f = pos + [0, 1.92, 0] - e; az = math.atan2(f[0], -f[2]) + math.radians(5 + 9.5 * ss(.2, T1, t)); el = mix(math.asin(f[1] / np.linalg.norm(f)), math.radians(-1.6), ss(.7, T1, t))
        return dict(eye=e + wob(t, .02), at=e + np.array([math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)]) * 10, fov=curve([(0, 38), (1.2, 42), (T1, 58), (T, 59)], t), focus=float(mix(d, 40, ss(1.4, 2.3, t))), fstop=curve([(0, 1.4), (1.0, 2.), (2.1, 11.), (T, 11.)], t))
    def fall(t, p0, ph):      # gold flakes sinking past him; none close to the lens, and none over the far peak when it shines
        lo, hi = np.array([-9, TOP - .5, -9]), np.array([9, TOP + 8, 9]); sp = .6 + .8 * ph[:, 3] / 6.283; u = p0 + np.array([-.75, -.55, .2]) * t * sp[:, None] + .3 * np.stack([np.sin(t * 1.1 * sp + ph[:, 0]), .5 * np.sin(t * 1.7 * sp + ph[:, 1]), np.cos(t * .9 * sp + ph[:, 2])], 1); r = (u - lo) / (hi - lo); r = r - np.floor(r); p = lo + r * (hi - lo); c = cam(t); a = c['at'] - c['eye']; a /= np.linalg.norm(a); v = p - c['eye']; side = v @ np.array([-a[2], 0, a[0]]) / np.maximum(v @ a, .1)
        return p, np.clip(np.minimum(r, 1 - r).min(1) * 14, 0, 1) * ss(2.2, 3.6, np.linalg.norm(v, axis=1)) * (1 - ss(1.75, 2.2, t) * ss(-.22, -.06, side))
    drift(S, 'flakes', 230, ((-9, TOP - .5, -9), (9, TOP + 8, 9)), size=.085, cols=((1., .62, .16), (1., .78, .32), (.95, .45, .10)), glow=2.2, spin=4., burst=fall)
    S.cam(cam)
def prow(S, pos, seed=6):
    """the high rock: broken slabs of stone leaning out to the right of the picture; the top of the highest is exactly at pos"""
    g = np.random.default_rng(seed); V, F = ico(3); P, C, n = [], [], 0
    for (sx, sy, sz, ox, top, oz, lean, sd) in ((1.75, 4.6, 1.7, .10, 0., 0., .55, 1), (1.9, 4.2, 1.8, -1.9, -.85, .3, .30, 2), (1.6, 4.0, 1.6, 1.75, -1.35, .4, .75, 3), (2.4, 4.0, 2.0, -4.1, -2.0, -.3, .1, 4), (1.7, 3.4, 1.6, 3.7, -2.7, .2, .6, 5), (1.2, 1.5, 1.0, -.6, -1.45, 1.6, 0., 6)):
        q = V * (1 + .34 * (fbm(V[:, 0] * 2 + 5 + sd * 3, V[:, 1] * 2 + V[:, 2] * 1.6 + 5, 4, sd, True)[:, None] - .5)) + g.normal(0, .014, V.shape); q = q * [sx, sy, sz]; q[:, 0] += lean * q[:, 1] / sy; h = sy * .66; r = np.hypot(q[:, 0] - lean * .66, q[:, 2]); q[:, 1] = np.where(q[:, 1] > h - .10 * r, h - (.02 if top == 0 else .11) * r - .5 * np.clip(r - .8, 0, 9) ** 2 * .35, q[:, 1]); q -= [lean * .66, h, 0]; q += [ox, top, oz]
        N_ = np.cross(q[F[:, 1]] - q[F[:, 0]], q[F[:, 2]] - q[F[:, 0]]); N_ /= np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9); C.append(np.where(N_[:, 1:2] > .72, [[.075, .14, .028]], [[.20, .135, .10]]) * g.uniform(.75, 1.2, (len(F), 1))); P.append(q[F].reshape(-1, 3))
    q = np.concatenate(P); P = pos + q[:, :1] * SIDE + q[:, 1:2] * [0, 1, 0] + q[:, 2:] * -SUNW; tuft(S, pos - SUNW * .9 - SIDE * 1.9 - [0, 1.0, 0], .9, 420, .42, seed=21); tuft(S, pos - SUNW * .8 + SIDE * 1.7 - [0, 1.5, 0], .8, 300, .40, seed=22); tuft(S, pos + SIDE * .95 - [0, .12, 0], .30, 60, .30, seed=23)
    return S.mesh('prow', P, np.arange(len(P)).reshape(-1, 3), [S.vcol(rough=.9)], col=np.repeat(np.concatenate(C), 3, 0))
def tuft(S, c, r, n=900, h=.5, seed=3, col=(.10, .19, .03), size=1.):
    """a clump of long grass or seed heads bending in the wind, for the edge of the picture"""
    g = np.random.default_rng(seed); a = g.random(n) * 6.283; q = np.sqrt(g.random(n)) * r; b = np.stack([c[0] + np.cos(a) * q, np.zeros(n), c[2] + np.sin(a) * q], 1); b[:, 1] = c[1]; ht = h * g.uniform(.5, 1.25, n); w = .011 * size * g.uniform(.7, 1.4, n); an = g.random(n) * 6.283; sd = np.stack([np.cos(an), 0 * an, np.sin(an)], 1); ln = np.stack([g.normal(0, .22, n), 0 * an, g.normal(0, .22, n)], 1); ph = b[:, 0] * .9 + b[:, 2] * .7 + g.random(n)
    def f(t):
        W = -SIDE * (.30 + .13 * np.sin(2.6 * t - ph * 1.4) + .05 * np.sin(6.3 * t + ph * 3))[:, None]; o = []
        for u, k in ((0, 1.), (.45, .85), (.8, .5), (1., .0)): e = b + (ln + W) * (ht * u * u)[:, None] + np.array([0, 1, 0]) * (ht * u * (1 - .16 * u))[:, None]; o += [e - sd * (w * k)[:, None], e + sd * (w * k)[:, None]]
        return np.stack(o, 1).reshape(-1, 3)
    t0 = np.array([[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 7], [4, 7, 6]]); T = (t0[None] + np.arange(n)[:, None, None] * 8).reshape(-1, 3); c_ = np.array(col) * g.uniform(.6, 1.5, (n, 1)); return deform(S, f'tuft{seed}', f, T, [S.vcol(rough=.6, leaf=.55, spec=.15)], col=np.repeat(c_, 8, 0))
def hero(S, pos, yaw, hits=(), gust=lambda t: 1.):
    """Pip on the rock, blade in hand, breathing slowly, the wind in his scarf"""
    return Windy(S, 'pip', [(-9, 'idle', 1.2, .8)], lambda t: TRS(pos, yaw=yaw), faces=[(-9, 'determined')], wind=-SIDE * .95 - SUNW * .15 + np.array([0, .16, 0]), long=1.55, root=(-.02, .74, -.26), gust=gust, extra=lambda n, t: TRS((0, .010 * math.sin(1.9 * t), 0), pitch=-.10 + .02 * math.sin(1.9 * t)) if n == 'body/head' else TRS(pitch=-.05) if n == 'body' else None)
class Raise(Windy, Holder):
    """the hero with an arm that can lift the blade: blade(t) -> (the way it points in his own space, how far 0..1); grip and k as for Holder"""
    def __init__(s, *a, blade=None, **k): s.blade = blade; super().__init__(*a, **k)
    def local(s, n, t, k=0):
        M = super().local(n, t, k)
        if M is None or not n.startswith('body/armL/elbowL/hand'): return M
        d, q = s.blade(t)
        if q <= 0: return M
        c = M[:3, 1] / np.linalg.norm(M[:3, 1]); e = mix(c, np.array(d, 'f8') / np.linalg.norm(d), q); return aim(M, -e)
EVE = ('dawn', dict(sun=low_sun(2.6), sunc=(1., .46, .17), suni=12., size=2.2, top=(.030, .075, .25), mid=(.13, .10, .22), hor=(.55, .19, .105), haze=(.17, .12, .22), hazes=(.68, .205, .07), hazed=1900, haze0=60, hazeh=130, glowk=.42, sky=.90))
DUSK = ('dawn', dict(sun=low_sun(1.6), sunc=(1., .40, .15), suni=9., size=2.2, top=(.012, .035, .13), mid=(.050, .052, .150), hor=(.42, .150, .115), haze=(.12, .095, .20), hazes=(.66, .205, .075), hazed=1900, haze0=60, hazeh=130, glowk=.24, sky=.90))
def champion(S, pos, yw, up, hit=-9., puff=lambda t: 0.):
    """Pip on the rock with the blade: up(t) = 0 at his side, 1 point high; his head stands across the light, so that the muzzle shows"""
    mine = lambda v: (np.linalg.inv(TRS(yaw=yw)) @ [*v, 0])[:3]; turned = yaw_of(SIDE * .985 + SUNW * .17) - yw; turned = (turned + math.pi) % (2 * math.pi) - math.pi
    return Raise(S, 'pip', [(-9, 'idle', 1.2, .8)], lambda t: TRS(pos, yaw=yw), faces=[(-9, 'determined')], wind=lambda t: (lambda w: w / np.linalg.norm(w))(-SIDE * .95 - SUNW * .15 + np.array([0, .16 + .42 * puff(t), 0])), long=1.55, root=(-.02, .74, -.26), gust=lambda t: 1. + .5 * puff(t),
        grip={'L': lambda t: curve([(0, (-.52, .86, .10)), (.5, (-.80, 1.10, .42)), (1., (-1.2, 1.50, .02)), (1.2, (-1.2, 1.54, .02))], up(t))}, k=lambda t: ss(0, .25, up(t)), blade=lambda t: (mix(mine(SIDE * .9 + [0, .35, 0]), mine(SIDE * .30 + [0, 1., 0]), ss(.25, 1., up(t))), ss(0, .45, up(t))),
        extra=lambda n, t: TRS((0, .010 * math.sin(1.9 * t), 0), yaw=turned, pitch=-.05 - .15 * ss(hit - .4, hit + .1, t) + .02 * math.sin(1.9 * t)) if n == 'body/head' else TRS((0, .03 * ss(hit - .4, hit, t), 0), pitch=-.05 - .05 * ss(hit - .4, hit, t)) if n == 'body' else None)
def i1(S):
    """135.20 the hero: Pip on the high rock against an enormous low sun, the whole world below him; one slow, heavy push that lands on the title's cut"""
    finer(S, 2.4); T = S.T; world(S, look=-65, wide=42, near=900, far=17000, lawn=0); S.sun.visible_glossy = False; pos = np.array([0, TOP + 3.1, 0]); prow(S, pos); yw = yaw_of(SIDE * .52 + SUNW * .85); hit = 136.90 - S.start; up = lambda t: ss(hit - .52, hit, t) + .035 * math.sin(math.pi * np.clip((t - hit) / .5, 0, 1)); puff = lambda t: ss(hit - .25, hit + .08, t) * math.exp(-max(t - hit - .08, 0) / 1.1)
    H = champion(S, pos, yw, up, hit, puff)
    H.ears(lambda t: .30 * ss(hit - .1, hit + .06, t) - .12 * ss(hit + .1, hit + .6, t))
    g = S.glint((0, 0, 0), .42, col=(1., .80, .50), k=30., f=lambda t: ss(hit - .06, hit + .02, t) * math.exp(-max(t - hit - .16, 0) / .28)); S.move(g, lambda t: TRS((H.M('body/armL/elbowL/handL/sword', t) @ [0, mix(.05, .70, ss(hit - .06, hit + .22, t)), .02, 1])[:3] - SUNW * .15), scale=False)      # the third beat runs along the blade, from the hilt to the point
    sundisc(S, 1.9, rad=3.7, k=4.6, col=(1., .42, .12), top=(1., .64, .27)); S.clouds(az=(-112, -76), n=6, r=(4500, 7200), y=(300, 900), size=(90, 260), seed=8, drift=(-6, 0, 0), glow=.03, col=(.62, .50, .52)); S.clouds(az=(-54, -20), n=6, r=(4500, 7200), y=(300, 900), size=(90, 260), seed=12, drift=(-6, 0, 0), glow=.03, col=(.62, .50, .52)); birds(S, n=7, center=pos + SUNW * 160 + SIDE * -40 + [0, 9, 0], r=14, size=.8)
    e = lambda t: pos - SUNW * mix(34., 26., ss(-.8, T + .9, t)) + SIDE * mix(-1.9, .10, ss(-1., T + .5, t)) + [0, mix(1.5, 1.05, t / T), 0]
    def clear(t, p):      # nothing bright passes between the lens and him: two flakes on his dark head looked like eyes
        a_ = e(t); b_ = pos + [0, 1.35, 0]; d_ = (b_ - a_) / np.linalg.norm(b_ - a_); u = (p - a_) @ d_; r = np.linalg.norm(p - a_ - u[:, None] * d_, axis=1); return np.where(u > np.linalg.norm(b_ - a_) + .5, 1., ss(1.4, 2.0, r))
    drift(S, 'flakes', 90, (pos - [14, 3, 14], pos + [14, 9, 14]), vel=tuple(-SIDE * 2.4 + [0, -.35, 0]), size=.07, cols=((1., .55, .14), (1., .72, .28)), glow=1.6, spin=5., keep=clear)
    for j, (sx, d, h) in enumerate(((-1.25, 5.6, .80), (1.45, 6.4, .62), (-.75, 5.0, .45))): c = pos - SUNW * (26. - d) + SIDE * sx; c[1] = pos[1] - .42; tuft(S, c, .55, 170, h * 1.2, seed=10 + j)
    S.cam(lambda t: dict(eye=e(t) + wob(t, .02), at=pos + SIDE * mix(.7, .28, t / T) + [0, mix(1.38, 1.72, ss(.2, T, t)), 0], fov=24.5, focus=pos + [0, 1.4, 0], fstop=1.6))
def i2(S):
    """138.58 the title picture: the same evening, wide and calm. He is a small shape before the last of the sun; above him nothing but darkening sky"""
    finer(S, 2.4); T = S.T; world(S, look=-65, wide=52, near=1300, far=22000, lawn=0); pos = np.array([0, TOP + 3.1, 0]); prow(S, pos); champion(S, pos, yaw_of(SIDE * .52 + SUNW * .85), lambda t: 1.)
    sundisc(S, .75, rad=2.9, k=5.5, col=(1., .36, .10), top=(1., .52, .18))
    for az, sd in (((-116, -83), 5), ((-47, -14), 9)): S.clouds(az=az, n=16, r=(4200, 7200), y=(230, 1300), size=(70, 260), seed=sd, drift=(-5, 0, 0), glow=.03, col=(.50, .40, .46))
    for k, sx in enumerate((-1, 1)): birds(S, n=6, center=pos + SUNW * 150 + SIDE * sx * 50 + [0, 24 + 6 * k, 0], r=11, size=.8, seed=3 + k); f0 = pos + SIDE * sx * 21 - SUNW * 12; drift(S, f'flakes{k}', 70, (f0 - [6, 2, 6], f0 + [6, 12, 6]), vel=tuple(-SIDE * 1.2 + [0, -.4, 0]), size=.075, cols=((1., .55, .14), (1., .72, .28)), glow=1.3, spin=4., seed=k + 1)
    d = lambda t: 34 + 9.5 * (1 - math.exp(-t / 1.1)) + 1.1 * t      # let go on the great low note, then only breathe
    e = lambda t: pos - SUNW * d(t) + SIDE * .4 + [0, .75 + .012 * (d(t) - 34), 0]
    def at(t): q = math.radians(6.2 + .8 * ss(0, T, t)); return e(t) + (SUNW * math.cos(q) + np.array([0, math.sin(q), 0])) * 50
    S.cam(lambda t: dict(eye=e(t) + wob(t, .02), at=at(t), fov=50., focus=60., fstop=5.6))
SHOT = {'f1': (f1, dict(DEEP, hazed=105, haze0=14, hazeh=90, haze=(.014, .085, .150), hazes=(.014, .085, .150), sky=3.8)), 'f2': (f2, dict(DEEP, hazed=125, haze0=18, hazeh=80, haze=(.013, .075, .135), hazes=(.013, .075, .135), sky=2.8)), 'f3': (f3, DEEP), 'h4': (h4, GOLD), 'i1': (i1, EVE), 'i2': (i2, DUSK)}
def finer(S, k):
    """a scene that costs little is drawn with k times the light samples (big pictures only)"""
    f = S.setup; S.setup = lambda w=None, spp=24, thr=.03: f(w, int(round(spp * (k if (w or 1920) > 1000 else 1))), thr / (1.5 if (w or 1920) > 1000 else 1))
def go(shots):
    n = sys.argv.pop(1); f, sky = shots[n]; name, over = ('cave', sky) if isinstance(sky, dict) else sky if isinstance(sky, tuple) else (sky, {}); S = Stage(n, sky=name); S.sky(name, **over); f(S); S.go()
if __name__ == '__main__': go(SHOT)
