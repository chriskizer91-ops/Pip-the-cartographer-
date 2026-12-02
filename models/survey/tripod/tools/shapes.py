# Faceted game shapes of the surveyor's tripod (base at y = 0, the head's axis at x = z = 0, facing +z, 1 unit = 1 m at fit scale).
# Every builder returns (v, f) with faces wound outward; parts(P) returns {part: (v, f)} from one parameter dict P (fit.py).
#  stand parts (still): legs (3 square timbers), braces (2, front collars to the back collar), hub (dark wood octagon under the cap),
#                       brass (octagonal cap, 3 leg clamps, 3 collars, 3 foot ferrules), rivets (6-sided domes on the clamps/collars)
#  yoke  (turns with the aim's yaw): brass post on the cap + the round pivot boss (knob) with its dome
#  glass (turns with yaw and pitch about the boss axis): tubeW (red-brown wood body), tubeB (brass eyepiece, draw tube, rings, bands,
#        objective hood), lens (blue faceted disc on the hood's front)
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_axis(k, a):
    k = np.asarray(k, np.float64); k = k / np.linalg.norm(k); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def az(a): return np.array([np.sin(a), 0., np.cos(a)])
P0 = dict(
    yh=1.13,            # top of the brass cap
    rc=.215, tc=.05,    # cap half-width across flats, thickness
    rh=.135, hh=.15,    # dark hub under the cap: half-width, height
    rt=.19, yt=.06,     # leg tops: radius from the axis, depth below the cap's underside
    r=.60, rb=.47,      # foot radius (front legs, back leg)
    wl=.13,             # leg side
    lt=np.radians(30),  # front legs' section turn (the riveted face looks 30 deg off the front)
    ca=.085, ct=.105, cr=.08,  # leg clamp half sizes: along the leg, across the face, out from the face
    cf=.58, cb=.55, cl=.085, co=.028,   # collars: fraction down the front / back legs, half length, how far past the leg
    fh=.18, fo=.022,    # foot ferrules: height, how far past the leg
    wb=.058,            # brace side
    ry=.065, yp=1.28,   # yoke post half-width, pivot height
    kr=.088, kl=.135, kd=.045,  # knob: radius, length out along the boss axis, dome radius
    # spyglass (axis measured from the drawing): rest direction (unit) and offset of the axis above the pivot
    gx=.844, gy=.255, gz=.471, go=.105)
# tube profile along the glass axis: (start, end, radius start, radius end, sides, kind) in metres along the axis from the eyepiece
# end; filled from the drawing's measured widths by fit.py (GLASS) - kinds: B brass solid, W wood body ring
def leg_frames(P):
    """per leg: top point, foot point, along-axis unit, face normal e1 (the riveted face), e2"""
    out = []
    for A, T, R in ((np.radians(-60), P['lt'], P['r']), (np.radians(60), -P['lt'], P['r']), (np.pi, np.pi, P['rb'])):
        top = az(A) * P['rt'] + np.array([0, P['yh'] - P['tc'] - P['yt'], 0]); foot = az(A) * R
        ax = foot - top; ax /= np.linalg.norm(ax)
        e1 = az(A + T); e1 = e1 - ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        out.append((top, foot, ax, e1, e2))
    return out
def obox(c, ax, h, floor=False):
    """box: centre c, unit axes rows ax (3x3), half sizes h; floor: the far end along ax[0] is slid along ax[0] onto y = 0 (flat feet)"""
    c = np.asarray(c, np.float64); V = []
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                p = c + i * h[0] * ax[0] + j * h[1] * ax[1] + k * h[2] * ax[2]
                if floor and i == 1: p = p - ax[0] * (p[1] / ax[0][1])
                V.append(p)
    F = []
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return G.orient_out(np.array(V), F, c)
def ring(c, e1, e2, r, N, phase):
    a = phase + 2 * np.pi * np.arange(N) / N; k = 1 / np.cos(np.pi / N)          # r = half-width across flats
    return np.asarray(c) + r * k * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)
def prism(c0, c1, r0, r1, N, e1, e2, caps=(True, True), phase=None):
    """N-sided frustum from c0 (radius r0) to c1 (r1), faces across flats; fan caps"""
    if phase is None: phase = np.pi / N
    V = list(ring(c0, e1, e2, r0, N, phase)) + list(ring(c1, e1, e2, r1, N, phase)); F = G.band(0, N, N)
    if caps[0]: F += [(0, k, k + 1) for k in range(1, N - 1)]
    if caps[1]: F += [(N, N + k, N + k + 1) for k in range(1, N - 1)]
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); a = np.asarray(c1, np.float64) - c0; L = a @ a
    t = np.clip((cen - c0) @ a / L, 0, 1); inside = np.asarray(c0) + t[:, None] * a
    side = len(G.band(0, N, N)); capd = np.zeros(len(F), bool); capd[side:] = True
    v, f = G.orient_out(V, F[~capd], inside[~capd])
    if capd.any():
        fc = F[capd]; v2, fc = G.orient_out(V, fc, (np.asarray(c0) + np.asarray(c1)) / 2); f = np.vstack([f, fc])
    return v.astype(F32), f
def frame_of(d):
    d = np.asarray(d, np.float64); d = d / np.linalg.norm(d); h = np.cross([0, 1, 0], d); h /= np.linalg.norm(h); return d, h, np.cross(d, h)
def glass_axis(P):
    d = np.array([P['gx'], P['gy'], P['gz']]); d /= np.linalg.norm(d)
    hd = np.array([d[0], 0, d[2]]); hd /= np.linalg.norm(hd); c = np.array([-hd[2], 0, hd[0]])       # boss axis: level, square to the heading, toward the front
    up = np.cross(c, d); up /= np.linalg.norm(up)
    if up[1] < 0: up = -up
    piv = np.array([0, P['yp'], 0]); return d, c, up, piv, piv + up * P['go']
def glass(P, prof):
    d, c, up, piv, q = glass_axis(P); _, e1, e2 = frame_of(d); lam0 = P['lam0']
    W, B = [], []
    wood = [(s, e, r0, r1) for s, e, r0, r1, N, k in prof if k == 'W']
    for s, e, r0, r1, N, k in prof:
        p0 = q + d * (lam0 + s); p1 = q + d * (lam0 + e)
        if k == 'B': B.append(prism(p0, p1, r0, r1, N, e1, e2))
    # wood body: one continuous 8-sided sweep through its rings (steps hidden under the brass bands are dropped later)
    rs = []
    for s, e, r0, r1 in wood: rs += [(s, r0), (e, r1)]
    V = []; N = 8
    for s, r in rs: V += list(ring(q + d * (lam0 + s), e1, e2, r, N, np.pi / N))
    F = []
    for i in range(len(rs) - 1): F += G.band(N * i, N * (i + 1), N)
    V = np.array(V); F = np.array(F, np.int64); cen = V[F].mean(1); t = (cen - q) @ d; v, f = G.orient_out(V, F, q + t[:, None] * d)
    W = (v.astype(F32), f)
    # lens: an 8-sided faceted disc just in front of the hood's front cap, its centre pushed out a little
    hood = [x for x in prof if x[5] == 'B'][-1]; pc = q + d * (lam0 + hood[1] + .004)
    rim = ring(pc, e1, e2, P['lr'], 8, np.pi / 8); V = np.vstack([rim, [pc + d * P['ld']]]); F = [(8, k, (k + 1) % 8) for k in range(8)]
    L = G.orient_dir(V, F, d)
    return {'tubeW': W, 'tubeB': G.merge(B), 'lens': (L[0].astype(F32), L[1])}
def parts(P, prof):
    out = {}; LF = leg_frames(P); legs, brass, rivets, braces = [], [], [], []
    for i, (top, foot, ax, e1, e2) in enumerate(LF):
        L = np.linalg.norm(foot - top); hw = P['wl'] / 2
        legs.append(obox((top + foot) / 2, np.array([ax, e1, e2]), (L / 2, hw, hw), floor=True))
        # clamp at the top (its riveted face is e1); collar part-way down; ferrule at the foot
        cc = top + ax * P['ca'] * .9
        brass.append(obox(cc, np.array([ax, e1, e2]), (P['ca'], P['cr'], P['ct'])))
        f = P['cf'] if i < 2 else P['cb']; co = top + ax * L * f
        brass.append(obox(co, np.array([ax, e1, e2]), (P['cl'], hw + P['co'], hw + P['co'])))
        fl = P['fh'] / max(.3, -ax[1]); fe = foot - ax * fl / 2 + np.array([0, 0, 0])
        brass.append(obox(fe, np.array([ax, e1, e2]), (fl / 2, hw + P['fo'], hw + P['fo']), floor=True))
        if i < 2:
            rivets.append(G.pyramid(cc + e1 * P['cr'], e1, ax, .03, .028, K=5, rot=.3))
            rivets.append(G.pyramid(co + e1 * (hw + P['co']), e1, ax, .03, .028, K=5, rot=.3))
    # braces: front collars to the back collar (square timbers, ends buried in the collars)
    cb = LF[2][0] + LF[2][2] * np.linalg.norm(LF[2][1] - LF[2][0]) * P['cb']
    for i in range(2):
        top, foot, ax, e1, e2 = LF[i]; a = top + ax * np.linalg.norm(foot - top) * P['cf']; b = cb.copy()
        d = b - a; Ld = np.linalg.norm(d); d /= Ld; h = np.cross(d, [0, 1, 0]); h /= np.linalg.norm(h); u = np.cross(h, d)
        braces.append(obox((a + b) / 2, np.array([d, h, u]), (Ld / 2, P['wb'] / 2, P['wb'] / 2)))
    yc = P['yh']; Y, X, Z = np.eye(3)[1], np.eye(3)[0], np.eye(3)[2]
    brass.append(prism((0, yc - P['tc'], 0), (0, yc, 0), P['rc'], P['rc'], 8, Z, X, caps=(True, True)))
    out['hub'] = prism((0, yc - P['tc'] - P['hh'], 0), (0, yc - P['tc'], 0), P['rh'], P['rh'], 6, Z, X, caps=(True, False))
    out['legs'] = G.merge(legs); out['braces'] = G.merge(braces); out['brass'] = G.merge(brass); out['rivets'] = G.merge(rivets)
    # yoke: a six-sided brass post from inside the cap up to the pivot, and the knob (8-sided boss along the boss axis c, with a dome)
    d, c, up, piv, q = glass_axis(P)
    post = prism((0, yc - .02, 0), piv + np.array([0, .03, 0]), P['ry'], P['ry'] * .9, 6, Z, X, caps=(False, True))
    _, k1, k2 = frame_of(c) if abs(c[1]) < .9 else (None, X, Z)
    boss = prism(piv - c * .02, piv + c * P['kl'], P['kr'], P['kr'], 8, k1, k2, caps=(False, True))
    dome = G.pyramid(piv + c * P['kl'], c, up, P['kd'], P['kd'] * .7, K=6, rot=.3)
    out['yoke'] = G.merge([post, boss, dome])
    out.update(glass(P, prof))
    return out
STAND = ['legs', 'braces', 'hub', 'brass', 'rivets']; GLASS = ['tubeW', 'tubeB', 'lens']
if __name__ == '__main__':
    import json
    fit = json.load(open(os.path.dirname(__file__) + '/../out/fit.json'))
    p = parts(fit['P'], fit['prof'])
    for k, (v, f) in p.items(): print(k, len(v), len(f))
    print('total', sum(len(f) for v, f in p.values()))
