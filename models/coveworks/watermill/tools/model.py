# All game parts (shapes.py + the ivy leaves and the rooster vane from ivy.py), moved so the footprint is centred on the origin.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import shapes as S, ivy as I
def all_parts(build_frame=False):
    parts = S.build(ivy=I.ivy()); v, f, k = I.vane(); parts.append(('vane', 'gold', 'vane', v, f))
    # faces nobody can see: undersides resting on the ground or on the plinth (walls' bottom, piers', boxes')
    clean = []
    for n, k, pc, v, f in parts:
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        cy = v[f].mean(1)[:, 1]; drop = (nr[:, 1] < -.99) & ((cy < .05) | ((n == 'walls') & (cy < 1.0)))
        clean.append((n, k, pc, v, f[~drop]))
    parts = clean
    allv = np.concatenate([v for n, k, pc, v, f in parts if pc != 'water'])
    lo, hi = allv.min(0), allv.max(0); off = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2], np.float32)
    if build_frame: return parts, off
    return [(n, k, pc, v - off, f) for n, k, pc, v, f in parts], off
if __name__ == '__main__':
    parts, off = all_parts(); tot = 0; per = {}
    for n, k, pc, v, f in parts: per[pc] = per.get(pc, 0) + len(f); tot += len(f)
    # faces nobody can see: undersides resting on the ground or on the plinth (walls' bottom, piers', boxes')
    clean = []
    for n, k, pc, v, f in parts:
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        cy = v[f].mean(1)[:, 1]; drop = (nr[:, 1] < -.99) & ((cy < .05) | ((n == 'walls') & (cy < 1.0)))
        clean.append((n, k, pc, v, f[~drop]))
    parts = clean
    allv = np.concatenate([v for n, k, pc, v, f in parts])
    print('triangles', tot, per, 'offset', off.round(3), 'bbox', allv.min(0).round(2), allv.max(0).round(2))
