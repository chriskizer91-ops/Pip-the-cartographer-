# Flume sculpt: the fitted faceted shapes (out/fit.json -> shapes.py; already in metres, the trough 4 m long from z = -2 to +2), then
# densely subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges
# are at most DENSE_EDGE metres - under a drawing pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Faces of the still parts that no view from above the ground can see (buried in a neighbour) are dropped from the game shapes.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (channel, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('FL_EDGE', .011))
STILL = ['trough', 'straps', 'legs', 'braces', 'stones']
def hidden_faces(parts, names, ndir=160, seed=0):
    """faces of the static parts that no view from above the ground can see (buried against a neighbour or the ground):
    several points on each face, rays to ndir directions over the upper hemisphere, occluded by every static face"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d[:, 1] = np.abs(d[:, 1]) + .05; d /= np.linalg.norm(d, axis=1, keepdims=True)
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
    vis = np.zeros(len(F_), bool)
    for i in range(len(F_)):
        for b in bary:
            o = b @ A[i] + nrm[i] * 1e-4
            dd = d[d @ nrm[i] > .05]
            if not len(dd): continue
            P = np.cross(dd[:, None, :], E2[None]); det = (E1[None] * P).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            T = o - A[:, 0]; u = (T[None] * P).sum(-1) * inv; Q = np.cross(T, E1); v = (dd @ Q.T) * inv; t = (Q * E2).sum(-1)[None] * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5); hit[:, i] = False
            if (~hit.any(1) & (o[1] + dd[:, 1] * 50 > 0)).any(): vis[i] = True; break
    vis |= nrm[:, 1] < -.5          # undersides (trough bottom, straps under it): seen from below, never dropped
    out = {}; o_ = 0
    for n in names:
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def presplit(v, f, edge=.2):
    """long slivers (the 4 m trough faces) first cut by longest-edge halving until no edge is over edge metres, so the dense copy
    stays evenly fine (no long thin sub-triangles)"""
    T = np.asarray(v, np.float64)[f]; done = []
    while len(T):
        L = np.linalg.norm(T - np.roll(T, -1, 1), axis=2); k = L.argmax(1); big = L.max(1) > edge
        done.append(T[~big]); T = T[big]; k = k[big]
        if not len(T): break
        a = T[np.arange(len(T)), k]; b = T[np.arange(len(T)), (k + 1) % 3]; c = T[np.arange(len(T)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    T = np.concatenate(done); return T.reshape(-1, 3).astype(F32), np.arange(len(T) * 3).reshape(-1, 3)
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; low = S.parts_custom(P)
    low = {n: (np.asarray(v, F32), np.asarray(f, np.int64)) for n, (v, f) in low.items()}
    # the bottom of the trough and of the straps under it are seen from below (Pip can stand under a raised flume): never dropped
    hid = hidden_faces(low, STILL)
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:      # drop unused vertices
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        nlow = len(f); v, f = presplit(v, f)
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1)
        for m in np.unique(np.clip(np.ceil(e / DENSE_EDGE), 1, 600).astype(int)):
            sel = np.ceil(e / DENSE_EDGE).clip(1, 600).astype(int) == m
            P_, F_, N_, _ = G.subdivide(v, f[sel], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-7s low %4d  dense %8d' % (n, nlow, len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    xl, xr = -P['hw'] + P['tb'], P['hw'] - P['tf']
    rig = {'cam': fit['cam'], 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'channel': {'y': round(P['yf'], 4), 'w': round(xr - xl, 4), 'x': round((xl + xr) / 2, 4), 'top': round(P['yt'], 4), 'water': round(P['yw'], 4)},
           'len': S.LEN, 'width': round(2 * P['hw'], 4), 'top': round(P['yt'] + P['sc'], 4), 'trestles': [round(z, 4) for z in S.trestle_z(P)],
           'straps': [round(z, 4) for z in S.strap_z(P)], 'spill': {'lip': [round((xl + xr) / 2, 4), round(P['yw'], 4), S.ZE], 'out': round(P['e'], 4)}}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('game triangles %d, dense %d; channel' % (rig['low_tris'], tot), rig['channel'])
if __name__ == '__main__': main()
