# Sluice sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - under a drawing
# pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# The game model is 3.0 m wide (x, from the left pier's foot stone to the crank grip's end): the fitted shapes are scaled as a whole
# to that width and centred on their footprint (x, z). Faces nobody can see are dropped: for the still body, faces buried against a
# neighbour or the ground (the moving gate and wheel are not counted as cover, since they move away); for the gate and the wheel,
# faces buried inside their own piece (plank ends butting together, the band backs, the stem's foot).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (gate travel, wheel pivot, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SL_EDGE', .0095))
WIDTH = 3.0
VIEW = .5
RISE = .78          # the gate's travel, as a share of its height (setGate(1): the gate's foot this far up)
TURNS = 3.0         # crank-wheel turns over the full travel
def scaled(fit):
    cam = fit['cam']; Z = fit['Z']; p, B, (c, a) = S.parts(cam, Z)
    allv = np.concatenate([v for v, f in p.values()]); k = WIDTH / float(np.ptp(allv[:, 0]))
    sv = np.concatenate([p[n][0] for n in S.STATIC])
    c0 = np.array([(allv[:, 0].min() + allv[:, 0].max()) / 2, 0, (sv[:, 2].min() + sv[:, 2].max()) / 2])
    out = {n: (((np.asarray(v, np.float64) - c0) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, B, c0, k, (c - c0) * k, a
def hidden_faces(parts, names, ndir=320, seed=0):
    """faces of the parts that no view from above the ground can see when only these parts are there (buried against a neighbour or
    the ground): several points on each face, rays to ndir directions over the upper hemisphere, occluded by every face of names"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64)
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)   # the whole sphere: a
    # viewer may stand anywhere above the ground at least VIEW m off the face (so the beam's underside counts, seen from low down)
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
            Lr = np.where(dd[:, 1] < -1e-6, np.minimum(3., o[1] / np.maximum(-dd[:, 1], 1e-6)), 3.)      # how far the ray stays above the ground
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5) & (t < Lr[:, None]); hit[:, i] = False
            if (~hit.any(1) & (Lr > VIEW)).any(): vis[i] = True; break
    out = {}; o_ = 0
    for n in names:
        nf = len(parts[n][1]); out[n] = ~vis[o_:o_ + nf]; o_ += nf
    return out
def main():
    fit = json.load(open(ME + 'out/fit.json')); low, B, c0, k, hub, axle = scaled(fit)
    # the gate's own underside is kept (seen once it is raised), and every face of the moving pieces that the still body hides
    hid = hidden_faces(low, S.STATIC)
    hid['uprights'][:] = False          # the posts' inner faces line the opening: kept whole (seen once the gate is raised)
    hid.update(hidden_faces(low, S.GATE)); hid.update(hidden_faces(low, S.WHEEL))
    pl = low['planks']; fn = np.cross(pl[0][pl[1][:, 1]] - pl[0][pl[1][:, 0]], pl[0][pl[1][:, 2]] - pl[0][pl[1][:, 0]])
    hid['planks'] &= ~(fn[:, 1] < -1e-6)
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f) in low.items()}, **{n + '_f': f for n, (v, f) in low.items()})
    dense = {}; tot = 0
    for n, (v, f) in low.items():
        Vs, Fs, Ns = [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 400).astype(int)
        for m in np.unique(m_):
            P_, F_, N_, _ = G.subdivide(v, f[m_ == m], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns)); tot += len(dense[n][1])
        print('%-9s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); cam['u0'] = cam['u0'] + fit['cam']['s'] * float(c0 @ R); cam['v0'] = cam['v0'] - fit['cam']['s'] * float(c0 @ U)
    sx = lambda x: float((x - c0[0]) * k)
    gate_h = min(B['plank%d' % i][3] for i in range(4)) * k
    rig = {'scale': k, 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'gateX': round((sx(B['plank0'][0]) + sx(B['plank3'][1])) / 2, 4), 'gateW': round(sx(B['plank3'][1]) - sx(B['plank0'][0]), 4),
           'gateH': round(gate_h, 4), 'rise': round(gate_h * RISE, 4), 'turns': TURNS,
           'hub': [round(float(x), 4) for x in hub], 'axle': [round(float(x), 4) for x in axle],
           'beamTop': round(B['beam'][3] * k, 4), 'opening': [round(sx(B['upL'][1]), 4), round(sx(B['upR'][0]), 4)]}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m wide; game triangles %d, dense %d; gate %.2f m tall, travel %.2f m; hub' % (k, WIDTH, rig['low_tris'], tot, gate_h, rig['rise']), rig['hub'])
if __name__ == '__main__': main()
