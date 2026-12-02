# Wind Lens sculpt: the fitted faceted game shapes (shapes.py, with the rim depth and wing sweep picked by fit.py -> out/shape.json),
# densely subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, edges at most DENSE_EDGE metres -
# well under a drawing pixel at the views' ~457 px per metre), so the art can be painted onto the dense copy and baked back.
# Output: out/low_exact.npz (game shapes per part, metres, lens-centre frame), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('WL_EDGE', .00135))
def load_shapes():
    sh = json.load(open(ME + 'out/shape.json'))
    os.environ['WL_H'], os.environ['WL_SWEEP'], os.environ['WL_ZROOT'] = str(sh['H']), str(sh['SWEEP']), str(sh['ZROOT'])
    import shapes as S; return S
def main():
    S = load_shapes(); low = S.parts()
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.clip(np.ceil(e / DENSE_EDGE), 1, 400).astype(int)
        for m in np.unique(m_):
            P_, F_, N_, _ = G.subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-6s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    k = S.K; allv = np.concatenate([v for v, f in low.values()])
    rig = {'centre': [0, 0, 0], 'axis': [0, 0, 1], 'across': round(2 * S.R_OUT * k, 4), 'rimR': round(S.R_OUT * k, 4), 'glassR': round(S.R_IN * k, 4),
           'depth': round(2 * S.H * k, 4), 'top': round(float(allv[:, 1].max()), 4), 'bottom': round(float(allv[:, 1].min()), 4),
           'span': round(float(allv[:, 0].max() - allv[:, 0].min()), 4), 'loop': [0, round(S.LOOP_C * k, 4), 0], 'spin': 0.35,
           'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1); print('game triangles', rig['low_tris'], 'dense', tot)
if __name__ == '__main__': main()
