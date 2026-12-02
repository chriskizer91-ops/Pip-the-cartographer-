# Stepping block sculpt: the fitted faceted shape (out/fit.json -> shapes.py), then densely subdivided with its flat facets kept
# (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - well under a
# drawing pixel, which is about 6 mm on this block), so the art can be painted onto the dense copy and baked back onto the game shape.
# The block is 1.0 m across its longer side (the card's size): the fitted shape is scaled as a whole to that and centred on its footprint.
# Output: out/low_exact.npz (game shape), out/dense.npz (v, f, n), out/rig.json (floor, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SB_EDGE', .0042))
SIZE = 1.0
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; v, f = S.block(P)
    k = SIZE / float(max(np.ptp(v[:, 0]), np.ptp(v[:, 2]))); c0 = np.zeros(3)
    low = {'block': ((np.asarray(v, np.float64) * k).astype(F32), np.asarray(f, np.int64))}
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1)
        for m in np.unique(np.clip(np.ceil(e / DENSE_EDGE), 1, 400).astype(int)):
            sel = np.ceil(e / DENSE_EDGE).clip(1, 400).astype(int) == m
            P_, F_, N_, _ = G.subdivide(v, f[sel], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-7s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k            # px per (game) metre; the origin is unchanged (scaled about it)
    vv = low['block'][0]; top = vv[np.isclose(vv[:, 1], vv[:, 1].max(), atol=1e-4)]
    floor = {'y': round(float(vv[:, 1].max()), 4), 'w': round(float(np.ptp(top[:, 0])), 4), 'd': round(float(np.ptp(top[:, 2])), 4)}
    rig = {'scale': k, 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot), 'floor': floor,
           'size': [round(float(np.ptp(vv[:, 0])), 4), round(float(np.ptp(vv[:, 1])), 4), round(float(np.ptp(vv[:, 2])), 4)],
           'ridge': round(P['yM'] * k, 4)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %s m (w, h, d); game triangles %d, dense %d; floor' % (k, rig['size'], rig['low_tris'], tot), floor)
if __name__ == '__main__': main()
