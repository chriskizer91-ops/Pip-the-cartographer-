# Turnip patch sculpt: the faceted shapes (shapes.py, placed through the drawing's camera out/cam0.json), densely subdivided with their
# flat facets kept (every facet cut into n x n flat sub-triangles, n chosen from the facet's area so each sub-triangle is about as big as a
# right triangle with DENSE_EDGE legs; the long border walls become thin slivers, which is fine for painting),
# so the art can be painted onto the dense copy and baked back onto the game shapes.
# Faces nobody can see from above the ground are dropped from the game shapes (only the still parts count as blockers; the leaves sway).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (turnip centres, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SC_EDGE', .004))
def hidden_faces(parts, names, ndir=400, seed=0, extra=()):
    """faces of the static parts that no view from above the ground can see (buried against a neighbour, the post or the ground):
    several points on each face, rays to ndir directions over the upper hemisphere, occluded by every static face"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64); own = np.repeat(np.arange(len(names)), [len(parts[n][1]) for n in names])
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d[:, 1] = np.abs(d[:, 1]) + .05; d /= np.linalg.norm(d, axis=1, keepdims=True)
    if len(extra): d = np.vstack([np.asarray(extra, np.float64), d])      # the drawing's own view always counts
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)])
    vis = np.zeros(len(F_), bool)
    for i in range(len(F_)):
        for b in bary:
            o = b @ A[i] + nrm[i] * 1e-4
            dd = d[d @ nrm[i] > .05]
            if not len(dd): continue
            # ray / triangle (all faces) for all directions at once
            P = np.cross(dd[:, None, :], E2[None]); det = (E1[None] * P).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            T = o - A[:, 0]; u = (T[None] * P).sum(-1) * inv; Q = np.cross(T, E1); v = (dd @ Q.T) * inv; t = (Q * E2).sum(-1)[None] * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5); hit[:, i] = False
            if (~hit.any(1) & (o[1] + dd[:, 1] * 50 > 0)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for j, n in enumerate(names):
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    cam, hb = S.load_cam(); p = S.parts(cam); centres = p.pop('_centres')
    low = {n: (np.asarray(v, F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    eye = [V.cam_vectors(cam['th'], cam['ph'])[2]]
    hid = hidden_faces(low, list(S.STILL), extra=eye)
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; k = np.clip(np.ceil(np.sqrt(2 * ar) / DENSE_EDGE), 1, 600).astype(int)
        for m in np.unique(k):
            P_, F_, N_, _ = G.subdivide(v, f[k == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-8s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    allv = np.concatenate([v for v, f in low.values()])
    rig = {'cam': cam, 'hb': hb, 'soil': float(hb - S.SOIL_DROP), 'centres': np.round(centres, 4).tolist(), 'low_tris': int(sum(len(f) for v, f in low.values())),
           'dense_tris': int(tot), 'height': round(float(allv[:, 1].max()), 3), 'width': round(float(allv[:, 0].max() - allv[:, 0].min()), 3),
           'depth': round(float(allv[:, 2].max() - allv[:, 2].min()), 3)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('game triangles %d, dense %d; %.2f x %.2f m, %.2f m tall' % (rig['low_tris'], tot, rig['width'], rig['depth'], rig['height']))
if __name__ == '__main__': main()
