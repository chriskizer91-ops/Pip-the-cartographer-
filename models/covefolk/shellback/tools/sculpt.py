# Dense Shellback. Organic parts (shell, body, head + neck, four flippers, tail) are the fitted fields of shape.py, meshed with
# marching cubes at a fine voxel (OD_H, default 7.5 mm), each piece on its own. The deck, posts, rail, mast, lantern, pennant,
# crate, blanket roll, straps and buckles are exact faceted solids, split into small triangles so the art can be painted onto
# them; the game uses their exact low meshes.
# Output: out/dense.npz (per piece v, f, n), out/low_exact.npz, out/rig.json (pieces -> game group, kind; pivots; floor; waterline)
import numpy as np, json, sys, os, time
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shape as S, prims as P
F32 = np.float32
H = float(os.environ.get('OD_H', .0075))
def mesh_field(fn, lo, hi, h=H, sigma=.8):
    lo = np.asarray(lo, F32); hi = np.asarray(hi, F32); n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + np.arange(n[i], dtype=F32) * h for i in range(3)]
    fm = np.empty(n, F32)
    for k in range(n[0]):
        Pp = np.stack(np.meshgrid(ax[0][k:k + 1], ax[1], ax[2], indexing='ij'), -1); fm[k] = fn(Pp)[0]
    if sigma: fm = ndi.gaussian_filter(fm, sigma)
    fm[0] = fm[-1] = fm[:, 0] = fm[:, -1] = fm[:, :, 0] = fm[:, :, -1] = -1
    v, fc, _, _ = marching_cubes(fm, 0, spacing=(h, h, h)); del fm
    v = (v + lo).astype(F32); fc = fc[:, ::-1].astype(np.int32)
    m = trimesh.Trimesh(v, fc, process=False)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(fc))); keep = max(cc, key=len); fc = fc[keep]
    used = np.unique(fc); rm = -np.ones(len(v), np.int64); rm[used] = np.arange(len(used)); v = v[used]; fc = rm[fc].astype(np.int32)
    vol = np.einsum('ij,ij->i', v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
    if vol < 0: fc = fc[:, ::-1].copy()
    return v, fc
def vnormals(v, f):
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], fn)
    return (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(F32)
# piece -> game group (pieces that move are their own groups)
GROUP = {'shell': 'body', 'body': 'body', 'tail': 'body', 'head': 'head', 'fflL': 'ffll', 'fflR': 'fflr', 'rflL': 'rfll', 'rflR': 'rflr',
         'deck': 'body', 'posts': 'body', 'rail': 'body', 'mast': 'body', 'lash': 'body', 'straps': 'body', 'buckles': 'body',
         'crate': 'body', 'blanket': 'body', 'lamp': 'lamp', 'glass': 'lamp', 'pennant': 'pennant'}
EDGE = {'deck': .012, 'posts': .011, 'rail': .016, 'mast': .012, 'lash': .008, 'straps': .012, 'buckles': .007, 'crate': .009,
        'blanket': .012, 'lamp': .007, 'glass': .005, 'pennant': .006}
def rig(q):
    sd = lambda s, r: (s * q[r + 'rx'], q[r + 'ry'], q[r + 'rz'])
    piv = {'body': (0., q['by'], q['bz']), 'head': (0., q['ny'] + .02, q['nz'] - .05),
           'ffll': sd(1, 'f'), 'fflr': sd(-1, 'f'), 'rfll': sd(1, 'r'), 'rflr': sd(-1, 'r'),
           'lamp': (q['mx'], q['mt'] - .06, q['lz']), 'pennant': (q['mx'], (q['py0'] + q['py1']) / 2, q['mz'] - q['mw'] / 2)}
    return {k: [round(float(x), 4) for x in v] for k, v in piv.items()}
if __name__ == '__main__':
    t0 = time.time(); q = S.params(); out = {}; low = {}; pieces = {}; tot = 0
    def add(name, v, f, n, kind):
        global tot
        out[name + '_v'] = v; out[name + '_f'] = f; out[name + '_n'] = n; pieces[name] = dict(group=GROUP[name], kind=kind); tot += len(f)
        print('%-8s %-8s tris %8d' % (name, GROUP[name], len(f)), np.round(v.min(0), 2), np.round(v.max(0), 2), round(time.time() - t0, 1), flush=True)
    for name, (fn, lo, hi) in S.organic(q).items():
        v, f = mesh_field(fn, lo, hi, H * (1.4 if name == 'body' else 1.)); add(name, v, f, vnormals(v, f), 'field')      # the body is mostly hidden under the shell
    for name, (lv, lf) in S.props(q).items():
        low[name] = (lv.astype(F32), lf.astype(np.int32)); v, f, n = P.densify(lv, lf, EDGE.get(name, .006)); add(name, v, f, n, 'exact')
    np.savez(V.D + 'out/dense.npz', **out)
    np.savez(V.D + 'out/low_exact.npz', **{k + '_v': a for k, (a, b) in low.items()}, **{k + '_f': b for k, (a, b) in low.items()})
    oc = np.array(S.octo(q['dR']))
    rg = {'pieces': pieces, 'pivots': rig(q), 'floor': {'y': round(q['dT'], 4), 'r': round(float(q['dR'] * np.cos(np.pi / 8)) - .03, 3), 'part': 'body'},
          'waterline': round(float((q['yr'] + q['yt']) / 2), 3), 'deckTop': round(q['dT'], 4)}
    json.dump(rg, open(V.D + 'out/rig.json', 'w'), indent=1)
    print('DENSE TOTAL tris', tot, '| exact low tris', sum(len(b) for a, b in low.values()), round(time.time() - t0, 1))
