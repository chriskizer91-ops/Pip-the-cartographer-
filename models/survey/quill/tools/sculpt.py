# Inkwell Quill sculpt: the fitted faceted game shapes (shapes.py, with the feather's depth picked by fit.py -> out/shape.json), densely
# subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, edges at most DENSE_EDGE metres - far under a
# drawing pixel at the views' ~600 px per metre), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Output: out/low_exact.npz (game shapes per part, metres, grip frame), out/dense.npz (v, f, n per part), out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('QL_EDGE', .00062))
def load_shapes():
    sh = json.load(open(ME + 'out/shape.json'))
    for k, v in (('QL_T', sh['T']), ('QL_BEND', sh['BEND']), ('QL_CL', sh['CURL_L']), ('QL_CR', sh['CURL_R'])): os.environ[k] = str(v)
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
        print('%-8s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    k = S.K; dv = low['drop'][0]; nv = low['nib'][0]
    rig = {'grip': [0, 0, 0], 'axis': [0, 1, 0], 'length': S.LENGTH, 'tip_y': round(float(low['feather'][0][:, 1].max()), 4),
           'nib_y': round(float(nv[:, 1].min()), 4), 'nib_tip': [round(float(x), 4) for x in nv[np.argmin(nv[:, 1])]],
           'drop': [round(float(dv[:, 0].mean()), 4), round(float(dv[:, 1].max()), 4), 0.0], 'drop_h': round(float(dv[:, 1].max() - dv[:, 1].min()), 4),
           'collarR': round(19.5 * k, 4), 'pulse': 2.1,
           'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1); print('game triangles', rig['low_tris'], 'dense', tot)
if __name__ == '__main__': main()
