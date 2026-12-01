# Giant clam sculpt: the fitted faceted shapes (out/fit.json -> shapes.py) scaled to 2.5 m wide and centred on the footprint, then
# densely subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, n chosen so the sub-triangles' edges
# are at most DENSE_EDGE metres), so the art can be painted onto the dense copy and baked back onto the game shapes.
# The lid is stored in its closed pose (the drawn closed angle, a slight gap at the front); the code turns it about the hinge.
# Output: out/low_exact.npz (game shapes per part, with face class / band / step), out/dense.npz (v, f, n, parent face per part),
#         out/rig.json (hinge, angles, pearl, both cameras in game metres)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; DENSE_EDGE = float(os.environ.get('CL_EDGE', .0095)); WIDTH = 2.5
def game_cam(c, k, t):
    """camera for game coordinates p_game = k p_fit + t"""
    R, U, D = V.cam_vectors(c['th'], c['ph']); s = c['s'] / k
    return dict(th=c['th'], ph=c['ph'], s=s, u0=c['u0'] - s * float(np.dot(t, R)), v0=c['v0'] + s * float(np.dot(t, U)))
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; p = S.parts(P); meta = {'lid': S.lid.meta, 'bottom': S.bottom.meta, 'pearl': np.zeros((len(p['pearl'][1]), 3), int)}
    lv, lf, lc = p['lid']; p['lid'] = (S.lid_pose(lv, P, P['dc']), lf, lc)
    allv = np.concatenate([v for v, f, c in p.values()]); w = allv[:, 0].max() - allv[:, 0].min(); k = WIDTH / w
    bv = p['bottom'][0]; zc = (bv[:, 2].max() + bv[:, 2].min()) / 2; t = np.array([0, 0, -zc * k])
    low = {n: ((np.asarray(v, np.float64) * k + t).astype(F32), np.asarray(f, np.int64), np.asarray(c)) for n, (v, f, c) in p.items()}
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v for n, (v, f, c) in low.items()}, **{n + '_f': f for n, (v, f, c) in low.items()},
             **{n + '_c': c for n, (v, f, c) in low.items()}, **{n + '_m': meta[n] for n in low})
    dense = {}; tot = 0
    for n, (v, f, c) in low.items():
        Vs, Fs, Ns, Ps = [], [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / DENSE_EDGE).clip(1, 400).astype(int)
        for m in np.unique(m_):
            sel = np.nonzero(m_ == m)[0]; P_, F_, N_, par = G.subdivide(v, f[sel], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); Ps.append(sel[par]); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Ps)); tot += len(dense[n][1])
        print('%-7s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_' + kk: d[i] for n, d in dense.items() for i, kk in enumerate(('v', 'f', 'n', 'p'))})
    h = S.hinge(P) * k + t; pc = low['pearl'][0].mean(0)
    rig = {'scale': float(k), 'shift': t.tolist(), 'hinge': [round(float(x), 4) for x in h], 'closed': float(P['dc']), 'open': float(P['do']),
           'pearl': [round(float(x), 4) for x in pc], 'pearlR': round(float(P['rp'] * k), 4), 'lip': round(float(P['yl'] * k), 4),
           'cams': {vw: game_cam(c, k, t) for vw, c in fit['cams'].items()}, 'low_tris': int(sum(len(f) for v, f, c in low.values())), 'dense_tris': int(tot),
           'size': [round(float(x), 3) for x in (np.concatenate([v for v, f, c in low.values()]).max(0) - np.concatenate([v for v, f, c in low.values()]).min(0))]}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('scale %.3f; game triangles %d, dense %d; hinge' % (k, rig['low_tris'], tot), rig['hinge'], 'size', rig['size'])
if __name__ == '__main__': main()
