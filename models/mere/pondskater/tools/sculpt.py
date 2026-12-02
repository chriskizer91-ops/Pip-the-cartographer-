# Pondskater: build the game pieces (exact faceted solids from the fitted shapes) and the dense sculpt (every facet split into small
# triangles by longest-edge halving, so the art can be painted on at high resolution and baked back exactly).
# Pieces: body (abdomen, head with its collar, neck, crest spikes = shell; belly = cream), eyel, eyer, and per leg (fl, fr, rl, rr): thigh, shin, pad.
# The model is shifted along z so it is centred on its footprint (rig 'dz'; the painter adds it back to use the drawings' cameras).
# Output: out/low.npz, out/dense.npz (per piece v, f, n, sub = 1 on cream belly facets), out/rig.json
import numpy as np, json, sys, os, time
from scipy.spatial import ConvexHull, Delaunay
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME
J = json.load(open(ME + 'out/fit_hand.json')); Q = J['q']
EDGE = float(os.environ.get('PS_EDGE', .0042))
def densify(v, f, edge):
    """split every facet by longest-edge bisection until no edge is longer than edge (each facet keeps its own vertices, so it stays
    exactly flat); returns vertices, faces, normals and, per dense triangle, the low facet it lies on"""
    T = v[f].astype(np.float64); src = np.arange(len(f))
    nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12); N0 = nn.copy()
    while True:
        L = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1), np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], 1)
        big = L.max(1) > edge
        if not big.any(): break
        B = T[big]; k = L[big].argmax(1); sb = src[big]
        a = B[np.arange(len(B)), k]; b = B[np.arange(len(B)), (k + 1) % 3]; c = B[np.arange(len(B)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([T[~big], np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); src = np.concatenate([src[~big], sb, sb])
    Vd = T.reshape(-1, 3).astype(F32); Fd = np.arange(len(Vd), dtype=np.int32).reshape(-1, 3)
    key = np.round(Vd / (edge * 1e-3)).astype(np.int64); key = np.concatenate([key, np.repeat(src, 3)[:, None]], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    Vd = Vd[first]; Fd = inv.reshape(-1).astype(np.int32)[Fd]
    Nv = np.zeros((len(Vd), 3), F32); Nv[Fd.reshape(-1)] = np.repeat(N0[src], 3, 0)
    return Vd, Fd, Nv, src.astype(np.int32)
def merge(ms):
    V_, F_ = [], []; b = 0
    for v, f in ms: V_.append(v); F_.append(f + b); b += len(v)
    return np.concatenate(V_).astype(F32), np.concatenate(F_).astype(np.int32)
def drop_inside(chunks):
    """drop the facets of a chunk that lie wholly inside another chunk of the same piece (never seen: saves triangles and texels)"""
    out = []
    for i, (v, f, lab) in enumerate(chunks):
        keep = np.ones(len(f), bool)
        for j, (v2, f2, _) in enumerate(chunks):
            if i == j: continue
            d = Delaunay(v2.astype(np.float64)); pts = v[f].reshape(-1, 3).astype(np.float64)
            # shrink the test points a little toward the facet centre so facets touching the other hull's surface count as inside
            cen = np.repeat(v[f].mean(1), 3, 0); pts = cen + (pts - cen) * .98
            ins = (d.find_simplex(pts) >= 0).reshape(-1, 3).all(1) & (d.find_simplex(v[f].mean(1)) >= 0); keep &= ~ins
        ff = f[keep]; used = np.unique(ff); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); out.append((v[used], rm[ff].astype(np.int32), lab))
    return out
def main():
    t = time.time(); q = Q; low = {}; SUB = {}; rig = {}
    # --- body: shell chunks (abdomen, head, spikes) and the cream belly
    ch = [S.hull(S.abdomen_pts(q)) + (0,), S.hull(S.head_pts(q)) + (0,), S.hull(S.neck_pts(q)) + (0,), S.hull(S.spike_pts(q, 1)) + (0,), S.hull(S.spike_pts(q, 2)) + (0,),
          S.hull(S.belly_pts(q)) + (1,)]
    ch = drop_inside(ch)
    low['body'] = merge([(v, f) for v, f, l in ch]); SUB['body'] = np.concatenate([np.full(len(f), l, np.uint8) for v, f, l in ch])
    for sx, sd in ((1, 'l'), (-1, 'r')): low['eye' + sd] = S.hull(S.eye_pts(q, sx)); rig['eye' + sd] = [sx * q['ex'], q['ey'], q['ez']]
    for p, sx, nm in S.LEGS:
        L = S.leg_pts(q, p, sx); H, K, F = S.leg_joints(q, p, sx)
        for part in ('thigh', 'shin', 'pad'): low[part + nm] = S.hull(L[part])
        T = F + np.array([0, q['pdh'] * .8, 0])
        rig['leg' + nm] = {'h': H.tolist(), 'k': K.tolist(), 'f': F.tolist(), 't': T.tolist()}
    # --- centre on the footprint (x is symmetric; z between the front and rear pad edges)
    fz = [rig['leg' + n]['f'][2] for n in ('fl', 'rl')]; dz = float((max(fz) + min(fz)) / 2)
    for k in low: v, f = low[k]; v = v.copy(); v[:, 2] -= dz; low[k] = (v, f)
    for k in list(rig):
        if k.startswith('eye'): rig[k][2] -= dz
        else:
            for a in rig[k]: rig[k][a][2] -= dz
    rig['dz'] = dz
    rig['body'] = [0., float(q['bey']), float(q['bez'] - dz)]
    rig['top'] = float(max(low['body'][0][:, 1].max(), max(low[k][0][:, 1].max() for k in ('eyel', 'eyer'))))
    xs = np.concatenate([low[k][0][:, 0] for k in low if k.startswith('pad')]); zs = np.concatenate([low[k][0][:, 2] for k in low if k.startswith('pad')])
    rig['span'] = [float(xs.max() - xs.min()), float(zs.max() - zs.min())]
    rig['pad'] = [float(q['pr']), float(q['pdh'])]
    # --- dense
    out = {}; tot = 0
    for n_, (v, f) in low.items():
        e = EDGE * (.6 if n_.startswith('eye') else 1.)
        dv, df, dn, ds = densify(v, f, e); out[n_ + '_v'] = dv; out[n_ + '_f'] = df; out[n_ + '_n'] = dn; out[n_ + '_s'] = ds; tot += len(df)
        sub = np.zeros(len(dv), np.uint8)
        if n_ in SUB: sub[df.reshape(-1)] = np.repeat(SUB[n_][ds], 3)
        out[n_ + '_sub'] = sub
        print('%-8s low %4d tris  dense %8d' % (n_, len(f), len(df)), flush=True)
    np.savez(ME + 'out/dense.npz', **out)
    np.savez(ME + 'out/low.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()},
             **{k + '_sub': s for k, s in SUB.items()})
    rig['q'] = {k: float(x) for k, x in q.items()}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('span (x, z) m', np.round(rig['span'], 3), 'top', round(rig['top'], 3), 'dz', round(dz, 3))
    print('LOW TOTAL', sum(len(f) for v, f in low.values()), 'DENSE TOTAL', tot, round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
