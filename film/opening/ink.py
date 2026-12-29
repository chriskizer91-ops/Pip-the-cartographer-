"""The living ink: black-violet, wet, hard facets, violet and cold blue glints. No face, no eyes, no glowing core.

Everything is in game coordinates and shot seconds. f(t) arguments may also be plain numbers. Everything moves by point caches
(sets.deform), so motion blur is right. Rounded sizes in brackets are good starting values. Test pictures: python ink.py wave --still 1

  ink_mat(S, gain=1)                the ink itself (black mirror, violet and blue facets). gold_mat(S) = the gold flakes.
  flood(S, front, box, cell, thick=.., height=.., follow=.., bump=..)   a thick sheet with a rounded, fingered edge
        front(x, z, t) -> metres INSIDE the ink (negative outside). Ready made:
            line(p0, dirn, place, amp, width)   a front running along dirn; place(t) = metres from p0
            blot(center, radius, amp, width)    a growing spill; radius(t)
            grow(a, b, ...)                     the larger of several fronts;   dry(front, center, r) keeps a round island free
        box (x0,x1,z0,z1), cell = facet size; height(x,z) = the ground (0); follow(t) -> (dx, dz) the sheet travels with the ink
        returns F: F.at(x, z, t) = metres inside, F.y(x, z, t) = height of the ink's surface there (None-free), F.obj
  wave(S, origin, dirn, width, height, place, curl, ...)    a tidal wave. origin = middle of its foot at place 0, dirn = where it goes
        claws 1 .. 2 = how long its hanging points are, uneven 1 .. 1.5 = how mountainous the crest, lean 0 .. .2, cell = facet size (height / 22). Good: cell 1.5-2 for a 40 m wave
        height(t) metres, place(t) metres along dirn, curl(t) 0 a black hill .. 1 a hanging claw, bend = sides come forward (m), boil = speed of its skin
        burst=(time, (x,y,z), speed): from that time, spreading from that point at `speed` m/s, every facet breaks off, turns to gold and flies up
        returns W: W.foot(t) = metres along dirn of the foot, W.edge(t) = where its thin toe is, W.crest(u, t) = point (x,y,z) of the hanging lip,
        u metres to the side (+ = to the right seen from the wave), W.top(u, t) = highest point, W.p(u, v, t) any point of the skin (v 0 toe .. LIP .. 1 back)
  glints(S, W, t, side)             a cold and a violet soft light that make the wave's face readable when the sun is behind it
  tendrils(S, arms, ...)            arms of ink. each arm = dict(root=(x,y,z), target=(x,y,z), hit=t, rise=t0, r=radius, lift=height, side=.., cut=(t, .55), after='hold'|'sink'|'recoil')
        it rises from `rise`, draws back .3 s before `hit`, arrives exactly on `hit`. root/target may be f(t). cut: at time t the part beyond that fraction flies off and breaks into drops
        returns A: A.tip(i, t), A.at(i, q, t) = point at fraction q of arm i
  drops(S, p0, v0, t0, size, ...)   flung drops: arrays; they stretch as they fly, fall with g, and lie down as flat beads on `floor`.  spray(...) makes the arrays for a splash
  floaters(S, box, n, size)         drops that hang and turn in the air
  burst(S, P, T, t0, center, speed) any triangles (n,3 points or f(t)) of ink breaking into gold flakes that fly up;  puff(S, p, t0) = a small burst at a point
  tube(S, name, f, n, m)            a hose of ink: f(t) -> (centres (n,3), radii (n))
"""
from filmkit import *
from sets import *
import sets, numba as nb
from scipy.spatial import Delaunay
LIP = .52                              # where on the wave's skin (v) the hanging lip is
def _f(v): return v if callable(v) else (lambda t: v)
def unit(v): v = np.asarray(v, 'f8'); return v / max(np.linalg.norm(v), 1e-9)
_P = np.random.default_rng(11).permutation(256); _P = np.concatenate([_P, _P]).astype('i4'); _G = np.random.default_rng(12).normal(size=(256, 3)); _G /= np.linalg.norm(_G, axis=1)[:, None]
@nb.njit(cache=True, fastmath=True)
def _n3(x, y, z, P, G):
    out = np.empty(x.shape[0])
    for i in range(x.shape[0]):
        X, Y, Z = np.floor(x[i]), np.floor(y[i]), np.floor(z[i]); a, b, c = x[i] - X, y[i] - Y, z[i] - Z; xi, yi, zi = int(X) & 255, int(Y) & 255, int(Z) & 255
        u, v, w = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10), c * c * c * (c * (c * 6 - 15) + 10); r = 0.
        for dx in range(2):
            for dy in range(2):
                for dz in range(2):
                    g = G[P[P[P[(xi + dx) & 255] + ((yi + dy) & 255)] + ((zi + dz) & 255)]]
                    r += (u if dx else 1 - u) * (v if dy else 1 - v) * (w if dz else 1 - w) * (g[0] * (a - dx) + g[1] * (b - dy) + g[2] * (c - dz))
        out[i] = r * 1.6
    return out
def noise(x, y=0., z=0., o=1, gain=.5):
    """smooth noise about -1..1"""
    x, y, z = np.broadcast_arrays(np.asarray(x, 'f8'), np.asarray(y, 'f8'), np.asarray(z, 'f8')); s = x.shape; x, y, z = (np.ascontiguousarray(q).ravel() for q in (x, y, z)); r = 0; a = 1.
    for k in range(o): r = r + a * _n3(x * 2 ** k + 31.7 * k, y * 2 ** k + 11.3 * k, z * 2 ** k + 5.1 * k, _P, _G); a *= gain
    return r.reshape(s)
def ridge(*a, **k): return 1 - np.abs(noise(*a, **k)) * 1.6
def lobes(*a, **k): """round tongues with sharp bays between them, 0..1"""; return np.sqrt(np.abs(noise(*a, **k)) + .002) * 1.25
# ------------------------------------------------------------------ materials
def ink_mat(S, gain=1., rough=.20, thin=1., gold=False):
    """gold=True: turns to gold where the facet's own time ('tb') has come (used by the bursts; drives a clock)"""
    def b(N):
        r = N.attr('facet', 'Fac'); P = N('ShaderNodeNewGeometry').outputs['Position']; c = N.mix(N.step(.45, .95, r), (.010 * gain, .006 * gain, .022 * gain), (.13 * gain, .045 * gain, .30 * gain)); c = N.mix(N.step(.20, .04, r), c, (.035 * gain, .075 * gain, .24 * gain))
        sh = N('ShaderNodeBsdfPrincipled', 0, Base_Color=c, Metallic=.55, Roughness=N.math('ADD', rough, N.math('MULTIPLY', r, .16)), Specular_IOR_Level=.75, Specular_Tint=(.80, .72, 1.), Coat_Weight=.8, Coat_Roughness=.05, Coat_IOR=1.6)
        if not gold: return sh
        ck = N('ShaderNodeValue'); ck.name = 'clock'; g = N.step(-.04, .16, N.math('SUBTRACT', ck.outputs[0], N.attr('tb', 'Fac'))); gc = N.mix(r, (1., .55, .12), (1., .78, .32)); au = N('ShaderNodeBsdfPrincipled', 0, Base_Color=gc, Metallic=.9, Roughness=.28, Emission_Color=gc, Emission_Strength=.45)
        return N('ShaderNodeMixShader', 0, i0=g, i1=sh, i2=au)
    k = ('ink', gain, rough, thin, gold); new = k not in S.mats; m = S.mat(k, b, thin)
    if gold and new: S.each(m.node_tree.nodes['clock'].outputs[0], lambda t: t)
    return m
def gold_mat(S, glow=.5):
    def b(N): r = N.attr('facet', 'Fac'); gc = N.mix(r, (1., .50, .10), (1., .78, .32)); return N('ShaderNodeBsdfPrincipled', 0, Base_Color=gc, Metallic=.9, Roughness=.28, Emission_Color=gc, Emission_Strength=glow)
    return S.mat(('gold flakes', glow), b)
def facets(o, seed=5, v=None, name='facet'):
    """a number on every triangle (which tint it has)"""
    n = len(o.data.polygons); a = o.data.attributes.new(name, 'FLOAT', 'FACE'); a.data.foreach_set('value', np.asarray(np.random.default_rng(seed).random(n) if v is None else v, 'f4')); return o
def _solid(S, name, f, T, mat=None, seed=5): return facets(sets.deform(S, name, f, T, [mat or ink_mat(S)]), seed)
def web(x0, x1, y0, y1, cell, seed=1, jitter=.36):
    """irregular triangles over a rectangle: points, triangles"""
    r = np.random.default_rng(seed); nx, ny = max(2, int((x1 - x0) / cell)), max(2, int((y1 - y0) / (cell * .87))); X, Y = np.meshgrid(np.arange(nx + 1.), np.arange(ny + 1.)); X = X + .5 * (np.arange(ny + 1) % 2)[:, None] * ((X > 0) & (X < nx)); J = (X > 0) & (X < nx) & (Y > 0) & (Y < ny); X, Y = X + J * r.uniform(-jitter, jitter, X.shape), Y + J * r.uniform(-jitter, jitter, X.shape); P = np.stack([X.ravel() / nx, Y.ravel() / ny], 1); T = Delaunay(P * [nx, ny * .87]).simplices
    a = P[T]; w = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); T = T[abs(w) * nx * ny > .02]; w = w[abs(w) * nx * ny > .02]; T[w < 0] = T[w < 0][:, ::-1]; return P * [x1 - x0, y1 - y0] + [x0, y0], T
# ------------------------------------------------------------------ the running sheet
def line(p0, dirn, place, amp=3., width=6., seed=0., rough=1.):
    """a front along dirn. amp = how far its fingers reach, width = how wide a finger is"""
    p0, d = np.array(p0, 'f8'), unit(dirn); place = _f(place)
    def f(x, z, t):
        s = (x - p0[0]) * d[0] + (z - p0[1]) * d[1]; l = (x - p0[0]) * -d[1] + (z - p0[1]) * d[0]
        return place(t) - s + amp * (1.7 * lobes(l / width * .5, s / width * .16, seed) + .6 * rough * lobes(l / width * 1.3, s / width * .45, seed + 9) + 1.1 * noise(l / width * .21, seed + 4.) - .9)
    return f
def blot(c, radius, amp=.25, width=1., seed=0.):
    """a round spill; amp = depth of its fingers as a part of the radius"""
    c = np.array(c, 'f8'); radius = _f(radius)
    def f(x, z, t): dx, dz = x - c[0], z - c[1]; r = np.hypot(dx, dz) + 1e-9; R = radius(t); a, b = dx / r, dz / r; return R * (1 + amp * (1.3 * lobes(a * 1.7 + 7, b * 1.7, seed) + .7 * lobes(a * 3.7, b * 3.7 + 3, seed + 5) + .4 * noise(x / width, z / width, seed) - .9)) - r
    return f
def grow(*F, k=0.):
    def f(x, z, t):
        r = F[0](x, z, t)
        for q in F[1:]: s = q(x, z, t); r = np.maximum(r, s) if not k else r + (np.log1p(np.exp(np.clip((s - r) / k, -40, 40)))) * k
        return r
    return f
def dry(F, c, r, amp=.05, seed=3.):
    """keeps a round island free of ink"""
    r = _f(r)
    def f(x, z, t): dx, dz = x - c[0], z - c[1]; q = np.hypot(dx, dz) + 1e-9; return np.minimum(F(x, z, t), q - r(t) * (1 + amp * (noise(dx / q * 2.2, dz / q * 2.2, seed + t * .4) + .5 * noise(dx / q * 5, dz / q * 5, seed + 4 + t * .6))))
    return f
class Flood:
    def __init__(s, S, front, box, cell=.5, thick=1., rim=None, height=None, follow=None, name='flood', seed=1, ripple=.25, scale=None, flow=.6, mat=None, lipk=.55, sink=None, bump=None, snap=1.):
        """thick = depth of the sheet, rim = width of its rounded edge (1.9 x thick), ripple = height of its slow folds (part of thick), scale = their size,
        bump(x, z, t) = extra height (mounds over things it swallows), snap = how far (in cells x 2) points are drawn to the edge"""
        sb = cell * snap
        s.front, s.thick, s.h, s.bump = front, _f(thick), height or (lambda x, z: np.zeros_like(x)), bump; th = s.thick(0) or 1.; s.rim = rim or 1.9 * th; s.rip = ripple; s.sc = scale or 7 * cell; s.flow = flow; s.lipk = lipk; s.cell = cell; s.sink = sink or .25 * th
        P, T = web(*box, cell, seed); T = T[:, ::-1]; s.P = P; fo = follow or (lambda t: (0., 0.)); s.follow = fo
        def f(t):
            o = fo(t); x, z = P[:, 0] + o[0], P[:, 1] + o[1]; e = cell * .5; d0 = front(x, z, t); gx, gz = (front(x + e, z, t) - d0) / e, (front(x, z + e, t) - d0) / e; g = np.sqrt(gx * gx + gz * gz) + 1e-6; k = np.maximum(g, .55); d = d0 / k; q = np.interp(d, np.array([-2., -1., 0, 1, 2]) * sb * .9, np.array([-2., -.02, .10, .75, 2]) * sb * .9); m = np.clip(q - d, -sb, sb); near = abs(d) < 2 * sb
            x = x + np.where(near, gx / g * m, 0); z = z + np.where(near, gz / g * m, 0); dd = np.where(near, q, d); return np.stack([x, s._y(x, z, dd, t), z], 1)
        s.obj = _solid(S, name, f, T, mat, seed)
    def _y(s, x, z, d, t):
        w = s.rim; u = np.clip(d / w, 0, 1); h = s.thick(t) * (np.sqrt(np.maximum(1 - (1 - u) ** 2, 0)) + s.lipk * np.exp(-((d - w) / (1.1 * w)) ** 2) * ss(0, w, d)); r = s.rip * s.thick(t) * ss(0, 2.5 * w, d) * (noise(x / s.sc, z / s.sc, t * s.flow, 2) + .35 * ridge(x / s.sc * .6 + 5, z / s.sc * .6, t * s.flow * .7))
        y = h + r + (s.bump(x, z, t) * ss(-w, w, d) if s.bump else 0); return s.h(x, z) + np.where(d > 0, np.maximum(y, .02 * s.thick(t)), -s.sink)
    def at(s, x, z, t): x, z = np.atleast_1d(np.asarray(x, 'f8')), np.atleast_1d(np.asarray(z, 'f8')); return s.front(x, z, t)
    def y(s, x, z, t): x, z = np.atleast_1d(np.asarray(x, 'f8')), np.atleast_1d(np.asarray(z, 'f8')); return s._y(x, z, s.front(x, z, t), t)
def flood(S, front, box, cell=.5, **k): return Flood(S, front, box, cell, **k)
# ------------------------------------------------------------------ hoses, drops
def _tubeT(n, m):
    i = np.arange(n - 1)[:, None] * m + np.arange(m); j = np.arange(n - 1)[:, None] * m + (np.arange(m) + 1) % m; a, b, c, d = i.ravel(), j.ravel(), i.ravel() + m, j.ravel() + m; k = n * m
    return np.concatenate([np.stack([a, b, c], 1), np.stack([b, d, c], 1), [[(q + 1) % m, q, k] for q in range(m)], [[(n - 1) * m + q, (n - 1) * m + (q + 1) % m, k + 1] for q in range(m)]])
def _tubeP(C, R, m, twist=.55, lump=None):
    """points of hoses. C (k,n,3) R (k,n) -> (k, n*m+2, 3)"""
    k, n = R.shape; D = np.gradient(C, axis=1); D /= np.linalg.norm(D, axis=2, keepdims=True) + 1e-9; ref = np.where(abs(D[:, :1, 1:2]) > .9, [[[1., 0, 0]]], [[[0, 1., 0]]]); A = np.empty_like(D); a = ref[:, 0] - (ref[:, 0] * D[:, 0]).sum(1, keepdims=True) * D[:, 0]
    for i in range(n): a = a - (a * D[:, i]).sum(1, keepdims=True) * D[:, i]; a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9); A[:, i] = a
    E = np.cross(D, A); w = np.arange(m) / m * 2 * np.pi + np.arange(n)[:, None] * twist * 2 * np.pi / m; c, q = np.cos(w)[None, ..., None], np.sin(w)[None, ..., None]; r = R[:, :, None] * (1 if lump is None else lump); P = C[:, :, None] + (A[:, :, None] * c + E[:, :, None] * q) * r[..., None]
    return np.concatenate([P.reshape(k, n * m, 3), (C[:, 0] - D[:, 0] * R[:, :1] * .4)[:, None], (C[:, -1] + D[:, -1] * R[:, -1:] * .9)[:, None]], 1)
def tube(S, name, f, n, m=9, seed=3, k=None, mat=None, lump=.08):
    """hoses of ink. f(t) -> centres (n,3), radii (n); or, for k hoses in one mesh, (k,n,3), (k,n)"""
    K = k or 1; T0 = _tubeT(n, m); L = 1 + lump * np.random.default_rng(seed).uniform(-1, 1, (K, n, m)); T = (T0[None] + (np.arange(K) * (n * m + 2))[:, None, None]).reshape(-1, 3)
    def g(t): C, R = f(t); return _tubeP(np.asarray(C, 'f8').reshape(K, n, 3), np.asarray(R, 'f8').reshape(K, n), m, lump=L).reshape(-1, 3)
    return _solid(S, name, g, T, mat, seed)
_IC = [ico(0), ico(1)]
def beads(S, name, f, n, fine=1, seed=2, mat=None):
    """n faceted drops: f(t) -> (positions (n,3), sizes (n), stretch (n,3) = a vector: direction and how much longer (0 = round), squash (n) = 1 round .. 0 flat)"""
    V, F = _IC[fine]; r = np.random.default_rng(seed); J = 1 + .13 * r.uniform(-1, 1, (n, len(V), 1)); T = (F[None] + (np.arange(n) * len(V))[:, None, None]).reshape(-1, 3)
    def g(t):
        p, z, st, sq = f(t); e = np.linalg.norm(st, axis=1); d = np.where(e[:, None] > 1e-6, st / np.maximum(e, 1e-6)[:, None], [0, 1., 0]); v = V[None] * J * z[:, None, None]; a = (v * d[:, None]).sum(2, keepdims=True); k = np.minimum(e, 3.)[:, None, None]; tail = np.where(a < 0, 1 + 1.4 * k, 1 + .5 * k); v = (v - a * d[:, None]) * (1 / np.sqrt(1 + .7 * k)) * (1 - .55 * np.clip(-a / np.maximum(z, 1e-9)[:, None, None], 0, 1) * np.minimum(k, 1)) + a * tail * d[:, None]
        v = v * np.stack([1 + .7 * (1 - sq), sq, 1 + .7 * (1 - sq)], 1)[:, None]; return (v + p[:, None]).reshape(-1, 3)
    return _solid(S, name, g, T, mat, seed)
def spray(p, n, up=6., out=3., size=.3, t0=0., dirn=(0, 0, 0), spread=.0, late=.08, seed=1):
    """arrays (p0, v0, t0, size) for drops(): a splash at p. up / out = speeds (m/s), dirn = extra speed, late = how long it keeps throwing"""
    r = np.random.default_rng(seed); a = r.random(n) * 6.283; q = r.random(n); v = np.stack([np.cos(a) * out * (.35 + .9 * q), up * (.35 + .85 * r.random(n)) * (1.15 - .5 * q), np.sin(a) * out * (.35 + .9 * q)], 1) + np.array(dirn); p0 = np.array(p, 'f8') + np.stack([np.cos(a), 0 * a, np.sin(a)], 1) * spread * r.random((n, 1)) ** .5; return p0, v, t0 + late * r.random(n) ** 1.5, size * np.exp(np.minimum(r.normal(-.45, .55, n), .5))
def drops(S, p0, v0, t0, size, g=9.8, floor=0., name='drops', fine=1, seed=2, drag=0., mat=None, stay=True, stretch=.10):
    """drops thrown at time t0 from p0 with speed v0; floor = height or f(x, z); stay: they lie on it as flat beads, else they go through"""
    p0, v0 = np.asarray(p0, 'f8'), np.asarray(v0, 'f8'); n = len(p0); t0 = np.broadcast_to(np.asarray(t0, 'f8'), (n,)); size = np.broadcast_to(np.asarray(size, 'f8'), (n,)); fl = floor if callable(floor) else (lambda x, z: np.full_like(x, floor)); kd = max(drag, 1e-3)
    def pos(u): e = ((1 - np.exp(-kd * u)) / kd)[:, None]; vt = np.array([0, -g / kd, 0]) if drag else None; return p0 + (v0 * u[:, None] + np.array([0, -.5 * g, 0]) * (u * u)[:, None] if not drag else (v0 - vt) * e + vt * u[:, None])
    U = np.linspace(0, S.T + 1, 200); hit = np.full(n, 99.)
    if stay:
        for a in U[1:]: q = pos(np.full(n, a)); h = (q[:, 1] < fl(q[:, 0], q[:, 2])) & (hit > 90) & (a > .05); hit[h] = a
    pe = pos(hit) if stay else None
    def f(t):
        u = np.maximum(t - t0, 0); fly = np.minimum(u, hit); p = pos(fly); e = 1e-3; v = (pos(fly + e) - p) / e; down = u >= hit; k = ss(0, .10, u - hit) * down; st = v * stretch * (1 - k)[:, None]; st = st * (1 / np.maximum(np.linalg.norm(st, axis=1, keepdims=True) / 1.6, 1)); p = p.copy()
        if stay: y = fl(p[:, 0], p[:, 2]); p[:, 1] = np.where(down, y + size * .10, np.maximum(p[:, 1], y))
        return p, size * np.where(t < t0, 1e-4, ss(-.02, .08, t - t0)), st, 1 - .72 * k
    return beads(S, name, f, n, fine, seed, mat)
def floaters(S, box, n=80, size=.4, vel=(0, .3, 0), name='floaters', seed=4, fine=1, mat=None, grow=None):
    """drops that hang in the air, turn and drift slowly. grow(t) 0..1 = how many are there yet"""
    r = np.random.default_rng(seed); lo, hi = np.array(box[0], 'f8'), np.array(box[1], 'f8'); p0 = r.random((n, 3)); ph = r.random((n, 3)) * 6.283; z = size * np.exp(r.normal(-.4, .6, n)); vel = np.array(vel, 'f8'); q = r.random(n); gr = _f(1. if grow is None else grow)
    def f(t): w = p0 + vel * t / (hi - lo); w = w - np.floor(w); p = lo + w * (hi - lo) + size * 1.5 * np.sin(t * np.array([.7, .9, .6]) + ph); e = np.clip(np.minimum(w, 1 - w).min(1) * 14, 0, 1); return p, z * e * ss(q - .02, q + .12, gr(t) * 1.14) + 1e-5, .35 * np.stack([np.sin(ph[:, 0] + t), np.cos(ph[:, 1] + .7 * t), np.sin(ph[:, 2] + .8 * t)], 1), np.ones(n)
    return beads(S, name, f, n, fine, seed, mat)
# ------------------------------------------------------------------ breaking into gold
def burst(S, P, T, t0, center, speed=40., name='burst', lift=5., out=7., shrink=2.6, flake=.55, seed=8, drag=1.1, wind=(0, 0, 0), before=True, ragged=.12):
    """every triangle of (P, T) breaks off when the ring that starts at `center` at t0 (speed m/s) reaches it, turns to gold and flies up.
    P = (n,3) or f(t). flake = size a flake shrinks to (part of its triangle, never larger than ~1 m), shrink = seconds until it is gone. before: show the ink whole until then"""
    Pf = P if callable(P) else (lambda t: P); T = np.asarray(T); n = len(T); r = np.random.default_rng(seed); c = np.array(center, 'f8'); A = Pf(t0)[T]; m0 = A.mean(1); dist = np.linalg.norm(m0 - c, axis=1); tb = t0 + dist / speed + ragged * r.random(n); A = np.empty((n, 3, 3)); key = np.unique(np.round(np.clip(tb, t0, S.T + 1) * 24)) / 24
    for q in key:                                         # each facet leaves from where the moving skin is at its own moment
        j = np.round(np.clip(tb, t0, S.T + 1) * 24) / 24 == q; A[j] = Pf(q)[T[j]]
    m = A.mean(1); L = A - m[:, None]; ed = np.linalg.norm(L, axis=2).max(1); away = m - c; away /= np.linalg.norm(away, axis=1, keepdims=True) + 1e-6; nr = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-9
    v = (away * .55 + nr * .6 + r.normal(0, .4, (n, 3))) * out * r.uniform(.3, 1.2, (n, 1)); up = lift * r.uniform(.5, 1.7, n); ax = r.normal(size=(n, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True); sp = r.uniform(2, 9, n) * r.choice([-1, 1], n); ph = r.random((n, 3)) * 6.283; sz = np.minimum(flake, .9 / ed) * r.uniform(.5, 1.2, n); life = shrink * r.uniform(.6, 1.3, n); wind = np.array(wind, 'f8')
    def f(t):
        u = t - tb; w = np.maximum(u, 0); q = Pf(min(t, S.T))[T] if before else A; e = (1 - np.exp(-drag * w)) / drag; p = m + v * e[:, None] + wind * w[:, None]; p[:, 1] += up * (w - (1 - np.exp(-1.6 * w)) / 1.6) ; p += (np.sin(ph + w[:, None] * [2.1, 1.3, 1.8]) - np.sin(ph)) * .8 * ss(0, 1, w)[:, None]
        a = sp * w; ca, sa = np.cos(a)[:, None, None], np.sin(a)[:, None, None]; X = ax[:, None]; R = L * ca + np.cross(np.broadcast_to(X, L.shape), L) * sa + X * (L * X).sum(2, keepdims=True) * (1 - ca); k = mix(1., sz, ss(0, .45, w)) * ss(life, life * .55, w); g = p[:, None] + R * k[:, None, None]; return np.where((u > 0)[:, None, None], g, q if before else p[:, None] + 0 * L).reshape(-1, 3)
    o = sets.deform(S, name, f, np.arange(3 * n).reshape(-1, 3), [ink_mat(S, gold=True)]); facets(o, seed); facets(o, v=tb, name='tb'); return o
def puff(S, p, t0, n=260, r=1., out=6., lift=4., name='puff', seed=4, **k):
    """a small burst: a ball of ink of radius r at p that flies apart as drops and gold flakes at t0"""
    V, F = ico(2); q = V * r * (1 + .2 * noise(V[:, 0] * 2, V[:, 1] * 2, V[:, 2] * 2)[:, None]) + np.array(p); burst(S, q, F, t0, p, speed=r * 30, name=name, out=out, lift=lift, seed=seed, before=False, **k); a = spray(p, n // 5, up=out, out=out, size=r * .16, t0=t0, seed=seed); return drops(S, *a, name=name + ' drops', stay=False)
# ------------------------------------------------------------------ the wave
_A = np.array([(1.75, -.02), (1.35, .02), (.98, .10), (.72, .24), (.52, .42), (.36, .60), (.22, .77), (.10, .90), (.0, .975), (-.12, 1.), (-.34, .95), (-.62, .80), (-.95, .58), (-1.35, .33), (-1.85, .12), (-2.4, -.03)])       # a black hill
_B = np.array([(1.55, -.02), (1.05, .012), (.62, .05), (.30, .15), (.10, .33), (.035, .53), (.10, .73), (.30, .86), (.60, .80), (.42, .965), (.12, 1.04), (-.24, 1.0), (-.62, .80), (-1.05, .50), (-1.6, .20), (-2.3, -.03)])      # the hanging claw
_VK = np.array([0, .07, .14, .21, .28, .35, .41, .47, .52, .57, .63, .70, .77, .85, .93, 1.])
def _spl(K, v):
    i = np.clip(np.searchsorted(_VK, v, 'right') - 1, 0, len(_VK) - 2); h = _VK[i + 1] - _VK[i]; u = ((v - _VK[i]) / h)[:, None]; M = np.gradient(K, _VK, axis=0); M[8] *= .25; h = h[:, None]; return (2 * u ** 3 - 3 * u ** 2 + 1) * K[i] + (u ** 3 - 2 * u ** 2 + u) * h * M[i] + (-2 * u ** 3 + 3 * u ** 2) * K[i + 1] + (u ** 3 - u ** 2) * h * M[i + 1]
class Wave:
    def __init__(s, S, origin, dirn=(0, 1), width=300., height=40., place=0., curl=1., bend=0., cell=None, boil=1., claws=1., seed=0., name='wave', ground=0., burst=None, drip=60, fall=70, uneven=1., fold=1., apron=1., mat=None, lean=0., speed=None):
        """width, height, place, curl: see the top. claws = length of the hanging points, drip = number of hanging strands, fall = number of falling drops, uneven = how much the crest goes up and down,
        fold = depth of the running folds, apron = length of the toe that runs ahead, lean = extra leaning forward (part of height; may be f(t))"""
        s.S = S; s.o = np.array([origin[0], origin[-1]], 'f8'); s.d = unit(dirn); s.n = np.array([-s.d[1], s.d[0]]); s.H, s.pl, s.c, s.lean = _f(height), _f(place), _f(curl), _f(lean); s.w = width; s.bend = bend; s.boil = boil; s.cl = claws; s.sd = seed; s.g = ground if callable(ground) else (lambda x, z: np.full_like(x, ground)); s.un = uneven; s.fo = fold; s.ap = apron
        Hm = s.Hm = max(s.H(t) for t in np.linspace(0, S.T, 40)); cell = cell or Hm / 22; s.cell = cell; L = 4.3 * Hm; P, T = web(-width / 2, width / 2, 0, L, cell, int(seed * 7) + 1, .38); s.U, s.V = P[:, 0], P[:, 1] / L; s.T = T[:, ::-1]
        f = lambda t: s.p(s.U, s.V, t); print(f'{name}: {len(T)} triangles, {len(P)} points')
        if burst: s.obj = globals()['burst'](S, f, s.T, burst[0], burst[1], burst[2], name=name, lift=.14 * Hm, out=.2 * Hm, flake=.5, seed=int(seed) + 8)
        else: s.obj = _solid(S, name, f, s.T, mat, int(seed) + 5)
        tb = burst[0] if burst else 99.; R = np.random.default_rng(int(seed) + 21)
        if drip:
            u = np.linspace(-.47, .47, drip) * width + R.uniform(-.3, .3, drip) * width / drip; uu = np.linspace(-1, 1, 9) * width / drip * .5; s.du = np.array([a + uu[np.argmax(s.claw(a + uu, 0.))] for a in u]); ln = Hm * R.uniform(.05, .20, drip) * claws; rr = Hm * R.uniform(.010, .022, drip); ph = R.random((drip, 2)) * 6.28; q = np.linspace(0, 1, 9)
            def hang(t):
                C = s.p(s.du, np.full(drip, LIP), t); k = np.clip(s.c(t), 0, 1); l = ln * (.75 + .3 * np.sin(t * .8 * boil + ph[:, 0])) * k; sw = np.stack([np.sin(t * 1.3 * boil + ph[:, 0]), np.zeros(drip), np.cos(t * 1.1 * boil + ph[:, 1])], 1); D = np.array([s.d[0], 0, s.d[1]]) * .55; X = C[:, None] + l[:, None, None] * (D * (q[:, None] - .8 * q[:, None] ** 2) + np.array([0, -1, 0]) * (q[:, None] ** 1.4)) + (l * .12)[:, None, None] * sw[:, None] * q[:, None] ** 2
                w = rr[:, None] * (1.5 * (1 - q) ** 3 + .42 + 1.15 * np.exp(-((q - .93) / .12) ** 2)) * (.05 + .95 * k); w = w * (1 if t < tb else max(0., 1 - (t - tb) * 4)); return X, w
            s.hang = hang; tube(S, name + ' strands', hang, 9, 6, k=drip, mat=mat)
        if fall:
            i = R.integers(0, max(drip, 1), fall); per = R.uniform(1.6, 3.2, fall); of = R.random(fall) * per; z = Hm * np.exp(R.normal(-4.35, .35, fall)); uf = s.du[i] if drip else R.uniform(-.47, .47, fall) * width
            def rain(t):
                a = (t + of) % per; b = t - a; k = min(1., max(0., s.c(t))) * (t < tb + .2); p = s.p(uf, np.full(fall, LIP), t) if not drip else hang(t)[0][i, -1]; p = p - [0, 1, 0] * (4.9 * a ** 2)[:, None] - np.array([s.d[0], 0, s.d[1]]) * (a * 0)[:, None]; y = s.g(p[:, 0], p[:, 2]); return p, z * ss(0, .25, a) * k * (p[:, 1] > y - .5) + 1e-5, np.stack([0 * a, -np.minimum(a * .9, 1.3), 0 * a], 1), np.ones(fall)
            beads(S, name + ' rain', rain, fall, 1, int(seed) + 3, mat)
    def claw(s, u, t): H = s.Hm; b = s.boil; q = np.clip(ridge(np.asarray(u, 'f8') / (.30 * H), t * .10 * b, s.sd + 3.3), 0, 1) ** 3 + .55 * np.clip(ridge(np.asarray(u, 'f8') / (.13 * H) + 7, t * .16 * b, s.sd + 1.3), 0, 1) ** 4; return q * s.cl
    def p(s, u, v, t):
        """a point of the skin: u metres to the side, v 0 (toe) .. LIP (the hanging lip) .. 1 (far foot of its back)"""
        u, v = np.broadcast_arrays(np.atleast_1d(np.asarray(u, 'f8')), np.atleast_1d(np.asarray(v, 'f8'))); Hm, b, sd = s.Hm, s.boil, s.sd; H = s.H(t) * (1 + s.un * (.20 * noise(u / (1.9 * Hm), t * .09 * b, sd) + .13 * noise(u / (.7 * Hm), t * .14 * b, sd + 5))); hk = s.H(t) / Hm
        c = np.clip(s.c(t) * (1 + .22 * noise(u / (1.2 * Hm), t * .12 * b, sd + 2)), 0, 1.25)[:, None]; A = _spl(_A, v) * (1 - c) + _spl(_B, v) * c; e = 1e-3; A2 = _spl(_A, np.minimum(v + e, 1)) * (1 - c) + _spl(_B, np.minimum(v + e, 1)) * c; tn = A2 - A; tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-12; nx, ny = tn[:, 1], -tn[:, 0]
        x, y = A[:, 0] * H, A[:, 1] * H; body = ss(.05, .22, v) * ss(1., .86, v); lip = np.exp(-((v - LIP) / .045) ** 2)
        # the folds: long streaks drawn up the face toward the crest, and slow big swellings
        st = (v * 4.3 * Hm) - t * 9 * b; f1 = noise(u / (.10 * Hm), st / (.62 * Hm), sd + t * .12 * b); f2 = noise(u / (.34 * Hm), st / (.80 * Hm) * .7, sd + 8 + t * .16 * b); f3 = ridge(u / (.21 * Hm) + 3, st / (.95 * Hm), sd + 4 + t * .1 * b); amp = s.fo * H * body * (1 - .55 * lip); disp = amp * (.016 * f1 + .085 * f2 + .070 * (f3 - .6)); x = x + nx * disp; y = y + ny * disp
        # claws: the lip pulled out into points that lean forward and down
        k = s.claw(u, t) * lip * np.clip(c[:, 0], 0, 1); x = x + k * H * .27; y = y - k * H * .20; x = x + s.lean(t) * H * np.clip(y / H, 0, 1.2) ** 1.6
        # the toe: a thin sheet with fingers
        toe = ss(.20, 0., v); x = x + s.ap * toe * H * (.18 + .30 * noise(u / (.22 * Hm), t * .13 * b, sd + 6) + .16 * noise(u / (.09 * Hm), t * .2 * b, sd + 7)); y = np.where(v < 1e-6, -.02 * Hm, y + .010 * Hm * np.sqrt(np.clip(v / .02, 0, 1)) * (v < .3) * ss(.3, .1, v))
        # the crest line wanders, the sides come forward
        x = x + .30 * Hm * s.un * noise(u / (1.5 * Hm), sd + 12.) + s.bend * (2 * u / s.w) ** 2; along = s.pl(t) + x; X = s.o[0] + s.d[0] * along + s.n[0] * u; Z = s.o[1] + s.d[1] * along + s.n[1] * u; return np.stack([X, y + s.g(X, Z), Z], 1)
    def foot(s, t): return float(s.pl(t))
    def edge(s, t): return float(s.pl(t) + 1.75 * s.H(t))
    def crest(s, u, t): return s.p(u, LIP, t)[0] if np.ndim(u) == 0 else s.p(u, LIP, t)
    def top(s, u, t): q = s.p(np.full(24, float(u)), np.linspace(.5, .72, 24), t); return q[np.argmax(q[:, 1])]
def wave(S, origin, dirn=(0, 1), width=300., height=40., place=0., curl=1., **k): return Wave(S, origin, dirn, width, height, place, curl, **k)
def glints(S, W, t=0., side=-1, k=1., cold=(.30, .42, 1.), violet=(.62, .28, 1.)):
    """two big soft lights that make the wave's face readable against the light: a cold one from the side, a violet one low in front"""
    H = W.Hm; c = np.array([W.o[0], 0, W.o[1]]) + np.array([W.d[0], 0, W.d[1]]) * W.pl(t); f, r = np.array([W.d[0], 0, W.d[1]]), np.array([W.n[0], 0, W.n[1]]); up = np.array([0, 1., 0]); at = c + up * H * .55
    return S.area(c + r * side * 3.2 * H + f * 1.6 * H + up * H * 1.5, at, H * 1.3, cold, k * 75 * H * H), S.area(c - r * side * 1.8 * H + f * 3.0 * H + up * H * .5, at, H * .9, violet, k * 38 * H * H)
# ------------------------------------------------------------------ the arms
def _bez(a, b, c, d, q): q = q[:, None]; return (1 - q) ** 3 * a + 3 * (1 - q) ** 2 * q * b + 3 * (1 - q) * q * q * c + q ** 3 * d
class Arms:
    def __init__(s, S, arms, name='arms', n=40, m=9, seed=1, mat=None, splash=True, drip=5, floor=0.):
        s.S = S; s.a = []; s.q = np.linspace(0, 1, n); R = np.random.default_rng(seed)
        for i, a in enumerate(arms):
            a = dict(dict(rise=-1., hit=99., r=1., lift=8., side=None, after='hold', cut=None, back=.35), **a); a['root'], a['target'] = _f(a['root']), _f(a['target']); a['ph'] = R.random(4) * 6.283; a['side'] = R.uniform(-1, 1) if a['side'] is None else a['side']; s.a.append(a); f = lambda t, a=a: s._arm(a, t)
            if a['cut']:
                tc, fc = a['cut']; j = int(round(fc * (n - 1))); C0, R0 = f(tc); mid = C0[j:].mean(0); C1, _ = f(tc - .04); v = (C0[j:].mean(0) - C1[j:].mean(0)) / .04; v = v / max(np.linalg.norm(v) / (3 * a['r'] + 5), 1); v = v * .55 + np.array([0, 5 + 2 * a['r'], 0]); ax = unit(np.cross(C0[-1] - C0[j], [0, 1, 0]) + 1e-6)
                def stump(t, f=f, a=a, j=j, tc=tc):
                    C, Q = f(t); C, Q = C[:j + 1], Q[:j + 1].copy()
                    if t > tc:
                        u = t - tc; k = ss(0, .9, u); w = np.linspace(0, 1, j + 1)[:, None]; Rt = a['root'](t); up = Rt + np.array([0, a['lift'] * .55, 0]) * w ** .8 + unit(C0[0] - C0[-1] + 1e-6) * [1, 0, 1] * a['lift'] * .5 * w ** 2; C = mix(C0[:j + 1], up, k * .9) + np.sin(u * 13 - w * 5) * w * a['r'] * 1.1 * np.exp(-2.2 * u) * np.array([1, .3, 1]); Q = Q * (1 + .5 * np.exp(-((np.linspace(0, 1, j + 1) - 1) / .12) ** 2) * ss(0, .2, u)) * (1 - .4 * k)
                    return C, Q
                def end(t, f=f, j=j, tc=tc, C0=C0, R0=R0, mid=mid, v=v, ax=ax, a=a):
                    if t <= tc: C, Q = f(t); return C[j:], Q[j:]
                    u = t - tc; an = -5.5 * u; L = C0[j:] - mid; ca, sa = np.cos(an), np.sin(an); L = L * ca + np.cross(ax, L) * sa + ax * (L @ ax)[:, None] * (1 - ca); return mid + v * u + np.array([0, -4.9 * u * u, 0]) + L * (1 - .3 * ss(.05, .5, u)), R0[j:] * ss(.50, .08, u) * (1 + .5 * np.sin(np.linspace(0, 14, n - j)) * ss(0, .2, u)) + 1e-4
                tube(S, f'{name}{i} a', stump, j + 1, m, seed + i, mat=mat); tube(S, f'{name}{i} b', end, n - j, m, seed + i + 50, mat=mat); k = 46; q = R.integers(j, n, k); u = R.uniform(0, .28, k); sp = R.normal(0, 1, (k, 3)); sp /= np.linalg.norm(sp, axis=1, keepdims=True); an = -5.5 * u; L = C0[q] - mid; om = np.cross(ax, L) * -5.5; drops(S, mid + v * u[:, None] + L + [0, -.6, 0] * (u * u)[:, None], v + om * .7 + sp * (2.2 + a['r'] * 1.6), tc + u, a['r'] * np.exp(np.minimum(R.normal(-1.35, .5, k), -.6)), floor=floor, name=f'{name}{i} cut', seed=seed + i); j2 = 22; w = R.normal(0, 1, (j2, 3)); drops(S, np.repeat(C0[j][None], j2, 0), w * (2 + 1.5 * a['r']) + v * .5 + [0, 3, 0], tc + R.random(j2) * .05, a['r'] * np.exp(R.normal(-1.6, .5, j2)), floor=floor, name=f'{name}{i} cut2', seed=seed + i + 9)
            else: tube(S, f'{name}{i}', f, n, m, seed + i, mat=mat)
            if drip:
                q = R.uniform(.30, .93, drip); ln = a['r'] * R.uniform(.9, 2.6, drip); ph = R.random(drip) * 6.28; w = np.linspace(0, 1, 7); tc = (a['cut'] or (99, 1))[0]
                def hang(t, f=f, a=a, q=q, ln=ln, ph=ph, tc=tc): C, Q = f(t); p = np.stack([np.interp(q, s.q, C[:, k]) for k in range(3)], 1); r = np.interp(q, s.q, Q); l = ln * (.8 + .25 * np.sin(1.7 * t + ph)) * np.minimum(r / (a['r'] * .3), 1); k = ss(tc + .10, tc, t) if a['cut'] else 1.; return p[:, None] - np.array([0, 1, 0]) * (w[:, None] * l[:, None, None]) , (r * k)[:, None] * (.85 * (1 - w) ** 2.5 + .10 + .20 * np.exp(-((w - .9) / .14) ** 2)) + 1e-4
                tube(S, f'{name}{i} strands', hang, 7, 6, seed + i + 90, k=drip, mat=mat)
            if splash and a['hit'] < S.T and not (a['cut'] and a['cut'][0] < a['hit']): drops(S, *spray(a['target'](a['hit']), 46, up=5 + 2.4 * a['r'], out=4 + 2 * a['r'], size=a['r'] * .30, t0=a['hit'], seed=seed + i), floor=floor, name=f'{name}{i} splash')
    def _arm(s, a, t):
        """centres and radii of one arm"""
        q = s.q; r0, tg = a['root'](t), np.array(a['target'](t), 'f8'); r0 = np.array(r0, 'f8'); L = a['lift']; H = tg - r0; H[1] = 0; dist = np.linalg.norm(H); f = H / max(dist, 1e-6); sd = np.array([-f[2], 0, f[0]]); up = np.array([0, 1., 0]); h = a['hit']; ph = a['ph']; g = ss(a['rise'], min(a['rise'] + 1.1, h - .3) if h < 90 else a['rise'] + 1.1, t); sw = sd * a['side']; w = lambda k: math.sin(t * (1.3 + .35 * k) + ph[k])
        # raised like a snake: up, then the head hangs forward
        B = [r0, r0 + up * L * .75 * g + sw * L * .35 * g - f * L * .12, r0 + up * L * 1.28 * g + sw * L * (.5 + .10 * w(0)) * g - f * L * (.30 + .06 * w(1)) * g, r0 + up * L * (.98 + .07 * w(2)) * g + f * L * (.32 + .08 * w(1)) * g + sw * L * (.15 + .12 * w(3)) * g]
        k = ss(h - .55, h - .24, t) * a['back']; B[2] = B[2] - f * L * .5 * k + up * L * .15 * k; B[3] = B[3] - f * L * .85 * k + up * L * .28 * k                      # draws back
        e = np.clip((t - (h - .26)) / .26, 0, 1) ** 2.1                                                                                                               # the strike: slow start, full speed at the hit
        K = [r0, r0 + up * L * .85 + sw * L * .25, r0 + H * .62 + up * (L * .95 + max(tg[1] - r0[1], 0)) + sw * L * .12, tg]
        if t > h:
            u = t - h; q2 = 1 - np.exp(-3.5 * u); K[2] = K[2] - up * L * .22 * q2 + sd * L * .05 * math.sin(9 * u) * math.exp(-3 * u)
            if a['after'] == 'recoil': k2 = ss(.12, .9, u); K[3] = mix(tg, r0 + up * L * .8 + f * L * .2, k2); K[2] = mix(K[2], r0 + up * L * 1.1 - f * L * .3, k2)
            if a['after'] == 'sink': k2 = ss(.25, 1.6, u); K = [r0] + [x * [1, 0, 1] + [0, r0[1], 0] + up * (x[1] - r0[1]) * (1 - k2) - up * a['r'] * 1.6 * k2 for x in K[1:]]
        P = [mix(b, k_, e) for b, k_ in zip(B, K)]; C = _bez(*P, q); C = C + sd * (np.sin(q * 7 - t * 3 + ph[0]) * a['r'] * .5 * q * (1 - q) * 3)[:, None] * (1 - .6 * e)
        W = a['r'] * (1.15 * (1 - q) ** 5 + .92 - .66 * q ** 1.2) * (1 + .13 * np.sin(q * 15 - t * 5 + ph[1])) * (1 + .05 * np.sin(q * 37 + ph[2])); W = W * (1 - .55 * np.clip((q - .9) / .1, 0, 1) ** 2) * (.12 + .88 * g)
        if t > h and a['after'] == 'hold': W = W * (1 + 1.1 * np.exp(-((q - .97) / .06) ** 2) * ss(0, .10, t - h))                                                          # it spreads where it struck
        return C, W
    def at(s, i, q, t): C, _ = s._arm(s.a[i], t); return np.array([np.interp(q, s.q, C[:, k]) for k in range(3)])
    def tip(s, i, t): return s.at(i, 1., t)
def tendrils(S, arms, **k): return Arms(S, arms, **k)
# ------------------------------------------------------------------ pictures of the kit alone
def _floor(S, r=400, col=(.62, .47, .27)): return S.mesh('paper', np.array([[-r, 0, -r], [r, 0, -r], [r, 0, r], [-r, 0, r]], 'f8'), np.array([[0, 2, 1], [0, 3, 2]]), [S.plain(col, rough=.9, spec=.1)])
_LOW = dict(sun=(-.45, .17, -.88), suni=5., hazed=2600, haze0=90, haze=(.10, .07, .12), hazes=(1.1, .45, .16), top=(.05, .05, .13), mid=(.16, .11, .20), hor=(.9, .42, .16))
def _t_wave(S):
    S.sky('amber', **_LOW); _floor(S, 3000); W = wave(S, (0, 0), (0, 1), 330, 42, lambda t: 10 * t, .95, bend=70); glints(S, W, 1.); S.mesh('scale', np.array([[-.6, 0, 0], [.6, 0, 0], [0, 2.7, 0]]) + [6, 0, 98], np.array([[0, 1, 2]]), [S.plain((.9, .2, .03))]); S.cam(lambda t: dict(eye=(38, 3.2, 150), at=(-6, 19, 40), fov=62, fstop=11))
def _t_claws(S):
    S.sky('amber', **_LOW); _floor(S, 3000); W = wave(S, (0, 0), (0, 1), 300, lambda t: 20 + 24 * ss(0, 2.4, t), lambda t: 9 * t, lambda t: ss(.2, 2.2, t) * 1.1, bend=90, claws=1.9, uneven=1.4, lean=.12, cell=1.7); glints(S, W, 1.); floaters(S, ((-60, 4, 20), (60, 40, 120)), 60, .7); S.mesh('scale', np.array([[-.6, 0, 0], [.6, 0, 0], [0, 2.7, 0]]) + [2, 0, 112], np.array([[0, 1, 2]]), [S.plain((.9, .2, .03))]); S.cam(lambda t: dict(eye=(30, 3.0, 158), at=(-4, 21, 50), fov=66, fstop=11))
def _t_burst(S): S.sky('amber', **_LOW); _floor(S, 3000); wave(S, (0, 0), (0, 1), 260, 40, 0., .95, bend=60, cell=2.4, burst=(.4, (0, 0, 60), 60)); S.cam(lambda t: dict(eye=(30, 4, 150), at=(0, 22, 40), fov=62, fstop=11))
def _t_flood(S): S.sky('amber', **_LOW); _floor(S, 3000); f = dry(line((0, 0), (0, 1), lambda t: -10 + 14 * t, 3.5, 6), (6, 14), 4.); F = flood(S, f, (-45, 45, -50, 40), .7, thick=1.3); a = spray((-4, 1, 8), 60, 8, 4, .35, .8); drops(S, *a); floaters(S, ((-14, 2, -5), (14, 9, 12)), 40, .3); S.cam(lambda t: dict(eye=(-9, 4.2, 30), at=(1, .8, 8), fov=58, fstop=8))
def _t_arms(S):
    S.sky('amber', **_LOW); _floor(S, 3000); flood(S, line((0, 0), (0, 1), -4, 3, 6), (-45, 45, -50, 10), .9, thick=1.2)
    tendrils(S, [dict(root=(-9, 0, -8), target=(-6, 0, 9), hit=.9, r=1., lift=11), dict(root=(0, 0, -11), target=(1, 1.5, 8), hit=1.4, r=1.1, lift=14, cut=(1.35, .55)), dict(root=(10, 0, -9), target=(7, 0, 11), hit=1.9, r=1., lift=9, after='recoil')]); S.cam(lambda t: dict(eye=(-4, 3, 30), at=(0, 6, -2), fov=60, fstop=8))
if __name__ == '__main__': k = sys.argv.pop(1); S = Stage('ink_' + k, 3., 'amber'); globals()['_t_' + k](S); S.go()
