# Spyglass game shapes, built from the side view's measured profile (px along the drawn axis, apothem radius px), then scaled to metres.
# Game frame (like the Clover Blade): origin = the grip (centre of the tube in the middle of the teal wrap, where Pip's paw closes),
# tube axis along y with the objective (blue lens) toward +y and the eyepiece (star cap) toward -y, the X stitches facing +z.
# Every section is a 12-sided ring with flats facing +z and +x (the end view shows flat top/bottom/sides).
# Parts (paint sources):  body pieces 'brass' (rim, barrel, band 1, band 2, back ring), 'wrap' (teal wrap), 'lens' (blue faceted lens);
#   'd1' = inner draw tube (hidden inside the body when closed); 'd2' = drawn tapered draw tube + eyepiece cap, 'face' (teal end face),
#   'star' (gold eight-point star). Game pieces: body = brass + wrap + lens, draw1 = d1, draw2 = d2 + face + star.
import numpy as np
F32 = np.float32
N = 12; C = np.cos(np.pi / N)
GRIP_X = 600.0                      # side-view px of the grip (middle of the wrap)
LENGTH = 0.80                       # closed length in metres (the side view's 448 .. 745 px), set from Pip's paw (see sculpt.py)
X0, X1 = 448.0, 745.0
K = LENGTH / (X1 - X0)              # metres per side-view px
BODY = {'brass': [[(452, 50), (448, 57), (448, 66), (453, 71.5), (487, 71.5), (492, 61), (534, 52.5), (537, 56), (560, 56), (563, 48)],
                  [(630, 44.5), (646, 44), (648, 36.5)]],
        'wrap': [[(563, 48), (630, 44.5)]]}
LENS = [(452, 50), (446.5, 0)]                       # rim ring -> apex (12 facets)
D1 = [(594, 36), (648, 36), (648, 31)]               # inner draw tube: side + end ring
D2 = [(598, 30.6), (650, 30.6), (712, 25), (714, 36.5), (741, 36.5), (745, 31)]
FACE_X = 745.0
E1, E2 = 50.0, 44.0                 # extension (px): draw1 out of the body, draw2 out of draw1
def ring_pts(xp, r, ph=0.0):
    a = np.radians(15 + 30 * np.arange(N)) + ph; rv = r / C
    return np.stack([np.sin(a) * rv, (GRIP_X - xp) * np.ones(N), np.cos(a) * rv], 1)   # x, y(axis), z ; angle 0 = +z
def sweep(prof):
    V = []; F = []
    for i, (xp, r) in enumerate(prof): V.append(ring_pts(xp, r))
    for i in range(len(prof) - 1):
        a0, b0 = i * N, (i + 1) * N
        for k in range(N):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % N, b0 + k, b0 + (k + 1) % N; F += [(a, a1, b1), (a, b1, b)]
    return np.concatenate(V), np.array(F, np.int64)
def body_parts():
    out = {}
    for name, profs in BODY.items():
        Vs, Fs, o = [], [], 0
        for pr in profs:
            v, f = sweep(pr); Vs.append(v); Fs.append(f + o); o += len(v)
        out[name] = (np.concatenate(Vs), np.concatenate(Fs))
    # lens: 12 facets from the rim ring up to the apex (bulging out toward +y)
    v = np.vstack([ring_pts(*LENS[0]), [[0, GRIP_X - LENS[1][0], 0]]]); f = np.array([(k, (k + 1) % N, N) for k in range(N)])
    out['lens'] = (v, f)
    out['d1'] = sweep(D1)
    out['d2'] = sweep(D2)
    # face: the eyepiece's end, a flat 12-gon facing -y; star: eight points (4 long reaching the cap's edge, 4 short), ridged, slightly proud
    r_face = D2[-1][1]; v = np.vstack([ring_pts(FACE_X, r_face), [[0, GRIP_X - FACE_X, 0]]]); f = np.array([(k, (k + 1) % N, N) for k in range(N)])
    out['face'] = (v, f)
    ang = np.radians(np.arange(16) * 22.5); rr = np.where(np.arange(16) % 4 == 0, 29.5, np.where(np.arange(16) % 2 == 0, 20.0, 10.0))
    sv = np.stack([np.sin(ang) * rr, np.full(16, GRIP_X - FACE_X - .4), np.cos(ang) * rr], 1)   # angle 0 = +z (the side-view's up is +x)
    # the drawn star has its long points up/down/left/right in the end view: up = +x, so start the long points at +x (90 deg) - 0 deg works too
    sv = np.vstack([sv, [[0, GRIP_X - FACE_X - 5.0, 0]]]); f = np.array([(k, (k + 1) % 16, 16) for k in range(16)])
    out['star'] = (sv, f)
    return out
def orient(name, v, f):
    v = np.asarray(v, np.float64); f = np.asarray(f, np.int64).copy()
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1)
    if name in ('lens',): want = c - np.array([0, GRIP_X - 470, 0])            # away from a point inside the rim
    elif name in ('face', 'star'): want = np.tile([0, -1.0, 0], (len(f), 1))     # toward the eyepiece end
    else:
        nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); want = c.copy(); want[:, 1] = 0
        ring = np.abs(nn[:, 1]) > .97                                                 # flat rings square to the axis
        if ring.any():
            # a ring faces the side its smaller-radius neighbour is NOT on: decided per profile segment below
            want[ring] = ring_dirs(name, c[ring])
        if name == 'brass':                                                          # the rim's inner bevel faces the axis and the objective
            r = np.linalg.norm(c[:, [0, 2]], axis=1); xp = GRIP_X - c[:, 1]; ib = (xp < 452) & (r < 56)
            want[ib] = np.c_[-c[ib, 0], np.full(ib.sum(), 60.0), -c[ib, 2]]
    bad = (n * want).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return f
def ring_dirs(name, c):
    """flat rings: which way along the axis they face (+y = toward the objective). By position along the axis."""
    y = c[:, 1]; xp = GRIP_X - y; out = np.zeros_like(c)
    for i, x in enumerate(xp):
        if name == 'brass': out[i, 1] = 1 if x < 470 else -1          # front face of the rim faces the objective; back ring faces the eyepiece
        elif name == 'd1': out[i, 1] = -1
        elif name == 'd2': out[i, 1] = 1 if x < 730 else -1          # step up to the eyepiece cap faces the objective
        else: out[i, 1] = 1
    return out
def parts(scale=K):
    P = body_parts(); out = {}
    for n, (v, f) in P.items():
        f = orient(n, v, f); out[n] = ((np.asarray(v, np.float64) * scale).astype(F32), f)
    return out
GAME = {'body': ['brass', 'wrap', 'lens'], 'draw1': ['d1'], 'draw2': ['d2', 'face', 'star']}
if __name__ == '__main__':
    p = parts(); tot = 0
    for n, (v, f) in p.items(): print(n, len(v), len(f), np.round(v.min(0), 3), np.round(v.max(0), 3)); tot += len(f)
    print('total', tot, 'K', K)
