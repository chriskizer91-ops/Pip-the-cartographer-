# Faceted game shapes of the haystack (K3 farm kit, middle row left): a round straw stack, ribbed like straw bundles (petal tips),
# tied round its neck with a rope band, a spiky crown of straw above the rope, and three loose straw clumps at its foot.
# Model frame: base at y = 0, the stack's axis at x = z = 0, facing +z, 1 unit = 1 m.
# The radii and heights below were read off the drawing's outline (row by row half-widths, sheet px) through the nominal camera
# CAM0 (112 px per metre, pitch 14 deg): r = half-width / s, y = (v0 - v) / (s cos pitch). fit.py then only nudges the camera.
#  body   ring A (neck, under the rope, N corners) -> ring B (2N: the upper straw layer, tips hang out and down, notches higher and in)
#         -> ring B2 (N: tucked under the upper layer, the shingle step) -> ring C (2N on the ground: lower layer tips out, notches in)
#  crown  ring A -> ring E (2N: lower spikes flared out, upper spikes higher and in, alternating) -> ring G (5) -> apex
#  rope   a bulging band round the neck: 3 levels (flush, out, flush) of NR corners
#  straw  three loose clumps on the ground (3-sided pyramids)
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geo as G
F32 = np.float32; N = 10; NR = 10
CAM0 = dict(th=0.0, ph=np.radians(14.0), s=112.0, u0=404.0, v0=602.0)
P0 = dict(yA=1.15, rA=.56,
          yB=.72, rB=1.19, yBn=.86, rBn=1.06,           # upper layer tips / notches
          yB2=.62, rB2=1.04,                            # tucked under
          rC=1.38, rCn=1.27, yCn=.04,                    # ground tips / notches
          yE=1.38, rE=.84, yEu=1.62, rEu=.70,            # crown spikes: lower (out) / upper (in)
          yG=1.84, rG=.40, yT=2.0,                       # crown top ring and apex
          yR=1.21, rR=.60, hR=.065, oR=.085,             # rope: middle height, flush radius, half height, bulge
          tw=.08)                                        # twist of the upper ring against the lower one (radians)
def ring(n, r, y, ph=0.0, yalt=None, ralt=None):
    a = ph + 2 * np.pi * np.arange(n) / n; rr = np.full(n, r, np.float64); yy = np.full(n, y, np.float64)
    if ralt is not None: rr[1::2] = ralt
    if yalt is not None: yy[1::2] = yalt
    return np.stack([rr * np.sin(a), yy, rr * np.cos(a)], 1)
def trans(c0, d0, n):
    """faces between an n ring (base c0) and a 2n ring (base d0): corner k of the n ring sits over corner 2k of the 2n ring"""
    F = []
    for k in range(n):
        c, c1, d, dm, d1 = c0 + k, c0 + (k + 1) % n, d0 + 2 * k, d0 + 2 * k + 1, d0 + (2 * k + 2) % (2 * n)
        F += [(c, d, dm), (c, dm, c1), (c1, dm, d1)]
    return F
def fan_ring(c0, nc, d0, nd):
    """faces between a small ring (nc corners) and a bigger one (nd = m nc corners)"""
    m = nd // nc; F = []
    for k in range(nc):
        c, c1 = c0 + k, c0 + (k + 1) % nc
        for j in range(m): F.append((c, d0 + (m * k + j) % nd, d0 + (m * k + j + 1) % nd))
        F.append((c, d0 + (m * k + m) % nd, c1))
    return F
def tuft(c, r, tip, rot=0.0):
    a = rot + 2 * np.pi * np.arange(3) / 3; c = np.asarray(c, np.float64)
    V = [c + (r * np.sin(x), 0, r * np.cos(x)) for x in a] + [np.asarray(tip, np.float64)]
    return G.orient_out(np.array(V), [(3, 0, 1), (3, 1, 2), (3, 2, 0)], c + (0, -.05, 0))
# loose straw clumps: (x, z) on the ground, base radius, tip offset (dx, h, dz) in metres
CLUMPS = [((-1.30, .35), .15, (-.18, .17, .10)), ((1.30, .30), .15, (.20, .18, .12)), ((-.78, 1.08), .13, (-.14, .12, .16))]
def parts(P=P0):
    out = {}; h = np.pi / N          # the 2N rings: even corners under / over the N corners, odd ones halfway
    # body
    V = np.vstack([ring(N, P['rA'], P['yA']),                                                    # A 0..N
                   ring(2 * N, P['rB'], P['yB'], 0, P['yBn'], P['rBn']),                          # B N..3N
                   ring(N, P['rB2'], P['yB2'], h),                                                # B2 3N..4N (under the notches' gaps)
                   ring(2 * N, P['rC'], 0.0, h, P['yCn'], P['rCn'])])                             # C 4N..6N
    # B2 corner k sits under B's odd corner 2k+1 (a notch): B (2N) -> B2 (N) with the N ring shifted half a step
    F = trans(0, N, N)
    for k in range(N):      # B -> B2
        b0, b1, b2 = N + 2 * k + 1, N + (2 * k + 2) % (2 * N), N + (2 * k + 3) % (2 * N); c, c1 = 3 * N + k, 3 * N + (k + 1) % N
        F += [(b0, c, b1), (b1, c, c1), (b1, c1, b2)]
    F += trans(3 * N, 4 * N, N)
    out['body'] = G.orient_out(V, F, (0, .5, 0))
    # crown
    V = np.vstack([ring(N, P['rA'], P['yA']), ring(2 * N, P['rE'], P['yE'], P['tw'], P['yEu'], P['rEu']), ring(5, P['rG'], P['yG'], .3), [(0, P['yT'], 0)]])
    F = trans(0, N, N) + fan_ring(3 * N, 5, N, 2 * N) + [(3 * N + 5, 3 * N + k, 3 * N + (k + 1) % 5) for k in range(5)]
    out['crown'] = G.orient_out(V, F, (0, 1.3, 0))
    # rope band
    V = np.vstack([ring(NR, P['rR'], P['yR'] - P['hR'], .1), ring(NR, P['rR'] + P['oR'], P['yR'], .1), ring(NR, P['rR'], P['yR'] + P['hR'], .1)])
    F = G.band(0, NR, NR) + G.band(NR, 2 * NR, NR)
    V = np.asarray(V); cen = V[np.asarray(F)].mean(1); ins = np.stack([np.zeros(len(F)), cen[:, 1], np.zeros(len(F))], 1)
    out['rope'] = G.orient_out(V, F, ins)
    # loose straw
    out['straw'] = G.merge([tuft((x, 0, z), r, (x + dx, hh, z + dz), rot=i * .9) for i, ((x, z), r, (dx, hh, dz)) in enumerate(CLUMPS)])
    return out
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
