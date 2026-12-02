# Belfry sculpt: the measured game parts of BOTH states (model.py: shapes.py) saved as the low game shapes (out/low.npz), and densely
# subdivided (every facet split into a grid of ~3.6 cm triangles (about two pixels of the drawings), flat facets kept, so one dense vertex lands on about one pixel of
# the drawings) into the dense sculpt (out/dense.npz) that paint.py paints from the art.
# Also writes out/rig.json: the bell pivot, the sunk tower's lean, lift and waterline, sizes, and each part's kind, piece and state;
# wind-sway weights go to out/sway.npz.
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
BELL_PIVOT = [0.0, 8.15, 0.0]
def main():
    t = time.time(); low = {}; dense = {}; meta = {}; sw = {}; tot = {}
    L = S.lean_cfg(); M = S.lean_matrix(L['az'], L['ax'], L.get('tw', 0.0))
    for st in ('whole', 'sunk'):
        tot[st] = 0
        for n, k, pc, v, f, w in model.all_parts(st):
            low[n + '_v'] = v.astype(np.float32); low[n + '_f'] = f.astype(np.int32); meta[n] = dict(kind=k, piece=pc, state=st)
            if w is not None: sw[n] = np.asarray(w, np.float32)
            dv, df, dn, dp = dense_of(v, f); dense[n + '_v'] = dv; dense[n + '_f'] = df; dense[n + '_n'] = dn; dense[n + '_p'] = dp; tot[st] += len(df)
    np.savez(ME + 'out/low.npz', **low); np.savez(ME + 'out/dense.npz', **dense); np.savez(ME + 'out/sway.npz', **sw)
    # the sunk tower's lift (its upright base centre sits at (0, lift, 0) before the lean is applied about it)
    S.LEAN = dict(az=0.0, ax=0.0, tw=0.0); up = model.all_parts('sunk', False); S.LEAN = None
    lift = -min(float((p[3].astype(np.float64) @ M.T)[:, 1].min()) for p in up if p[0] != 's_rocks')
    size = {}
    for st in ('whole', 'sunk'):
        allv = np.concatenate([low[n + '_v'] for n in meta if meta[n]['state'] == st]); size[st] = dict(lo=allv.min(0).tolist(), hi=allv.max(0).tolist())
    rig = dict(meta=meta, bell=BELL_PIVOT, lean=dict(az=L['az'], ax=L['ax'], tw=L.get('tw', 0.0)), M=M.tolist(), lift=lift, water=L.get('W', 1.4), size=size, dense=tot)
    json.dump(rig, open(ME + 'out/rig.json', 'w'), indent=1)
    print('low triangles', {st: sum(len(low[n + '_f']) for n in meta if meta[n]['state'] == st) for st in ('whole', 'sunk')}, 'dense triangles', tot, 'parts', len(meta), round(time.time() - t, 1), 's')
if __name__ == '__main__': main()
