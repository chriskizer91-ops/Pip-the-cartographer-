# Cottage sculpt: the measured game parts (model.py: shapes.py, house centred on the origin) saved as the low
# game shapes (out/low.npz), and densely subdivided (every facet split into a grid of ~2 cm triangles, flat facets kept, so one dense
# vertex lands on about one pixel of the drawings) into the dense sculpt (out/dense.npz) that paint.py paints from the art.
# Also writes out/rig.json: the door hinge, sizes, and each part's kind, piece and wind-sway weights (out/sway.npz).
import numpy as np, json, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import model, shapes as S, geo as G, views as V
ME = V.ME; EDGE = float(os.environ.get('EDGE', .036))
def bisect(v, f, Lmax):
    """split triangles at the middle of their longest edge until no edge is longer than Lmax (facets stay flat, vertices not shared);
    returns triangle corner positions (T, 3, 3) and each one's parent face"""
    T = np.asarray(v, np.float64)[np.asarray(f)]; par = np.arange(len(f))
    while True:
        e = np.stack([np.linalg.norm(T[:, (i + 1) % 3] - T[:, i], axis=1) for i in range(3)], 1); k = e.argmax(1); big = e.max(1) > Lmax
        if not big.any(): break
        A = T[big]; kk = k[big]; idx = np.arange(len(A))
        a = A[idx, kk]; b = A[idx, (kk + 1) % 3]; c = A[idx, (kk + 2) % 3]; m = (a + b) / 2
        T = np.concatenate([T[~big], np.stack([a, m, c], 1), np.stack([m, b, c], 1)]); par = np.concatenate([par[~big], par[big], par[big]])
    return T, par
def dense_of(v, f, edge=EDGE):
    """bisect long facets, then subdivide each piece n x n (n from its longest edge) so the dense triangles are about `edge` across"""
    T, par0 = bisect(v, f, edge * 6); v = T.reshape(-1, 3).astype(np.float32); f = np.arange(len(v)).reshape(-1, 3)
    L = np.max(np.stack([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 1), 1)
    ns = np.clip(np.ceil(L / edge).astype(int), 1, 400); Vs, Fs, Ns, Ps = [], [], [], []; base = 0
    for n in np.unique(ns):
        sel = np.nonzero(ns == n)[0]
        for chunk in np.array_split(sel, max(1, len(sel) * n * n // 400000 + 1)):
            if len(chunk) == 0: continue
            P, F, N, par = G.subdivide(v, f[chunk], int(n)); Vs.append(P); Fs.append(F + base); Ns.append(N); Ps.append(par0[chunk[par]]); base += len(P)
    return np.concatenate(Vs), np.concatenate(Fs).astype(np.int32), np.concatenate(Ns), np.concatenate(Ps).astype(np.int32)
def main():
    t = time.time(); parts, off = model.all_parts(); low = {}; dense = {}; tot = 0; meta = {}; sw = {}
    for n, k, pc, v, f, w in parts:
        low[n + '_v'] = v.astype(np.float32); low[n + '_f'] = f.astype(np.int32); meta[n] = dict(kind=k, piece=pc)
        if w is not None: sw[n] = np.asarray(w, np.float32)
        dv, df, dn, dp = dense_of(v, f); dense[n + '_v'] = dv; dense[n + '_f'] = df; dense[n + '_n'] = dn; dense[n + '_p'] = dp; tot += len(df)
    np.savez(ME + 'out/low.npz', **low); np.savez(ME + 'out/dense.npz', **dense); np.savez(ME + 'out/sway.npz', **sw)
    D = S.DOOR; hinge = S.FA.lift(D['cx'] - D['hw'], D['yb'], .11)[0]
    allv = np.concatenate([low[n + '_v'] for n in meta])
    rig = dict(off=[0, 0, 0], meta=meta, door=[float(x) for x in hinge], doorYaw=float(np.arctan2(S.FA.n[0], S.FA.n[2])),
               top=float(allv[:, 1].max()), wallR=S.R)
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('low triangles', sum(len(low[n + '_f']) for n in meta), 'dense triangles', tot, 'parts', len(meta), round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
