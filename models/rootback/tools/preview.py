# quick look at dense meshes (shaded splats) from the two drawing cameras plus front / back / top / 3-4 back. usage: preview.py out.png [npz ...]
import numpy as np, cv2, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import views as V, geom as G
def tri_raster(v, f, col, vw, shape, ppu=None):
    pass
def splat(parts, vw, shape=(887, 887), cx=443, cvv=840, k=60):
    """parts: list of (v, f, colour or None). painter by depth, per-face fill via cv2 (fast enough at preview scale)"""
    img = np.full(shape + (3,), (60, 50, 45), np.uint8); allp = []
    L = np.array([-.4, .7, .6], np.float32); L /= np.linalg.norm(L)
    for v, f, col in parts:
        u, vv, d = G.project(v, dict(vw, cx=cx, cv=cvv)); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        face = fn @ G.vdir(vw) > 0; ff = f[face]
        sh = np.clip(fn[face] @ L, 0, 1) * .65 + .35
        if col is None: c = np.array([200, 170, 140])[None] * sh[:, None]
        elif col.ndim == 1: c = col[None] * sh[:, None]
        else: c = col[ff].mean(1)
        dep = d[ff].mean(1); pts = np.stack([u[ff], vv[ff]], -1)
        allp.append((dep, pts, c))
    dep = np.concatenate([a for a, b, c in allp]); pts = np.concatenate([b for a, b, c in allp]); cc = np.concatenate([c for a, b, c in allp])
    o = np.argsort(dep)
    for i in o: cv2.fillConvexPoly(img, (pts[i] * 4).round().astype(np.int32), tuple(int(x) for x in cc[i]), lineType=cv2.LINE_8, shift=2)
    return img
if __name__ == '__main__':
    out = sys.argv[1]; parts = []
    pal = [(220, 140, 60), (150, 150, 150), (120, 80, 40), (90, 170, 60), (230, 220, 190), (240, 120, 40)]
    for i, fn in enumerate(sys.argv[2:] or [V.ME + 'out/hull.npz']):
        d = np.load(fn); names = sorted({k[:-2] for k in d.files if k.endswith('_v')})
        for j, n in enumerate(names):
            f = d[n + '_f']; v = d[n + '_v']
            if len(f) > 150000: sel = np.random.default_rng(0).choice(len(f), 150000, replace=False); f = f[sel]
            col = d[n + '_col'].astype(np.float32) if n + '_col' in d.files else np.array(pal[(i * 3 + j) % len(pal)], np.float32)
            parts.append((v, f, col))
    tiles = []
    for name, vw in (('q', G.mk('q', 'q')), ('side', G.mk('side', 'side')), ('front', G.mk('f', 'q', yaw=0, pitch=.15)), ('back', G.mk('b', 'q', yaw=np.pi, pitch=.15)),
                     ('3/4 back R', G.mk('b', 'q', yaw=-2.3, pitch=.25)), ('top', G.mk('t', 'q', yaw=0, pitch=1.45))):
        im = splat(parts, vw, cvv=840 if name != 'top' else 480); im = cv2.resize(im, (444, 444), interpolation=cv2.INTER_AREA)
        cv2.putText(im, name, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1); tiles.append(im)
    cv2.imwrite(out, cv2.cvtColor(np.concatenate([np.concatenate(tiles[:3], 1), np.concatenate(tiles[3:], 1)], 0), cv2.COLOR_RGB2BGR))
