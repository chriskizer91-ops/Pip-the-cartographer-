"""The world stands up out of the page: h1 (Pip plants the brass pin) and h2 (flying with the front of colour over Windmill Rise)."""
from filmkit import *
from actors import Actor, blinks
from sets import *
from paperworld import *
import sets, paperworld, ink
class Posed(Actor):
    """an Actor whose parts can be turned as a whole after the clip (pose(name, t, M) -> a turn in Pip's own space or None), with ears and scarf that the wind takes (warp), and legs from another clip"""
    def __init__(s, *a, pose=None, warp=None, legs=None, **k): s.pose, s.warp, s.legs = pose, warp, legs; super().__init__(*a, extra=s._x, **k)
    def raw(s, q, n, k, t):
        if s.legs and n.startswith('leg'):
            q = s.legs
            if q[1] not in s.idx: s.idx[q[1]] = {(m['name'], 0): i for i, m in enumerate(s.m.clip(q[1])[0]['meshes'])}
        return super().raw(q, n, k, t)
    def _x(s, n, t):
        if not s.pose: return None
        G = s.pose(n, t); q, _, _ = s.at(t); Lm = s.raw(q, n, 0, t); return None if G is None or Lm is None else np.linalg.inv(Lm) @ G @ Lm
    def _cache(s, o, n, k, N):
        if not s.warp or n not in ('body', 'body/head'): return super()._cache(o, n, k, N)
        def pts(F_, i, J, buf): Mx = np.array(F_['m'], 'f8').reshape(4, 4).T; return s.m.arr(buf, F_['pos']).reshape(-1, 3) if 'pos' in F_ else s.m.geo(J['meshes'][i]['geo'])[1]['position'] @ Mx[:3, :3].T + Mx[:3, 3]
        def f(t):
            q, _, _ = s.at(t); i = s.idx[q[1]][(n, k)]; J, a, b, u = s.fr(q, t); buf = s.m.clip(q[1])[1]; A, C = J['frames'][a]['meshes'][i], J['frames'][b]['meshes'][i]; p = pts(A, i, J, buf) * (1 - u) + pts(C, i, J, buf) * u; Lm = s.raw(q, n, k, t); L = (p - Lm[:3, 3]) @ np.linalg.inv(Lm[:3, :3]).T; p = s.warp(n, L.copy(), t) @ Lm[:3, :3].T + Lm[:3, 3]; G = s.pose(n, t) if s.pose else None; p = p if G is None else p @ G[:3, :3].T + G[:3, 3]; m = s.path(t); return p @ m[:3, :3].T + m[:3, 3]
        P = [bv(f(h / 2 / FPS)) for h in range(-2, 2 * N + 4)]; d = W0 + '/film/cache'; os.makedirs(d, exist_ok=True); g = f'{d}/{s.S.name}_{os.getpid()}_posed_{n.replace("/", "_")}.pc2'; sets.pc2(g, P); sets.cache(s.S, o, g)
def about(c, R): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.array(c) - R @ np.array(c); return M
def rx(a): return TRS(pitch=a)[:3, :3]
def slowmo(S, clock):
    """everything that ink.py and sets.py build inside `with slowmo(S, clock):` lives on the bent clock"""
    from contextlib import contextmanager
    @contextmanager
    def cm():
        d, e = sets.deform, S.each; sets.deform = lambda S_, n, f, T, m, **k: d(S_, n, lambda t: f(clock(t)), T, m, **k); S.each = lambda sock, f: e(sock, lambda t: f(clock(t)))
        try: yield
        finally: sets.deform = d; del S.each
    return cm()
def ramp(keys):
    """time bent by speeds: keys (t, speed)"""
    T = np.linspace(-1, 12, 13 * 240 + 1); v = np.interp(T, [k[0] for k in keys], [k[1] for k in keys]); c = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(T))]); c -= np.interp(0, T, c); return lambda t: float(np.interp(t, T, c))
# --------------------------------------------------------------------------------------------- the two hands on the pin
class Held(Posed):
    """Posed, with both fists on a shaft: shaft(t) = the pin's matrix, grips(t) = how high above its foot the left and the right fist are. The arms turn at the shoulder and stretch a little"""
    def __init__(s, *a, shaft=None, grips=None, **k): s.shaft, s.grips = shaft, grips; super().__init__(*a, **k)
    def _keys(s, o, n, k, N): (s._cache if s.warp and n in ('body', 'body/head') else super()._keys)(o, n, k, N)
    def _x(s, n, t):
        q = 'body/armL' if n.startswith('body/armL') else 'body/armR' if n.startswith('body/armR') else None
        if q is None: return super()._x(n, t)
        G = s.pose('body', t); z, _, _ = s.at(t); Lm = s.raw(z, n, 0, t); A, E = s.raw(z, q, 0, t), s.raw(z, f'{q}/elbow{q[-1]}', 0, t)
        if Lm is None: return None
        s0, h0 = (G @ A[:, 3])[:3], (G @ E @ np.array([0, -.30, .03, 1.]))[:3]; g = s.grips(t); tg = (np.linalg.inv(s.path(t)) @ s.shaft(t) @ np.array([0, g[0] if q[-1] == 'L' else g[1], 0, 1.]))[:3]
        a, b = h0 - s0, tg - s0; la, lb = np.linalg.norm(a), np.linalg.norm(b); R = np.array(Vector(a).rotation_difference(Vector(b)).to_matrix()); T = np.eye(4); T[:3, 3] = b / lb * (lb - la) * (1. if 'elbow' in n else .45); return np.linalg.inv(Lm) @ T @ about(s0, R) @ G @ Lm
def windwarp(b, q):
    """ears and scarf in the wind: b(t) = how strong (0..1), q(t) = phase of the flutter"""
    def warp(n, L, t):
        w = b(t); p = q(t)
        if n == 'body/head':
            for sx in (-1, 1): k = ss(.72, 1.25, L[:, 1]) * (L[:, 0] * sx > .16) * ss(.14, .30, L[:, 0] * sx); a = -k * (1.05 * w + .10 * math.sin(p + sx)); y, z = L[:, 1] - .72, L[:, 2] + .02; ca, sa = np.cos(a), np.sin(a); L[:, 1], L[:, 2] = np.where(k > 0, .72 + y * ca - z * sa, L[:, 1]), np.where(k > 0, -.02 + y * sa + z * ca, L[:, 2])
        else:
            if 'k' not in _TL: _TL['k'] = _teal()
            k = ((L[:, 0] > .06) & (L[:, 0] < .38) & (L[:, 2] > .12) & (L[:, 1] < .62) & (L[:, 1] > -.08)) * ss(.62, .05, L[:, 1]) * _TL['k']; a = k * (1.5 * w + .16 * math.sin(p * .8)); y, z = L[:, 1] - .62, L[:, 2] - .30; ca, sa = np.cos(a), np.sin(a); L[:, 0] += k * .30 * w * (1 + .3 * math.sin(p)); L[:, 1], L[:, 2] = np.where(k > 0, .62 + y * ca + z * sa, L[:, 1]), np.where(k > 0, .30 - y * sa + z * ca, L[:, 2])
        return L
    return warp
_TL = {}
HERO = np.array([.36, 0, -.62])          # where he stands: the pin goes in at (0, 0), beside his face as the camera sees it
def hero(S, y0, shaft, grips, lean, crouch, head, faces, wind, tip=lambda t: 0., yaw=.10):
    """Pip with the brass pin in both fists. g8 lifts it, h1 drives it in: one body for both. lean(t) radians, crouch(t) metres, head(t) -> (pitch, yaw, roll), tip(t) = up on his toes (m)"""
    def pose(n, t):
        c = float(crouch(t))
        if n.startswith('leg'):
            q = -1 if n[3] == 'L' else 1; G = about((q * .19, .45, 0), TRS(roll=.16 * q, pitch=-.5 * c)[:3, :3]); G[:3, 3] += [q * .05, -.012, 0]
            if 'knee' not in n: G[1, 3] -= .8 * c; G[2, 3] += .35 * c
            return G
        D = np.eye(4); D[1, 3] = -c; G = D @ about((0, .55, .05), rx(lean(t))); h = head(t); return G @ about((0, 1.3, .1), TRS(pitch=h[0], yaw=h[1], roll=h[2])[:3, :3]) if n == 'body/head' else G
    return Held(S, 'pip', [(-9., 'idle', .3, .6)], lambda t: TRS(HERO + [0, y0 + float(tip(t)), 0], yaw=yaw), faces=faces, hide=('sword',), pose=pose, warp=windwarp(*wind), shaft=shaft, grips=grips, sss=.05)
UPF = 1.12                               # the pin's foot above the paper when it is raised
def raised(y0, foot, swing=0.): return TRS((0, y0 + foot, 0), yaw=2.75, pitch=.05 * swing, roll=.05 * swing)          # the pennant streams away from him
HSUN = np.array([-.33, .215, -.92])      # the low sun behind the wave: g8 and h1
# --------------------------------------------------------------------------------------------- h1
def torn(S, K, ck, hole, tb, tg, eye, slab=7., thin=.5, name='torn wave'):
    """the death of a wave: gold runs up it in veins, one hole opens round `hole`, slabs as big as houses let go: near the hole they are blown outward, the crest comes down as a curtain; every slab then breaks into a few flakes.
    tb(P) = second at which a place lets go, tg = seconds the gold is there before that; eye(t) -> (camera, Pip): the line between them stays clean"""
    T = K.T; n = len(T); R = np.random.default_rng(5); f = lambda t: K.p(K.U, K.V, ck(t)); P0 = f(1.); m0 = P0[T].mean(1); L_ = 4.3 * K.Hm; uv = np.stack([K.U[T].mean(1), K.V[T].mean(1) * L_], 1)
    from scipy.spatial import cKDTree; sd = np.stack([R.uniform(-K.w / 2, K.w / 2, int(K.w * L_ / slab ** 2)), R.uniform(0, L_, int(K.w * L_ / slab ** 2))], 1); _, c = cKDTree(sd).query(uv + .22 * slab * np.stack([ink.noise(uv[:, 0] / 3, uv[:, 1] / 3, 1.), ink.noise(uv[:, 0] / 3, uv[:, 1] / 3, 7.)], 1)); _, c = np.unique(c, return_inverse=True); N = c.max() + 1; cnt = np.bincount(c, minlength=N); C0 = np.stack([np.bincount(c, m0[:, i], N) / cnt for i in range(3)], 1)
    b0 = tb(C0) + R.uniform(-.05, .05, N); high = ss(.42, .70, C0[:, 1] / K.Hm); b0 = b0 + .16 * high; bf = b0[c]; key = np.unique(np.round(b0 * 24)) / 24; A = np.empty((n, 3, 3)); C = np.empty((N, 3))
    for q in key: j = np.round(bf * 24) / 24 == q; p = f(q)[T]; A[j] = p[j]; i = np.round(b0 * 24) / 24 == q; mm = p.mean(1); C[i] = np.stack([np.bincount(c, mm[:, k], N) / cnt for k in range(3)], 1)[i]
    away = C - np.array(hole); away[:, 2] = 0; r = np.linalg.norm(away, axis=1, keepdims=True) + 1e-6; near = np.exp(-(r[:, 0] / 30) ** 2); sp = R.uniform(.7, 1.3, N); v = away / r * (9 + 12 * near)[:, None] * sp[:, None] * (1 - .75 * high)[:, None]; v[:, 2] = (6 + 26 * near * (1 - .4 * high)) * sp; v[:, 1] += (1 - high) * 5 * sp - 2 * high; g = 5 + 7 * high; ax = R.normal(size=(N, 3)) * [1, .35, .5]; ax /= np.linalg.norm(ax, axis=1, keepdims=True); om = R.uniform(.5, 1.5, N) * R.choice([-1, 1], N)
    L = A - C[c][:, None]; mL = L.mean(1); l = L - mL[:, None]; w2 = .20 + .32 * R.random(n) + .12 * R.random(N)[c]; keep = R.random(n) < .30; vt = R.normal(0, 1, (n, 3)) * 2.6 + mL / (np.linalg.norm(mL, axis=1, keepdims=True) + 1e-6) * 2.5; a2 = R.normal(size=(n, 3)); a2 /= np.linalg.norm(a2, axis=1, keepdims=True); o2 = R.uniform(2, 6, n); life = np.where(keep, R.uniform(.7, 1.5, n), .10)
    def rot(X, a, V): ca, sa = np.cos(a), np.sin(a); return V * ca + np.cross(np.broadcast_to(X, V.shape), V) * sa + X * (V * X).sum(-1, keepdims=True) * (1 - ca)
    def F(t):
        w = np.maximum(t - b0, 0); e = (1 - np.exp(-.55 * w)) / .55; pc = C + v * e[:, None]; pc[:, 1] -= .5 * g * w * w; a = (om * ss(0, .5, w) * w)[c]; wt = np.maximum(t - bf - w2, 0); wf = w[c]
        M = rot(ax[c], a[:, None], mL); ll = rot(ax[c][:, None], a[:, None, None], l); ll = rot(a2[:, None], (o2 * wt)[:, None, None], ll); k = np.where(keep, 1 - .45 * ss(0, .3, wt), 1.) * ss(life, life * .45, wt); p = pc[c] + M + vt * wt[:, None]; ey, pi_ = eye(t); d = pi_ - ey; q = np.clip(((p - ey) @ d) / (d @ d), 0, 1.25); gap = np.linalg.norm(p - ey - q[:, None] * d, axis=1); k = k * np.where(wf > 0, ss(1.2, 3.0, gap), 1.)
        X = p[:, None] + ll * k[:, None, None]; still = wf <= 0; X[still] = f(t)[T][still] if still.any() else X[still]; return X.reshape(-1, 3)
    vein = np.clip(1 - 2.2 * np.abs(ink.noise(uv[:, 0] / 9, uv[:, 1] / 26, 3., 2)), 0, 1) ** 2; gold = bf - tg * np.interp(np.hypot(m0[:, 0] - hole[0], m0[:, 1] - hole[1]), [12, 40], [1, .45]) * (.25 + .75 * vein) - .04 * R.random(n)
    def b(N_):
        M = N_.math; r_ = N_.attr('facet', 'Fac'); ck_ = N_('ShaderNodeValue'); ck_.name = 'clock'; a = M('SUBTRACT', ck_.outputs[0], N_.attr('tg', 'Fac')); base = N_.mix(r_, (.0022, .003, .0085), (.006, .009, .026)); fr = M('MINIMUM', N_('ShaderNodeFresnel', 0, IOR=1.9), .42); wet = N_('ShaderNodeMixShader', 0, i0=fr, i1=N_('ShaderNodeBsdfDiffuse', 0, Color=base), i2=N_('ShaderNodeBsdfGlossy', 0, Color=(.46, .52, .95), Roughness=.16))
        gc = N_.mix(r_, (1., .47, .09), (1., .72, .26)); hot = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('MAXIMUM', a, 0.), -7.)), 1.7); au = N_('ShaderNodeBsdfPrincipled', 0, Base_Color=gc, Metallic=.85, Roughness=.30, Emission_Color=gc, Emission_Strength=M('ADD', hot, .20)); return N_('ShaderNodeMixShader', 0, i0=N_.step(-.01, .05, a), i1=wet, i2=au)
    m = S.mat('torn', b, thin); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t); o = sets.deform(S, name, F, np.arange(3 * n).reshape(-1, 3), [m]); ink.facets(o, 5); ink.facets(o, v=gold, name='tg'); print('slabs', N, 'triangles', n); return o
def h1(S):
    """THE hit. close and low: he drives the brass pin into the paper with his whole body; the shock throws the camera back; colour runs out; gold climbs the wave, tears it open, the low sun bursts through and the crest comes down as a curtain"""
    HIT = .083; SUN = HSUN / np.linalg.norm(HSUN)
    ck = ramp([(0, 1), (.26, 1), (.50, .24), (1.20, .24), (1.75, .80), (2.3, 1.0), (3.4, 1.0)])
    S.sky('blank', sun=SUN, suni=11.5, glowk=1.7, disc=5., sky=.90, haze0=80, hazed=760, hazeh=40, top=(.16, .30, .58), mid=(.46, .56, .68), hor=(1.0, .82, .58))
    back = lambda t: float(ss(1.25, 2.45, t))          # the light comes back as the wave tears
    skyfade(S, 'blank', lambda t: 1 - back(t), top=(.050, .050, .095), mid=(.15, .12, .17), hor=(.62, .37, .24), haze=(.16, .13, .17), hazes=(.80, .46, .27), sky=.7, glowk=1.2, haze0=60, hazed=340, hazeh=60); sunk(S, lambda t: .25 + .75 * ss(1.0, 1.5, t))
    F = Front(S, circle((0, 0), [(HIT, 0), (.125, 2.6), (.20, 7.), (.30, 13.), (.42, 20.), (.60, 30), (.95, 56), (1.5, 105), (2.1, 170), (3., 330)]), edge=.03, clock=ck, gold=8., pop=(10., .40), lag=.05, climb=.02); F.popgold = 1.1                    # new trees glow like warm gold, never white
    W = blank(S, flat=[(0, 0), (0, -70)], width=24, near=[(0, -60, 60), (4, 34, 14)], front=F, fine=46, cards=190, hills=60, ring=(95, 640), seed=11)
    y0 = W.y(0, 0); print('ground', y0, 'end of the clock', ck(S.T))
    # ---- Pip drives it in with both hands
    dr = lambda t: float(np.clip((t + .045) / (HIT + .045), 0, 1)) ** 1.7; jolt = lambda t: math.exp(-max(t - HIT, 0) / .10) * math.sin(70 * max(t - HIT, 0)) * .02; shaft = lambda t: raised(y0, UPF * (1 - dr(t)) + jolt(t), 1 - dr(t)) if dr(t) < 1 else raised(y0, jolt(t), 0)
    up = lambda t: float(ss(.55, 1.5, t)); lean = lambda t: mix(-.12, .60, dr(t)) - .14 * ss(HIT, .45, t) - .40 * up(t) + .015 * math.sin(2.3 * t); crouch = lambda t: .20 * dr(t) - .05 * ss(HIT, .45, t) - .13 * up(t)
    head = lambda t: (mix(-.05, .30, dr(t)) - .30 * ss(HIT + .05, .5, t) - .42 * up(t), .30 + .10 * math.sin(.9 * t + .5) * up(t), .05 * math.sin(1.3 * t)); wb = lambda t: ss(-.02, HIT + .03, t) * (.35 + .65 * math.exp(-max(ck(t) - .1, 0) / .55))
    P = hero(S, y0, shaft, lambda t: (.32 + .42 * up(t), .55 + .42 * up(t)), lean, crouch, head, [(-9, 'determined'), (.62, 'surprised'), (1.65, 'happy')], (wb, lambda t: ck(t) * 17 + t * 3), tip=lambda t: .06 * (1 - dr(t)))
    A = pin(S, shaft, stones=(F, (0, y0, 0)), wind=1.6)
    # ---- the camera: on the paper beside the point, then thrown back by the shock
    def cam(t):
        e = curve([(0, (1.75, .30, 2.45)), (HIT, (1.75, .24, 2.45)), (.42, (2.75, 1.05, 7.7)), (1.25, (2.1, 1.25, 6.5)), (1.95, (2.4, 2.3, 10.5)), (2.65, (4.6, 6.6, 20.)), (3.5, (8., 13.5, 34.))], t); at = curve([(0, (-.02, 1.22, -.2)), (HIT, (-.02, .98, -.2)), (.42, (-.05, 2.1, -.5)), (1.25, (-.1, 2.15, -.5)), (1.95, (0, 2.9, -3.)), (2.65, (0, 3.2, -10)), (3.5, (0, 3.0, -20))], t)
        q = .26 * math.exp(-max(t - HIT, 0) / .13) * ss(HIT - .01, HIT + .015, t); e = np.array(e) + [0, y0, 0] + q * np.array([.45 * math.sin(47 * t), .6 * math.sin(63 * t), .2 * math.sin(55 * t)]); return dict(eye=e, at=np.array(at) + [0, y0, 0] + .5 * q * np.array([math.sin(51 * t + 1), math.sin(58 * t), 0]), fov=curve([(0, 80.), (HIT, 80.), (.42, 68.), (1.25, 60.), (2.2, 60.), (3.5, 62.)], t), focus=(.2, y0 + 1.5, -.3), fstop=curve([(0, 3.2), (1.2, 2.8), (2.2, 8.), (3.5, 11.)], t), roll=curve([(0, 5.), (.42, -3.), (1.2, -1.), (3.5, 0.)], t) + 14 * q * math.sin(52 * t))
    # ---- the wave
    with slowmo(S, ck): K = ink.wave(S, (0, -70), (0, 1), 360, 32, lambda t: 5 * min(t, .3), 1.05, bend=66, cell=1.7, claws=1.25, drip=46, fall=0)
    bpy.data.objects.remove(K.obj); hole = np.array([-16., 11., -56.])
    def tb(p): e = np.hypot((p[:, 0] - hole[0]) * .95, (p[:, 1] - hole[1]) * 1.05); d = np.hypot(p[:, 0], p[:, 2]); foot = np.interp(d, [0, 20, 40, 60, 100, 200], [.6, .95, 1.25, 1.6, 2.2, 2.9]); w = np.interp(e, [0, 9, 18, 34, 60, 110, 180], [1.14, 1.28, 1.52, 2.0, 2.46, 2.74, 2.98]); return np.where((p[:, 1] < 4) & (p[:, 2] > -50), foot, w)
    torn(S, K, ck, hole, tb, .42, lambda t: (np.array(cam(t)['eye']), np.array([.3, y0 + 1.5, -.6])))
    bpy.data.objects.remove(next(o for o in S.root.objects if o.name.startswith('wave strands'))); tr = tb(K.p(K.du, np.full(46, ink.LIP), .3)) + .14
    def hang(t): X, w = K.hang(ck(t)); u = np.maximum(t - tr, 0); return X - np.array([0, 1., 0]) * (9 * u * u)[:, None, None], w * ss(.30, .05, u)[:, None] + 1e-4
    ink.tube(S, 'wave strands', hang, 9, 6, k=46, mat=wet_ink(S, thin=.5))
    # ---- what springs up
    def lens(x, z): u = np.clip(z / 9., 0, 1); return (np.abs(x - .36 * z - .5 * np.exp(-z / 3)) < .95 + .8 * u) & (z > .15) & (z < 9.5) & (np.random.default_rng(1).random(len(x)) < np.where(z < 2.2, .85, .94))
    meadow(S, F, W.y, (0, 1.6), 9, 6500, seed=3, near=1.8, mix_=(.60, .29, .11), size=(.5, 1.0), skip=lens); meadow(S, F, W.y, (0, 5), 42, 9000, seed=4, inner=1.5, near=2.4, size=(.9, 2.0), mix_=(.72, .12, .16), skip=lens)
    R = np.random.default_rng(6); T_ = []
    while len(T_) < 95:
        a, r = R.random() * 6.283, 10 + 95 * R.random() ** 1.1; x, z = math.sin(a) * r, math.cos(a) * r
        if z > -2 and abs(x - .2 * z) < 6. + .30 * z: continue                      # the camera's way out
        if any(math.hypot(x - q[0], z - q[1]) < 4.2 + r * .05 for q in T_): continue
        k = R.choice(['oak', 'birch', 'pine', 'bush', 'fern', 'boulder'], p=[.26, .18, .24, .16, .10, .06]); h = dict(oak=6.5, birch=6.5, pine=8., bush=1.8, fern=1.1, boulder=1.4)[k] * R.uniform(.7, 1.3) * (1 if r > 18 else .7); T_.append((x, z, k, h / height(k)))
    wood(S, F, W.y, T_, late=.10)
    for o in S.root.objects:          # near him they wait until he has had his moment
        a_ = o.type == 'MESH' and o.data.attributes.get('piv'); L_ = o.type == 'MESH' and o.data.attributes.get('late')
        if not a_ or not L_ or o.name.startswith(('pin', 'surveypin')) or len(o.data.vertices) < 10 or 'cards' in o.name: continue
        n_ = len(o.data.vertices); pv = np.empty(n_ * 3, 'f4'); a_.data.foreach_get('vector', pv); pv = pv.reshape(-1, 3); lt, wh, wc_, hin = (np.empty(n_, 'f4') for _ in range(4)); L_.data.foreach_get('value', lt); o.data.attributes['when'].data.foreach_get('value', wh); o.data.attributes['wc'].data.foreach_get('value', wc_); o.data.attributes['hinge'].data.foreach_get('value', hin); r_ = np.hypot(pv[:, 0], pv[:, 1]); q = (r_ > 6) & (r_ < 60) & (wh < .74) & (hin > .5)
        if q.any(): add = np.where(q, np.maximum(.74 + .10 * np.abs(np.sin(pv[:, 0] * 7.7 + pv[:, 1] * 3.1)) - wh - lt, 0), 0); put(o, 'late', lt + add); put(o, 'wc', np.minimum(wc_ + add, paperworld.FAR)); print('waits', o.name, int(q.sum()))
    F.flakes(700, (0, 0), 26, W.y, size=.15, up=9., life=1.5, seed=5, skip=lambda x, z: (np.abs(x - .32 * z) < 1.9) & (z > .8) & (z < 9.)); F.flakes(700, (0, -10), 95, W.y, size=.42, up=15., life=1.8, seed=6, inner=20)
    ring(S, (0, 0), lambda t: circle_r(F, ck(t)), W.y, k=lambda t: 9 * ss(HIT - .02, HIT + .03, t) * math.exp(-max(ck(t) - .16, 0) * 4.5), width=3.4, wall=1.6)
    # ---- light: the pin's own, then the sun comes back when the wave is gone
    S.lamp((.3, y0 + .22, .75), (1., .70, .34), 640, .25, lambda t: ss(HIT - .02, HIT + .04, t) * (.16 + 1.0 * math.exp(-max(t - HIT, 0) / .55))); glow(S, halo(S, (0, y0 + .9, -1.6), 4.2, (1., .60, .22), 1.), lambda t: ss(HIT - .02, HIT + .05, t) * (.22 + .70 * math.exp(-max(t - HIT, 0) / .4)))
    S.lamp((6., 4.6, 7.5), (.66, .76, 1.), 1500, 1.2, lambda t: .75 * (1 - .4 * ss(HIT, .5, t)))
    S.lamp((2.0, y0 + 2.4, 3.6), (1., .82, .60), 330, .7, lambda t: ss(.6, 1.1, t) * ss(2.7, 2.0, t)).visible_camera = False          # his face, while he looks up
    n0 = [o for o in S.root.objects if o.name.startswith(('torn', 'wave'))]          # the blow lights the whole hanging wave from below
    wl = [S.area(p, q, 9, (1., .42, .09), 1.) for p, q in (((-6, y0 + 3, -10), (-26, 18, -56)), ((9, y0 + 3, -10), (28, 18, -56)))]
    for l in wl:
        for fr in range(-1, S.sc.frame_end + 2): t = fr / FPS; l.data.energy = 70000 * float(ss(HIT - .01, HIT + .05, t)) * (.22 + .78 * math.exp(-max(t - HIT, 0) / .42)) * float(1 - ss(1.6, 2.3, t)); l.data.keyframe_insert('energy', frame=fr)
        linear(l.data)
    c_ = bpy.data.collections.new('wave light'); [c_.objects.link(o) for o in n0]
    for l in wl: l.light_linking.receiver_collection = c_
    cool = S.area((30, 26, 4), (0, 16, -45), 26, (.30, .42, 1.), 11000); cool.light_linking.receiver_collection = c_
    sp_ = hole + SUN * 260 + [0, -6, 0]; glow(S, halo(S, sp_, 120, (1., .62, .24), 1.), lambda t: 1.5 * ss(1.15, 1.55, t) * mix(1., .30, ss(2.0, 2.8, t))); glow(S, halo(S, sp_ + SUN * 5, 26, (1., .86, .58), 1.), lambda t: 7. * ss(1.15, 1.5, t) * mix(1., .4, ss(2.0, 2.8, t)))
    for j, (dx, dy, w_, k_) in enumerate(((-6, 5, 1.4, 1.4), (0, 0, 2.6, 2.2), (5, 6, 1.2, 1.4), (9, -3, 1.6, 1.5), (-11, -3, 1.3, 1.2))):          # broad shafts of sun through the hole
        a_ = hole + [dx, dy, 0] + SUN * 34; e_ = hole + [dx * 1.2, dy, 0]; e_ = e_ - SUN * 62; glow(S, beam(S, a_, e_, w_, w_ * 3.2, (1., .72, .38), k_, n=3, seed=j), lambda t, j=j: ss(1.22 + .05 * j, 1.55 + .05 * j, t) * ss(2.95, 2.1, t))
    S.cam(cam)
def glow(S, o, f):
    """a halo whose strength follows f(t)"""
    m = o.data.materials[0] = o.data.materials[0].copy(); e = next(n for n in m.node_tree.nodes if n.type == 'EMISSION').inputs['Strength']; q = e.links[0].from_node; k = q.inputs[1].default_value; S.each(q.inputs[1], lambda t: k * f(t))
    for fr in range(-1, S.sc.frame_end + 2): o.hide_render = float(f(fr / FPS)) < .004 and float(f((fr + 1) / FPS)) < .004; o.keyframe_insert('hide_render', frame=fr)          # not there at all while it is dark: quicker
    return o
def circle_r(F, c):
    """radius of a circle-front at front time c"""
    r = np.linspace(0, 600, 2400); return float(np.interp(c, np.maximum.accumulate(F.w(r, 0 * r) + np.arange(2400) * 1e-9), r))
def _teal():
    """which of Pip's body points are scarf"""
    from pipload import Model; from PIL import Image; m = Model(PIPD); me = m.clip('idle')[0]['meshes'][0]; A = m.geo(me['geo'])[1]; bk = m.M['bakes'][m.clip('idle')[0]['mats'][me['mat'][0]]['bake']]; im = np.asarray(Image.open(m.d + '/' + bk['albedo']).convert('RGB')).astype(float); h, w = im.shape[:2]; c = im[np.clip(((1 - A['uv'][:, 1]) * h).astype(int), 0, h - 1), np.clip((A['uv'][:, 0] * w).astype(int), 0, w - 1)]; return (c[:, 1] > c[:, 0] * 1.2).astype(float)
# --------------------------------------------------------------------------------------------- h2
MILL = np.array([90., 24., 96.])
def h2(S):
    """low and fast over the inked map, with the front of colour running ahead: hills fold up, trees swing up, the creek turns to water, and the mill rises last"""
    d = np.array([.40, -.917]); d /= np.linalg.norm(d); V = 54.; LEAD = .34; p0 = np.array([46., 205.])          # the line of colour starts a good way ahead of us and runs
    def when(x, z):
        x, z = np.asarray(x, 'f8'), np.asarray(z, 'f8'); a = (x - p0[0]) * d[0] + (z - p0[1]) * d[1]; b = -(x - p0[0]) * d[1] + (z - p0[1]) * d[0]; q = a - 14 * np.exp(-(b / 26) ** 2) + b * b / 640 + 5 * (fbm(x / 31, z / 31, 2, 5) - .5); q = np.where(q > 116, 116 + (q - 116) * .05, q); return np.where((z > 207) & (np.hypot(x - 60, z - 206) > 9), 1e4, -.02 + q / V - LEAD)
    S.mapsat = .62
    F = Front(S, when, edge=.026, ground=(7., .58), pop=(10., .40), gold=9., climb=.018, lag=.10, rough=.7); F.popgold = 3.
    c = lambda t: curve([(-.8, (37., 10., 221.)), (0, (42., 10.4, 211.5)), (1.1, (50.5, 14., 195.)), (1.9, (58.5, 19.5, 181.)), (2.7, (65.5, 25.5, 170.)), (3.6, (69., 27.6, 165.))], t)          # in past the southern border and its towers
    def see(x, z): e = np.array([x - 33, z - 242]); L = np.hypot(*e); return L < 330 and (e @ d) > .30 * L - 14
    L = rising(S, 'windmill-rise', F, forest=.5, grass=.45, see=see)
    # the border blocks and the tower beside the first metres of the flight lie flat: a clean view ahead
    cut_ = lambda x, z: (x > 47) & (x < 84) & (z > 184) & (z < 216)
    for o in list(S.root.objects):
        if o.type != 'MESH' or 'rise' not in o.modifiers: continue
        P = points(o); q = cut_(P[:, 0], -P[:, 1]) & (P[:, 2] > 1.2); pv = o.data.attributes.get('piv')
        if pv and len(P) > 50: b_ = np.empty(len(P) * 3, 'f4'); pv.data.foreach_get('vector', b_); b_ = b_.reshape(-1, 3); pp = np.empty(len(P), 'f4'); o.data.attributes['pop'].data.foreach_get('value', pp); k_ = pp > .5; up_ = k_ & cut_(b_[:, 0], -b_[:, 1]) & (b_[:, 2] > 3.); q &= ~k_; P[up_] = [0, 0, -90]
        else: up_ = q & False
        if q.any() or up_.any(): P[q, 2] = 1.2 * (.9 + .1 * np.sin(P[q, 0] * 1.7)) ; o.data.vertices.foreach_set('co', P.ravel()); o.data.update(); print('flat', o.name, int(q.sum()), int(up_.sum()))
    # ---- more trees along the flight, on level green ground
    R = np.random.default_rng(12); T_ = []; K = []; cs = [c(t) for t in np.arange(0, 3.5, .12)]
    for _ in range(1500):
        a = R.random() * 150; b = R.normal() * (16 + a * .55); x, z = p0[0] + d[0] * a - d[1] * b, p0[1] + d[1] * a + d[0] * b; e = min(np.hypot(x - q[0], z - q[2]) for q in cs)
        if not (6 < x < 162 and 8 < z < 206) or e < 4.5 or np.hypot(x - 90, z - 96) < 17 or np.hypot(x - 22, z - 190) < 10 or np.hypot(x - 90, z - 125) < 13 or cut_(np.float64(x), np.float64(z)): continue
        h = [L.y(x + i, z + j) for i, j in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))]
        if None not in h and max(h) - min(h) < .5: K.append((x, h[0], z, L.bvh().ray_cast(Vector((x, 400., z)), Vector((0, -1, 0)), 1000)[2]))
    g = L.albedo_at(np.array(K)); n = len(K)
    for (x, _, z, _), g_ in zip(K, g):
        if len(T_) >= 210 or not g_[1] > g_[0] * 1.12 or any(np.hypot(x - q[0], z - q[1]) < 3.4 for q in T_): continue
        k = R.choice(['oak', 'birch', 'pine', 'bush'], p=[.30, .20, .28, .22]); T_.append((x, z, k, dict(oak=6., birch=6.2, pine=7.6, bush=1.9)[k] * R.uniform(.7, 1.25) / height(k)))
    print('trees', len(T_), n); wood(S, F, L.y, T_, late=.16)
    # ---- the mill: pushes up last out of its own drawing, and its sails fly open on the cut
    T0, T1 = 1.80, 2.80
    def lift(t):
        a = max(t - T0, 0); e = float(spring(a * .92, 4.6, .52)); w = float(ss(0, .34, a)) * (1 + .10 * (1 - e)); D = np.diag([max(w, 1e-3), max(e, 1e-3), max(w, 1e-3), 1.]); D[:3, 3] = MILL - D[:3, :3] @ MILL; return about(MILL, rx(-.30 * (1 - e))) @ D
    hub = np.array([90., 38.12, 105.5])
    def rz(a): M = np.eye(4); q, s_ = math.cos(a), math.sin(a); M[:2, :2] = [[q, -s_], [s_, q]]; k = np.array([hub[0], hub[1], 0.]); M[:3, 3] = k - M[:3, :3] @ k; return M
    def spin(t): return .5 - 5.2 * (1 - math.exp(-max(t - T0 - .25, 0) * 1.5)) / 1.5
    def blade(t): k = max(.04, float(spring(t - T1 + .42, 9., .45))); D = np.eye(4); D[0, 0] = D[1, 1] = k; D[:3, 3] = hub - D[:3, :3] @ hub; return rz(spin(t)) @ D
    for n, o in L.objs.items():
        i = int(n[:3])
        if not 13 <= i <= 22: continue
        o.modifiers.clear(); P = points(o); put(o, 'wc', T0 + .30 + (P[:, 2] - 24) * .020); S.move(o, lift if i <= 13 else (lambda t: lift(t) @ blade(t)))
    for o in S.root.objects:          # the posts and pots round the mill wait for it
        if o.type != 'MESH' or 'rise' not in o.modifiers or o.name.startswith('peaks'): continue
        def g(k, m=1): v = np.zeros(len(o.data.vertices) * m, 'f4'); at = o.data.attributes.get(k); at and at.data.foreach_get('vector' if m == 3 else 'value', v); return v.reshape(-1, 3) if m == 3 else v
        P = points(o); pop = g('pop') > .5; pv = g('piv', 3); q = np.where(pop, np.hypot(pv[:, 0] - 90, pv[:, 1] + 97), np.hypot(P[:, 0] - 90, P[:, 1] + 97)) < 13; post = q & ~pop & (P[:, 2] > 23.6) & (np.hypot(P[:, 0] - 90, P[:, 1] + 97) > 2) & (o.get('kind') == 'piece')
        if post.any():                 # only whole things that stand higher than the terrace
            T = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', T); lab, _, _ = paperworld._islands(P, T.reshape(-1, 3), grow=-9.); hi = np.full(lab.max() + 1, -1e9); np.maximum.at(hi, lab, P[:, 2]); lo = -hi * 0 + 1e9; np.minimum.at(lo, lab, P[:, 2]); post &= (hi[lab] > 26.) & (lo[lab] > 22.5)
        else: post = np.zeros(len(P), bool)
        q = (q & pop) | post
        if not q.any(): continue
        w, late, wc = g('when'), g('late'), g('wc'); l2 = np.where(q, np.maximum(T0 + .22 - w, 0) + .1 * (P[:, 0] % 1), late); put(o, 'late', l2); put(o, 'wc', wc + np.where(q, l2 - late, 0))
        if post.any(): put(o, 'pop', np.where(post, 1., g('pop'))); print('posts', o.name, post.sum()); c0 = np.array([P[post, 0].mean(), P[post, 1].mean(), 24.]); put(o, 'piv', np.where(post[:, None], c0, pv)); put(o, 'hinge', np.where(post, 0., g('hinge')))
    F.flakes(1500, (66, 160), 74, lambda x, z: 0., size=.30, up=11., life=1.2, seed=5)
    keep = F.when; F.when = lambda x, z: T0 + .10 + .02 * np.hypot(x - 90, z - 100); F.flakes(420, (90, 100), 15, lambda x, z: L.y(x, z), size=.42, up=16., life=1.3, seed=7); F.when = keep
    pk = S.peaks(glint=False); pk.scale = (1, 1, .62); pk.visible_shadow = False; P = points(pk); F.rise(pk, skin=True, when=1.42 + np.hypot(P[:, 0] - 90, P[:, 1] + 100) / 2600 * .80 + .35 * (fbm(P[:, 0] / 420 + 30, P[:, 1] / 420 + 30, 3, 9) - .5)); skyfade(S, 'blank', lambda t: ss(2.1, .5, t), top=(.56, .56, .55), mid=(.86, .79, .69), sky=.84)
    R = np.random.default_rng(21); pl = []        # until then the horizon is folded paper
    for i in range(34): a = math.radians(-62 + 124 * (i + R.uniform(-.4, .4)) / 33 + 14); r = R.uniform(350, 820); q = r * R.uniform(.13, .20); pl.append((60 + math.sin(a) * r, 0, 190 - math.cos(a) * r, q, q * R.uniform(.62, .95)))
    for o in folded(S, pl, eye=(60, 190), seed=3): P = points(o); c0 = np.array([(p[0], -p[2]) for p in pl]); i = np.argmin(np.hypot(P[:, None, 0] - c0[None, :, 0], P[:, None, 1] - c0[None, :, 1]) / np.array([p[3] for p in pl]), 1) if len(P) < 60000 else np.zeros(len(P), int); F.sink(o, np.stack([c0[i, 0], 0 * P[:, 0], -c0[i, 1]], 1), dur=.30); put(o, 'when', 1.48 + .016 * i)
    S.clouds(az=(-80, 60), n=20, y=(200, 430), seed=6)
    def cam(t): e = np.array(c(t)); a = curve([(0, (60, 2.5, 172)), (.9, (68, 5., 150)), (1.7, (79, 17., 118)), (2.3, (87., 31., 98)), (2.9, (89.5, 37.2, 96)), (3.6, (90, 38.2, 96))], t); return dict(eye=e + wob(t * 1.6, .10), at=a, fov=curve([(0, 74.), (2.0, 68.), (3.6, 64.)], t), fstop=11, focus=30., roll=curve([(0, 5.), (1.3, -5.), (2.6, 1.5), (3.6, 0.)], t))
    S.cam(cam)
SHOT = {'h1': (h1, 'blank'), 'h2': (h2, 'dawn')}
if __name__ == '__main__': run(SHOT)
