# Boardwalk sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), the stones placed where the drawing shows them, then moved
# so the deck runs z = -2 .. +2 and scaled so it is exactly 4.0 m long (ends flush), then densely subdivided with their flat facets kept
# (every facet cut by repeated longest-edge halving until no edge is longer than DENSE_EDGE metres, about one drawing pixel), so the
# art can be painted onto the dense copy and baked back.
# Stones: on each stilt's lower part, the pale blobs of the drawing (low saturation, bright) that sit on that stilt's own pixels; the two
# biggest per stilt are found, their centres cast back onto the stilt face they are drawn on, sized from their area (3-sided pyramids).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz per part: tri (T x 3 x 3), v (centres = the painted points),
# n (facet normals); out/rig.json (camera of the scaled model, floor, stilt and stone places, counts)
import numpy as np, json, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, paint as PT
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('CP_EDGE', .011)); LENGTH = 4.0
def bisect(v, f, E):
    """split every triangle at the middle of its longest edge until all edges are <= E: returns triangles (T, 3, 3) and normals"""
    T = v[f].astype(F32); fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    N = fn.astype(F32); done_T, done_N = [], []
    while len(T):
        e = np.stack([np.linalg.norm(T[:, (k + 1) % 3] - T[:, k], axis=1) for k in range(3)], 1); big = e.max(1) > E
        done_T.append(T[~big]); done_N.append(N[~big]); T, N, e = T[big], N[big], e[big]
        if not len(T): break
        k = e.argmax(1); a = T[np.arange(len(T)), k]; b = T[np.arange(len(T)), (k + 1) % 3]; c = T[np.arange(len(T)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); N = np.concatenate([N, N])
    return np.concatenate(done_T), np.concatenate(done_N)
def find_stones(P):
    """two biggest drawn stones per stilt -> [(stilt index, outward face normal, point on the face, radius)] in drawing metres"""
    rgb, fg, mag = V.sheet(); H, Sa, Vv = V.hsv(rgb); cam = S.cam_of(P); proj = V.make_proj(cam); reg = V.REG; shape = rgb.shape[:2]
    p = S.build(P, with_small=False); allv, allf = __import__('geo').merge([p[k] for k in p])
    zb = PT.zbuf_tris(allv, allf, proj, shape, reg)
    pale = (Sa < .5) & (Vv > .5) & (H < 60) & fg; pale = ndi.binary_fill_holes(ndi.binary_closing(pale, iterations=2))   # stone faces incl. their shaded sides
    out = []; pw = P['pw']; foot = .5 * (P['h'] - P['bd'] - P['bh'])
    for i, (x, z) in enumerate(S.post_xz(P)):
        pv, pf = S.box((x - pw, 0, z - pw), (x + pw, foot, z + pw), skip=('-y',)); zp = PT.zbuf_tris(pv, pf, proj, shape, reg)
        own = (zp > -1e8) & (zp >= zb - .02); own = ndi.binary_erosion(own, iterations=1)
        lab, n = ndi.label(pale & own)
        if not n: continue
        sz = ndi.sum(np.ones_like(lab), lab, range(1, n + 1)); order = np.argsort(-sz)[:2]
        for j in order:
            if sz[j] < 12: continue
            ys, xs = np.nonzero(lab == j + 1); u, v = xs.mean(), ys.mean(); dep = zp[int(round(v)), int(round(u))]
            q = V.pic_point(cam, u, v, dep); dx, dz = q[0] - x, q[2] - z
            n_ = np.array([np.sign(dx), 0, 0]) if abs(dx) > abs(dz) else np.array([0, 0, np.sign(dz)])
            c = np.array([x, q[1], z]) + n_ * pw; c[0 if n_[0] else 2] = c[0 if n_[0] else 2]
            if n_[0]: c[2] = np.clip(q[2], z - .7 * pw, z + .7 * pw)
            else: c[0] = np.clip(q[0], x - .7 * pw, x + .7 * pw)
            c[1] = np.clip(q[1], .08, foot)
            r = float(np.clip(np.sqrt(sz[j] / np.pi) / cam['s'], .05, .75 * pw))
            out.append((i, n_.astype(float), c, r))
    # a stilt with fewer than two drawn stones (the far-side stilts, mostly hidden) takes its mirror stilt's (turned 180 degrees round
    # the walk's centre: the stones go on its far faces, so the walk looks the same from the other side)
    xz = S.post_xz(P); mir = {i: len(xz) - 1 - i for i in range(len(xz))}; res = []
    for i in range(len(xz)):
        own = [o for o in out if o[0] == i]
        if len(own) >= 2: res += own; continue
        (x, z), (xm, zm) = xz[i], xz[mir[i]]
        for _, n_, c, r in [o for o in out if o[0] == mir[i]][:2]:
            res.append((i, n_ * np.array([-1, 1, -1.]), np.array([x - (c[0] - xm), c[1], z - (c[2] - zm)]), r))
    return res
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = S.unjson(fit)
    stones = find_stones(P); S.STONES = stones
    p = S.build(P); zc = (P['zf'] + P['zb']) / 2; k = LENGTH / (P['zf'] - P['zb']); sh = np.array([0, 0, zc])
    low = {n: ((np.asarray(x[0], np.float64) - sh) * k, np.asarray(x[1], np.int64)) for n, x in p.items()}
    sv = {}
    for n, x in low.items(): sv[n + '_v'] = x[0].astype(F32); sv[n + '_f'] = x[1]
    np.savez(ME + 'out/low_exact.npz', **sv)
    dense = {}; tot = 0
    for n, x in low.items():
        v, f = x[0].astype(F32), x[1]; T, N = bisect(v, f, DENSE_EDGE); dense[n] = (T, T.mean(1), N); tot += len(T)
        print('%-6s low %4d  dense %8d' % (n, len(f), len(T)), flush=True)
    np.savez(ME + 'out/dense.npz', **{n + '_tri': d[0] for n, d in dense.items()}, **{n + '_v': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    c0 = S.cam_of(P); R, U, D = V.cam_vectors(c0['th'], c0['ph'])
    cam = dict(c0); cam['s'] = c0['s'] / k; cam['u0'] = float(c0['u0'] + c0['s'] * (sh @ R)); cam['v0'] = float(c0['v0'] - c0['s'] * (sh @ U))
    lo = low['deck'][0]
    clear = 2 * (P['xp'] - P['pw']) * k        # the floor Pip may use: the deck top between the stilt caps that stand up through its edges
    rig = {'scale': k, 'cam': cam, 'len': LENGTH, 'floor': {'y': round(float(lo[:, 1].max()), 4), 'w': round(float(min(clear, lo[:, 0].max() - lo[:, 0].min())), 4), 'd': LENGTH},
           'deckW': round(float(lo[:, 0].max() - lo[:, 0].min()), 4),
           'stilts': [[round(x * k, 3), round((z - zc) * k, 3)] for x, z in S.post_xz(P)], 'stiltHalf': round(P['pw'] * k, 4),
           'stiltTop': round((P['h'] + P['pt']) * k, 3), 'stones': len(stones),
           'low_tris': int(sum(len(x[1]) for x in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> deck %.2f m long, floor %s, %d stones; game triangles %d, dense %d' % (k, LENGTH, rig['floor'], len(stones), rig['low_tris'], tot))
if __name__ == '__main__': main()
