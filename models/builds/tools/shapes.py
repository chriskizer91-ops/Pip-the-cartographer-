# Parametric faceted game shapes for the builds group (fence, signpost, bounce mushroom, torch, windmill). Units: the game's;
# base at y = 0, front = +z. Every builder returns {part: (v, f)} with faces wound outward. fit.py fits the parameters (and each
# drawing's camera) to the drawn outlines; sculpt.py builds the game meshes and the dense sculpt from them.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def quad(a, b, c, d): return [(a, b, c), (a, c, d)]
def box(x0, x1, y0, y1, z0, z1, skip=()):
    """axis box; skip = faces to leave out ('-y', '+y', '-x', '+x', '-z', '+z')"""
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], F32)
    FC = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    F = []
    for k, q in FC.items():
        if k not in skip: F += quad(*q)
    return G.orient_out(V, F, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
def xform(vf, M=None, t=(0, 0, 0)):
    v, f = vf; v = np.asarray(v, np.float64)
    if M is not None: v = v @ np.asarray(M, np.float64).T
    return (v + np.asarray(t, np.float64)).astype(F32), f
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def frame_box(c, ex, ey, ez):
    """oriented box: centre c, half-axis vectors ex, ey, ez"""
    c, ex, ey, ez = (np.asarray(a, np.float64) for a in (c, ex, ey, ez))
    V = np.array([c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], F32)
    F = []
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): F += quad(*q)
    return G.orient_out(V, F, c)
def beam(a, b, w, t, up=(0, 0, 1.)):
    """box beam from point a to point b, width w (across, in the plane), thickness t (along up)"""
    a, b, up = (np.asarray(x, np.float64) for x in (a, b, up)); d = b - a; L = np.linalg.norm(d); d /= L
    s = np.cross(up, d); s /= np.linalg.norm(s); u = np.cross(d, s)
    return frame_box((a + b) / 2, d * L / 2, s * w / 2, u * t / 2)
def pyramid(c, n, t, r, h, K=4, rot=0.0, sink=.25):
    """K-sided pyramid standing on a surface (a rivet head): base centre c, surface normal n, tangent t, base radius r, height h"""
    n = np.asarray(n, np.float64); n /= np.linalg.norm(n); t = np.asarray(t, np.float64); t = t - n * np.dot(t, n); t /= np.linalg.norm(t); b = np.cross(n, t)
    a = rot + 2 * np.pi * np.arange(K) / K
    V = [np.asarray(c) + r * (np.cos(x) * t + np.sin(x) * b) - n * r * sink for x in a] + [np.asarray(c) + n * h]
    F = [(K, k, (k + 1) % K) for k in range(K)]
    return G.orient_out(np.array(V), F, np.asarray(c) - n * r)
def stud(c, n, t, r, h, K=6, rot=0.0, top=.55):
    """faceted rivet: K-sided frustum (base sunk a little into the surface) with a flat top of radius top*r"""
    n = np.asarray(n, np.float64); n /= np.linalg.norm(n); t = np.asarray(t, np.float64); t = t - n * np.dot(t, n); t /= np.linalg.norm(t); b = np.cross(n, t)
    a = rot + 2 * np.pi * np.arange(K) / K; c = np.asarray(c, np.float64)
    V = [c + r * (np.cos(x) * t + np.sin(x) * b) - n * r * .2 for x in a] + [c + top * r * (np.cos(x) * t + np.sin(x) * b) + n * h for x in a] + [c + n * h * 1.08]
    F = G.band(0, K, K) + [(2 * K, K + k, K + (k + 1) % K) for k in range(K)]
    return G.orient_out(np.array(V), F, c - n * r)
def extrude(poly, tris, z0, z1):
    """extrude a 2D polygon (x, y) along z from z0 to z1; tris = triangulation of the polygon (index triples)"""
    n = len(poly); V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]; F = []
    for i in range(n): j = (i + 1) % n; F += quad(i, j, n + j, n + i)
    V = np.array(V, F32); F = np.array(F, np.int64)
    # side walls: outward = away from the polygon interior along the edge normal
    P = np.asarray(poly, np.float64); c = P.mean(0)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); sgn = 1 if area > 0 else -1
    want = []
    for i in range(n):
        j = (i + 1) % n; e = P[j] - P[i]; nn = np.array([e[1], -e[0]]) * sgn; want += [np.r_[nn, 0]] * 2
    want = np.array(want); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * want).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    T = np.array(tris, np.int64); Fb = T.copy(); Ft = T + n
    _, Fb = G.orient_dir(V, Fb, (0, 0, -1)); _, Ft = G.orient_dir(V, Ft, (0, 0, 1))
    return V, np.vstack([F, Fb, Ft])
def revolve(prof, N, phase=0.0, top=False, bottom=False):
    """surface of revolution: prof = [(r, y), ...] traversed so the outward side is on the right of the direction of travel
    (bottom -> top for an outside wall). N sides, ring k at angle phase + 360 k / N (deg, from +z toward +x). Faces are flat
    trapezoids between rings (rings share the phase). top / bottom: close the last / first ring with a fan."""
    a = np.radians(phase) + 2 * np.pi * np.arange(N) / N; V = []
    for r, y in prof: V += [(r * np.sin(x), y, r * np.cos(x)) for x in a]
    F = []; W = []
    for i in range(len(prof) - 1):
        (r0, y0), (r1, y1) = prof[i], prof[i + 1]; n2 = np.array([y1 - y0, -(r1 - r0)])
        if r0 < 1e-9 and r1 < 1e-9: continue
        for k in range(N):
            j = (k + 1) % N; am = a[k] + np.pi / N; w = np.array([n2[0] * np.sin(am), n2[1], n2[0] * np.cos(am)])
            if r0 < 1e-9: F.append((i * N + k, (i + 1) * N + k, (i + 1) * N + j)); W.append(w)
            elif r1 < 1e-9: F.append((i * N + k, i * N + j, (i + 1) * N + k)); W.append(w)
            else: F += quad(i * N + k, i * N + j, (i + 1) * N + j, (i + 1) * N + k); W += [w, w]
    V = np.array(V, F32)
    if top:
        c = len(V); V = np.vstack([V, [[0, prof[-1][1], 0]]]); o = (len(prof) - 1) * N
        for k in range(N): F.append((c, o + k, o + (k + 1) % N)); W.append(np.array([0, 1., 0]))
    if bottom:
        c = len(V); V = np.vstack([V, [[0, prof[0][1], 0]]])
        for k in range(N): F.append((c, k, (k + 1) % N)); W.append(np.array([0, -1., 0]))
    F = np.array(F, np.int64); W = np.array(W); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (nf * W).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V.astype(F32), F
def rev_radius(prof, N, phase, y, ang):
    """radius of the faceted revolve surface at height y and angle ang (rad) (outer wall part of prof only: y increasing)"""
    ys = np.array([p[1] for p in prof]); rs = np.array([p[0] for p in prof]); r = np.interp(y, ys, rs)
    step = 2 * np.pi / N; a0 = np.radians(phase); k = np.floor((ang - a0) / step); mid = a0 + (k + .5) * step
    return r * np.cos(np.pi / N) / np.cos(ang - mid)
def leaf(c, n, d, L, w, fold=.25):
    """ivy leaf: a pointed diamond (4 triangles) lying on a surface: centre c, surface normal n, pointing along d, length L, width w"""
    c, n, d = (np.asarray(x, np.float64) for x in (c, n, d)); n /= np.linalg.norm(n); d = d - n * np.dot(d, n); d /= np.linalg.norm(d); s = np.cross(n, d)
    V = [c - d * L * .45, c + d * L * .55, c + s * w / 2 + n * w * fold * .3, c - s * w / 2 + n * w * fold * .3, c + n * w * fold]
    F = [(0, 4, 2), (4, 1, 2), (0, 3, 4), (4, 3, 1)]
    return G.orient_dir(np.array(V, F32), F, n)
# ================================================================ fence
FENCE0 = dict(pw=.145, hp=.88, cw=.18, chh=.17, pyr=.15, span=1.24, rh=.26, rt=.055, ry1=.70, ry2=.26)
def fence_parts(P, span=None):
    span = P['span'] if span is None else span; out = {}
    for side, sx in (('L', -1), ('R', 1)):
        x = sx * span / 2; pw, cw = P['pw'], P['cw']; y1 = P['hp']; y2 = y1 + P['chh']
        post = box(x - pw, x + pw, 0, y1 + .01, -pw, pw, skip=('-y', '+y'))
        cap = box(x - cw, x + cw, y1, y2, -cw, cw, skip=('+y',))
        V = np.array([(x - cw, y2, -cw), (x + cw, y2, -cw), (x + cw, y2, cw), (x - cw, y2, cw), (x, y2 + P['pyr'], 0)], F32)
        pyr = G.orient_out(V, [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)], (x, y2, 0))
        out['post' + side] = G.merge([post, cap, pyr])
    rails = []
    for yc in (P['ry1'], P['ry2']):
        rails.append(box(-span / 2 + P['pw'] * .5, span / 2 - P['pw'] * .5, yc - P['rh'] / 2, yc + P['rh'] / 2, -P['rt'], P['rt'], skip=('-x', '+x')))
    out['rails'] = G.merge(rails)
    return out
# ================================================================ signpost
SIGN0 = dict(pw=.12, hp=1.57, pyr=.13, xl=-.45, xh=.36, xt=.88, bh=.22, hh=.41, by=1.06, tilt=.13, bt=.07)
def arrow_poly(P):
    xl, xh, xt, bh, hh = P['xl'], P['xh'], P['xt'], P['bh'], P['hh']
    poly = [(xl, -bh), (xh, -bh), (xh, -hh), (xt, 0), (xh, hh), (xh, bh), (xl, bh)]
    tris = [(0, 1, 5), (0, 5, 6), (2, 3, 4), (1, 2, 4), (1, 4, 5)]
    return poly, tris
def sign_board_xf(P):
    """board frame -> sign frame: tilt about z, raised to by, set against the post's front"""
    return rot_z(P['tilt']), np.array([0, P['by'], 0])
def sign_parts(P):
    pw = P['pw']; out = {}
    post = box(-pw, pw, 0, P['hp'], -pw, pw, skip=('-y', '+y'))
    V = np.array([(-pw, P['hp'], -pw), (pw, P['hp'], -pw), (pw, P['hp'], pw), (-pw, P['hp'], pw), (0, P['hp'] + P['pyr'], 0)], F32)
    out['post'] = G.merge([post, G.orient_out(V, [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)], (0, P['hp'], 0))])
    poly, tris = arrow_poly(P); M, t = sign_board_xf(P)
    out['board'] = xform(extrude(poly, tris, pw, pw + P['bt']), M, t)
    return out
# ================================================================ bounce mushroom
MUSH0 = dict(rt=.22, yt=.31, rw=.235, yw=.2, rb=.37, yb=.1, rb2=.36, yb2=.035, rb3=.33,
             ru=.23, yu=.33, R1=.56, y1=.40, R2=.64, y2=.56, R3=.57, y3=.82, R4=.36, y4=1.02, R5=.12, y5=1.1)
MUSH_N_CAP, MUSH_N_STEM = 16, 12
def mush_cap_prof(P):
    return [(P['ru'], P['yu']), (P['R1'], P['y1']), (P['R2'], P['y2']), (P['R3'], P['y3']), (P['R4'], P['y4']), (P['R5'], P['y5'])]
def mush_stem_prof(P):
    return [(P['rb3'], 0), (P['rb2'], P['yb2']), (P['rb'], P['yb']), (P['rw'], P['yw']), (P['rt'], P['yt']), (P['rt'] * .98, P['yu'] + .02)]
def mush_parts(P, phase_cap=0.0, phase_stem=0.0):
    return {'cap': revolve(mush_cap_prof(P), MUSH_N_CAP, phase_cap, top=True), 'stem': revolve(mush_stem_prof(P), MUSH_N_STEM, phase_stem)}
# ================================================================ torch
TORCH0 = dict(st=.17, sh=.17, cb=.136, cb0=.15, cb1=.33, pw=.075, p1=1.08, mb=.102, mb0=.72, mb1=.88, uc=.09, uc0=1.06, uc1=1.17,
              r0=.2, br=.28, b0=1.25, b1=1.36, tr=.34, t0=1.46, t1=1.57, sl=.035)
TORCH_N = 8
def torch_parts(P):
    out = {}; st = P['st']; g = .012; parts = []
    # four corner stones (a square plinth with gaps between them), a little uneven
    hs = [P['sh'], P['sh'] * .93, P['sh'] * 1.04, P['sh'] * .96]
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        x0, x1 = sorted((sx * g, sx * st)); z0, z1 = sorted((sz * g, sz * st)); parts.append(box(x0, x1, 0, hs[k], z0, z1, skip=('-y',)))
    out['stones'] = G.merge(parts)
    iron = [box(-P['cb'], P['cb'], P['cb0'], P['cb1'], -P['cb'], P['cb'], skip=('-y',)),
            box(-P['mb'], P['mb'], P['mb0'], P['mb1'], -P['mb'], P['mb'], skip=()),
            box(-P['uc'], P['uc'], P['uc0'], P['uc1'], -P['uc'], P['uc'], skip=('+y',))]
    out['iron'] = G.merge(iron)
    out['post'] = box(-P['pw'], P['pw'], P['cb1'] - .01, P['uc0'] + .01, -P['pw'], P['pw'], skip=('-y', '+y'))
    # brazier: a flared bowl from the collar to the bottom ring, the bottom ring, slats, the top ring (octagonal, a face toward the camera)
    N = TORCH_N; ph = 0.0
    bowl = revolve([(P['uc'] * 1.15, P['uc1'] - .005), (P['br'] * .92, P['b0'])], N, ph)
    ring = lambda r, y0, y1, w: revolve([(r - w, y1), (r - w, y0), (r, y0), (r, y1), (r - w, y1)], N, ph)
    out['brazier'] = G.merge([bowl, ring(P['br'], P['b0'], P['b1'], .05), ring(P['tr'], P['t0'], P['t1'], .05)])
    sl = []; a = np.radians(ph) + 2 * np.pi * np.arange(N) / N
    for k in range(N):
        aa = a[k]; d = np.array([np.sin(aa), 0, np.cos(aa)]); r0, r1 = P['br'] - .025, P['tr'] - .025
        A = d * r0 * np.cos(np.pi / N) + [0, P['b1'] - .01, 0]; B = d * r1 * np.cos(np.pi / N) + [0, P['t0'] + .01, 0]
        sl.append(beam(A, B, P['sl'] * 1.4, P['sl'], up=d))
    out['slats'] = G.merge(sl)
    # the fire bed inside the basket (glows): a low octagonal dome
    out['embers'] = revolve([(P['br'] * .9, P['b0'] + .03), (P['br'] * .6, P['b1'] + .03), (0, P['b1'] + .07)], N, ph + 22.5)
    return out
# ================================================================ windmill
MILL0 = dict(r0=1.86, rm=1.5, r1=1.31, ht=3.0, bandY=2.2, bandH=.2, bandR=1.58, eave=1.70, ey=2.92, apex=5.17, fin=5.5,
             hubY=3.61, hubZ=1.95, sailR=2.25, sailIn=.62, sailW=.78)
MILL_N = 16; MILL_PH = 180.0 / 16            # tower: 16 faces, one facing the front (the door)
MILL_NR = 12                                 # roof
MILL_ROOF_TIERS = 4
def mill_r_at(P, y):
    return float(np.interp(y, [0, P['bandY'], P['ht']], [P['r0'], P['rm'], P['r1']]))
def mill_tower(P):
    return revolve([(P['r0'], 0), (P['rm'], P['bandY']), (P['r1'], P['ht']), (P['r1'] * .5, P['ht'] + .4)], MILL_N, MILL_PH)
def mill_band(P):
    y0, y1 = P['bandY'] - P['bandH'] / 2, P['bandY'] + P['bandH'] / 2; R = P['bandR']; ri = mill_r_at(P, y0) * .97
    return revolve([(ri, y0), (R, y0), (R, y1), (mill_r_at(P, y1) * .97, y1)], MILL_N, MILL_PH)
def mill_roof(P):
    """stepped cone: tiers whose lower edges overhang the tier below; the top tier runs to the apex"""
    T = MILL_ROOF_TIERS; ys = np.linspace(P['ey'], P['apex'], T + 1); rs = P['eave'] * (P['apex'] - ys) / (P['apex'] - P['ey'])
    prof = []
    for i in range(T):
        y0, y1 = ys[i], ys[i + 1]; r0, r1 = rs[i], rs[i + 1]
        lip = .1 * (1 - i / T) + .04
        prof += [(r0 - lip * 1.2, y0 + .06), (r0, y0 - .02)] if i == 0 else [(r0 - lip * 1.1, y0 + .02), (r0 + .02, y0 - .04)]
        if i < T - 1: prof.append((r1 + lip * .4, y1 - .01))
    prof.append((0, P['apex']))
    return revolve(prof, MILL_NR, 15.0)
def mill_finial(P):
    y0 = P['apex'] - .1; return revolve([(.17, y0), (.2, y0 + .08), (.13, y0 + .17), (0, P['fin'])], 8, 22.5)
def mill_sail(P):
    """one sail in its own frame: arm along +y from the hub axis, sail plane x-y, front toward +z. The spar runs from the hub
    through the middle of the sail (as drawn); the cloth frame has two long rails and four cross bars (3 x 2 cloth panels)."""
    R, r0, W = P['sailR'], P['sailIn'], P['sailW']; t = .075; parts = []; h = W / 2
    parts.append(beam((0, .12, 0), (0, R, 0), .1, t))                                # spar, through the middle of the sail
    for x in (-h, h): parts.append(beam((x, r0, -.004), (x, R, -.004), .08, t * .9))  # the frame's two long rails
    for y in np.linspace(r0, R, 4): parts.append(beam((-h - .03, y, .006), (h + .03, y, .006), .075, t * 1.1, up=(0, 0, 1)))   # cross bars
    cl = np.array([(-h, r0, -.02), (h, r0, -.02), (h, R, -.02), (-h, R, -.02)], F32)
    parts.append(G.orient_dir(cl, [(0, 1, 2), (0, 2, 3)], (0, 0, 1)))
    parts.append(G.orient_dir(cl - [0, 0, .008], [(0, 1, 2), (0, 2, 3)], (0, 0, -1)))
    return G.merge(parts)
def mill_hub(P):
    v, f = revolve([(.05, -.12), (.24, -.12), (.26, .06), (.2, .12), (.06, .12)], 8, 22.5)
    v = np.asarray(v, np.float64)[:, [0, 2, 1]]; v[:, 2] *= 1                        # axis along z
    v, f = G.orient_out(v.astype(F32), f, (0, 0, 0))
    bolt = stud((0, 0, .12), (0, 0, 1), (1, 0, 0), .09, .07, K=6, rot=np.radians(30), top=.5)
    return G.merge([(v, f), bolt])
def mill_sails(P, angs):
    """the four sails on the hub; angs = each arm's angle (rad, from +y toward +x as seen from the front)"""
    s = mill_sail(P); out = []
    for a in angs: out.append(xform(s, rot_z(-a)))
    return xform(G.merge(out), None, (0, P['hubY'], P['hubZ']))
def mill_parts(P, angs=None):
    if angs is None: angs = [np.radians(45 + 90 * k) for k in range(4)]
    out = {'tower': mill_tower(P), 'band': mill_band(P), 'roof': mill_roof(P), 'finial': mill_finial(P)}
    out['hub'] = xform(mill_hub(P), None, (0, P['hubY'], P['hubZ'] + .06)); out['sails'] = mill_sails(P, angs)
    return out
# ---------------------------------------------------------------- windmill upgrade (Windmill Rise): sail boards, cap balcony, windshaft
# None of these are in the drawing; fit.py never sees them (mill_parts above is unchanged), sculpt.py adds them after the fit.
MILL_HUBZ = 2.38          # the hub and sails stand this far in front of the tower's axis (was 1.82), so the sails sweep clear of the balcony
MILL_BOARD = dict(w=.575, d=.45, t=.03, rp=1.52, zpin=.0, z0=.30, rail_h=.125, post=.026, rail_w=.026, rail_t=.024, stub=.022)   # Ferris seat (1x units; the game model is 4x)
MILL_BALC = dict(depth=.80, t=.10, lift=.012, rail_h=.34, post=.075, rail_w=.075, rail_t=.06, joist_w=.09, joist_h=.10)
def mill_board(P):
    """one level board (a Ferris-wheel seat), in its own frame: origin = the pin on the sail's front face (the board pivot, on the sail's
    spar where its third cross bar crosses it, rp out along the arm), x across, y up (always level in the game), z out in front. The
    plank lies wholly in front of the hub's bolt (z0), so it never meets a sail, the hub, the shaft or the balcony; a 6-sided pin runs
    from the sail into the plank's back edge; a low rail on posts along each side."""
    B = MILL_BOARD; w, d, t, z0 = B['w'], B['d'], B['t'], B['z0']; z1 = z0 + d; parts = [box(-w / 2, w / 2, -t / 2, t / 2, z0, z1)]
    v, f = revolve([(B['stub'], B['zpin'] - .01), (B['stub'], z0 + .02)], 6, 0.0); v = np.asarray(v, np.float64)[:, [0, 2, 1]]   # along z
    c = np.stack([np.zeros(len(f)), np.zeros(len(f)), v[np.asarray(f)].mean(1)[:, 2]], 1); parts.append(G.orient_out(v.astype(F32), f, c))
    pw, rw, rh = B['post'] / 2, B['rail_w'] / 2, B['rail_h']
    for sx in (-1, 1):
        x = sx * (w / 2 - rw)
        for z in (z0 + .045, z1 - .045): parts.append(box(x - pw, x + pw, t / 2 - .005, rh - B['rail_t'] + .005, z - pw, z + pw, skip=('-y', '+y')))
        parts.append(box(x - rw, x + rw, rh - B['rail_t'], rh, z0 + .02, z1 - .02))
    return G.merge(parts)
def mill_board_pin(P, a):
    """the board pivot (pin) in the model frame for a sail at angle a (rad, from +y toward +x as seen from the front)"""
    return np.array([np.sin(a) * MILL_BOARD['rp'], P['hubY'] + np.cos(a) * MILL_BOARD['rp'], P['hubZ'] + MILL_BOARD['zpin']])
def mill_balcony_dims(P):
    B = MILL_BALC; y1 = P['bandY'] + P['bandH'] / 2 + B['lift']; y0 = y1 - B['t']
    rIn = mill_r_at(P, y1)                                   # the tower's corner radius at the deck top
    flat = rIn + B['depth']; ro = flat / np.cos(np.pi / MILL_N)  # deck: 0.8 deep at the middle of each of its 16 sides
    rr = (flat - .05) / np.cos(np.pi / MILL_N)               # rail / post line (corner radius), 5 cm in from the deck edge
    return dict(y0=y0, y1=y1, rIn=rIn, ro=ro, rr=rr, flat=flat, top=y1 + B['rail_h'])
def mill_balcony(P):
    """ring deck on the timber band (16 sides like the tower), 16 posts at the corners, a 16-sided top rail, 12 joists under the deck
    in line with the drawn beam ends"""
    B = MILL_BALC; D = mill_balcony_dims(P); y0, y1 = D['y0'], D['y1']; ri = mill_r_at(P, y0) * .97
    deck = revolve([(ri, y0), (D['ro'], y0), (D['ro'], y1), (mill_r_at(P, y1) * .97, y1)], MILL_N, MILL_PH)
    hw = B['rail_w'] / 2; ry1 = D['top']; ry0 = ry1 - B['rail_t']
    rail = revolve([(D['rr'] - hw, ry0), (D['rr'] + hw, ry0), (D['rr'] + hw, ry1), (D['rr'] - hw, ry1), (D['rr'] - hw, ry0)], MILL_N, MILL_PH)
    posts = []; angs = np.radians(MILL_PH) + 2 * np.pi * np.arange(MILL_N) / MILL_N
    for a in angs:
        out = np.array([np.sin(a), 0, np.cos(a)]); side = np.array([np.cos(a), 0, -np.sin(a)]); c = out * D['rr'] + [0, (y1 + ry0) / 2 + .005, 0]
        v, f = frame_box(c, side * B['post'] / 2, np.array([0, 1., 0]) * ((ry0 - y1) / 2 + .015), out * B['post'] / 2)
        f = np.asarray(f); nrm = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f[np.abs(nrm[:, 1]) < 1e-6 * np.abs(nrm).max() + 1e-9]
        posts.append((v, f))                                  # no top / bottom faces (inside the rail and the deck)
    joists = []
    for k in range(12):
        a = np.radians(15 + 30 * k); out = np.array([np.sin(a), 0, np.cos(a)]); side = np.array([np.cos(a), 0, -np.sin(a)])
        r0, r1 = mill_r_at(P, y0) * .92, D['flat'] - .04; c = out * (r0 + r1) / 2 + [0, y0 - B['joist_h'] / 2 + .004, 0]
        v, f = frame_box(c, side * B['joist_w'] / 2, np.array([0, 1., 0]) * B['joist_h'] / 2, out * (r1 - r0) / 2)
        f = np.asarray(f); cen = v[f].mean(1); f = f[~((cen - c) @ -out > (r1 - r0) / 2 - 1e-4)]   # the inner end is inside the wall
        joists.append((v, f))
    return {'deck': deck, 'rail': G.merge([rail] + posts), 'joists': G.merge(joists)}
def mill_axle(P):
    """the windshaft: an 8-sided wooden shaft from inside the roof out to the back of the hub (along z)"""
    z0, z1 = 1.0, P['hubZ'] - .04
    v, f = revolve([(.11, z0), (.11, z1)], 8, 22.5); v = np.asarray(v, np.float64)[:, [0, 2, 1]]   # axis along z
    v[:, 1] += P['hubY']; c = np.stack([np.zeros(len(f)), np.full(len(f), P['hubY']), np.asarray(v)[np.asarray(f)].mean(1)[:, 2]], 1)
    return G.orient_out(v.astype(F32), f, c)
