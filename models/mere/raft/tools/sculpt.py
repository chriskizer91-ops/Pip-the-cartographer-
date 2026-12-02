# Log raft sculpt: the fitted faceted shapes (out/fit.json -> shapes.py: logs, bars, ropes, lash, pole; scaled so the logs are 3.0 m long), then densely subdivided with their flat
# facets kept (every facet cut by repeated longest-edge halving until no edge is longer than DENSE_EDGE metres, about one drawing
# pixel - the raft's long thin faces would explode with an n x n cut), so the art can be painted onto the dense copy and baked back.
# Output: out/low_exact.npz (game shapes per part), out/dense.npz per part: tri (the dense triangles, T x 3 x 3), v (their centres,
# the points that get painted), n (their facet normals); out/rig.json
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('CP_EDGE', .012)); LENGTH = 3.0
def bisect(v, f, E):
    """split every triangle at the middle of its longest edge until all edges are <= E: returns triangles (T, 3, 3) and normals"""
    T = v[f].astype(F32); fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    N = fn.astype(F32); done_T, done_N = [], []
    while len(T):
        e = np.stack([np.linalg.norm(T[:, (k + 1) % 3] - T[:, k], axis=1) for k in range(3)], 1); big = e.max(1) > E
        done_T.append(T[~big]); done_N.append(N[~big]); T, N, e = T[big], N[big], e[big]
        if not len(T): break
        k = e.argmax(1); a = T[np.arange(len(T)), k]; b = T[np.arange(len(T)), (k + 1) % 3]; c = T[np.arange(len(T)), (k + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); N = np.concatenate([N, N])
    return np.concatenate(done_T), np.concatenate(done_N)
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = S.unjson(fit); p = S.build(P); fit['cam'] = S.cam_of(P)
    k = LENGTH / P['L']
    low = {n: (np.asarray(x[0], np.float64) * k, np.asarray(x[1], np.int64)) + ((x[2],) if len(x) > 2 else ()) for n, x in p.items()}
    sv = {}
    for n, x in low.items(): sv[n + '_v'] = x[0].astype(F32); sv[n + '_f'] = x[1]
    for n, x in low.items():
        if len(x) > 2: sv[n + '_t'] = x[2]
    np.savez(ME + 'out/low_exact.npz', **sv)
    dense = {}; tot = 0
    for n, x in low.items():
        v, f = x[0].astype(F32), x[1]; T, N = bisect(v, f, DENSE_EDGE); dense[n] = (T, T.mean(1), N); tot += len(T)
        print('%-6s low %4d  dense %8d' % (n, len(f), len(T)), flush=True)
    np.savez(ME + 'out/dense.npz', **{n + '_tri': d[0] for n, d in dense.items()}, **{n + '_v': d[1] for n, d in dense.items()}, **{n + '_n': d[2] for n, d in dense.items()})
    cam = dict(fit['cam']); cam['s'] = cam['s'] / k; cam['u0'] = float(cam['u0']); cam['v0'] = float(cam['v0'])
    B, T = S.pole_ends(P); B = (B * k).round(4).tolist(); T = (T * k).round(4).tolist()
    rig = {'scale': k, 'cam': cam, 'floor': {'y': round(P['d'] * k, 4), 'w': round(5 * P['d'] * k, 4), 'd': round(P['L'] * k, 4)},
           'poleFoot': B, 'poleTip': T, 'poleHalf': round(P['pw'] * k, 4),
           'low_tris': int(sum(len(x[1]) for x in low.values())), 'dense_tris': int(tot)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f -> logs %.2f m long, floor %s; game triangles %d, dense %d' % (k, LENGTH, rig['floor'], rig['low_tris'], tot))
if __name__ == '__main__': main()
