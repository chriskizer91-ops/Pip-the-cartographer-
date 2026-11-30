# The painted dense sculpt drawn with the drawings' own cameras (left: 3/4, right: side), above the art, plus outline overlap.
import numpy as np, cv2, sys, os
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
def render(D, vw, shape):
    img = np.zeros(shape + (3,), np.uint8); dep = np.full(shape, -1e9, np.float32); names = sorted({k[:-2] for k in D.files if k.endswith('_v')})
    pts_all, col_all, d_all = [], [], []
    for n in names:
        v = D[n + '_v']; f = D[n + '_f']; c = D[n + '_col']
        cam = G.views('head')[0] if (n == 'head' and vw['src'] == 'q') else vw
        u, vv, d = G.project(v, cam); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); front = fn @ G.vdir(cam) > 0
        ff = f[front]; pts_all.append(np.stack([u[ff], vv[ff]], -1)); col_all.append(c[ff].mean(1)); d_all.append(d[ff].mean(1))
    P = np.concatenate(pts_all); C = np.concatenate(col_all); Dd = np.concatenate(d_all); o = np.argsort(Dd)
    for i in o: cv2.fillConvexPoly(img, (P[i] * 4).round().astype(np.int32), tuple(int(x) for x in C[i]), shift=2)
    m = np.zeros(shape, np.uint8)
    for i in o: cv2.fillConvexPoly(m, (P[i] * 4).round().astype(np.int32), 1, shift=2)
    return img, m.astype(bool)
if __name__ == '__main__':
    D = np.load(V.ME + 'out/dense_painted.npz'); rgb, fg, bg = V.sheet(); SH = fg.shape
    out = np.zeros_like(rgb); out[:] = (227, 180, 130); res = {}
    for name in ('q', 'side'):
        vw = G.views('body')[0 if name == 'q' else 2]; img, m = render(D, vw, SH); reg = V.region(name, SH)
        out[reg & m] = img[reg & m]; a = m & reg; b = fg & reg; res[name] = round(float((a & b).sum() / (a | b).sum()), 3)
    print('dense outline overlap (IoU)', res)
    cv2.imwrite(sys.argv[1] if len(sys.argv) > 1 else V.ME + 'out/cmp_dense.png', cv2.cvtColor(np.concatenate([out, rgb], 0), cv2.COLOR_RGB2BGR))
