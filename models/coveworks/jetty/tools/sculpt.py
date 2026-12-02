# Jetty sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres - under a drawing
# pixel), so the art can be painted onto the dense copy and baked back onto the game shapes.
# The game model is 6.0 m long (z, stones and posts included): the fitted shapes are scaled as a whole to that length and centred on
# their footprint (x, z).
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (floor, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('JT_EDGE', .017))
LENGTH = 6.0
def scaled(fit):
    """the fitted shapes scaled about the origin so the whole jetty is LENGTH long (z), then centred on the deck; plank ends
    and post sides buried in a neighbour are dropped"""
    P = dict(fit['P']); p = S.parts_custom(P, np.array(fit['EO']))
    allv = np.concatenate([v for v, f in p.values()]); k = LENGTH / float(np.ptp(allv[:, 2]))
    c = np.array([(P['xd0'] + P['xd1']) / 2, 0, (P['zd0'] + P['zd1']) / 2])      # centred on the deck (the floor), so floor = { y, w, d } sits on the origin
    out = {n: (((np.asarray(v, np.float64) - c) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, c, k
def hidden_faces(parts, names, ndir=160, seed=0):
    """faces of the static parts that no view from above the ground can see (buried against a neighbour, the post or the ground):
    several points on each face, rays to ndir directions over the upper hemisphere, occluded by every static face"""
    V_, F_ = G.merge([parts[n] for n in names]); A = V_[F_].astype(np.float64); own = np.repeat(np.arange(len(names)), [len(parts[n][1]) for n in names])
    rng = np.random.default_rng(seed); d = rng.normal(size=(ndir, 3)); d[:, 1] = np.abs(d[:, 1]) + .05; d /= np.linalg.norm(d, axis=1, keepdims=True)
    E1 = A[:, 1] - A[:, 0]; E2 = A[:, 2] - A[:, 0]; nrm = np.cross(E1, E2); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    bary = np.array([(1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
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
    pl = low['planks']; nrm = np.cross(pl[0][pl[1][:, 1]] - pl[0][pl[1][:, 0]], pl[0][pl[1][:, 2]] - pl[0][pl[1][:, 0]])
    bottoms = nrm[:, 1] < -1e-9 * 0 - 1e-6           # plank undersides: kept (seen from below the deck), never tested
    hid = hidden_faces(low, ['posts', 'stones', 'ropes', 'planks'])
    hid['planks'] &= ~bottoms
    for n, h in hid.items():
        if h.any(): print('dropped %d faces of %s nobody can see' % (h.sum(), n)); low[n] = (low[n][0], low[n][1][~h])
    for n in low:      # drop unused vertices
        v, f = low[n]; used = np.unique(f); rm = -np.ones(len(v), int); rm[used] = np.arange(len(used)); low[n] = (v[used], rm[f])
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
    P = fit['P']; cam = dict(fit['cam']); cam['s'] = cam['s'] / k            # px per (game) metre
    R, U, D = V.cam_vectors(cam['th'], cam['ph']); cam['u0'] = cam['u0'] + fit['cam']['s'] * float(c0 @ R); cam['v0'] = cam['v0'] - fit['cam']['s'] * float(c0 @ U)
    sc = lambda x, i: float((x - c0[i]) * k)
    posts = {kk: [sc(x, 0), sc(z, 2)] for kk, (x, z) in S.post_xz(P).items()}
    EO = np.array(fit['EO']); zs = S.plank_z(P)
    floor = {'y': round(P['dy'] * k, 4), 'w': round((P['xd1'] - P['xd0']) * k, 4), 'd': round((P['zd0'] - P['zd1']) * k, 4),
             'x': round(sc((P['xd0'] + P['xd1']) / 2, 0), 4), 'z': round(sc((P['zd0'] + P['zd1']) / 2, 2), 4)}
    rig = {'scale': k, 'centre': c0.tolist(), 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot),
           'floor': floor, 'posts': posts, 'post_tops': {kk: round(h * k, 4) for kk, h in S.post_h(P).items()}, 'pw': P['pw'] * k, 'sw': P['sw'] * k,
           'sh': P['sh'] * k, 'tp': P['tp'] * k, 'plank_z': [[sc(a, 2), sc(b, 2)] for a, b in zs],
           'plank_x': [[sc(P['xd0'] + e[0], 0), sc(P['xd1'] + e[1], 0)] for e in EO], 'rope': [P['rd'] * k, P['rh'] * k]}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m long; game triangles %d, dense %d; floor' % (k, LENGTH, rig['low_tris'], tot), floor)
if __name__ == '__main__': main()
