# Map board sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - about a third of a
# drawing pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# The game model is 2.0 m wide (stone feet and plank ends included): the fitted shapes are scaled as a whole to that width and
# centred between the two posts (x) on the posts' axis line (z). Faces nobody can see (buried in a neighbour) are dropped first.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('MB_EDGE', .0115))
EDGE = {'map': .0042, 'studs': .002, 'caps': .006}      # finer where the drawing has fine detail (the map's coastlines)
WIDTH = 2.0
def scaled(fit):
    """the fitted shapes scaled about the centre between the posts so the whole board is WIDTH wide (x)"""
    P = fit['P']; p = S.parts_custom(fit['cam'], P, np.array(fit['EO']))
    allv = np.concatenate([v for v, f in p.values()]); k = WIDTH / float(np.ptp(allv[:, 0]))
    c = np.array([(P['xl'] + P['xr']) / 2, 0, 0])
    out = {n: (((np.asarray(v, np.float64) - c) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, c, k
def hidden_faces(parts, names, ndir=400, seed=0, extra=()):
    """faces of the static parts that no view from above the ground can see (buried against a neighbour, the post or the ground):
    several points on each face, rays to ndir directions over the upper hemisphere, occluded by every static face"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64); own = np.repeat(np.arange(len(names)), [len(parts[n][1]) for n in names])
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d[:, 1] = np.abs(d[:, 1]) + .05; d /= np.linalg.norm(d, axis=1, keepdims=True)
    if len(extra): d = np.vstack([np.asarray(extra, np.float64), d])      # the drawing's own view always counts
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    K = 12; bary = np.array([((K - a - b + .3) / (K + .9), (a + .3) / (K + .9), (b + .3) / (K + .9)) for a in range(K + 1) for b in range(K + 1 - a)])   # a dense grid on each face (a big plank front can show only thin strips beside the map)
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
    fit = json.load(open(ME + 'out/fit.json')); low, c0, k = scaled(fit)
    names = list(low)
    hid = hidden_faces(low, names, extra=[V.cam_vectors(fit['cam']['th'], fit['cam']['ph'])[2]])
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:      # drop unused vertices
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1) / EDGE.get(n, DENSE_EDGE)
        for m in np.unique(np.clip(np.ceil(e), 1, 400).astype(int)):
            sel = np.ceil(e).clip(1, 400).astype(int) == m
            P_, F_, N_, _ = G.subdivide(v, f[sel], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-7s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    P = fit['P']; cam = dict(fit['cam']); cam['s'] = cam['s'] / k            # px per (game) metre
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); cam['u0'] = cam['u0'] + fit['cam']['s'] * float(c0 @ R); cam['v0'] = cam['v0'] - fit['cam']['s'] * float(c0 @ U)
    allv = np.concatenate([v for v, f in low.values()])
    rig = {'scale': k, 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'width': WIDTH, 'height': round(float(allv[:, 1].max()), 4), 'posts': [round((P['xl'] - c0[0]) * k, 4), round((P['xr'] - c0[0]) * k, 4)],
           'pw': P['pw'] * k, 'boardY': [round(P['by0'] * k, 4), round(P['by1'] * k, 4)], 'boardZ': [round(P['bz0'] * k, 4), round(P['bz1'] * k, 4)],
           'mapZ': round(S.map_z(P) * k, 4)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m wide, %.2f m tall; game triangles %d, dense %d' % (k, WIDTH, rig['height'], rig['low_tris'], tot))
if __name__ == '__main__': main()
