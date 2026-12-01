# Ink blot sculpt: the fitted game shapes (out/fit.json -> shapes.build_centred: 1 m puddle, origin mid-footprint, base y = 0) densely
# subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangle edges are at most
# DENSE_EDGE metres, about 0.8 drawing pixels), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('IB_EDGE', .003))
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
    fit = json.load(open(ME + 'out/fit.json')); low, cam = S.build_centred(fit['puddle'], fit['drops'], fit['cam'])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': x[0].astype(F32) for n, x in low.items()}, **{n + '_f': x[1] for n, x in low.items()})
    dense = {}; tot = 0
    for n, x in low.items():
        v, f = x[0].astype(F32), x[1]; e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 600).astype(int)
        Vs, Fs, Ns = [], [], []; off = 0
        for m in np.unique(m_):
            P_, F_, N_ = subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-6s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    allv = np.concatenate([x[0] for x in low.values()])
    dv = low['drops'][0]; tips = [[round(float(c), 3) for c in dv[k * 7 + 6]] for k in range(len(dv) // 7)]
    rig = {'cam': cam, 'size': [round(float(c), 3) for c in np.ptp(allv, 0)], 'drops': tips,
           'low_tris': int(sum(len(x[1]) for x in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('size %s m; game triangles %d, dense %d' % (rig['size'], rig['low_tris'], tot))
if __name__ == '__main__': main()
