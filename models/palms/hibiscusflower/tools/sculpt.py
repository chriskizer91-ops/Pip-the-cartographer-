# Hibiscus flower sculpt: the fitted faceted shapes (out/fit.json -> shapes.py) scaled to 0.6 m tall (lowest leaf tip on the
# ground, footprint centred), then densely subdivided with their flat
# facets kept (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangle edges are at most DENSE_EDGE metres, about
# a quarter of a drawing pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Output: out/low_exact.npz (game shapes per part, leaf 't' = 0 base .. 1 tip), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('CP_EDGE', .0011)); HEIGHT = 0.6
def subdivide(v, f, n):
    ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]; idx = {p: k for k, p in enumerate(ij)}
    B = np.array([(1 - (i + j) / n, i / n, j / n) for i, j in ij], F32); sub = []
    for i in range(n):
        for j in range(n - i):
            sub.append((idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]))
            if i + j < n - 1: sub.append((idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]))
    sub = np.array(sub, np.int64); nb = len(B)
    P = np.einsum('kb,tbd->tkd', B, v[f]).reshape(-1, 3).astype(F32); Fo = (sub[None] + (np.arange(len(f)) * nb)[:, None, None]).reshape(-1, 3)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    return P, Fo.astype(np.int32), np.repeat(fn, nb, 0).astype(F32)
def main():
    fit = json.load(open(ME + 'out/fit.json')); p = S.build(fit['cam'], fit['petals'], fit['leaves'], S.STEM0, fit['head'])
    allv = np.concatenate([x[0] for x in p.values()]).astype(np.float64); lo, hi = allv.min(0), allv.max(0); k = HEIGHT / (hi[1] - lo[1])
    sh = -np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * k          # base at y = 0, footprint centred
    low = {n: (np.asarray(x[0], np.float64) * k + sh, np.asarray(x[1], np.int64)) + ((x[2],) if len(x) > 2 else ()) for n, x in p.items()}
    sv = {}
    for n, x in low.items(): sv[n + '_v'] = x[0].astype(F32); sv[n + '_f'] = x[1]
    for n, x in low.items():
        if len(x) > 2: sv[n + '_t'] = x[2]
    np.savez(ME + 'out/low_exact.npz', **sv)
    dense = {}; tot = 0
    for n, x in low.items():
        v, f = x[0].astype(F32), x[1]; e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 400).astype(int)
        Vs, Fs, Ns = [], [], []; off = 0
        for m in np.unique(m_):
            P_, F_, N_ = subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-6s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    c0 = fit['cam']; R, U, _ = V.cam_vectors(c0['th'], c0['ph']); s2 = c0['s'] / k
    cam = dict(c0); cam['s'] = s2; cam['u0'] = float(c0['u0'] - s2 * (sh @ R)); cam['v0'] = float(c0['v0'] + s2 * (sh @ U))
    allv = np.concatenate([x[0] for x in low.values()]); fl = np.concatenate([low['p%d' % i][0] for i in range(1, 6)])
    rig = {'scale': k, 'cam': cam, 'centre': [round(float(x), 4) for x in sh], 'h': round(float(allv[:, 1].max()), 3),
           'r': round(float(np.linalg.norm(allv[:, [0, 2]], axis=1).max()), 3), 'flowerR': round(float(np.linalg.norm(fl - sh, axis=1).max()), 3),
           'low_tris': int(sum(len(x[1]) for x in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m tall; game triangles %d, dense %d' % (k, HEIGHT, rig['low_tris'], tot))
if __name__ == '__main__': main()
