# Wind Lens game shapes (I1 key items, row 3: front, edge, front three-quarter), measured in front-view pixels and scaled to metres.
# Frame: origin = the centre of the lens (a pickup / key item: origin at its centre), the glass faces +z, the ring loop on top (+y),
# the feathered wings to +x and -x (swept back toward -z: the edge view shows them behind the rim).
# Parts (paint sources):  'rim' (16-sided gold rim: inner bevel, front ridge, outer band, back), 'loop' (octagonal gold ring on top),
#   'wings' (three crystal-cut feathers each side), 'disc' (the blue glass with the wind curls, front and back faces; the turning piece).
# Game pieces: body = rim + loop + wings (still), curls = disc (turns slowly about z, its curls glow).
import numpy as np, os
F32 = np.float32
N = 16; CN = np.cos(np.pi / N)
CX, CY = 228.0, 607.5                 # lens centre in the front view (sheet px)
ACROSS = 0.35                         # rim's outer diameter in metres (card: about 0.35 m across the lens)
R_OUT, R_IN = 79.0, 60.0              # rim apothems (px): outer band, inner edge where the glass starts
K = ACROSS / (2 * R_OUT)              # metres per front-view px
H = float(os.environ.get('WL_H', 12.0))          # rim half depth (px), set by the edge-view grid (fit.py)
SWEEP = float(os.environ.get('WL_SWEEP', 25.0))  # wing sweep back (deg), set by the edge-view grid
ZROOT = float(os.environ.get('WL_ZROOT', -.5))   # feather roots' z as a fraction of H
ZF = 4.0                              # glass faces' |z| (px): recessed behind the rim's front ridge
R_DISC = 62.0                         # glass disc apothem (px), tucked under the rim so turning never opens a gap
LOOP_C, LOOP_RO, LOOP_RI = 101.0, 24.0, 11.5     # loop centre height and apothems (px)
# rim cross-section (r apothem px, z px), front to back: inner bevel from the glass up to the ridge, outer bevel, band, back bevel, back
def rim_prof(h=None):
    h = H if h is None else h
    return [(R_IN, ZF), (70.0, h), (R_OUT, h - 3.5), (R_OUT, -h + 3.5), (70.0, -h), (R_IN, -ZF)]
# feathers (left wing; the right is the mirror): root and tip in front-view px (x, y relative to the lens centre), half width, half thickness
FEATHERS = [((-62., 20.), (-121., 77.), 17., 5.), ((-62., 2.), (-136., 25.), 15., 4.5), ((-62., -13.), (-118., -18.), 11., 4.)]
RINGS = [(.28, .82), (.66, 1.0)]       # (fraction along the feather, fraction of the half width) of the two diamond rings
def ring(r, z, ph=np.pi / N, n=N, c=(0., 0.)):
    a = ph + 2 * np.pi * np.arange(n) / n; rv = r / np.cos(np.pi / n)
    return np.stack([c[0] + np.cos(a) * rv, c[1] + np.sin(a) * rv, np.full(n, z)], 1)
def sweep_ring(prof, n=N, c=(0., 0.), closed=False, ph=np.pi / N):
    V = [ring(r, z, ph, n, c) for r, z in prof]; F = []
    segs = len(prof) if closed else len(prof) - 1
    for i in range(segs):
        a0, b0 = i * n, ((i + 1) % len(prof)) * n
        for k in range(n):
            a, a1, b, b1 = a0 + k, a0 + (k + 1) % n, b0 + k, b0 + (k + 1) % n; F += [(a, a1, b1), (a, b1, b)]
    return np.concatenate(V), np.array(F, np.int64)
def orient_from(v, f, inner):
    """flip faces to point away from inner(c) (a point per face centre)"""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); c = v[f].mean(1); bad = (n * (c - inner(c))).sum(1) < 0
    f = f.copy(); f[bad] = f[bad][:, ::-1]; return f
def feather(root, tip, hw, ht, side, sweep, zroot):
    """a crystal-cut feather: root point, two diamond rings (in-plane width, out-of-plane thickness), tip point. 16 triangles."""
    s = np.radians(sweep); zr = zroot * H
    p0 = np.array([root[0] * side, root[1], zr]); dx = (tip[0] - root[0]) * side
    p1 = np.array([tip[0] * side, tip[1], zr - abs(dx) * np.tan(s)])
    a = p1 - p0; L = np.linalg.norm(a); a /= L
    nrm = np.array([-np.sin(s) * side * -1, 0, np.cos(s)])   # wing plane normal (faces the front, leaning outward with the sweep)
    nrm = nrm - a * (nrm @ a); nrm /= np.linalg.norm(nrm); e1 = np.cross(nrm, a); e1 /= np.linalg.norm(e1)
    V = [p0]
    for fr, wf in RINGS:
        c = p0 + a * L * fr
        V += [c + e1 * hw * wf, c + nrm * ht * (1.2 - .4 * fr), c - e1 * hw * wf, c - nrm * ht * .8]
    V.append(p1); V = np.array(V)
    F = [(0, 1 + k, 1 + (k + 1) % 4) for k in range(4)] + [(1 + k, 1 + (k + 1) % 4, 5 + (k + 1) % 4) for k in range(4)] + \
        [(1 + k, 5 + (k + 1) % 4, 5 + k) for k in range(4)] + [(9, 5 + (k + 1) % 4, 5 + k) for k in range(4)]
    F = np.array(F, np.int64)
    def inner(c):
        t = np.clip((c - p0) @ a, 0, L); return p0 + t[:, None] * a
    return V, orient_from(V, F, inner)
def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(np.asarray(v, np.float64)); F.append(np.asarray(f, np.int64) + o); o += len(v)
    return np.concatenate(V), np.concatenate(F)
def build():
    out = {}
    v, f = sweep_ring(rim_prof())
    def rim_in(c):
        r = np.linalg.norm(c[:, :2], axis=1, keepdims=True); return np.c_[c[:, :2] / np.maximum(r, 1e-9) * 70.0, np.zeros(len(c))]
    out['rim'] = (v, orient_from(v, f, rim_in))
    hl = .6 * H; lp = [(LOOP_RO, hl), (LOOP_RO, -hl), (LOOP_RI, -hl), (LOOP_RI, hl)]
    v, f = sweep_ring(lp, n=8, c=(0., LOOP_C), closed=True, ph=np.pi / 8)
    # drop the loop's bottom outer faces that sit inside the rim
    cc = v[f].mean(1); keep = ~((cc[:, 1] < LOOP_C - LOOP_RO + 1) & (np.linalg.norm(cc[:, :2] - [0, LOOP_C], axis=1) > LOOP_RO - 1)); f = f[keep]
    def loop_in(c):
        d = c[:, :2] - [0, LOOP_C]; r = np.linalg.norm(d, axis=1, keepdims=True); m = (LOOP_RO + LOOP_RI) / 2
        return np.c_[d / np.maximum(r, 1e-9) * m + [0, LOOP_C], np.zeros(len(c))]
    out['loop'] = (v, orient_from(v, f, loop_in))
    out['wings'] = merge([feather(r, t, hw, ht, sd, SWEEP, ZROOT) for sd in (-1, 1) for r, t, hw, ht in FEATHERS])
    # glass disc: front and back 16-gon fans (one centre vertex each)
    fr = np.vstack([ring(R_DISC, ZF), [[0, 0, ZF]]]); bk = np.vstack([ring(R_DISC, -ZF), [[0, 0, -ZF]]])
    ff = np.array([(N, k, (k + 1) % N) for k in range(N)]); fb = np.array([(N, (k + 1) % N, k) for k in range(N)])
    out['disc'] = merge([(fr, ff), (bk, fb)])
    return out
NAMES = ['rim', 'loop', 'wings', 'disc']
GAME = {'body': ['rim', 'loop', 'wings'], 'curls': ['disc']}
def parts(scale=None):
    scale = K if scale is None else scale
    return {n: ((v * scale).astype(F32), f) for n, (v, f) in build().items()}
if __name__ == '__main__':
    p = parts(); tot = 0
    for n, (v, f) in p.items():
        nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        print(n, len(v), len(f), np.round(v.min(0), 3), np.round(v.max(0), 3)); tot += len(f)
    print('total', tot, 'K', K)
