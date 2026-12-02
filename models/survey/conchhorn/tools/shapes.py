# Conch horn game shapes, built from the side view's measured outline (px), then scaled to metres.
# Game frame: origin = the lip end of the brass mouthpiece (where Pip's mouth goes), horn axis along +z (the shell and its open bell
# point away from Pip when he faces +z), y up (the rope loop hangs below), side view = seen from +x.
# Side-view px -> frame: z = (MX - x_px) * K, y = (MY - y_px) * K.
# Parts (paint sources): 'brass' (mouthpiece: lip ring, tube, collar), 'hole' (dark lip hole), 'shell' (pink outer shell with two
#   spiked shoulders), 'lip' (the bell's rim band), 'inside' (the bell's throat, dark pink), 'spire' (stepped spiral spire on top),
#   'beads' (two brass rope rings), 'rope' (teal rope loop).
# Game pieces: horn = everything but the rope, rope = rope (swings on a pivot at its two ends' midpoint).
import numpy as np
F32 = np.float32
MX, MY = 720.0, 351.0                # side-view px of the mouthpiece's lip end and axis
LENGTH = 1.12                        # spire tip to mouthpiece lip (the side view's 443 .. 720 px): the I1 Pip picture's bell is as wide as
                                     # Pip's muzzle-to-cheek; on the game Pip that needs 1.25 x the first guess (0.90 m)
K = LENGTH / (MX - 443.0)            # metres per side-view px
def basis(a):
    a = np.asarray(a, float); a = a / np.linalg.norm(a)
    e1 = np.array([1., 0, 0]) - a * a[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1); return a, e1, e2
def ring(c, a, r, N, ph=0.0, rr=None):
    """N-gon round centre c (px frame: x, y, z), axis a, radius r; angle 0 = +x (e1), 90 deg = up-ish (e2); rr = per-vertex radius scale"""
    a, e1, e2 = basis(a); t = np.radians(ph) + 2 * np.pi * np.arange(N) / N; s = np.ones(N) if rr is None else np.asarray(rr)
    return np.asarray(c, float) + (r * s * np.cos(t))[:, None] * e1 + (r * s * np.sin(t))[:, None] * e2
def loft(rings, cap0=None, cap1=None):
    N = len(rings[0]); V = np.vstack(rings); F = []
    for i in range(len(rings) - 1):
        a0, b0 = i * N, (i + 1) * N
        for k in range(N):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % N, b0 + k, b0 + (k + 1) % N; F += [(a, a1, b1), (a, b1, b)]
    V = list(V)
    for cap, base in ((cap0, 0), (cap1, (len(rings) - 1) * N)):
        if cap is not None:
            V.append(cap); c = len(V) - 1; F += [(c, base + k, base + (k + 1) % N) for k in range(N)]
    return np.array(V, float), np.array(F, np.int64)
def zc(z, y=0.0, x=0.0): return np.array([x, y, z], float)       # (x, y, z) in px units, z forward from the lip
NS = 10                                  # shell sides
SPK = np.where(np.arange(NS) % 2 == 0, 1.16, .94)                 # spiked shoulder: every other corner pushed out
BELL_T = np.radians(35)                  # the bell's rim leans: its top further forward (the side view's slanted front edge)
BELL_A = np.array([0, -np.sin(BELL_T), np.cos(BELL_T)])
BELL_C = zc(240, 10)
LIPR = 62.0
LIPRR = np.where(np.arange(NS) % 2 == 0, 1.08, .93)               # the wavy, pointed bell lip (three-quarter view)
def build():
    P = {}
    # mouthpiece (brass), 8 sides: lip ring, tube (slightly wider toward the collar), collar
    ax = [0, 0, 1.]
    pr = [(0, 17), (15, 18), (16, 12.5), (56, 14), (58, 26), (68, 27.5), (80, 26)]
    P['brass'] = loft([ring(zc(z), ax, r, 8, 22.5) for z, r in pr])
    P['hole'] = loft([ring(zc(-.3), ax, 11, 8, 22.5)], cap0=zc(-.3))
    # outer shell: neck in the collar -> first shoulder (spiked) -> second shoulder (spiked) -> bell rim
    sh = [ring(zc(72, 0), ax, 22, NS, 0), ring(zc(112, 5), ax, 46, NS, 0), ring(zc(150, 5), ax, 68, NS, 0, SPK),
          ring(zc(198, 6), ax, 58, NS, 18, SPK[::-1]), ring(BELL_C, BELL_A, LIPR, NS, 0, LIPRR)]
    P['shell'] = loft(sh)
    # lip band: the rim folds over into the bell (a thin band facing forward) ; inside: the throat narrowing to a dark point
    lip_in = ring(BELL_C - BELL_A * 3, BELL_A, LIPR - 9, NS, 0, LIPRR)
    P['lip'] = loft([ring(BELL_C, BELL_A, LIPR, NS, 0, LIPRR), lip_in])
    P['inside'] = loft([lip_in, ring(zc(195, 7), ax, 40, NS, 0), ring(zc(150, 6), ax, 17, NS, 0)], cap1=zc(128, 5))
    # spire: stepped whorls on the shell's top, pointing forward and a little up, tip at the side view's spire point (443, 306)
    tip = zc(MX - 443, MY - 302); base = zc(178, 40); sa = tip - base
    st = [(0, 28), (.36, 27), (.40, 20), (.66, 18), (.70, 11)]
    P['spire'] = loft([ring(base + sa * f, sa, r, 8, 0) for f, r in st], cap1=tip)
    # rope rings (brass beads): small tori facing +x, front one low on the shell's left, back one under the collar
    B1 = zc(202, -53, -20); B2 = zc(68, -36, 14)
    def torus(c, R=9.5, r=4.2, n=6, m=3):
        V = []
        for i in range(n):
            t = 2 * np.pi * i / n; d = np.array([0, np.sin(t), np.cos(t)])
            for j in range(m):
                s = 2 * np.pi * j / m + np.pi / 4; V.append(c + d * (R + r * np.cos(s)) + np.array([r * np.sin(s), 0, 0]))
        F = []
        for i in range(n):
            for j in range(m):
                a, b, cc, dd = i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j
                F += [(a, b, cc), (a, cc, dd)]
        return np.array(V), np.array(F, np.int64)
    v1, f1 = torus(B1); v2, f2 = torus(B2); P['beads'] = (np.vstack([v1, v2]), np.vstack([f1, f2 + len(v1)]))
    # rope: a 5-sided teal tube hanging in a sag from the bottom of one bead to the other (bottom at the side view's y 438)
    a0 = B1 + zc(0, -10); a1 = B2 + zc(0, -10); mid = (a0 + a1) / 2; low = zc(mid[2], MY - 438, mid[0])
    ctrl = 2 * low - mid; T = np.linspace(0, 1, 11)
    C = np.array([(1 - t) ** 2 * a0 + 2 * t * (1 - t) * ctrl + t * t * a1 for t in T])
    tg = np.gradient(C, axis=0); RR = []
    for i in range(len(C)):
        RR.append(ring(C[i], tg[i], 7.5, 5, 90 + 36 * i))
    P['rope'] = loft(RR)
    return P, dict(B1=B1, B2=B2, ropeC=C)
def orient(name, v, f):
    """outer surfaces face away from the horn's axis line (or the spire's / rope's own axis); the bell's inside faces the axis"""
    f = f.copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if name == 'hole': want = np.tile([0, 0, -1.], (len(f), 1))
    elif name == 'lip': want = np.tile(BELL_A, (len(f), 1))
    elif name in ('shell', 'brass'): want = c - np.c_[np.zeros(len(c)), np.where(c[:, 2] > 100, 9, 0), c[:, 2]]
    elif name == 'inside': want = None
    elif name == 'spire':
        tip = zc(MX - 443, MY - 302); base = zc(178, 40); a = (tip - base) / np.linalg.norm(tip - base)
        q = c - base; want = q - (q @ a)[:, None] * a[None] + a[None] * 2.0 * ((q @ a) > .69 * np.linalg.norm(tip - base))[:, None]
    else:
        _, ex = build(); pts = np.vstack([ex['ropeC'], [ex['B1']], [ex['B2']]]) if name == 'rope' else np.array([ex['B1'], ex['B2']])
        if name == 'beads':        # away from the torus's core circle
            near = pts[np.argmin(((c[:, None] - pts[None]) ** 2).sum(-1), 1)]; q = c - near; q[:, 0] = 0
            core = near + q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9) * 9.5; want = c - core
        else:
            near = pts[np.argmin(((c[:, None] - pts[None]) ** 2).sum(-1), 1)]; want = c - near
    if name == 'inside':           # toward the axis line (the inside of the bell), the end cap toward the bell's mouth
        ctr = np.c_[np.zeros(len(c)), np.full(len(c), 6.), c[:, 2]]; want = ctr - c
        cap = np.linalg.norm(c[:, :2] - [0, 5], axis=1) < 12; want[cap] = [0, 0, 1.]
    bad = (n * want).sum(1) < 0; f[bad] = f[bad][:, ::-1]; return f
def to_frame(v): return np.asarray(v, float) * K           # px units (already z-forward / y-up about the lip) -> metres
def parts(scale=K):
    P, _ = build(); out = {}
    for n, (v, f) in P.items():
        f = orient(n, v, f); out[n] = ((np.asarray(v, np.float64) * scale).astype(F32), f)
    return out
GAME = {'horn': ['brass', 'hole', 'shell', 'lip', 'inside', 'spire', 'beads'], 'rope': ['rope']}
NAMES = GAME['horn'] + GAME['rope']
def rope_axis():
    _, ex = build(); a = ex['B1'] - ex['B2']; return a / np.linalg.norm(a)
def rope_pivot():
    _, ex = build(); return ((ex['B1'] + ex['B2']) / 2 * K).tolist()
if __name__ == '__main__':
    p = parts(); tot = 0
    for n, (v, f) in p.items(): print(n, len(v), len(f), np.round(v.min(0), 3), np.round(v.max(0), 3)); tot += len(f)
    print('total', tot, 'K', K)
