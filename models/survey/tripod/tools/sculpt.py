# Tripod sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - well under a
# drawing pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# The game model is 1.7 m tall (top of the objective hood at rest): the fitted shapes are scaled as a whole to that height.
# Faces nobody can see are dropped first: stand faces hidden by the stand (rays over the upper half), yoke faces hidden by the yoke +
# stand, spyglass faces hidden inside the spyglass itself (rays in every direction, since it turns).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (pivot, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('TP_EDGE', .006))
HEIGHT = 1.7
def scaled(fit):
    """the fitted shapes scaled about the origin so the top of the spyglass is at HEIGHT"""
    P = dict(fit['P']); p = S.parts(P, fit['prof'])
    ymax = max(float(v[:, 1].max()) for v, f in p.values()); k = HEIGHT / ymax
    out = {n: ((np.asarray(v, np.float64) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, k
def hidden_faces(parts, names, ndir=160, seed=0, occl=(), sphere=False):
    """faces of the static parts that no view from above the ground can see (buried against a neighbour, the post or the ground):
    several points on each face, rays to ndir directions over the upper hemisphere, occluded by every static face"""
    allp = list(names) + [n for n in occl if n not in names]; nself = sum(len(parts[n][1]) for n in names)
    V_, F_ = G.merge([parts[n] for n in allp]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3))
    if not sphere: d[:, 1] = np.abs(d[:, 1]) + .05
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
    vis = np.zeros(len(F_), bool)
    for i in range(nself):
        for b in bary:
            o = b @ A[i] + nrm[i] * 1e-4
            dd = d[d @ nrm[i] > .05]
            if not len(dd): continue
            # ray / triangle (all faces) for all directions at once
            P = np.cross(dd[:, None, :], E2[None]); det = (E1[None] * P).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            T = o - A[:, 0]; u = (T[None] * P).sum(-1) * inv; Q = np.cross(T, E1); v = (dd @ Q.T) * inv; t = (Q * E2).sum(-1)[None] * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5); hit[:, i] = False
            if (~hit.any(1) & ((o[1] + dd[:, 1] * 50 > 0) | sphere)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for j, n in enumerate(names):
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    fit = json.load(open(ME + 'out/fit.json')); low, k = scaled(fit)
    hid = hidden_faces(low, S.STAND)
    hid.update(hidden_faces(low, ['yoke'], occl=S.STAND))
    hid.update(hidden_faces(low, S.GLASS, sphere=True))
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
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
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k            # px per (game) metre
    d, c, up, piv, q = S.glass_axis(fit['P'])
    rig = {'pivot': [round(float(x), 4) for x in piv * k], 'boss': [round(float(x), 4) for x in c], 'dir': [round(float(x), 4) for x in d],
           'axisUp': [round(float(x), 4) for x in up], 'scale': k, 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'headTop': round(float(fit['P']['yh'] * k), 4), 'capR': round(float(fit['P']['rc'] * k), 4)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m tall; game triangles %d, dense %d; pivot' % (k, HEIGHT, rig['low_tris'], tot), rig['pivot'])
if __name__ == '__main__': main()
