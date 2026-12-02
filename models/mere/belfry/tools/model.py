# All game parts of the belfry (shapes.py) for one state, in the model frame. Each part: (name, kind, piece, v, f, sway).
# Faces nobody can see (undersides resting on the ground at y = 0) are dropped.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import shapes as S
def all_parts(state, details=True):
    parts = S.build(state, details); clean = []
    for n, k, pc, v, f, sw in parts:
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        cy = v[f].mean(1)[:, 1]; drop = (nr[:, 1] < -.99) & (cy < .05)
        clean.append((n, k, pc, v, f[~drop], sw))
    return clean
if __name__ == '__main__':
    for st in ('whole', 'sunk'):
        parts = all_parts(st); per = {}; pcs = {}
        for n, k, pc, v, f, sw in parts: per[n] = len(f); pcs[pc] = pcs.get(pc, 0) + len(f)
        allv = np.concatenate([p[3] for p in parts])
        print(st, 'triangles', sum(per.values()), pcs, per, 'bbox', allv.min(0).round(2), allv.max(0).round(2))
