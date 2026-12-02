# Spyglass sculpt: the fitted faceted game shapes (shapes.py), densely subdivided with their flat facets kept (every facet cut into
# n x n flat sub-triangles, edges at most DENSE_EDGE metres - well under a drawing pixel at the views' ~370 px per metre), so the art
# can be painted onto the dense copy and baked back onto the game shapes. A small prop: the card allows a few hundred thousand.
# Size: 0.80 m closed (shapes.LENGTH), set from Pip's paw - the drawn paw closes round the teal wrap, which is about as thick as the
# paw; the game Pip's paw is ~0.26 m, so the wrap is ~0.26 m across and the whole glass 0.80 m long (see the report).
# Output: out/low_exact.npz (game shapes per part, metres, grip frame), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SG_EDGE', .0024))
def main():
    low = S.parts()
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
    k = S.K
    rig = {'length': S.LENGTH, 'grip': [0, 0, 0], 'axis': [0, 1, 0], 'objective_y': round(float((S.GRIP_X - S.X0) * k), 4), 'eyepiece_y': round(float((S.GRIP_X - S.X1) * k), 4),
           'ext1': round(S.E1 * k, 4), 'ext2': round(S.E2 * k, 4), 'rimR': round(71.5 * k, 4), 'wrapR': round(48 * k, 4),
           'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1); print('game triangles', rig['low_tris'], 'dense', tot)
if __name__ == '__main__': main()
