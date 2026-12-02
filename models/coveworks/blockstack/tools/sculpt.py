# Block stack sculpt: the fitted game shapes (out/fit.json -> shapes.py: per block a stone box and a grass cap with faceted tufts),
# then densely subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangles'
# edges are at most DENSE_EDGE metres - under a drawing pixel, which is about 7.5 mm here), so the art can be painted onto the dense copy
# and baked back onto the game shapes.
# Scale: the three blocks average 1 m across (the card's size); the stack is centred on its footprint (base at y = 0).
# Output: out/low_exact.npz (game shapes + sway weights), out/dense.npz (v, f, n), out/rig.json (blocks, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('BS_EDGE', .0065))
GRASS_EDGE = 1.7      # the caps' long thin skirt triangles: sub-triangle edges up to 1.7 x DENSE_EDGE (still about 1.5 drawing pixels)
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; pc = S.pieces(P)
    k = 1.0 / np.mean([2 * P['w' + b] for b in S.KEYS])
    st = np.vstack([pc[b + '_stone'][0] for b in S.KEYS]).astype(np.float64)
    c0 = np.array([(st[:, 0].min() + st[:, 0].max()) / 2, 0, (st[:, 2].min() + st[:, 2].max()) / 2])
    low = {n: (((np.asarray(v, np.float64) - c0) * k).astype(F32), np.asarray(f, np.int64), np.asarray(sw, F32)) for n, (v, f, sw) in pc.items()}
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f, s) in low.items()}, **{n + '_f': f for n, (v, f, s) in low.items()},
             **{n + '_sw': s for n, (v, f, s) in low.items()})
    dense = {}; tot = 0
    for n, (v, f, _) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); mm = np.ceil(e / (DENSE_EDGE * (GRASS_EDGE if 'grass' in n else 1))).clip(1, 400).astype(int)
        for m in np.unique(mm):
            P_, F_, N_, _ = G.subdivide(v, f[mm == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-8s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    # camera in game metres: scaled about the old origin, then shifted by the recentring
    cam = dict(fit['cam']); R, U, _ = V.cam_vectors(cam['th'], cam['ph']); cam['u0'] += cam['s'] * float(c0 @ R); cam['v0'] -= cam['s'] * float(c0 @ U)
    cam['s'] = cam['s'] / k
    blocks = {}
    for b in S.KEYS:
        c, r, w, h = S.frame(P, b); cc = (c - c0) * k
        top = low[b + '_grass'][0]; blocks[b] = {'centre': [round(float(cc[0]), 4), round(float(cc[1]), 4), round(float(cc[2]), 4)], 'yaw': round(float(r), 4),
                                               'w': round(float(2 * (w + P['o']) * k), 4), 'h': round(float(h * k), 4), 'top': round(float(cc[1] + h * k), 4),
                                               'stone_w': round(float(2 * w * k), 4)}
    allv = np.vstack([v for v, f, s in low.values()])
    rig = {'scale': float(k), 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f, s in low.values())), 'dense_tris': int(tot),
           'size': [round(float(np.ptp(allv[:, 0])), 4), round(float(allv[:, 1].max()), 4), round(float(np.ptp(allv[:, 2])), 4)], 'blocks': blocks}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %s m (w, h, d); game triangles %d, dense %d' % (k, rig['size'], rig['low_tris'], tot), blocks)
if __name__ == '__main__': main()
