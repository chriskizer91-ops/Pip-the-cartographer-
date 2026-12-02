# The sunken belfry: game shapes measured from the four drawings of H3_the_sunken_belfry.png (whole front / side, sunk front / side).
# Tower frame (both states before the lean): base centre at the origin, base y = 0, front (door, round window) facing +z, x to the right
# of the front drawing, 1 unit = 1 m. The whole front drawing is 54.6 px per metre (12 m from the ground to the finial tip, 655 px).
# The tower is not square: the side drawing shows it 0.75 times as deep as the front shows it wide.
# Every part: (name, kind, piece, v, f, sway) with faces wound outward. kind = which drawn colours may paint it (paint.py), piece = the
# game piece it is baked into: 'whole' / 'sunk' (the still body of each state), 'bell' (the swinging bell of the whole tower),
# 'wplant' / 'splant' (double-sided vines, flower and grass with wind sway).
# The sunk state is the same tower with the belfry broken down to ragged courses of whole stone blocks, the roof and bell gone,
# leaning over (LEAN, fitted to the two sunk drawings) about its base centre and lifted so its lowest corner rests on y = 0.
import numpy as np, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
from prims import quad, box, beam, prism, earclip, leaf, frame_box
F32 = np.float32
S_PX = 54.6
HERE = os.path.dirname(os.path.abspath(__file__))
# ---------------------------------------------------------------- measured sizes (metres)
D = dict(
    plinth=(2.32, 1.75, 0.0, 2.5), cap=(2.37, 1.78, 2.5, 3.02),               # (half width, half depth, y0, y1)
    shaft0=(2.0, 1.56, 3.02), shaft1=(1.84, 1.42, 5.95),                     # tapered shaft: bottom and top (hw, hd, y)
    ledge=(2.12, 1.71, 5.95, 6.6), sill=(1.9, 1.5, 6.6, 6.98, .55),          # the sill is a ring of stones round the belfry floor
    bel=(1.65, 1.32, 6.98, 8.62, .40),                                       # belfry walls: hw, hd, y0, y1, thickness
    farch=(.86, 7.55, 8.22, 1.28, 8.62), sarch=(.55, 7.6, 8.22, .95, 8.58),   # arch: inner hw, springline, apex, ring outer hw, ring apex
    rafters=((1.8, 1.42, 8.1), (2.1, 1.7, 8.62)),
    eave=(2.25, 1.97, 8.6, 9.1, .15), mid=(1.06, 1.0, 10.0), apex=11.3, fin=(11.12, 11.32, 11.6, 12.06, .23),
    door=(.83, 2.38, 2.88, .16, 1.37, 3.5), win=(4.79, .88, .6),            # door: hw, spring, apex, bottom, ring hw, ring apex
)
LEAN = None          # fit.py sets this while it fits the lean
def lean_cfg():
    if LEAN is not None: return LEAN
    p = os.path.join(HERE, '..', 'out', 'lean.json')
    return json.load(open(p)) if os.path.exists(p) else dict(az=np.radians(8.0), ax=np.radians(17.0))
def quad_ring(hw, hd, y):
    return np.array([(-hw, y, -hd), (hw, y, -hd), (hw, y, hd), (-hw, y, hd)], np.float64)
def tbox(r0, r1, top=True, bottom=False):
    """tapered box between two rectangles (hw, hd, y)"""
    a = quad_ring(*r0); b = quad_ring(*r1); V = np.vstack([a, b]); F = []
    for k in range(4): j = (k + 1) % 4; F += quad(k, j, 4 + j, 4 + k)
    if top: F += [(4, 5, 6), (4, 6, 7)]
    if bottom: F += [(0, 1, 2), (0, 2, 3)]
    return G.orient_out(V.astype(F32), F, ((0, (r0[2] + r1[2]) / 2, 0)))
def hd_at(y):
    (w0, d0, y0), (w1, d1, y1) = D['shaft0'], D['shaft1']; t = (y - y0) / (y1 - y0); return w0 + (w1 - w0) * t, d0 + (d1 - d0) * t
def arch_curve(hw, ys, ya, ybot, nb=9):
    """open outline of a round-topped opening in (a, y): up the left side from ybot, over the half-ellipse top, down the right"""
    L = [(-hw, ybot), (-hw, ys)]
    for k in range(1, nb): t = np.pi - np.pi * k / nb; L.append((hw * np.cos(t), ys + (ya - ys) * np.sin(t)))
    return np.array(L + [(hw, ys), (hw, ybot)])
def plane_pts(pts2, axis, off, sign):
    """2D (a, y) points onto a wall plane: axis 'z' -> (x = a, y, z = off); axis 'x' -> (x = off, y, z = -a * sign)  (sign: +1 on the +x
    face so that a runs from the front (+z) at a < 0 ... matching the side drawing's left = front)"""
    P = np.asarray(pts2, np.float64)
    if axis == 'z': return np.stack([P[:, 0] * sign, P[:, 1], np.full(len(P), off)], 1)
    return np.stack([np.full(len(P), off), P[:, 1], -P[:, 0] * sign], 1)
def slab(outline, axis, o0, o1, sign):
    """extrude a 2D wall outline (a, y) through the wall from off o0 to o1"""
    T = earclip(outline); n = len(outline); A = plane_pts(outline, axis, o0, sign); B = plane_pts(outline, axis, o1, sign)
    V = np.vstack([A, B]); F = []; W = []; P = np.asarray(outline)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sg = 1 if area > 0 else -1
    nrm_axis = np.array((0, 0, 1.)) if axis == 'z' else np.array((1., 0, 0))
    for i in range(n):
        j = (i + 1) % n; F += quad(i, j, n + j, n + i); e = P[j] - P[i]; nn = np.array([e[1], -e[0]]) * sg
        w3 = plane_pts([nn], axis, 0, sign)[0]; w3 = w3 - nrm_axis * (w3 @ nrm_axis); W += [w3, w3]
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    _, Fa = G.orient_dir(V, T, -nrm_axis * np.sign(o1 - o0)); _, Fb = G.orient_dir(V, np.asarray(T) + n, nrm_axis * np.sign(o1 - o0))
    return V.astype(F32), np.vstack([F, Fa, Fb])
def band(inner, outer, axis, o0, o1, sign, ends=True):
    """a stone band along an open curve (an arch ring): inner and outer edges (a, y), from off o0 to o1"""
    inner = np.asarray(inner); outer = np.asarray(outer); n = len(inner)
    V = np.concatenate([plane_pts(inner, axis, o1, sign), plane_pts(outer, axis, o1, sign), plane_pts(inner, axis, o0, sign), plane_pts(outer, axis, o0, sign)])
    F = []; W = []; nax = (np.array((0, 0, 1.)) if axis == 'z' else np.array((1., 0, 0))) * np.sign(o1 - o0)
    mid = plane_pts((inner + outer) / 2, axis, (o0 + o1) / 2, sign)
    for k in range(n - 1):
        F += quad(k, k + 1, n + k + 1, n + k); W += [nax, nax]
        F += quad(2 * n + k, 2 * n + k + 1, 3 * n + k + 1, 3 * n + k); W += [-nax, -nax]
        cm = (mid[k] + mid[k + 1]) / 2
        ci = plane_pts([(inner[k] + inner[k + 1]) / 2], axis, (o0 + o1) / 2, sign)[0]; F += quad(k, k + 1, 2 * n + k + 1, 2 * n + k); W += [ci - cm] * 2
        co = plane_pts([(outer[k] + outer[k + 1]) / 2], axis, (o0 + o1) / 2, sign)[0]; F += quad(n + k, n + k + 1, 3 * n + k + 1, 3 * n + k); W += [co - cm] * 2
    if ends:
        for k, nb in ((0, 1), (n - 1, n - 2)): F += quad(k, n + k, 3 * n + k, 2 * n + k); W += [mid[k] - mid[nb]] * 2
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V.astype(F32), F
def disc_ring(c, Ro, Ri, z0, z1, N=12, phase=0.0):
    """round window ring on the front (+z) face: annulus centre c = (x, y), from z0 to z1 (outer, inner and front faces)"""
    a = phase + 2 * np.pi * np.arange(N) / N; V = []
    for z in (z0, z1):
        for R in (Ro, Ri): V += [(c[0] + R * np.cos(t), c[1] + R * np.sin(t), z) for t in a]
    V = np.array(V, F32); F = []; W = []; o0, i0, o1, i1 = 0, N, 2 * N, 3 * N
    for k in range(N):
        j = (k + 1) % N; am = phase + 2 * np.pi * (k + .5) / N; rad = np.array([np.cos(am), np.sin(am), 0])
        F += quad(o0 + k, o0 + j, o1 + j, o1 + k); W += [rad, rad]
        F += quad(i0 + k, i0 + j, i1 + j, i1 + k); W += [-rad, -rad]
        F += quad(o1 + k, o1 + j, i1 + j, i1 + k); W += [np.array((0, 0, 1.))] * 2
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V, F
def disc(c, R, z, N=12, phase=0.0, d=(0, 0, 1.)):
    a = phase + 2 * np.pi * np.arange(N) / N; V = np.array([(c[0], c[1], z)] + [(c[0] + R * np.cos(t), c[1] + R * np.sin(t), z) for t in a], F32)
    return G.orient_dir(V, [(0, 1 + k, 1 + (k + 1) % N) for k in range(N)], d)
def lathe_y(prof, N=8, c=(0, 0), phase=None, cap_top=True):
    """surface of revolution about a vertical axis: prof = [(r, y), ...] bottom -> top; faces outward"""
    ph = np.pi / N if phase is None else phase; th = ph + 2 * np.pi * np.arange(N) / N; V = []
    for r, y in prof: V += [(c[0] + r * np.sin(t), y, c[1] + r * np.cos(t)) for t in th]
    F = []
    for i in range(len(prof) - 1): F += G.band(i * N, (i + 1) * N, N)
    V = np.array(V, np.float64); F = np.array(F, np.int64)
    # wind each band away from the axis on its outward side (for an inward-turned band, the normal follows the profile's turn)
    P = np.asarray(prof, np.float64); out = []
    for i in range(len(prof) - 1):
        dr, dy = P[i + 1] - P[i]; nr, ny = dy, -dr        # profile normal (to the right of bottom->top going outward)
        out += [(nr, ny)] * (2 * N)
    out = np.array(out); cen = V[F].mean(1); rad = cen[:, [0, 2]] - np.array(c); rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-9)
    want = np.stack([rad[:, 0] * out[:, 0], out[:, 1], rad[:, 1] * out[:, 0]], 1)
    nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    if cap_top:
        k = len(V); V = np.vstack([V, [(c[0], prof[-1][1], c[1])]]); top = (len(prof) - 1) * N
        _, Fc = G.orient_dir(V, [(k, top + i, top + (i + 1) % N) for i in range(N)], (0, 1, 0)); F = np.vstack([F, Fc])
    return V.astype(F32), F
def rock(c, w, d, h, rng, rot=0.0, y0=0.0, peak=(0, 0)):
    """a faceted boulder: base ring, shoulder ring, a 3-point top (peak shifts the top sideways)"""
    N = 6; th = rot + 2 * np.pi * np.arange(N) / N; j = rng.uniform(.85, 1.1, N)
    base = [(c[0] + w * np.cos(t) * q, y0, c[1] + d * np.sin(t) * q) for t, q in zip(th, j)]
    sh = [(c[0] + w * .8 * np.cos(t + .3) * q + peak[0] * .4, y0 + h * .62, c[1] + d * .8 * np.sin(t + .3) * q + peak[1] * .4) for t, q in zip(th, j)]
    tp = [(c[0] + w * .35 * np.cos(t) + peak[0], y0 + h, c[1] + d * .35 * np.sin(t) + peak[1]) for t in th[::2]]
    V = np.array(base + sh + tp, F32); F = []
    for k in range(N): F += [(k, (k + 1) % N, N + k), ((k + 1) % N, N + (k + 1) % N, N + k)]
    for k in range(3):
        a, b = 2 * k, (2 * k + 1); c2 = (2 * k + 2) % N
        F += [(N + a, N + b, 2 * N + k), (N + b, N + c2, 2 * N + (k + 1) % 3), (N + b, 2 * N + (k + 1) % 3, 2 * N + k)]
    F += [(2 * N, 2 * N + 1, 2 * N + 2)]
    return G.orient_out(V, F, (c[0], y0 + h * .3, c[1]))
def boulder(c, rx, rz, levels, seed, N=7):
    """a chunky faceted boulder: rings of N points at the given (y, scale) levels, each ring turned a little, a 3-point crown on top"""
    rng = np.random.default_rng(seed); th = 2 * np.pi * np.arange(N) / N + rng.uniform(0, 1); j = rng.uniform(.88, 1.1, N); rings = []
    for i, (y, k) in enumerate(levels[:-1]):
        t = th + i * .35; rings.append(np.stack([c[0] + rx * k * j * np.cos(t), np.full(N, y), c[1] + rz * k * j * np.sin(t)], 1))
    ytop, ktop = levels[-1]; a = rng.uniform(0, 1) + np.arange(3) * 2 * np.pi / 3
    crown = np.stack([c[0] + rx * ktop * np.cos(a), ytop - rng.uniform(0, .08, 3), c[1] + rz * ktop * np.sin(a)], 1)
    V = np.vstack(rings + [crown]); F = []
    for i in range(len(rings) - 1): F += G.band(i * N, (i + 1) * N, N)
    o = (len(rings) - 1) * N; cb = len(rings) * N
    for k in range(N):                    # last ring -> crown: each ring edge joins the nearest crown point
        ang = np.arctan2(V[o + k, 2] - c[1], V[o + k, 0] - c[0]); ci = int(np.argmin(np.abs(np.angle(np.exp(1j * (a - ang))))))
        ang2 = np.arctan2(V[o + (k + 1) % N, 2] - c[1], V[o + (k + 1) % N, 0] - c[0]); cj = int(np.argmin(np.abs(np.angle(np.exp(1j * (a - ang2))))))
        F.append((o + k, o + (k + 1) % N, cb + cj))
        if ci != cj: F.append((o + k, cb + cj, cb + ci))
    F.append((cb, cb + 1, cb + 2))
    return G.orient_out(V.astype(F32), F, (c[0], (levels[0][0] + ytop) / 2, c[1]))
def blade_tuft(c, n, L, seed, y=0.0):
    """a grass tuft: n spiky blades (folded, 4 triangles each) fanning up and out; sway grows to the tips"""
    rng = np.random.default_rng(seed); Vs, Fs, Ss = [], [], []; o = 0
    for k in range(n):
        a = 2 * np.pi * k / n + rng.uniform(-.4, .4); out = np.array((np.sin(a), 0, np.cos(a))); up = np.array((0, 1., 0)); s = np.cross(up, out)
        Lk = L * rng.uniform(.7, 1.15); lean = rng.uniform(.35, .75); w = .1 * rng.uniform(.8, 1.2)
        b = np.array((c[0], y, c[1])) + out * .08; m = b + out * Lk * lean * .45 + up * Lk * .55; t = b + out * Lk * lean + up * Lk * .85
        V = [b + s * w, b - s * w, m + s * w * .6 + up * .02, m - s * w * .6 + up * .02, m + out * .05 + up * .08, t]
        F = [(0, 1, 4), (0, 4, 2), (1, 3, 4), (2, 4, 5), (4, 3, 5)]
        v_, f_ = G.orient_dir(np.array(V, F32), F, out + up); Vs.append(v_); Fs.append(f_ + o); o += len(V); Ss.append(np.array([0, 0, .5, .5, .5, 1.], F32))
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss)
def flower(c, n, r, seed=0.0):
    """a pink hibiscus: five broad rounded petals (a fan of 4 triangles each) round a raised centre, facing n"""
    c = np.asarray(c, np.float64); n = np.asarray(n, np.float64); n /= np.linalg.norm(n)
    e1 = np.cross(n, (0, 1., 0)) if abs(n[1]) < .9 else np.cross(n, (1., 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    V = [c + n * .08]; F = []; sw = [0.0]; dirs = lambda a: np.cos(a) * e1 + np.sin(a) * e2
    for k in range(5):
        a = 2 * np.pi * k / 5 + seed; o = len(V)
        V += [c + r * .3 * dirs(a - .62), c + r * .82 * dirs(a - .42) + n * .04, c + r * dirs(a) + n * .06, c + r * .82 * dirs(a + .42) + n * .04, c + r * .3 * dirs(a + .62)]
        sw += [.4, .8, 1, .8, .4]; F += [(0, o, o + 1), (0, o + 1, o + 2), (0, o + 2, o + 3), (0, o + 3, o + 4)]
    V = np.array(V, F32); return G.orient_dir(V, F, n) + (np.array(sw, F32),)
# ---------------------------------------------------------------- the vines (leaf places read off the drawings: vines.json)
def vines():
    """leaves (folded, 4 triangles) at the places vines.py read off the drawn leaves, a stem through each vine, the hibiscus"""
    J = json.load(open(os.path.join(HERE, 'vines.json'))); lv = []; st = []
    rng = np.random.default_rng(3)
    for vine in J['vines']:
        pts = np.array(vine['leaves'], np.float64); nrm = np.array(vine['n'], np.float64)
        for p in pts:
            nn = nrm + rng.normal(0, .25, 3); nn /= np.linalg.norm(nn); d = np.array((0, -1., 0)) + rng.normal(0, .5, 3)
            v_, f_ = leaf(p, nn, d, .5, .44, fold=.35); lv.append((v_, f_, np.full(len(v_), .5, F32)))
        C = np.array(vine['stem'], np.float64)
        if len(C) >= 2:
            # resample the stem densely enough and sweep a 4-sided profile
            prof = np.array([(.035 * np.cos(t), .035 * np.sin(t)) for t in 2 * np.pi * np.arange(4) / 4 + np.pi / 4])
            v_, f_ = G.tube(C, prof); sw = np.repeat(np.linspace(0, .4, len(C)), 4)[:len(v_)]; st.append((v_, f_, sw.astype(F32)))
    fl = [flower(c, n, r, seed=.3) for c, n, r in J['flowers']]
    for c, n, r in J['flowers']:            # the leafy clump the flower sits in: leaves round it, a little behind, pointing out
        c = np.asarray(c, np.float64); n = np.asarray(n, np.float64); n /= np.linalg.norm(n)
        e1 = np.cross(n, (0, 1., 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        for k in range(8):
            a = 2 * np.pi * k / 8 + .2; d = np.cos(a) * e1 + np.sin(a) * e2; p = c + d * r * 1.05 - n * .06
            v_, f_ = leaf(p, n + d * .25, d, .55, .44, fold=.3); lv.append((v_, f_, np.full(len(v_), .6, F32)))
    return lv, st, fl
# ---------------------------------------------------------------- whole tower
def body_common(add, kind_window_glass):
    """everything below the belfry: plinth, shaft, ledge, sill, door, step, window (shared by both states)"""
    pw, pd, p0, p1 = D['plinth']; cw, cd, c0, c1 = D['cap']
    add('plinth', 'stone', box(-pw, pw, p0, p1, -pd, pd, skip=('-y', '+y')))
    add('cap', 'stone', box(-cw, cw, c0, c1, -cd, cd, skip=()))
    add('shaft', 'stone', tbox(D['shaft0'], D['shaft1'], top=False))
    lw, ld, l0, l1 = D['ledge']; add('ledge', 'stone', box(-lw, lw, l0, l1, -ld, ld))
    sw_, sd, s0, s1, st = D['sill']
    add('sill', 'stone', [box(-sw_, sw_, s0, s1, sd - st, sd, skip=('-y',)), box(-sw_, sw_, s0, s1, -sd, -sd + st, skip=('-y',)),
                          box(-sw_, -sw_ + st, s0, s1, -sd + st, sd - st, skip=('-y', '-z', '+z')), box(sw_ - st, sw_, s0, s1, -sd + st, sd - st, skip=('-y', '-z', '+z'))])
    # door (front of the plinth): stone arch ring, the wooden leaf a little proud of the wall, two iron straps, brass ring, step stone
    hw, ys, ya, yb, ohw, oya = D['door']
    inner = arch_curve(hw + .02, ys, ya + .02, yb, 10); outer = arch_curve(ohw, ys, oya, yb, 10)
    add('doorarch', 'stone', band(inner, outer, 'z', pd - .3, pd + .16, 1))
    leafo = arch_curve(hw, ys, ya, yb, 10)
    add('door', 'wood', slab(leafo, 'z', pd - .1, pd + .08, 1))
    add('straps', 'iron', [box(-hw + .03, hw - .03, y - .07, y + .07, pd + .07, pd + .11, skip=('-z',)) for y in (1.97, .74)])
    add('knocker', 'gold', knocker((.46, 1.27, pd + .14), .16, .045))
    add('step', 'stone', box(-1.1, 1.1, 0, .2, pd - .1, pd + .42, skip=('-y',)))
    # round window on the shaft's front face: stone ring, glass (glows on the whole tower), wooden cross
    wy, Ro, Ri = D['win']; zf = hd_at(wy)[1]
    add('winring', 'stone', disc_ring((0, wy), Ro, Ri, zf - .1, zf + .2, 12, np.pi / 12))
    add('winglass', kind_window_glass, disc((0, wy), Ri + .02, zf + .04, 12, np.pi / 12))
    add('wincross', 'wood', [box(-.06, .06, wy - Ri, wy + Ri, zf + .03, zf + .11, skip=('-z',)), box(-Ri, -.06, wy - .06, wy + .06, zf + .03, zf + .11, skip=('-z',)),
                             box(.06, Ri, wy - .06, wy + .06, zf + .03, zf + .11, skip=('-z',))])
def knocker(c, R, r, N=10, K=4):
    """a brass ring standing on the door (axis z)"""
    c = np.asarray(c, np.float64); V = []
    for i in range(N):
        a = 2 * np.pi * i / N; ctr = c + np.array((R * np.sin(a), -R * np.cos(a), 0)); rad = np.array((np.sin(a), -np.cos(a), 0))
        for j in range(K):
            b = 2 * np.pi * j / K + np.pi / 4; V.append(ctr + r * (np.cos(b) * rad + np.sin(b) * np.array((0, 0, 1.))))
    V = np.array(V); F = []; inside = []
    for i in range(N):
        for j in range(K):
            a0 = i * K + j; a1 = i * K + (j + 1) % K; b0 = ((i + 1) % N) * K + j; b1 = ((i + 1) % N) * K + (j + 1) % K
            F += quad(a0, a1, b1, b0); a = 2 * np.pi * (i + .5) / N; ci = c + np.array((R * np.sin(a), -R * np.cos(a), 0)); inside += [ci, ci]
    return G.orient_out(V, F, np.array(inside))
def belfry_whole(add):
    bw, bd, y0, y1, t = D['bel']
    fhw, fys, fya, frw, frya = D['farch']; shw, sys_, sya, srw, srya = D['sarch']
    fo = [(-bw, y0)] + [tuple(p) for p in arch_curve(fhw, fys, fya, y0, 9)] + [(bw, y0), (bw, y1), (-bw, y1)]
    so = [(-(bd - t), y0)] + [tuple(p) for p in arch_curve(shw, sys_, sya, y0, 9)] + [(bd - t, y0), (bd - t, y1), (-(bd - t), y1)]
    walls = [slab(fo, 'z', bd - t, bd, 1), slab(fo, 'z', -bd, -(bd - t), 1), slab(so, 'x', bw - t, bw, 1), slab(so, 'x', -bw, -(bw - t), 1)]
    add('belwall', 'stone', walls)
    rings = []
    for z0, z1 in ((bd - .02, bd + .08), (-bd + .02, -bd - .08)):
        rings.append(band(arch_curve(fhw, fys, fya, y0, 9), arch_curve(frw, fys, frya, y0, 9), 'z', z0, z1, 1))
    for x0, x1 in ((bw - .02, bw + .08), (-bw + .02, -bw - .08)):
        rings.append(band(arch_curve(shw, sys_, sya, y0, 9), arch_curve(srw, sys_, srya, y0, 9), 'x', x0, x1, 1))
    add('belarch', 'stone', rings)
    r0, r1 = D['rafters']; add('rafters', 'wood', tbox((r0[0], r0[1], r0[2]), (r1[0] - .14, r1[1] - .14, r1[2]), top=False, bottom=True))
    ends = []
    for xs, zface, along in ((np.linspace(-1.75, 1.75, 7), r1[1], 'x'), (np.linspace(-1.35, 1.35, 5), r1[0], 'z')):
        for sgn in (1, -1):
            for a in xs:
                c = (a, 8.42, sgn * (zface - .1)) if along == 'x' else (sgn * (zface - .1), 8.42, a)
                ex = (.13, 0, 0) if along == 'x' else (0, 0, .13); ez = (0, 0, .16) if along == 'x' else (.16, 0, 0)
                ends.append(frame_box(c, ex, (0, .17, 0), ez))
    add('rafterends', 'wood', ends)
    add('axle', 'wood', box(-.13, .13, 8.05, 8.25, -(bd - t), bd - t, skip=('-z', '+z')))
    # roof: eight-point eave (corners hang lower than the middles of the sides), slate top, a dark underside, the gold finial
    ew, ed, yc, ym, th = D['eave']
    ring = np.array([(-ew, yc, ed), (0, ym, ed), (ew, yc, ed), (ew, ym, 0), (ew, yc, -ed), (0, ym, -ed), (-ew, yc, -ed), (-ew, ym, 0)])
    lo = ring - np.array((0, th, 0)); ap = np.array((0, D['apex'], 0)); bot = np.array((0, D['rafters'][1][2] - .02, 0))
    mw, md, my = D['mid']; mid = np.array([(-mw, my, md), (0, my + .08, md), (mw, my, md), (mw, my + .08, 0), (mw, my, -md), (0, my + .08, -md), (-mw, my, -md), (-mw, my + .08, 0)])
    V = np.vstack([ring, lo, mid, ap, bot]); N = 8; F = []
    for k in range(N):
        j = (k + 1) % N; F += [(24, 16 + k, 16 + j)]; F += quad(k, j, 16 + j, 16 + k); F += quad(k, j, N + j, N + k); F += [(25, N + j, N + k)]
    v_, f_ = G.orient_out(V, F, (0, 9.3, 0))
    under = (f_ == 25).any(1)
    add('roof', 'slate', (v_, f_[~under])); add('roofunder', 'wood', (v_, f_[under]))
    f0, f1, f2, f3, fr = D['fin']
    add('finial', 'gold', [lathe_y([(.15, f0), (.13, f1), (.06, f1 + .02), (fr, f2), (.0, f3)], 6, cap_top=False)])
def bell_parts(add):
    """the bell (its own piece, hung from the axle at the pivot): bronze body, the dark mouth inside, iron hanger, clapper"""
    prof = [(.72, 6.98), (.76, 7.04), (.60, 7.22), (.48, 7.45), (.45, 7.65), (.36, 7.83), (.2, 7.92)]
    add('bell', 'bronze', lathe_y(prof, 10, cap_top=True))
    inn = [(.66, 7.01), (.44, 7.45), (.0, 7.75)]
    v_, f_ = lathe_y(inn, 10, cap_top=False); add('bellmouth', 'bronze', (v_, f_[:, ::-1]))
    add('hanger', 'iron', box(-.09, .09, 7.9, 8.06, -.12, .12, skip=()))
    add('clapper', 'bronze', [lathe_y([(.03, 6.78), (.13, 6.82), (.15, 6.92), (.06, 7.02), (.05, 7.6)], 6, cap_top=True)])
# ---------------------------------------------------------------- the ruin (sunk state): ragged courses of whole blocks
COURSE = (6.98, 7.39, 7.80, 8.21, 8.62, 9.03)
S_FLOOR = 6.6           # the belfry floor (the ledge's top inside the sill ring)
def ruin_blocks():
    """corner pillars of the broken belfry as stacks of whole, solid blocks (no gaps). Each course of a pillar = a front/back block
    (along x) and a side block (along z); every block sits a few cm in or out, the top stone of each pillar is knocked askew. How many
    courses survive at each corner was read off the two sunk drawings (front-left stands tallest with a piece of the arch)"""
    bw, bd, y0, y1, t = D['bel']; fhw = D['farch'][0]; shw = D['sarch'][0]; B = []; rng = np.random.default_rng(4)
    keep = {(-1, 1): (5, 4), (1, 1): (5, 3), (1, -1): (3, 2), (-1, -1): (3, 2)}        # (sx, sz): courses of the x-block, of the z-block
    def blk(x0, x1, ya, yb, z0, z1, top):
        jx, jz = rng.uniform(-.05, .05, 2); c = np.array(((x0 + x1) / 2 + jx, (ya + yb) / 2, (z0 + z1) / 2 + jz)); h = np.array(((x1 - x0) / 2, (yb - ya) / 2, (z1 - z0) / 2))
        if not top: return box(c[0] - h[0], c[0] + h[0], ya, yb, c[2] - h[2], c[2] + h[2])
        a = rng.uniform(-.2, .2); b_ = rng.uniform(-.15, .15)        # knocked askew
        ex = np.array((np.cos(a), np.sin(b_), np.sin(a))) * h[0]; ey = np.array((-np.sin(b_), 1, 0)) * h[1]; ez = np.array((-np.sin(a), 0, np.cos(a))) * h[2]
        return frame_box(c + (0, .03, 0), ex, ey, ez)
    for (sx, sz), (nx, nz) in keep.items():
        for k in range(nx):
            x0, x1 = sorted((sx * fhw, sx * bw)); z0, z1 = sorted((sz * (bd - t), sz * bd)); B.append(blk(x0, x1, COURSE[k], COURSE[k + 1], z0, z1, k == nx - 1))
        for k in range(nz):
            z0, z1 = sorted((sz * shw, sz * (bd - t))); x0, x1 = sorted((sx * (bw - t), sx * bw)); B.append(blk(x0, x1, COURSE[k], COURSE[k + 1], z0, z1, k == nz - 1))
    # the piece of the front arch left on the front-left pillar: two chunky wedge stones reaching over the opening
    # (voussoirs following the arch from the pillar's top up and over toward the middle, each a whole stone .4 m deep)
    for i, (cx, cy, ang) in enumerate(((-.95, COURSE[5] + .14, .35), (-.5, COURSE[5] + .36, .15), (-.04, COURSE[5] + .42, -.12))):
        ex = np.array((np.cos(ang), np.sin(ang), 0)) * .25; ey = np.array((-np.sin(ang), np.cos(ang), 0)) * .22
        B.append(frame_box((cx, cy, bd - t / 2 + (.02 if i % 2 else -.02)), ex, ey, (0, 0, t / 2 - .01 * i)))
    # fallen blocks lying on the ledge and inside on the floor
    B.append(frame_box((-.25, S_FLOOR + .2, -.25), (.34, 0, .1), (0, .2, 0), (-.08, 0, .28)))
    B.append(frame_box((.45, S_FLOOR + .17, .25), (.26, 0, -.08), (0, .17, 0), (.06, 0, .24)))
    B.append(frame_box((1.62, D['sill'][3] + .15, .6), (.2, 0, .05), (0, .15, 0), (-.04, 0, .2)))
    return B
def lean_matrix(az, ax, tw=0.0):
    """turn the tower by tw about its own upright axis (three.js rotation.y sense), lean it by az toward +x, then by ax toward -z"""
    cz, sz = np.cos(-az), np.sin(-az); cx, sx = np.cos(-ax), np.sin(-ax); cy, sy = np.cos(tw), np.sin(tw)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return Rx @ Rz @ Ry
SUNK_ROCKS = [((-3.25, .5), .74, .64, 1.5, 21), ((-2.1, 1.95), .48, .42, .45, 22), ((3.55, -1.0), .74, .66, .78, 23), ((1.0, -3.0), .72, .68, 1.05, 24)]   # (x, z), rx, rz, height above the water, seed
WHOLE_ROCKS = [((-2.5, 1.0), .72, .62, .92, (.05, 0)), ((2.6, -1.15), .78, .9, 1.2, (0, 0))]
GRASS = [((-3.55, 1.5), 7, .95, 11), ((-1.75, 2.15), 6, .75, 12), ((1.5, 2.15), 6, .8, 13), ((3.3, 1.2), 7, .95, 14), ((3.05, -.35), 6, .8, 15),
         ((2.9, -2.6), 7, .95, 16), ((-2.95, -1.4), 5, .8, 17), ((0.2, -2.3), 5, .75, 18), ((-1.2, -2.2), 5, .7, 19)]
def build(state='whole', details=True):
    out = []
    def addp(name, kind, piece, vf, sway=None):
        if isinstance(vf, list): vf = G.merge(vf)
        v = np.asarray(vf[0], F32); f = np.asarray(vf[1], np.int64)
        used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; f = rm[f]
        sw = None if sway is None else np.asarray(sway, F32)[used]
        out.append((name, kind, piece, v, f, sw))
    pre = 'w_' if state == 'whole' else 's_'
    body = 'whole' if state == 'whole' else 'sunk'; plants = 'wplant' if state == 'whole' else 'splant'
    add = lambda n, k, vf, sw=None: addp(pre + n, k, body, vf, sw)
    body_common(add, 'glass' if state == 'whole' else 'darkglass')
    if state == 'whole':
        belfry_whole(add)
        bell_parts(lambda n, k, vf, sw=None: addp(n, k, 'bell', vf, sw))
    else:
        add('ruin', 'ruin', ruin_blocks())
    if details:
        lv, st, fl = vines()
        addp(pre + 'leaves', 'leaf', plants, G.merge([l[:2] for l in lv]), np.concatenate([l[2] for l in lv]))
        addp(pre + 'stems', 'leaf', plants, G.merge([l[:2] for l in st]), np.concatenate([l[2] for l in st]))
        addp(pre + 'flower', 'flower', plants, G.merge([l[:2] for l in fl]), np.concatenate([l[2] for l in fl]) * .6)
    if state == 'whole':
        add('rocks', 'rock', [boulder(c, w, d, [(0.0, 1.0), (h * .45, .97), (h * .85, .62), (h, .3)], 30 + i) for i, (c, w, d, h, pk) in enumerate(WHOLE_ROCKS)])
        if details:
            gs = [blade_tuft(c, n, L, s) for c, n, L, s in GRASS]
            addp(pre + 'grass', 'grass', plants, G.merge([g[:2] for g in gs]), np.concatenate([g[2] for g in gs]))
        return out
    # ---- sunk: lean the tower about its base centre, lift it so its lowest corner rests on y = 0; the rocks stand on y = 0
    L = lean_cfg(); M = lean_matrix(L['az'], L['ax'], L.get('tw', 0.0)); tw = []
    for (n, k, pc, v, f, sw) in out: tw.append((n, k, pc, (v.astype(np.float64) @ M.T).astype(F32), f, sw))
    low = min(float(v[:, 1].min()) for n, k, pc, v, f, sw in tw if pc == body); lift = np.array((0, -low, 0), F32)
    out = [(n, k, pc, v + lift, f, sw) for (n, k, pc, v, f, sw) in tw]
    W = L.get('W', 1.45); rk = []
    for c, rx, rz, hv, sd in SUNK_ROCKS:      # boulders standing on the lake bed, their rounded tops out of the water
        top = W + hv; rk.append(boulder(c, rx, rz, [(0.0, .82), (W - .25, 1.0), (W + hv * .45, .96), (top - .14, .6), (top, .3)], sd))
    addp('s_rocks', 'rock', body, rk)
    return out

