# Faceted game shapes of the sandstone block stack (K2 kit, bottom row, first object): two grass-capped sandstone blocks on the
# ground and a third resting on top of both. Each block lives in its own frame (centre of its footprint at x, z; base at y0; turned
# by yaw r about its own centre; half width w, height h) so each block can be its own game piece.
# One block (block frame, base at y = 0):
#   stone  the box with its four vertical corners cut (rings at y = 0 and at the cap's root line; the top is hidden under the cap,
#          the bottom rests on the ground or on the blocks below: both dropped) - 16 triangles
#   grass  the grass cap: a flat top (the floor Pip stands on) a little wider than the stone (overhang o), a short skirt down to a
#          root line of M points round the cap, and below it a ring of M hanging faceted tufts (one triangle each, tips pushed out
#          and down by varying lengths), plus K small upward three-sided tufts standing on the top rim (as drawn on the edges).
#          Tuft tips carry a wind-sway weight (hanging tips a little, upward tufts fully).
# Fit model (fit.py): the convex block + cap box per block (no tufts), so only the outline and the drawn corners count.
import numpy as np
from scipy.spatial import ConvexHull
F32 = np.float32
KEYS = ('a', 'b', 'c')          # a = left ground block, b = right ground block, c = top block
# per-block x, z, yaw r, half width w, height h (fit units; sculpt.py scales so the mean block is 1 m across)
P0 = dict(xa=-.52, za=.12, ra=.2, wa=.5, ha=.95, xb=.5, zb=.0, rb=0., wb=.5, hb=.95, xc=-.05, zc=-.45, rc=0., wc=.5, hc=.95,
          o=.035, band=.13, c=.03)
def rot_y(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def ring(hx, hz, c, y):
    """8-point ring: a rectangle of half sizes hx, hz with its corners cut by c, in order round the y axis"""
    return np.array([(hx, y, hz - c), (hx, y, -hz + c), (hx - c, y, -hz), (-hx + c, y, -hz), (-hx, y, -hz + c), (-hx, y, hz - c),
                     (-hx + c, y, hz), (hx - c, y, hz)], np.float64)
def frame(P, k):
    """centre (x, y0, z), yaw, half width, height of block k"""
    y0 = 0.0 if k in 'ab' else (P['ha'] + P['hb']) / 2
    return np.array([P['x' + k], y0, P['z' + k]]), P['r' + k], P['w' + k], P['h' + k]
def to_world(P, k, v):
    c, r, _, _ = frame(P, k); return (np.asarray(v, np.float64) @ rot_y(r).T + c)
def hull(Pt, drop_bottom=True):
    h = ConvexHull(Pt); f = h.simplices.copy(); v = Pt.astype(F32)
    cen = Pt.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); bad = (n * (v[f].mean(1) - cen)).sum(1) < 0; f[bad] = f[bad][:, ::-1]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    if drop_bottom: f = f[n[:, 1] > -.99]
    used = np.unique(f); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); return v[used], rm[f].astype(np.int64)
def fit_solid(P, k):
    """block k as one convex solid for the outline fit: stone box + the slightly wider cap box"""
    _, _, w, h = frame(P, k); o, b, c = P['o'], P['band'], P['c']
    pts = np.vstack([ring(w, w, c, 0), ring(w, w, c, h - b), ring(w + o, w + o, c, h - b), ring(w + o, w + o, c, h)])
    v, f = hull(pts, False); return to_world(P, k, v).astype(F32), f
def corner(P, k, sx, sz, top):
    """the drawn box corner (sx, sz) of block k at its base (top = False) or on its cap top (top = True), world"""
    _, _, w, h = frame(P, k); o, c = P['o'], P['c']; e = (w + o - c / 2) if top else (w - c / 2)
    return to_world(P, k, [[sx * e, h if top else 0., sz * e]])[0]
# ---------------- game pieces (block frame) ----------------
M_SIDE = 7          # hanging tufts per side
K_UP = 4            # upward tufts on the rim
def perim(hx, hz, c, n_side):
    """points round the cut-corner rectangle: n_side per side, evenly by arc length, starting at the +x side"""
    R = ring(hx, hz, c, 0)[:, [0, 2]]; R = np.vstack([R, R[:1]]); seg = np.linalg.norm(np.diff(R, axis=0), axis=1); L = seg.sum()
    s = (np.arange(4 * n_side) + .5) * L / (4 * n_side); cs = np.r_[0, np.cumsum(seg)]; out = []
    for t in s:
        i = min(np.searchsorted(cs, t, 'right') - 1, 7); a = (t - cs[i]) / seg[i]; out.append(R[i] + (R[i + 1] - R[i]) * a)
    return np.array(out)
def outward(p2):
    """outward unit normals of perimeter points (2D, box-like: the dominant axis)"""
    n = np.zeros_like(p2); ax = np.abs(p2[:, 0]) * 1.0 >= np.abs(p2[:, 1]) * 1.0
    n[ax, 0] = np.sign(p2[ax, 0]); n[~ax, 1] = np.sign(p2[~ax, 1]); d = np.abs(np.abs(p2[:, 0]) - np.abs(p2[:, 1])) < .06
    n[d] = p2[d] / np.linalg.norm(p2[d], axis=1, keepdims=True); return n
def stone(P, k):
    _, _, w, h = frame(P, k); c = P['c']; yr = h - P['band'] + .01
    v, f = hull(np.vstack([ring(w, w, c, 0), ring(w, w, c, yr)]))
    keep = ~np.all(np.isclose(v[f][:, :, 1], yr, atol=1e-5), 1); return v, f[keep]      # drop the hidden top
def grass(P, k, seed):
    """the cap: flat top, skirt to the root line, hanging tufts, upward rim tufts. returns v, f, sway (0..1)"""
    rng = np.random.default_rng(seed); _, _, w, h = frame(P, k); o, b, c = P['o'], P['band'], P['c']; W = w + o
    V = [ring(W, W, c, h)]; sw = [np.zeros(8)]; F = []
    F += [(0, i, i + 1) for i in range(1, 7)]                                   # top: fan over the 8-point rim
    rt = perim(W, W, c, M_SIDE); M = len(rt); nrm = outward(rt)
    jit = rng.uniform(-.012, .012, M); yroot = h - b + rng.uniform(-.025, .02, M)
    roots = np.stack([rt[:, 0] + nrm[:, 0] * (.006 + jit * .3), yroot, rt[:, 1] + nrm[:, 1] * (.006 + jit * .3)], 1)
    r0 = 8; V.append(roots); sw.append(np.zeros(M))
    # skirt: strip between the 8 rim points and the M roots (each root joins its nearest rim edge)
    rim2 = V[0][:, [0, 2]]; ang = lambda p: np.arctan2(p[..., 1], p[..., 0])
    ar = ang(rim2); ao = ang(rt); seq = sorted([(a, 'r', i) for i, a in enumerate(ar)] + [(a, 'o', i) for i, a in enumerate(ao)])
    last_r = [s for s in seq if s[1] == 'r'][-1][2]; last_o = [s for s in seq if s[1] == 'o'][-1][2]
    for a, t, i in seq:
        if t == 'r': F.append((last_r, i, r0 + last_o)); last_r = i
        else: F.append((last_r, r0 + i, r0 + last_o)); last_o = i
    # hanging tufts: one triangle between neighbouring roots, its tip down and a little out
    t0 = r0 + M; tips = []
    for i in range(M):
        j = (i + 1) % M; mid = (roots[i] + roots[j]) / 2; ln = rng.uniform(.07, .17) * (1.25 if rng.random() < .25 else 1)
        nn = outward(mid[None, [0, 2]])[0]; tips.append([mid[0] + nn[0] * .025, mid[1] - ln, mid[2] + nn[1] * .025])
        F.append((r0 + i, t0 + i, r0 + j))
    V.append(np.array(tips)); sw.append(np.full(M, .35))
    # upward tufts on the top rim: three-sided spikes, base just inside the rim
    u0 = t0 + M; ups = []; nF = len(F); ins = []
    for q in range(K_UP):
        i = int((q + rng.uniform(.2, .8)) * M / K_UP) % M; p = rt[i] - outward(rt[i:i + 1])[0] * .05; r_ = rng.uniform(.035, .05)
        ht = rng.uniform(.06, .10); base = u0 + len(ups); a0 = rng.uniform(0, 2 * np.pi)
        for s in range(3):
            a = a0 + 2 * np.pi * s / 3; ups.append([p[0] + r_ * np.cos(a), h - .004, p[1] + r_ * np.sin(a)])
        nn = outward(rt[i:i + 1])[0]; ups.append([p[0] + nn[0] * .03, h + ht, p[1] + nn[1] * .03])
        F += [(base, base + 1, base + 3), (base + 1, base + 2, base + 3), (base + 2, base, base + 3)]; ins += [(p[0], h, p[1])] * 3
    V.append(np.array(ups)); sw.append(np.tile([0, 0, 0, 1.], K_UP))
    V = np.vstack(V).astype(np.float64); F = np.array(F, np.int64); sw = np.concatenate(sw)
    # orient every triangle away from the block's vertical axis (top faces up)
    cen = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    out = np.stack([cen[:, 0], np.zeros(len(F)), cen[:, 2]], 1); top = np.abs(n[:, 1]) > .9 * np.linalg.norm(n, axis=1)
    out[top] = (0, 1, 0); out[nF:] = cen[nF:] - np.array(ins); bad = (n * out).sum(1) < 0; F[bad] = F[bad][:, ::-1]
    return V, F, sw
def pieces(P):
    """world-frame game shapes: {'a_stone': (v, f, sw), 'a_grass': ..., ...}"""
    out = {}
    for i, k in enumerate(KEYS):
        v, f = stone(P, k); out[k + '_stone'] = (to_world(P, k, v).astype(F32), f, np.zeros(len(v)))
        v, f, sw = grass(P, k, 11 + i); out[k + '_grass'] = (to_world(P, k, v).astype(F32), f, sw)
    return out
if __name__ == '__main__':
    pc = pieces(P0); print({k: len(f) for k, (v, f, s) in pc.items()}, sum(len(f) for v, f, s in pc.values()))
