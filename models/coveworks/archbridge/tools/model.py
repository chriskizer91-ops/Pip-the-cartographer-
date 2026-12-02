# All game parts of the arch bridge (shapes.py + grass.py) through the fitted camera (out/params.json), moved so the footprint is
# centred on the origin in x and z (base stays at y = 0).  all_parts() -> (parts, off, sway) where sway[name] = per-vertex sway weight.
import numpy as np, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import shapes as S, grass as GR, geo as G, views as V
ME = V.ME
def params():
    st = json.load(open(ME + 'out/params.json')); q = dict(S.Q0); q.update(st['q']); c = st['cam']
    return q, dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4])
def all_parts(build_frame=False):
    q, cam = params(); parts, posts = S.build(q, cam)
    bl = GR.build(q, cam); v, f = G.merge(bl); sw = np.zeros(len(v), np.float32); sw[3::4] = 1.0      # each blade: 3 base corners + tip
    parts.append(('grass', 'grass', 'grass', v, f))
    # faces nobody can see: undersides lying on the ground, and the spandrels' faces against the ring stones
    clean = []
    for n, k, pc, v, f in parts:
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-12)
        c = v[f].mean(1); drop = (nr[:, 1] < -.99) & (c[:, 1] < .02)
        if n.startswith('span'):
            e = (c[:, 2] / (q['b'] + q['ring'])) ** 2 + (c[:, 1] / (q['h'] + q['ring'])) ** 2
            drop |= (np.abs(nr[:, 0]) < .1) & (np.abs(e - 1) < .03) & (c[:, 1] < S.deck_y(q, c[:, 2]) - .02)
        clean.append((n, k, pc, v, f[~drop]))
    parts = clean
    allv = np.concatenate([p[3] for p in parts if p[2] != 'grass'])
    lo, hi = allv.min(0), allv.max(0); off = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2], np.float32)
    if build_frame: return parts, np.zeros(3, np.float32), {'grass': sw}
    return [(n, k, pc, v - off, f) for n, k, pc, v, f in parts], off, {'grass': sw}
if __name__ == '__main__':
    parts, off, sw = all_parts(); per = {}
    for n, k, pc, v, f in parts: per[n] = len(f)
    allv = np.concatenate([p[3] for p in parts])
    print('triangles', sum(per.values()), per, 'offset', off.round(3), 'bbox', allv.min(0).round(2), allv.max(0).round(2))
