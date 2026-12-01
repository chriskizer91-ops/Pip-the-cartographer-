# Scarecrow sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), then densely subdivided with their flat facets kept (every
# facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges are at most DENSE_EDGE metres), so the art can be
# painted onto the dense copy and baked back onto the game shapes.
# The game model is 2.5 m tall (hat crown top): the fitted shapes are scaled as a whole to that height (the drawing's px per metre with it).
# Faces nobody can see are dropped from the game shapes: for the still body only the body itself counts as a blocker (the pointing
# arm turns, so it may not hide anything), for the arm everything counts.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz (v, f, n per part), out/rig.json (shoulder pivot, sizes, camera)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('SC_EDGE', .006))
HEIGHT = 2.5
def scaled(fit):
    p = S.parts_custom(fit['cam'], fit['P'])
    ymax = max(float(v[:, 1].max()) for v, f in p.values()); k = HEIGHT / ymax
    out = {n: ((np.asarray(v, np.float64) * k).astype(F32), np.asarray(f, np.int64)) for n, (v, f) in p.items()}
    return out, k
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
    fit = json.load(open(ME + 'out/fit.json')); low, k = scaled(fit)
    eye = [V.cam_vectors(fit['cam']['th'], fit['cam']['ph'])[2]]
    body = [n for n in low if n not in S.ARM]
    hid = hidden_faces(low, body, extra=eye); hid2 = hidden_faces(low, list(low), extra=eye)
    for n in S.ARM: hid[n] = hid2[n][:len(low[n][1])] if n in hid2 else np.zeros(len(low[n][1]), bool)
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
        print('%-8s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_v': d[0] for n, d in dense.items()}, **{n + '_f': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k            # px per (game) metre
    q = fit['P']['sleeveR']; piv = S.P(fit['cam'], q['sh'][0], q['sh'][1]) * k
    gv = low['glove'][0]; tip = gv[np.argmax(gv[:, 0])]
    rig = {'pivot': [round(float(a), 4) for a in piv], 'arm_len': round(float(tip[0] - piv[0]), 4), 'tip': [round(float(a), 4) for a in tip],
           'scale': k, 'cam': cam, 'low_tris': int(sum(len(f) for v, f in low.values())), 'dense_tris': int(tot), 'height': HEIGHT}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> %.2f m tall; game triangles %d, dense %d; arm pivot' % (k, HEIGHT, rig['low_tris'], tot), rig['pivot'])
if __name__ == '__main__': main()
