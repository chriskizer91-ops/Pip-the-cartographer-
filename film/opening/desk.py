"""The desk: the pen, the Great Atlas, the ink bottle (a1 a2) and the same desk at the very end (j1 j2).
Game axes, but here the desk top is y = 0: x right, z toward us, north (-z) is the wall with the window."""
from filmkit import *; from actors import Actor; from sets import *
MAPS = W0 + '/maps/'; WORK = W0 + '/work/desk/'
SW, SH = .74, .893                                             # a sheet of the Atlas, metres (this is a big animal's desk)
GRID = {'blank': (0, 0), 'galecrest': (-1, 1), 'starwatch-peak': (0, 1), 'meridian-vault': (1, 1), 'amberfall': (-1, 2), 'bramblewick': (0, 2), 'lantern-deep': (1, 2), 'mirrormere': (-1, 3), 'windmill-rise': (0, 3), 'conch-cove-1': (1, 3)}
SIZE = {'windmill-rise': 168 / 220, 'conch-cove-1': 216 / 288, 'mirrormere': 248 / 252, 'amberfall': 320 / 384, 'lantern-deep': 248 / 252}
def spot(n): i, j = GRID[n]; r = np.random.default_rng(sum(map(ord, n))); return np.array([i * .845 + r.normal() * .012, 0, -1.38 + j * .80 + r.normal() * .012]), r.normal() * .035
# ------------------------------------------------------------------ stuff things are made of
def wood(S, key='oak', a=(.055, .022, .009), b=(.20, .092, .036), rough=.55, scale=1.):
    """planed old wood: grain along the plank, rings, dark pores; every plank its own tone (attribute rnd) and place (attribute loc)"""
    def f(N):
        p, r = N.attr('loc'), N.xyz(N.attr('rnd')); q = N.vmath('ADD', N.vmath('MULTIPLY', p, (1.1 * scale, 14 * scale, 14 * scale)), N.vmath('SCALE', N.attr('rnd'), Scale=37.)); w = N.noise(N.vmath('MULTIPLY', q, (.55, .16, .16)), 1., 3.); g = N.noise(q, 1.6, 6., .62); fine = N.noise(N.vmath('MULTIPLY', q, (1.4, 5, 5)), 2., 4., .7)
        ring = N.math('SINE', N.math('MULTIPLY', N.math('ADD', w, N.math('MULTIPLY', g, .20)), 46.)); k = N.math('ADD', N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', ring, .5), .5), .32), N.math('ADD', N.math('MULTIPLY', g, .55), N.math('MULTIPLY', fine, .22))); c = N.mix(N.step(.30, .95, k), a, b); c = N.mix(N.step(.40, .30, fine), c, tuple(np.array(a) * .35)); t = N.math('ADD', .62, N.math('MULTIPLY', r[0], .75)); c = N.mix(1., c, N.vec(t, N.math('MULTIPLY', t, .97), N.math('MULTIPLY', t, .92)), 'MULTIPLY')
        return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=N.math('ADD', rough - .12, N.math('MULTIPLY', g, .28)), Specular_IOR_Level=.38, Normal=N('ShaderNodeBump', 0, Strength=.35, Distance=.004, Height=k))
    return S.mat(('wood', key), f)
def stone(S):
    def f(N):
        p, r = N.attr('loc'), N.xyz(N.attr('rnd')); n = N.noise(N.vmath('ADD', p, N.vmath('SCALE', N.attr('rnd'), Scale=9.)), 7., 6., .62); c = N.mix(n, (.10, .085, .08), (.30, .26, .22)); t = N.math('ADD', .65, N.math('MULTIPLY', r[0], .6)); c = N.mix(1., c, N.vec(t, t, t), 'MULTIPLY'); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.9, Normal=N('ShaderNodeBump', 0, Strength=.5, Distance=.02, Height=n))
    return S.mat('stone', f)
def boxes(S, name, B_, mat, ch=.012, jit=.0, seed=0):
    """many boxes with broken edges in one mesh. B_: (centre, size, yaw, pitch, roll). The long side of `loc` is x"""
    R = np.random.default_rng(seed); P, T, L, D = [], [], [], []; n = 0
    c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], 'f8')
    from scipy.spatial import ConvexHull
    for q in B_:
        ctr, sz = np.array(q[0], 'f8'), np.array(q[1], 'f8'); a = list(q[2:]) + [0, 0, 0]; h = sz / 2; k = np.minimum(ch, h * .45); V = []
        for s_ in c:
            for ax in range(3): e = h - k; e[ax] = h[ax]; V.append(s_ * e)
        V = np.array(V); V = V + R.normal(0, 1, V.shape) * jit * np.minimum(h, .2); H = ConvexHull(V); F = H.simplices.copy(); nn = H.equations[:, :3]
        w = np.einsum('ij,ij->i', np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), nn) < 0; F[w] = F[w][:, ::-1]; ax = np.argsort(-sz); loc = V[:, ax]; M = TRS(ctr, a[0], a[1], a[2]); P.append(V @ M[:3, :3].T + ctr); T.append(F + n); L.append(loc); D.append(np.tile(R.random(3), (len(V), 1))); n += len(V)
    return S.mesh(name, np.concatenate(P), np.concatenate(T), [mat], attrs={'loc': np.concatenate(L), 'rnd': np.concatenate(D)})
def lathe(prof, n=12, jit=0., seed=0):
    """a turned thing with n flat sides; prof = (radius, height)"""
    R = np.random.default_rng(seed); a = np.arange(n) / n * 2 * np.pi; P = np.array([[r * np.cos(q) * (1 + R.normal() * jit), y, r * np.sin(q) * (1 + R.normal() * jit)] for r, y in prof for q in a]); T = []
    for j in range(len(prof) - 1):
        for i in range(n): p, q = j * n + i, j * n + (i + 1) % n; T += [[p, p + n, q], [q, p + n, q + n]]
    k = len(P); P = np.vstack([P, [[0, prof[-1][1], 0], [0, prof[0][1], 0]]]); m = (len(prof) - 1) * n
    for i in range(n): T += [[m + i, k, m + (i + 1) % n], [i, (i + 1) % n, k + 1]]
    return P, np.array(T)
def paper_mat(S, tex, emit=0., extra=None, tag=''):
    def f(N):
        c = N('ShaderNodeTexImage', 0, _image=S.img(tex), _interpolation='Cubic', Vector=N('ShaderNodeUVMap', 0)); p = N('ShaderNodeTexCoord').outputs['UV']
        if extra: c = extra(N, c)
        h = N.math('ADD', N.math('MULTIPLY', N.noise(p, 260., 4., .6), .5), N.math('MULTIPLY', N.noise(p, 9., 3., .5), 1.6)); back = N('ShaderNodeNewGeometry').outputs['Backfacing']; c = N.mix(back, c, (.52, .40, .22)); s_ = N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Roughness=.86, Specular_IOR_Level=.15, Normal=N('ShaderNodeBump', 0, Strength=.35, Distance=.0012, Height=h)); return N('ShaderNodeMixShader', 0, i0=.16, i1=s_, i2=N('ShaderNodeBsdfTranslucent', 0, Color=c))
    return S.mat(('paper', tex, tag), f)
def sheet(S, name, tex, pos, yaw, y0, w=SW, h=SH, curl=.05, seed=0, tag='', extra=None, n=36, wave=1.):
    """a sheet of parchment: not quite flat, corners that lift"""
    from scipy.interpolate import RegularGridInterpolator
    R = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, int(n * h / w))); g = R.normal(0, 1, (6, 6)); wv = RegularGridInterpolator((np.linspace(0, 1, 6),) * 2, g, method='cubic')(np.stack([v.ravel(), u.ravel()], 1)).reshape(u.shape); y = .0032 * wave * (wv - wv.min()) / 1.6; k = R.uniform(.25, 1., 4)
    for i, (a, b) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))): d = np.clip(1 - (abs(u - a) * w + abs(v - b) * h) / .20, 0, 1); y += curl * k[i] * d ** 2.1
    e = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h); rag = np.random.default_rng(seed + 9).normal(0, .0016, u.shape) * (e < 1e-6); P = np.stack([(u - .5) * w + rag, y + y0, (v - .5) * h + rag[::-1]], -1).reshape(-1, 3); i = np.arange(u.size).reshape(u.shape); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[:-1, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, 1:], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3)]); M = TRS((pos[0], 0, pos[2]), yaw); o = S.mesh(name, P @ M[:3, :3].T + M[:3, 3], T, [paper_mat(S, tex, tag=tag, extra=extra)], uv=np.stack([u.ravel(), 1 - v.ravel()], 1), smooth=True)
    o.modifiers.new('thick', 'SOLIDIFY').thickness = .0011; return o
def atlas(S, blank_extra=None, flat=False):
    out = {}
    for i, n in enumerate(['mirrormere', 'conch-cove-1', 'windmill-rise', 'amberfall', 'lantern-deep', 'bramblewick', 'galecrest', 'meridian-vault', 'starwatch-peak', 'blank'][::-1]):
        p, a = spot(n); q = SIZE.get(n, 3392 / 4096); w, h = (SH * q, SH) if q < SW / SH else (SW, SW / q); out[n] = sheet(S, n, MAPS + (n + '_full_2k.jpg' if n != 'blank' else ('last.jpg' if flat else 'last_2k.jpg')), p, a, .003 + .0042 * i, w, h, seed=i + 3, curl=.045 if n != 'blank' else .03, wave=0. if flat and n == 'blank' else 1., extra=blank_extra if n == 'blank' else None, tag='b' if n == 'blank' and blank_extra else '')
    return out
def flick(t, seed=0.): return 1 + .07 * math.sin(9.1 * t + seed) + .06 * math.sin(14.7 * t + 1.3 + seed) + .05 * math.sin(23.9 * t + seed * 2) - .10 * max(0, math.sin(2.3 * t + seed)) ** 6
def candle(S, p, h=.30, power=22., seed=0, f=None, r=.055, dish=True):
    """a fat candle, its flame and the light of it. f(t) = how much it burns"""
    f = f or (lambda t: 1.); p = np.array(p, 'f8'); prof = [(r * 1.12, 0), (r * 1.02, .02), (r, h * .5), (r * .98, h * .93), (r * 1.03, h * .985), (r * .84, h), (r * .55, h - .012)]; P, T = lathe(prof, 11, .035, seed); wax = S.mat('wax', lambda N: N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.86, .70, .46), Roughness=.42, Subsurface_Weight=.9, Subsurface_Radius=(.9, .42, .16), Subsurface_Scale=.045, Emission_Color=(1., .42, .10), Emission_Strength=N.math('MULTIPLY', N.step(h * .45 + p[1], h + p[1], N.xyz(N('ShaderNodeNewGeometry').outputs['Position'])[2]), .55))); S.mesh('candle', P + p, T, [wax]); R = np.random.default_rng(seed)
    for i in range(6):      # runs of wax
        a = R.random() * 6.28; L_ = R.uniform(.25, .8) * h; q = [(.004, -L_ - .012), (.0125, -L_), (.0105, -L_ + .02), (.007, -L_ * .5), (.009, 0), (.003, .006)]; V, F = lathe(q, 6); S.mesh('drip', V + p + [np.cos(a) * r * 1.0, h - .004, np.sin(a) * r * 1.0], F, [wax])
    if dish: V, F = lathe([(.10, 0), (.135, .012), (.155, .034), (.145, .036), (.10, .016)], 14); S.mesh('dish', V + p - [0, .001, 0], F, [S.plain((.60, .34, .10), rough=.32, metal=.95)]); 
    V, F = lathe([(.0035, -.01), (.003, .012), (.002, .022)], 5); S.mesh('wick', V + p + [0, h, 0], F, [S.plain((.02, .012, .008))])
    top = p + [0, h + .012, 0]; V, F = lathe([(.001, 0), (.0105, .010), (.0145, .024), (.0125, .042), (.0070, .066), (.0012, .094)], 9)
    def fl(N): z = N.xyz(N('ShaderNodeTexCoord').outputs['Object'])[2]; c = N.mix(N.step(.0, .022, z), (.20, .30, 1.), (1., .46, .10)); c = N.mix(N.step(.02, .07, z), c, (1., .62, .22)); return N('ShaderNodeEmission', 0, Color=c, Strength=N.math('ADD', 3., N.math('MULTIPLY', N.step(.006, .04, z), 15.)))
    o = S.mesh('flame', V, F, [S.mat('flame', fl, 0.)], smooth=False); o.visible_shadow = False; o.visible_diffuse = False
    S.move(o, lambda t: TRS(top, .4 * t, .05 * math.sin(3.1 * t + seed), .06 * math.sin(4.3 * t + 1 + seed), np.array([1., .94 + .55 * (flick(t, seed) - 1), 1.]) * max(1.25 * f(t) ** .35, .01))); S.lamp(lambda t: top + [.004 * math.sin(7 * t + seed), .045 + .004 * math.sin(11 * t), .004 * math.cos(8 * t)], (1., .50, .17), power, .022, lambda t: flick(t, seed) * f(t)); halo(S, lambda t: top + [0, .045, 0], .30, (1., .48, .14), .10 * f(.9)); return top
def room(S, moon=(-.42, .62, -.66), cold=1., shelf=True, desk=True):
    """a corner of a study in a stone tower: big plank desk against the wall, a window with the moon in it"""
    R = np.random.default_rng(5); W_ = wood(S); Wd = wood(S, 'dark', (.030, .013, .006), (.105, .050, .021)); zs = np.linspace(-2.02, 1.62, 9); B_ = []
    for i in range(8):                                          # the desk top, long planks
        x = -2.7
        while x < 2.7: L_ = R.uniform(1.6, 3.0); x1 = min(x + L_, 2.7); B_.append((((x + x1) / 2, -.045 + R.normal() * .0012, (zs[i] + zs[i + 1]) / 2), (x1 - x - .003, .09, .4495))); x = x1
    boxes(S, 'desk', B_, W_, .007, .004, 1); boxes(S, 'desk edge', [((0, -.16, 1.60), (5.4, .20, .05)), ((-2.72, -.05, -.2), (.06, .14, 3.66)), ((2.72, -.05, -.2), (.06, .14, 3.66)), ((0, .02, -2.03), (5.4, .13, .035))], Wd, .008)
    wx, wy0, wy1, zw = .62, .26, 1.75, -2.12; C = []; y = -.9; j = 0             # the stone wall, a round-headed window in it
    while y < 3.1:
        h = R.uniform(.20, .30); x = -4.2 + R.random() * .3
        while x < 4.2:
            w = R.uniform(.28, .62); cx, cy = x + w / 2, y + h / 2; ins = abs(cx) < wx + .16 + w * .32 and wy0 - .10 < cy < wy1 + .28
            if not ins: C.append(((cx, cy, zw - .17 + R.normal() * .018), (w - .014, h - .014, .34)))
            elif abs(cx) + w / 2 > wx + .16 and abs(cx) > wx * .6: s_ = np.sign(cx); e = abs(cx) + w / 2; a = wx + .13; C.append(((s_ * (a + e) / 2, cy, zw - .17), (max(e - a, .05), h - .014, .34)))
            x += w
        y += h
    boxes(S, 'wall', C, stone(S), .022, .05, 2); boxes(S, 'mortar', [((-2.75, 1.2, zw - .22), (3.95, 4.4, .1)), ((2.75, 1.2, zw - .22), (3.95, 4.4, .1)), ((0, -.4, zw - .22), (1.6, 1.24, .1)), ((0, 2.6, zw - .22), (1.6, 1.3, .1))], S.plain((.045, .036, .03)), .001)
    F = [((0, wy0 - .03, zw + .03), (2 * wx + .34, .07, .34)), ((-wx - .06, (wy0 + wy1) / 2, zw - .05), (.10, wy1 - wy0, .16)), ((wx + .06, (wy0 + wy1) / 2, zw - .05), (.10, wy1 - wy0, .16)), ((0, wy1 + .03, zw - .05), (2 * wx + .2, .10, .16))] + [((q, (wy0 + wy1) / 2, zw - .07), (.036, wy1 - wy0, .045)) for q in (-wx / 3, wx / 3)] + [((0, q, zw - .07), (2 * wx, .032, .040)) for q in np.linspace(wy0, wy1, 5)[1:-1]]; boxes(S, 'window', F, Wd, .007)
    boxes(S, 'room', [((-4.3, 1, .8), (.1, 6, 7)), ((4.3, 1, .8), (.1, 6, 7)), ((0, 3.15, .8), (9, .1, 7)), ((0, 1, 4.4), (9, 6, .1)), ((0, -1.0, .8), (9, .1, 7))], S.plain((.07, .045, .03)), .001); boxes(S, 'beams', [((x, 2.95, .8), (.22, .26, 6.8)) for x in (-2.6, 0, 2.6)], Wd, .02, .02)
    if shelf:                                                   # books and rolled papers against the wall, right and left
        books(S, 1.12, 2.62, 0., -1.88, 3); books(S, 1.0, 2.7, .62, -1.98, 4, .24); boxes(S, 'shelf', [((1.85, .585, -1.95), (1.75, .04, .30)), ((-1.95, .585, -1.95), (1.65, .04, .30)), ((1.05, .47, -1.98), (.05, .2, .22)), ((2.6, .47, -1.98), (.05, .2, .22)), ((-1.2, .47, -1.98), (.05, .2, .22)), ((-2.7, .47, -1.98), (.05, .2, .22))], Wd, .006); books(S, -2.72, -1.5, .62, -1.98, 7, .25); scrolls(S, (-1.95, 0, -1.80), 9)
    return moon
def books(S, x0, x1, y, z, seed=0, hmax=.34):
    R = np.random.default_rng(seed); x = x0; B_ = []; col = [(.16, .035, .025), (.05, .09, .06), (.11, .06, .025), (.035, .075, .085), (.19, .11, .04), (.09, .03, .05)]; P = {}
    while x < x1:
        w = R.uniform(.045, .10); h = R.uniform(.62, 1.) * hmax; d = R.uniform(.17, .23); k = R.integers(0, len(col)); lean = R.normal() * .02 + (.22 if R.random() < .08 else 0); c = (x + w / 2, y + h / 2 + abs(lean) * .02, z + R.normal() * .012); P.setdefault(k, []).append((c, (w - .004, h, d), 0, 0, lean)); P.setdefault('gold', []).append(((c[0], c[1] + h * .27, c[2] + .002), (w, .008, d + .002), 0, 0, 0)); P['gold'].append(((c[0], c[1] - h * .3, c[2] + .002), (w, .008, d + .002), 0, 0, 0)); x += w + (R.uniform(.05, .22) if R.random() < .09 else 0)
    for k, b in P.items(): boxes(S, f'books{k}', b, S.plain((.55, .33, .10), rough=.35, metal=.8) if k == 'gold' else S.plain(col[k], rough=.6), .004, .01, seed)
def scrolls(S, p, n=8, seed=2):
    R = np.random.default_rng(seed); m = S.plain((.60, .45, .24), rough=.85, leaf=.1); P, T = [], []; k = 0
    for i in range(n): r = R.uniform(.026, .042); L_ = R.uniform(.42, .62); V, F = lathe([(r * .5, .012), (r, 0), (r * .97, L_ / 2), (r, L_), (r * .45, L_ - .015)], 9, .03, i); row = 0 if i < 5 else 1 if i < 8 else 2; q = i if row == 0 else i - 5 if row == 1 else 0; V = V - [0, L_ / 2, 0]; a = np.pi / 2 + R.normal() * .02; V = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1); yw = R.normal() * .07; c, s_ = np.cos(yw), np.sin(yw); V = np.stack([V[:, 0] * c + V[:, 2] * s_, V[:, 1], -V[:, 0] * s_ + V[:, 2] * c], 1); P.append(V + np.array(p) + [(q - 2 + row * .5) * .083, .042 + row * .068, 0]); T.append(F[:, ::-1] + k); k += len(V)
    S.mesh('scrolls', np.concatenate(P), np.concatenate(T), [m])
# ------------------------------------------------------------------ the pen that no hand holds
QS = 1.35; NIB = np.array([-.010, -.105, .0])
def pen(S, path, scale=QS, tilt=.62, yaw=.9, name='pen', gain=1.18, emitk=.8, tint=None):
    """path(t) -> (nib point, extra lean, extra turn). The quill leans back like in a writing paw; a soft gold breath of light holds it"""
    def M(t): p, dl, dy = path(t); K = TRS((0, 0, 0), yaw + dy) @ TRS((0, 0, 0), 0, 0, -(tilt + dl)); K = K @ np.diag([scale, scale, scale, 1.]) @ TRS(-NIB); K[:3, 3] += np.array(p); return K
    return Actor(S, 'quill', 'idle', M, name=name, hide=('drop',), gain=gain, emitk=emitk, tint=tint, bump=.5, rough=.55)
def wet(S, clock=True, name='wet', dry=(.040, .018, .007), col=(.010, .006, .016), T0=.35, T1=2.6):
    """ink that glistens while it is fresh; `born` = the second each point was laid down"""
    def f(N):
        c = N('ShaderNodeValue'); c.name = 'clock'; age = N.math('SUBTRACT', c.outputs[0], N.attr('born', 'Fac')); k = N.step(T0, T1, age); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=N.mix(k, col, dry), Roughness=N.math('ADD', .045, N.math('MULTIPLY', k, .36)), Specular_IOR_Level=.8, Coat_Weight=N.math('SUBTRACT', 1., N.math('MULTIPLY', k, .85)), Coat_Roughness=.03, Normal=N('ShaderNodeBump', 0, Strength=.10, Distance=.0006, Height=N.noise(N('ShaderNodeNewGeometry').outputs['Position'], 420., 3.)))
    m = S.mat(('wet', name), f); S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t); return m
def bead(S, name, strokes, mat, h=.0016, low=.0005, soak=1.3, y=.004):
    """lines of standing ink. strokes: (points (n,2) x z, born seconds (n), width (n)). A point is nothing until it is born"""
    prof = np.array([[-1, 0], [-.72, .62], [-.25, .97], [.25, .97], [.72, .62], [1, 0]]); m = len(prof); C, W, BO, SD, T, FT = [], [], [], [], [], []; k = 0
    for p, b, w in strokes:
        p = np.asarray(p, 'f8'); n = len(p); w = np.broadcast_to(w, n).astype('f8').copy(); d = np.gradient(p, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; C.append(p); W.append(w); BO.append(np.broadcast_to(b, n)); SD.append(np.stack([-d[:, 1], d[:, 0]], 1)); i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1] + k; T.append(np.stack([i, i + 1, i + m], -1).reshape(-1, 3)); T.append(np.stack([i + 1, i + m + 1, i + m], -1).reshape(-1, 3)); k += n * m
        e = np.arange(n) / max(n - 1, 1); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.minimum(L, L[-1] - L) / np.maximum(w, 1e-6); W[-1] = w * np.sqrt(np.clip(q * 1.2, 0, 1))
    C, W, BO, SD, T = (np.concatenate(x) for x in (C, W, BO, SD, T)); 
    def f(t):
        age = t - BO; on = ss(0, .05, age); hh = (low + (h - low) * np.exp(-np.maximum(age, 0) / soak)) * on * np.clip(W / W.max() * 1.4, 0, 1); w = W * on * (.86 + .14 * ss(0, .5, age)); P = np.empty((len(C), m, 3)); P[..., 0] = C[:, None, 0] + SD[:, None, 0] * prof[None, :, 0] * w[:, None]; P[..., 2] = C[:, None, 1] + SD[:, None, 1] * prof[None, :, 0] * w[:, None]; P[..., 1] = y + prof[None, :, 1] * hh[:, None]; return P.reshape(-1, 3)
    o = deform(S, name, f, T, [mat], attrs={'born': np.repeat(BO, m)}, smooth=False); return o
def snake(keys, n=900):
    """a smooth line through points, evenly walked"""
    from scipy.interpolate import splprep, splev
    k = np.array(keys, 'f8'); tck, _ = splprep(k.T, s=0, k=3); q = np.stack(splev(np.linspace(0, 1, 6000), tck), 1); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.linspace(0, d[-1], n); return np.stack([np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])], 1), s
# ------------------------------------------------------------------ a1: the wet line
MW, MH = .64, .48                                               # the patch of paper in the macro shot, metres
COAST = [(-.34, -.015), (-.27, .012), (-.215, -.022), (-.165, .004), (-.125, .030), (-.088, .012), (-.055, -.020), (-.018, -.012), (.006, .020), (.042, .030), (.070, .004), (.105, -.016), (.145, .004), (.19, -.02), (.25, .01), (.33, -.03)]
def coast(): P, s = snake(COAST, 2600); r = np.random.default_rng(4); x = np.arange(len(P)); w = sum(a * np.sin(x / c + b) for a, b, c in ((.0011, 1, 23.), (.0008, 3, 9.7), (.0005, 5, 4.6))); d = np.gradient(P, axis=0); d /= np.hypot(*d.T)[:, None]; return P + np.stack([-d[:, 1], d[:, 0]], 1) * w[:, None], s
def macro_map():
    f = WORK + 'macro.jpg'
    if os.path.exists(f): return f
    import maps as M, cv2; w, h = 8192, 6144; S = M.Sheet(w, h, 12); u = S.u; r = S.r; P, s = coast(); px = lambda p: (np.asarray(p) / [MW, MH] + .5) * [w, h]; s0 = s[np.searchsorted(P[:, 0], -.125)]; Q = px(P); old = s <= s0 + .012; d = np.gradient(Q, axis=0); d /= np.hypot(*d.T)[:, None]; no = np.stack([-d[:, 1], d[:, 0]], 1)     # +no = toward us = water
    faint = np.zeros((h, w), 'u1'); S.line(Q[~old][::6], .9, wob=.6, on=faint); S.line(Q[s <= s0 + .002][::6], 4.6, wob=.4, vary=.6)
    for off, a, b in ((9.5, 1.1, 0), (19, .9, .02), (31, .75, .05)):
        q = (Q + no * off * u)[s < s0 - b - .012][::12]; ok = np.sin(np.arange(len(q)) * .16 + off) > -.75
        for i, j in M.runs(ok, 4): S.line(q[i:j], a, True, wob=.6, taper=.15)
    for i in np.where(s < s0 - .008)[0][::13]:
        if r.random() < .86: p = Q[i] - no[i] * 4.4 * u; S.line([p, p - no[i] * r.uniform(5, 15) * u + r.normal(0, 1.2, 2) * u], 1.15, taper=.9, wob=.2)
    A = np.stack([r.uniform(0, w, 900), r.uniform(0, h, 900)], 1); ci = np.searchsorted(P[:, 0], (A[:, 0] / w - .5) * MW).clip(0, len(P) - 1); dy = (A[:, 1] - Q[ci, 1]) / u; ok = (dy > 42) & (A[:, 0] < px((-.02, 0))[0] + r.normal(0, 60, len(A)) * u); A = A[ok]; A[:, 1] = np.round(A[:, 1] / (13 * u)) * 13 * u; S.fast(A, A + np.stack([r.uniform(10, 26, len(A)) * u, r.normal(0, .8, len(A)) * u], 1), 1.2, True)
    pl = [('pine', -.205, -.045, 62), ('oak', -.165, -.050, 66), ('pine', -.135, -.045, 58), ('oak', -.24, -.085, 60), ('birch', -.19, -.105, 60), ('pine', -.27, -.06, 58), ('windmill', -.085, -.075, 150), ('oak', -.13, -.105, 60), ('pine', -.155, -.082, 52), ('oak', -.29, -.12, 60), ('pine', -.16, -.15, 56), ('birch', -.265, -.17, 56), ('oak', -.018, -.075, 56), ('pine', .006, -.062, 60), ('pine', -.035, -.052, 58), ('oak', -.055, -.125, 54), ('pine', .025, -.082, 54), ('birch', -.01, -.112, 52), ('pine', .045, -.105, 50), ('oak', -.10, -.16, 52)]
    for a, x, z in ((250, .085, -.140), (210, -.02, -.165), (190, .16, -.165)): q = M.doodle(M.MTN, a * u, u); S.stamp(q, *px((x, z)))
    for k, x, z, H in sorted(pl, key=lambda q: q[2]): S.stamp(M.engrave(k, H * u, u * 1.25), *px((x, z)))
    ink, _ = M.finish(S, None); pap = M.paper(h // 2, w // 2, 33, .5); WS = M.Wash(h // 2, w // 2, 5); X = ink.copy(); g = cv2.resize(faint, (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype('f4') / 255 * .22 * (.5 + M.noise(h // 2, w // 2, 8, 3)); c = M.compose(pap, X, np.zeros((h // 2, w // 2, 4), 'u1')).astype('f4'); c = c * (1 - g[..., None]) + np.array([110, 92, 70]) * g[..., None]; cv2.imwrite(f, c[..., ::-1].astype('u1'), [1, 95]); return f
def a1(S):
    H = [h - S.start for h in (.85, 1.27, 1.49, 2.97)]; P, s = coast(); s0 = s[np.searchsorted(P[:, 0], -.125)]; K = [(-.55, 0.), (H[0], .062), (H[1], .098), (H[2], .118), (H[3], .222), (S.T + .5, .262)]
    def adv(t):                                                  # one stroke after another, each arrives on a pluck of the harp
        t = max(t, K[0][0])
        for (a, u), (b, v) in zip(K, K[1:]):
            if t <= b: x = (t - a) / (b - a); return u + (v - u) * (.22 * x + .78 * (x * x * (3 - 2 * x)))
        return K[-1][1]
    tt = np.linspace(-.55, S.T + .4, 4000); aa = np.array([adv(t) for t in tt]); q = (s >= s0 - .004) & (s <= s0 + aa[-1]); Pn, sn = P[q], s[q] - s0; born = np.interp(sn, aa, tt) ; born[sn <= 0] = -.6; v = np.gradient(aa, tt); slow = np.interp(born, tt, 1 / (1 + (v / .055) ** 2)); r = np.random.default_rng(1); wd = .00175 * (1 + .55 * slow + .10 * np.convolve(r.normal(0, 1, len(sn)), np.ones(24) / 24, 'same') * 3); tip = lambda t: np.array([np.interp(adv(t), s - s0, P[:, 0]), .0030, np.interp(adv(t), s - s0, P[:, 1])])
    sheet(S, 'page', macro_map(), (0, 0, 0), 0, .002, MW, MH, curl=.0, seed=2, n=50, wave=.0); boxes(S, 'desk', [((0, -.05, -.62 + i * .45), (3.4, .09, .446)) for i in range(-2, 5)], wood(S), .007, .004, 1)
    bead(S, 'line', [(Pn, born, wd)], wet(S, T0=.5, T1=3.4), h=.0021, low=.0007, soak=1.1, y=.0021); hold = lambda t: ss(.0, .8, t) ** 1.4
    pen(S, lambda t: (tip(t) + [0, .0005 * math.sin(9 * t), 0], .05 * math.sin(1.7 * t) + .06 * (adv(t) / .2 - .5), .10 * math.sin(1.1 * t + 1)), scale=.62, tilt=.62, yaw=-.55, gain=1.05, emitk=.25, tint=(1., .74, .50))
    candle(S, (-.20, .0, -.66), .20, 15., 0, hold); candle(S, (.62, 0, -.95), .13, 6.0, 4, hold, r=.05)
    S.area((.05, .42, -1.15), (0, .0, .0), .8, (1., .60, .28), 2.0); S.area((.75, .65, -.75), (.0, 0, 0), .5, (.42, .60, 1.), 1.5); S.area((.55, .28, .50), (0, .03, 0), .4, (1., .66, .36), 1.3)
    A = Actor(S, 'inkbottle', 'idle', lambda t: TRS((.235, .003, -.205), .6, 0, 0, .62), hide=('quill',), gain=1.1); boxes(S, 'wall', [((0, .5, -2.1), (6, 3, .1))], S.plain((.03, .018, .012)), .01)
    drift(S, 'dust', 60, ((-.25, .01, -.45), (.25, .20, .22)), vel=(.012, .006, .004), size=.0011, cols=((1., .62, .28),), swirl=.02, spin=1., shape='mote', glow=1.1, seed=4)
    def cam(t):
        n0, n1 = tip(.2), tip(3.2); k = mix(n0, n1, np.clip((t + .2) / 3.6, 0, 1)); e = glide((-.045, .088, .270), (-.002, .112, .315), t, S.T); return dict(eye=np.array([k[0], 0, 0]) + e + wob(t, .0012, 2), at=np.array([k[0] - .014, .010, -.012]) + wob(t, .0008, 5), fov=33, focus=tip(t) + [0, .002, 0], fstop=8.0, roll=-1.5)
    S.cam(cam, clip=(.005, 100))
# ------------------------------------------------------------------ a2: the great Atlas, the bottle
BOT = np.array([.74, .012, .02]); BS = 1.75
def bottle(S, tilt, shake=lambda t: 0., toward=(-.90, .42), pos=BOT):
    """tilt(t) = how far it has gone over (radians): always touches the table with its lowest corner"""
    from pipload import Model
    V = np.concatenate([p['tri'].reshape(-1, 3) for p in Model(MODELS + 'inkbottle').frame('idle', 0) if p['name'] == 'bottle']) * BS; d = np.array([toward[0], 0, toward[1]]); d /= np.linalg.norm(d); ax = np.array([d[2], 0, -d[0]])
    def M(t):
        a, s_ = tilt(t), shake(t); w = a + s_; R = np.array(Matrix.Rotation(w, 3, Vector(ax))); R2 = np.array(Matrix.Rotation(s_ * .7, 3, Vector(d))); Q = np.eye(4); Q[:3, :3] = R @ R2 @ TRS(yaw=.5)[:3, :3]; q = V @ Q[:3, :3].T; low = q[:, 1].min(); r = .105 * BS; k = np.clip(w / 1.2, 0, 1); piv = d * r * np.sign(w); off = piv - Q[:3, :3] @ TRS(yaw=.5)[:3, :3].T @ piv; Q[:3, 3] = pos + np.array([off[0], 0, off[2]]) + d * .10 * ss(1.0, 1.75, w) - [0, low, 0]; Q[:3, :3] *= BS; return Q
    A = Actor(S, 'inkbottle', 'idle', M, hide=('quill',), gain=1.15, rough=.30, bump=.2); return A, M
def props(S, lamp=True):
    Actor(S, 'spyglass', 'extend', lambda t: TRS((-1.62, .235, .55), .55, 0, 0, 1.15) @ TRS(pitch=math.pi / 2) if 0 else TRS((-1.62, .20, -.05), .0) @ TRS(yaw=1.05) @ TRS(roll=math.pi / 2 - .03, s=1.05), bump=.2, rough=.35)
    Actor(S, 'starCompass', 'idle', lambda t: TRS((1.78, .335, -.20), -.55, -.32, 0, 1.0), rough=.35); Actor(S, 'rolledmap', 'idle', lambda t: TRS((-1.78, .01, -.62), .75, 0, 0, 1.15)); Actor(S, 'mapcorner', 'idle', lambda t: TRS((1.72, .055, .62), -.35) @ TRS(pitch=-math.pi / 2 + .06, s=1.1)); Actor(S, 'tripod', 'idle', lambda t: TRS((-2.10, .0, -1.50), 2.6, 0, 0, .8), rough=.4)
    if lamp: Actor(S, 'glowcapLantern', 'idle', lambda t: TRS((1.72, 1.78, -1.30), .4 + .03 * math.sin(.9 * t), 0, .02 * math.sin(1.1 * t), 1.0), emitk=2.2); boxes(S, 'hook', [((1.72, 2.4, -1.30), (.012, 1.3, .012))], S.plain((.03, .02, .012), metal=.6, rough=.5), .001); S.lamp((1.72, 1.40, -1.28), (.25, 1., .72), 2.6, .08)
def night(S, moon=1.):
    room(S); S.sky('night', sun=(-.20, .62, -.74), suni=6.5 * moon, sunc=(.42, .60, 1.), size=1.2, haze0=40, hazed=900, hazez=-200, hazeh=260, sky=1.5); S.stars(1.); S.peaks(center=(0, 0, 0), base=-170, r0=240, r1=2600, high=470, glint=False, seed=8, n=300, m=36, low=(.03, .06, .05)); g = S.glint(S.peak + [0, 8, 0], 26, k=7.); beam(S, (-.28, 1.45, -2.05), (-.02, .02, -.55), .42, .66, (.34, .52, 1.), .085, 7); S.area((0, 1.2, -1.98), (0, .1, 0), 1.3, (.35, .52, 1.), 5.)
def a2(S):
    night(S); atlas(S); props(S); hit = 6.55 - S.start; t0 = hit - .62
    candle(S, (-1.02, .012, -1.42), .30, 34., 1); candle(S, (1.33, .0, -.62), .19, 26., 5, r=.065); candle(S, (-1.50, 0, .62), .34, 30., 8); S.area((-1.4, 2.7, 2.6), (0, 0, .2), 1.8, (1., .66, .40), 34.)
    star = np.array([.10, .05, -.42]); goal = np.array([.06, .034, -1.22])
    def path(t): k = ss(.0, 2.35, t); p = mix(star, goal, k); p[1] += .16 * math.sin(math.pi * min(k, 1)) ** 1.2 + .010 * math.sin(2.3 * t); tr = .004 * ss(2.4, 3.0, t); return p + [tr * math.sin(47 * t), 0, tr * math.sin(39 * t)], -.22 * math.sin(math.pi * k), .3 * (k - .5)
    pen(S, path, scale=1.7, tilt=.62, yaw=-.85)
    tilt = lambda t: 1.80 * min(((max(t - t0, 0)) / (hit - t0)) ** 2.4, 1.) - (.09 * math.sin((t - hit) * 26) * math.exp(-(t - hit) * 14) if t > hit else 0); amp = lambda t: .012 * ss(1.25, 1.9, t) + .055 * ss(1.8, t0, t) * (t < t0 + .2) * (1 - ss(t0, t0 + .2, t)); bottle(S, tilt, lambda t: amp(t) * math.sin(38 * t + 2 * math.sin(3 * t)))
    d = np.array([-.90, 0, .42]); d /= np.linalg.norm(d); neck = BOT + d * (.105 * BS + .29 * BS)
    V, F = ico(3); an = np.arctan2(V[:, 2], V[:, 0]); lump = 1 + .08 * np.sin(3 * an + 1) + .06 * np.sin(5 * an + 2.2) + .03 * np.sin(9 * an + .4)
    def spill(t):
        k = max(t - hit + .09, 0) / .31; a = .001 + .27 * k ** .7; w = .001 + .15 * k ** .8; X = V * lump[:, None]; sd = np.array([-d[2], 0, d[0]]); P = neck + d * (-.05 + a * .85) + X[:, :1] * d * a + X[:, 2:] * sd * w * (1 + .3 * X[:, :1]); P[:, 1] = BOT[1] + .004 + np.maximum(X[:, 1], -.1) * .016 * min(k * 3, 1); return P
    deform(S, 'spill', spill, F, [S.mat('ink', lambda N: N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.006, .004, .012), Roughness=.05, Specular_IOR_Level=.8, Coat_Weight=1.))], smooth=False)
    drift(S, 'dust', 160, ((-1.6, .05, -1.9), (1.4, 1.5, 1.4)), vel=(.03, .012, .02), size=.005, cols=((.5, .66, 1.), (1., .65, .35)), swirl=.06, spin=1., shape='mote', glow=.6, seed=4)
    foc = lambda t: mix(np.array([.05, .05, -1.1]), BOT + [0, .12, 0], ss(1.35, 2.25, t))
    S.cam(lambda t: dict(eye=curve([(-.6, (-.34, .70, .72)), (1.7, (-.10, 1.36, 2.35)), (S.T + .7, (.02, 1.48, 2.66))], t) + wob(t, .006, 1), at=curve([(-.6, (.0, .06, -1.20)), (1.7, (.06, .05, -.72)), (S.T + .7, (.12, .05, -.60))], t), fov=57, focus=foc(t), fstop=5.6 if 0 else 3.2, roll=.6), clip=(.02, 9000))
# ------------------------------------------------------------------ j1, j2: the last sheet
def j1(S):
    night(S, .9); atlas(S); props(S); bottle(S, lambda t: 0., pos=np.array([1.20, .010, -1.32])); candle(S, (-1.02, .012, -1.42), .13, 26., 1); candle(S, (1.58, .0, .72), .10, 26., 5, r=.065); candle(S, (-1.50, 0, .72), .22, 26., 8); S.area((.4, 2.95, .4), (0, 0, -.1), 2.4, (.56, .70, 1.), 46.); S.area((-1.6, 2.6, 2.6), (0, 0, .2), 1.6, (1., .68, .42), 34.)
    drift(S, 'dust', 200, ((-1.6, .05, -1.9), (1.4, 1.5, 1.4)), vel=(.02, .010, .012), size=.005, cols=((.5, .66, 1.), (1., .65, .35)), swirl=.05, spin=1., shape='mote', glow=.6, seed=4)
    S.cam(lambda t: dict(eye=curve([(-.7, (.40, 1.72, 2.02)), (S.T + .9, (.16, 1.36, .62))], t) + wob(t, .004, 1), at=curve([(-.7, (.04, .0, .42)), (S.T + .9, (.0, .0, -1.12))], t), fov=58, focus=curve([(-.7, (0, 0, .4)), (S.T + .9, (0, 0, -1.2))], t), fstop=5.), clip=(.02, 9000))
def j2(S):
    c, yaw = spot('blank'); hit = 149.41 - S.start; out = lambda t: 1 - ss(hit + .35, S.T - .12, t); night(S, .55); S.sun.data.angle = math.radians(4.5); atlas(S, flat=True); y0 = .0031; M = TRS((c[0], 0, c[2]), yaw); W = lambda p: (np.c_[np.asarray(p)[:, 0], np.zeros(len(p)), np.asarray(p)[:, 1]] @ M[:3, :3].T + M[:3, 3])[:, [0, 2]]
    P, s = snake([(.03, .335), (.055, .30), (.09, .255), (.095, .20), (.035, .14), (-.035, .08), (-.045, .01), (.01, -.05), (.055, -.11), (.05, -.17), (.045, -.215)], 1600); end = s[-1]; T0, T1 = .15, hit - .95; bt = lambda x: T0 + (T1 - T0) * (x / end) ** .92; st = []; x = .0; r = np.random.default_rng(2)
    while x < end - .012: L_ = .0185 + r.normal() * .0016; q = (s >= x) & (s <= min(x + L_, end)); st.append((W(P[q]), bt(s[q]), 0.0046 * (1 + .12 * r.normal()))); x += L_ + .0145
    a = P[-1]; tip = a + [0, -.052]; b0 = T1 + .02; ln = lambda p, q, t0, t1, w, bow=0.: (lambda u: (W(np.array(p) * (1 - u[:, None]) + np.array(q) * u[:, None] + np.stack([np.sin(u * np.pi) * bow, 0 * u], 1)), t0 + (t1 - t0) * u, w * (1.15 - .5 * u)))(np.linspace(0, 1, 40)); st += [ln(a + [0, .004], tip, b0, b0 + .20, .0050), ln(tip + [.001, -.003], tip + [-.026, .031], b0 + .26, b0 + .42, .0050, -.003), ln(tip + [-.001, -.003], tip + [.026, .030], b0 + .48, b0 + .64, .0050, .003)]
    bead(S, 'teal', st, wet(S, name='teal', col=(.003, .17, .15), dry=(.006, .22, .19), T0=.8, T1=4.), h=.0012, low=.0005, y=y0)
    drop_at = W(np.array([tip + [.012, -.072]]))[0]; V, F = ico(3); hgt = .62; tf = math.sqrt(2 * hgt / 9.8); n = np.random.default_rng(6); ph = n.random(6) * 6.28; ang = np.arctan2(V[:, 2], V[:, 0]); rim = 1 + .10 * np.sin(3 * ang + ph[0]) + .07 * np.sin(5 * ang + ph[1]) + .05 * np.sin(8 * ang + ph[2]) + .035 * np.sin(13 * ang + ph[3])
    def blot(t):
        a = t - hit
        if a < 0: y = y0 + .010 + max(hgt - .5 * 9.8 * (tf + a) ** 2 if a > -tf else hgt, 0); w = V * [.0095, .0125, .0095]; w = w if a > -tf else w * 0; w[:, 1] += np.where(V[:, 1] > 0, V[:, 1] ** 3 * .007, 0) * (a > -tf); return w + [drop_at[0], y, drop_at[1]]
        k = 1 - math.exp(-a * 7.); R = .011 + .026 * k + .010 * ss(.15, 1.4, a); h_ = .0085 * math.exp(-a * 5) + .0021; rr = 1 + (rim - 1) * (k + .6 * ss(.1, 1.4, a)); P_ = np.stack([V[:, 0] * R * rr, np.maximum(V[:, 1], 0) ** .55 * h_, V[:, 2] * R * rr], 1); return P_ + [drop_at[0], y0 - .001, drop_at[1]]
    ink = S.mat('ink', lambda N: N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.006, .004, .012), Roughness=.05, Specular_IOR_Level=.8, Coat_Weight=1.)); deform(S, 'drop', blot, F, [ink], smooth=False); V2, F2 = ico(1); an = n.random(11) * 6.28; far = n.uniform(.042, .085, 11); sz = n.uniform(.0010, .0032, 11)
    def specks(t):
        a = max(t - hit, 0); k = 1 - math.exp(-a * 22); y = [max(.028 * math.sin(min(a / .13, 1) * math.pi) * (.4 + sz[i] / .003), 0) for i in range(11)]; return np.concatenate([V2 * [sz[i], sz[i] * (.35 if a > .13 else .9), sz[i]] * (a > 0) + [drop_at[0] + math.cos(an[i]) * far[i] * k, y0 + y[i], drop_at[1] + math.sin(an[i]) * far[i] * k] for i in range(11)])
    deform(S, 'specks', specks, np.concatenate([F2 + i * len(V2) for i in range(11)]), [ink], smooth=True); candle(S, (-.86, .0, -1.62), .16, 30., 1, out); props(S, False)
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type in ('AREA', 'SUN')]:
        L = o.data; e = L.energy; [setattr(L, 'energy', e * out(fr / FPS)) or L.keyframe_insert('energy', frame=fr) for fr in range(-1, S.sc.frame_end + 2)]; linear(L)
    S.each(S.bg.inputs['Strength'], lambda t: S.k['sky'] * out(t))
    pt = lambda t: W(P[[int(np.clip(np.searchsorted(s, end * np.clip((t - T0) / (T1 - T0), 0, 1)), 0, 1599))]])[0]
    S.cam(lambda t: dict(eye=curve([(-.8, (-.16, .60, -.62)), (hit, (-.12, .58, -.99)), (S.T + .8, (-.115, .56, -1.01))], t) + wob(t, .0022, 3), at=curve([(-.8, (-.09, .0, -1.20)), (hit, (-.11, .0, -1.555)), (S.T + .8, (-.11, .0, -1.565))], t), fov=48, focus=mix(np.array([pt(t)[0], y0, pt(t)[1]]), np.array([drop_at[0], y0, drop_at[1]]), ss(T1, hit, t)), fstop=4.), clip=(.02, 9000))
SHOT = {'a1': (a1, 'cave'), 'a2': (a2, 'night'), 'j1': (j1, 'night'), 'j2': (j2, 'night')}
def _quick(f):                                                   # the sky here is a small window: no need to weigh all of it for every picture
    def g(S): f(S); c = S.sc.world.cycles; c.sampling_method = 'MANUAL'; c.sample_map_resolution = 64
    return g
SHOT = {k: (_quick(f), sky) for k, (f, sky) in SHOT.items()}
if __name__ == '__main__': run(SHOT)
