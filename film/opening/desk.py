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
# ------------------------------------------------------------------ the wet ink of a2, a3, j2: near black, hard facets that flow
def oil(S, rough=.05, key='oil'):
    """a black mirror: no colour of its own, violet only where a light lies on it"""
    def f(N): r = N.attr('facet', 'Fac'); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=N.mix(N.step(.3, 1., r), (.020, .010, .045), (.060, .026, .130)), Metallic=.7, Roughness=N.math('ADD', rough, N.math('MULTIPLY', r, .07)), Specular_IOR_Level=.6, Specular_Tint=(.62, .46, 1.), Coat_Weight=.28, Coat_Roughness=.03, Coat_IOR=1.45)
    return S.mat(('oil', key), f)
def only(S, light, objs, name):
    """this light falls on these things alone"""
    c = bpy.data.collections.new(name); [c.objects.link(o) for o in objs if o is not None]; light.light_linking.receiver_collection = c; return light
def spare(S, light, objs, name):
    """this light leaves these things out"""
    only(S, light, objs, name)
    for q in light.light_linking.receiver_collection.collection_objects: q.light_linking.link_state = 'EXCLUDE'
def strip(S, pos, at, sx, sy, col, power, objs, name, f=None):
    """a long narrow light seen only in the ink; pos may be a function of t: its glint slides"""
    p = pos if callable(pos) else (lambda t: pos); a = S.area(p(0), at, sx, col, power); a.data.shape = 'RECTANGLE'; a.data.size_y = sy; only(S, a, objs, name)
    if callable(pos) or f:
        for fr in range(-1, S.sc.frame_end + 2): t = fr / FPS; a.location = bv(p(t)); a.rotation_quaternion = Vector(bv(np.array(at) - p(t))).to_track_quat('-Z', 'Y'); a.data.energy = power * (f(t) if f else 1); [a.keyframe_insert(k, frame=fr) for k in ('location', 'rotation_quaternion')]; a.data.keyframe_insert('energy', frame=fr)
        linear(a); linear(a.data)
    return a
def splats(S, p0, v0, t0, size, g=3.6, floor=lambda x, z: 0 * x, name='splats', seed=2, mat=None, flat=.20, wide=1.75, lobe=1., smooth=False):
    """thrown drops: thin tears in the air, flat lobed beads once they lie"""
    import ink; p0, v0 = np.asarray(p0, 'f8'), np.asarray(v0, 'f8'); n = len(p0); t0, size = np.broadcast_to(t0, n), np.broadcast_to(size, n); r = np.random.default_rng(seed); V, F = ico(2); m = len(V); an = np.arctan2(V[:, 2], V[:, 0]); ph = r.uniform(0, 6.28, (n, 3, 1)); lob = 1 + lobe * (.15 * np.sin(3 * an + ph[:, 0]) + .11 * np.sin(5 * an + ph[:, 1]) + .06 * np.sin(8 * an + ph[:, 2])); T = (F[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 3); pos = lambda u: p0 + v0 * u[:, None] - np.array([0, .5 * g, 0]) * (u * u)[:, None]; hit = np.full(n, 99.)
    for a in np.arange(.01, S.T + 1, .01): q = pos(np.full(n, a)); hit = np.where((hit > 90) & (q[:, 1] < floor(q[:, 0], q[:, 2])) & (a > .04), a, hit)
    pe = pos(np.minimum(hit, 9)); ve = v0 * [1, 0, 1]; ve = ve / np.maximum(np.linalg.norm(ve, axis=1), .02)[:, None] * np.minimum(np.linalg.norm(ve, axis=1) * .9, .6)[:, None]
    def f(t):
        u = np.maximum(t - t0, 0); fly = np.minimum(u, hit); p = pos(fly); v = v0 - np.array([0, g, 0]) * fly[:, None]; sp = np.linalg.norm(v, axis=1); e = v / np.maximum(sp, 1e-6)[:, None]; L = 1 + np.minimum(sp * 1.1, 1.6); a = np.einsum('mk,nk->nm', V, e); W = (V[None] - a[..., None] * e[:, None]) * (.62 * (1 - .45 * np.clip(-a, 0, 1)))[..., None] + (a * (.7 * np.where(a < 0, L[:, None], 1)))[..., None] * e[:, None]
        k = np.clip((u - hit) / .10, 0, 1); k = k * (2 - k); D = V[None] * lob[..., None] * wide; D = D + np.einsum('nmk,nk->nm', D, ve)[..., None] * ve[:, None] * 1.6; D[..., 1] = np.sqrt(np.maximum(V[:, 1], 0)) * flat - .25 * (V[:, 1] < -.05); W = W * (1 - k)[:, None, None] + D * k[:, None, None]; p = p.copy(); y = floor(p[:, 0], p[:, 2]); p[:, 1] = np.where(u >= hit, y, np.maximum(p[:, 1], y)); on = ss(-.01, .05, t - t0) * (t >= t0) + 1e-5; return (W * (size * on)[:, None, None] + p[:, None]).reshape(-1, 3)
    return ink.facets(deform(S, name, f, T, [mat or oil(S)], smooth=smooth), seed)
def shade(S, p, r, k):
    """the soft round shadow under something that is coming down: r(t) metres, k(t) how dark"""
    def f(N): q = N.vmath('LENGTH', N.vmath('SUBTRACT', N('ShaderNodeUVMap', 0), (.5, .5, 0)), out=1); a = N('ShaderNodeValue'); a.name = 'dark'; return N('ShaderNodeMixShader', 0, i0=N.math('MULTIPLY', N.step(.5, .12, q), a.outputs[0]), i1=N('ShaderNodeBsdfTransparent', 0), i2=N('ShaderNodeBsdfDiffuse', 0, Color=(.004, .003, .008)))
    m = S.mat('shade', f); S.each(m.node_tree.nodes['dark'].outputs[0], k); o = S.mesh('shade', np.array([[-1, 0, -1], [-1, 0, 1], [1, 0, 1], [1, 0, -1]], 'f8'), np.array([[0, 1, 2], [0, 2, 3]]), [m], uv=np.array([[0, 0], [0, 1], [1, 1], [1, 0]])); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; S.move(o, lambda t: TRS(p, s=max(r(t), 1e-4))); return o
def crown(S, p, hit, r0=.014, r1=.037, h=.036, n=13, dur=.30, mat=None, seed=5):
    """the thin ring of points a drop throws up where it lands"""
    import ink; r = np.random.default_rng(seed); m = 4 * n; a = np.arange(m) / m * 6.2832; pk = np.tile([1., .62, .50, .62], n) * (1 + .22 * np.repeat(r.normal(0, 1, n), 4)); lev = np.array([0, .35, .7, 1., .7, .35, 0]); th = np.array([.0030, .0022, .0014, 0, -.0014, -.0022, -.0030]) * .8; p = np.array(p, 'f8')
    def f(t):
        u = (t - hit) / dur; on = 1. if 0 < u < 1 else 1e-4; u = np.clip(u, 0, 1); R = r0 + (r1 - r0) * (1 - (1 - u) ** 2.2); H_ = h * math.sin(math.pi * u ** .62) * on; y = lev[:, None] * H_ * pk; rr = (R * (.80 + .20 * u) + (lev[:, None] * pk) ** 1.6 * .012 * (.4 + u) * min(1., 2.6 * (1 - u)) + th[:, None]) * on; return np.stack([np.cos(a) * rr, y - .0004, np.sin(a) * rr], -1).reshape(-1, 3) + p
    i, j = np.arange(6)[:, None] * m + np.arange(m), np.arange(6)[:, None] * m + (np.arange(m) + 1) % m; return ink.facets(deform(S, 'crown', f, np.concatenate([np.stack([i, i + m, j], -1).reshape(-1, 3), np.stack([j, i + m, j + m], -1).reshape(-1, 3)]), [mat or oil(S)]), 3)
def conveyor(F0, F1, step, seed):
    """marks that ride on a moving stream: their places on its clock, unevenly spaced"""
    r = np.random.default_rng(seed); n = int((F1 - F0) / step) + 4; return F0 + np.cumsum(step * r.uniform(.55, 1.45, n)) - step
SPILL = dict(t0=6.44, beats=(7.61, 8.459, 9.312))
def pour(S, sheets, bm, d):
    """the spill itself, on the FILM's clock, so that a3 goes on exactly where a2 stops. sheets = the paper it lies on, bm(t) = the bottle"""
    import ink; from ink import noise, grow, blot; from mathutils.bvhtree import BVHTree; from scipy.ndimage import maximum_filter, gaussian_filter, map_coordinates
    B1 = np.array(SPILL['beats']); f0 = SPILL['t0']; up = np.array([0, 1., 0]); sd = np.array([-d[2], 0, d[0]]); mouth = lambda t: (bm(t) @ [0, .222, 0, 1])[:3]; axis = lambda t: (lambda a: a / np.linalg.norm(a))((bm(t) @ [0, 1., 0, 0])[:3]); M1 = mouth(9.); O = M1 + d * .09; O[1] = 0; P0 = M1 + d * .185; P0[1] = 0; ot = [oil(S)]
    P, T, k = [], [], 0
    for o in sheets: v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', f); P.append(v @ np.array(o.matrix_world.to_3x3()).T + np.array(o.location)); T.append(f.reshape(-1, 3) + k); k += len(v)
    bv_ = BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(T).tolist(), all_triangles=True); gx, gz = np.linspace(-1.6, 1.4, 160), np.linspace(-.9, 1.5, 128); GH = np.array([[(lambda r: r[0][2] if r[0] is not None else 0.)(bv_.ray_cast(Vector((x, -z, 1)), Vector((0, 0, -1)))) for x in gx] for z in gz]); GH = gaussian_filter(maximum_filter(np.maximum(GH, 0), 5), 1.3); hy = lambda x, z: map_coordinates(GH, [(np.asarray(z) - gz[0]) / (gz[1] - gz[0]), (np.asarray(x) - gx[0]) / (gx[1] - gx[0])], order=1, mode='nearest')
    # how far the tongues have run: every beat a new gush, and never quite still between them
    b1, b2, b3 = B1; run_ = lambda T_: curve([(f0, .0), (6.60, .15), (6.80, .33), (b1 - .30, .37), (b1 + .08, .44), (b2 - .28, .46), (b2 + .10, .54), (b3 - .26, .56), (b3 + .12, .69), (10.5, .80)], T_)
    def tongue(dirl, w0, w1, late, k, sd_):
        def f(x, z, T_): a, l = (x - O[0]) * d[0] + (z - O[2]) * d[2], (x - O[0]) * sd[0] + (z - O[2]) * sd[2]; r = run_(T_ - late) * k; w = w0 + w1 * max(r, 0) + .045 * noise(a / .16, sd_); return np.minimum(np.minimum(w - abs(l - dirl * a + .06 * noise(a / .24, sd_ + 6.)), (r - a - 6 * (l - dirl * a) ** 2) * .9), a + .02 + .42 * r - 1.2 * (T_ < f0 + .05))
        return f
    F0 = grow(blot((P0[0], P0[2]), lambda T_: -.04 + .085 * ss(f0 + .06, f0 + .14, T_) + .355 * max(run_(T_), 0) ** .8, .13, .16, 2.), tongue(.10, .05, .16, 0., 1., 3.), tongue(-.45, .035, .13, .12, .92, 13.), tongue(.66, .035, .13, .15, .84, 23.), tongue(-.12, .02, .10, .05, .95, 33.), k=.018); st = S.start
    # the skin travels: every facet comes up under the falling ink, is drawn out long, rides to the edge and rolls under it
    cell = .026; box = (P0[0] - 1.02, P0[0] + 1.02, P0[2] - 1.02, P0[2] + 1.02); Q, _ = ink.web(*box, cell, 4); rel = Q - P0[[0, 2]]; rho = np.hypot(*rel.T) + 1e-9; dr = rel / rho[:, None]; tt = np.linspace(f0 - 1, 11., 900); g_ = np.array([.17 * max(run_(x), 0) ** 2 + .020 * max(x - f0, 0) for x in tt]); G = lambda T_: np.interp(T_, tt, g_); Ge = G(st + S.T)
    rad = lambda t: np.sqrt(np.maximum(rho ** 2 + G(t + st) - Ge, 1e-8)); fold = .0055 * noise(rel[:, 0] / .15, rel[:, 1] / .15, 3., 2) + .0025 * noise(rel[:, 0] / .05, rel[:, 1] / .05, 8.)
    def follow(t): p = P0[[0, 2]] + dr * rad(t)[:, None]; return p[:, 0] - Q[:, 0], p[:, 1] - Q[:, 1]
    def bump(x, z, t):
        r = np.hypot(x - P0[0], z - P0[2]); b = (fold if len(r) == len(fold) else 0) * ss(.02, .12, r) - .008 * np.exp(-(r / .022) ** 2) + .010 * np.exp(-((r - .048) / .020) ** 2) * (1 + .3 * math.sin(23 * t))
        for q in (f0 + .10, *B1): b = b + (.0075 * np.sin(np.clip((r - .50 * (t + st - q)) * 40, -np.pi, np.pi)) * math.exp(-1.6 * (t + st - q)) if t + st > q else 0)
        return b
    F = ink.flood(S, lambda x, z, t: F0(x, z, t + st), box, cell, thick=.0125, rim=.024, ripple=.0, scale=.19, flow=.8, height=hy, bump=bump, follow=follow, seed=4, lipk=.45, sink=.07, mat=ot[0], snap=1.6); obs = [F.obj]
    # the falling ink: rings that ride down with it, long slanted facets between them
    rate = 3.5; m = 8; ck = lambda T_: rate * (T_ - f0) + .55 * sum(ss(b - .16, b + .10, T_) for b in B1); K = conveyor(ck(st) - 2.0, ck(st + S.T) + .6, .21, 7); n = len(K); r = np.random.default_rng(8); lumps = 1 + r.uniform(-.24, .24, (n, m)); wv = r.normal(0, 1, (n, 2)); fat = 1 + .16 * r.normal(0, 1, n)
    def stream(side, w0, slim, ph):
        def f(t):
            T_ = t + st; u = np.clip(ck(T_) - K, -.42, 1.12); m_, ax = mouth(t), axis(t); on = ss(f0 - .02, f0 + .05, T_); u = np.minimum(u, 1.12 * ss(f0, f0 + .16, T_)); y0 = float(hy(P0[:1], P0[2:])[0]) + .006; pul = sum(np.exp(-((T_ - b - (u - .75) * .26) / .085) ** 2) for b in B1); a = np.clip(u, 0, 2); dn = m_ - up * .020
            C = dn + d * (np.dot(P0 - dn, d) * a * (1 + .05 * pul))[:, None] - up * ((dn[1] - y0) * (.12 * a + .88 * a * a))[:, None] + ax * np.minimum(u, 0)[:, None] * .20 + sd * ((side * (.25 + 1.1 * a) + .010 * np.sin(5 * a - 7 * t + ph) * a) + .0035 * wv[:, 0] * a)[:, None]
            q = ss(-.05, .75, u); W = (mix(w0, w0 * slim, q) + .012 * ss(.86, 1.05, u)) * (1 + .42 * pul) * fat * on + 1e-5; H_ = W * mix(.58, .92, q); tg = np.gradient(C, axis=0) + d * 1e-6; tg = d * .25 + tg / np.maximum(np.linalg.norm(tg, axis=1), 1e-7)[:, None]; tg /= np.linalg.norm(tg, axis=1)[:, None]; no = np.cross(np.broadcast_to(sd, tg.shape), tg); no *= np.sign(no[:, 1:2] + 1e-9); w = np.arange(m) / m * 6.2832 + np.arange(n)[:, None] * .33
            return (C[:, None] + sd * (np.cos(w) * lumps * W[:, None])[..., None] + no[:, None] * (np.sin(w) * lumps * H_[:, None])[..., None]).reshape(-1, 3)
        i, j = np.arange(n - 1)[:, None] * m + np.arange(m), np.arange(n - 1)[:, None] * m + (np.arange(m) + 1) % m; return f, np.concatenate([np.stack([i, i + m, j], -1).reshape(-1, 3), np.stack([j, i + m, j + m], -1).reshape(-1, 3)])
    for i, a in enumerate(((0., .047, .50, 0.), (.026, .012, .55, 2.))): f, T = stream(*a); obs.append(ink.facets(deform(S, f'stream{i}', f, T, ot), 5 + i))
    a_ = np.arange(12) / 12 * 6.2832; dq = np.concatenate([[[0., 0.]], *[np.stack([np.cos(a_ + k * .26), np.sin(a_ + k * .26)], 1) * q_ for k, q_ in enumerate((.42, .75, 1.))]]); from scipy.spatial import Delaunay; dT = Delaunay(dq + 1e-7).simplices; dn_ = np.random.default_rng(4).normal(0, .0028, len(dq))
    def level(t): ax = axis(t); n2_ = np.cross(sd, ax); k_ = ss(f0 - .04, f0 + .04, t + st) + 1e-4; return mouth(t) - ax * (.016 + dn_ + .004 * np.sin(dq[:, 0] * 5 + 9 * t))[:, None] - up * .009 + (sd * dq[:, :1] + n2_ * dq[:, 1:]) * .067 * k_
    obs.append(ink.facets(deform(S, 'neck', level, np.concatenate([dT, dT[:, ::-1]]), ot), 9))                   # the neck is full of it
    # thin runners that shoot ahead of the pool over the paper; the pool swallows them later
    R = [(.02, .030, 0., .14, .013, 1), (.34, .020, .06, .11, .011, 2), (-.62, .0, .03, .13, .012, 3), (-.27, .0, .10, .10, .009, 4), (.85, -.02, .05, .12, .011, 5), (-1.0, .0, .02, .10, .011, 6), (.20, .015, .13, .16, .010, 7), (-.42, .01, .16, .15, .010, 8), (.58, 0., .12, .14, .012, 9)]; pr = np.array([[-1, -.35], [-.78, .55], [-.2, 1.], [.35, .9], [.85, .45], [1, -.35]])
    for dirl, off, late, ahead, w0, s_ in R:
        rr = np.random.default_rng(s_); reach = lambda T_, late=late, ahead=ahead, s_=s_: max(run_(T_ - late * .5), 0) * (1 - .05 * abs(s_ % 3 - 1)) + ahead * mix(.30 + .13 * (s_ % 3), 1., ss(6.85, 7.7, T_)) * (.35 + .65 * ss(.0, .16, max(run_(T_ - late), 0))) * (.62 + .38 * sum(ss(b - .05, b + .22, T_ - late) * ss(b + .85, b + .45, T_ - late) for b in (f0 + .1, *B1))) * (T_ > f0 + .1); rs = np.maximum.accumulate([reach(x) for x in tt]); L_ = lambda T_, rs=rs: float(np.interp(T_, tt, rs)); K2 = np.r_[0, .0015, .004, .008, .013, .019, .026, .026 + conveyor(.03, 1.5, .030, s_ + 30)][::-1]; n2 = len(K2); lu = 1 + rr.uniform(-.22, .22, (n2, len(pr))); wv2 = rr.uniform(0, 6.28, 2)
        def f(t, dirl=dirl, off=off, w0=w0, K2=K2, lu=lu, wv2=wv2, L_=L_, s_=s_):
            Lh = L_(t + st) * math.hypot(1, dirl) * .97; q = np.clip(Lh - K2, 0, Lh); dv = d + sd * dirl; dv = dv / np.linalg.norm(dv); per = np.cross(up, dv); wob_ = (.016 * np.sin(q / .062 + wv2[0]) + .010 * np.sin(q / .027 + wv2[1])) * ss(.05, .25, q); C = O + sd * off + dv * q[:, None] + per * wob_[:, None]; end = np.clip((Lh - q) / (1.4 * w0), 0, 1); W = w0 * (1 + .55 * np.exp(-((Lh - q - 1.3 * w0) / (1.6 * w0)) ** 2) - .22 * ss(.02, .14, Lh - q)) * np.sqrt(1 - (1 - end) ** 2) + 1e-6
            p = C[:, None] + per * (pr[:, 0] * lu * W[:, None])[..., None]; p[..., 1] = hy(p[..., 0], p[..., 2]) + .0012 + pr[:, 1] * lu * W[:, None] * .50; return p.reshape(-1, 3)
        mm = len(pr); i = np.arange(n2 - 1)[:, None] * mm + np.arange(mm - 1); T = np.concatenate([np.stack([i, i + 1, i + mm], -1).reshape(-1, 3), np.stack([i + 1, i + mm + 1, i + mm], -1).reshape(-1, 3)]); obs.append(ink.facets(deform(S, f'runner{s_}', f, T, ot), s_))
    # splashes on every beat, and small spatter all the time where the ink comes down
    A = [ink.spray(P0 + up * .035, 46 + 24 * (i > 0), .72 + .28 * (i > 0), .42 + .08 * (i > 0), .0085, b - .02 - st, d * .26, .05, .10, 5 + i) for i, b in enumerate((f0 + .13, *B1))]; q = np.random.default_rng(3); N_ = 90; a = q.uniform(0, 6.28, N_); A.append((P0 + up * .03 + 0 * a[:, None], np.stack([np.cos(a) * q.uniform(.10, .34, N_), q.uniform(.25, .55, N_), np.sin(a) * q.uniform(.10, .34, N_)], 1) + d * .08, q.uniform(f0 + .1, st + S.T, N_) - st, np.exp(q.normal(-5.55, .4, N_)))); obs.append(splats(S, *[np.concatenate(x) for x in zip(*A)], g=3.6, floor=lambda x, z: hy(x, z) + .0015, mat=ot[0])); return O, P0, hy, obs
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
    room(S); S.sky('night', sun=(-.20, .62, -.74), suni=6.5 * moon, sunc=(.42, .60, 1.), size=1.2, haze0=40, hazed=900, hazez=-200, hazeh=260, sky=1.5); S.stars(1.); S.peaks(center=(0, 0, 0), base=-170, r0=240, r1=2600, high=470, glint=False, seed=8, n=300, m=36, low=(.03, .06, .05)); g = S.glint(S.peak + [0, 8, 0], 26, k=7.); beam(S, (-.28, 1.45, -2.05), (-.02, .02, -.55), .42, .66, (.34, .52, 1.), .085, 7); S.window = S.area((0, 1.2, -1.98), (0, .1, 0), 1.3, (.35, .52, 1.), 5.)
def a2(S):
    night(S); sh = atlas(S); props(S); hit = 6.55 - S.start; t0 = hit - .62
    candle(S, (-1.02, .012, -1.42), .30, 34., 1); candle(S, (1.33, .0, -.62), .19, 26., 5, r=.065); candle(S, (-1.50, 0, .62), .34, 30., 8); S.area((-1.4, 2.7, 2.6), (0, 0, .2), 1.8, (1., .66, .40), 34.)
    star = np.array([.10, .05, -.42]); goal = np.array([.06, .034, -1.22])
    def path(t): k = ss(.0, 2.35, t); p = mix(star, goal, k); p[1] += .16 * math.sin(math.pi * min(k, 1)) ** 1.2 + .010 * math.sin(2.3 * t); tr = .004 * ss(2.4, 3.0, t); return p + [tr * math.sin(47 * t), 0, tr * math.sin(39 * t)], -.22 * math.sin(math.pi * k), .3 * (k - .5)
    pen(S, path, scale=1.7, tilt=.62, yaw=-.85)
    tilt = lambda t: 1.80 * min(((max(t - t0, 0)) / (hit - t0)) ** 2.4, 1.) - (.09 * math.sin((t - hit) * 26) * math.exp(-(t - hit) * 14) if t > hit else 0); amp = lambda t: .012 * ss(1.25, 1.9, t) + .055 * ss(1.8, t0, t) * (t < t0 + .2) * (1 - ss(t0, t0 + .2, t)); _, bm = bottle(S, tilt, lambda t: amp(t) * math.sin(38 * t + 2 * math.sin(3 * t)))
    d = np.array([-.90, 0, .42]); d /= np.linalg.norm(d); O, P0, hy, wets = pour(S, [sh[n] for n in ('amberfall', 'bramblewick', 'windmill-rise', 'mirrormere', 'starwatch-peak')], bm, d); spare(S, S.window, wets, 'not the ink'); up = np.array([0, 1., 0]); sd = np.array([-d[2], 0, d[0]])
    strip(S, O + d * .2 + np.array([.18, .72, -1.20]), O + d * .25, .75, .09, (.50, .30, 1.), 4.5, wets, 'glint'); strip(S, O + d * .1 - sd * .7 + up * .9, O + d * .2, .5, .16, (.46, .24, 1.), 4., wets, 'side')
    drift(S, 'dust', 160, ((-1.6, .05, -1.9), (1.4, 1.5, 1.4)), vel=(.03, .012, .02), size=.005, cols=((.5, .66, 1.), (1., .65, .35)), swirl=.06, spin=1., shape='mote', glow=.6, seed=4)
    foc = lambda t: mix(np.array([.05, .05, -1.1]), BOT + [0, .12, 0], ss(1.35, 2.25, t))
    S.cam(lambda t: dict(eye=curve([(-.6, (-.34, .70, .72)), (1.7, (-.10, 1.36, 2.35)), (S.T + .7, (.02, 1.48, 2.66))], t) + wob(t, .006, 1), at=curve([(-.6, (.0, .06, -1.20)), (1.7, (.06, .05, -.72)), (S.T + .7, (.12, .05, -.60))], t), fov=57, focus=foc(t), fstop=5.6 if 0 else 3.2, roll=.6), clip=(.02, 9000))
# ------------------------------------------------------------------ j1, j2: the last sheet
def j1(S):
    night(S, .9); atlas(S); props(S); bottle(S, lambda t: 0., pos=np.array([1.20, .010, -1.32])); candle(S, (-1.02, .012, -1.42), .13, 26., 1); candle(S, (1.58, .0, .72), .10, 26., 5, r=.065); candle(S, (-1.50, 0, .72), .22, 26., 8); S.area((.4, 2.95, .4), (0, 0, -.1), 2.4, (.56, .70, 1.), 46.); S.area((-1.6, 2.6, 2.6), (0, 0, .2), 1.6, (1., .68, .42), 34.)
    drift(S, 'dust', 200, ((-1.6, .05, -1.9), (1.4, 1.5, 1.4)), vel=(.02, .010, .012), size=.005, cols=((.5, .66, 1.), (1., .65, .35)), swirl=.05, spin=1., shape='mote', glow=.6, seed=4)
    S.cam(lambda t: dict(eye=curve([(-.7, (.40, 1.72, 2.02)), (S.T + .9, (.16, 1.36, .62))], t) + wob(t, .004, 1), at=curve([(-.7, (.04, .0, .42)), (S.T + .9, (.0, .0, -1.12))], t), fov=58, focus=curve([(-.7, (0, 0, .4)), (S.T + .9, (0, 0, -1.2))], t), fstop=5.), clip=(.02, 9000))
def j2(S):
    c, yaw = spot('blank'); hit = 149.41 - S.start; out = lambda t: 1 - ss(hit + .72, S.T - .08, t); night(S, .55); S.sun.data.angle = math.radians(4.5); atlas(S, flat=True); y0 = .0031; M = TRS((c[0], 0, c[2]), yaw); W = lambda p: (np.c_[np.asarray(p)[:, 0], np.zeros(len(p)), np.asarray(p)[:, 1]] @ M[:3, :3].T + M[:3, 3])[:, [0, 2]]
    P, s = snake([(x, .335 - (.335 - z) * .88) for x, z in ((.03, .335), (.055, .30), (.09, .255), (.095, .20), (.035, .14), (-.035, .08), (-.045, .01), (.01, -.05), (.055, -.11), (.05, -.17), (.045, -.215))], 1600); end = s[-1]; T0, T1 = .15, hit - .95; bt = lambda x: T0 + (T1 - T0) * (x / end) ** .92; st = []; x = .0; r = np.random.default_rng(2)
    while x < end - .012: L_ = .0185 + r.normal() * .0016; q = (s >= x) & (s <= min(x + L_, end)); st.append((W(P[q]), bt(s[q]), 0.0046 * (1 + .12 * r.normal()))); x += L_ + .0145
    a = P[-1]; tip = a + [0, -.052]; b0 = T1 + .02; ln = lambda p, q, t0, t1, w, bow=0.: (lambda u: (W(np.array(p) * (1 - u[:, None]) + np.array(q) * u[:, None] + np.stack([np.sin(u * np.pi) * bow, 0 * u], 1)), t0 + (t1 - t0) * u, w * (1.15 - .5 * u)))(np.linspace(0, 1, 40)); st += [ln(a + [0, .004], tip, b0, b0 + .20, .0050), ln(tip + [.001, -.003], tip + [-.026, .031], b0 + .26, b0 + .42, .0050, -.003), ln(tip + [-.001, -.003], tip + [.026, .030], b0 + .48, b0 + .64, .0050, .003)]
    bead(S, 'teal', st, wet(S, name='teal', col=(.003, .17, .15), dry=(.006, .22, .19), T0=.8, T1=4.), h=.0012, low=.0005, y=y0)
    # the last drop: its shadow tightens, it strikes on 149.41, lies round and wet, and its veins feel their way to the arrow
    dl = tip + [.012, -.118]; drop_at = W(np.array([dl]))[0]; at3 = np.array([drop_at[0], y0, drop_at[1]]); V, F = ico(4); hgt = .70; tf = math.sqrt(2 * hgt / 9.8); n = np.random.default_rng(6); ph = n.random(6) * 6.28; ang = np.arctan2(V[:, 2], V[:, 0]); rim = .050 * np.sin(3 * ang + ph[0]) + .060 * np.sin(5 * ang + ph[1]) + .055 * np.sin(8 * ang + ph[2]) + .035 * np.sin(13 * ang + ph[5]); black = S.mat('ink', lambda N: N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.0035, .0022, .0065), Roughness=.05, Specular_IOR_Level=.5, Coat_Weight=.4, Coat_Roughness=.02))
    shade(S, at3 + [0, .0004, 0], lambda t: .017 + .075 * ss(hit, hit - .42, t) ** 1.1, lambda t: .80 * ss(hit - .44, hit - .02, t) ** 1.5 * (t < hit + .06))
    def blot(t):
        a = t - hit
        if a < 0: y = .012 + (hgt - .5 * 9.8 * (tf + a) ** 2 if a > -tf else hgt); w = V * [.0120, .0150, .0120]; w[:, 1] += np.where(V[:, 1] > 0, V[:, 1] ** 3 * .010, 0); return w * (a > -tf) + at3 + [0, max(y, .012), 0]
        k = 1 - math.exp(-a * 15.); R = .014 + .024 * k + .0045 * ss(.1, 1.3, a); h_ = .0100 * math.exp(-a * 7) + .0046 - .0012 * ss(.3, 1.4, a) + .0022 * math.exp(-a * 7) * math.sin(a * 34); rr = 1 + rim * k + ss(.10, .95, a) * .50 * np.exp(-((ang - 1.66) / .115) ** 2); u = np.hypot(V[:, 0], V[:, 2]); up_ = V[:, 1] > -.02; q = np.where(up_, u, 1.); rr = 1 + (rr - 1) * q ** 3; return np.stack([V[:, 0] / np.maximum(u, 1e-6) * q * R * rr, np.where(up_, np.maximum(1 - q ** 2.1, 0) ** .70 * h_, -.0006), V[:, 2] / np.maximum(u, 1e-6) * q * R * rr], 1) + at3
    import ink; bl = ink.facets(deform(S, 'drop', blot, F, [black], smooth=True), 6); cr = crown(S, at3, hit - .004, mat=black); g_ = np.random.default_rng(9); N_ = 34; an = g_.uniform(0, 6.283, N_); v = g_.uniform(.12, .42, N_) * np.where(np.abs((an + 1.5708) % 6.2832 - 3.1416) < .65, .3, 1);      # (few fly toward the arrow)
    sp = splats(S, at3 + np.stack([np.cos(an) * .022, 0 * an + .014, np.sin(an) * .022], 1), np.stack([np.cos(an) * v, g_.uniform(.35, .80, N_), np.sin(an) * v], 1), hit + g_.uniform(.0, .10, N_), np.exp(g_.normal(-6.15, .42, N_)), g=5.5, floor=lambda x, z: 0 * x + y0 + .0003, mat=black, wide=1.55, flat=.42, lobe=.35, smooth=True)
    vs = []; va, vb = hit + .12, S.T - .22; goal = tip - dl; TW = [((-.004, .046), (-.012, .066), (.004, .084), (-.0110, .1130), .0024, 0., 1., 1.8), (None, (.004, .092), (.013, .098), (.0115, .1120), .0014, .62, 1., .3), (None, (-.013, .080), (-.027, .092), (-.0290, .1180), .0014, .42, .97, .3)]
    for i, (p0, p1, p2, p3, w, k0, k1, root) in enumerate(TW):      # one vein leaves the drop and forks, like a crack in ice, round the tip of the arrow; metres from the middle of the drop
        p0 = trunk[int(k0 * 109)] if p0 is None else p0; u = np.linspace(0, 1, 110)[:, None]; q = sum(c * np.array(z) for c, z in (((1 - u) ** 3, p0), (3 * u * (1 - u) ** 2, p1), (3 * u * u * (1 - u), p2), (u ** 3, p3))); e = np.gradient(q, axis=0); e /= np.hypot(*e.T)[:, None]; no = np.stack([-e[:, 1], e[:, 0]], 1); u = u[:, 0]; r_ = np.random.default_rng(20 + i); wg = sum(a * np.sin(u * f + r_.uniform(0, 6)) for a, f in ((.0016, 11.), (.0010, 23.), (.0005, 41.))) * ss(0, .2, u) * ss(1.02, .85, u); q = q + no * wg[:, None]; trunk = q if i == 0 else trunk; q = dl + q; bo = va + (vb - va) * (k0 + (k1 - k0) * (u + .035 * np.sin(u * 19 + i))); wd = w * (1.15 - .85 * u + root * np.exp(-(u / .07) ** 2)) * (1 + .15 * np.sin(u * 70 + i)); vs.append((W(q), bo, wd))
        for k_, sg in ((44, 1), (72, -1))[i > 0:]:      # a finer twig
            v_ = np.linspace(0, 1, 30)[:, None]; dv = e[k_] * .9 + no[k_] * sg * .7; tw = q[k_] + dv * v_ * .013 * (1.2 - u[k_]) + no[k_] * sg * .002 * np.sin(v_ * 5 + i); vs.append((W(tw), bo[k_] + .16 * v_[:, 0], w * .50 * (1.1 - .7 * v_[:, 0])))
    ve = bead(S, 'veins', vs, black, h=.0017, low=.0012, y=y0 + .0002); moon_ = strip(S, at3 + [-.030, .125, -.235], at3, .170, .013, (.80, .90, 1.), .34, [bl, cr, ve, sp], 'moonglint', lambda t: out(t) ** 2 * ss(hit + .20, hit + .42, t))
    candle(S, (-.86, .0, -1.62), .16, 30., 1, out); props(S, False)
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type in ('AREA', 'SUN') and o is not moon_]:
        L = o.data; e = L.energy; [setattr(L, 'energy', e * out(fr / FPS)) or L.keyframe_insert('energy', frame=fr) for fr in range(-1, S.sc.frame_end + 2)]; linear(L)
    S.each(S.bg.inputs['Strength'], lambda t: S.k['sky'] * out(t))
    pt = lambda t: W(P[[int(np.clip(np.searchsorted(s, end * np.clip((t - T0) / (T1 - T0), 0, 1)), 0, 1599))]])[0]
    S.cam(lambda t: dict(eye=curve([(-.8, (-.16, .60, -.62)), (hit - .15, (-.10, .575, -1.062)), (S.T + .8, (-.09, .54, -1.088))], t) + wob(t, .0022, 3), at=curve([(-.8, (-.09, .0, -1.20)), (hit - .15, (-.075, .0, -1.622)), (S.T + .8, (-.065, .0, -1.630))], t), fov=48, focus=mix(np.array([pt(t)[0], y0, pt(t)[1]]), at3, ss(T1, hit - .1, t)), fstop=4.), clip=(.02, 9000))
SHOT = {'a1': (a1, 'cave'), 'a2': (a2, 'night'), 'j1': (j1, 'night'), 'j2': (j2, 'night')}
def _quick(f):                                                   # the sky here is a small window: no need to weigh all of it for every picture
    def g(S): f(S); c = S.sc.world.cycles; c.sampling_method = 'MANUAL'; c.sample_map_resolution = 64
    return g
SHOT = {k: (_quick(f), sky) for k, (f, sky) in SHOT.items()}
if __name__ == '__main__': run(SHOT)
