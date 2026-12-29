"""a3: the bottle pours itself out over the Atlas.  a4: the ink runs over the drawn lands and stops at one small hill.
The drawn things of a4 are pen drawings by maps.py, cut out of paper and stood up on their own maps."""
from filmkit import *
from sets import *
from actors import Actor
import ink, os, cv2
from ink import flood, line, blot, grow, dry, drops, spray, tube, noise, lobes
CARDS = W0 + '/film/ink/'; MAPS = W0 + '/maps/'
# ------------------------------------------------------------------ paper things
def cutout(name, px=1100, u=3.6, border=9, seed=3):
    """a pen drawing cut out of paper: picture, and its outline as triangles (1 unit high, foot at 0, 0)"""
    f = f'{CARDS}card_{name}_{px}'
    if not os.path.exists(f + '.npz'):
        import maps; from scipy.spatial import Delaunay; os.makedirs(CARDS, exist_ok=True); k, sil, col, (fx, fy) = maps.engrave(name, px, u, seed); p = int(border * u * 1.5); pad = lambda a: cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT); k, sil, col = pad(k), pad(sil), pad(np.asarray(col)); h, w = k.shape; pp = maps.paper(h, w, seed=seed, edge=0, stains=False)
        a = cv2.GaussianBlur(sil, (0, 0), .8 * u)[..., None] / 255.; b = k[..., None] / 255.; c = pp * (1 - .56 * a) + pp / 255 * col.astype('f4') * 1.12 * .56 * a; c = c * (1 - b) + (maps.INK * .5 + maps.DARK * .5) * b; cv2.imwrite(f + '.png', np.clip(c, 0, 255).astype('u1')[..., ::-1]); big = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(border * u / 2) + 1,) * 2)); big = cv2.GaussianBlur(big, (0, 0), 1.5 * u) > 110; big = big.astype('u1'); nl, lab, st, _ = cv2.connectedComponentsWithStats(big); big = (lab == 1 + np.argmax(st[1:, 4])).astype('u1')      # only the thing itself, no loose bits
        P = [q[:, 0] for q in (cv2.approxPolyDP(c, 1.1 * u, True) for c in cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]) if len(q) > 3]; g = 26 * u; X, Y = np.meshgrid(np.arange(g / 2, w, g), np.arange(g / 2, h, g)); I = np.stack([X.ravel(), Y.ravel()], 1); d = cv2.distanceTransform(big, cv2.DIST_L2, 5); I = I[d[I[:, 1].astype(int), I[:, 0].astype(int)] > g * .45]; P = np.concatenate(P + [I]).astype('f8'); T = Delaunay(P).simplices; c = P[T].mean(1).astype(int); T = T[big[np.clip(c[:, 1], 0, h - 1), np.clip(c[:, 0], 0, w - 1)] > 0]; fy += p; fx += p; np.savez(f + '.npz', V=np.stack([(P[:, 0] - fx) / px, (fy - P[:, 1]) / px], 1), T=T, uv=np.stack([P[:, 0] / w, 1 - P[:, 1] / h], 1))
    z = np.load(f + '.npz'); return z['V'], z['T'], z['uv'], f + '.png'
def cards(S, name, places, state, leaf=.32, px=1100, u=3.6, gain=1.):
    """copies of one cut-out: places (n: x, z, height, yaw); state(i-arrays, t) -> (x, y, z, pitch) moves them"""
    V, T, uv, f = cutout(name, px, u); q = np.array(places, 'f8').reshape(-1, 4); n, m = len(q), len(V); r = np.random.default_rng(len(name)); bend = r.uniform(-.05, .05, n)[:, None]; W = V[None] * q[:, 2, None, None]; X, Y = W[..., 0], W[..., 1]; c, s = np.cos(q[:, 3])[:, None], np.sin(q[:, 3])[:, None]; Z = bend * X * X / q[:, 2, None]
    def g(t): x, y, z, p, cr = state(q, t); cp, sp = np.cos(p)[:, None], np.sin(p)[:, None]; k = cr[:, None]; zz = Z + k * .25 * np.sin(X * 9 / q[:, 2, None] + Y * 4 / q[:, 2, None]) * q[:, 2, None] * .3; Yy, Zz = Y * cp - zz * sp, Y * sp + zz * cp; return np.stack([X * c + Zz * s + x[:, None], Yy + y[:, None], -X * s + Zz * c + z[:, None]], -1).reshape(-1, 3)
    S._cn = getattr(S, '_cn', 0) + 1; return deform(S, f'card{S._cn} {name}', g, (T[None, :, ::-1] + (np.arange(n) * m)[:, None, None]).reshape(-1, 3), [S.paint(f, rough=.85, spec=.15, leaf=leaf, bump=.15, gain=gain * .92, sat=.86)], uv=np.tile(uv, (n, 1)))
def sheet(S, f, x0, x1, z0, z1, y, cell=4., seed=1, curl=1.5, gain=1., rough=.95):
    """a map lying on the desk, a little wavy, its edges lifted. z0 = its north edge"""
    nx, nz = int((x1 - x0) / cell), int((z1 - z0) / cell); a, b = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)); X, Z = x0 + a * (x1 - x0), z0 + b * (z1 - z0); e = np.minimum(np.minimum(a, 1 - a) * (x1 - x0), np.minimum(b, 1 - b) * (z1 - z0)); Y = y + curl * .35 * np.exp(-e / (4 * cell)) * (.6 + noise(X / (14 * cell), Z / (14 * cell), seed)); i = np.arange(X.size).reshape(X.shape); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); return S.mesh('map', P, T, [S.paint(f, rough=rough, spec=.0, bump=.12, gain=gain)], uv=np.stack([a, 1 - b], -1).reshape(-1, 2), smooth=True)
def spot(S, pos, at, col, power, angle, f=None, blend=.6, r=.5):
    L = bpy.data.lights.new('spot', 'SPOT'); L.color = col; L.energy = power; L.spot_size = math.radians(angle); L.spot_blend = blend; L.shadow_soft_size = r; o = bpy.data.objects.new('spot', L); S.root.objects.link(o); o.location = bv(pos); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(bv(np.array(at, 'f8') - np.array(pos, 'f8'))).to_track_quat('-Z', 'Y')
    if f:
        for fr in range(-1, S.sc.frame_end + 2): L.energy = power * float(f(fr / FPS)); L.keyframe_insert('energy', frame=fr)
        linear(L)
    return o
ROOM = dict(sunc=(1., .50, .19), size=2.2, top=(.012, .009, .014), mid=(.045, .026, .022), hor=(.24, .10, .040), glow=(1., .43, .13), glowk=1.5, haze=(.030, .018, .018), hazes=(.55, .22, .07), hazed=420, haze0=30, hazeh=200, sky=1.)
def flick(t, s=0.): return 1 + .07 * math.sin(11.3 * t + s) + .05 * math.sin(17.9 * t + 2 * s + 1) + .04 * math.sin(29 * t + s)
def candle(S, p, h=3.2, r=.62, k=1., f=None, power=260.):
    """wax, wick, flame and its light"""
    p = np.array(p, 'f8'); f = f or (lambda t: 1.); V, T = ink.web(0, 1, 0, 1, .09, 7); a = V[:, 0] * 2 * np.pi; seam = V[:, 0] > .999; a[seam] = 0; lump = 1 + .10 * noise(np.cos(a) * 2, V[:, 1] * 3, np.sin(a) * 2) + .10 * ss(.25, 0, V[:, 1]); top = h * (1 + .06 * noise(np.cos(a) * 1.4, 3., np.sin(a) * 1.4)); P = np.stack([np.cos(a) * r * lump, V[:, 1] * top, np.sin(a) * r * lump], 1); n = len(P); P = np.concatenate([P, [[0, h * .96, 0]]]); rim = np.where(V[:, 1] > .999)[0]; rim = rim[np.argsort(V[rim, 0])]; T = np.concatenate([T[:, ::-1], np.stack([rim[:-1], np.full(len(rim) - 1, n), rim[1:]], 1)]); wax = S.mat('wax', lambda N: N('ShaderNodeBsdfPrincipled', 0, Base_Color=(.80, .60, .34), Roughness=.45, Emission_Color=(1., .38, .08), Emission_Strength=N.math('MULTIPLY', N.step(0., 1., N.attr('hot', 'Fac')), .9)))
    S.mesh('candle', P + p, T, [wax], attrs={'hot': np.clip((P[:, 1] / h - .45) / .55, 0, 1) ** 1.6}); V, F = ico(2); q = V.copy(); y = (q[:, 1] + 1) / 2; w = np.sin(np.pi * np.clip(y, 0, 1) ** .62) * .30; q = np.stack([q[:, 0] / np.maximum(np.hypot(q[:, 0], q[:, 2]), 1e-6) * w, y * 1.55, q[:, 2] / np.maximum(np.hypot(q[:, 0], q[:, 2]), 1e-6) * w], 1) * r * 1.35; base = p + [0, h * .99, 0]; m = S.light_mat((1., .50, .14), 22.)
    def fl(t): u = q[:, 1:2] / (2.1 * r); return base + q * [1, .9 + .12 * flick(t), 1] * max(f(t), 1e-3) + u ** 2 * r * .34 * np.array([math.sin(5.1 * t) + .5 * math.sin(9.7 * t + 1), 0, math.cos(4.3 * t)])
    o = deform(S, 'flame', fl, F, [m]); o.visible_shadow = o.visible_diffuse = False; S.mesh('wick', np.array([[-.05, 0, 0], [.05, 0, 0], [.02, .34, .02]]) * r + base, np.array([[0, 1, 2]]), [S.plain((.02, .01, .01))]); S.lamp(lambda t: base + [0, r * 1.1, 0], (1., .52, .20), power, r * .45, lambda t: flick(t) * f(t)); return base + [0, r, 0]
# ================================================================== a3
def a3(S):
    """on the desk of a2: the same bottle where it fell; its ink runs west over the drawn island of Bramblewick"""
    import desk; from mathutils.bvhtree import BVHTree
    H = lambda x: x - S.start; b1, b2, b3 = H(7.61), H(8.459), H(9.312); desk.night(S, .8); sh = []
    for i, n in enumerate(['mirrormere', 'conch-cove-1', 'windmill-rise', 'amberfall', 'lantern-deep', 'bramblewick', 'galecrest', 'meridian-vault', 'starwatch-peak', 'blank'][::-1]):       # the ten sheets of a2, the near ones with their large pictures
        if n in ('blank', 'galecrest', 'starwatch-peak', 'meridian-vault'): continue
        p, a = desk.spot(n); q = desk.SIZE.get(n, 3392 / 4096); w, h = (desk.SH * q, desk.SH) if q < desk.SW / desk.SH else (desk.SW, desk.SW / q); sh.append(desk.sheet(S, n, MAPS + n + ('_full.jpg' if n in ('bramblewick', 'windmill-rise') else '_full_2k.jpg'), p, a, .003 + .0042 * i, w, h, seed=i + 3, curl=.045))
    desk.props(S, False); desk.BS = 1.75; BT, bm = desk.bottle(S, lambda t: 1.80 - .05 * math.exp(-5 * t) * math.sin(15 * t + 1), toward=(-.90, .42), pos=np.array([.74, .012, .02]))      # as in a2
    d = np.array([-.90, 0, .42]); d /= np.linalg.norm(d); sd = np.array([-d[2], 0, d[0]]); up = np.array([0, 1., 0]); mouth = lambda t: (bm(t) @ [0, .222, 0, 1])[:3]; O = mouth(0) + d * .09; O[1] = 0; at_ = lambda a, l=0., h=0.: O + d * a + sd * l + up * h
    P, T, k = [], [], 0                                                      # how high the paper lies, for the ink
    for o in sh: v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', f); P.append(v @ np.array(o.matrix_world.to_3x3()).T + np.array(o.location)); T.append(f.reshape(-1, 3) + k); k += len(v)
    bv_ = BVHTree.FromPolygons(np.concatenate(P).tolist(), np.concatenate(T).tolist(), all_triangles=True); gx, gz = np.linspace(-1.6, 1.4, 160), np.linspace(-.9, 1.5, 128); GH = np.array([[(lambda r: r[0][2] if r[0] is not None else 0.)(bv_.ray_cast(Vector((x, -z, 1)), Vector((0, 0, -1)))) for x in gx] for z in gz]); from scipy.ndimage import maximum_filter, gaussian_filter, map_coordinates; GH = gaussian_filter(maximum_filter(np.maximum(GH, 0), 2), 1.2)
    hy = lambda x, z: map_coordinates(GH, [(np.asarray(z) - gz[0]) / (gz[1] - gz[0]), (np.asarray(x) - gx[0]) / (gx[1] - gx[0])], order=1, mode='nearest')
    # the spill: a pool under the neck and three tongues that run at the lens, each beat a new gush
    run_ = lambda t: curve([(-.5, -.03), (.1, .06), (b1 - .30, .11), (b1 + .06, .22), (b2 - .28, .27), (b2 + .08, .40), (b3 - .26, .45), (b3 + .12, .62), (S.T + .3, .74)], t)
    def tongue(dirl, w0, w1, late, k, sd_):
        def f(x, z, t): a, l = (x - O[0]) * d[0] + (z - O[2]) * d[2], (x - O[0]) * sd[0] + (z - O[2]) * sd[2]; r = run_(t - late) * k; w = w0 + w1 * max(r, 0) + .055 * noise(a / .14, sd_); return np.minimum(w - abs(l - dirl * a + .06 * noise(a / .24, sd_ + 6.)), (r - a - 6 * (l - dirl * a) ** 2) * .9)
        return f
    F0 = grow(blot((O[0], O[2]), lambda t: .06 + .32 * max(run_(t), 0) ** .8, .30, .16, 2.), tongue(.10, .06, .16, 0., 1., 3.), tongue(-.45, .045, .13, .14, .92, 13.), tongue(.66, .045, .13, .18, .84, 23.), tongue(-.12, .03, .10, .06, .95, 33.), k=.018)
    def bump(x, z, t):
        r = np.hypot(x - O[0], z - O[2]); b = .024 * np.exp(-(r / .055) ** 2) * (1 + .2 * math.sin(11 * t))
        for q in (.0, b1, b2, b3):
            if t > q: b = b + .010 * np.sin(np.clip((r - .52 * (t - q)) * 42, -np.pi, np.pi)) * math.exp(-1.5 * (t - q))
        return b
    F = flood(S, F0, (-1.35, .95, -.62, 1.25), .021, thick=.021, rim=.034, ripple=.30, scale=.19, flow=.8, height=hy, bump=bump, seed=4, lipk=.8, sink=.07, mat=ink.ink_mat(S, 1., .08))
    n = 20; u = np.linspace(0, 1, n)
    def rope(t):
        m = mouth(t); y0 = hy([O[0]], [O[2]])[0] + .004; ins = m - d * .07 + up * .002; v = (u - .3).clip(0) / .7; C = np.where(u[:, None] < .3, mix(ins, m, u[:, None] / .3), m + d * v[:, None] ** .8 * .10 - up * v[:, None] ** 1.9 * (m[1] - y0)); w = .058 + .007 * np.sin(u * 9 - t * 15) + .034 * ss(.72, 1, u) + sum(.020 * np.exp(-((u - (t - b + .20) * 4.4) / .16) ** 2) for b in (b1, b2, b3)); return C, w
    tube(S, 'rope', rope, n, 9, lump=.16, mat=ink.ink_mat(S, 1., .08))
    A = [spray(O + [0, .035, 0], 60, .75, .42, .011, b - .02, d * .30, .05, .12, 5 + i) for i, b in enumerate((-.1, b1, b2, b3))]; drops(S, *[np.concatenate(x) for x in zip(*A)], g=3.6, floor=lambda x, z: hy(x, z) + .004, stretch=.9)
    S.lamp(at_(-1.0, -.42, .34), (1., .52, .19), 46., .035, lambda t: desk.flick(t, 3)); desk.candle(S, (1.33, 0, -.62), .19, 34., 5, r=.065); S.area(at_(.9, .9, .9), at_(.3), .6, (.45, .50, 1.), 2.6)
    drift(S, 'dust', 90, (tuple(O + [-1.2, .03, -.6]), tuple(O + [.8, .6, .7])), vel=(.02, .012, .012), size=.0035, cols=((1., .62, .3),), swirl=.05, spin=1., shape='mote', glow=.8, seed=4)
    q = S.area(at_(1.0, -.7, .85), at_(.55), .5, (1., .70, .42), 13.); q.visible_glossy = False
    eye = lambda t: at_(curve([(-.2, .86), (b1, .93), (b2, 1.06), (3.7, 1.36)], t), curve([(-.2, -.26), (3.7, .02)], t), curve([(-.2, .23), (1.6, .30), (3.7, .37)], t)); at = lambda t: at_(curve([(-.2, -.08), (b1, .0), (b2, .13), (3.7, .43)], t), curve([(-.2, .03), (3.7, .03)], t), curve([(-.2, .12), (b2, .055), (3.7, .01)], t)); foc = lambda t: at_(curve([(-.2, -.04), (b1, .10), (b2, .32), (3.7, .66)], t), 0, .04)
    S.cam(lambda t: dict(eye=eye(t) + wob(t, .0016), at=at(t), fov=curve([(0, 45), (3.4, 52)], t), focus=foc(t), fstop=3.4, roll=curve([(0, -3.), (3.4, 1.5)], t)), clip=(.01, 9000))
# ================================================================== a4
K4 = .75
def hill(S, c, y0):
    """the home hill, folded up out of its own map: the level's real heights as layers of paper"""
    from load_dump import Scene
    D = Scene(DUMP + 'windmill-rise'); G = D.arr(D.j['land']['G']).reshape(D.D, D.W).astype('f8'); return G, D.W, D.D
def a4(S):
    H = lambda x: x - S.start; T = S.T; out = lambda t: ss(3.0, 2.5, t); S.sky('night', **{**ROOM, 'sun': (.42, .40, -.86), 'suni': 8., 'sunc': (1., .60, .30), 'glowk': 1., 'hor': (.05, .022, .012), 'hazes': (.10, .042, .018), 'haze': (.012, .008, .012), 'mid': (.034, .028, .058), 'hazed': 480, 'haze0': 100})
    w = lambda k: k * K4; Zs = []; y = lambda k: .35 * k
    def lay(name, cx, south, k, tag=''): from PIL import Image; f = MAPS + name + '_full.jpg'; a, b = Image.open(f).size; wd = {'conch-cove-1': 168, 'mirrormere': 248, 'amberfall': 250, 'windmill-rise': 168}[name] * K4; dp = wd * b / a; sheet(S, f, cx - wd / 2, cx + wd / 2, south - dp, south, y(k), 3., k); return cx - wd / 2, south - dp, wd, dp
    lay('conch-cove-1', 6, 46, 1); lay('amberfall', 88, 30, 0); lay('lantern-deep' if 0 else 'amberfall', -120, 60, 0); lay('mirrormere', 26, -74, 2); R0 = lay('amberfall', -6, -222, 3); R = lay('windmill-rise', 0, -262, 4)
    S.mesh('desk', np.array([[-6000, -.3, -9000], [6000, -.3, -9000], [6000, -.3, 300], [-6000, -.3, 300]], 'f8'), np.array([[0, 2, 1], [0, 3, 2]]), [S.mat('table', lambda N: N('ShaderNodeBsdfDiffuse', 0, Color=(.030, .014, .008)))])
    # the hill
    G, gw, gd = hill(S, 0, 0); hc = np.array([91., 97.]); C = np.array([R[0] + hc[0] * K4, 0, R[1] + hc[1] * K4]); RH = 33.; base = 7.; X, Z = np.meshgrid(np.arange(hc[0] - 47, hc[0] + 48), np.arange(hc[1] - 47, hc[1] + 48)); hh = G[np.clip(Z.astype(int), 0, gd - 1), np.clip(X.astype(int), 0, gw - 1)]; rr = np.hypot(X - hc[0], Z - hc[1]) * K4; hh = np.where(rr < RH + 1, np.maximum(hh - base, 0) * K4 * 1.05, 0); hh = np.minimum(hh, 26); x, z = R[0] + X * K4, R[1] + Z * K4
    def Hy(a, b): i = np.clip(np.round((np.asarray(b) - z[0, 0]) / K4).astype(int), 0, 94); j = np.clip(np.round((np.asarray(a) - x[0, 0]) / K4).astype(int), 0, 94); return y(4) + hh[i, j]
    P, Q, U, M, n = [], [], [], [], 0                                                  # every square its own flat top, steps between them = cut edges of the layers
    for i in range(95):
        for j in range(95):
            if rr[i, j] > RH + 1 or hh[i, j] < .05: continue
            a, b, h, e = x[i, j], z[i, j], hh[i, j] + y(4) + .02, K4 / 2; uv = lambda p, q: ((p - R[0]) / R[2], 1 - (q - R[1]) / R[3]); c = [(a - e, h, b - e), (a - e, h, b + e), (a + e, h, b + e), (a + e, h, b - e)]; P += c; U += [uv(q_[0], q_[2]) for q_ in c]; Q += [[n, n + 1, n + 2], [n, n + 2, n + 3]]; M += [0, 0]; n += 4
            for di, dj, k0, k1 in ((1, 0, 1, 2), (-1, 0, 3, 0), (0, 1, 2, 3), (0, -1, 0, 1)):
                l = hh[min(max(i + di, 0), 94), min(max(j + dj, 0), 94)] + y(4)
                if l < h - .06: p0, p1 = c[k0], c[k1]; P += [p0, (p0[0], l, p0[2]), (p1[0], l, p1[2]), p1]; U += [(0, 0)] * 4; Q += [[n, n + 1, n + 2], [n, n + 2, n + 3]]; M += [1, 1]; n += 4
    def edge(N): q_ = N.xyz(N('ShaderNodeNewGeometry').outputs['Position']); f = N('ShaderNodeMath', 0, _operation='FRACT', i0=N.math('MULTIPLY', q_[2], 1.9)); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=N.mix(N.step(.0, .22, f), (.20, .115, .05), (.78, .60, .36)), Roughness=.9, Specular_IOR_Level=.1)
    S.mesh('hill', np.array(P), np.array(Q), [S.paint(MAPS + 'windmill-rise_full.jpg', rough=.85, spec=.1, bump=.1), S.mat('layers', edge)], uv=np.array(U), mi=M)
    # the camera's and the ink's way north
    go = lambda t: curve([(-.2, -8), (0., 0.), (.55, 30.), (1.1, 78.), (1.7, 152.), (2.2, 214.), (2.6, 246.), (3.0, 257.), (3.5, 262.)], t); hz = -C[2] - RH; ahead = lambda t: curve([(-.2, 40), (.6, 50), (1.6, 58), (2.2, 68), (2.52, 88), (2.78, 150.), (3.5, 190)], t); place = lambda t: go(t) + ahead(t)
    L = line((0, 0), (0, -1), place, 17., 17., 2.); gap = lambda t: RH + 2.5 + 1.2 * math.sin(3 * t); F0 = dry(L, (C[0], C[2]), gap, .05); pile = lambda x, z, t: 3.0 * np.exp(-((np.hypot(x - C[0], z - C[2]) - RH - 7) / 4.5) ** 2) * ss(2.35, 2.6, t) * ss(3.3, 2.9, t)
    slide = lambda t: (0., -min(go(t), 228.)); F = flood(S, F0, (-135, 135, -185, 22), 1.75, thick=2.8, rim=5.5, ripple=.50, scale=17, flow=1.1, follow=slide, height=lambda x, z: np.full_like(x, y(4) + .1), bump=pile, seed=6, lipk=.9, sink=3., mat=ink.ink_mat(S, .55, .11))
    # the drawn things, and when the ink reaches each of them
    def when(q):
        t = np.full(len(q), 99.)
        for a in np.arange(-.3, T + .4, .02)[::-1]: t = np.where(F0(q[:, 0], q[:, 1], a) > -1.5, a, t)
        return t
    memo = {}
    def state(q, t):
        k = q.tobytes()
        if k not in memo: memo[k] = (when(q), np.random.default_rng(len(q)).random((len(q), 2)))
        w_, r = memo[k]; u = t - w_; f = ss(0, .42, u) ** 1.3; sink = np.maximum(u - .10, 0) ** 1.6 * (3 + q[:, 2] * 1.3); lean = -.05 * ss(-.35, 0, u) + -1.35 * f; lean = lean + .035 * np.sin(t * 6 + r[:, 0] * 6.28); gy = np.where(np.hypot(q[:, 0] - C[0], q[:, 1] - C[2]) < RH, Hy(q[:, 0], q[:, 1]), y(3)); return q[:, 0], gy - np.minimum(sink, q[:, 2] * 1.5 + 6) + 1.2 * f * (u < .3), q[:, 1] - 18 * np.maximum(u, 0) * np.exp(-np.maximum(u, 0)), lean, f * r[:, 1]
    rg = np.random.default_rng(5); far = lambda n, x0, x1, z0, z1, h0, h1, gap=7.: np.array([(a if abs(a) > gap else np.sign(a + .01) * gap + a, b, h, rg.uniform(-.25, .25)) for a, b, h in zip(rg.uniform(x0, x1, n), rg.uniform(z0, z1, n), rg.uniform(h0, h1, n))])
    big = []; B1 = (-20., -209., 33., .15); AR = (13., -105., 24., -.1); TR = (17., -268., 46., -.12); big += [B1, AR, TR]
    clear = lambda q: q[np.all([np.hypot(q[:, 0] - b[0], (q[:, 1] - b[1]) * .7) > b[2] * .42 for b in big], 0) & (np.hypot(q[:, 0] - C[0], q[:, 1] - C[2]) > RH + 5)]
    cards(S, 'coconutpalm', clear(far(20, -62, 62, -92, 0, 9, 14)), state); cards(S, 'leaningpalm', clear(far(10, -60, 60, -92, 0, 8, 12)), state); cards(S, 'archbridge' if 0 else 'greatarch', [AR], state, px=1500, u=4.)
    cards(S, 'belfry', [B1], state, px=1500, u=4.); cards(S, 'willow', clear(far(9, -70, 80, -200, -110, 8, 12, 20)), state); cards(S, 'oak', clear(far(24, -80, 80, -215, -110, 6, 10, 10)), state); cards(S, 'pine', clear(far(34, -90, 90, -300, -220, 9, 17, 9)), state)
    cards(S, 'ambertree', [TR, (-46, -262, 36, .2), (66, -256, 38, .1)], state, px=1500, u=4.); cards(S, 'pine', clear(far(16, -80, 80, -300, -220, 7, 12, 10)), state); cards(S, 'oak', clear(far(34, -75, 75, -345, -285, 6, 10, 0)), state, px=1101)
    top = (C[0] - .5, C[2] + 1.5); cards(S, 'windmill', [(top[0], top[1], 19., .05)], state, px=1900, u=4.2); a = rg.uniform(0, 6.28, 26); q = rg.uniform(15, RH - 3, 26); tr = np.stack([C[0] + np.sin(a) * q, C[2] + np.cos(a) * q, rg.uniform(3.2, 5.2, 26), rg.uniform(-.3, .3, 26)], 1); tr = tr[~((abs(tr[:, 0] - top[0]) < 9) & (tr[:, 1] > top[1]))]; cards(S, 'oak', tr, state, px=1102)
    # spray flung up along the running front, and where it breaks over the big ones
    A = []; r = np.random.default_rng(9); N_ = 900; t0 = np.sort(r.uniform(0, 2.5, N_)); xx = r.normal(0, 34, N_); xx = np.where((t0 > 1.72) & (abs(xx) < RH + 9), np.sign(xx) * (RH + 9 + abs(xx) * .5), xx); v = np.array([(place(t + .02) - place(t - .02)) / .04 for t in t0]); zz = -np.array([place(t) for t in t0]) - 4 + r.uniform(-3, 9, N_); A.append((np.stack([xx, np.full(N_, 2.5), zz], 1), np.stack([r.normal(0, 3, N_), r.uniform(5, 15, N_), -np.minimum(v, 190) * r.uniform(.75, 1.12, N_)], 1), t0, np.exp(r.normal(-1.15, .45, N_)) * .62))
    for i, b in enumerate(big): tb = when(np.array([b]))[0]; print('hit', i, tb + S.start); A.append(spray((b[0], 3, b[1]), 150, 26, 11, .8, tb, (0, 0, -60 if i < 2 else -6), 6., .22, 30 + i))
    a = r.uniform(-1.9, 1.9, 150); A.append((np.stack([C[0] + np.sin(a) * (RH + 3), np.full(150, 3.), C[2] + np.cos(a) * (RH + 3)], 1), np.stack([np.sin(a) * 3, r.uniform(6, 15, 150), np.cos(a) * 3], 1), 2.48 + .16 * abs(a) + r.random(150) * .1, np.exp(r.normal(-1.1, .5, 150))))
    drops(S, *[np.concatenate(k) for k in zip(*A)], g=26., stay=False, stretch=.03, name='spray')
    # light: the candle far ahead dies as the ink closes round the hill; the last of it falls on the mill
    hc3 = np.array([C[0], 14., C[2]]); flame = hc3 + np.array([70, 34, -250]); f2 = bpy.data.lights.new('fill', 'SUN'); f2.color = (.62, .60, 1.); f2.energy = .8; f2.angle = .6; f2.use_shadow = False; fo = bpy.data.objects.new('fill', f2); S.root.objects.link(fo); fo.rotation_mode = 'QUATERNION'; fo.rotation_quaternion = Vector(bv((-.5, .6, .75))).to_track_quat('Z', 'Y')
    for fr in range(-1, S.sc.frame_end + 2): f2.energy = .8 * ss(3.26, 2.85, fr / FPS); f2.keyframe_insert('energy', frame=fr)
    linear(f2)
    e0 = S.sun.data.energy
    for fr in range(-1, S.sc.frame_end + 2): S.sun.data.energy = e0 * (.0 + 1. * out(fr / FPS)) * flick(fr / FPS); S.sun.data.keyframe_insert('energy', frame=fr); S.bg.inputs['Strength'].default_value = 1. * out(fr / FPS); S.bg.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    linear(S.sun.data); linear(S.bg.id_data)
    for n_ in [n_ for mt in S.mats.values() for n_ in mt.node_tree.nodes if n_.type == 'EMISSION' and mt.name.startswith('light')]:
        k0 = n_.inputs['Strength'].links
        if not k0: v0 = n_.inputs['Strength'].default_value; S.each(n_.inputs['Strength'], lambda t: v0 * out(t))
    for k_ in ('b', 'a'):
        v0 = [S.f[k_].inputs[i].default_value for i in range(3)]
        for i in range(3): S.each(S.f[k_].inputs[i], lambda t, i=i: v0[i] * out(t))
    end = lambda t: ss(2.35, 2.85, t) * ss(3.27, 3.02, t); spot(S, C + [-34, 62, 62], (top[0], 17, top[1]), (1., .72, .40), 420000, 34, end, .7, 2.); spot(S, C + [46, 40, -40], (top[0], 18, top[1]), (1., .50, .20), 260000, 40, end, .8, 2.)
    eye = lambda t: np.array([curve([(0, 5.), (.6, 2.), (1.1, 1.5), (1.65, 3.5), (2.2, -2.), (3.4, 0.)], t), curve([(0, 20.), (.6, 23.), (1.6, 29.), (2.2, 35.), (2.9, 34.), (3.5, 29.)], t), -go(t)])
    at = lambda t: mix(np.array([curve([(0, -3.), (1., 2.), (1.7, -3.), (2.3, 1.)], t), curve([(0, 5.), (.8, 4.), (1.5, 8.), (2.3, 6.)], t), -go(t) - 62]), np.array([C[0], 14., C[2]]), ss(1.75, 2.5, t))
    S.cam(lambda t: dict(eye=eye(t) + wob(t * 2.2, .22) * (1 - ss(2.3, 2.9, t)), at=at(t), fov=curve([(0, 60), (1.8, 76), (2.5, 66), (3.4, 50)], t), focus=curve([(0, 38), (1.8, 60), (2.7, 82)], t), fstop=.30, roll=curve([(0, 3.), (.7, -2.5), (1.4, 3.5), (2.1, -2.), (2.8, 0.)], t)))
SHOT = {'a3': (a3, 'night'), 'a4': (a4, 'night')}
if __name__ == '__main__': run(SHOT)
