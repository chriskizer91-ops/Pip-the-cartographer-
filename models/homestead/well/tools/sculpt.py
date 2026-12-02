# Well sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), densely subdivided with their flat facets kept (every facet cut
# into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - under a drawing pixel, about
# 9 mm here), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Scale: 2.0 m tall (ground to the top of the ridge row), the shaft's axis on x = z = 0 (the stone ring is the footprint's centre).
# Faces nobody can see are dropped: for the still body, faces buried against a neighbour or the ground (the moving roller, rope and
# bucket are not counted as cover); for the moving pieces, faces buried inside their own piece. The shaft and pit (below the ground)
# are kept whole: they are seen from above, down the hole.
# Output: out/low_exact.npz, out/dense.npz (v, f, n per part), out/rig.json (shaft, roller axis, rope, bucket travel, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G, fit as Fi
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('WL_EDGE', .0105))
HEIGHT = 2.0
VIEW = .5
DROP = .95          # how far the crank lowers the bucket (m): down past the water line, out of sight in the dark shaft
sys.path.insert(0, V.W + 'models/coveworks/sluice/tools')
def hidden_faces(parts, names, ndir=320, seed=0):
    """faces of the parts that no view from above the ground can see when only these parts are there (as the sluice's)"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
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
            Lr = np.where(dd[:, 1] < -1e-6, np.minimum(3., o[1] / np.maximum(-dd[:, 1], 1e-6)), 3.)
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5) & (t < Lr[:, None]); hit[:, i] = False
            if (~hit.any(1) & (Lr > VIEW)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for n in names:
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = dict(fit['P']); P['g0'] = tuple(P['g0']); P['g1'] = tuple(P['g1'])
    p, top = S.parts(P)
    roofv = p['roof'][0]; k = HEIGHT / float(roofv[:, 1].max())
    low = {n: ((np.asarray(v, np.float64) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    hid = hidden_faces(low, [n for n in S.STATIC if n not in ('shaft', 'pit')])
    for grp in (S.ROLLER, S.ROPE, S.BUCKET): hid.update(hidden_faces(low, grp))
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0; de = DENSE_EDGE * (2.5 if n == 'pit' else 1)
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / de).clip(1, 400).astype(int)
        for m in np.unique(m_):
            P_, F_, N_, _ = G.subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-7s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k
    r0 = np.array([P['bx'] + .02, P['ya'] - P['rd'] * .3, (P['pz'] + P['bz']) / 2]) * k
    rnd = lambda a: [round(float(x), 4) for x in a]
    rig = {'scale': k, 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'shaft': {'r': round(P['ri'] * k, 4), 'y': round(P['h'] * k, 4), 'bottom': round(-P['pit'] * k, 4), 'water': round(P['yw'] * k, 4)},
           'axle': rnd([0, P['ya'] * k, P['pz'] * k]), 'drumR': round(P['rd'] * k, 4), 'ropeTop': rnd(r0), 'ropeLen': round(float(r0[1] - (top[1] - .01) * k), 4),
           'drop': DROP, 'bucketTop': round(P['btop'] * k, 4), 'size': rnd([np.ptp(np.concatenate([v for v, f in low.values()])[:, 0]), HEIGHT, 2 * k])}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m tall; game triangles %d, dense %d; shaft' % (k, HEIGHT, rig['low_tris'], tot), rig['shaft'])
if __name__ == '__main__': main()
