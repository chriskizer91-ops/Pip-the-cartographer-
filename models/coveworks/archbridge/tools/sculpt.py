# Arch bridge sculpt: the measured game parts (model.py: shapes.py + grass.py through the fitted camera, centred on the footprint)
# saved as the low game shapes (out/low.npz), and densely subdivided (every facet split into a grid of ~2.2 cm triangles, flat facets
# kept, so a dense vertex lands on about one pixel of the drawing or finer) into the dense sculpt (out/dense.npz) that paint.py paints.
# Also writes out/rig.json: the deck's walking profile (floor), sizes, the centring offset.
import numpy as np, json, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import model, shapes as S, geo as G, views as V
ME = V.ME; EDGE = float(os.environ.get('EDGE', .022))
def bisect(v, f, Lmax):
    T = np.asarray(v, np.float64)[np.asarray(f)]; par = np.arange(len(f))
    while True:
        e = np.stack([np.linalg.norm(T[:, (i + 1) % 3] - T[:, i], axis=1) for i in range(3)], 1); k = e.argmax(1); big = e.max(1) > Lmax
        if not big.any(): break
        A = T[big]; kk = k[big]; idx = np.arange(len(A))
        a = A[idx, kk]; b = A[idx, (kk + 1) % 3]; c = A[idx, (kk + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([T[~big], np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); par = np.concatenate([par[~big], par[big], par[big]])
    return T, par
def dense_of(v, f, edge=EDGE):
    T, par0 = bisect(v, f, edge * 6); v = T.reshape(-1, 3).astype(np.float32); f = np.arange(len(v)).reshape(-1, 3)
    L = np.max(np.stack([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 1), 1)
    ns = np.clip(np.ceil(L / edge).astype(int), 1, 400); Vs, Fs, Ns, Ps = [], [], [], []; base = 0
    for n in np.unique(ns):
        sel = np.nonzero(ns == n)[0]
        for chunk in np.array_split(sel, max(1, len(sel) * n * n // 400000 + 1)):
            if len(chunk) == 0: continue
            P, F, N, par = G.subdivide(v, f[chunk], int(n)); Vs.append(P); Fs.append(F + base); Ns.append(N); Ps.append(par0[chunk[par]]); base += len(P)
    return np.concatenate(Vs), np.concatenate(Fs).astype(np.int32), np.concatenate(Ns), np.concatenate(Ps).astype(np.int32)
def floor_profile(q, off, n=11):
    """the walking surface along the span: the landing top at the left end, then the deck curve to the right end"""
    zl0 = q['zL'] + q['sd']; yl = float(S.deck_y(q, q['zL'])) - q['sdrop']
    zs = np.linspace(q['zL'], q['zR'], n - 2); prof = [[float(zl0 - off[2]), yl], [float(q['zL'] + .01 - off[2]), yl]] + [[float(z - off[2]), float(S.deck_y(q, z))] for z in zs]
    return [[round(a, 3), round(b, 3)] for a, b in prof]
def main():
    t = time.time(); parts, off, sway = model.all_parts(); q, cam = model.params(); low = {}; dense = {}; tot = 0; meta = {}
    for n, k, pc, v, f in parts:
        low[n + '_v'] = v.astype(np.float32); low[n + '_f'] = f.astype(np.int32); meta[n] = dict(kind=k, piece=pc)
        if n in sway: low[n + '_sw'] = sway[n]
        dv, df, dn, dp = dense_of(v, f); dense[n + '_v'] = dv; dense[n + '_f'] = df; dense[n + '_n'] = dn; dense[n + '_p'] = dp; tot += len(df)
    np.savez(ME + 'out/low.npz', **low); np.savez(ME + 'out/dense.npz', **dense)
    allv = np.concatenate([low[n + '_v'] for n in meta]); lo, hi = allv.min(0), allv.max(0)
    clear = q['W'] - 2 * (q['pin'] + q['pw'] / 2)
    rig = dict(off=off.astype(float).tolist(), meta=meta, floor=dict(profile=floor_profile(q, off), w=round(float(clear), 3), x=round(float(-off[0]), 3)),
               size=[round(float(x), 3) for x in hi - lo], top=float(hi[1]), deck=dict(W=float(q['W']), crown=float(S.deck_y(q, q['zd'])), arch_span=float(2 * (q['b'] + q['ring'])), arch_rise=float(q['h'])))
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1, default=float)
    print('low triangles', sum(len(low[n + '_f']) for n in meta), 'dense triangles', tot, 'parts', len(meta), round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
