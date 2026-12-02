# All game parts of the cottage (shapes.py), in the model frame (house centred on x = z = 0). Each part: (name, kind, piece, v, f, sway)
# sway = per-vertex wind weight 0..1 or None. Faces nobody can see (undersides resting on the ground) are dropped.
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import shapes as S
def all_parts(details=True):
    parts = S.build(details); clean = []
    for n, k, pc, v, f, sw in parts:
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        cy = v[f].mean(1)[:, 1]; drop = (nr[:, 1] < -.99) & (cy < .05)
        clean.append((n, k, pc, v, f[~drop], sw))
    return clean, np.zeros(3, np.float32)
if __name__ == '__main__':
    parts, off = all_parts(); per = {}
    for n, k, pc, v, f, sw in parts: per[n] = len(f)
    allv = np.concatenate([p[3] for p in parts])
    print('triangles', sum(per.values()), per, 'bbox', allv.min(0).round(2), allv.max(0).round(2))
