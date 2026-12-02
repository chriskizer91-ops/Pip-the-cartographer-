# Haystack sculpt: the fitted faceted shapes (shapes.py, camera from out/fit.json), densely subdivided with their flat facets kept
# (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres), so the art can
# be painted onto the dense copy and baked back onto the game shapes. The shapes are already 2.0 m tall (the card's size).
# Faces nobody can see from above the ground (buried under the rope or inside the stack) are dropped from the game shapes.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SC_EDGE', .0042))
def hidden_faces(parts, names, ndir=300, seed=0):
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d[:, 1] = np.abs(d[:, 1]) + .05; d /= np.linalg.norm(d, axis=1, keepdims=True)
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
    vis = np.zeros(len(F_), bool)
    for i in range(len(F_)):
        for b in bary:
            o = b @ A[i] + nrm[i] * 1e-4; dd = d[d @ nrm[i] > .05]
            if not len(dd): continue
            P = np.cross(dd[:, None, :], E2[None]); det = (E1[None] * P).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            T = o - A[:, 0]; u = (T[None] * P).sum(-1) * inv; Q = np.cross(T, E1); v = (dd @ Q.T) * inv; t = (Q * E2).sum(-1)[None] * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5); hit[:, i] = False
            if (~hit.any(1)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for n in names: nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    fit = json.load(open(ME + 'out/fit.json')); p = S.parts()
    low = {n: (np.asarray(v, F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    hid = hidden_faces(low, S.BODY)      # the wheel turns: all its faces are kept
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); mm = np.clip(np.ceil(e / DENSE_EDGE), 1, 400).astype(int)
        for m in np.unique(mm):
            P_, F_, N_, _ = G.subdivide(v, f[mm == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-6s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    allv = np.concatenate([v for v, f in low.values()])
    rig = {'cam': fit['cam'], 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'height': round(float(allv[:, 1].max()), 3), 'width': round(float(allv[:, 0].max() - allv[:, 0].min()), 3),
           'length': round(float(allv[:, 2].max() - allv[:, 2].min()), 3), 'radius': round(S.P0['R'] * S.XF['sc'], 4),
           'hub': [0.0, round(S.P0['R'] * S.XF['sc'], 4), round(-S.XF['zc'] * S.XF['sc'], 4)]}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('game triangles %d, dense %d; %.2f m long, %.2f m wide, %.2f m tall' % (rig['low_tris'], tot, rig['length'], rig['width'], rig['height']))
if __name__ == '__main__': main()
