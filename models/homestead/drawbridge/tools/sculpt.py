# Drawbridge sculpt: the fitted faceted shapes (out/fit.json -> shapes.py), shifted so the footprint (deck down) is centred on z = 0,
# densely subdivided with their flat facets kept (every facet cut into n x n flat sub-triangles, the edge length chosen so the whole
# dense sculpt is about TARGET triangles), so the art can be painted onto the dense copy and baked back onto the game shapes.
# Pieces: base (towers, steps, plates, rings, rods, banners, plants), deck (stored lowered, flat on the ground), link (ONE chain link,
# centred at 0, long axis y; the code places copies of it along each chain).
# Output: out/low_exact.npz, out/dense.npz (v, f, n, parent face per piece), out/rig.json (hinge, raised angle, anchors, cameras, sizes)
import numpy as np, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S, geo as G
F32 = np.float32; ME = V.ME; TARGET = int(os.environ.get('DB_DENSE', 1500000))
def game_cam(c, t):
    R, U, D = V.cam_vectors(c['th'], c['ph']); s = c['s']
    return dict(th=c['th'], ph=c['ph'], s=s, u0=c['u0'] - s * float(np.dot(t, R)), v0=c['v0'] + s * float(np.dot(t, U)))
def count(low, edge):
    n = 0
    for v, f in low:
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); n += int((np.clip(np.ceil(e / edge), 1, 400) ** 2).sum())
    return n
def main():
    fit = json.load(open(ME + 'out/fit.json')); P = fit['P']; p = S.parts(P)
    allv = np.concatenate([p['base'][0], p['deck'][0]]); t = np.array([0, 0, -(allv[:, 2].min() + allv[:, 2].max()) / 2])
    low = {'base': (p['base'][0] + t, p['base'][1], p['base'][2]), 'deck': (p['deck'][0] + t, p['deck'][1], p['deck'][2])}
    lv, lf = S.link(); low['link'] = (lv, lf, np.full(len(lf), S.GR.index('link')))
    bg = np.zeros(len(low['base'][0]), int); bg[low['base'][1].ravel()] = np.repeat(low['base'][2], 3); sw = S.sway_w(low['base'][0], bg, dict(P, yb=P['yb']))
    np.savez(ME + 'out/low_exact.npz', **{n + '_v': v.astype(F32) for n, (v, f, g) in low.items()}, **{n + '_f': f for n, (v, f, g) in low.items()},
             **{n + '_g': g for n, (v, f, g) in low.items()}, base_sw=sw.astype(F32))
    lo, hi = .002, .2
    for _ in range(30):
        mid = (lo * hi) ** .5
        if count([(v, f) for v, f, g in low.values()], mid) > TARGET: lo = mid
        else: hi = mid
    edge = hi; dense = {}; tot = 0
    for n, (v, f, g) in low.items():
        Vs, Fs, Ns, Ps = [], [], [], []; off = 0
        e = np.max(np.linalg.norm(v[f] - v[np.roll(f, 1, 1)], axis=2), 1); m_ = np.ceil(e / (edge if n != 'link' else .004)).clip(1, 400).astype(int)
        for m in np.unique(m_):
            sel = np.nonzero(m_ == m)[0]; P_, F_, N_, par = G.subdivide(v.astype(F32), f[sel], int(m)); Vs.append(P_); Fs.append(F_ + off); Ns.append(N_); Ps.append(sel[par]); off += len(P_)
        dense[n] = (np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), np.concatenate(Ps)); tot += len(dense[n][1])
        print('%-5s low %4d  dense %8d' % (n, len(f), len(dense[n][1])))
    np.savez(ME + 'out/dense.npz', **{n + '_' + kk: d[i] for n, d in dense.items() for i, kk in enumerate(('v', 'f', 'n', 'p'))})
    an = [(a + t, b + t) for a, b in S.anchors(P, 0.0)]
    rig = {'shift': t.tolist(), 'hinge': (S.hinge(P) + t).round(4).tolist(), 'up': round(float(P['ar']), 4), 'W': P['W'], 'L': P['L'], 'td': P['td'],
           'ringL': an[0][0].round(4).tolist(), 'ringR': an[1][0].round(4).tolist(), 'tipL': an[0][1].round(4).tolist(), 'tipR': an[1][1].round(4).tolist(),
           'link': dict(S.LINK), 'pitch': S.LINK['ll'] - 2 * S.LINK['wire'], 'nlinks': int(max(len(S.chain_frames(a, b, 99, S.LINK['ll'])) for a, b in an)),
           'cams': {vw: game_cam(c, t) for vw, c in fit['cams'].items()},
           'low_tris': int(sum(len(f) for k, (v, f, g) in low.items() if k != 'link')), 'link_tris': int(len(lf)), 'dense_tris': int(tot), 'edge': edge,
           'tower_h': round(float(P['hs'] + P['hc'] + P['ht']), 3)}
    xs = low['base'][0][:, 0]; zs = np.concatenate([low['base'][0][:, 2], low['deck'][0][:, 2]])
    rig['size'] = [round(float(xs.max() - xs.min()), 3), rig['tower_h'], round(float(zs.max() - zs.min()), 3)]
    rig['floor'] = {'y': round(float(P['td']), 3), 'w': round(float(P['W']), 3), 'd': round(float(P['L']), 3), 'x': 0, 'z': round(float(P['zh'] + t[2] + P['L'] / 2), 3)}
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('edge %.4f m; game triangles %d + %d per link x %d links; dense %d; size' % (edge, rig['low_tris'], len(lf), 2 * rig['nlinks'], tot), rig['size'])
if __name__ == '__main__': main()
