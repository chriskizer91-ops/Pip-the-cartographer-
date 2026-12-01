# The model's visible edges (where the flat facet changes) drawn over the drawing, 3x: checks that the drawn block edges, steps, posts
# and arch lines sit where the model's own edges are.  usage: edges.py [out.png]  (reads out/params.json)
import numpy as np, json, sys, os, cv2
sys.path.insert(0, os.path.dirname(__file__))
import views as V, shapes as S
ME = V.ME; K = 3
def idbuffer(parts, proj, reg, k=K):
    x0, y0, x1, y1 = reg; H, W = (y1 - y0) * k, (x1 - x0) * k
    zb = np.full((H, W), -1e9, np.float32); ib = np.zeros((H, W), np.int64); tris = []
    for pi, (n, kd, pc, v, f) in enumerate(parts):
        u, vv, d = proj(v); P = np.stack([(u - x0) * k, (vv - y0) * k], 1)
        nr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
        pd = (nr * v[f[:, 0]]).sum(1)
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        nv = len(v); A = coo_matrix((np.ones(f.size), (np.repeat(np.arange(len(f)), 3), f.ravel())), shape=(len(f), nv)).tocsr()
        _, comp = connected_components(A @ A.T, directed=False)
        for t, nn, dd, cc in zip(f, nr, pd, comp):
            if nn @ proj.D <= 0: continue
            key = hash((pi, int(cc), tuple(np.round(nn, 2)), round(float(dd), 2))) & 0x7fffffffffff
            tris.append((d[t].mean(), P[t], key))
    tris.sort(key=lambda x: x[0])
    for _, Pp, key in tris:
        m = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m, np.round(Pp * 4).astype(np.int32), 1, shift=2); ib[m.astype(bool)] = key
    return ib
def edges_img(parts, cam, path):
    rgb, fg, g = V.sheet(); reg = V.REG; x0, y0, x1, y1 = reg; ib = idbuffer(parts, V.make_proj(cam), reg)
    e = np.zeros(ib.shape, bool); e[:, 1:] |= ib[:, 1:] != ib[:, :-1]; e[1:] |= ib[1:] != ib[:-1]
    a = cv2.resize(rgb[y0:y1, x0:x1], None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST); b = a.copy(); b[e] = (255, 0, 255)
    cv2.imwrite(path, cv2.cvtColor(b, cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    st = json.load(open(ME + 'out/params.json')); q = dict(S.Q0); q.update(st['q']); c = st['cam']
    cam = dict(th=c[0], ph=c[1], s=c[2], u0=c[3], v0=c[4]); parts, _ = S.build(q, cam)
    edges_img(parts, cam, sys.argv[1] if len(sys.argv) > 1 else ME + 'dbg/edges.png')
